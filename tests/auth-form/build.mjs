/**
 * The app as Vercel gets it (scripts/build.mjs, VERCEL=1), for browser.py, plus broken copies:
 * each removes one protection of the sign-in form from a temporary copy. The source is not changed.
 * usage: node tests/auth-form/build.mjs OUT [--stack STATUS.json] [--before COMMIT]
 * --stack bakes in the public key of a disposable local stack; without it the key is a placeholder
 * and browser.py answers for the server. --before builds only the form as it was in that commit.
 * OUT must be new or empty. If a build fails, nothing is left in it.
 */
import { execFile, execFileSync } from "node:child_process";
import {
  cpSync,
  mkdirSync,
  mkdtempSync,
  readdirSync,
  readFileSync,
  rmSync,
  symlinkSync,
  writeFileSync,
} from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import process from "node:process";
import { parseArgs, promisify } from "node:util";

const FORM = "src/routes/auth.tsx";
const WAITS = ["<fieldset disabled={!interactive}", "<fieldset disabled={false}"];
const NAMES = [
  ['type="email"\n', 'type="email"\n                name="email"\n'],
  ['type="password"\n', 'type="password"\n                name="password"\n'],
];

/** name: [edits of the form as [old, new], scenarios that must fail] */
const BROKEN = {
  fields_have_names: [NAMES, ["before the script, fields enabled from outside, phone"]],
  does_not_wait_for_the_script: [
    [WAITS],
    ["before the script, Enter, phone", "before the script, click, desktop"],
  ],
  neither_waits_nor_drops_names: [
    [WAITS, ...NAMES],
    [
      "before the script, Enter, phone",
      "before the script, click, desktop",
      "before the script, filled by the browser, phone",
      "scripts blocked, phone",
      "JavaScript off, desktop",
    ],
  ],
  sent_to_the_app_in_a_body: [
    [WAITS, ...NAMES, ["<form onSubmit", '<form method="post" onSubmit']],
    ["before the script, Enter, desktop"],
  ],
  logs_the_whole_error: [
    [['console.error("auth error:", code || "no code")', 'console.error("auth error:", caught)']],
    ["sign-up refused with the email in the answer, phone"],
  ],
  says_nothing_without_javascript: [
    [["يحتاج تسجيل الدخول إلى JavaScript. فعّله في المتصفح ثم حدّث الصفحة.", ""]],
    ["JavaScript off, phone"],
  ],
};

const { values, positionals } = parseArgs({
  allowPositionals: true,
  options: { stack: { type: "string" }, before: { type: "string" } },
});
if (positionals.length !== 1)
  throw new Error("usage: build.mjs OUT [--stack STATUS.json] [--before COMMIT]");
const root = process.cwd();
const out = path.resolve(positionals[0]);
const names = values.before ? ["main"] : ["main", ...Object.keys(BROKEN)];
// The deployment guard compares these at run time with the build, so serve.mjs reads them too.
const deployment = {
  VERCEL: "1",
  VERCEL_ENV: "development",
  MONGEZZ_DEPLOY_TARGET: "ci",
  VITE_SUPABASE_PROJECT_ID: "auth-form-lab",
  VITE_SUPABASE_URL: "http://127.0.0.1:54321",
  VITE_SUPABASE_PUBLISHABLE_KEY: values.stack
    ? JSON.parse(readFileSync(values.stack, "utf8")).ANON_KEY
    : "auth-form-placeholder",
};
const git = (...args) => execFileSync("git", args, { cwd: root, encoding: "utf8" });

async function make(name) {
  const copy = mkdtempSync(path.join(tmpdir(), "auth-form-"));
  try {
    const files = git("ls-files", "-z", "--cached", "--others", "--exclude-standard").split("\0");
    for (const file of files.filter(Boolean))
      if (!/^(docs|changes|tests|supabase)\//.test(file))
        cpSync(path.join(root, file), path.join(copy, file));
    // A folder of links, not one link: each build writes its own caches into node_modules.
    mkdirSync(path.join(copy, "node_modules"));
    for (const item of readdirSync(path.join(root, "node_modules")))
      if (![".nitro", ".vite", ".cache"].includes(item))
        symlinkSync(path.join(root, "node_modules", item), path.join(copy, "node_modules", item));
    const form = path.join(copy, FORM);
    if (values.before) writeFileSync(form, git("show", `${values.before}:${FORM}`));
    for (const [old, changed] of BROKEN[name]?.[0] ?? []) {
      const text = readFileSync(form, "utf8");
      if (text.split(old).length !== 2) throw new Error(`${name}: the form changed; update ${old}`);
      writeFileSync(
        form,
        text.replace(old, () => changed),
      );
    }
    await promisify(execFile)(process.execPath, ["scripts/build.mjs"], {
      cwd: copy,
      maxBuffer: 1 << 26,
      env: { ...deployment, PATH: process.env.PATH, HOME: copy },
    });
    cpSync(path.join(copy, ".vercel/output"), path.join(out, name), { recursive: true });
  } finally {
    rmSync(copy, { recursive: true, force: true });
  }
}

mkdirSync(out, { recursive: true });
// A page or a broken.json of an earlier run would be tested as if it belonged to this one.
if (readdirSync(out).length) throw new Error("OUT is not empty: give a new folder");
writeFileSync(path.join(out, "deployment.json"), JSON.stringify(deployment));
const queue = [...names];
const failures = [];
await Promise.all(
  Array.from({ length: 4 }, async () => {
    // After a failure no build starts; those that run come to their end and remove their copies.
    while (queue.length && !failures.length)
      await make(queue.shift()).catch((error) => failures.push(error));
  }),
);
if (failures.length) {
  // OUT was empty, so everything in it is from this run.
  for (const item of readdirSync(out)) rmSync(path.join(out, item), { recursive: true });
  throw failures[0];
}
const plan = names.filter((name) => BROKEN[name]).map((name) => [name, BROKEN[name][1]]);
writeFileSync(path.join(out, "broken.json"), JSON.stringify(Object.fromEntries(plan)));
console.log(`built: ${names.join(", ")}`);
