# Lovable lab run: late original refused by the C7 final fence, 2026-12-11

- **Where:** isolated lab `cac0a567-a268-4488-880b-961c76603cb3`, through the Lovable `query_database` connector, 2026-12-11 17:55–18:00 UTC.
- **What ran:** `RUNBOOK.md` at commit `44043610f76160b16e494b81ad1008d3a49fb186`.
- **Not touched:** production `1c38f21a`. Nothing was published or merged, and no cron job was created.
- **Source of these results:** the run was executed by the owner's Claude chat (session `0116CPcYY2dkkoqKcfmyYB9b`), which has the Lovable connector. Its report reached the implementing session with the owner's Allow on 2026-12-11T18:09:56Z and is transcribed below.
- **Verification limit:** the implementing session has no Lovable connector and could not re-read the lab itself.

## Results by RUNBOOK step

| Step | Result | Pass criterion |
|---|---|---|
| 0 | `pg_net` fetch into `lab_fetch.src`: seq 201 `advance_2`, 202 `advance_3`, 203 `advance_3_lab_hold`, 204 `attempt_2`, 205 `attempt_3`, 206 `late_original_2_lab` (requests 65–70, HTTP 200). All md5 values match `MD5SUMS` | met |
| 1 | Baseline: fence 2; ledger 64 / `a6ca7170…` / `6eae798d…`; `VERIFY_C7_FINAL` 26/26; 0 advisory locks; `cron.job` 0; `lab_fetch.log` max n = 9 | met |
| 2–3 | `late_original_2_lab` (`:seq=204`) → client HTTP 504, so the reply was lost. Then `advance_2` verbatim → ok | — |
| 4 | **G1:** `lab_fetch.log` n = 10, `late-original-attempt-2_result` = `pid=2472586\|P0001 STALE_REQUEST attempt 2` at 17:57:35Z. Fence 3; ledger unchanged | **met** |
| 5 | `advance_3_lab_hold` verbatim → client HTTP 504; the holder keeps running on the server | — |
| 6 | **G2:** the stored md5-checked `attempt_3` bytes, run as `BEGIN ISOLATION LEVEL READ COMMITTED; SELECT lab_fetch.run_fenced_recorded(205, 'waiting-attempt-3'); COMMIT;` → `P0001 STALE_REQUEST attempt 3` (log n = 11, pid 2472631, 17:59:10Z) | **met** |
| 7 | `lab_fetch.lock_observation`: holder 2472605, waiter **2472631** (the same pid as the refused attempt), `Lock/advisory`, observed 17:59:10.081Z. Fence 4; ledger unchanged | **met** |
| 8 | Repeat safety, through the helper (seq 202 / 201): `advance_3` again → recorded `APPLIED`, the `cur = 4` notice path (log n = 12). `advance_2` again → `FENCE_UNEXPECTED current 4 (expected 2 or 3)` (n = 13) | met (see deviations) |
| 9 | `VERIFY_C7_FINAL` 26/26; 0 advisory locks; `cron.job` 0; fence left at 4 | met |

## Deviations from RUNBOOK, and their effect
1. **Step 6** ran `attempt_3` through the lab helper `run_fenced_recorded` instead of sending it verbatim.
   - The bytes are the same md5-checked file (seq 205), inside the same `READ COMMITTED` transaction shape.
   - The helper records the outcome, so the refusal is durable evidence.
   - Step 7 ties the observed lock waiter to the refused attempt by pid (2472631), so G2 is still proven.
2. **Step 8** ran both repeats through the helper.
   - The helper records `APPLIED` whenever no exception occurs. For `advance_3` at 4, that is the `FENCE_ALREADY_ADVANCED` notice branch, which changes nothing.
   - The notice text itself was not captured. Step 9 shows the fence still at 4.
3. **Steps 2 and 5:** the lost reply appeared as HTTP 504 rather than the "timed out after 60s" seen on 2026-12-03. The effect is the same: no reply while the server-side work continues.

## Conclusion
The gap recorded in `../lovable-lab-c6-2026-12-02/RESULT.md` §"What this round does NOT prove" is closed **for the fence over this transport**:
- a late original whose reply was lost, arriving after the invalidation, is refused with `STALE_REQUEST` and changes nothing (G1);
- a request that arrives while the invalidation holds the lock waits on it and is refused the same way (G2);
- the invalidation is compare-and-set and safe to repeat.

**Not covered by this run:**
- the production procedure itself (production constants, the real drain window);
- the 62 → 64 path under a late original. At 64, the fence refusal comes before the ledger guard, which is why this run is decisive for the fence, but it does not re-exercise F at 62.

Production apply and Publish remain owner decisions.
