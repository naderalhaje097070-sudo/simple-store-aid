# PERF-RLS-INITPLAN-01: evaluate `auth.uid()` / `auth.role()` once per statement in RLS policies

- **Status:** lab candidate. It is not a migration yet, and has not been applied anywhere outside disposable databases.
- **Owner direction:** «ابدا في المختبر», 2026-12-12. The scope is the lab and local only: no production and no main.
- **Why:** the database advisors report 45 warnings and 0 errors on the candidate, 43 of them `auth_rls_initplan` (`LAUNCH_READINESS.md` C1). A policy such as `owner = auth.uid()` calls the function once per row. Written as `owner = (SELECT auth.uid())`, PostgreSQL computes it once per statement (an initPlan). Results are identical, because `auth.uid()` and `auth.role()` are STABLE and read the same request claims for the whole statement. Only the cost changes, and that matters with large tables.

## Files
| File | What it does |
|---|---|
| `GENERATE.sql` | Read only. For each policy in `public` and `monjez_private` whose USING or WITH CHECK calls `auth.uid()` or `auth.role()` unwrapped, it emits one `ALTER POLICY … USING (…) WITH CHECK (…)` with those calls wrapped. It deparses under `search_path = pg_catalog`, so every name is schema-qualified. Calls that are already wrapped are left alone, so a second run emits nothing. |
| `SNAPSHOT.sql` | Copies every policy in those schemas into `lab_perf.<snap>`. The normalized columns undo the wrap. |
| `EQUIVALENCE.sql` | Compares `lab_perf.before` and `lab_perf.after`. |
| `.github/workflows/lab-perf-rls-initplan.yml` | The proof on the real schema: a disposable Supabase with all repository migrations. It runs only on pushes to `claude/perf-rls-initplan`. |

## Pass criteria (all required)
- The same policies before and after (`missing_or_extra = 0`), with no change to `permissive`, roles or command (`attribute_changes = 0`).
- `normalized_expression_changes = 0`: every expression is character-identical to the original once the wrap is undone.
- `raw_expression_changes > 0` and `unwrapped_auth_calls_after = 0`.
- Idempotent: the generator emits 0 statements on the result.
- Both local advisor commands must succeed. Validate JSON using the existing lifecycle checker and count exact finding names, not text lines. Require a positive baseline and zero remaining `auth_rls_initplan` findings.
- Run `bash tests/lab-rls/test_proof.sh` for deterministic controls without a database. A failed generator or any second-pass output fails the proof.

## Local rehearsal (2026-12-12, PostgreSQL 16, disposable cluster, synthetic policies)
- **Cases covered:**
  - USING only, WITH CHECK only, and both;
  - `auth.role()` in a RESTRICTIVE policy;
  - an already-wrapped call;
  - a call inside `EXISTS`;
  - two calls in one expression;
  - a policy name with a space and Arabic text;
  - a `monjez_private` policy;
  - a cross-schema subquery;
  - a policy in another schema, which must stay untouched.
- **Results:**
  - 7 policies rewritten, 0 normalized changes, 0 attribute changes, 0 unwrapped calls left;
  - the second run emitted 0 statements;
  - the other schema was unchanged;
  - row visibility for two users was identical before and after: A saw `1,2` and B saw `2` in both.
- **Defect found and fixed in that rehearsal:** the first generator printed `FROM m` for a table in `public`, which depends on `search_path`. It now deparses under `pg_catalog`, so it prints `public.m` and `monjez_private.members`. The generated statements were then applied under a hostile `search_path` (a schema `evil` with its own table `t`) with the same result.

## Promotion path (after the lab proof passes)
1. Commit the generated statements as a forward-only migration, `supabase/migrations/<timestamp>_perf_rls_initplan.sql`. It is static and reviewable, not dynamic SQL.
2. Add a candidate64 identity layer. Today `candidate_identity.py` pins the 63-file ledger, and changing `CANDIDATE_BASE_SHA` is a reviewed change.
3. Run the full release-finance 9/9 and the tenant-isolation controls on the PR head.
4. Get an independent review, as the change touches authorization (`SECURITY_REVIEW_METHOD.md`).
5. Production: a separate small window. Precheck the ledger at 64, apply, re-run the equivalence query, then re-run the advisors.

## Lab proof on the real schema (CI, 2026-12-12)
Runs 48956803225 (`72dc6e8`) and 48957055670 (`6fb92d7`): a disposable Supabase CLI 2.101.0 stack with all 63 repository migrations.

| Measure | Result |
|---|---|
| Ledger rows | 63 (equal to the migration files) |
| Policies in `public` and `monjez_private` | 82 before, 82 after; 0 missing or extra |
| Permissive, roles, command | 0 changes |
| Normalized USING and WITH CHECK text | **0 changes** |
| Expressions rewritten | 43, which equals the 43 `auth_rls_initplan` advisor findings |
| Unwrapped `auth.uid()` / `auth.role()` left | 0 |
| Second generator run | 0 statements (idempotent) |
| Advisor `auth_rls_initplan` lines | 86 before → **0** after |

The generated statements are committed as `GENERATED_63.sql`, extracted unchanged from the CI log. Its sha256 is `d327e1534f28c01b299e91ee9dae6c21dfb1eb5640c9e8ef552ef66357932fb0`, equal to the `GENERATED_SQL_SHA256` the job printed. The file covers 16 tables, with 45 wrapped `auth.uid()` calls and 14 wrapped `auth.role()` calls. This file is the content of the future migration.
