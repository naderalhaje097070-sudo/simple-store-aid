# LEGACY-DAY-CLOSE-01: close the old ways to save a day

- **Date:** 2026-12-23
- **Work mode:** Existing Project Change (NAADF-CMF), rights in the database. Risk: high if applied at the wrong time, because the live page of `main` still uses the old function; low as a local candidate.
- **Authority:** the coordinator's task in the Claude session, at the owner's request. Local only: no push, pull request, merge, deployment, production, live permission or earlier migration.
- **Base:** `8316d1521a1bf7e2a07a1e6e54700df2f7f13347`, tree `799d4e96f7969485bfd6fa9e1e72b9943b14feb6`, checked before the branch was made.
- **Goal:** `close_day_for_date(date, text)` is the only way to close a day.
- **In scope:** migration 65, its tests, the identity contract, the day-close workflow, records.
- **Out of scope:** page, calculations, `main`, other tables that `sandbox_exec` can write.
- **Reproduced first:** at 64 migrations four of the five new cases fail and the two old "known exposure" cases pass.
- **Design, impact, release condition, rollback, tests:** `docs/legacy-day-close-01/DESIGN.md`.
- **Results:** below. They are the author's, not an independent acceptance.

## Results (2026-12-23, isolated, synthetic data)
Tested commit `a74467b37e253ded228fef9412d2bc03e67dc230`, tree `912087bda7f0a5e830ad983d41b7140e28f46292`. The commit after it changes only records.

| Run | Result |
|---|---|
| Day close on the Supabase image 17.6.1.106, `verdict.py stack` | passed: 7 cases at 63, 28 at 64, 30 at 65, 6 comparisons; 7 broken copies of the dated close; 11 incomplete copies of the fence and 14 rights or policies given back, all caught; platform role 11 of 11 |
| Real page across a real midnight (20:00 UTC) | 21 scenarios passed, 13 broken pages caught; before the migration 1 of 1 |
| Screen across midnight without a database, `verdict.py page` | passed: 21, 21 on the broken page, 15 broken units |
| `lab.py` on PostgreSQL 17.12, all six modes | clean 30, upgrade 28, fence 30 and 6 comparisons, negative 7, fence_negative 25, role 11 |
| B5 lifecycle | fresh at 65: 445 checks, 0 failed. Upgrade 41 to 65: 450 checks, 0 failed |
| Finance, nine jobs | 0 failed: journey 197 and 197, collection 108, 88 and 111, sale 58, 38 and 59, quantity 69 |
| Backup and restore, database advisors, catalogue guard (56), committed types | passed |
| Identity 46, integrated 29, G1 17, B5 contract 22, gate 55, verdict 21, refusals 14, seed 2, unit 124, typecheck, lint | passed |

Eight of the nine finance jobs and the first catalogue guard ran on the draft `9541ef24d34f5eaf27498ee5ffa09e18b31f8268`. The tested commit differs from it in `tests/close-day-for-date/lab.py` and its line in the manifest only. Collection fresh was run again on the tested commit, with the guard on the restored database.

Three runs failed first, for reasons outside the migration, and are repeated above:
- The identity fixture has one addition of its own and must count for itself; it now does.
- `role` on an empty cluster had no store and no close to protect. It now makes them. No check was relaxed.
- B5 stopped before its stack started: a temporary file of the Supabase tool in the test clone. The identity contract refused it, correctly. The file was removed.

## Also corrected
The comparison of default privileges in `lab.py` depended on the order in which the server returned equal keys, and once called identical privileges different. Both queries now sort by the whole text. Nothing is left out of the comparison.

## Limits
- GitHub CI has not run on this commit.
- The B5 jobs `billing` and `ssr`, and the workflows G0, B1 and B50, were not run as jobs here.
- Differences from GitHub: `edge-runtime` cannot start here and was left out of the stack; Node 22.24.0 instead of 24.22.1; the preinstalled Chromium instead of the pinned build; no firewall for the test users of the day-close and finance runs. B5 had its own.
- `sandbox_exec` is rebuilt from what was read in production in November 2026. Its memberships were never read. If one of them gives it a right, the migration stops.

## Correction of the rollback (2026-12-24, local, isolated, synthetic data)
Reason, contract and table of rights: `docs/legacy-day-close-01/DESIGN.md`, "Emergency rollback". Tested commit: `3e8076be02a013bfeb2721b5708bbe83e36c9d6d`. The commit that adds this section changes this file only.

| Check | Result |
|---|---|
| Day close on the Supabase image 17.6.1.106, `verdict.py stack` | passed: 7 cases at 63, 28 at 64, 30 at 65, 6 comparisons, 7 and 25 broken copies, role 12, real page 34 across a real midnight |
| New stage `rollback` on the same image | 10 checks, 32 contract cases after the rollback, 9 of 9 wider copies caught |
| `lab.py` on PostgreSQL 17.12, all seven modes | passed, same counts; clean 30 |
| The first version of `rollback.sql` put back under the new tests | refused by the lab and by `test_verdict.py` |
| Screen across midnight without a database, `verdict.py page` | passed: 21, 21 on the broken page, 15 broken units |
| B5 lifecycle | fresh at 65: 445 checks, 0 failed. Upgrade 41 to 65: 450 checks, 0 failed |
| Finance, nine jobs | 0 failed: journey 197 and 197, collection 108, 88 and 111, sale 58, 38 and 59, quantity 69 |
| Backup and restore with its catalogue guard, database advisors, committed types | passed |
| Identity 46, integrated 29, G1 17, B5 contract 22, gate 55, sale identity 18, verdict 22, refusals 14, seed 2, unit 124, typecheck, lint | passed |

Two runs failed first and passed when repeated whole on the same commit, with nothing changed:
- Finance `sale upgrade` stopped while making its seed on the 63 migrations of `main`, before migrations 64 and 65. The test hides the reason and the stack was gone, so the cause is not known.
- B5 fresh could not start its stack: port 54324 was in use. That port lies in the range the system hands out for outgoing connections; what held it was not seen.

Not run: GitHub CI on this commit, the B5 jobs `billing` and `ssr`, and the workflows G0, B1 and B50 as jobs. The other limits above still hold.
