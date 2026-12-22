import { useCallback, useEffect, useRef, useState } from "react";
import { supabase } from "@/integrations/supabase/client";
import type { DBDayClose } from "@/lib/day-close-report";
import {
  dayCloseKey,
  forgetDayCloseAttempt,
  loadDayCloseAttempt,
  type DayCloseCheck,
} from "@/lib/day-close-operation";
import { saleScope, SALE_ENVIRONMENT } from "@/lib/sale-operation";

export type DayCloseAttempt = {
  day: string;
  status: "checking" | "unknown" | "saved" | "open" | "elsewhere";
  serverDay?: string;
  saved?: DBDayClose;
  retryApproved: boolean;
};

/** The unresolved close of this account and store. Lives in the app shell, above every screen. */
export function useDayCloseAttempt(
  tenantId: string | null | undefined,
  todayKey: string,
  readDay: (day: string) => Promise<DayCloseCheck<DBDayClose>>,
) {
  const [attempt, setAttempt] = useState<DayCloseAttempt | null>(null);
  const current = useRef<DayCloseAttempt | null>(null);
  const generation = useRef(0);
  const reader = useRef(readDay);
  useEffect(() => {
    reader.current = readDay;
  });
  const put = useCallback((next: DayCloseAttempt | null) => {
    current.current = next;
    setAttempt(next);
  }, []);

  /** Shows the attempt as unresolved, then reads that exact day from the server. Sends no close. */
  const check = useCallback(
    async (day: string) => {
      const run = ++generation.current;
      put({ day, status: "checking", retryApproved: false });
      let next: DayCloseAttempt = { day, status: "unknown", retryApproved: false };
      try {
        const result = await reader.current(day);
        if (result.state === "saved" && result.row.closedFor === day)
          next = { ...next, status: "saved", serverDay: result.serverDay, saved: result.row };
        else if (result.state === "open" || result.state === "elsewhere")
          next = { ...next, status: result.state, serverDay: result.serverDay };
      } catch {
        // Still unresolved: a failed read proves nothing.
      }
      if (run === generation.current) put(next);
    },
    [put],
  );
  const clear = useCallback(() => {
    generation.current++;
    put(null);
  }, [put]);

  const storedKey = useCallback(async () => {
    const { data } = await supabase.auth.getSession();
    if (!tenantId || !data.session) return null;
    return dayCloseKey(saleScope(SALE_ENVIRONMENT, tenantId, data.session.user.id));
  }, [tenantId]);

  /** Follows the stored attempt: after a reload, another tab, or an account change. */
  const reload = useCallback(async () => {
    try {
      const key = await storedKey();
      const day = key && loadDayCloseAttempt(window.localStorage, key);
      if (!day) clear();
      else if (current.current?.day !== day) await check(day);
    } catch {
      // Keep what is shown. Sending reads the stored attempt again and refuses by itself.
    }
  }, [storedKey, check, clear]);

  useEffect(() => {
    clear();
    void reload();
    const update = () => void reload();
    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange(() => {
      // Do not call an async Auth API while the SDK's auth callback is locked.
      setTimeout(update, 0);
    });
    window.addEventListener("storage", update);
    return () => {
      subscription.unsubscribe();
      window.removeEventListener("storage", update);
    };
  }, [reload, clear]);

  // A new store day changes what an open result means, so it is read again.
  useEffect(() => {
    const open = current.current;
    if (open?.status === "open" && todayKey && todayKey !== open.day) void check(open.day);
  }, [todayKey, check]);

  return {
    attempt,
    check,
    clear,
    reload,
    /** The same day only, and only while the server is still on it. */
    approveRetry: () => {
      const open = current.current;
      if (open?.status === "open" && open.day === todayKey) put({ ...open, retryApproved: true });
    },
    /** The person read a checked result; nothing about it is still pending. */
    acknowledge: async () => {
      const read = current.current;
      if (read?.status !== "saved" && read?.status !== "elsewhere") return;
      const key = await storedKey().catch(() => null);
      if (key) forgetDayCloseAttempt(window.localStorage, key);
      if (current.current === read) clear();
    },
    allows: (day: string) => {
      const open = current.current;
      return !open || (open.status === "open" && open.retryApproved && open.day === day);
    },
  };
}
