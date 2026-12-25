import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { useRef, useState } from "react";
import { supabase } from "@/integrations/supabase/client";
import { readMyStore, readOwnedStoreId } from "@/lib/store-membership";

export const Route = createFileRoute("/_authenticated/onboarding")({
  ssr: false,
  head: () => ({
    meta: [
      { title: "إنشاء محلك — منجز" },
      {
        name: "description",
        content:
          "ابدأ بإعداد حساب محلك الجديد في منجز لإدارة نشاطك التجاري ومبيعاتك وديون عملائك بكل سهولة.",
      },
    ],
  }),
  component: Onboarding,
});

function Onboarding() {
  const navigate = useNavigate();
  const [name, setName] = useState("");
  const busy = useRef(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const onCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (busy.current) return;
    setError(null);
    if (!name.trim()) {
      setError("اكتب اسم المحل");
      return;
    }
    busy.current = true;
    setLoading(true);
    let sent = false;
    try {
      // Read again at every press. A store is created only after the server said, just now, that
      // there is none; a read that fails throws and creates nothing. After a lost answer the next
      // press finds the store here instead of creating a second one.
      const mine = await readMyStore(supabase);
      if (mine.kind === "signed_out") {
        navigate({ to: "/auth" });
        return;
      }
      if (mine.kind === "none") {
        const owned = await readOwnedStoreId(supabase, mine.userId);
        if (owned) {
          const { error: linkError } = await supabase
            .from("profiles")
            .update({ tenant_id: owned })
            .eq("id", mine.userId);
          if (linkError) throw linkError;
        } else {
          sent = true;
          // Owner role + profile linkage are assigned automatically by a
          // SECURITY DEFINER trigger on `tenants` — do not insert into
          // `user_roles` from the client.
          const { data: tenant, error: createError } = await supabase
            .from("tenants")
            .insert({ name: name.trim(), owner_user_id: mine.userId })
            .select("id")
            .single();
          if (createError || !tenant) throw createError ?? new Error("تعذّر إنشاء المحل");
        }
      }
      navigate({ to: "/app" });
    } catch (err) {
      console.error("onboarding error:", err);
      setError(
        sent
          ? "لم يتأكد إنشاء المحل. اضغط مرة أخرى، وسنتحقق أولًا حتى لا يتكرر."
          : "تعذّر التحقق من حسابك، ولم يُنشأ أي محل. تحقّق من الاتصال ثم اضغط مرة أخرى.",
      );
    } finally {
      busy.current = false;
      setLoading(false);
    }
  };

  const signOut = async () => {
    await supabase.auth.signOut();
    window.location.href = "/auth";
  };

  return (
    <div className="min-h-screen bg-background flex flex-col items-center px-5 py-10">
      <div className="w-full max-w-sm">
        <div className="text-center mb-6">
          <h1 className="text-2xl font-extrabold">أهلاً بك في منجز</h1>
          <p className="text-sm text-muted-foreground mt-1">لنبدأ بإضافة اسم محلك</p>
        </div>

        <form
          onSubmit={onCreate}
          className="rounded-2xl bg-card border border-border p-5 shadow-sm space-y-4"
        >
          <div>
            <label className="block text-xs text-muted-foreground mb-1">اسم المحل</label>
            <input
              autoFocus
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="w-full h-12 rounded-xl border border-input bg-background px-3 text-base"
              placeholder="مثال: بقالة الأمين"
              maxLength={60}
            />
          </div>

          {error && (
            <div className="text-xs text-destructive bg-destructive/10 rounded-lg px-3 py-2">
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full h-12 rounded-xl bg-primary text-primary-foreground font-semibold disabled:opacity-60"
          >
            {loading ? "..." : "إنشاء المحل والمتابعة"}
          </button>
        </form>

        <button
          onClick={signOut}
          className="block mx-auto mt-5 text-xs text-muted-foreground underline"
        >
          تسجيل خروج
        </button>
      </div>
    </div>
  );
}
