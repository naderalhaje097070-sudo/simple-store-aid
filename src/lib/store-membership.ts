import type { AuthError, SupabaseClient, User } from "@supabase/supabase-js";
import type { Database } from "@/integrations/supabase/types";
import { withDeadline } from "@/lib/day-close-operation";

// The store of the signed-in person. One rule for the signed-in layout and for the screen that
// creates a store: "no store" is only what the server answered. A read that failed, timed out or
// was refused throws, so nobody can take it for a person without a store.

type Client = SupabaseClient<Database>;
type Reply<T> = { data: T; error: unknown };

const READ_TIMEOUT_MS = 15_000;

export type MyStore =
  | { kind: "signed_out" }
  | { kind: "none"; userId: string }
  | { kind: "store"; storeId: string };

async function answered<T>(read: (signal: AbortSignal) => PromiseLike<Reply<T>>): Promise<T> {
  const { data, error } = await withDeadline(read, READ_TIMEOUT_MS);
  if (error) throw error;
  return data;
}

// Only an answer about this session means "signed out". No connection, a busy or a broken server do not.
function saysSignedOut(error: AuthError): boolean {
  const status = error.status ?? 0;
  return status >= 400 && status < 500 && status !== 408 && status !== 429;
}

/** The signed-in person, or null when there is none. Throws when that could not be found out. */
export async function readSignedInUser(client: Client): Promise<User | null> {
  const { data, error } = await withDeadline(() => client.auth.getUser(), READ_TIMEOUT_MS);
  if (error && !saysSignedOut(error)) throw error;
  return error ? null : data.user;
}

/** Throws when the answer is not certain. */
export async function readMyStore(client: Client): Promise<MyStore> {
  const user = await readSignedInUser(client);
  if (!user) return { kind: "signed_out" };
  const profile = await answered((signal) =>
    client.from("profiles").select("tenant_id").eq("id", user.id).abortSignal(signal).maybeSingle(),
  );
  // Every account gets its profile when it is created: a missing one is hidden, not empty.
  if (!profile) throw new Error("profile is not readable");
  return profile.tenant_id
    ? { kind: "store", storeId: profile.tenant_id }
    : { kind: "none", userId: user.id };
}

/** A store this person owns although the profile does not point to it, or null. Throws like the above. */
export async function readOwnedStoreId(client: Client, userId: string): Promise<string | null> {
  const store = await answered((signal) =>
    client
      .from("tenants")
      .select("id")
      .eq("owner_user_id", userId)
      .order("created_at", { ascending: true })
      .limit(1)
      .abortSignal(signal)
      .maybeSingle(),
  );
  return store?.id ?? null;
}
