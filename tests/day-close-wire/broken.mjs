/**
 * Broken copies of the page for browser.py --broken: each removes one protection from a
 * temporary copy of the source and is built like the real page. The source is not changed.
 * usage: node tests/day-close-wire/broken.mjs OUT [NAME... | --midnight | --late | --toast]
 * --late is not broken: every function reply reaches the page 400 ms after the harness has
 * recorded it. journey.py must still pass on it, so the journey may not race the page.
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

const APP = "src/routes/_authenticated/app.tsx";
const DB = "src/lib/db.ts";
const OPERATION = "src/lib/day-close-operation.ts";
const HOOK = "src/features/day-close/useDayCloseAttempt.ts";
const SEND = `      return executeDayClose(window.localStorage, key, input, (request, signal) =>
        rpcClient.rpc("close_day_for_date", request).abortSignal(signal),
      );`;
const LOST_BEFORE =
  "request lost before saving: not called failed, blocked until approved, then saved once";
const LOST_AFTER =
  "reply lost after saving: shown as saved only after reading that day, across screens and reload";
const LOST_MIDNIGHT =
  "lost after saving, then midnight: the attempted day is checked, not the new one";
const MALFORMED = "malformed, wrong-day and error replies are never success and never resent";

/** name: [edits as [file, old, new], scenarios that must fail] */
const BROKEN = {
  falls_back_to_the_old_function: [
    [
      [
        DB,
        SEND,
        `      return executeDayClose(window.localStorage, key, input, async (request, signal) => {
        const reply = await rpcClient.rpc("close_day_for_date", request).abortSignal(signal);
        return reply.status === 404 ? rpcClient.rpc("close_day" as never, {} as never) : reply;
      });`,
      ],
    ],
    ["the dated function is missing: refused plainly, the old function is never called"],
  ],
  trusts_any_reply_without_error: [
    [
      [
        OPERATION,
        "    return reply.status === 200 &&",
        "    return true ||\n      reply.status === 200 &&",
      ],
    ],
    [MALFORMED],
  ],
  accepts_another_saved_day: [
    [[OPERATION, "      saved.closed_for === day &&", "      isStoreDay(saved.closed_for) &&"]],
    [MALFORMED],
  ],
  sends_again_by_itself: [
    [
      [
        DB,
        SEND,
        `      const send = () => executeDayClose(window.localStorage, key, { ...input, retryUnconfirmed: true }, (request, signal) =>
        rpcClient.rpc("close_day_for_date", request).abortSignal(signal),
      );
      return send().catch(send);`,
      ],
    ],
    [LOST_BEFORE, LOST_AFTER],
  ],
  waits_offline_and_sends_later: [
    [
      [
        DB,
        `    networkMode: "always",
    retry: false,
    mutationFn: async (input: DayCloseInput)`,
        `    mutationFn: async (input: DayCloseInput)`,
      ],
    ],
    ["offline press: nothing is sent, not even after the connection returns"],
  ],
  forgets_the_attempt_on_reload: [
    [
      [HOOK, "    void reload();\n    const update", "    const update"],
      [HOOK, "setTimeout(update, 0);", ""],
    ],
    [LOST_BEFORE, LOST_AFTER],
  ],
  closing_is_not_blocked: [
    [
      [HOOK, "      return !open || (", "      return true || !open || ("],
      [
        OPERATION,
        "earlier !== null && (earlier !== day || !input.retryUnconfirmed)",
        "earlier === ''",
      ],
    ],
    [LOST_BEFORE, LOST_MIDNIGHT, MALFORMED],
  ],
  checks_today_instead_of_the_attempted_day: [
    [
      [
        DB,
        '          .eq("closed_for", day)',
        '          .eq("closed_for", String((server.data as { today: string }).today))',
      ],
    ],
    [LOST_MIDNIGHT],
  ],
  trusts_an_incomplete_check: [
    [
      [
        HOOK,
        "        // Still unresolved: a failed read proves nothing.",
        '        next = { ...next, status: "elsewhere", serverDay: day };',
      ],
    ],
    ["a failed check proves nothing: blocked, not saved and not missing", LOST_MIDNIGHT],
  ],
  a_refusal_settles_the_earlier_attempt: [
    [
      [OPERATION, '(outcome !== "unconfirmed" && earlier === null)', 'outcome !== "unconfirmed"'],
      [
        OPERATION,
        "DayCloseRefusedError(outcome, earlier !== null)",
        "DayCloseRefusedError(outcome, false)",
      ],
      [
        APP,
        "        if (error instanceof DayCloseRefusedError) {",
        "        if (error instanceof DayCloseRefusedError) {\n          closeAttempt.clear();",
      ],
    ],
    ["a refused repeat does not settle the first attempt, which had been saved late"],
  ],
  a_refusal_needs_no_new_review: [
    [[APP, "reviewedDay !== p.todayKey || p.closeRefusal !== null", "reviewedDay !== p.todayKey"]],
    ["slow device clock: the server refuses, then a new review saves the new day"],
  ],
  no_lock_while_sending: [
    [
      [APP, "      if (closeDayLock.current) throw new DayCloseBusyError();\n", ""],
      [
        OPERATION,
        "earlier !== null && (earlier !== day || !input.retryUnconfirmed)",
        "earlier === ''",
      ],
    ],
    ["presses in one tick and repeated clicks send one close"],
  ],
  moves_a_person_who_left_the_screen: [
    [[APP, "                  if (shown.current) p.back();", "                  p.back();"]],
    ["the person moved to another screen before the reply: told there, not moved"],
  ],
};

/** For tests/day-close-midnight/browser.py, which moves the device clock past midnight. */
const MIDNIGHT = {
  sends_the_day_of_the_press: [
    [
      [
        APP,
        "closeDayAsync({ expectedDate: reviewedDay })",
        "closeDayAsync({ expectedDate: tenantTodayKey(tenantTz) })",
      ],
      [APP, "        requireSameStoreDay(input.expectedDate, todayKey);\n", ""],
    ],
  ],
};

/** For journey.py. */
const LATE = {
  late_replies: [
    [
      [
        "tests/c5-journey/client.ts",
        "      return reply;",
        "      if (call) await new Promise((done) => setTimeout(done, 400));\n      return reply;",
      ],
    ],
  ],
};

/** For tests/toast-timer/browser.py: the messages at the bottom of the page. */
const CLEAR = "    clearTimeout(toastTimer.current);\n";
const START = "    toastTimer.current = setTimeout(() => setToast(null), 2000);";
const AFTER_ANOTHER = [
  "a return, then an expense 1.8 s later: its message keeps its own two seconds, phone",
  "a return, then an expense 1.8 s later: its message keeps its own two seconds, desktop",
  "a message 0.4 s after another one replaces it and keeps its own two seconds",
  "three messages in a row: only the last one decides when it goes",
  "the same message twice: two seconds from the second one",
];
const ALONE = "unchanged: one message alone goes after two seconds";
const LATER = "unchanged: a message after the first one is gone keeps two seconds";
const TOAST = {
  // What the page did before TOAST-TIMER-01.
  the_timer_before_hides_the_next_message: [[[APP, CLEAR, ""]], AFTER_ANOTHER],
  forgets_its_timer_when_drawn_again: [
    [
      [
        APP,
        "const toastTimer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);",
        "const toastTimer: { current?: ReturnType<typeof setTimeout> } = {};",
      ],
    ],
    AFTER_ANOTHER,
  ],
  only_the_first_message_starts_a_timer: [
    [
      [APP, CLEAR, ""],
      [APP, START, START.replace(" = ", " ??= ")],
    ],
    [...AFTER_ANOTHER, LATER],
  ],
  never_hides_a_message: [[[APP, START, ""]], [...AFTER_ANOTHER, ALONE, LATER]],
  hides_after_one_and_a_half_seconds: [
    [[APP, START, START.replace("2000", "1500")]],
    [...AFTER_ANOTHER, ALONE, LATER],
  ],
  hides_after_three_seconds: [
    [[APP, START, START.replace("2000", "3000")]],
    [...AFTER_ANOTHER, ALONE, LATER],
  ],
};

const [target, ...rest] = process.argv.slice(2);
const midnight = rest[0] === "--midnight";
const late = rest[0] === "--late";
const toast = rest[0] === "--toast";
const only = midnight || late || toast ? [] : rest;
if (!target)
  throw new Error(
    "usage: node tests/day-close-wire/broken.mjs OUT [NAME... | --midnight | --late | --toast]",
  );
const set = midnight ? MIDNIGHT : late ? LATE : toast ? TOAST : BROKEN;
const builder = midnight ? "tests/app-financial-read" : "tests/c5-journey";
const out = path.resolve(target);
const root = process.cwd();
const run = promisify(execFile);
mkdirSync(out, { recursive: true });
const names = Object.keys(set).filter((name) => !only.length || only.includes(name));

async function make(name) {
  const copy = mkdtempSync(path.join(tmpdir(), "broken-page-"));
  try {
    for (const item of ["src", "public", builder, "package.json", "tsconfig.json"])
      cpSync(path.join(root, item), path.join(copy, item), { recursive: true });
    symlinkSync(path.join(root, "node_modules"), path.join(copy, "node_modules"));
    for (const [file, before, after] of set[name][0]) {
      const full = path.join(copy, file);
      const text = readFileSync(full, "utf8");
      if (text.split(before).length !== 2)
        throw new Error(`${name}: ${file} changed; update the edit`);
      writeFileSync(
        full,
        text.replace(before, () => after),
      );
    }
    await run(process.execPath, [`${builder}/build.mjs`, path.join(out, name)], {
      cwd: copy,
    });
  } finally {
    rmSync(copy, { recursive: true, force: true });
  }
}
const queue = [...names];
await Promise.all(
  Array.from({ length: 4 }, async () => {
    while (queue.length) await make(queue.shift());
  }),
);
writeFileSync(
  path.join(out, "broken.json"),
  JSON.stringify(Object.fromEntries(names.map((name) => [name, set[name][1] ?? []])), null, 1) +
    "\n",
);
console.log(`${names.length} broken pages built`);
