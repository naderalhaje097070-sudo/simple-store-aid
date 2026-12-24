// The cases of the Vercel environment fence. Data only, and no top-level await: Bun 1.2.14 silently drops
// the node:test files that run after a unit test which imports an asynchronous module.
export type Env = Record<string, string>;
type Database = { url: string; projectId: string } | null;

export const PUBLIC_KEY = "sb_publishable_fence_fixture";
export const SERVER_SECRET = "server-only-fence-fixture";
export const DATABASES: Record<string, Database> = {
  production: {
    url: "https://dahzkekdirrngnkcxinv.supabase.co",
    projectId: "dahzkekdirrngnkcxinv",
  },
  preview: { url: "https://preview-fixture.supabase.co", projectId: "preview-fixture" },
  staging: { url: "https://staging-fixture.supabase.co", projectId: "staging-fixture" },
  loopback: { url: "http://127.0.0.1:54321", projectId: "loopback-fixture" },
  // The production host under another project's name.
  mismatched: { url: "https://dahzkekdirrngnkcxinv.supabase.co", projectId: "preview-fixture" },
  missing: null,
};
export const SIGNALS: Record<string, Env> = {
  production: { VERCEL: "1", VERCEL_ENV: "production" },
  preview: { VERCEL: "1", VERCEL_ENV: "preview" },
  development: { VERCEL: "1", VERCEL_ENV: "development" },
  "without VERCEL_ENV": { VERCEL: "1" },
};
export const TARGETS = ["local", "preview", "staging", "production", "missing"];

// Written out, not derived from the code under test: Vercel environment, target, database.
export const ALLOWED_ON_VERCEL = [
  ["production", "production", "production"],
  ["preview", "preview", "preview"],
  ["preview", "preview", "staging"],
  ["preview", "staging", "preview"],
  ["preview", "staging", "staging"],
  ["development", "local", "loopback"],
] as const;
export const ALLOWED_ELSEWHERE = [
  ["local", "loopback"],
  ["ci", "loopback"],
  ["preview", "preview"],
  ["preview", "staging"],
  ["staging", "preview"],
  ["staging", "staging"],
  ["production", "production"],
] as const;

export function environment(target: string, database: string, signal: Env = {}): Env {
  const db = DATABASES[database];
  return {
    ...(target === "missing" ? {} : { MONGEZZ_DEPLOY_TARGET: target }),
    ...(db ? { VITE_SUPABASE_URL: db.url, VITE_SUPABASE_PROJECT_ID: db.projectId } : {}),
    VITE_SUPABASE_PUBLISHABLE_KEY: PUBLIC_KEY,
    ...signal,
  };
}

/** Every signal, target and database: 4 x 5 x 6. */
export function buildCases() {
  return Object.entries(SIGNALS).flatMap(([signal, variables]) =>
    TARGETS.flatMap((target) =>
      Object.keys(DATABASES).map((database) => ({
        name: `Vercel ${signal}, target ${target}, database ${database}`,
        expected: ALLOWED_ON_VERCEL.some(
          ([s, t, d]) => s === signal && t === target && d === database,
        ),
        env: environment(target, database, variables),
      })),
    ),
  );
}

// Ambiguous values. Each is added to a configuration that is accepted without it.
export const UNCLEAR: Record<string, Env> = {
  "unknown environment": { VERCEL: "1", VERCEL_ENV: "staging" },
  "other letter case": { VERCEL: "1", VERCEL_ENV: "Production" },
  "two environments": { VERCEL: "1", VERCEL_ENV: "preview,production" },
  "name of an object property": { VERCEL: "1", VERCEL_ENV: "constructor" },
  "blank environment": { VERCEL: "1", VERCEL_ENV: " " },
  "only a blank environment": { VERCEL_ENV: "" },
  "blank VERCEL": { VERCEL: "" },
  "VERCEL is 0": { VERCEL: "0" },
  "VERCEL is true": { VERCEL: "true", VERCEL_ENV: "production" },
  "VERCEL is 0 with an environment": { VERCEL: "0", VERCEL_ENV: "preview" },
};

type Start = { name: string; expected: boolean; built: Env; started: Env; bindings?: Env };

/** What the matrix does not reach: ambiguous values, promotion, other platforms, bindings. */
export function edgeCases(): Start[] {
  const preview = environment("preview", "preview", SIGNALS.preview);
  const production = environment("production", "production", SIGNALS.production);
  const elsewhere = environment("production", "production");
  return [
    ...Object.entries(UNCLEAR).flatMap(([name, variables]) =>
      ALLOWED_ELSEWHERE.map(([target, database]) => ({
        name: `${name}, target ${target}, database ${database}`,
        expected: false,
        built: environment(target, database),
        started: environment(target, database, variables),
      })),
    ),
    ...ALLOWED_ON_VERCEL.flatMap(([signal, target, database]) => {
      const there = environment(target, database, SIGNALS[signal]);
      const outside = environment(target, database);
      const name = `Vercel ${signal}/${target}/${database}`;
      return [
        { name: `${name} started elsewhere`, expected: false, built: there, started: outside },
        { name: `built elsewhere, ${name}`, expected: false, built: outside, started: there },
        {
          name: `${name} with VERCEL_ENV alone`,
          expected: true,
          built: there,
          started: { ...outside, VERCEL_ENV: signal },
        },
      ];
    }),
    {
      name: "preview build promoted, only the Vercel environment changes",
      expected: false,
      built: preview,
      started: { ...preview, ...SIGNALS.production },
    },
    {
      name: "preview build promoted, all variables of production",
      expected: false,
      built: preview,
      started: production,
    },
    {
      name: "production build started as preview",
      expected: false,
      built: production,
      started: preview,
    },
    {
      name: "a binding says Vercel, the process does not",
      expected: false,
      built: elsewhere,
      started: elsewhere,
      bindings: { VERCEL_ENV: "production" },
    },
    {
      name: "a binding contradicts the process",
      expected: false,
      built: production,
      started: production,
      bindings: { VERCEL_ENV: "preview" },
    },
    {
      name: "a binding repeats the process",
      expected: true,
      built: production,
      started: production,
      bindings: SIGNALS.production,
    },
  ];
}
