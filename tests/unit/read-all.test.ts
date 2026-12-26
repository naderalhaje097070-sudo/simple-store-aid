// The real supabase-js client against a small synthetic API with a row limit.
// The same reads against the real API: tests/read-limit/browser.py. Broken copies: tests/read-limit/broken.mjs.
// bun:test, not node:test: of two node:test files in one run, bun 1.2.14 drops one without a word.
import { test } from "bun:test";
import assert from "node:assert/strict";
import { createClient } from "@supabase/supabase-js";
import { IncompleteReadError, readAll, readLines } from "../../src/lib/read-all";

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

/** Two shops with one invoice each behind a limit of 10, read as db.ts reads the lines of a cut invoice. */
function invoices(
  change: (state: Invoices, url: URL, number: number) => Response | void = () => {},
) {
  const lines = (n: number, count: number) =>
    Array.from({ length: count }, (_, i) => ({ ...row(n * 100 + i), order_id: uuid(n) }));
  const state: Invoices = {
    orders: [1, 2].map((n) => ({ id: uuid(n), updated_at: at(n) })),
    lines: [...lines(1, 25), ...lines(2, 13)],
    requests: [],
  };
  const client = createClient("http://127.0.0.1:9", "synthetic", {
    auth: { persistSession: false, autoRefreshToken: false },
    global: {
      fetch: async (input) => {
        const url = new URL(String(input));
        state.requests.push(url);
        const early = change(state, url, state.requests.length);
        if (early) return early;
        const q = url.searchParams;
        const only = (key: string) => q.get(key)?.replace("eq.", "");
        if (url.pathname.endsWith("/orders"))
          return Response.json(
            state.orders
              .filter((r) => r.id === only("id"))
              .map((r) => ({
                ...r,
                lines: [{ count: state.lines.filter((l) => l.order_id === r.id).length }],
              })),
          );
        const last = q.get("or")?.match(/created_at\.gt\."([^"]+)"/)?.[1] ?? "";
        const found = state.lines.filter(
          (l) => l.order_id === only("order_id") && l.created_at > last,
        );
        const page = (q.has("limit") ? [...found].reverse() : found).slice(0, 10);
        return Response.json(page, {
          headers: {
            "content-range": `${page.length ? `0-${page.length - 1}` : "*"}/${found.length}`,
          },
        });
      },
    },
  });
  const read = (n: number, count: number) => {
    const signal = new AbortController().signal;
    return readLines(
      { id: uuid(n), updated_at: at(n), lines: [{ count }] },
      () =>
        readAll({
          query: () =>
            client
              .from("order_items")
              .select("id,created_at,order_id", { count: "exact" })
              .eq("order_id", uuid(n)) as never,
          newestFirst: false,
          changed: "created_at" as const,
          signal,
        }) as Promise<{ id: string; created_at: string; order_id: string }[]>,
      () =>
        client
          .from("orders")
          .select("id,updated_at,lines:order_items(count)")
          .eq("id", uuid(n))
          .abortSignal(signal) as never,
    );
  };
  return { state, read };
}
type Invoices = {
  orders: { id: string; updated_at: string }[];
  lines: { id: string; created_at: string; order_id: string }[];
  requests: URL[];
};
const isLook = (url: URL) => url.pathname.endsWith("/orders");
const remove = (state: Invoices, n: number) => {
  state.orders = state.orders.filter((r) => r.id !== uuid(n));
  state.lines = state.lines.filter((l) => l.order_id !== uuid(n));
};

test("the lines of a long invoice that stays as it is are read whole, with one more look at it", async () => {
  const { state, read } = invoices();
  const lines = await read(1, 25);
  assert.equal(new Set(ids(lines as never)).size, 25);
  assert.equal(state.requests.filter(isLook).length, 1);
  assert.equal((await read(2, 13)).length, 13);
});

test("an invoice that is removed at any point of the read of its lines is refused, never without a cost", async () => {
  // Three pages and their check, then the look at the invoice.
  for (const moment of [1, 2, 3, 4, 5]) {
    const { state, read } = invoices((now, _, number) => {
      if (number === moment) remove(now, 1);
    });
    await assert.rejects(read(1, 25), IncompleteReadError, `removed before request ${moment}`);
    assert.ok(state.requests.length >= moment);
  }
});

test("no lines, fewer or more lines than the invoice had are refused", async () => {
  for (const had of [0, 24, 26]) await assert.rejects(invoices().read(1, had), IncompleteReadError);
  for (const left of [0, 24])
    await assert.rejects(
      invoices((now, url) => {
        // The invoice stays as it was; only its lines are fewer.
        if (!isLook(url))
          now.lines = now.lines.filter((l) => l.order_id === uuid(1)).slice(0, left);
      }).read(1, 25),
      IncompleteReadError,
    );
});

test("lines that change after they were read are noticed by the look at the invoice", async () => {
  const { read } = invoices((now, url) => {
    if (isLook(url)) now.lines = now.lines.slice(1);
  });
  await assert.rejects(read(1, 25), IncompleteReadError);
});

test("an invoice that is changed while its lines are read is refused", async () => {
  const { read } = invoices((now, _, number) => {
    if (number === 2) now.orders = now.orders.map((r) => ({ ...r, updated_at: at(999) }));
  });
  await assert.rejects(read(1, 25), IncompleteReadError);
});

test("a failed look at the invoice, or one without an answer, fails the read", async () => {
  await assert.rejects(invoices((_, url) => (isLook(url) ? failure() : undefined)).read(1, 25), {
    message: "synthetic failure",
  });
  for (const answer of [[], null, [{ id: uuid(2), updated_at: at(1), lines: [{ count: 25 }] }]])
    await assert.rejects(
      invoices((_, url) => (isLook(url) ? Response.json(answer) : undefined)).read(1, 25),
      IncompleteReadError,
    );
});

test("what happens to the invoice of another shop changes nothing here", async () => {
  const { state, read } = invoices((now, _, number) => {
    if (number === 2) remove(now, 2);
  });
  const lines = await read(1, 25);
  assert.equal(lines.length, 25);
  assert.ok(lines.every((l) => l.order_id === uuid(1)));
  assert.ok(state.requests.every((url) => !url.search.includes(uuid(2))));
});
