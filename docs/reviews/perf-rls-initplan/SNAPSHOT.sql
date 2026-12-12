-- PERF-RLS-INITPLAN-01: record every policy in the application schemas into lab_perf.<:snap>.
-- The normalized columns undo the wrap, so before and after can be compared exactly.
CREATE SCHEMA IF NOT EXISTS lab_perf;
DROP TABLE IF EXISTS lab_perf.:snap;
CREATE TABLE lab_perf.:snap AS
SELECT schemaname, tablename, policyname, permissive, roles, cmd, qual, with_check,
       regexp_replace(qual,       '\( SELECT (auth\.(uid|role)\(\)) AS (uid|role)\)', '\1', 'g') AS qual_norm,
       regexp_replace(with_check, '\( SELECT (auth\.(uid|role)\(\)) AS (uid|role)\)', '\1', 'g') AS check_norm
  FROM pg_policies
 WHERE schemaname IN ('public', 'monjez_private');
