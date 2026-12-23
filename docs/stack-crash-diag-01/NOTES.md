# STACK-CRASH-DIAG-01: why `day-close-stack` failed, and what the test does now

Local branch, awaiting independent review. Base `b1ec5b8` (AUDIT-FIX-01). Tests, their workflow and documents only: no `src`, migration, financial rule, `release-finance.yml`, `verdict.py` or `required.json` change.
Exact counts and logs are in the receipt of the delivered package.

## The cause, proven on the exact image

`supabase/postgres:17.6.1.106`, index digest `sha256:21ab971149317ea9cd12a8126fe4ebb34def08c8972956b0958cba0924409dab`, amd64.

A server process ends with signal 11 when **all three** hold:

1. the session loaded `supautils` (3.2.0), which the image does for every login except those that set their own `session_preload_libraries`;
2. the current role is listed in `supautils.hint_roles`, here `anon, authenticated, service_role`;
3. the role calls a function it may not execute.

`supautils` then prepares a hint of the form "Grant the required privileges to the current role with: GRANT ... ON ... TO ...". For a table that works. For a function it passes a null name to PostgreSQL and the process reads address 0. The return address on the stack is in `supautils_executor_start`. The binary has no line numbers, so the exact source line is not claimed.

| One thing changed each time | Result |
|---|---|
| as shipped, login `postgres`, role `anon`, `authenticated` or `service_role` | crash |
| `hint_roles` empty, library still loaded | clean 42501 |
| login `postgres` without the library | clean 42501 |
| login `authenticator` as shipped (it sets `session_preload_libraries=safeupdate`, so `supautils` is not loaded) | clean 42501 |
| login `authenticator` with the library added | crash |
| role `sandbox_exec` as shipped (not in `hint_roles`) | clean 42501 |
| `sandbox_exec` added to `hint_roles` | crash |
| a table instead of a function | clean 42501, with the hint |

This also answers the open question in `docs/reviews/C6_COMPAT_AND_RECOVERY.md`, section 7: the finance suites refuse over HTTP, and PostgREST signs in as `authenticator`.

**Not claimed:** anything about production. Its version, its `hint_roles` and its libraries were not read.

## Why CI showed only a traceback

- `contract.py` asked for `server_version` after the crash and before writing its report, so the report was lost.
- One witness connection covered all refused calls, so the guilty case could not be named.
- `pg_postmaster_start_time()` **does not change** in such a crash. The postmaster survives and starts new processes. It is recorded as asked, but alone it would call a crash a quiet run. The start of the checkpointer does change, and every open connection ends; both are checked.

## What changed

| File | Change |
|---|---|
| `contract.py` | Version and start times are read first. Each `@denied` case has its own witness and start times before and after. The report is always written. A crash is `SERVER_CRASH` on the guilty case, exit 1. A server that does not come back fails the cases that are left. |
| `contract.py`, refused calls | They sign in as `authenticator`, the way every client request arrives, and are repeated over HTTP. Before each call the catalogue must say no: `proacl` through `aclexplode`, and `has_function_privilege`. A right granted inside a rolled-back transaction must be found. |
| `lab.py` | The CI line names each failed case. |
| `dblog.py` | At most 24 log lines about a lost process: no address, statement, token, e-mail or id. |
| `day-close.yml` | Shows those lines if the SQL lab fails, and keeps its exit code. Runs the new offline tests in the page job. |
| `bootstrap.sql` | The stand-in `postgres` role gets `pg_monitor`, as on the platform, to see the checkpointer. |
| `test_refusals.py` | New, no database: a `psql` that can crash and an API that can answer anything. |

No case was added, removed or renamed. Every earlier assertion stays, and a refusal is now stricter: 42501 **and** "permission denied for function <that function>", HTTP 401 for `anon` and 403 for the others. 404, 5xx, a crash, or a 42501 raised inside the function do not count.

## For the reviewer to decide

The refused calls no longer use the login `postgres` with `SET ROLE`. That is not a relaxed check: no client uses that path, the same rights are asked, and one more path (HTTP) is added. But it does mean that CI no longer triggers this defect of the image. To see it again: `contract.py OUT.json --cases '["@denied"]' --refuse-as postgres`.

## Operational warning

On a Supabase database with the same extension settings, a person who signs in as `postgres` (SQL editor, `psql`) and tries a forbidden function as `anon`, `authenticated` or `service_role` could restart every connection of that database. Whether the hosted project is affected is unknown. Do not try it there; use `has_function_privilege`.

## Not verified

- GitHub CI on this commit. It needs a push with the owner's permission.
- The vendor's source or a newer image. No version was changed and none is proposed.

## Rollback

Drop the branch, or revert its commit. No data step.
