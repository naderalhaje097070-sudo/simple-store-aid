/**
 * Broken copies of the long-list reads: each removes one protection from a temporary copy of the source.
 * The unit tests named for a copy must fail on it here; a page is built for browser.py --broken where
 * scenarios are named. The source is not changed.
 * usage: node tests/read-limit/broken.mjs OUT [--unit]      (--unit: no pages)
 */
import { execFile } from "node:child_process";
import {
  cpSync,
  mkdirSync,
  mkdtempSync,
  readFileSync,
  rmSync,
  symlinkSync,
  writeFileSync,
} from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import process from "node:process";
import { promisify } from "node:util";

const READER = "src/lib/read-all.ts";
const DB = "src/lib/db.ts";
const NOTICE = "src/features/shared/ListReadNotice.tsx";
const HOME = "src/features/home/HomeScreen.tsx";
const TEST = "tests/unit/read-all.test.ts";

const SIZES = "every row once, in order, at the sizes around the limit, newest first true";
const ONE_MOMENT = "rows written in one moment are neither skipped nor repeated between pages";
const ANY_LIMIT = "the limit is not assumed: any limit of the server gives the whole list";
const ADDED = "a row added during the read is in the answer, newest first true";
const LATE = "a row that is written late with an earlier time is not lost";
const CHANGED = "a row changed after its page was read is answered as it is now";
const MANY = "one change of many rows, half of them already read, is noticed behind later changes";
const REMOVED = "a removed row is not in the answer, also when another is added at the same time";
const NEVER_STILL =
  "a list that never holds still is refused after three reads, never returned in part";
const FAILED_PAGE = "a failed page fails the whole read, whichever page it is";
const NO_COUNT = "without a count, or with rows announced and none given, there is no list";
const GIVEN_UP = "a read that was given up sends no further request";
const REMOVED_INVOICE =
  "an invoice that is removed at any point of the read of its lines is refused, never without a cost";
const OTHER_NUMBER = "no lines, fewer or more lines than the invoice had are refused";
const LATER_LINES = "lines that change after they were read are noticed by the look at the invoice";
const CHANGED_INVOICE = "an invoice that is changed while its lines are read is refused";
const NO_LOOK = "a failed look at the invoice, or one without an answer, fails the read";

const LONG = "1001 rows in every list: phone, database and saved report agree";
const SMALL = "a small shop: one request for each list, and the newest invoices on the home screen";
const SALE = "a sale while the invoices are read";
const COLLECTED = "a debt on the first page is collected while the second is read";
const DELETED = "an invoice on the first page is deleted while the second is read";
const MONEY_PAGE =
  "a later page of a money list fails: no figure from the part that was read, then a retry is whole";
const LIST_PAGE =
  "a later page of products or customers fails: said on the screen, not an empty list, then a retry is whole";
const RESTLESS = "invoices that change during every read are not shown as a figure";
const GONE_BEFORE =
  "a long invoice is deleted before its lines are read: no profit from it, then a retry is whole";
const GONE_BETWEEN =
  "a long invoice is deleted between two pages of its lines: no profit from it, then a retry is whole";
const LINES = "an invoice with more lines than the limit: its whole cost is in the profit";

/** name: { edits: [file, old, new], unit: tests that must fail, page: scenarios that must fail } */
const BROKEN = {
  only_the_first_page: {
    edits: [[READER, "    if (page.count === rows.length) return rows;", "    return rows;"]],
    unit: [SIZES],
    page: [LONG],
  },
  the_limit_is_assumed: {
    edits: [[READER, "while (page.data.length < page.count)", "while (page.data.length === 1000)"]],
    unit: [ANY_LIMIT],
  },
  time_alone_orders_the_rows: {
    edits: [
      [READER, '      .order("id", { ascending })\n', ""],
      [READER, ",id.gt.${last.id}`", "`"],
      [READER, ",id.lt.${last.id}`", "`"],
    ],
    unit: [ONE_MOMENT],
    page: [LONG],
  },
  no_check_after_the_pages: {
    edits: [[READER, "now.count === rows.length &&", "true ||"]],
    unit: [ADDED, LATE, CHANGED, MANY, REMOVED, NEVER_STILL],
    page: [SALE, COLLECTED, DELETED, RESTLESS],
  },
  only_the_number_is_checked: {
    edits: [[READER, "now.data.every((row) => seen.get(row.id) === row[list.changed])", "true"]],
    unit: [CHANGED, MANY, REMOVED],
    page: [COLLECTED],
  },
  the_number_is_not_checked: {
    edits: [[READER, "      now.count === rows.length &&\n", ""]],
    unit: [LATE, REMOVED],
    page: [DELETED],
  },
  the_last_read_is_good_enough: {
    edits: [
      [
        READER,
        '  throw new IncompleteReadError("The list kept changing while it was read");',
        "  return (await ask(list.query())).data;",
      ],
    ],
    unit: [NEVER_STILL],
    page: [RESTLESS],
  },
  a_failed_page_ends_the_list: {
    // The check after the pages would notice it, so it is taken away too.
    edits: [
      [READER, "    if (error) throw error;", "    if (error) return { data: [], count: 0 };"],
      [READER, "now.count === rows.length &&", "true ||"],
    ],
    unit: [FAILED_PAGE],
    page: [MONEY_PAGE, LIST_PAGE],
  },
  a_missing_count_is_the_end: {
    edits: [
      [
        READER,
        '    if (!data || count === null || !(count >= data.length))\n      throw new IncompleteReadError("The server did not count the rows");\n    return { data, count };',
        "    return { data: data ?? [], count: count || (data?.length ?? 0) };",
      ],
    ],
    unit: [NO_COUNT],
  },
  goes_on_after_it_was_given_up: {
    edits: [
      [
        READER,
        "      .abortSignal(list.signal);",
        "      .abortSignal(new AbortController().signal);",
      ],
    ],
    unit: [GIVEN_UP],
  },
  long_invoices_stay_cut: {
    edits: [[DB, "if (r.order_items.length !== r.lines[0]?.count)", "if (r.lines.length > 1)"]],
    page: [LINES],
  },
  a_removed_invoice_keeps_its_total: {
    edits: [
      [
        READER,
        "  const { data, error } = await again();\n",
        "  if (lines) return lines;\n  const { data, error } = await again();\n",
      ],
    ],
    unit: [REMOVED_INVOICE, OTHER_NUMBER, LATER_LINES, CHANGED_INVOICE, NO_LOOK],
    page: [GONE_BEFORE, GONE_BETWEEN],
  },
  only_the_number_of_lines_is_checked: {
    edits: [
      [READER, "    now?.updated_at !== invoice.updated_at ||\n    now.lines", "    now?.lines"],
    ],
    unit: [CHANGED_INVOICE],
  },
  only_a_change_of_the_invoice_is_checked: {
    edits: [
      [
        READER,
        "    now.lines[0]?.count !== lines.length ||\n    invoice.lines[0]?.count !== lines.length\n",
        "    false\n",
      ],
    ],
    unit: [OTHER_NUMBER, LATER_LINES],
  },
  the_invoice_is_not_compared_with_before: {
    edits: [[READER, " ||\n    invoice.lines[0]?.count !== lines.length", ""]],
    unit: [OTHER_NUMBER],
  },
  a_failed_look_is_ignored: {
    edits: [
      [
        READER,
        "await again();\n  if (error) throw error;",
        "await again();\n  if (error) return lines;",
      ],
    ],
    unit: [NO_LOOK],
  },
  the_last_of_the_list_is_called_newest: {
    edits: [[HOME, "invoices.slice(0, 3)", "invoices.slice(-3).reverse()"]],
    page: [SMALL],
  },
  a_failed_list_looks_empty: {
    edits: [[NOTICE, "  if (failed.length)\n", "  if (failed.length > lists.length)\n"]],
    page: [LIST_PAGE],
  },
};

const [target, option] = process.argv.slice(2);
if (!target) throw new Error("usage: node tests/read-limit/broken.mjs OUT [--unit]");
const out = path.resolve(target);
const root = process.cwd();
const run = promisify(execFile);
mkdirSync(out, { recursive: true });

async function unit(copy) {
  const { stderr } = await run("bun", ["test", "--timeout", "5000", TEST], { cwd: copy }).catch(
    (error) => error,
  );
  return {
    ran: Number(stderr.match(/^Ran (\d+) tests/m)?.[1] ?? 0),
    failed: [...stderr.matchAll(/^\(fail\) (.+?)(?: \[[\d.]+m?s\])?$/gm)].map((m) => m[1]),
  };
}

async function make(name, { edits, unit: tests, page }) {
  const copy = mkdtempSync(path.join(tmpdir(), "broken-reads-"));
  try {
    for (const item of ["src", "public", "tests/c5-journey", TEST, "package.json", "tsconfig.json"])
      cpSync(path.join(root, item), path.join(copy, item), { recursive: true });
    symlinkSync(path.join(root, "node_modules"), path.join(copy, "node_modules"));
    for (const [file, before, after] of edits) {
      const text = readFileSync(path.join(copy, file), "utf8");
      if (text.split(before).length !== 2)
        throw new Error(`${name}: ${file} changed; update the edit`);
      writeFileSync(
        path.join(copy, file),
        text.replace(before, () => after),
      );
    }
    const result = { name, ok: true };
    if (tests) {
      const { ran, failed } = await unit(copy);
      const missed = tests.filter((test) => !failed.includes(test));
      Object.assign(result, { ran, failed, missed, ok: ran === ALL && missed.length === 0 });
    }
    if (page && option !== "--unit")
      await run(process.execPath, ["tests/c5-journey/build.mjs", path.join(out, name)], {
        cwd: copy,
      });
    return result;
  } finally {
    rmSync(copy, { recursive: true, force: true });
  }
}

const real = await unit(root);
const ALL = real.ran;
if (!ALL || real.failed.length)
  throw new Error(`the real source fails its own tests: ${real.failed}`);
const queue = Object.entries(BROKEN);
const results = [];
await Promise.all(
  Array.from({ length: 4 }, async () => {
    while (queue.length) results.push(await make(...queue.shift()));
  }),
);
const pages = Object.entries(BROKEN).filter(([, { page }]) => page);
writeFileSync(
  path.join(out, "broken.json"),
  JSON.stringify(Object.fromEntries(pages.map(([name, { page }]) => [name, page])), null, 1) + "\n",
);
writeFileSync(
  path.join(out, "broken-unit.json"),
  JSON.stringify({ ran: ALL, results }, null, 1) + "\n",
);
for (const r of results)
  if (r.failed)
    console.log(r.ok ? "CAUGHT" : "MISSED", r.name, "by", r.failed.length, r.missed.join(" | "));
console.log(option === "--unit" ? "no pages built" : `${pages.length} broken pages built`);
process.exit(results.every((r) => r.ok) ? 0 : 1);
