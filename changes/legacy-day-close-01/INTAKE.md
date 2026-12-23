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
- **Results:** in the receipt of the delivered package. They are the author's, not an independent acceptance.

## Also corrected
The comparison of default privileges in `lab.py` depended on the order in which the server returned equal keys, and once called identical privileges different. Both queries now sort by the whole text. Nothing is left out of the comparison.

## Limits
- GitHub CI has not run on this commit.
- `sandbox_exec` is rebuilt from what was read in production in November 2026. Its memberships were never read. If one of them gives it a right, the migration stops.
