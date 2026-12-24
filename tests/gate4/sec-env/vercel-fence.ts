// Vercel environment fence: every combination is run against the real build contract and the real
// server wrapper (stub application entry). No network, database or real key is used.
// usage: bun tests/gate4/sec-env/vercel-fence.ts [--json OUT] [--root CHECKOUT]   exits 1 on any violation
// --root runs the same cases against another checkout, such as one from before the fence.
import { mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";
import {
  ALLOWED_ELSEWHERE,
  ALLOWED_ON_VERCEL,
  DATABASES,
  PUBLIC_KEY,
  SERVER_SECRET,
  SIGNALS,
  TARGETS,
  buildCases,
  edgeCases,
  environment,
  type Env,
} from "./vercel-cases";

type CaseResult = {
  kind: "build" | "runtime" | "non_vercel" | "edge";
  name: string;
  expected: boolean;
  accepted: boolean;
  status?: number;
  leaked?: boolean;
};

const ENV_KEYS = [
  "MONGEZZ_DEPLOY_TARGET",
  "VITE_SUPABASE_URL",
  "VITE_SUPABASE_PUBLISHABLE_KEY",
  "VITE_SUPABASE_PROJECT_ID",
  "SUPABASE_URL",
  "SUPABASE_PUBLISHABLE_KEY",
  "SUPABASE_PROJECT_ID",
  "SUPABASE_SERVICE_ROLE_KEY",
  "VERCEL",
  "VERCEL_ENV",
];
type Answer = { status: number; body: string; log: string };
type Wrapper = { fetch(request: Request, env: unknown, ctx: unknown): Promise<Response> };

type Fence = {
  builds(env: Env): boolean;
  /** Compiles the server wrapper as a build in this environment would. */
  bundle(env: Env): Promise<Wrapper>;
  /** One request to that bundle, started in this environment. */
  request(server: Wrapper, env: Env, bindings?: Env): Promise<Answer>;
  close(): Promise<void>;
};

async function openFence(root: string): Promise<Fence> {
  const config = await import(pathToFileURL(join(root, "config/supabase-build-config.ts")).href);
  const directory = await mkdtemp(join(tmpdir(), "mongezz-vercel-fence-"));
  let bundles = 0;
  return {
    builds(env) {
      try {
        config.resolveSupabaseBuildConfig({ ...env });
        return true;
      } catch {
        return false;
      }
    },
    async bundle(env) {
      const baked = {
        __MONGEZZ_BUILD_DEPLOY_TARGET__: env.MONGEZZ_DEPLOY_TARGET,
        __MONGEZZ_BUILD_VERCEL_ENV__: env.VERCEL_ENV ?? "",
        __MONGEZZ_BUILD_SUPABASE_URL__: env.VITE_SUPABASE_URL,
        __MONGEZZ_BUILD_SUPABASE_PUBLISHABLE_KEY__: env.VITE_SUPABASE_PUBLISHABLE_KEY,
        __MONGEZZ_BUILD_SUPABASE_PROJECT_ID__: env.VITE_SUPABASE_PROJECT_ID,
      };
      const build = await Bun.build({
        entrypoints: [join(root, "src/server.ts")],
        target: "bun",
        define: Object.fromEntries(
          Object.entries(baked).map(([key, value]) => [key, JSON.stringify(value)]),
        ),
        plugins: [
          {
            name: "offline-app-entry",
            setup(builder) {
              builder.onResolve({ filter: /^@tanstack\/react-start\/server-entry$/ }, () => ({
                path: "app-entry",
                namespace: "offline",
              }));
              builder.onLoad({ filter: /.*/, namespace: "offline" }, () => ({
                contents: 'export default { fetch() { return new Response("APP_REACHED"); } };',
                loader: "js",
              }));
            },
          },
        ],
      });
      if (!build.success) throw new Error("offline server wrapper build failed");
      const path = join(directory, `server-${bundles++}.mjs`);
      await Bun.write(path, build.outputs[0]);
      return (await import(path)).default;
    },
    async request(server, env, bindings = {}) {
      const saved = ENV_KEYS.map((key) => [key, process.env[key]] as const);
      const original = console.error;
      const log: string[] = [];
      console.error = (...values) => log.push(values.map(String).join(" "));
      try {
        for (const key of ENV_KEYS) delete process.env[key];
        Object.assign(process.env, env);
        const response = await server.fetch(new Request("http://localhost/"), bindings, {});
        return { status: response.status, body: await response.text(), log: log.join("\n") };
      } finally {
        console.error = original;
        for (const [key, value] of saved) {
          if (value === undefined) delete process.env[key];
          else process.env[key] = value;
        }
      }
    },
    close: () => rm(directory, { recursive: true, force: true }),
  };
}

// No key or database address anywhere, and no reason in the answer: that is for the server log.
function leaks({ body, log }: Answer): boolean {
  return (
    [SERVER_SECRET, PUBLIC_KEY, "supabase.co"].some((x) => (body + log).includes(x)) ||
    body.includes("SEC_ENV")
  );
}

export async function runMatrix(root: string) {
  const fence = await openFence(root);
  const results: CaseResult[] = [];
  const ask = async (server: Wrapper, env: Env, bindings?: Env) => {
    const answer = await fence.request(
      server,
      {
        ...env,
        SUPABASE_SERVICE_ROLE_KEY: SERVER_SECRET,
      },
      bindings,
    );
    const accepted = answer.status === 200 && answer.body === "APP_REACHED";
    // Anything but a full answer or a plain 500 is neither.
    if (!accepted && answer.status !== 500) throw new Error(`unexpected status ${answer.status}`);
    return { accepted, status: answer.status, leaked: leaks(answer) };
  };
  try {
    for (const { name, expected, env } of buildCases()) {
      results.push({ kind: "build", name, expected, accepted: fence.builds(env) });
    }
    for (const [signal, target, database] of ALLOWED_ON_VERCEL) {
      const server = await fence.bundle(environment(target, database, SIGNALS[signal]));
      for (const [runSignal, variables] of Object.entries(SIGNALS)) {
        for (const runTarget of TARGETS) {
          for (const runDatabase of Object.keys(DATABASES).filter((d) => d !== "missing")) {
            results.push({
              kind: "runtime",
              name:
                `built Vercel ${signal}/${target}/${database}, ` +
                `started Vercel ${runSignal}/${runTarget}/${runDatabase}`,
              expected: runSignal === signal && runTarget === target && runDatabase === database,
              ...(await ask(server, environment(runTarget, runDatabase, variables))),
            });
          }
        }
      }
    }
    for (const [target, database] of ALLOWED_ELSEWHERE) {
      const env = environment(target, database);
      const built = fence.builds(env);
      const run = await ask(await fence.bundle(env), env);
      results.push({
        kind: "non_vercel",
        name: `not Vercel, target ${target}, database ${database}, built and started`,
        expected: true,
        ...run,
        accepted: built && run.accepted,
      });
    }
    const bundles = new Map<string, Wrapper>();
    for (const { name, expected, built, started, bindings } of edgeCases()) {
      const key = JSON.stringify(built);
      const server = bundles.get(key) ?? (await fence.bundle(built));
      bundles.set(key, server);
      results.push({ kind: "edge", name, expected, ...(await ask(server, started, bindings)) });
    }
  } finally {
    await fence.close();
  }
  const summary = (["build", "runtime", "non_vercel", "edge"] as const).map((kind) => {
    const rows = results.filter((r) => r.kind === kind);
    return {
      kind,
      cases: rows.length,
      accepted: rows.filter((r) => r.accepted).length,
      violations: rows.filter((r) => r.accepted !== r.expected || r.leaked).length,
    };
  });
  return { summary, results };
}

if (import.meta.main) {
  const option = (name: string) => {
    const at = process.argv.indexOf(name);
    return at < 0 ? undefined : process.argv[at + 1];
  };
  const report = await runMatrix(resolve(option("--root") ?? "."));
  const out = option("--json");
  if (out) await Bun.write(out, JSON.stringify(report, null, 1) + "\n");
  for (const s of report.summary) {
    console.log(`${s.kind}: ${s.cases} cases, ${s.accepted} accepted, ${s.violations} violations`);
  }
  process.exit(report.summary.some((s) => s.violations) ? 1 : 0);
}
