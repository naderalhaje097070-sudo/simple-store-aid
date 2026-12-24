-- LEGACY-DAY-CLOSE-01: close_day_for_date(date, text) becomes the only way to close a day.
--
-- Migration 64 added the dated close. Until now an old page, a direct call of close_day(text) and a
-- direct write to day_closes could still save a day that the owner had not reviewed.
-- This migration takes those rights away. It changes no function, no calculation, no column and no row.
--
-- RELEASE CONDITION: do not apply this to production before it is proven that the live page calls
-- close_day_for_date only. A page that still calls close_day cannot close a day afterwards.
-- See docs/legacy-day-close-01/DESIGN.md.
--
-- * close_day(text) stays: close_day_for_date calls it as its owner, so the money rules live in one place.
-- * Members of a store still read their own closes. The live-account policy is not touched.
-- * service_role loses the same rights. No server code uses them, and migration 64 gave it none.
-- * sandbox_exec is a role of the platform, seen in production and created by no migration. It passes
--   RLS and could insert closes directly. It keeps SELECT. A database without that role skips the step.
-- * The migration ends by asking the catalogue. If any other role can still close a day or write a
--   close, it fails and nothing is changed.
--
-- Rollback (opens the three old ways again): docs/legacy-day-close-01/rollback.sql. No data step.
BEGIN;
SET LOCAL lock_timeout = '5s';

-- Without a working dated close this would leave no way to close a day at all.
DO $check$
BEGIN
  IF NOT EXISTS (
    SELECT 1
      FROM pg_catalog.pg_proc AS dated
      JOIN pg_catalog.pg_proc AS old ON old.oid = to_regprocedure('public.close_day(text)') AND old.proowner = dated.proowner
      JOIN pg_catalog.pg_class AS closes ON closes.oid = to_regclass('public.day_closes') AND closes.relowner = dated.proowner
     WHERE dated.oid = to_regprocedure('public.close_day_for_date(date,text)')
       AND dated.prosecdef AND old.prosecdef AND closes.relrowsecurity AND NOT closes.relforcerowsecurity
       AND has_function_privilege('authenticated', dated.oid, 'EXECUTE')
  ) THEN
    RAISE EXCEPTION 'legacy_day_close_fence: close_day_for_date is not ready to be the only way to close a day';
  END IF;
END $check$;

REVOKE ALL ON FUNCTION public.close_day(text) FROM PUBLIC, anon, authenticated, service_role;
REVOKE INSERT, UPDATE, DELETE, TRUNCATE ON TABLE public.day_closes FROM PUBLIC, anon, authenticated, service_role;

DO $platform$
BEGIN
  IF EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname = 'sandbox_exec') THEN
    REVOKE ALL ON FUNCTION public.close_day(text) FROM sandbox_exec;
    REVOKE INSERT, UPDATE, DELETE, TRUNCATE ON TABLE public.day_closes FROM sandbox_exec;
  END IF;
END $platform$;

DROP POLICY IF EXISTS "owners insert day_closes" ON public.day_closes;
DROP POLICY IF EXISTS "owners update day_closes" ON public.day_closes;
DROP POLICY IF EXISTS "owners delete day_closes" ON public.day_closes;

DO $closed$
DECLARE
  v_open text;
BEGIN
  SELECT string_agg(found.what, '; ' ORDER BY found.what) INTO v_open
    FROM (
      -- Rights in the lists of the objects: the function, the table and its columns.
      SELECT coalesce(g.rolname, 'PUBLIC') || ' ' || listed.what AS what
        FROM (
          SELECT x.grantee, p.proowner AS owner, 'EXECUTE close_day' AS what
            FROM pg_catalog.pg_proc AS p, aclexplode(coalesce(p.proacl, acldefault('f', p.proowner))) AS x
           WHERE p.pronamespace = 'public'::regnamespace AND p.proname = 'close_day'
          UNION ALL
          SELECT x.grantee, c.relowner, x.privilege_type || ' day_closes'
            FROM pg_catalog.pg_class AS c, aclexplode(coalesce(c.relacl, acldefault('r', c.relowner))) AS x
           WHERE c.oid = 'public.day_closes'::regclass AND x.privilege_type IN ('INSERT', 'UPDATE', 'DELETE', 'TRUNCATE')
          UNION ALL
          SELECT x.grantee, c.relowner, x.privilege_type || ' day_closes.' || a.attname
            FROM pg_catalog.pg_class AS c
            JOIN pg_catalog.pg_attribute AS a ON a.attrelid = c.oid, aclexplode(a.attacl) AS x
           WHERE c.oid = 'public.day_closes'::regclass AND x.privilege_type IN ('INSERT', 'UPDATE')
        ) AS listed
        LEFT JOIN pg_catalog.pg_roles AS g ON g.oid = listed.grantee
       WHERE listed.grantee <> listed.owner AND NOT coalesce(g.rolsuper, false)
      UNION ALL
      -- Rights these roles would have through a membership.
      SELECT r.rolname || ' has the right to ' || w.what
        FROM pg_catalog.pg_roles AS r
        CROSS JOIN (VALUES ('EXECUTE'), ('INSERT'), ('UPDATE'), ('DELETE'), ('TRUNCATE')) AS w(what)
       WHERE r.rolname IN ('anon', 'authenticated', 'service_role', 'sandbox_exec')
         AND CASE w.what WHEN 'EXECUTE' THEN has_function_privilege(r.oid, 'public.close_day(text)', 'EXECUTE')
                         ELSE has_table_privilege(r.oid, 'public.day_closes', w.what) END
      UNION ALL
      SELECT 'policy ' || pol.polname
        FROM pg_catalog.pg_policy AS pol
       WHERE pol.polrelid = 'public.day_closes'::regclass AND pol.polpermissive AND pol.polcmd <> 'r'
    ) AS found;
  IF v_open IS NOT NULL THEN
    RAISE EXCEPTION 'legacy_day_close_fence: still open: %', v_open;
  END IF;
END $closed$;

COMMIT;
