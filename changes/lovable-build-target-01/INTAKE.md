# LOVABLE-BUILD-TARGET-01: Lovable can build and start the application under SEC-ENV-001

## Intake
- **Type and risk:** defect fix, environment validation. High impact: it decides whether the published site can be built and whether it answers.
- **Authority:** the owner's instruction in the Claude session, 2026-12-24: prepare the build fix locally only, no push and no publishing.
- **Base:** `854a184c30f310d7f61da11ff651f91403c86a5a` (branch `lovable-sync`, three commits of Lovable's bot on main `249323d`).
- **In scope:** a Lovable adapter, `vite.config.ts`, `src/server.ts`, tests, one Quality step, the dependency admission and formatting that Lovable's sync needs, the source manifest, records.
- **Out of scope:** Lovable settings, publishing, production, migrations, the business code, `integration`.

## Defect
Every build must declare `MONGEZZ_DEPLOY_TARGET`. Lovable has no place to declare it, so its build stops with `SEC_ENV_CONFIG_ERROR: MONGEZZ_DEPLOY_TARGET is required` (reported by Lovable on 2026-12-13 for `node scripts/build.mjs --mode development`) and Lovable blocks publishing. Reproduced here on the base for both build commands.

Two more obstacles stand behind that message:
1. **The same rule runs when the site starts.** A build that passes but starts without the target answers 500 to every request. A fix of the build alone would publish a dead site.
2. **The project ID.** The rule wants it at build and at start. Lovable's documentation names the URL and the key, not the ID.

## Contract
`changes/sec-env-001/CHANGE_DESIGN.md` allows a Lovable production path only through "an explicit reviewed adapter". This is `config/lovable-build-adapter.ts`. It acts only when Lovable's own marker is in the process environment (`LOVABLE_SANDBOX=1` or `DEV_SERVER__PROJECT_PATH`, the two markers Lovable's Vite wrapper uses) and no target is declared.

| On Lovable's machine | Target | Database |
|---|---|---|
| `vite build` in production mode (the published build) | `production` | the approved project only; the URL and the key must come from Lovable |
| `build:dev`, the dev server, any other mode (preview) | `local` | none: an address no browser can reach, whatever Lovable supplies |

- Anywhere else nothing changes: a missing target still stops the build.
- A declared target always wins, also a blank or unknown one, which is refused as before.
- A bundle the adapter built carries a mark. When it starts, the server may fill in the target it was built for and the project ID named by its own URL. The URL and the key are never filled in, and they must equal those of the build.
- No key and no secret is stored in the repository.

## For the reviewer to accept or refuse
- SEC-ENV-001 says not to infer production from Vite's mode. Here the mode never grants production alone: it selects, on a machine Lovable marked, which of the two reviewed identities applies. It is still a rule about mode, and only a reviewer can accept it.
- For a bundle built on Lovable, a missing target at start is no longer an error by itself. A different URL or key still is.
- Lovable's preview will build but show the error page. It has no database of its own, and the rule forbids it the production one.

## Not proven here
- **Whether Lovable gives the published build the URL and the key.** If it does not, the build stops with `missing explicit Supabase configuration` and nothing is published. This is likely enough to check first: Lovable's documentation, read only through a search summary, says build values come from a committed `.env`, this repository has not had one since `ffa6d0d`, and commit `47a4dc5` was made in July because the preview lacked them. The remedy would be to commit the public URL and key in a file that only the adapter reads. That needs the owner's approval. A plain `.env` is not the remedy: Bun and Vite would load production values into every local run and test.
- Whether the published build carries Lovable's marker. Its wrapper treats published and preview builds alike under that marker, which suggests so. Without it the build stops as today.
- Whether the running site receives `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY`, and whether that key equals the build's. If not, every request answers 500.

Before any merge, the owner can settle these four points with one read-only question to Lovable, by names only and without values.

## Lovable's sync
- `previewAuthStorage.ts` had 37 formatting errors. Formatted, no other change.
- `@lovable.dev/vite-tanstack-config` 2.26.5 → 2.28.0 is admitted by `tests/sec-dep-20261210-glob`: one row, exact version, exact bytes, release age. The lock integrity equals the registry's archive, and the installed files equal it. The new code runs while building or in the preview: a list of used packages, a token for preview assets, development tags. Its dependencies are unchanged.

## Results (2026-12-24, isolated; the author's, not an independent acceptance)
Tested commit: `0f3bdc66a635b58449008b8f660ec1df9cd26889`. The commit that adds this section changes records only.

| Check | `854a184` | Tested commit |
|---|---|---|
| Published build on a simulated Lovable machine, with URL and key | stops | builds |
| `build:dev` there | stops | builds, no production address or key in the browser files |
| Published build there without URL or key | stops | stops, names what is missing |
| Build elsewhere without a target | stops | stops |
| The built server on Cloudflare's local runtime, Lovable's two values | not possible | `/auth` answers 200 with the sign-in form |
| Same server: other key, other project, no URL, nothing, target `staging` | not possible | 500 each |
| Preview server, with or without production values | not possible | 500 |
| Lint | 37 errors | 0 errors, 17 warnings |
| Dependency graph check | fails | passes, 5 tests |

- **New tests:** unit 9; the server wrapper 13 starts; 8 real builds, of which four also start the built server three times.
- **Broken copies:** 12 of 12 were caught, among them the fix of the build without the start (500), production for every mode, and the marker read from a file.
- **Also passed:** unit 123 (114 before), typecheck, generated format, the earlier server boundary, both builds of Quality, browser containment 67, financial read UI, identity 39 and 29, B5 contract 14, sale identity, all earlier dependency layers.
- **Trial merge into integration `c95e22c`:** the application files merge without conflict. Unit 149, typecheck, both boundaries and the Vercel fence pass. A Lovable bundle does not start on Vercel. Conflicts remain in `types.ts` (already there with Lovable's sync alone), the dependency check and the source manifest; the merge must re-pin the last two.

Failed, not caused by this change: `tests/c4-sale/history.test.cjs`, cases 36 and 37, fail in the same way on main `249323d` and on `854a184`. They pin files to the state of C4, as the header of `c4-sale.yml` says. Not changed here.

Not run: GitHub CI, the finance and B5 jobs, a real Lovable build or publication, any request to production.

## Rollback
- Before publishing: revert the commit. No data step and no setting to undo.
- After publishing: publish an earlier version in Lovable. The version that was live before the release window cannot sell or collect against the current database (C6), so check sign-in and one sale straight after publishing.
