# C7 final fence on the real `query_database` transport: isolated Lovable lab, 2026-11-30

Stage 1 only, as assigned by the owner: one lab run of the #108 package covering a lost reply, a delayed original attempt and a retry.

## Scope
- **Target:** the isolated Lovable project `cac0a567-a268-4488-880b-961c76603cb3` ("Transaction Test Lab", unpublished), through the Lovable `query_database` connector only.
- **Not touched:** production `1c38f21a` was not read or written in this run. There was no merge, no Publish and no deploy.
- **Package:** branch `claude/c6-c7-final-bundle` at `7280c0d`. The scripts `build_c7_final.sh`, `fence/make_attempt.sh` and `fence/make_advance.sh` are used unchanged. `FENCE_SETUP.sql`, `FENCE_READ.sql` and `FENCE_DROP.sql` are byte-identical to `fence/` (sha256 in the table below).
- **Lab build:** `build_c7_final.sh <repo> lab_base.txt <out>`.
  - `lab_base.txt` holds the 52 production ledger versions with lab placeholder text. Its versions md5 is `9235c383…`, equal to production; its content md5 is `a8fa1397…`, which is lab-only.
  - The generator therefore emits the production version constants with lab content constants: at 62 `8eec9164…`/`d1f701e0…`, at 63 `b1e55f60…`/`f5af4a00…`, at 64 `a6ca7170…`/`318fa7a0…`.
  - The F1/F2 source md5s are the pinned ones: `af950263…` and `52238e8a…`.
  - The lab bundle sha256 is `a165c1ab…`, not the production `a368eb7c…`; only the guard constants differ.

## Lab interface (minimal, lab only)
- `setup_lab_interface_and_base52.sql` (this folder) creates the following, then inserts the 52 base rows:
  - `supabase_migrations.schema_migrations`;
  - the `monjez_private` schema;
  - the four enums used by F1/F2 declarations;
  - `public.orders(id)`, needed for `%ROWTYPE` because `check_function_bodies` is `on`;
  - stub versions of the three target functions, with `EXECUTE` revoked from PUBLIC and anon and granted to authenticated and service_role.
- The 10 C6 rows (C1..C10) were then inserted with their full source text from `183dc50`, one call per file. Each row's md5 and length were checked on the server against `git show 183dc50:<file> | md5sum`, and all 10 matched.
- Server fingerprint before the fence: 62 / `8eec91642011d297ca5504cebda430ef` / `d1f701e0ffde15fecce9d7c21c7fb4ea`, exactly the lab C6 checkpoint constants.
- **Limitation:** the C6 objects themselves (tables, views and other functions) are absent, so `VERIFY_C6_CHECKPOINT.sql` was not run. The F bodies only resolve `public.orders` and `order_status` at create time; other references resolve at call time and were never called.

## Run (server timestamps UTC)
| # | Call (as sent) | Server result |
|---|---|---|
| 1 | `FENCE_SETUP.sql` + `FENCE_READ.sql` | `fence_exists=true`, `current_attempt=1` |
| 2a | `advance_1_slow.sql` = `make_advance.sh 1` + lab `pg_sleep(12)` after the lock | committed 07:37:28.58, `attempt_now=2` |
| 2b | `attempt_1_delayed.sql` = lab `pg_sleep(3)` + `make_attempt.sh 1` | **`ERROR P0001: STALE_REQUEST attempt 1`** |
| 2c | read-only observer: `pg_sleep(6)`, then sessions on advisory lock 7202611201 | 07:38:12.67: `sessions = null` |
| 3 | read-only state | 62 / `8eec9164…` / `d1f701e0…`; F rows 0; the three bodies are still the stubs; fence 2; advisory locks 0 |
| 4 | `attempt_2.sql` (retry, the current attempt) | 64 / `a6ca71705682237fc4bc6b93c4f782b5` / `318fa7a0458aecc2c854260b6de8db4f` |
| 5 | `VERIFY_C7_FINAL.sql` (lab constants) | every `*_ok` and every function field `true`, `ro=on` |
| 6a | `attempt_2.sql` again (the reply of #4 treated as lost and the same attempt resent) | **`ERROR P0001: LEDGER_STATE_MISMATCH before 20261120140000`** |
| 6b | `make_advance.sh 1` again (duplicate invalidation) | no-op: attempt 2, ledger 64, F1 1 row, F2 1 row |
| 7 | `FENCE_DROP.sql` + `FENCE_READ.sql` | `fence_exists=false` |
| 8 | `FENCE_SETUP.sql` late copy | **`ERROR P0001: FENCE_SETUP_NOT_AT_62`** |
| 9 | final read-only state (07:41:15) | see below |

**Final state:**
- **Ledger:** 64 / `a6ca7170…` / `318fa7a0…`. F1 and F2 have one row each, `created_by=claude-c6`.
- **Fence:** absent. No advisory lock is held.
- **Function bodies (md5):**

  | Function | Body md5 |
  |---|---|
  | `update_courier_outcome_v2` | `d00b901b…` |
  | `settle_courier_orders` | `412a7d55…` |
  | `close_day` | `be592feb…` |

  All three equal the VERIFY constants.
- **ACL** of each of the three: `{postgres=X/postgres,authenticated=X/postgres,service_role=X/postgres}`. This equals the local-lab ACL after F.

## Owner's acceptance criteria
- **The old request is refused:** yes. Attempt 1 reached the server after the invalidation and was refused before F1, with nothing changed (#2b, #3).
- **The correct attempt applies once:** yes. Attempt 2 reached 64 (#4, #5). Resending the same attempt was refused by the ledger guard, and the duplicate invalidation did nothing (#6a, #6b).
- **Final state matches the expected:** yes (#5, #9).

## What this run did NOT show
- **The calls ran one after another, not concurrently.** The connector executed the three calls of step 2 one after another: the observer, at 6 s into its own call, found no session holding or waiting on the lock, 44 s after the invalidation committed.
  - So attempt 1 arrived after the invalidation had committed. This is the case in `LATE_REQUEST_FENCE.md` §1, where the late request arrives after the lock is released.
  - The case where the attempt **waits on the lock while the invalidation holds it** was not exercised over this transport. That case is covered only by local T7 (`evidence/fence_selftest.txt`).
- **The lost reply was simulated.** It was simulated by treating a reply as lost and resending (#6a). A real connection drop was not produced.
  - Whether the Lovable service itself ever retries a request is still unknown. The fence makes such a retry harmless for every case tested here.
- **The text was retyped, not sent from the files.** What travelled was my retyped copy of each file, not the file bytes. Integrity rests on server-side checks:
  - the per-row md5;
  - the bundle's internal `SOURCE_MD5_MISMATCH` guards and its ledger guards, which all passed;
  - the VERIFY results.
- **Some calls carried extra lines.** These lines were not part of the files:
  - a trailing read-only fingerprint `select` (#4 and the C6 row inserts);
  - a trailing `select` of the attempt and ledger (#2a, #6b);
  - one extra comment on the first line of #6b.
- **Late attempt after the drop was not resent here.** It should be refused with `FENCE_MISSING`; that is covered locally (T7).
- **Not done:** the C6 objects, `VERIFY_C6_CHECKPOINT.sql`, a combined C6+F transaction, any production step.

## Files
| File | sha256 |
|---|---|
| `lab_base.txt` (this folder) | `d6f8f856ed076fb40b9ba7d6492418e4484b4094ac7899313ab397c16c644018` |
| `setup_lab_interface_and_base52.sql` (this folder) | `d9a97a7303017cd28e3ffc487bfb3cfed6aeb402c2194a2b04119e8d577867d8` |
| lab `BUNDLE_C7_FINAL.sql` | `a165c1abdadd7521e3a507b9aee0db79dd7375f2b5f09872de4c2cc5a2b6fa8a` |
| lab `VERIFY_C7_FINAL.sql` | `a51c4b0494ad47b0dfb04d9d0c0adffb7c929a7070a7880a47c13c5b334af258` |
| `make_attempt.sh 1` | `3b48e9555b2129f73b6702aa79f4560ba7b5324fa42024730f6ee0ce89b6ed98` |
| `make_attempt.sh 2` | `e5859010ff6f8bf0596d89443f56ee3bd2242cc26fce36514b39c890b450e274` |
| `make_advance.sh 1` | `d727b07b19eb694910d99a34fbc887d1c803b4b5d9aa3ce12c3214872c7445c2` |
| `fence/FENCE_SETUP.sql` | `36972019ed8832e46585ff6cb52b232ddc180016f02de7c6f2d004f5eb014885` |
| `fence/FENCE_READ.sql` | `7aaae44739e8b45d46b10bf1b0e9528ddddf1059d0439d19eecaf7322d02f6e6` |
| `fence/FENCE_DROP.sql` | `bf860558c641da99e4693033cafbbecc1ac90de7ad6f522628b27adfd8ae99a6` |

**Lab-only wrappers:**
- `attempt_1_delayed.sql` is `pg_sleep(3)` followed by `make_attempt.sh 1` unchanged.
- `advance_1_slow.sql` is `make_advance.sh 1` with one `pg_sleep(12)` line added after the lock.

**Rollback:** none needed. The lab is isolated and unpublished, and the run left it at 64 with the fence dropped. To reuse it, drop `supabase_migrations` and `monjez_private` and the four types, `public.orders` and the three stub functions in `cac0a567` only.
