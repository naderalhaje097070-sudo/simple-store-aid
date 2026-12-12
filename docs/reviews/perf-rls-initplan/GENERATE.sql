-- PERF-RLS-INITPLAN-01 generator (read only). Emits one ALTER POLICY statement per policy in the
-- application schemas whose USING or WITH CHECK expression calls auth.uid() or auth.role() unwrapped.
-- Each call is wrapped as (SELECT auth.<fn>()) so PostgreSQL evaluates it once per statement (an
-- initPlan) instead of once per row. auth.uid() and auth.role() are STABLE and read the same request
-- claims for the whole statement, so the value, and therefore who can see or do what, is unchanged.
-- Calls already preceded by "SELECT " (the form pg_get_expr prints for a wrapped call) are left alone,
-- so a second run emits nothing. Policy names, tables, roles, commands and permissiveness are untouched:
-- ALTER POLICY ... USING/WITH CHECK changes only the expressions it names.
-- Deparse under search_path = pg_catalog so every application table, function and type in the emitted
-- expressions is schema-qualified and resolves the same whatever search_path the statements run under.
SET search_path TO pg_catalog;
WITH p AS (
  SELECT schemaname, tablename, policyname, qual, with_check
    FROM pg_policies
   WHERE schemaname IN ('public', 'monjez_private')
)
SELECT format('ALTER POLICY %I ON %I.%I%s%s;',
              policyname, schemaname, tablename,
              CASE WHEN qual ~ '(?<!SELECT )auth\.(uid|role)\(\)'
                   THEN ' USING (' || regexp_replace(qual, '(?<!SELECT )auth\.(uid|role)\(\)', '(SELECT auth.\1())', 'g') || ')'
                   ELSE '' END,
              CASE WHEN with_check ~ '(?<!SELECT )auth\.(uid|role)\(\)'
                   THEN ' WITH CHECK (' || regexp_replace(with_check, '(?<!SELECT )auth\.(uid|role)\(\)', '(SELECT auth.\1())', 'g') || ')'
                   ELSE '' END)
  FROM p
 WHERE qual ~ '(?<!SELECT )auth\.(uid|role)\(\)'
    OR with_check ~ '(?<!SELECT )auth\.(uid|role)\(\)'
 ORDER BY schemaname, tablename, policyname;
