-- SERVER-DATE-01: close exactly the store day the caller reviewed, or write nothing.
-- Additive. public.close_day(text) keeps its body, result and grants, and still
-- closes whatever day the server clock is in; callers that use it stay exposed to the
-- midnight defect until a later compatibility fence.
--
-- Why the checks sit where they do:
--   now() is fixed when the transaction starts and close_day derives its day from it,
--   so a request that waits for a lock across midnight still sees the old day. The
--   real clock is therefore read after the tenant row is locked, and again after the
--   write, because the insert itself can wait for an uncommitted close of the same day.
--   FOR NO KEY UPDATE on the tenant row serialises two devices of one store and holds
--   the time zone still; it does not block sales, whose foreign keys take KEY SHARE.
-- The money rules stay in one place: this function calls close_day and does not repeat
-- its formulas. Every refusal is an exception, so the whole request rolls back.
-- Errors (SQLSTATE P0001, JSON in DETAIL): expected_date_required,
--   expected_date_mismatch; plus the existing account_inactive, forbidden_tenant and
--   forbidden_role.
-- Rollback: DROP FUNCTION public.close_day_for_date(date, text); no data step.
BEGIN;
SET LOCAL lock_timeout = '5s';

CREATE FUNCTION public.close_day_for_date(p_expected_date date, p_note text DEFAULT NULL)
RETURNS jsonb
LANGUAGE plpgsql
VOLATILE
SECURITY DEFINER
SET search_path = pg_catalog, pg_temp
AS $function$
DECLARE
  v_tenant uuid;
  v_tz text;
  v_transaction_day date;
  v_server_day date;
  v_result jsonb;
  v_closed_for date;
BEGIN
  PERFORM monjez_private.assert_active_actor();
  v_tenant := public.current_tenant_id();
  PERFORM public._assert_owner(v_tenant);

  IF p_expected_date IS NULL THEN
    RAISE EXCEPTION 'expected_date_required';
  END IF;

  SELECT t.timezone INTO STRICT v_tz
    FROM public.tenants t
   WHERE t.id = v_tenant
     FOR NO KEY UPDATE;

  v_transaction_day := (now() AT TIME ZONE v_tz)::date;
  v_server_day := (clock_timestamp() AT TIME ZONE v_tz)::date;

  IF p_expected_date = v_server_day AND p_expected_date = v_transaction_day THEN
    v_result := public.close_day(p_note);

    v_server_day := (clock_timestamp() AT TIME ZONE v_tz)::date;
    SELECT d.closed_for INTO v_closed_for
      FROM public.day_closes d
     WHERE d.tenant_id = v_tenant AND d.closed_for = p_expected_date;
  END IF;

  IF v_closed_for IS NULL OR v_server_day <> p_expected_date THEN
    RAISE EXCEPTION 'expected_date_mismatch'
      USING DETAIL = jsonb_build_object(
        'expected_date', p_expected_date,
        'server_date', v_server_day,
        'transaction_date', v_transaction_day,
        'timezone', v_tz,
        'saved', false)::text;
  END IF;

  RETURN v_result || jsonb_build_object('closed_for', v_closed_for, 'timezone', v_tz);
END;
$function$;

-- New public functions are executable by authenticated and service_role by default here.
-- Only a signed-in owner has a store day to close, so only authenticated keeps EXECUTE.
REVOKE ALL ON FUNCTION public.close_day_for_date(date, text)
  FROM PUBLIC, anon, authenticated, service_role;
GRANT EXECUTE ON FUNCTION public.close_day_for_date(date, text) TO authenticated;

COMMENT ON FUNCTION public.close_day_for_date(date, text) IS
  'Closes the caller''s store day only if it is p_expected_date by the server clock in the store time zone; otherwise raises and writes nothing.';

COMMIT;
