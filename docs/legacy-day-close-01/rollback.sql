-- Rollback of 20261223190000_legacy_day_close_fence_01.sql. It opens the three old ways to save an unreviewed
-- day again, so it is for one case only: the live page still calls close_day. No data step.
-- It needs the owner's approval of a new forward migration with this text (docs/governance/DATABASE_CHANGE_POLICY.md).
-- sandbox_exec gets nothing back here: its right to insert was the platform's, not a migration's.
BEGIN;
SET LOCAL lock_timeout = '5s';
GRANT EXECUTE ON FUNCTION public.close_day(text) TO authenticated, service_role;
GRANT INSERT, UPDATE ON TABLE public.day_closes TO authenticated;
GRANT INSERT, UPDATE, DELETE, TRUNCATE ON TABLE public.day_closes TO service_role;
CREATE POLICY "owners insert day_closes" ON public.day_closes FOR INSERT TO authenticated
  WITH CHECK (tenant_id = public.current_tenant_id() AND public.has_owner_role(auth.uid(), tenant_id));
CREATE POLICY "owners update day_closes" ON public.day_closes FOR UPDATE TO authenticated
  USING (tenant_id = public.current_tenant_id() AND public.has_owner_role(auth.uid(), tenant_id))
  WITH CHECK (tenant_id = public.current_tenant_id() AND public.has_owner_role(auth.uid(), tenant_id));
CREATE POLICY "owners delete day_closes" ON public.day_closes FOR DELETE TO authenticated
  USING (tenant_id = public.current_tenant_id() AND public.has_owner_role(auth.uid(), tenant_id));
COMMIT;
