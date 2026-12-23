import {
  DayCloseNotSentError,
  DayCloseRefusedError,
  DayCloseUnconfirmedError,
} from "@/lib/day-close-operation";

/** The store day moved on after the preview was shown, so nothing was sent. */
export class StoreDayChangedError extends Error {
  constructor() {
    super("تغيّر يوم المحل منذ عرض المعاينة. راجع اليوم الجديد قبل التثبيت.");
    this.name = "StoreDayChangedError";
  }
}

/** A close is still being sent or checked; this press sent nothing. */
export class DayCloseBusyError extends Error {
  constructor() {
    super("إقفال اليوم قيد الإرسال أو التحقق.");
    this.name = "DayCloseBusyError";
  }
}

/** Message for a close that did not succeed; null when the press should stay silent. */
export function dayCloseFailureText(error: unknown): string | null {
  if (error instanceof DayCloseBusyError) return null;
  if (error instanceof StoreDayChangedError)
    return "لم يُرسل الإقفال: تغيّر اليوم، راجع اليوم الجديد";
  if (error instanceof DayCloseUnconfirmedError)
    return "لم يتأكد حفظ الإقفال، ولم نُعد إرساله. تحقّق من الحالة أولًا";
  if (error instanceof DayCloseNotSentError) return error.message;
  if (error instanceof DayCloseRefusedError) {
    if (error.refusal.reason === "date_changed")
      return "رفض الخادم هذا الإقفال: يوم المحل مختلف. راجع اليوم من جديد";
    if (error.refusal.reason === "forbidden") return "رفض الخادم الإقفال: ليست لديك صلاحية";
    return "إقفال اليوم غير متاح على الخادم الآن، ولم يُحفظ شيء بهذه المحاولة";
  }
  return "لم يُرسل الإقفال: أكمل تحديث البيانات أولًا";
}

/**
 * Stops a stale press before it is sent. The server compares the same date with its own
 * clock again, which covers a delayed request and a wrong device clock.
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
