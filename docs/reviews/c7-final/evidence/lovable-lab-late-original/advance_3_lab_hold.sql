-- C7 final fence: invalidate attempt 3 (move 3 -> 4). Review-only candidate.
BEGIN ISOLATION LEVEL READ COMMITTED;
SELECT pg_advisory_xact_lock(7202611201);
-- LAB ONLY (cac0a567). Not part of the production procedure. Holds the fence lock (taken above) until a
-- request for attempt 3 is seen waiting on it, records that waiter in the same transaction, then lets the
-- unchanged advance below run. Bounded to 100 s, under the server statement_timeout of 2 min.
CREATE TABLE IF NOT EXISTS lab_fetch.lock_observation (tag text, observed_at timestamptz, holder_pid int, waiter_pid int, waiter_query_start timestamptz, waiter_wait_event text);
DO $hold$
DECLARE w_pid int; w_start timestamptz; w_ev text;
BEGIN
  FOR i IN 1..100 LOOP
    PERFORM pg_stat_clear_snapshot();  -- pg_stat_activity is otherwise snapshotted once per transaction
    w_pid := NULL;
    SELECT a.pid, a.query_start, a.wait_event_type || '/' || a.wait_event INTO w_pid, w_start, w_ev
      FROM pg_locks l JOIN pg_stat_activity a USING (pid)
     WHERE l.locktype = 'advisory' AND l.classid = 1 AND l.objid = 2907643905 AND l.objsubid = 1 AND NOT l.granted
     LIMIT 1;
    IF w_pid IS NOT NULL THEN
      INSERT INTO lab_fetch.lock_observation VALUES ('advance_3_lab_hold', clock_timestamp(), pg_backend_pid(), w_pid, w_start, w_ev);
      EXIT;
    END IF;
    PERFORM pg_sleep(1);
  END LOOP;
END $hold$;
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
