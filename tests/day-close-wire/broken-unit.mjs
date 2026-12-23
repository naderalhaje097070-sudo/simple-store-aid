/**
 * Broken copies of day-close-operation.ts against its unit test; every copy must fail.
 * Plain Node 22.18 or later, no node_modules:  node tests/day-close-wire/broken-unit.mjs [OUT.json]
 */
import { spawnSync } from "node:child_process";
import { cpSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import process from "node:process";

const SOURCE = "src/lib/day-close-operation.ts";
const TEST = "tests/unit/day-close-operation.test.ts";
const BROKEN = {
  none_the_real_source: null,
  day_of_the_reply_not_compared: ["      saved.closed_for === day &&\n", ""],
  money_not_checked: ["MONEY.every((name) => Number.isFinite(saved[name]))", "true"],
  status_not_checked: ["reply.status === 200 &&\n      saved?.success", "saved?.success"],
  refusal_detail_not_compared: ["      detail.expected_date === day &&\n", ""],
  unknown_error_is_a_refusal: [
    'if (message !== "expected_date_mismatch") return "unconfirmed";',
    'if (message !== "expected_date_mismatch") return { reason: "forbidden" };',
  ],
  attempt_not_recorded: ["if (earlier === null) saveAttempt(store, key, day);", ""],
  earlier_attempt_ignored: [
    "earlier !== null && (earlier !== day || !input.retryUnconfirmed)",
    'earlier === ""',
  ],
  another_day_may_follow: [
    "(earlier !== day || !input.retryUnconfirmed)",
    "!input.retryUnconfirmed",
  ],
  refused_repeat_settles_the_first: [
    '(outcome !== "unconfirmed" && earlier === null)',
    'outcome !== "unconfirmed"',
  ],
  unconfirmed_is_forgotten: [
    "else saveAttempt(store, key, day);",
    "else forgetDayCloseAttempt(store, key);",
  ],
  no_deadline: ['          reject(new Error("timeout"));\n', ""],
  check_accepts_another_store: [" || row.tenant_id !== tenantId", ""],
  check_accepts_another_day: ["row.closed_for !== day || ", ""],
  check_ignores_a_failed_read: [
    "rows.error || rows.status !== 200 || !Array.isArray(rows.data) || ",
    "Array.isArray(rows.data) && ",
  ],
};
const source = readFileSync(SOURCE, "utf8");
const results = Object.entries(BROKEN).map(([name, edit]) => {
  const copy = mkdtempSync(path.join(tmpdir(), "broken-unit-"));
  try {
    for (const dir of ["src/lib", "tests/unit"])
      mkdirSync(path.join(copy, dir), { recursive: true });
    writeFileSync(path.join(copy, "package.json"), '{"type":"module"}');
    cpSync(TEST, path.join(copy, TEST));
    if (edit && source.split(edit[0]).length !== 2)
      throw new Error(`${name}: source changed; update the edit`);
    writeFileSync(path.join(copy, SOURCE), edit ? source.replace(edit[0], () => edit[1]) : source);
    const run = spawnSync(
      process.execPath,
      ["--test", "--test-timeout=5000", "--test-reporter=tap", TEST],
      {
        cwd: copy,
        encoding: "utf8",
      },
    );
    const failed = [...run.stdout.matchAll(/^not ok \d+ - (.+)$/gm)].map((m) => m[1]);
    const loaded = /^(not )?ok \d+ - only an exact confirmation/m.test(run.stdout);
    return {
      name,
      exit: run.status,
      failed,
      ok: loaded && (edit ? failed.length > 0 : run.status === 0),
    };
  } finally {
    rmSync(copy, { recursive: true, force: true });
  }
});
const report = {
  node: process.version,
  passed: results.filter((r) => r.ok).length,
  total: results.length,
  results,
};
if (process.argv[2]) writeFileSync(process.argv[2], JSON.stringify(report, null, 1) + "\n");
for (const r of results)
  console.log(r.ok ? "OK  " : "BAD ", r.name, "->", r.failed.join(" | ") || "all pass");
console.log(`${report.passed}/${report.total}`);
process.exit(report.passed === report.total ? 0 : 1);
