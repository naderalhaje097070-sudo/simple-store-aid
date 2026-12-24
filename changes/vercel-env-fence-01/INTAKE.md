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

## Results (2026-12-24, isolated, synthetic data; the author's, not an independent acceptance)
Tested commit: `0d72a44157c03544b98b44016545228d3934a3d1`. The commit that adds this section changes this file only.

| Check | Before (`8de2d95`) | Tested commit |
|---|---|---|
| 120 builds | 18 wrong | 0 wrong, 6 accepted |
| 600 starts of the real server wrapper | 18 wrong | 0 wrong, 6 accepted |
| 7 configurations without Vercel | 7 accepted | 7 accepted |
| 94 edge cases: ambiguous values, promotion, other platforms, bindings | 85 wrong | 0 wrong |
| Real Vite build, Vercel output, production with the preview target | builds and answers 200 | the build stops |
| Real build for preview, started with `VERCEL_ENV=production` | 200 | 500 |

- **Real builds on the tested commit:** two correct ones build and answer 200 in their own environment; four wrong ones stop. Six wrong starts of the two bundles answer 500, without a reason or a key in the answer.
- **Outside Vercel, real server:** the B5 job `ssr` passed 42 checks: Cloudflare build, start, sign-in in a browser, refusal of a conflicting runtime. Both builds of the Quality workflow passed and left the tracked files alone.
- **B5 lifecycle:** fresh 445 checks, upgrade 450, 0 failed.
- **Finance, nine jobs:** 0 failed: journey 197 and 197, collection 108, 88 and 111, sale 58, 38 and 59, quantity 69; restore and advisors passed.
- **Also passed:** unit 140 (124 before, 16 new), typecheck, lint (0 errors), SEC-ENV probe and boundary, MCP entry 3, identity 46, integrated 29, G1 17, B5 contract 22, release gate and its 55 tests, sale identity 18, day-close verdict 22 and refusals 14.

Failed first:
- Finance `sale fresh` stopped at its first request, creating a test user: the local Auth service answered with a server error. The job does not build or start the application. It passed when repeated whole, on the same commit. Three more resets did not show the error again; the cause is not known.
- The first parallel real builds shared Nitro's work folder in one `node_modules` and mixed their bundles. Each build then got its own folder.

Not run: GitHub CI on this commit, a real Vercel deployment or promotion, the B5 job `billing`, the day-close stack, the workflows G0, B1 and B50 as jobs. `edge-runtime` cannot start here and was left out of the stacks.
