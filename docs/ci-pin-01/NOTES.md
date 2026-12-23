# CI-PIN-01: pins and CI for the dated day close

Local branch, awaiting independent review. Base `249323d`. No SQL, page or permission change here; the old `close_day` and direct writes to `day_closes` stay as they are.
Exact counts, the source commit and the pin-by-pin list are in the receipt of the delivered package.

## What changed and why

| Where | Before | Now | Why |
|---|---|---|---|
| `candidate_identity.py` | ledger is exactly the 63 migrations of the frozen base | the same 63, byte for byte, then exactly the one reviewed migration `20261222110000` pinned by its blob | the candidate has a new migration; the base stays frozen, so an old migration still cannot change |
| `candidate-63-source.json` | pins of `249323d` | regenerated from the tree by the tool, last | the page, its types, the new files and the tests changed; every changed path is listed in the receipt |
| B5 and B50 stage size | 63 | 64 (63 is refused) | same tables, sale functions and rights were read at 63 and at 64 on local PostgreSQL 17.12 before the number was changed |
| `tests/release/gate.py`, financial files | day-close files not listed | `day-close-operation.ts`, `features/day-close/`, `day-close-guard.ts` listed | they decide which reply counts as saved and when a close may be sent again |
| `tests/release/gate.py`, check D | none | every database function the product calls must be created by a migration of the same commit | a page cannot pass the gate ahead of its function |
| `tests/c5-journey/browser.py` | clicked right after a recovered sale or collection | waits for the invoice that the page opens itself | a real race: with replies 400 ms late the old script failed 2 of 2, the new one passed 2 of 2. No check was removed or relaxed |
| `tests/day-close-wire/journey.py` | a 0.4 s pause hid that race | pause removed | see above |

The names "candidate63" and `candidate-63-source.json` stay: they name the frozen base.

**Left alone on purpose:** the stage manifests `c-source/manifest.json`, `c2-quantity`, `c3-composition`, `c4-sale`, `c5-acceptance`, `c5-collection`, `c5-journey` (`source.json`, `profit-source.json`), `sec-dep-20261102/source.json`, `source54.json`, `integrated-source.json`, `integrated-b-source.json`. They are records of older commits. `docs/RELEASE_COVERAGE.md` forbids rewriting them. Their own workflows, already superseded, stay red as before.

## New workflow: `.github/workflows/day-close.yml`

`release-finance.yml` is byte-identical to the base: nine jobs, same conditions. The new checks are beside it.

- **day-close-page**, no database: the screen across midnight, the page that sends the day of the press (must fail exactly its four cases), and the broken copies of the operation module.
- **day-close-stack**, a disposable Supabase CLI 2.101.0 stack, which uses `supabase/postgres:17.6.1.106`; the job stops if another image runs. Synthetic data only. The test user reaches three loopback ports and nothing else.
  1. The stack starts with 63 migrations. The page is refused plainly, nothing is saved, and the old function is not called instead.
  2. The CLI applies migration 64. Rows, policies, triggers, functions and rights from before must be unchanged. Then the SQL contract runs.
  3. `types.ts` is compared with the types generated from that database.
  4. Broken SQL copies must be caught. The platform role `sandbox_exec` is rebuilt with its default rights and must not reach the function.
  5. The real page and its broken copies run against real Auth, PostgREST and SQL across one real midnight. No clock is moved: the stores live in the time zone whose midnight comes next. That wait can take an hour.
- **Verdict:** `tests/day-close-wire/verdict.py` compares the results with `required.json`, by name. A case that is missing, skipped, repeated, unlisted or failed, another commit, another server version or a stand-in extension makes the job red. `test_verdict.py` removes and bends every result once.

## Found while checking the nine finance jobs: three will fail on `main` as it is

The three `upgrade` jobs of `release-finance` (collection, sale, journey) start from the migrations of `main` and sell through the old function `create_sale_with_items`. Since the release of 2026-12-11, `main` itself no longer lets a signed-in user call it. The seed therefore stops at `main_legacy_sale`.

- **Not caused by this branch:** the untouched base `249323d` stops at the same control on the local stack.
- **Already repaired elsewhere:** `tests/release/upgrade.py` on the integration branch (pull request 115, merged 2026-12-12) sells through the function that `main` grants, with the same amounts and the same expected result. `main` does not have that change.
- **Tried in a throwaway copy:** this branch plus that one file passes the seed, the upgrade and the comparison of old rows in all three jobs, and the full collection and sale jobs.
- **Not applied here:** the task forbids replacing a check of these nine jobs. A pull request into integration brings the file with the merge. A pull request straight into `main` needs it first. After either merge, `candidate-63-source.json` must be written again by its tool.

## Types

`src/integrations/supabase/types.ts` is **not identical** to the generated types. `close_day_for_date` and the other members listed as exact in `types-match.cjs` match. The other differences existed before migration 64, are listed one by one with reasons in `types-known-differences.json`, and any new or vanished one fails. The file was not regenerated: that would change types the app uses outside this task.

## Not verified

- **The Supabase image.** It could not be downloaded here, and no substitute was used. All database results are from local PostgreSQL 17.12 with the real Auth 2.188.1 and PostgREST 14.10.
- **GitHub CI**, including `release-finance` on this commit. It needs a push, which needs the owner's permission. The main steps of its jobs were run locally on the stand-in stack; that is not a 9/9. Its journey suite refuses any server but 17.6, so the same journey was run through `tests/day-close-wire/journey.py`. The steps of the new workflow and of `integrated-quality` were run locally from the workflow files. The CLI, Docker, sudo and the firewall were stand-ins, and tool installation was left out.
- **A possible red on the first run:** image 17.6.1.106 was once seen to crash when a role calls a function it may not execute (`docs/reviews/C6_COMPAT_AND_RECOVERY.md`, section 7). Those calls now run last and alone. A crash is reported as `SERVER_CRASH` and fails; it is never accepted as a refusal.
- A hosted project, production, a real phone.

## For the owner

- Making `day-close-page` and `day-close-stack` required checks is a GitHub setting. Until then a red result does not block a merge by itself.
- `sandbox_exec` cannot call the new function, but it can still insert into `day_closes` directly. That is an existing right, shown by a named test and not changed.

## Low notes of the independent reviewer, recorded only

- A damaged entry in browser storage is read as "no attempt".
- Removing the entry can fail and reject the promise.
- `get_tenant_today_estimate` is heavy.

## Rollback

Revert the CI-PIN-01 commits. No data step. The identity layer then refuses the branch again until migration 64 is also reverted.
