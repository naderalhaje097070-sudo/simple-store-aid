-- C7 final fence: invalidate attempt 3 (move 3 -> 4). Review-only candidate.
BEGIN ISOLATION LEVEL READ COMMITTED;
SELECT pg_advisory_xact_lock(7202611201);
DO $advance$
DECLARE cur integer;
BEGIN
  IF current_user <> 'postgres' THEN RAISE EXCEPTION 'APPLY_REQUIRES_POSTGRES'; END IF;
  IF current_setting('transaction_isolation') <> 'read committed' THEN RAISE EXCEPTION 'FENCE_REQUIRES_READ_COMMITTED'; END IF;
  IF to_regclass('monjez_private.c7_final_fence') IS NULL THEN RAISE EXCEPTION 'FENCE_MISSING'; END IF;
  SELECT attempt INTO cur FROM monjez_private.c7_final_fence;
  IF cur = 3 THEN
    UPDATE monjez_private.c7_final_fence SET attempt = 4 WHERE attempt = 3;
  ELSIF cur = 4 THEN
    RAISE NOTICE 'FENCE_ALREADY_ADVANCED to 4';
  ELSE
    RAISE EXCEPTION 'FENCE_UNEXPECTED current % (expected 3 or 4)', cur;
  END IF;
END $advance$;
COMMIT;
