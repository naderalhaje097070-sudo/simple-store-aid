# RESTORE-64: archive and restore of the post-window state (synthetic data only)

- **Owner direction:** «ابدا في المختبر», 2026-12-12. Lab only: no production data leaves production.
- **Gap closed:** the 2026-11-22 rehearsal (`codex/c6-c7-supabase-rehearsal`, run 45050118703) restored a C6 (62) archive. Production is now at **64**: C6 plus the C7 final bundle, applied through the fence on 2026-12-11. This proves the same backup and restore path for that final state.
- **Script:** `tests/c6-upgrade/restore_after_window.sh`. Its archive and restore functions are byte-for-byte from the 2026-11-22 rehearsal script; the C7 phase follows the 2026-12-11 window.
- **Workflow:** `.github/workflows/lab-restore-after-window.yml`, which runs on pushes to its branch only.

## What it does
1. **Production replica at C0:** the 50 main migrations, the email hotfix, the drift and the replica ledger (52). Synthetic data is seeded through main's own RPCs (`harness.py seed`).
2. **C6:** `BUNDLE_C1_C10.sql` built for the replica ledger → 62. The version fingerprint must equal production's, `8eec9164…`.
3. **Window path:**
   - `build_c7_final.sh` lab build for this replica;
   - `VERIFY_C6_CHECKPOINT` must be `ok` true with 37 checks;
   - `FENCE_SETUP`, `FENCE_READ` attempt 1;
   - attempt 1 from `make_attempt.sh` → 64;
   - `VERIFY_C7_FINAL`: every field literally `true`;
   - `FENCE_DROP`, `fence_exists=false`.
4. **Archive:** the documented Lovable format, `pg_dump --format=custom --compress=zstd` over `auth`, `public`, `monjez_private` and `supabase_migrations`. The table of contents must contain Auth users, orders, payments, the ledger and the order sequence.
5. **Restore** into a separate, empty Supabase. These must match the source:
   - the application catalog fingerprint;
   - the per-table row hashes;
   - the order sequence;
   - the 64-row ledger.
6. **On the restored database:**
   - `VERIFY_C7_FINAL` all true;
   - a late attempt 1 is refused (`FENCE_MISSING`) with nothing changed;
   - the PostgREST and stored-finance controls pass: a quarter-quantity sale retried with the same key is created once, and the other tenant is unchanged.

## Note on VERIFY_C6
`VERIFY_C6_CHECKPOINT` is true only at **62**, by design. At 64 it reports false. It is checked at 62 here, before C7. After the restore the meaningful checks are `VERIFY_C7_FINAL` and the 64-row ledger.

## What this does not prove
- **A restore of the real production export:** the export route returned HTTP 403 before (#97). Doing it needs the owner's export, and a restore target he approves.
- **Restore time at production data volume.**
