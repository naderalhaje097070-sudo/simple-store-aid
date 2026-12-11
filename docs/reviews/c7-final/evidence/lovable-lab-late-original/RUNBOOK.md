# Close the Lovable gap: late original refused by the C7 final fence (lab `cac0a567` only)

**Purpose:** prove over Lovable `query_database` what the 2026-12-02/03 round did not prove (`../lovable-lab-c6-2026-12-02/RESULT.md` §"What this round does NOT prove"):
- **(G1)** an original request whose reply was lost, and which reaches the server after the invalidation, is refused with `STALE_REQUEST` and changes nothing;
- **(G2)** a request that arrives while the invalidation holds the fence lock waits on the lock, and is then refused the same way.

**Owner decision:** «سكرها» (close the gap first), 2026-12-11, before any production step.

**Not in scope:** production `1c38f21a`, any merge, any Publish and any `pg_cron` job. The run uses the isolated, unpublished lab `cac0a567-a268-4488-880b-961c76603cb3` ("Transaction Test Lab") only.

## Why no lab reset is needed
- The lab stays where the owner stopped it on 2026-12-03: ledger 64 / `a6ca7170…` / `6eae798d…`, fence `monjez_private.c7_final_fence` at attempt 2.
- Every attempt file checks the fence right after taking lock `7202611201`. This comes **before** the bundle body and its ledger guard: see `../../fence/make_attempt.sh` and the `DO $fence$` block at the top of each `attempt_N.sql`.
- So at 64 the two possible refusals are distinguishable:
  - `STALE_REQUEST attempt N` proves the fence refused the request;
  - `LEDGER_STATE_MISMATCH` would mean the fence let it through and only the ledger guard stopped it, which **fails** this run.

## Files (this directory; md5 in `MD5SUMS`, sha256 in `SHA256SUMS`)

| File | What it is |
|---|---|
| `attempt_2.sql`, `attempt_3.sql`, `advance_2.sql` | Byte-identical to `../lovable-lab-c6-2026-12-02/build/c7f/` (lab-constant bundle sha256 `7bd89bcd…`). Each is reproduced byte for byte by `fence/make_attempt.sh` or `make_advance.sh`. |
| `advance_3.sql` | `make_advance.sh 3` (3 → 4), unchanged generator output. |
| `advance_3_lab_hold.sql` | `advance_3.sql` plus one **lab-only** block after the lock. It waits for at most 100 s until a session is seen waiting on lock `7202611201` (classid 1, objid 2907643905, objsubid 1), and records that waiter in `lab_fetch.lock_observation`. The generator's advance block is unchanged. |
| `late_original_2_lab.sql` | **Lab-only** delayed original. It waits for at most 100 s until the fence is no longer 2, then runs the md5-checked `attempt_2.sql` through the existing lab helper `lab_fetch.run_fenced_recorded(seq, tag)`, which records the outcome in `lab_fetch.log` in the same transaction. Replace `:seq` with the `lab_fetch.src` sequence of `attempt_2.sql`. |

**Bounds:** every wait is ≤100 s, under the server `statement_timeout` of 2 min (`mgmt-api`, measured 2026-12-03). The waits are event-driven rather than fixed sleeps, because the fixed `pg_sleep` timing missed the window by 22 s on 2026-12-03.

## Procedure (each step is one `query_database` call; never resend blindly after a timeout)
0. **Fetch the six files.** Fetch them into `lab_fetch.src` exactly as on 2026-12-02 (§1 there): `pg_net` from `raw.githubusercontent.com` at **this commit**, using new sequence numbers (suggested 201–206). Check each md5 on the server against `MD5SUMS`. Stop on any mismatch.
1. **Baseline, read only:**
   - `FENCE_READ.sql` must give `current_attempt=2`;
   - the ledger must be 64 / `a6ca7170…` / `6eae798d…`;
   - `VERIFY_C7_FINAL.sql` (lab constants, seq 107) must be 26/26;
   - there must be no advisory lock and `cron.job` must have 0 rows.
2. **G1, step 1:** send `late_original_2_lab.sql`. It polls and holds no lock. It is expected to time out at the client after 60 s; that is the lost reply.
3. **G1, step 2:** as soon as the client returns, send `advance_2.sql` verbatim. It commits 2 → 3 at once.
4. **G1, read only:**
   - the `lab_fetch.log` row tagged `late-original-attempt-2` must hold **`STALE_REQUEST attempt 2`**;
   - `FENCE_READ` must be 3;
   - the ledger must be unchanged at 64 / `a6ca7170…` / `6eae798d…`.
5. **G2, step 1:** send `advance_3_lab_hold.sql`. It takes the lock and waits for a waiter; the client is expected to time out after 60 s.
6. **G2, step 2:** as soon as the client returns, send `attempt_3.sql` verbatim. It waits on the lock until the holder records it and commits 3 → 4. Expected result: **`ERROR: STALE_REQUEST attempt 3`**.
7. **G2, read only:**
   - `lab_fetch.lock_observation` must have one row with `waiter_wait_event = 'Lock/advisory'`;
   - `FENCE_READ` must be 4;
   - the ledger must be unchanged.
8. **Repeat safety:**
   - `advance_3.sql` again → `NOTICE FENCE_ALREADY_ADVANCED to 4`, still 4;
   - `advance_2.sql` again → `FENCE_UNEXPECTED current 4`, still 4.
9. **Final, read only:**
   - `VERIFY_C7_FINAL.sql` still 26/26;
   - no advisory lock;
   - `cron.job` has 0 rows.
   - **Leave the fence in place** (no drop), as on 2026-12-03.

## Pass criteria (all required; any other outcome fails and is recorded as failed)
- **G1:** `STALE_REQUEST attempt 2` is recorded for the late original, and nothing changes.
- **G2:** the waiter is observed on the fence lock, then `STALE_REQUEST attempt 3`, and nothing changes.
- The ledger and VERIFY_C7_FINAL are identical before and after, and no cron job exists.

## Local rehearsal (2026-12-11, PostgreSQL 16.15, disposable cluster, only the fence table and a sentinel)
| Case | Result |
|---|---|
| G1 | The late original woke when the fence left 2 and was refused: `ERROR: STALE_REQUEST attempt 2`. Fence 3; sentinel unchanged. |
| G2 | The holder recorded the waiter (`Lock/advisory`) and committed 3 → 4. The waiting request was refused: `ERROR: STALE_REQUEST attempt 3`. Sentinel unchanged. |
| Repeat | `advance_3` again → `FENCE_ALREADY_ADVANCED to 4`. Delayed `advance_2` → `FENCE_UNEXPECTED current 4 (expected 2 or 3)`. |
| Defect found and fixed before use | The first version of the hold block never saw the waiter. `pg_stat_activity` is snapshotted once per transaction, so the join kept returning the first, empty, state. The fix is `pg_stat_clear_snapshot()` on every iteration; after it, G2 recorded the waiter. |

The local rehearsal proves the files and the ordering logic only. **It is not the Lovable proof.** The gap closes only when steps 1–9 pass on `cac0a567` through `query_database`.
