# UI-WIRE-01: the day-close page uses the dated server function

Local candidate, awaiting independent review. Not an approval of day close, merge or release.

## What the page does now

- `useCloseDay` calls only `close_day_for_date` and sends the date shown on the screen the person reviewed. There is no fallback to `close_day`, even when the new function is missing.
- The existing complete-reads check and the in-flight lock stay. The page also re-reads its own store day before sending.
- The attempt (its day only, no money) is written to `localStorage` before the request leaves, for this environment, store and account. If it cannot be written, nothing is sent.
- One request per press. No automatic retry, and an offline press is not kept for later.

## Reading the reply

| Reply | Meaning |
|---|---|
| 200, `success: true`, `closed_for` equal to the sent day, a time zone and the six money numbers | Saved |
| 400 `P0001 expected_date_mismatch` with `saved: false` and the sent day in DETAIL | Refused. The clock and reads are refreshed and a new review is required. Nothing is sent by itself |
| `forbidden_role`, `forbidden_tenant`, `42501` with 401 or 403 | Refused, no permission |
| 404 with `PGRST202` or `42883` | The function is not on this server. Refused |
| Anything else, no reply, or 20 seconds without one | Not confirmed |

## An unconfirmed attempt

A card stays above every screen, also after a reload or in a second tab of the same account. New closes are blocked. The check reads the server's store day first, then the row of the attempted day and store, directly from the server. A failed or incomplete read changes nothing.

| Check result | What the card says | Way out |
|---|---|---|
| The row exists | Saved in the record, perhaps by another device; compare the numbers | Acknowledge |
| No row, the server is still on that day | Not in the record yet; a late request may still arrive | Review and explicitly allow a repeat for that same day, or check again |
| No row, the server is on another day | That day is not saved and cannot be saved from this screen now | Acknowledge, then review the current day |
| The read failed | Unknown | Check again |

A repeat for the same day is safe: the server accepts only that day and keeps one row. A refused repeat does not settle the first attempt.

## Known limits

- **Not solved:** `close_day` and direct writes to `day_closes` stay open on the server, so old pages can still save an unreviewed day. The fence is a later task.
- The page must not be published before migration `20261222110000`. Without it every close is refused as unavailable.
- After midnight the page cannot save a missed day. It says so. The server contract has no late-close path.
- "Not saved" is what the record shows at the check. A write that commits in the same instant, a time zone set back, or, with a device clock set ahead, a request held until the server reaches that day could still be stored later. The page sends at most the reviewed date in all of these.
- If browser storage is cleared after a lost reply, the card is gone. The saved row still shows in the closes list.
- Two tabs of one account can both send the same day in the same moment. The server keeps one row.
- `types.ts` has one entry added by hand, not a full regeneration.
- The gate, the pins and CI were not changed in this task. They were in CI-PIN-01: `docs/ci-pin-01/NOTES.md`.

## Later repin (done in CI-PIN-01)

`src/routes/_authenticated/app.tsx`, `src/lib/db.ts`, `src/integrations/supabase/types.ts`, `tests/c5-journey/browser.py`, `tests/day-close-clock/replay.mjs`, the new source files and the new migration.

## Tests

- `tests/unit/day-close-operation.test.ts`: the reply, attempt and check rules. Runs under Bun, or plain Node 22.18 or later without `node_modules`.
- `tests/day-close-wire/broken-unit.mjs`: broken copies of that module; each must fail the unit test. Plain Node.
- `tests/day-close-wire/browser.py`: the real page against real Auth, PostgREST and PostgreSQL, with a moved database clock for midnight. `broken.mjs` builds broken pages for `--broken`.
- `tests/day-close-wire/journey.py`: the CI money journey on the same local stack.

CI-PIN-01 wired these into `.github/workflows/day-close.yml`, except `journey.py`, whose script runs in `release-finance`. `bun run test:unit` also picks up the unit test. `tests/day-close-clock/replay.mjs`, which CI runs, got a neutral stand-in for the new page hook; its expectations are unchanged.

## Rollback

Revert the UI-WIRE-01 commit. The page then calls `close_day` again and the server function can stay. No data step. A leftover `mongezz.day-close-attempt.v1` entry in a browser is ignored by the old page.
