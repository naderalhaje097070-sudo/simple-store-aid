// Runs the two build commands Lovable runs, on a simulated Lovable machine (only its marker and the
// values named here), then asks the built server itself for the sign-in page. Public production
// identity, a fixture key and no network. Writes dist/, which is ignored by Git.
import { spawnSync } from "node:child_process";
import { existsSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const source = readFileSync("config/supabase-build-config.ts", "utf8");
const url = source.match(/https:\/\/[a-z]{20}\.supabase\.co/)[0];
const key = "sb_publishable_offline_contract_fixture";
const machine = { LOVABLE_SANDBOX: "1" };
const values = { SUPABASE_URL: url, SUPABASE_PUBLISHABLE_KEY: key };
const browserValues = { VITE_SUPABASE_URL: url, VITE_SUPABASE_PUBLISHABLE_KEY: key };
const preview = ["--mode", "development"];
const required = "SEC_ENV_CONFIG_ERROR: MONGEZZ_DEPLOY_TARGET is required";
const missing = "SEC_ENV_CONFIG_ERROR: missing explicit Supabase configuration";
const markerFile = ".env.lovable-marker";

const cases = [
  ["publish, no values", [], machine, missing],
  ["publish, not a Lovable machine", [], values, required],
  ["preview, not a Lovable machine", preview, values, required],
  ["marker only in an env file", ["--mode", "lovable-marker"], values, required],
  ["preview, no values", preview, machine, "offline"],
  ["preview, production values", preview, { ...machine, ...values, ...browserValues }, "offline"],
  ["publish, server names", [], { ...machine, ...values }, "production"],
  ["publish, browser names", [], { ...machine, ...browserValues }, "production"],
];

const run = (args, env) => {
  const { PATH, HOME } = process.env;
  const child = spawnSync("node", args, { env: { PATH, HOME, ...env }, encoding: "utf8" });
  return { status: child.status, output: child.stdout + child.stderr };
};
const request = `
  globalThis.fetch = () => { throw new Error("network"); };
  const { default: server } = await import("./dist/server/index.mjs");
  const context = { waitUntil() {} };
  const response = await server.fetch(new Request("http://localhost/auth"), {}, context);
  console.log("STATUS", response.status, (await response.text()).includes('type="email"'));
  process.exit(0);`;
const ask = (env) =>
  run(["--input-type=module", "-e", request], env).output.match(/STATUS (.*)/)?.[1] ?? "no answer";

for (const file of [".env", ".env.local", ".env.development", ".env.production", markerFile]) {
  if (existsSync(file)) throw new Error(`${file} would change this test; run it in a clean clone`);
}
const only = process.argv[2] ?? "";
let ran = 0;
writeFileSync(markerFile, "LOVABLE_SANDBOX=1\n");
try {
  for (const [name, args, env, expected] of cases.filter(([name]) => name.startsWith(only))) {
    rmSync("dist", { recursive: true, force: true });
    const { status, output } = run(["scripts/build.mjs", ...args], env);
    const fail = (why) => {
      throw new Error(`Lovable build failed: ${name}: ${why}\n${output.slice(-2000)}`);
    };
    if (expected.startsWith("SEC_ENV")) {
      if (status === 0) fail("was accepted");
      if (!output.includes(expected)) fail("refused for another reason");
    } else {
      if (status !== 0) fail(`exit ${status}`);
      const browser = readdirSync("dist/client", { recursive: true, withFileTypes: true })
        .filter((file) => file.isFile() && file.name.endsWith(".js"))
        .map((file) => readFileSync(join(file.parentPath, file.name), "utf8"))
        .join("\n");
      const found = [url, key, "http://127.0.0.1:9"].map((text) => browser.includes(text));
      const production = expected === "production";
      if (found.join() !== [production, production, !production].join()) fail(`browser: ${found}`);
      const answers = [ask(values), ask({ ...values, SUPABASE_PUBLISHABLE_KEY: "other" }), ask({})];
      const wanted = [production ? "200 true" : "500 false", "500 false", "500 false"];
      if (answers.join() !== wanted.join()) fail(`server: ${answers.join(" | ")}`);
    }
    ran += 1;
    console.log(`  ${name}: ${expected}`);
  }
} finally {
  rmSync(markerFile, { force: true });
}
if (!only && ran !== 8) throw new Error("A Lovable build case is missing");
if (!ran) throw new Error("No such case");
console.log(`SEC_ENV_LOVABLE_BUILD_GREEN: ${ran} builds`);
