/**
 * The app as Vercel gets it (scripts/build.mjs, VERCEL=1), for browser.py, plus broken copies:
 * each removes one protection from a temporary copy of the source. The source is not changed.
 * usage: node tests/first-login/build.mjs OUT STATUS.json [NAME... | --main | --before COMMIT]
 * STATUS.json comes from `supabase status -o json` of a disposable local stack.
 * --before takes the two screens from that commit: the page as it was before the repair.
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
import { promisify } from "node:util";

const LAYOUT = "src/routes/_authenticated/route.tsx";
const CREATE = "src/routes/_authenticated/onboarding.tsx";
const RULE = "src/lib/store-membership.ts";

/** name: [edits as [file, old, new], scenarios that must fail] */
const BROKEN = {
  decides_by_the_address: [
    [
      [
        LAYOUT,
        "useChildMatches({ select: (matches) => zoneOf(matches[0]?.routeId) })",
        'zoneOf("/_authenticated" + window.location.pathname)',
      ],
    ],
    ["first sign-in, phone 1", "first sign-in, desktop 1"],
  ],
  remembers_no_store_after_creating: [
    [[LAYOUT, '(read.result === "store" || read.zone === zone)', "true"]],
    ["first sign-in, phone 1"],
  ],
  layout_takes_a_failure_for_no_store: [
    [[LAYOUT, 'setRead({ zone, result: "failed" })', 'setRead({ zone, result: "none" })']],
    ["owner, store read: 503", "owner, store read: disconnected", "owner, user check: 503"],
  ],
  failed_reads_count_as_answers: [
    [[RULE, "  if (error) throw error;\n  return data;", "  void error;\n  return data;"]],
    ["create, owned stores read: 503", "create, owned stores read: disconnected"],
  ],
  a_hidden_profile_is_no_store: [
    [
      [RULE, '  if (!profile) throw new Error("profile is not readable");\n', ""],
      [
        RULE,
        '  return profile.tenant_id\n    ? { kind: "store"',
        '  return profile?.tenant_id\n    ? { kind: "store"',
      ],
    ],
    ["owner, store read: hidden"],
  ],
  waits_forever: [
    [[RULE, "withDeadline(read, READ_TIMEOUT_MS)", "read(new AbortController().signal)"]],
    ["owner, store read: silent", "create, owned stores read: silent"],
  ],
  a_server_in_trouble_means_signed_out: [
    [[RULE, "  return status >= 400 && status < 500 &&", "  return true ||\n    status < 500 &&"]],
    ["owner, user check: 503", "create, user check: 503"],
  ],
  creates_without_reading_the_profile_again: [
    [
      [
        CREATE,
        "const mine = await readMyStore(supabase);",
        `const session = (await supabase.auth.getSession()).data.session;
      const mine = (
        session ? { kind: "none", userId: session.user.id } : { kind: "signed_out" }
      ) as Awaited<ReturnType<typeof readMyStore>>;`,
      ],
    ],
    ["create, store read: 503", "create, user check: 503"],
  ],
  creates_without_looking_for_an_owned_store: [
    [[CREATE, "await readOwnedStoreId(supabase, mine.userId)", "null as string | null"]],
    ["an owned store the profile does not point to is linked", "create, owned stores read: 503"],
  ],
  says_nothing_when_linking_fails: [
    [[CREATE, "          if (linkError) throw linkError;\n", "          void linkError;\n"]],
    ["linking an owned store fails: said so, nothing created"],
  ],
  two_presses_run_twice: [
    [[CREATE, "    if (busy.current) return;\n", ""]],
    ["two presses in one tick send one create"],
  ],
};

const [target, status, ...only] = process.argv.slice(2);
if (!target || !status)
  throw new Error("usage: build.mjs OUT STATUS.json [NAME... | --main | --before COMMIT]");
const local = JSON.parse(readFileSync(status, "utf8"));
if (local.API_URL !== "http://127.0.0.1:54321")
  throw new Error("only a disposable local stack with its default loopback address");

// The deployment guard compares these at run time with the build, so serve.mjs reads them too.
const deployment = {
  VERCEL: "1",
  VERCEL_ENV: "development",
  MONGEZZ_DEPLOY_TARGET: "ci",
  VITE_SUPABASE_PROJECT_ID: "first-login-lab",
  VITE_SUPABASE_URL: local.API_URL,
  VITE_SUPABASE_PUBLISHABLE_KEY: local.ANON_KEY,
};
const root = process.cwd();
const out = path.resolve(target);
const run = promisify(execFile);
const git = (...args) => execFileSync("git", args, { cwd: root, encoding: "utf8" });
const before = only[0] === "--before" ? only[1] : null;
const names = before
  ? ["before"]
  : ["main", ...(only[0] === "--main" ? [] : Object.keys(BROKEN))].filter(
      (name) => !only.length || only[0] === "--main" || only.includes(name),
    );

async function make(name) {
  const copy = mkdtempSync(path.join(tmpdir(), "first-login-"));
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
    if (before)
      for (const file of [LAYOUT, CREATE])
        writeFileSync(path.join(copy, file), git("show", `${before}:${file}`));
    for (const [file, old, changed] of BROKEN[name]?.[0] ?? []) {
      const text = readFileSync(path.join(copy, file), "utf8");
      if (text.split(old).length !== 2)
        throw new Error(`${name}: ${file} changed; update the edit`);
      writeFileSync(
        path.join(copy, file),
        text.replace(old, () => changed),
      );
    }
    await run(process.execPath, ["scripts/build.mjs"], {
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
writeFileSync(path.join(out, "deployment.json"), JSON.stringify(deployment));
const queue = [...names];
await Promise.all(
  Array.from({ length: 4 }, async () => {
    while (queue.length) await make(queue.shift());
  }),
);
writeFileSync(
  path.join(out, "broken.json"),
  JSON.stringify(
    Object.fromEntries(names.filter((n) => BROKEN[n]).map((n) => [n, BROKEN[n][1]])),
    null,
    1,
  ) + "\n",
);
console.log(`built: ${names.join(", ")}`);
