import {
  createFileRoute,
  Outlet,
  redirect,
  useChildMatches,
  useNavigate,
} from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { supabase } from "@/integrations/supabase/client";
import { readMyStore, readSignedInUser } from "@/lib/store-membership";

export const Route = createFileRoute("/_authenticated")({
  beforeLoad: async () => {
    if (typeof window === "undefined") return;
    // Not known is not signed out: the layout below then says so and offers a new attempt.
    const user = await readSignedInUser(supabase).catch(() => undefined);
    if (user === null) throw redirect({ to: "/auth" });
    return { user };
  },
  component: AuthenticatedLayout,
});

type Zone = "onboarding" | "admin" | "shop";

function zoneOf(routeId: string | undefined): Zone {
  if (routeId === "/_authenticated/onboarding") return "onboarding";
  return routeId === "/_authenticated/platform-admin" ? "admin" : "shop";
}

function AuthenticatedLayout() {
  const navigate = useNavigate();
  // The screen that is shown, not the address: the address changes before the screen does.
  const zone = useChildMatches({ select: (matches) => zoneOf(matches[0]?.routeId) });
  const [read, setRead] = useState<{ zone: Zone; result: "store" | "none" | "failed" } | null>(
    null,
  );
  // A store stays known. "None" and "failed" count only for the screen they were read for, so
  // leaving the onboarding screen reads again and finds the store that was just created.
  const store = read && (read.result === "store" || read.zone === zone) ? read.result : "reading";

  useEffect(() => {
    if (store !== "reading") return;
    let active = true;
    void readMyStore(supabase).then(
      (answer) => {
        if (!active) return;
        if (answer.kind === "signed_out") void navigate({ to: "/auth" });
        else setRead({ zone, result: answer.kind });
      },
      () => {
        if (active) setRead({ zone, result: "failed" });
      },
    );
    return () => {
      active = false;
    };
  }, [store, zone, navigate]);

  useEffect(() => {
    if (store === "none" && zone === "shop") void navigate({ to: "/onboarding", replace: true });
    if (store === "store" && zone === "onboarding") void navigate({ to: "/app", replace: true });
  }, [store, zone, navigate]);

  if (store === "failed" && zone !== "admin") {
    return <StoreUnknown onRetry={() => setRead(null)} />;
  }
  const shown =
    zone === "admin" ? store !== "reading" : store === (zone === "onboarding" ? "none" : "store");
  if (!shown) {
    return (
      <div className="min-h-screen flex items-center justify-center text-sm text-muted-foreground">
        جاري التحميل…
      </div>
    );
  }

  return <Outlet />;
}

function StoreUnknown({ onRetry }: { onRetry: () => void }) {
  const signOut = async () => {
    await supabase.auth.signOut();
    window.location.href = "/auth";
  };

  return (
    <div className="min-h-screen bg-background flex flex-col items-center justify-center px-5 py-10">
      <div
        role="alert"
        className="w-full max-w-sm rounded-2xl bg-card border border-border p-5 shadow-sm space-y-4 text-center"
      >
        <h1 className="text-lg font-bold">تعذّر الوصول إلى بيانات محلك</h1>
        <p className="text-sm text-muted-foreground">
          لم يتغيّر شيء في حسابك. تحقّق من الاتصال ثم أعد المحاولة.
        </p>
        <button
          type="button"
          onClick={onRetry}
          className="w-full h-12 rounded-xl bg-primary text-primary-foreground font-semibold"
        >
          إعادة المحاولة
        </button>
      </div>
      <button
        type="button"
        onClick={signOut}
        className="mt-5 text-xs text-muted-foreground underline"
      >
        تسجيل خروج
      </button>
    </div>
  );
}
