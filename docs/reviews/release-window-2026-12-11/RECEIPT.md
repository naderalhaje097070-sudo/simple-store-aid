# Release window 2026-12-11: receipt for RELEASE_WINDOW.md §1–§5

- **Decision:** the owner, «نفّذ توا», 2026-12-11.
- **Procedure:** `docs/reviews/RELEASE_WINDOW.md`.
- **Production:** `1c38f21a`, through Lovable `query_database`.
- **Source of §1–§4 results:** the owner's Claude chat (session `0116CPcUnrzcjAECodtxSdGb`), which executed them. Its report reached the implementing session with the owner's Allow at 2026-12-11T21:48:19Z.
- **Verification limit:** the implementing session has no production access and did not re-read production. §5 was executed and verified by the implementing session.

| Step | Result | Expected (RELEASE_WINDOW / STOP_RESUME) | Match |
|---|---|---|---|
| §1 precheck | `PRECHECK_target_ledger_read.sql`: 52, both ledger checks true, `c6_versions_present` 0. Courier states: 3 orders, 0/0/0 | 52 / `9235c383…` / `a3de2f50…`; 0 in all three counts | yes |
| §2 C6 | `BUNDLE_C1_C10.sql` (sha256 `22fa12b5…03a0`, equal to `c6-apply/SHA256SUMS`) applied → fingerprint 62 / `8eec9164…` / `1e6c4c7c…`. `VERIFY_C6_CHECKPOINT`: `ok` true, `checks` 37, `failed` [] | 62 row literally; `"ok": true`, 37 checks | yes |
| §3 C7 final with the fence | `FENCE_SETUP`, then `FENCE_READ` attempt 1. `attempt_1` from `make_attempt.sh 1` (bundle sha256 `a368eb7c…1151`) applied with no error | Fence at 1; bundle sha256 matches `c7-final/SHA256SUMS` | yes |
| §4 at 64 | Fingerprint 64 / `a6ca7170…` / `1c671404…`. `VERIFY_C7_FINAL`: every field true. Courier states still 0/0/0. `FENCE_DROP`, then `fence_exists=false` | 64 row literally; all 26 fields `true`; 0/0/0; fence removed | yes |
| §5 main | #111 merged into `main` as `249323d07393fc713faf8afe6e47731ac300fa34`. Parents: `1c5276f` (old main) and `102d854` (integration). Bound to the exact head `102d85498df2990fa7c95e64a0b97a045a8af5e0`, which had 36/36 check runs succeed. **The main tree `4acc3aa4…` is identical to the tested integration tree.** 63 migration files | Main merge after 64; tested source only | yes |

## Pending at the time of this receipt
- **Publish in Lovable**, after confirming "In sync with GitHub" at `249323d`.
- **§6 live checks:** a keyed sale, a debt collection, a courier order through settlement, and day close.
- **Then lift the stop on financial writes.**
- Their results will be added here.
- Until Publish, the published frontend cannot sell or collect, because the legacy grants were withdrawn in C6.

## Rollback notes
- **Code:** revert the main merge through a PR, then Publish.
- **Database:** forward-only. An applied migration is never edited.
