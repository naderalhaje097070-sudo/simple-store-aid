import { describe, expect, test } from "bun:test";
import {
  assertSupabaseRuntimeMatchesBuild,
  resolveSupabaseBuildConfig,
} from "../../config/supabase-build-config";
import {
  ALLOWED_ELSEWHERE,
  ALLOWED_ON_VERCEL,
  SIGNALS,
  UNCLEAR,
  buildCases,
  edgeCases,
  environment,
} from "../gate4/sec-env/vercel-cases";

// The build contract only. The same cases against the server wrapper, 600 of them at runtime, run
// in tests/gate4/sec-env/server-boundary.ts.
function builds(env: Record<string, string>): boolean {
  try {
    resolveSupabaseBuildConfig(env);
    return true;
  } catch {
    return false;
  }
}

describe("Vercel environment fence", () => {
  test("accepts exactly the 6 allowed of 120 builds", () => {
    const cases = buildCases();
    expect(cases).toHaveLength(120);
    expect(cases.filter((c) => c.expected)).toHaveLength(6);
    expect(cases.filter((c) => builds(c.env) !== c.expected).map((c) => c.name)).toEqual([]);
  });

  test("accepts the same 7 configurations as before when it is not Vercel", () => {
    expect(ALLOWED_ELSEWHERE).toHaveLength(7);
    for (const [target, database] of ALLOWED_ELSEWHERE) {
      const env = environment(target, database);
      expect(builds(env)).toBe(true);
      expect(() => assertSupabaseRuntimeMatchesBuild(env, env)).not.toThrow();
    }
  });

  test("builds from VERCEL_ENV alone", () => {
    for (const [signal, target, database] of ALLOWED_ON_VERCEL) {
      expect(builds(environment(target, database, { VERCEL_ENV: signal }))).toBe(true);
    }
  });

  test("ci is accepted in development with loopback and nowhere else on Vercel", () => {
    for (const [signal, variables] of Object.entries(SIGNALS)) {
      expect(builds(environment("ci", "loopback", variables))).toBe(signal === "development");
    }
  });

  test.each(Object.entries(UNCLEAR))("refuses a build with %s", (_, variables) => {
    for (const [target, database] of ALLOWED_ELSEWHERE) {
      expect(() => resolveSupabaseBuildConfig(environment(target, database, variables))).toThrow(
        /^SEC_ENV_CONFIG_ERROR: .*VERCEL/i,
      );
    }
  });

  test("binds the runtime to the Vercel environment of the build", () => {
    for (const { name, expected, built, started, bindings } of edgeCases()) {
      if (bindings) continue; // only the server wrapper reads bindings
      let accepted = true;
      try {
        assertSupabaseRuntimeMatchesBuild(built, started);
      } catch {
        accepted = false;
      }
      expect([name, accepted]).toEqual([name, expected]);
    }
  });

  test("negative control: without the Vercel variables the same matrix has 18 wrong builds", () => {
    // Before the fence these variables were not read, so this is what the contract answered.
    const wrong = buildCases().filter(({ env, expected }) => {
      const { VERCEL: _, VERCEL_ENV: __, ...unread } = env;
      return builds(unread) !== expected;
    });
    expect(wrong).toHaveLength(18);
  });
});
