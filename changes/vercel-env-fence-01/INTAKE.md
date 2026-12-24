# VERCEL-ENV-FENCE-01: a Vercel build and its runtime must belong to the same environment

## Intake
- **Type and risk:** security fix, environment validation. High impact: it decides whether the application starts.
- **Authority:** the coordinator's order in the Claude session, 2026-12-24: one task, local only. No push, pull request, merge, deployment, production, permission or payment action.
- **Base:** integration `8de2d9597637f9ada4f0e39b2d0d23d3cb458941`, tree `e2770f38af558e040869c18af3c2042d74ecf5b8`.
- **In scope:** `config/supabase-build-config.ts`, `vite.config.ts`, `src/server.ts`, their tests, the source manifest, records.
- **Out of scope:** Vercel settings and deployments, migrations, dependencies, workflows, the live page.

## Defect (STAGING-DEFECT-REPRO-01)
The build contract compared the declared target with the database, and the runtime with the build. It never read what Vercel says about itself. A production deployment could be built with the preview target and database, and a preview build could be started as production.

## Contract
Vercel is present when `VERCEL` or `VERCEL_ENV` exists, whatever the value. Then:

| `VERCEL_ENV` | Accepted target | Database, by the existing contract of the target |
|---|---|---|
| `production` | `production` | the approved production project only |
| `preview` | `preview`, `staging` | a dedicated project, never the production one |
| `development` | `local`, `ci` | http loopback only |
| missing, blank, unknown, other letter case | none | refused |

- `VERCEL` with any value but `1` is refused, also blank or `0`. It is not read as "not Vercel".
- The environment is baked into the server bundle beside the target and the database. The runtime must have the same one. A build made on Vercel does not start elsewhere, nor the inverse.
- A refused build stops. A refused start answers 500 with the usual error page. The reason is in the server log only, without values of the Vercel variables or any key.
- Without both variables nothing changes.

There is one place with the rule, `resolveSupabaseBuildConfig`; Vite, the server and the tests use it.

## Tests
- `tests/gate4/sec-env/vercel-cases.ts`: the cases, as data. What is allowed is written out, not derived from the code.
- `tests/unit/vercel-env-fence.test.ts`: the build contract, 120 builds, ambiguous values, the binding of runtime to build, and a control that finds the 18 wrong builds again when the Vercel variables are not read.
- `tests/gate4/sec-env/vercel-fence.ts`: the same cases and 600 starts against the real server wrapper. `--root` runs them on another checkout. `server-boundary.ts`, which the Quality workflow already runs, now runs it too and checks the exact counts. No workflow was changed.

The original matrix of STAGING-DEFECT-REPRO-01 is not in the repository and was not at hand. This one was rebuilt from the sizes and rules in the order. On the code before the change it finds 18 of 120 builds and 18 of 600 starts wrong, the same numbers.

## Release conditions
- The Vercel project must expose its system environment variables, at build and at runtime ([Vercel documentation](https://vercel.com/docs/environment-variables/system-environment-variables)). If they are missing at runtime only, every request of a Vercel build is refused with 500. If they are missing at both, the fence cannot see Vercel and the earlier contract alone applies.
- Vercel's production environment needs `MONGEZZ_DEPLOY_TARGET=production`, its preview environment `preview` or `staging` with a project of its own. An environment that is not set up so stops building. That is the purpose.
- A custom Vercel environment whose name appears in `VERCEL_ENV` is refused until it is added on purpose.

## Rollback
Revert the commit. No data step and no setting to undo.

## Follow-ups, not blocking
- `bun test` 1.2.14 silently drops the tests of a `node:test` file, with exit code 0, when a unit test before it imports a module with a top-level `await`. A first version of the tests here made the nine tests of `tests/unit/day-close-operation.test.ts` disappear so. It was found by counting and is avoided here. Nothing in Quality checks the number of unit tests.
- The C5 test helper `close()` in `tests/c5-collection/native.py` can fail if a store's midnight falls between its two requests (Graphify, P3, pull request 118; its thread was open when that was merged). Not changed here.
