import { mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { adaptLovableBuild } from "../../../config/lovable-build-adapter";
import { APPROVED_PRODUCTION_SUPABASE_TARGET } from "../../../config/supabase-build-config";

// The real server wrapper with a stub application entry, baked as the Lovable adapter bakes it and
// started with what a Lovable runtime may hold. No database, browser or network request.
const KEY = "sb_publishable_offline_contract_fixture";
const { url } = APPROVED_PRODUCTION_SUPABASE_TARGET;
const lovable = { SUPABASE_URL: url, SUPABASE_PUBLISHABLE_KEY: KEY };
const machine = { LOVABLE_SANDBOX: "1" };
const names = [
  "MONGEZZ_DEPLOY_TARGET",
  "VITE_SUPABASE_URL",
  "VITE_SUPABASE_PUBLISHABLE_KEY",
  "VITE_SUPABASE_PROJECT_ID",
  "SUPABASE_URL",
  "SUPABASE_PUBLISHABLE_KEY",
  "SUPABASE_PROJECT_ID",
  "SUPABASE_SERVICE_ROLE_KEY",
];

const directory = await mkdtemp(join(tmpdir(), "mongezz-lovable-runtime-"));
const snapshot = { ...process.env };
const originalError = console.error;

async function bundle(name: string, mode: string, onLovable: boolean | undefined) {
  const { env } = adaptLovableBuild(lovable, machine, { command: "build", mode });
  const define: Record<string, unknown> = {
    __MONGEZZ_BUILD_DEPLOY_TARGET__: env.MONGEZZ_DEPLOY_TARGET,
    __MONGEZZ_BUILD_SUPABASE_URL__: env.SUPABASE_URL,
    __MONGEZZ_BUILD_SUPABASE_PUBLISHABLE_KEY__: env.SUPABASE_PUBLISHABLE_KEY,
    __MONGEZZ_BUILD_SUPABASE_PROJECT_ID__: env.SUPABASE_PROJECT_ID,
    ...(onLovable === undefined ? {} : { __MONGEZZ_BUILD_ON_LOVABLE__: onLovable }),
  };
  const build = await Bun.build({
    entrypoints: ["src/server.ts"],
    target: "bun",
    define: Object.fromEntries(Object.entries(define).map(([k, v]) => [k, JSON.stringify(v)])),
    plugins: [
      {
        name: "offline-app-entry",
        setup(builder) {
          builder.onResolve({ filter: /^@tanstack\/react-start\/server-entry$/ }, () => ({
            path: "app-entry",
            namespace: "offline",
          }));
          builder.onLoad({ filter: /.*/, namespace: "offline" }, () => ({
            contents: `export default { fetch() { return Response.json({
              target: process.env.MONGEZZ_DEPLOY_TARGET, url: process.env.SUPABASE_URL,
              project: process.env.SUPABASE_PROJECT_ID }); } };`,
            loader: "js",
          }));
        },
      },
    ],
  });
  if (!build.success) throw new Error("offline server wrapper build failed");
  const path = join(directory, `${name}.mjs`);
  await Bun.write(path, build.outputs[0]);
  return (await import(path)).default;
}

try {
  const published = await bundle("published", "production", true);
  const preview = await bundle("preview", "development", true);
  const elsewhere = await bundle("elsewhere", "production", false);
  const unmarked = await bundle("unmarked", "production", undefined);
  type Values = Record<string, string>;
  const cases: Array<[string, { fetch: typeof fetch }, Values, Values, number]> = [
    ["published, process values", published, lovable, {}, 200],
    ["published, worker bindings", published, {}, lovable, 200],
    ["published, nothing", published, {}, {}, 500],
    ["published, no URL", published, { SUPABASE_PUBLISHABLE_KEY: KEY }, {}, 500],
    ["published, no key", published, { SUPABASE_URL: url }, {}, 500],
    [
      "published, other key",
      published,
      { ...lovable, SUPABASE_PUBLISHABLE_KEY: "sb_publishable_other" },
      {},
      500,
    ],
    [
      "published, other project",
      published,
      { ...lovable, SUPABASE_URL: "https://other.supabase.co" },
      {},
      500,
    ],
    ["published, other target", published, { ...lovable, MONGEZZ_DEPLOY_TARGET: "ci" }, {}, 500],
    ["published, conflicting binding", published, lovable, { SUPABASE_URL: "https://x.co" }, 500],
    ["preview, production values", preview, lovable, {}, 500],
    ["preview, nothing", preview, {}, {}, 500],
    ["not built on Lovable", elsewhere, lovable, {}, 500],
    ["no Lovable mark baked", unmarked, lovable, {}, 500],
  ];
  console.error = () => {}; // Expected rejections; never print runtime values.
  for (const [name, server, environment, bindings, expected] of cases) {
    for (const key of names) delete process.env[key];
    Object.assign(process.env, environment);
    const response = await (server.fetch as (...args: unknown[]) => Promise<Response>)(
      new Request("http://localhost:8080/"),
      bindings,
      {},
    );
    const seen = response.status === 200 ? JSON.stringify(await response.json()) : "";
    const project = APPROVED_PRODUCTION_SUPABASE_TARGET.projectId;
    const wanted = JSON.stringify({ target: "production", url, project });
    if (response.status !== expected || (expected === 200 && seen !== wanted)) {
      throw new Error(`Lovable runtime failed: ${name}: ${response.status} ${seen}`);
    }
  }
  console.log(`SEC_ENV_LOVABLE_RUNTIME_GREEN: ${cases.length} wrapper scenarios, no network`);
} finally {
  console.error = originalError;
  for (const key of names) {
    if (snapshot[key] === undefined) delete process.env[key];
    else process.env[key] = snapshot[key];
  }
  await rm(directory, { recursive: true, force: true });
}
