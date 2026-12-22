import type { SaleScope } from "@/lib/sale-operation";

/**
 * One dated day close: what was sent, what the server proved, and what is still unknown.
 * Nothing here resends a request. A saved attempt outlives the screen, a reload and the tab.
 */
export type DayCloseInput = {
  /** The store day shown on the screen the person reviewed, never the day of the press. */
  expectedDate: string;
  note?: string;
  /** The person was told an earlier attempt for this same day is unresolved and chose to repeat it. */
  retryUnconfirmed?: boolean;
};
export type DayCloseReply = {
  data: unknown;
  error: { code?: string; message?: string; details?: unknown } | null;
  status: number;
};
type AttemptStore = Pick<Storage, "getItem" | "setItem" | "removeItem">;

export const DAY_CLOSE_TIMEOUT_MS = 20_000;

export type DayCloseRefusal =
  | { reason: "date_changed"; serverDay: string }
  | { reason: "forbidden" | "unavailable" };

/** Nothing left this device. */
export class DayCloseNotSentError extends Error {
  readonly reason: "unresolved" | "unprepared";
  constructor(reason: "unresolved" | "unprepared", cause?: unknown) {
    super(
      reason === "unresolved"
        ? "توجد محاولة إقفال لم تُحسم. احسمها قبل تثبيت إقفال جديد."
        : "تعذّر تجهيز الإقفال بأمان، فلم يُرسل.",
      { cause },
    );
    this.name = "DayCloseNotSentError";
    this.reason = reason;
  }
}

/** The server answered that it rolled this request back. It says nothing about an earlier one. */
export class DayCloseRefusedError extends Error {
  readonly refusal: DayCloseRefusal;
  readonly earlierUnresolved: boolean;
  constructor(refusal: DayCloseRefusal, earlierUnresolved: boolean) {
    super("رفض الخادم إقفال اليوم ولم يحفظه.");
    this.name = "DayCloseRefusedError";
    this.refusal = refusal;
    this.earlierUnresolved = earlierUnresolved;
  }
}

/** The request left this device but nothing proves the result: it may or may not be stored. */
export class DayCloseUnconfirmedError extends Error {
  constructor(cause: unknown) {
    super("لم يتأكد حفظ إقفال اليوم.", { cause });
    this.name = "DayCloseUnconfirmedError";
  }
}

/** A real calendar day written YYYY-MM-DD. */
export function isStoreDay(value: unknown): value is string {
  if (typeof value !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
  const date = new Date(`${value}T00:00:00Z`);
  return !Number.isNaN(date.getTime()) && date.toISOString().slice(0, 10) === value;
}

export function dayCloseKey(scope: SaleScope): string {
  return (
    "mongezz.day-close-attempt.v1:" +
    JSON.stringify([scope.environment, scope.tenantId, scope.actorId])
  );
}
/** The day of the unresolved attempt, if any. */
export function loadDayCloseAttempt(store: AttemptStore, key: string): string | null {
  const value = store.getItem(key);
  return isStoreDay(value) ? value : null;
}
function saveAttempt(store: AttemptStore, key: string, day: string) {
  store.setItem(key, day);
  if (store.getItem(key) !== day) throw new Error("attempt not stored");
}
/** Only after proof, or after the person has read the checked result. */
export function forgetDayCloseAttempt(store: AttemptStore, key: string) {
  store.removeItem(key);
}

function fields(value: unknown): Record<string, unknown> | null {
  return typeof value === "object" && value !== null && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}
const MONEY = [
  "sales",
  "collected",
  "expenses",
  "realized_profit",
  "customer_debts",
  "unsettled_custody",
];

/** Anything that is not an exact confirmation or an exact refusal stays unconfirmed. */
export function readDayCloseReply(
  day: string,
  reply: DayCloseReply,
): "saved" | "unconfirmed" | DayCloseRefusal {
  if (!reply.error) {
    const saved = fields(reply.data);
    return reply.status === 200 &&
      saved?.success === true &&
      saved.closed_for === day &&
      typeof saved.timezone === "string" &&
      saved.timezone !== "" &&
      MONEY.every((name) => Number.isFinite(saved[name]))
      ? "saved"
      : "unconfirmed";
  }
  const { code, message, details } = reply.error;
  if (reply.status === 400 && code === "P0001") {
    if (message === "forbidden_role" || message === "forbidden_tenant")
      return { reason: "forbidden" };
    if (message !== "expected_date_mismatch") return "unconfirmed";
    let detail: Record<string, unknown> | null = null;
    try {
      detail = fields(typeof details === "string" ? JSON.parse(details) : details);
    } catch {
      return "unconfirmed";
    }
    return detail?.saved === false &&
      detail.expected_date === day &&
      isStoreDay(detail.server_date) &&
      isStoreDay(detail.transaction_date)
      ? { reason: "date_changed", serverDay: detail.server_date }
      : "unconfirmed";
  }
  if ((reply.status === 401 || reply.status === 403) && code === "42501")
    return { reason: "forbidden" };
  // The dated function is not on this server: PGRST202 from the API's own list, 42883 from the
  // database before that list is refreshed. The old undated function is never used instead.
  if (reply.status === 404 && (code === "PGRST202" || code === "42883"))
    return { reason: "unavailable" };
  return "unconfirmed";
}

/** Settles in time even if the transport ignores the abort; late work is still aborted. */
export async function withDeadline<T>(
  run: (signal: AbortSignal) => PromiseLike<T>,
  timeoutMs = DAY_CLOSE_TIMEOUT_MS,
): Promise<T> {
  const controller = new AbortController();
  let timer: ReturnType<typeof setTimeout> | undefined;
  try {
    return await Promise.race([
      run(controller.signal),
      new Promise<never>((_, reject) => {
        timer = setTimeout(() => {
          controller.abort();
          reject(new Error("timeout"));
        }, timeoutMs);
      }),
    ]);
  } finally {
    clearTimeout(timer);
  }
}

/** Sends one close at most. The attempt is recorded before it leaves this device. */
export async function executeDayClose(
  store: AttemptStore,
  key: string,
  input: DayCloseInput,
  send: (
    request: { p_expected_date: string; p_note?: string },
    signal: AbortSignal,
  ) => PromiseLike<DayCloseReply>,
  timeoutMs = DAY_CLOSE_TIMEOUT_MS,
): Promise<{ closedFor: string }> {
  const day = input.expectedDate;
  if (!isStoreDay(day)) throw new DayCloseNotSentError("unprepared");
  let earlier: string | null;
  try {
    earlier = loadDayCloseAttempt(store, key);
    if (earlier === null) saveAttempt(store, key, day);
  } catch (error) {
    throw new DayCloseNotSentError("unprepared", error);
  }
  if (earlier !== null && (earlier !== day || !input.retryUnconfirmed))
    throw new DayCloseNotSentError("unresolved");

  let outcome: ReturnType<typeof readDayCloseReply> = "unconfirmed";
  let cause: unknown = "unrecognised reply";
  try {
    const reply = await withDeadline(
      (signal) =>
        send(
          { p_expected_date: day, ...(input.note === undefined ? {} : { p_note: input.note }) },
          signal,
        ),
      timeoutMs,
    );
    outcome = readDayCloseReply(day, reply);
    cause = reply.error ?? cause;
  } catch (error) {
    cause = error;
  }
  const settled = outcome === "saved" || (outcome !== "unconfirmed" && earlier === null);
  try {
    // Another tab may have cleared the record meanwhile, so an open result writes it again.
    if (settled) forgetDayCloseAttempt(store, key);
    else saveAttempt(store, key, day);
  } catch {
    // A leftover record is only checked again; the result below is unchanged.
  }
  if (outcome === "saved") return { closedFor: day };
  if (outcome === "unconfirmed") throw new DayCloseUnconfirmedError(cause);
  throw new DayCloseRefusedError(outcome, earlier !== null);
}

export type DayCloseCheck<Row> =
  | { state: "saved"; serverDay: string; row: Row }
  /** No saved close yet and the day has not ended: a late request may still store it. */
  | { state: "open"; serverDay: string }
  /** No saved close, and the server is on another day, so it refuses that date now. */
  | { state: "elsewhere"; serverDay: string };

/** Both reads must be complete. The server day is read first, then the row of that exact day. */
export function readDayCloseCheck(
  day: string,
  tenantId: string,
  server: DayCloseReply,
  rows: DayCloseReply,
): DayCloseCheck<Record<string, unknown>> {
  const serverDay = fields(server.data)?.today;
  if (server.error || server.status !== 200 || !isStoreDay(serverDay))
    throw new Error("server day unavailable");
  if (rows.error || rows.status !== 200 || !Array.isArray(rows.data) || rows.data.length > 1)
    throw new Error("saved close unavailable");
  if (rows.data.length === 0) return { state: serverDay === day ? "open" : "elsewhere", serverDay };
  const row = fields(rows.data[0]);
  if (!row || row.closed_for !== day || row.tenant_id !== tenantId)
    throw new Error("another close was returned");
  return { state: "saved", serverDay, row };
}
