-- LAB ONLY (cac0a567). Not part of the production procedure. Simulates the original request for attempt 2
-- whose reply was lost and which reaches the server late: it waits (bounded to 100 s) until the invalidation
-- advance_2.sql has committed, then runs the unchanged, md5-checked bytes of attempt_2.sql through the existing
-- lab helper, which records the outcome in lab_fetch.log in the same transaction. Replace :seq with the
-- lab_fetch.src sequence number under which attempt_2.sql was fetched (md5 deaa021638848ff1f6cf63f06b41f028).
DO $wait$
BEGIN
  FOR i IN 1..100 LOOP
    EXIT WHEN (SELECT attempt FROM monjez_private.c7_final_fence) <> 2;
    PERFORM pg_sleep(1);
  END LOOP;
END $wait$;
BEGIN ISOLATION LEVEL READ COMMITTED;
SELECT lab_fetch.run_fenced_recorded(:seq, 'late-original-attempt-2');
COMMIT;
