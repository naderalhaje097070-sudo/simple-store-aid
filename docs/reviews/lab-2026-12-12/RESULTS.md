# Post-launch lab work, 2026-12-12: results

- **Owner direction:** «ابدا في المختبر», 2026-12-12.
- **Scope:** lab and CI only, on disposable Supabase stacks with synthetic data. No production, no merge to main.
- **Branch:** `claude/perf-rls-initplan`.

## 1. PERF-RLS-INITPLAN-01: 43 advisor warnings
Runs 48956803225, 48957055670 and 48957419273, all successful.

| Measure | Result |
|---|---|
| Policies before / after | 82 / 82; 0 missing or extra; 0 changes to roles, command or permissiveness |
| Normalized USING / WITH CHECK | **0 changes**: who can see or do what is unchanged |
| Statements | 43, which equals the 43 `auth_rls_initplan` findings. Idempotent: a second run emits 0 |
| Advisor `auth_rls_initplan` | 86 lines → **0** |
| Static statements | `docs/reviews/perf-rls-initplan/GENERATED_63.sql`, sha256 `d327e153…2fb0` |

**Not yet a migration.** Promoting it needs the following (README, "Promotion path"):
- a `supabase/migrations` file and a candidate64 identity layer;
- release-finance 9/9;
- an independent review;
- a separate small production window.

## 2. RESTORE-64: archive and restore of the post-window state
Run 48957478914, successful.

| Phase | Result |
|---|---|
| Replica C0 → C6 | 52 → 62; version fingerprint `8eec9164…` (production's) |
| At 62 | `VERIFY_C6_CHECKPOINT` ok true, 37 checks |
| Window path | Fenced attempt 1 → 64; `VERIFY_C7_FINAL` **26/26** true; fence dropped |
| Archive | Lovable export format (custom, zstd). Contains Auth users, orders, payments, ledger and order sequence. SHA-256 `fa500c8c…105e` (synthetic) |
| Restore into a separate Supabase | Catalog fingerprint, per-table row hashes, order sequence and 64-row ledger **equal** |
| On the restored database | `VERIFY_C7_FINAL` 26/26 true. A late attempt is refused (`FENCE_MISSING`) with nothing changed. **26** Auth, PostgREST and stored-finance controls pass |

**Not proven here:** a restore of the real production export, which needs the owner's export route and an approved target, and the restore time at production volume.

## 3. LAB-LOAD-01: concurrent multi-tenant load
Run 48957980324, successful. 20 tenants, 16 concurrent workers, 90 s per phase, on a disposable Supabase with all 63 migrations. Each call runs as the tenant owner (role `authenticated` plus JWT claims), one transaction per call.

| Operation | n (before) | p50 / p95 / p99 ms, before | p50 / p95 / p99 ms, after the RLS rewrite |
|---|---|---|---|
| Paid sale | 23,974 | 17.2 / 30.4 / 40.2 | 16.6 / 28.5 / 37.2 |
| Credit sale + full collection | 10,829 | 31.9 / 49.3 / 62.2 | 31.1 / 47.3 / 57.6 |
| Courier sale → delivered → settled | 10,788 | 43.3 / 63.4 / 77.9 | 42.6 / 61.8 / 73.8 |
| Hot product (one stock row, tenant 0) | 5,414 | 21.0 / 42.8 / 58.9 | 19.5 / 39.1 / 53.8 |
| Identical replay (same key, same payload) | 1,550 | 11.1 / 19.7 / 25.6 | 11.5 / 19.8 / 24.8 |
| Conflicting replay (same key, changed payload) | 1,614 | 12.1 / 20.7 / 26.5 | 12.0 / 20.6 / 25.0 |

- **Throughput:** 601.5 → 622.2 operations/s (+3.4%).
- **Errors:** 0. Deadlocks, lock waits, serialization failures and `STALE_REQUEST`: 0.
- **Invariants, both phases:**
  - stock conserved exactly for every product;
  - orders created equal successful sales (51,005 and 52,743);
  - every identical replay returned the same order;
  - every conflicting replay was refused with `idempotency_conflict` (1,614 and 1,673 refused, 0 accepted).
- **An earlier run, kept for the record:** run 48957419295 counted 2,341 "errors". They were all correct `idempotency_conflict` refusals, because the test's replay changed the payload. The test now separates the two cases.
- **Limits:**
  - the database is a CI runner, not production hardware;
  - the browser, PostgREST and network are not in the loop;
  - the data volume is ~2,500 orders per tenant.
  These latencies describe the database work only.
