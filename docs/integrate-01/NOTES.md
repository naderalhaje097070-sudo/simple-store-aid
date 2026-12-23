# INTEGRATE-01: one candidate for the day close and the integration branch

Local branch, awaiting independent review. No SQL, page, type, permission or `release-finance.yml` change. The real `main` and `integration` branches were only read.
Exact counts, the source commit and the logs are in the receipt of the delivered package.

## Identities

| What | Commit | Note |
|---|---|---|
| main | `249323d07393fc713faf8afe6e47731ac300fa34` | base of the package |
| CI-PIN-01 candidate | `5d75a55b14317522b03f8809166ad1db6cdfb52b`, tree `9c073606a678443cbb62edb5c3b6ba27f3bcfe85` | first parent, kept untouched |
| integration | `64a05e5329946c5b3b94c2982b4e91f42763613d`, tree `aaa503c91252b16cd3ccedbadd74f2bc332c151f` | second parent |
| pull request 115 | `3d0c274` (upgrade.py), `bf438b4` (its pin), merged as `2b5fd56` on 2026-12-12 | the repair |
| pull request 113 | head `f0c88df`, merged as `64a05e5` on 2026-12-12 | documents only |
| common ancestor of candidate and integration | `102d85498df2990fa7c95e64a0b97a045a8af5e0` | second parent of main; same tree as main |

## Why the whole integration branch and not only one file

Integration differs from main by five files. Each belongs to pull request 115 or 113, each has a review record, and all three merge commits equal what git merges by itself, so nothing was slipped in. The merge with the candidate has no conflict. Copying one file would leave two bases that must be joined again later. One merge gives one candidate, and a pull request into integration then shows only the day-close work.

The review records on both pull requests were posted from the owner's account and name another reviewer. This document can confirm that they exist and what they say, not who wrote them.

The manifest was written again by the candidate's tool after the merge. The pin that came with the branch was not taken over.

## Independent look at pull request 115

- **Does it hide a failure?** No. The old seed stopped because main took the old sale and collection functions away from signed-in users. That is wanted. The page uses the keyed functions, and now the seed does too.
- **What decides:** one question to the database before any money moves: may `authenticated` execute `create_sale_with_items`? Only a real true selects the old functions. A refused call stops the test; the other way is never tried.
- **What did not move:** everything in `upgrade.py` outside `seed()` is byte-identical to main: the expected facts, the comparison of old rows, the candidate phase.
- **What it no longer covers:** when main has closed the old functions, no upgrade job sells through them. That matches main. The old way was therefore run once here from main as it was before that release (`1c5276f`, 50 migrations): same facts, all controls passed.

Kept true by tests:
- `tests/release/test_upgrade_seed.py` runs the real `seed()` against a stand-in and catches twelve bent copies. It runs in `day-close-page`.
- Two new cases in `tests/close-day-for-date/contract.py`, on a real database before and after migration 64: the four old sale and collection functions are closed to `anon` and `authenticated`, and an owner who calls them is refused and nothing is written. The first case gives a right inside a transaction that is rolled back, to show that the question can find one.

## Two low notes of the reviewer, closed in their own commit

Both were real false greens, shown by causing the fault in throwaway copies.

| Fault | Old rule | New rule |
|---|---|---|
| the broken page never opened, or a click timed out | counted as caught | lab problem, red |
| the server crashed and came back during a broken SQL copy | 7/7 caught | 0/7, names the lost case |
| the HTTP cases were skipped for a broken SQL copy | 7/7 caught | 0/7, names the skipped cases |

A server that reports trouble of its own (full disk, shutdown, internal error) is treated the same way. That was added after a full disk here broke four page scenarios.

The rules are in `tests/day-close-wire/caught.py` and are tested without a browser or database. No scenario or expected result changed.

## Found on the way, not changed: a race in the money journey

`tests/c5-journey/browser.py`, control `report_read_404_recovered` (and the same line for 503): after the reload button the test waits for the saved net profit and then looks at the "already closed" button at once. The button comes from another read. If that read is slower, the control fails although the page is right.

- Seen once in four runs with every reply 400 ms late. The file and the page are the same as at `5d75a55`.
- Proven in a throwaway copy: with only the other reads 1.5 s late it fails at this control; with one wait for that button it passes 135 of 135.
- It can turn `suite (journey, ...)` red on a slow runner. The fix is one added wait and weakens nothing, but it touches a finance acceptance test, which this task does not include. The owner decides.

## Not verified

- Image `supabase/postgres:17.6.1.106` and GitHub CI on this commit. No new 9/9. Local results are from PostgreSQL 17.12.
- The journey jobs refuse any server but 17.6, so here they stop at that control after their seed and upgrade passed.
- The documents of pull request 113 describe production from another session's report. Nothing here checked production. They count 64 rows in the production ledger; the repository had 63 migration files. "Migration 64" in the day-close documents means the 64th file, not a production row.

## Running it on GitHub, only after the owner's permission

1. **Permission** names the exact commit of the receipt and says "push this branch and open a pull request into integration". It does not cover a merge, a publish or production.
2. **Just before the push:** the tree equals the receipt, `main` is still `249323d`, `integration` is still `64a05e5`. If either moved, stop: merge again locally, write the manifest again, repeat the checks.
3. **Push** only `integrate/day-close-on-g0-g1`, never forced. Open a draft pull request into `integration/g0-g1-reconcile-2026-10-18`, not into `main`.
4. **Fifteen checks must be green on that exact head:** `quality`, `compatibility`, `integrated-quality`, `audit`, nine `suite (...)` jobs, `day-close-page`, `day-close-stack`. The last one waits for a real midnight and can take over an hour. `day-close-stack` and the nine jobs are the first proof on image 17.6.1.106.
5. **On red:** stop, keep the log, name the cause. No expectation, timeout or list is changed to get green. One rerun is allowed only when the log shows a fault of the runner; both runs are reported. `SERVER_CRASH` is a finding about the image, not a flake.
6. **Known risks:** that image was once seen to crash on a refused call; the journey job has timed out under load before (JOURNEY-FLAKE-01) and has the race above.
7. **Green is not a merge.** The merge needs the independent review of `MERGE_DELEGATION.md` and the owner's word. More checks start after a merge into integration (`b5-lifecycle`, `b50-natural-expiry`) and on a later pull request into `main`, which also needs the owner's label.
8. **Publishing** comes after migration `20261222110000` is applied to production, never before.

## Later, separate task

`close_day` and direct writes to `day_closes` stay open. Closing them is its own contract. Publish and Pilot stay on HOLD; the live version is still 7/8.

## Rollback

Drop the branch. If it was merged, revert the merge commit. No data step.
