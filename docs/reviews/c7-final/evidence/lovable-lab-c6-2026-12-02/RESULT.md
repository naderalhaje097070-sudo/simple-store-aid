# C6 checkpoint and C7 final fence on the Lovable lab: real lost reply, 2026-12-02/03

This is the batch requested in Codex review 6149056094 on #108. It ran only on the isolated lab project `cac0a567-a268-4488-880b-961c76603cb3` ("Transaction Test Lab", unpublished), through the Lovable `query_database` connector.

**Not touched:**
- Production `1c38f21a` was not touched, and no customer data was used.
- There was no merge, no Publish, no deploy and no dependency change.

**Package:** branch `claude/c6-c7-final-bundle`, head `411d20c8304528cc0eb2490d3df323118f40c4a9`. The lab-constant builds are in `build/` (`BUILD_SHA256SUMS`).

## 1. How the files reached the lab (no retyping of the large files)
- The lab DB itself fetched each file with `pg_net` from `raw.githubusercontent.com` at pinned commits into `lab_fetch.src`, and the md5 was checked on the server against the local `git` copy:
  - seq 1–50: `main` `1c5276f` migrations;
  - seq 51: `183dc50` `20261107214500_sec_email_queue_service_only.sql`;
  - seq 52: `replica_drift.sql`@`a54f8c8`;
  - seq 101–112: the files below at `411d20c`.
- All 64 fetched files matched md5 (52 base, 312,434 B; 12 at 411d20c).
- No Lovable credits were used.

| seq | file at `411d20c` | md5 |
|---|---|---|
| 101 | `docs/reviews/c6-apply/BUNDLE_C1_C10.sql` (production constants, negative control) | `0010a7ac1c0a1b61040b06996148b5c3` |
| 102 | `build/c6/BUNDLE_C1_C10.sql` (lab constants) | `2eb841ab05a774af988cadbd4119742e` |
| 103 | `build/c7f/VERIFY_C6_CHECKPOINT.sql` | `550bd5332ec9aadc55430abc5200efa9` |
| 104 | `build/c7f/attempt_1.sql` | `8ec3999f0b67c824ca558469547089c2` |
| 107 | `build/c7f/VERIFY_C7_FINAL.sql` | `2e7c662cb5fe4d5d8a2b94691e1a1a72` |
| 108 | `fence/FENCE_SETUP.sql` | `3e60d69490f8f2fe720e55f0ca8a914e` |
| 111 | `build/c7f/advance_1.sql` | `1734a53995aaa4050124eda63fbbee38` |

## 2. Real C6 checkpoint (2026-12-02)
- **Base:** the real `main` schema (the 50 migrations), plus the production stage-file and the drift, applied in order. Result: 22 public tables, 44 functions.
- **Ledger C0** equals the local replica: 52 / `9235c3834be88ce50dba444bb15b5262` / `6202580639694c5c2d0bfe36af2079fe`. The text of 5 production-only versions is not in the repository, so they hold lab placeholders.
- **Negative control:** the production `BUNDLE_C1_C10.sql` (seq 101) was refused with `P0001 LEDGER_CONTENT_MISMATCH before 20260815170000`. The ledger stayed at 52.
- **The lab C6 bundle** (seq 102) reached 62 / `8eec91642011d297ca5504cebda430ef` / `f4a20824ab459cc3a67bdb15e3fd90ce`.
- **`VERIFY_C6_CHECKPOINT.sql`** (seq 103, lab constants): `{"checks":37,"failed":[],"ok":true,"ro":"on"}`.

## 3. Connector timeout: measured, and the server keeps running (2026-12-03)
- **Probe:** a harmless call made of a committed start marker, then `pg_sleep(100)`, then a committed end marker.
- **Client side:** the connector returned `timed out after 60s. The outcome is unknown`.
- **Server side:**
  - Backend pid 1547022 (`application_name=mgmt-api`, `statement_timeout=2min`) started at 07:52:43.449.
  - It was still `active` at 07:54:02, 78.8 s after start and after the client had given up.
  - It committed the end marker at 07:54:23.480, 100.03 s after start, and then ended.
- **Conclusion:** over this transport, a reply can be lost while the server-side work goes on to commit. This is a real lost reply, not a resend.

## 4. Fence run with a real lost reply (direct Lovable calls, no pg_cron)
No cron job was created in this batch. One `cron.schedule` call was attempted and refused (§6).

| UTC (server) | Call / event | Result |
|---|---|---|
| — | `FENCE_SETUP.sql` sent verbatim, then `FENCE_READ.sql` | `fence_exists=true`, `current_attempt=1` |
| 08:01:35.99 | Original call: committed start marker (pid 1547852, `mgmt-api`), `pg_sleep(80)`, then attempt 1 (seq 104) | — |
| ≈08:02:36 (start + 60 s, client clock) | Connector timeout | `timed out after 60s`, so the reply was lost |
| 08:02:52.00 | Read-only state read, per the protocol (no blind resend) | ledger 62 / `8eec9164…` / `f4a20824…`; fence attempt 1. pid 1547852 is still `active`, `Timeout/PgSleep` |
| **08:02:56.06** | The original wakes and attempt 1 runs | **`APPLIED`**: the recorded result row in the same transaction, which then committed |
| 08:03:18.08 | Invalidation `advance_1.sql`, sent verbatim plus a lab-only block after the lock that waits up to 45 s for a waiter and records the lock holders | lock taken 22 s **after** the original had committed |
| 08:04:05.17 | Holder records the sessions on advisory lock 7202611201 | only itself (pid 1547893, granted); **no waiter** |
| after 08:04:05 | Holder commits | fence 1→2. `advance_1` does not check the ledger, so it advanced after F had applied |
| 08:07 | `VERIFY_C7_FINAL.sql` sent verbatim (read only) | **26/26 true**, `ro=on`: ledger_rows/versions/content, f1, f2, and 7 checks × 3 functions |
| 08:07:41 | Read-only final state | see §5 |

**Lab-only wrapper used for the original:** `lab_fetch.run_fenced_recorded(seq, tag)` runs the md5-checked bytes of `attempt_1.sql` inside the caller's `BEGIN ISOLATION LEVEL READ COMMITTED; … COMMIT;`.
- It removes the file's own outer `BEGIN…;` and `COMMIT;` lines.
- It records the outcome (`APPLIED`, or SQLSTATE plus message) in `lab_fetch.log` in the same transaction, so the result survives the lost reply.
- It runs the body inside a PL/pgSQL exception block, which is a subtransaction; on success this does not change what commits.

### What this round proves
- **A lost reply after a successful commit is real on Lovable.** The client got a timeout and the server committed:
  - original start 08:01:35.99;
  - client timeout ≈08:02:36;
  - commit 08:02:56.06.
- **F applied exactly once.** VERIFY_C7_FINAL 26/26 true. Ledger 64 / `a6ca71705682237fc4bc6b93c4f782b5` / `6eae798de82d5ad7d53eb0f85fe2b490`. F1 `20261120140000` and F2 `20261120150000` have one row each, `created_by=claude-c6`.
- **The state read during a lost reply can be stale.** At 08:02:52 the read showed 62 / attempt 1 while the original was still in flight, and it committed 4 s later. The protocol's "read, then invalidate, then retry" does not by itself tell you whether an in-flight original will commit; the fence and the ledger guard decide that at run time.
- **Invalidation after commit is harmless to state.** The fence moved to 2 at 64 and nothing else changed.

### What this round does NOT prove
- **Refusal of the late original was not tested.** The invalidation committed after the original's commit, so the original was never refused (`STALE_REQUEST` did not occur).
- **The lock-waiting variant was not observed over Lovable.** No session waited on lock 7202611201 while the invalidation held it.
- **That case rests only on local PostgreSQL evidence.** This is T7 in `evidence/fence_selftest.txt`, which is separate from this Lovable evidence.
- **Retry after invalidation was not run.** This round has no retry of attempt 2 and no refusal of a resend.
- **The rest of the fence sequence was not run:** `FENCE_DROP`, a late `FENCE_SETUP`, and a late attempt after the drop.
- **The late original was not sent verbatim.** It went through the lab wrapper above, not as the raw file text. `FENCE_SETUP`, `FENCE_READ`, `advance_1` (plus the marked lab block) and `VERIFY_C7_FINAL` were sent verbatim.

## 5. Where the test stops (owner instruction 2026-12-03: no reset, no second drill, no recurring cron)
Final read-only state at 08:07:41:
- **Ledger:** 64 / `a6ca7170…` / `6eae798d…`.
- **Fence:** `monjez_private.c7_final_fence` **still exists at attempt 2**. It was not dropped, by instruction.
- **Locks and cron:** advisory locks 0; `cron.job` 0 rows; `cron.job_run_details` 0 rows since 2026-12-03.
- **Lab helpers left in the lab:** schema `lab_fetch` (tables `src`, `applied`, `log`; functions `exec_body`, `run_fenced_recorded`).
- **Helper that did not persist:** `run_readonly_verifier` was created in the same call as a `begin transaction read only … rollback` block. In a multi-statement query, `BEGIN` takes the earlier statements into the explicit transaction, so the `ROLLBACK` removed the function. Its §2 result (37 checks) was returned within that call. Re-creating it was refused, so `VERIFY_C7_FINAL` was sent verbatim instead.

## 6. Cron
- Two `cron.schedule('lab_probe', '5 seconds', …)` calls were refused, and none was created. The owner stopped the recurring form.
- No cron job was used or left behind; verified read-only: `cron.job` = 0.

## 7. Required to prove refusal of a late original over Lovable (described only; not run)
This needs a separate isolated target, or an owner-approved reset of this lab, at the C6 checkpoint (62, fence at attempt 1). The drill:
1. Send the invalidation **first**. `advance_1` plus a lab-only block after the lock that polls for a waiter for at most 50 s. The call is under the 60 s connector limit.
2. The second session must already exist. Two options; this transport runs calls strictly one after another:
   - **(a)** A self-removing one-shot pg_cron job scheduled **before** step 1. Its first statement is `cron.unschedule` of itself. It then polls (≤60 s) until another backend holds lock 7202611201, then runs `attempt_1.sql`, whose result it records with a single write.
   - **(b)** An original call sent before step 1 with `pg_sleep(S)`, where S is chosen so that it wakes while the invalidation holds the lock. The 60 s timeout and my call latency (≈16–22 s here) make this timing unreliable; this round missed it by 22 s.
3. Expect, in order:
   - the waiter recorded by the holder;
   - `STALE_REQUEST attempt 1` recorded for the original;
   - ledger still 62;
   - then `attempt_2.sql` → 64 and VERIFY true;
   - a resend of `attempt_2.sql` → `LEDGER_STATE_MISMATCH`;
   - `FENCE_DROP` → `fence_exists=false`;
   - a late `FENCE_SETUP` → `FENCE_SETUP_NOT_AT_62`;
   - a late attempt → `FENCE_MISSING`.
4. Afterwards, prove read-only that there are no cron jobs.

## 8. CI on the package head and a separate release blocker
- **CI on `411d20c`:** 12 of 13 check runs pass. `audit` fails: check run / job `143412298859`, workflow run `46867405047`.
  - The owner reports that the failure involves `cross-spawn`, `glob`, `minimatch`, `terser` and `ws`.
  - This is recorded as a **separate release blocker**. The check is kept, and no dependency was changed in this lab work.
- **Passing check-run IDs:**

  | Check-run ID | Check |
  |---|---|
  | 143412299372 | suite collection/fresh |
  | 143412298921 | suite sale/fresh |
  | 143412298791 | suite journey/upgrade |
  | 143412298766 | quality |
  | 143412298739 | compatibility |
  | 143412298732 | suite collection/populated |
  | 143412298711 | suite quantity/fresh |
  | 143412298687 | suite journey/fresh |
  | 143412298635 | suite collection/upgrade |
  | 143412298634 | suite sale/upgrade |
  | 143412298461 | suite sale/populated |
  | 143412298321 | integrated-quality |

**Rollback:** none needed. The lab is isolated and unpublished. To reuse it, drop the fence with `FENCE_DROP.sql` (it is at 64), and drop schema `lab_fetch`, in `cac0a567` only.
