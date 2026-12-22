import { Money } from "@/features/shared/Money";
import { storeDayLabel } from "@/features/shared/day-close-guard";
import type { DayCloseAttempt } from "./useDayCloseAttempt";

const ACTION =
  "rounded-lg bg-primary px-4 py-2 font-bold text-primary-foreground disabled:opacity-50";

/** Shown above every screen until the attempt is settled. It never sends a close. */
export function DayCloseRecovery({
  attempt,
  onCloseScreen,
  canApprove,
  onCheck,
  onApprove,
  onAcknowledge,
  onOpen,
}: {
  attempt: DayCloseAttempt | null;
  onCloseScreen: boolean;
  canApprove: boolean;
  onCheck: () => void;
  onApprove: () => void;
  onAcknowledge: () => void;
  onOpen: () => void;
}) {
  if (!attempt) return null;
  const { day, status, saved, serverDay = "", retryApproved } = attempt;
  const label = storeDayLabel(day);
  const again = (
    <button className="block font-bold text-primary underline" onClick={onCheck}>
      تحقّق من السجل مرة أخرى
    </button>
  );
  return (
    <section
      role="alert"
      aria-label="محاولة إقفال لم تُحسم"
      data-day={day}
      data-status={status}
      className="m-4 rounded-xl border border-warn bg-warn-soft p-3 space-y-2 text-sm"
    >
      <p className="font-bold">
        {status === "saved"
          ? `إقفال ${label} موجود في السجل`
          : status === "elsewhere"
            ? `لا يوجد إقفال محفوظ ليوم ${label}`
            : `لم يتأكد حفظ إقفال ${label}`}
      </p>
      {status === "checking" && <p>لم نُعد إرساله. جارٍ التحقق من السجل…</p>}
      {status === "unknown" && (
        <>
          <p>قد يكون حُفظ وقد لا يكون، ولم نُعد إرساله. تعذّر التحقق من السجل الآن.</p>
          {again}
        </>
      )}
      {status === "saved" && saved && (
        <>
          <p>
            المقبوض المحفوظ <Money v={saved.collected} className="font-bold" />، والمصروفات{" "}
            <Money v={saved.expenses} className="font-bold" />. قد يكون حُفظ من هذا الجهاز أو من
            جهاز آخر، فقارن الأرقام.
          </p>
          <button className={ACTION} onClick={onAcknowledge}>
            اطّلعت على الإقفال المحفوظ
          </button>
        </>
      )}
      {status === "elsewhere" && (
        <>
          <p>
            تحققنا من السجل. يوم المحل على الخادم الآن {storeDayLabel(serverDay)}، فلا يمكن تثبيت
            ذلك اليوم من هذه الشاشة.
          </p>
          <button className={ACTION} onClick={onAcknowledge}>
            فهمت أن ذلك اليوم غير محفوظ
          </button>
          {again}
        </>
      )}
      {status === "open" && (
        <>
          <p>
            لا يظهر في السجل حتى الآن، وقد يصل الطلب السابق متأخرًا. تكرار التثبيت لنفس اليوم لا
            يُنشئ إقفالًا ثانيًا.
          </p>
          {retryApproved ? (
            <p className="font-bold">يمكنك الآن التثبيت من الزر أسفل شاشة الإقفال.</p>
          ) : onCloseScreen ? (
            <button className={ACTION} disabled={!canApprove} onClick={onApprove}>
              راجعت أرقام هذا اليوم، اسمح بتكرار التثبيت
            </button>
          ) : (
            <button className={ACTION} onClick={onOpen}>
              افتح شاشة الإقفال
            </button>
          )}
          {again}
        </>
      )}
    </section>
  );
}
