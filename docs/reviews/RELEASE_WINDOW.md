# Release window checklist: C6 and C7 final to production, then main and Publish

- **Status:** checklist for the owner's window. It is not an approval and adds no SQL; every step names a file already reviewed in the repository.
- **Executor:**
  - the owner, or a session he authorizes with production access through the approved transport (`query_database` via Lovable);
  - agents in this repository are not permitted to access production or Publish (CLAUDE.md).
- **Authority:**
  - **C6 apply:** `docs/reviews/c6-apply/`, built by `make_stage_c6.py`, sha256 in `SHA256SUMS`.
  - **C7 final:** `docs/reviews/c7-final/`, including `STOP_RESUME.md` and `fence/`.
  - **Late-request fence:** proven over Lovable on 2026-12-11 (`c7-final/evidence/lovable-lab-late-original/RESULT.md`).

## 0. Before the window (all required)
- [ ] Integration contains everything to release, and release PR #111 (integration → main) is green on its final head: the 13 required checks plus the checks that run only against main.
- [ ] The owner sets the window time and announces it to the stores. From the C6 apply onward the published frontend cannot sell or collect (`STOP_RESUME.md` §0), so financial writes are stopped for the whole window.
- [ ] No Publish, no other migration tool and no manual SQL during the window. Only the approved ledger writer runs.
- [ ] Backup: the owner waived it on 2026-11-27. If he wants one, take it now from Lovable Database settings → export.

## 1. Read-only prechecks on production `1c38f21a`
- [ ] `c6-apply/PRECHECK_target_ledger_read.sql` → exactly 52 / `9235c3834be88ce50dba444bb15b5262` / `a3de2f506b1da505ae41c9fd553c87d7` (the "before C6" row in `STOP_RESUME.md` §1). Anything else: **stop**.
- [ ] `c7-final/PRECHECK_courier_custody_states.sql` → `ro=on` and 0 in all three counts. Otherwise **stop**.

## 2. C6
- [ ] Apply `c6-apply/BUNDLE_C1_C10.sql` (production constants). Check its sha256 against `c6-apply/SHA256SUMS` first.
- [ ] `c7-final/LEDGER_FINGERPRINT.sql` → exactly 62 / `8eec9164…` / `1e6c4c7c…`.
- [ ] `c7-final/VERIFY_C6_CHECKPOINT.sql` → literally `"ok": true` and `"checks": 37`. Otherwise **stop** (`STOP_RESUME.md` §2).

## 3. C7 final, with the late-request fence
- [ ] `c7-final/fence/FENCE_SETUP.sql`. It is refused unless the ledger is exactly 62. Confirm with `FENCE_READ.sql` that the attempt is 1.
- [ ] Generate `attempt_1.sql` with `fence/make_attempt.sh 1 c7-final/BUNDLE_C7_FINAL.sql`. The sha256 in its first line must match `c7-final/SHA256SUMS`. Then send it.
- [ ] Outcomes:
  - **explicit error:** follow `STOP_RESUME.md` §3;
  - **lost reply:** follow `STOP_RESUME.md` §3a. Invalidate with `make_advance.sh 1`, confirm the attempt is 2 with `FENCE_READ`, read the state, and retry only with a new wrapper for the confirmed number. **Never resend an old attempt file.**

## 4. At 64
- [ ] `LEDGER_FINGERPRINT.sql` → exactly 64 / `a6ca7170…` / `1c671404…`.
- [ ] `VERIFY_C7_FINAL.sql` → every field literally `true` (5 ledger and content fields plus 21 function fields), and `ro=on`. Otherwise **stop**, with writes still stopped.
- [ ] `PRECHECK_courier_custody_states.sql` again → all three counts still 0.
- [ ] `fence/FENCE_DROP.sql` → `FENCE_READ` gives `fence_exists=false`.

## 5. Code: main, then Publish
- [ ] Merge #111 into `main`. The ruleset requires a PR and no checks. Merging main alone does not change the live site (RECOVERY-02); only Publish does.
- [ ] In Lovable: **Publish**.

## 6. Live verification, then reopen
- [ ] On the published site, as the owner, in a real store:
  - one keyed sale;
  - one debt collection;
  - one courier order through delivery and settlement;
  - the day-close report.
  Each must succeed without error. No destructive tests on production.
- [ ] Announce to the stores that the window is over. This lifts the stop on financial writes.

## If something fails
- **Before 64:** the C7 bundle is one transaction, so an explicit error leaves 62 (T2). Writes stay stopped until the cause is understood and §2 passes again.
- **After C6 but without C7:** the published frontend still cannot sell or collect. The `EMERGENCY_unblock_*` files exist but are outside this procedure; using them is a separate owner decision.
- **Rollback:**
  - code: revert the main merge through a PR, then Publish;
  - database: forward-only; no applied migration is ever edited.
