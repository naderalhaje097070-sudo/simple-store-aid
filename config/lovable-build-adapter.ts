import type { SupabaseBuildEnvironment } from "./supabase-build-config";

// LOVABLE-BUILD-TARGET-01: the reviewed adapter that SEC-ENV-001 requires before a Lovable build may
// use production (changes/sec-env-001/CHANGE_DESIGN.md, "Lovable / hosting decision").
//
// Lovable offers no way to declare MONGEZZ_DEPLOY_TARGET, so this file declares it for Lovable's
// build machines only. It decides nothing else: the resolver still checks the endpoint and still
// refuses missing values. It holds no key and supplies none.

type ProcessEnvironment = Record<string, string | undefined>;

const SUPABASE_HOST_SUFFIX = ".supabase.co";

// Port 9 is blocked by every browser and nothing listens on it, so a preview reaches no database,
// not even a local Supabase running on the computer of the person who opens it.
export const LOVABLE_PREVIEW_IDENTITY = Object.freeze({
  MONGEZZ_DEPLOY_TARGET: "local",
  VITE_SUPABASE_URL: "http://127.0.0.1:9",
  VITE_SUPABASE_PUBLISHABLE_KEY: "sb_publishable_lovable_preview_offline",
  VITE_SUPABASE_PROJECT_ID: "lovable-preview-offline",
  SUPABASE_URL: "http://127.0.0.1:9",
  SUPABASE_PUBLISHABLE_KEY: "sb_publishable_lovable_preview_offline",
  SUPABASE_PROJECT_ID: "lovable-preview-offline",
});

// The same two markers as isSandboxEnvironment() in @lovable.dev/vite-tanstack-config.
function isLovableBuildMachine(processEnv: ProcessEnvironment): boolean {
  return processEnv.LOVABLE_SANDBOX === "1" || Boolean(processEnv.DEV_SERVER__PROJECT_PATH);
}

// Lovable names the URL and the key but not the project ID, which is the first label of the host.
// Undefined when an ID is already declared, even a blank one, and for any other host: the resolver
// then judges what is there.
function undeclaredProjectId(env: SupabaseBuildEnvironment): string | undefined {
  if (env.VITE_SUPABASE_PROJECT_ID !== undefined || env.SUPABASE_PROJECT_ID !== undefined) {
    return undefined;
  }
  try {
    const { hostname } = new URL(env.VITE_SUPABASE_URL?.trim() || env.SUPABASE_URL?.trim() || "");
    return hostname.endsWith(SUPABASE_HOST_SUFFIX)
      ? hostname.slice(0, -SUPABASE_HOST_SUFFIX.length)
      : undefined;
  } catch {
    return undefined;
  }
}

/**
 * Returns the build environment, completed only on a Lovable build machine that declares no target.
 * The published build (`vite build` in production mode) is declared as production. Everything else
 * on Lovable (`build:dev`, the dev server, any other mode) gets the offline identity, which replaces
 * whatever Lovable supplied: a preview never receives the production database.
 */
export function adaptLovableBuild<T extends SupabaseBuildEnvironment>(
  env: T,
  processEnv: ProcessEnvironment,
  { command, mode }: { command: string; mode: string },
): { env: T & SupabaseBuildEnvironment; adapted: boolean } {
  if (!isLovableBuildMachine(processEnv) || env.MONGEZZ_DEPLOY_TARGET !== undefined) {
    return { env, adapted: false };
  }
  if (command === "build" && mode === "production") {
    const projectId = undeclaredProjectId(env);
    return {
      env: {
        ...env,
        MONGEZZ_DEPLOY_TARGET: "production",
        ...(projectId ? { SUPABASE_PROJECT_ID: projectId } : {}),
      },
      adapted: true,
    };
  }
  return { env: { ...env, ...LOVABLE_PREVIEW_IDENTITY }, adapted: true };
}

/**
 * Completes the runtime environment of a bundle that adaptLovableBuild prepared: the target it was
 * built for and the project ID named by the runtime's own URL. The URL and the key are never
 * supplied here, so the caller's comparison with the baked identity still decides.
 */
export function completeLovableRuntime(
  bakedTarget: string,
  runtimeEnv: SupabaseBuildEnvironment,
): void {
  runtimeEnv.MONGEZZ_DEPLOY_TARGET ??= bakedTarget;
  const projectId = undeclaredProjectId(runtimeEnv);
  if (projectId) runtimeEnv.SUPABASE_PROJECT_ID = projectId;
}
