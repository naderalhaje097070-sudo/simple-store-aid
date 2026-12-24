-- Emergency rollback of 20261223190000_legacy_day_close_fence_01.sql, for one case only: the live page still
-- calls close_day(text), so no store can close a day. No data step.
--
-- It gives back one right, the only one that page needs: a signed-in user may call close_day(text). The function
-- itself refuses anyone but the owner of the store and writes as its own owner, so nobody needs a right on the table.
-- Not given back: any write on day_closes, for anyone; the three owner write policies; anything for service_role
-- or sandbox_exec.
--
-- What it opens again: the old close saves the day the server is in, also when the owner reviewed the day before.
-- It needs the owner's approval of a new forward migration with this text (docs/governance/DATABASE_CHANGE_POLICY.md).
-- To close it again: a new migration with the text of the fence, which can be run again.
BEGIN;
SET LOCAL lock_timeout = '5s';
GRANT EXECUTE ON FUNCTION public.close_day(text) TO authenticated;
COMMIT;
