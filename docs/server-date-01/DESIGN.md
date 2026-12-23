# SERVER-DATE-01 — `close_day_for_date(p_expected_date, p_note)`

Status: local candidate, awaiting independent review. Not applied, merged or released.

## Current behaviour

`close_day(text)` derives its day from `now()`, which PostgreSQL fixes at the start of the transaction. It takes no date, so it cannot tell that the owner reviewed another day. A press, a slow request or an old open page after midnight saves the new day and reports success.

## Target behaviour

`close_day_for_date(date, text DEFAULT NULL) RETURNS jsonb` saves the expected day or nothing.

1. Check the live account, the store and the owner role, as `close_day` does.
2. Refuse a NULL date.
3. Lock the caller's store row (`FOR NO KEY UPDATE`) and read its time zone from the locked row.
4. Compare the expected date with the real clock (`clock_timestamp()`) and with the transaction day (`now()`), which `close_day` will use. Both must match.
5. Call `close_day`. The money rules are not copied.
6. Read the clock again, because the insert can wait for another uncommitted close, and read the saved row back.
7. Return the `close_day` result plus `closed_for` and `timezone`, or raise. An exception rolls the whole request back.

| Refusal | SQLSTATE | HTTP | Meaning |
|---|---|---|---|
| `expected_date_required` | P0001 | 400 | NULL date |
| `expected_date_mismatch` | P0001 | 400 | `DETAIL` is JSON: `expected_date`, `server_date`, `transaction_date`, `timezone`, `saved: false` |
| `forbidden_role`, `forbidden_tenant` | P0001 | 400 | existing checks |
| `account_inactive` | 42501 | 403 | existing check |
| permission denied | 42501 | 401 for a caller without a session | no `EXECUTE` |

If `server_date` equals `expected_date` in a mismatch, the request started before midnight; a new request can succeed.

## Compatibility window

`close_day(text)` is unchanged and still callable, so three ways to save an unreviewed day remain open:

- an old page, which still calls `close_day` (the UI-WIRE-01 candidate page no longer does);
- any direct API call to `close_day`;
- a direct insert or update of `day_closes`: `authenticated` holds those grants and the owner policies allow any date. This was found here and existed before.

The later steps are to release the linked page, wait until old pages are gone, then close `close_day` and the direct table writes to clients. **None of that is done, and the midnight defect is not solved for users until it is.**

Later: the last step exists as local candidate migration 65, not applied. Its release condition is in `docs/legacy-day-close-01/DESIGN.md`.

## Notes for the later page work

Done in the UI-WIRE-01 candidate, see `docs/ui-wire-01/NOTES.md`.

- Send the date shown on the screen, never a date computed at the press.
- After a lost reply, a mismatch does not prove that the first attempt failed. Read the saved closes first.
- Low, from the independent review of REPAIR-01: the "not confirmed" notice disappears when the user leaves the screen. Keep it above the screen.
- The generated types in `src/integrations/supabase/types.ts` do not list the new function yet.

## Migration record

- **Schema, constraints, indexes, backfill:** none. One function is added. `UNIQUE (tenant_id, closed_for)` still gives one row per store and day.
- **Idempotency:** a repeat on the same day updates the same row with current totals and the latest note, as `close_day` does.
- **Locks:** applying it takes no table lock on business tables. At run time two closes of one store queue; a time-zone change or billing update of that store waits for the close. Sales do not wait.
- **Privileges:** `SECURITY DEFINER`, `search_path = pg_catalog, pg_temp`, full names inside. `EXECUTE` for `authenticated` only. `service_role` gets none, which is narrower than `close_day`. No RLS policy or table grant changes.
- **Audit:** unchanged; the first save of a day is audited, an update of it is not. This is existing behaviour.
- **Rollout order:** this migration, then the page, then the fence. Each needs its own approval.
- **Rollback:** `DROP FUNCTION public.close_day_for_date(date, text);` while no page calls it. No data step.

## Tests

`tests/close-day-for-date/contract.py` is the contract. `lab.py` builds throwaway local databases for a clean chain, an upgrade, and seven deliberately broken copies of the function. How to run them is at the top of each file. They are not wired into CI.
