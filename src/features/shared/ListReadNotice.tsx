import type { FinancialRead } from "./financial-read-state";

type ListRead = {
  name: string;
  read: FinancialRead;
  /** The open screen shows this list, so its first read is worth a line too. */
  shown: boolean;
};

/** Says that a list could not be read. Without it, a failed read looks like an empty list. */
export function ListReadNotice({
  lists,
  onRetry,
}: {
  lists: ListRead[];
  onRetry: () => Promise<unknown>;
}) {
  const names = (some: ListRead[]) => some.map((list) => list.name).join(" و");
  const failed = lists.filter((list) => list.read.phase === "error");
  const waiting = lists.filter((list) => list.shown && !list.read.hasData);
  if (failed.length)
    return (
      <div
        role="alert"
        className="m-4 rounded-2xl bg-warn-soft border border-warn/30 p-4 space-y-2"
      >
        <div className="text-sm font-bold">تعذّر تحميل {names(failed)}</div>
        <p className="text-xs text-muted-foreground">
          {failed.every((list) => list.read.hasData)
            ? "المعروض من آخر قراءة متاحة؛ قد يكون قديمًا."
            : "القائمة غير متاحة الآن؛ هذا لا يعني أنها فارغة."}
        </p>
        <button onClick={() => void onRetry()} className="text-sm font-bold text-primary underline">
          إعادة تحميل {names(failed)}
        </button>
      </div>
    );
  if (!waiting.length) return null;
  return (
    <div role="status" className="mx-4 mt-3 text-sm text-muted-foreground">
      جارٍ تحميل {names(waiting)}…
    </div>
  );
}
