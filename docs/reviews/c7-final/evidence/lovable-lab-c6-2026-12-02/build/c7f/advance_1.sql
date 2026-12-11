-- C7 final fence: invalidate attempt 1 (move 1 -> 2). Review-only candidate.
BEGIN ISOLATION LEVEL READ COMMITTED;
SELECT pg_advisory_xact_lock(7202611201);
DO $advance$
DECLARE cur integer;
BEGIN
  IF current_user <> 'postgres' THEN RAISE EXCEPTION 'APPLY_REQUIRES_POSTGRES'; END IF;
  IF current_setting('transaction_isolation') <> 'read committed' THEN RAISE EXCEPTION 'FENCE_REQUIRES_READ_COMMITTED'; END IF;
  IF to_regclass('monjez_private.c7_final_fence') IS NULL THEN RAISE EXCEPTION 'FENCE_MISSING'; END IF;
  SELECT attempt INTO cur FROM monjez_private.c7_final_fence;
  IF cur = 1 THEN
    UPDATE monjez_private.c7_final_fence SET attempt = 2 WHERE attempt = 1;
  ELSIF cur = 2 THEN
    RAISE NOTICE 'FENCE_ALREADY_ADVANCED to 2';
  ELSE
    RAISE EXCEPTION 'FENCE_UNEXPECTED current % (expected 1 or 2)', cur;
  END IF;
END $advance$;
COMMIT;
