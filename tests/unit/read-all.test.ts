// The real supabase-js client against a small synthetic API with a row limit.
// The same reads against the real API: tests/read-limit/browser.py. Broken copies: tests/read-limit/broken.mjs.
// bun:test, not node:test: of two node:test files in one run, bun 1.2.14 drops one without a word.
import { test } from "bun:test";
import assert from "node:assert/strict";
import { createClient } from "@supabase/supabase-js";
import { IncompleteReadError, readAll } from "../../src/lib/read-all";

type Row = { id: string; created_at: string; updated_at: string; paid: number };
type Request = { url: URL; number: number };

const at = (n: number) =>
  new Date(Date.UTC(2026, 0, 1) + n * 1000).toISOString().replace("Z", "123+00:00");
const uuid = (n: number) =>
  `${((n * 7919) % 65521).toString(16).padStart(8, "0")}-0000-4000-8000-${n.toString(16).padStart(12, "0")}`;
const row = (n: number, time = n): Row => ({
  id: uuid(n),
  created_at: at(time),
  updated_at: at(time),
  paid: 1,
});
const some = (count: number) => Array.from({ length: count }, (_, n) => row(n));

/** Answers like PostgREST: one consistent answer per request, cut at `cap`, with the exact count. */
function api(rows: Row[], cap: number, before: (r: Request) => Response | void = () => {}) {
  const state = { rows, requests: [] as URL[] };
  const compare = (key: string, sign: number) => (a: Row, b: Row) => {
    const [x, y] = [a[key as "id"], b[key as "id"]];
    return x < y ? -sign : x > y ? sign : 0;
  };
  const passes = (r: Row, column: string, operator: string, value: string) => {
    const x = r[column as "id"];
    if (operator === "lt") return x < value;
    if (operator === "lte") return x <= value;
    if (operator === "gt") return x > value;
    if (operator === "gte") return x >= value;
    throw new Error(`unexpected filter ${operator}`);
  };
  const client = createClient("http://127.0.0.1:9", "synthetic", {
    auth: { persistSession: false, autoRefreshToken: false },
    global: {
      fetch: async (input, init) => {
        init?.signal?.throwIfAborted();
        const url = new URL(String(input));
        state.requests.push(url);
        const early = before({ url, number: state.requests.length });
        if (early) return early;
        assert.match(String(new Headers(init?.headers).get("prefer")), /count=exact/);
        const q = url.searchParams;
        let found = [...state.rows];
        for (const column of ["created_at", "updated_at", "id"])
          for (const filter of q.getAll(column)) {
            const [, operator, value] = filter.match(/^([a-z]+)\.(.*)$/)!;
            found = found.filter((r) => passes(r, column, operator, value));
          }
        for (const filter of q.getAll("or")) {
          const parts = filter
            .slice(1, -1)
            .split(",")
            .map((part) => part.match(/^([a-z_]+)\.([a-z]+)\."?([^"]*)"?$/)!);
          found = found.filter((r) => parts.some(([, c, o, v]) => passes(r, c, o, v)));
        }
        for (const key of (q.get("order") ?? "").split(",").filter(Boolean).reverse()) {
          const [column, direction] = key.split(".");
          found.sort(compare(column, direction === "desc" ? -1 : 1));
        }
        const limit = Math.min(cap, Number(q.get("limit") ?? cap));
        const start = Number(q.get("offset") ?? 0);
        const page = found.slice(start, start + limit);
        const range = page.length ? `${start}-${start + page.length - 1}` : "*";
        return new Response(JSON.stringify(page), {
          status: page.length < found.length ? 206 : 200,
          headers: {
            "content-type": "application/json",
            "content-range": `${range}/${found.length}`,
          },
        });
      },
    },
  });
  const read = (options: { newestFirst?: boolean; signal?: AbortSignal } = {}) =>
    readAll({
      query: () =>
        client.from("orders").select("id,created_at,updated_at,paid", { count: "exact" }) as never,
      newestFirst: options.newestFirst ?? true,
      changed: "updated_at" as const,
      signal: options.signal ?? new AbortController().signal,
    }) as Promise<Row[]>;
  return { state, read };
}
const ids = (rows: Row[]) => rows.map((r) => r.id);
const sorted = (rows: Row[], newestFirst: boolean) =>
  ids(
    [...rows].sort((a, b) => {
      const order = a.created_at < b.created_at || (a.created_at === b.created_at && a.id < b.id);
      return order === newestFirst ? 1 : -1;
    }),
  );
const isCheck = (url: URL) => url.searchParams.has("limit");
const isLater = (url: URL) => url.searchParams.has("or");
const failure = () =>
  new Response(JSON.stringify({ message: "synthetic failure" }), {
    status: 500,
    headers: { "content-type": "application/json" },
  });

for (const newestFirst of [true, false])
  test(`every row once, in order, at the sizes around the limit, newest first ${newestFirst}`, async () => {
    for (const [size, requests] of [
      [0, 1],
      [1, 1],
      [999, 1],
      [1000, 1],
      [1001, 3],
      [2000, 3],
      [2500, 4],
    ]) {
      const { state, read } = api(some(size), 1000);
      const rows = await read({ newestFirst });
      assert.deepEqual(ids(rows), sorted(state.rows, newestFirst), `${size} rows`);
      assert.equal(state.requests.length, requests, `requests for ${size} rows`);
    }
  });

test("rows written in one moment are neither skipped nor repeated between pages", async () => {
  for (const newestFirst of [true, false]) {
    const { state, read } = api(
      Array.from({ length: 95 }, (_, n) => row(n, n < 80 ? 5 : n)),
      10,
    );
    assert.deepEqual(ids(await read({ newestFirst })), sorted(state.rows, newestFirst));
  }
});

test("the limit is not assumed: any limit of the server gives the whole list", async () => {
  for (const cap of [1, 7, 100, 999]) {
    const { state, read } = api(some(120), cap);
    assert.deepEqual(ids(await read()), sorted(state.rows, true), `limit ${cap}`);
  }
});

for (const newestFirst of [true, false])
  test(`a row added during the read is in the answer, newest first ${newestFirst}`, async () => {
    const { state, read } = api(some(25), 10, ({ number }) => {
      if (number === 2) state.rows = [...state.rows, row(25)];
    });
    const rows = await read({ newestFirst });
    assert.equal(rows.length, 26);
    assert.deepEqual(ids(rows), sorted(state.rows, newestFirst));
  });

test("a row that is written late with an earlier time is not lost", async () => {
  const late = { ...row(900, 3) };
  const { state, read } = api(some(25), 10, ({ number }) => {
    if (number === 3) state.rows = [...state.rows, late];
  });
  const rows = await read({ newestFirst: false });
  assert.ok(ids(rows).includes(late.id));
  assert.deepEqual(ids(rows), sorted(state.rows, false));
});

test("a row changed after its page was read is answered as it is now", async () => {
  const { state, read } = api(some(25), 10, ({ number }) => {
    if (number === 2)
      state.rows = state.rows.map((r, n) => (n === 24 ? { ...r, paid: 9, updated_at: at(99) } : r));
  });
  assert.equal((await read()).find((r) => r.id === uuid(24))?.paid, 9);
});

test("one change of many rows, half of them already read, is noticed behind later changes", async () => {
  // As a settlement that started before another change and was committed after it.
  const { state, read } = api(some(300), 100, ({ number }) => {
    if (number === 2)
      state.rows = state.rows.map((r, n) => ({
        ...r,
        paid: n < 50 ? 1 : 2,
        updated_at: n < 50 ? at(999) : at(998),
      }));
  });
  const rows = await read();
  assert.equal(rows.filter((r) => r.paid === 2).length, 250);
});

test("a removed row is not in the answer, also when another is added at the same time", async () => {
  for (const added of [[], [row(25)]]) {
    const { state, read } = api(some(25), 10, ({ number }) => {
      if (number === 2) state.rows = [...state.rows.filter((r) => r.id !== uuid(24)), ...added];
    });
    const rows = await read();
    assert.ok(!ids(rows).includes(uuid(24)));
    assert.deepEqual(ids(rows), sorted(state.rows, true));
  }
});

test("a list that never holds still is refused after three reads, never returned in part", async () => {
  let next = 25;
  const { state, read } = api(some(25), 10, ({ url }) => {
    if (isCheck(url)) state.rows = [...state.rows, row(next++)];
  });
  await assert.rejects(read(), IncompleteReadError);
  assert.equal(state.requests.filter(isCheck).length, 3);
});

test("a failed page fails the whole read, whichever page it is", async () => {
  for (const wrong of [1, 2, 3, 4]) {
    const { read } = api(some(25), 10, ({ number }) => (number === wrong ? failure() : undefined));
    await assert.rejects(read(), { message: "synthetic failure" }, `request ${wrong}`);
  }
});

test("without a count, or with rows announced and none given, there is no list", async () => {
  const answer = (rows: Row[], range?: string) =>
    new Response(JSON.stringify(rows), {
      headers: { "content-type": "application/json", ...(range && { "content-range": range }) },
    });
  for (const [rows, range] of [
    [some(3), undefined],
    [[], undefined],
    [some(3), "0-2/*"],
    [some(3), "0-2/1"],
    [[], "*/7"],
  ] as const) {
    const { state, read } = api([], 10, () => answer([...rows], range));
    await assert.rejects(read(), IncompleteReadError, `${rows.length} rows, ${range}`);
    assert.equal(state.requests.length, 1);
  }
  const { read } = api(some(25), 10, ({ url }) => (isLater(url) ? answer([], "*/7") : undefined));
  await assert.rejects(read(), IncompleteReadError);
});

test("a read that was given up sends no further request", async () => {
  const stop = new AbortController();
  const { state, read } = api(some(25), 10, ({ number }) => {
    if (number === 2) stop.abort();
  });
  await assert.rejects(read({ signal: stop.signal }));
  assert.equal(state.requests.length, 2);
});
