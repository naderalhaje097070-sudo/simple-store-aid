-- PERF-RLS-INITPLAN-01 equivalence check (read only over lab_perf.before / lab_perf.after).
-- PASS requires: the same set of policies; identical permissive, roles and cmd; identical normalized
-- USING and WITH CHECK text; at least one expression actually changed; and no unwrapped auth call left.
SELECT json_build_object(
  'policies_before', (SELECT count(*) FROM lab_perf.before),
  'policies_after',  (SELECT count(*) FROM lab_perf.after),
  'missing_or_extra', (SELECT count(*) FROM (
       (SELECT schemaname, tablename, policyname FROM lab_perf.before EXCEPT SELECT schemaname, tablename, policyname FROM lab_perf.after)
       UNION ALL
       (SELECT schemaname, tablename, policyname FROM lab_perf.after EXCEPT SELECT schemaname, tablename, policyname FROM lab_perf.before)) x),
  'attribute_changes', (SELECT count(*) FROM lab_perf.before b JOIN lab_perf.after a USING (schemaname, tablename, policyname)
                         WHERE b.permissive IS DISTINCT FROM a.permissive OR b.roles IS DISTINCT FROM a.roles OR b.cmd IS DISTINCT FROM a.cmd),
  'normalized_expression_changes', (SELECT count(*) FROM lab_perf.before b JOIN lab_perf.after a USING (schemaname, tablename, policyname)
                         WHERE b.qual_norm IS DISTINCT FROM a.qual_norm OR b.check_norm IS DISTINCT FROM a.check_norm),
  'raw_expression_changes', (SELECT count(*) FROM lab_perf.before b JOIN lab_perf.after a USING (schemaname, tablename, policyname)
                         WHERE b.qual IS DISTINCT FROM a.qual OR b.with_check IS DISTINCT FROM a.with_check),
  'unwrapped_auth_calls_after', (SELECT count(*) FROM lab_perf.after
                         WHERE qual ~ '(?<!SELECT )auth\.(uid|role)\(\)' OR with_check ~ '(?<!SELECT )auth\.(uid|role)\(\)')
) AS equivalence;
