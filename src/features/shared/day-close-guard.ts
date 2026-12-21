/** The store day moved on after the preview was shown, so nothing was sent. */
export class StoreDayChangedError extends Error {
  constructor() {
    super("تغيّر يوم المحل منذ عرض المعاينة. راجع اليوم الجديد قبل التثبيت.");
    this.name = "StoreDayChangedError";
  }
}

/**
 * Client-side mitigation only. close_day still takes its day from the server
 * clock, so a delayed request or a wrong device clock is not covered here.
 */
export function requireSameStoreDay(shownDay: string, currentDay: string): void {
  if (!shownDay || shownDay !== currentDay) throw new StoreDayChangedError();
}

/** Readable label for a YYYY-MM-DD store day; the key is already in store time. */
export function storeDayLabel(dayKey: string): string {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(dayKey)) return "غير متاح";
  return new Intl.DateTimeFormat("ar-LY-u-nu-latn", {
    timeZone: "UTC",
    weekday: "long",
    day: "numeric",
    month: "long",
    year: "numeric",
  }).format(new Date(`${dayKey}T12:00:00Z`));
}
