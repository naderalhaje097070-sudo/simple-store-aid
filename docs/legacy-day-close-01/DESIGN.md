# LEGACY-DAY-CLOSE-01: only the dated close can close a day

Status: local candidate, awaiting independent review. Applied to synthetic databases only.

## Release condition

> **Do not apply migration 65 (`20261223190000_legacy_day_close_fence_01.sql`) to production until it is proven that the live page closes a day only through `close_day_for_date`.**

**On 2026-12-23 this is not met.** `main` at `249323d` still calls `close_day` (`src/lib/db.ts:824`). Applied behind that page, every day close by every store would be refused.

All of these, in this order, each with the owner's approval and a record:

1. Migration 64 is applied in production and `close_day_for_date` answers there.
2. The page of this candidate is published. The JavaScript the live address actually serves is fetched and read: it contains `close_day_for_date` and no call of `close_day`. A commit or a successful deployment is not this proof.
3. Old open pages are gone: the API log shows no request to `/rest/v1/rpc/close_day`, and no `POST`, `PATCH` or `DELETE` on `/rest/v1/day_closes`, for a period the owner sets. At least one real close by the new page is seen in it.
4. The owner accepts that the platform role `sandbox_exec` loses `INSERT` on this one table. Lovable has not said what uses it (`docs/reviews/C6_SANDBOX_EXEC_ANALYSIS.md`).
5. After applying, the read-only check below returns no row. It is repeated later, because it is not known whether the platform gives its role the right again.

The migration cannot check points 2 and 3. It checks what a database can know and stops otherwise: see "Fails closed".

```sql
select r.rolname, w.what
  from pg_roles r cross join (values ('INSERT'), ('UPDATE'), ('DELETE'), ('TRUNCATE'), ('EXECUTE')) w(what)
 where r.rolname in ('anon', 'authenticated', 'service_role', 'sandbox_exec')
   and case w.what when 'EXECUTE' then has_function_privilege(r.oid, 'public.close_day(text)', 'EXECUTE')
                   else has_table_privilege(r.oid, 'public.day_closes', w.what) end;
```

## Current and target rights

Measured on the Supabase image 17.6.1.106 at 64 and at 65 migrations.

| Role | `close_day(text)` | writes to `day_closes` | reads `day_closes` |
|---|---|---|---|
| `anon` | none → none | none → none | none → none |
| `authenticated` | execute → **none** | insert, update → **none** | own store → own store |
| `service_role` | execute → **none** | insert, update, delete, truncate → **none** | all → all |
| `sandbox_exec` (production only) | none → none | insert → **none** | all → all |
| owner of the objects (`postgres`) | unchanged | unchanged | unchanged |

- The three policies `owners insert / update / delete day_closes` go. `tenant members read day_closes` and the restrictive `monjez_live_actor` stay.
- `close_day(text)` keeps its body. `close_day_for_date` runs as its owner and calls it, so the money rules stay in one place. It is the only function that writes the table, and only the dated close calls it; a test reads that from the catalogue.
- `service_role` was not named in the task. It is included under least privilege: no server code uses either right, and migration 64 already gave it none.
- Not touched: `REFERENCES`, `TRIGGER` and `MAINTAIN` on the table. They cannot write a close and the API offers no way to use them.

## Fails closed

- **First step:** it stops if the dated close is missing, is not granted to signed-in users, or has another owner than the old function and the table. It never leaves a store without a way to close.
- **Last step:** it asks the catalogue. If a role other than the owner still holds one of these rights, directly, on one column, or (for the four roles above) through a membership, or if a permissive write policy is left under any name, it stops and names it. The whole transaction is undone.
- Superusers are outside this. No grant binds them.

## Migration record

- **Schema, constraints, indexes, backfill, data volume:** none. No row of any store is read or changed.
- **Compatibility window:** opens with migration 64 and must be over before this one. An old page is then refused with 403 and `42501`; nothing is saved.
- **Locks:** dropping a policy locks `day_closes` exclusively for a moment, with a limit of 5 seconds. A close that is running makes it wait or give up; then it can be run again. Sales do not use this table.
- **Audit:** unchanged. The insert trigger still runs under the dated close.
- **Types:** unchanged. The generator lists functions and tables whatever their rights, so `close_day` stays in `types.ts`; the comparison with the database decides.
- **Rollout order:** migration 64, page, proof, this migration. Each needs its own approval.
- **Rollback:** `rollback.sql` beside this file, as a new forward migration with its own approval. See the next section.

## Emergency rollback

For one case: the fence is applied and the live page still calls `close_day(text)`, so no store can close a day.

It gives back **one right**: signed-in users may execute `close_day(text)`. The page of `main` needs no more: it calls that function (`src/lib/db.ts:824`) and otherwise only reads. The function refuses anyone but the owner of the store and writes as its own owner.

| | before the fence | behind the fence | after the rollback |
|---|---|---|---|
| `authenticated`: execute `close_day` | yes | no | **yes** |
| `service_role`: execute `close_day` | yes | no | no |
| `authenticated`: insert, update on the table | yes | no | no |
| `service_role`: insert, update, delete, truncate | yes | no | no |
| `sandbox_exec`: insert | yes | no | no |
| owner write policies, the delete policy without a right among them | 3 | 0 | 0 |

- **What it opens again:** the old close saves the day the server is in, also when the owner reviewed the day before. The contract shows this case after the rollback. That is the price of an emergency; the dated close keeps working beside it.
- **Closing again:** a new migration with the text of the fence. The lab applies it after the rollback and gets exactly the reviewed state.
- **If something else ever needs a direct write,** it is a separate decision. Nothing in this repository does.
- The comment at the top of migration 65 still says that the rollback "opens the three old ways again". It describes the first, wider version. The reviewed migration is not edited for a comment; this section and `rollback.sql` decide.

## Tests

`tests/close-day-for-date/contract.py` and `lab.py`, run by `day-close.yml` in this order on one disposable stack:

1. **63 migrations:** the old contract.
2. **64:** everything as before this task, including the two cases that prove the old ways open. They stay, because they are true of that stage.
3. **65:** comparison of every row, right, policy, trigger and constraint; then the contract behind the fence.
4. **`rollback`:** `rollback.sql` in a transaction that is not kept, then committed: one right is back, no role may write the table, no row changed. The whole contract then runs as at 64, but with direct writes refused. Nine wider copies, the first version of the file among them, are each caught by the named cases. The fence is applied again and its contract passes.
5. **`fence_negative`:** a copy of the migration without any one of its seven steps stops itself, and so do four other bad starts. Fourteen rights or policies given back one at a time are each caught by the named cases.
6. **`role`:** `sandbox_exec` as seen in production, before both migrations; `rollback.sql` gives it nothing.

Refusals go through `authenticator` by SQL and through PostgREST by HTTP. Each needs code `42501` and the exact message of a missing right on that object, so a refusal by row-level security, or an update that merely finds no row, does not count.

## Callers

| Caller | What happens |
|---|---|
| `src/lib/db.ts` `useCloseDay` | already uses the dated close only |
| `tests/c5-collection/native.py`, `tests/c5-journey/profit_contract.py` | close with the store's date now; the same amounts are expected |
| `tests/release/upgrade.py` seed, `tests/c6-upgrade`, `tests/c5-finance`, `profit_contract.seed55` | unchanged: they run before the fence, or belong to older ledgers |
| `tests/account-lifecycle/correction_probe.py` | unchanged: pinned to 43 migrations |
| `tests/e2e/sale-dashboard-close.py` | unchanged. It cannot run: its cleanup function was dropped in July 2026, so it stops before writing |

## Follow-ups, not blocking

- `tests/c5-collection/native.py` `close()` reads the store's date and closes in two requests. If the store's midnight falls between them, the server refuses the old date and the test fails. It cannot pass wrongly and no product code is concerned (Graphify, P3, pull request 118). Not changed here.
- After a release: when `main` itself carries migration 65, the seed of `tests/release/upgrade.py` must close with the date, as was needed for the old sale function in December.
