import { describe, expect, test } from "bun:test";
import {
  adaptLovableBuild,
  completeLovableRuntime,
  LOVABLE_PREVIEW_IDENTITY,
} from "../../config/lovable-build-adapter";
import {
  APPROVED_PRODUCTION_SUPABASE_TARGET as PRODUCTION,
  assertSupabaseRuntimeMatchesBuild,
  resolveSupabaseBuildConfig,
  type SupabaseBuildEnvironment,
} from "../../config/supabase-build-config";

const KEY = "sb_publishable_offline_contract_fixture";
const LOVABLE = { LOVABLE_SANDBOX: "1" };
const PUBLISH = { command: "build", mode: "production" };
const PREVIEWS = [
  { command: "build", mode: "development" },
  { command: "serve", mode: "development" },
  { command: "serve", mode: "production" },
  { command: "build", mode: "staging" },
];
const fromLovable = { SUPABASE_URL: PRODUCTION.url, SUPABASE_PUBLISHABLE_KEY: KEY };

describe("Lovable build adapter", () => {
  test("changes nothing away from Lovable, so a missing target still fails", () => {
    for (const processEnv of [
      {},
      { LOVABLE_SANDBOX: "0" },
      { LOVABLE_SANDBOX: "" },
      { DEV_SERVER__PROJECT_PATH: "" },
      { VERCEL: "1", VERCEL_ENV: "production" },
      { CI: "true", NODE_ENV: "production" },
    ]) {
      for (const run of [PUBLISH, ...PREVIEWS]) {
        const result = adaptLovableBuild(fromLovable, processEnv, run);
        expect(result.adapted).toBe(false);
        expect(result.env).toBe(fromLovable);
        expect(() => resolveSupabaseBuildConfig(result.env)).toThrow(
          "MONGEZZ_DEPLOY_TARGET is required",
        );
      }
    }
  });

  test("a marker in an env file is not a Lovable machine", () => {
    const env = { ...fromLovable, LOVABLE_SANDBOX: "1" };
    expect(adaptLovableBuild(env, {}, PUBLISH)).toEqual({ env, adapted: false });
  });

  test("a declared target is never replaced, not even a blank one", () => {
    for (const target of ["ci", "staging", "production", "unknown", ""]) {
      const env = { ...fromLovable, MONGEZZ_DEPLOY_TARGET: target };
      for (const run of [PUBLISH, ...PREVIEWS]) {
        expect(adaptLovableBuild(env, LOVABLE, run)).toEqual({ env, adapted: false });
      }
    }
  });

  test("the published build is production with the approved project only", () => {
    for (const marker of [LOVABLE, { DEV_SERVER__PROJECT_PATH: "/dev-server" }]) {
      for (const supplied of [
        fromLovable,
        { VITE_SUPABASE_URL: PRODUCTION.url, VITE_SUPABASE_PUBLISHABLE_KEY: KEY },
        { ...fromLovable, SUPABASE_PROJECT_ID: PRODUCTION.projectId },
      ]) {
        const { env, adapted } = adaptLovableBuild(supplied, marker, PUBLISH);
        expect(adapted).toBe(true);
        expect(env.MONGEZZ_DEPLOY_TARGET).toBe("production");
        expect(resolveSupabaseBuildConfig(env)).toEqual({ ...PRODUCTION, publishableKey: KEY });
      }
    }
  });

  test("the published build is refused when Lovable's values are missing or wrong", () => {
    const refused: Array<[SupabaseBuildEnvironment, string]> = [
      [{}, "missing explicit Supabase configuration"],
      [{ SUPABASE_URL: PRODUCTION.url }, "SUPABASE_PUBLISHABLE_KEY"],
      [{ SUPABASE_PUBLISHABLE_KEY: KEY }, "SUPABASE_URL"],
      [{ ...fromLovable, SUPABASE_PROJECT_ID: "" }, "SUPABASE_PROJECT_ID"],
      [{ ...fromLovable, SUPABASE_PROJECT_ID: "other" }, "do not match"],
      [{ ...fromLovable, SUPABASE_URL: "https://other.supabase.co" }, "approved production"],
      [{ ...fromLovable, SUPABASE_URL: "http://127.0.0.1:54321" }, "SUPABASE_PROJECT_ID"],
      [{ ...fromLovable, SUPABASE_URL: "not a url" }, "SUPABASE_PROJECT_ID"],
      [{ ...fromLovable, VITE_SUPABASE_URL: "https://other.supabase.co" }, "same project"],
      [{ ...fromLovable, VITE_SUPABASE_PUBLISHABLE_KEY: "sb_publishable_other" }, "must match"],
      [{ ...fromLovable, SUPABASE_PUBLISHABLE_KEY: "sb_secret_fixture" }, "secret key"],
    ];
    for (const [supplied, message] of refused) {
      const { env } = adaptLovableBuild(supplied, LOVABLE, PUBLISH);
      expect(() => resolveSupabaseBuildConfig(env)).toThrow(message);
    }
  });

  test("every other build on Lovable is offline, whatever Lovable supplies", () => {
    const everything = {
      VITE_SUPABASE_URL: PRODUCTION.url,
      VITE_SUPABASE_PUBLISHABLE_KEY: KEY,
      VITE_SUPABASE_PROJECT_ID: PRODUCTION.projectId,
      ...fromLovable,
      SUPABASE_PROJECT_ID: PRODUCTION.projectId,
    };
    for (const run of PREVIEWS) {
      for (const supplied of [{}, fromLovable, everything]) {
        const { env, adapted } = adaptLovableBuild(supplied, LOVABLE, run);
        expect(adapted).toBe(true);
        expect(env).toEqual(LOVABLE_PREVIEW_IDENTITY);
        expect(resolveSupabaseBuildConfig(env).url).toBe("http://127.0.0.1:9");
      }
    }
  });
});

describe("Lovable runtime", () => {
  const baked = adaptLovableBuild(fromLovable, LOVABLE, PUBLISH).env;
  const complete = (runtime: SupabaseBuildEnvironment) => {
    completeLovableRuntime("production", runtime);
    return runtime;
  };

  test("fills the target and the project ID, and nothing else", () => {
    expect(complete({ ...fromLovable })).toEqual({
      ...fromLovable,
      MONGEZZ_DEPLOY_TARGET: "production",
      SUPABASE_PROJECT_ID: PRODUCTION.projectId,
    });
    expect(complete({})).toEqual({ MONGEZZ_DEPLOY_TARGET: "production" });
  });

  test("never replaces a declared target or project ID", () => {
    const declared = {
      ...fromLovable,
      MONGEZZ_DEPLOY_TARGET: "staging",
      SUPABASE_PROJECT_ID: "other",
    };
    expect(complete({ ...declared })).toEqual(declared);
  });

  test("the baked identity still decides", () => {
    const check = (runtime: SupabaseBuildEnvironment) => () =>
      assertSupabaseRuntimeMatchesBuild(baked, complete(runtime));
    expect(check({ ...fromLovable })).not.toThrow();
    expect(check({})).toThrow("missing explicit Supabase configuration");
    expect(check({ ...fromLovable, SUPABASE_PUBLISHABLE_KEY: "sb_publishable_other" })).toThrow(
      "does not match baked build configuration",
    );
    expect(check({ ...fromLovable, SUPABASE_URL: "https://other.supabase.co" })).toThrow(
      "approved production",
    );
    expect(check({ ...fromLovable, MONGEZZ_DEPLOY_TARGET: "ci" })).toThrow("production");
  });
});
