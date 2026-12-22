// Runs with `bun test` and with plain Node (22.18 or later), without node_modules:
//   node --test tests/unit/day-close-operation.test.ts
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  DayCloseNotSentError,
  DayCloseRefusedError,
  DayCloseUnconfirmedError,
  executeDayClose,
  isStoreDay,
  readDayCloseCheck,
  readDayCloseReply,
  type DayCloseReply,
} from "../../src/lib/day-close-operation.ts";

const DAY = "2026-12-21";
const NEXT = "2026-12-22";
const KEY = "attempt";
const SAVED = {
  success: true,
  closed_for: DAY,
  timezone: "Africa/Tripoli",
  sales: 440.35,
  collected: 150.1,
  expenses: 12.35,
  realized_profit: 95.05,
  customer_debts: 1199,
  unsettled_custody: 20,
};
const DETAIL = {
  expected_date: DAY,
  server_date: NEXT,
  transaction_date: NEXT,
  timezone: "Africa/Tripoli",
  saved: false,
};
const ok = (data: unknown): DayCloseReply => ({ data, error: null, status: 200 });
const failed = (
  status: number,
  code: string,
  message: string,
  details?: unknown,
): DayCloseReply => ({ data: null, error: { code, message, details }, status });
const mismatch = failed(400, "P0001", "expected_date_mismatch", JSON.stringify(DETAIL));

function memory(day?: string) {
  const values = new Map<string, string>(day ? [[KEY, day]] : []);
  return {
    values,
    getItem: (key: string) => values.get(key) ?? null,
    setItem: (key: string, value: string) => void values.set(key, value),
    removeItem: (key: string) => void values.delete(key),
  };
}
async function attempt(
  store: ReturnType<typeof memory>,
  answer: () => DayCloseReply | Promise<DayCloseReply>,
  input = {},
  timeout?: number,
) {
  const sent: unknown[] = [];
  const result = await executeDayClose(
    store,
    KEY,
    { expectedDate: DAY, ...input },
    async (request) => {
      sent.push(request);
      assert.equal(store.values.get(KEY), DAY, "the attempt is recorded before it is sent");
      return answer();
    },
    timeout,
  ).then(
    (value) => ({ value, error: undefined }),
    (error: unknown) => ({ value: undefined, error }),
  );
  return { ...result, sent, kept: store.values.get(KEY) };
}

test("only an exact confirmation of the sent day is success", () => {
  assert.equal(readDayCloseReply(DAY, ok(SAVED)), "saved");
  const bad: unknown[] = [null, undefined, [], [SAVED], "ok", true, {}];
  for (const key of Object.keys(SAVED)) {
    const { [key as keyof typeof SAVED]: _, ...rest } = SAVED;
    bad.push(rest, { ...SAVED, [key]: null });
  }
  bad.push({ ...SAVED, success: "true" }, { ...SAVED, success: false }, { ...SAVED, timezone: "" });
  bad.push({ ...SAVED, closed_for: NEXT }, { ...SAVED, closed_for: `${DAY}T00:00:00` });
  bad.push({ ...SAVED, sales: "440.35" }, { ...SAVED, collected: NaN });
  for (const data of bad)
    assert.equal(readDayCloseReply(DAY, ok(data)), "unconfirmed", JSON.stringify(data));
  for (const status of [0, 201, 204, 302])
    assert.equal(readDayCloseReply(DAY, { ...ok(SAVED), status }), "unconfirmed");
});

test("only an exact refusal of the sent day is a refusal", () => {
  assert.deepEqual(readDayCloseReply(DAY, mismatch), { reason: "date_changed", serverDay: NEXT });
  for (const details of [
    undefined,
    "",
    "not json",
    "null",
    { ...DETAIL, saved: true },
    { ...DETAIL, saved: undefined },
    { ...DETAIL, expected_date: NEXT },
    { ...DETAIL, server_date: "soon" },
    { ...DETAIL, transaction_date: null },
  ])
    assert.equal(
      readDayCloseReply(DAY, failed(400, "P0001", "expected_date_mismatch", details)),
      "unconfirmed",
      JSON.stringify(details),
    );
  for (const reply of [
    { ...mismatch, status: 500 },
    { ...mismatch, status: 0 },
    failed(400, "P0001", "something else"),
    failed(500, "57014", "statement timeout"),
    failed(500, "55P03", "lock timeout"),
    failed(503, "PGRST001", "no database"),
    failed(404, "", "not found"),
    failed(0, "", "TypeError: Failed to fetch"),
  ])
    assert.equal(readDayCloseReply(DAY, reply), "unconfirmed", reply.error?.message);
  for (const reply of [
    failed(400, "P0001", "forbidden_role"),
    failed(400, "P0001", "forbidden_tenant"),
    failed(403, "42501", "account_inactive"),
    failed(401, "42501", "permission denied"),
  ])
    assert.deepEqual(readDayCloseReply(DAY, reply), { reason: "forbidden" });
  for (const code of ["PGRST202", "42883"])
    assert.deepEqual(readDayCloseReply(DAY, failed(404, code, "missing")), {
      reason: "unavailable",
    });
});

test("a confirmed close sends the reviewed day once and leaves nothing pending", async () => {
  const plain = await attempt(memory(), () => ok(SAVED));
  assert.deepEqual(plain.sent, [{ p_expected_date: DAY }]);
  assert.deepEqual([plain.value, plain.kept], [{ closedFor: DAY }, undefined]);
  const noted = await attempt(memory(), () => ok(SAVED), { note: "x" });
  assert.deepEqual(noted.sent, [{ p_expected_date: DAY, p_note: "x" }]);
});

test("an unproven result is kept with its day and never sent again", async () => {
  for (const answer of [
    () => ok({}),
    () => ok({ ...SAVED, closed_for: NEXT }),
    () => failed(500, "57014", "timeout"),
    () => Promise.reject(new TypeError("Failed to fetch")),
  ]) {
    const r = await attempt(memory(), answer);
    assert.ok(r.error instanceof DayCloseUnconfirmedError);
    assert.deepEqual([r.sent.length, r.kept], [1, DAY]);
  }
});

test("a reply that never comes ends as unconfirmed and aborts the request", async () => {
  let signal: AbortSignal | undefined;
  const store = memory();
  await assert.rejects(
    executeDayClose(
      store,
      KEY,
      { expectedDate: DAY },
      (_, s) => {
        signal = s;
        return new Promise(() => {});
      },
      20,
    ),
    DayCloseUnconfirmedError,
  );
  assert.deepEqual([signal?.aborted, store.values.get(KEY)], [true, DAY]);
});

test("a first refusal leaves nothing pending; a refused repeat keeps the earlier attempt", async () => {
  const first = await attempt(memory(), () => mismatch);
  assert.ok(first.error instanceof DayCloseRefusedError);
  assert.deepEqual([first.error.earlierUnresolved, first.kept], [false, undefined]);
  for (const reply of [mismatch, failed(404, "PGRST202", "missing")]) {
    const again = await attempt(memory(DAY), () => reply, { retryUnconfirmed: true });
    assert.ok(again.error instanceof DayCloseRefusedError);
    assert.deepEqual([again.error.earlierUnresolved, again.kept], [true, DAY]);
  }
  const saved = await attempt(memory(DAY), () => ok(SAVED), { retryUnconfirmed: true });
  assert.deepEqual([saved.value, saved.kept], [{ closedFor: DAY }, undefined]);
});

test("an earlier attempt blocks sending unless the same day was approved again", async () => {
  for (const [earlier, input] of [
    [DAY, {}],
    [NEXT, {}],
    [NEXT, { retryUnconfirmed: true }],
  ] as const) {
    const store = memory(earlier);
    const r = await attempt(store, () => ok(SAVED), input);
    assert.ok(r.error instanceof DayCloseNotSentError);
    assert.deepEqual([r.sent.length, r.kept], [0, earlier]);
  }
});

test("nothing is sent without a real day or a stored attempt", async () => {
  for (const day of ["", "2026-02-30", "2026-13-01", "21-12-2026", undefined, null]) {
    assert.equal(isStoreDay(day), false);
    const r = await attempt(memory(), () => ok(SAVED), { expectedDate: day });
    assert.ok(r.error instanceof DayCloseNotSentError);
    assert.equal(r.sent.length, 0);
  }
  assert.equal(isStoreDay("2028-02-29"), true);
  const full = memory();
  full.setItem = () => {
    throw new Error("quota");
  };
  const dropped = memory();
  dropped.setItem = () => {};
  for (const store of [full, dropped]) {
    const r = await attempt(store, () => ok(SAVED));
    assert.ok(r.error instanceof DayCloseNotSentError);
    assert.equal(r.sent.length, 0);
  }
});

test("a check answers only from two complete reads of that exact day and store", () => {
  const server = (today: unknown) => ok({ today, timezone: "Africa/Tripoli" });
  const row = { closed_for: DAY, tenant_id: "a" };
  assert.deepEqual(readDayCloseCheck(DAY, "a", server(NEXT), ok([row])), {
    state: "saved",
    serverDay: NEXT,
    row,
  });
  assert.equal(readDayCloseCheck(DAY, "a", server(DAY), ok([])).state, "open");
  assert.equal(readDayCloseCheck(DAY, "a", server(NEXT), ok([])).state, "elsewhere");
  for (const [day, rows] of [
    [failed(403, "42501", "x"), ok([])],
    [server(null), ok([])],
    [ok(null), ok([])],
    [server(NEXT), failed(503, "", "x")],
    [server(NEXT), ok(null)],
    [server(NEXT), ok({})],
    [server(NEXT), { ...ok([]), status: 206 }],
    [server(NEXT), ok([row, row])],
    [server(NEXT), ok([{ ...row, closed_for: NEXT }])],
    [server(NEXT), ok([{ ...row, tenant_id: "b" }])],
  ] as const)
    assert.throws(() => readDayCloseCheck(DAY, "a", day, rows));
});
