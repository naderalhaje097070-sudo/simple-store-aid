# READ-LIMIT-01: a long list is read whole, or it is not shown as a number

## Intake
- **Type and risk:** defect in the reads behind every money figure of the page. High impact: a shop sees wrong debts and wrong collections without a warning.
- **Authority:** the coordinator's order in the Claude session, 2026-12-24, on the owner's request: one task, local only. No push, pull request, merge, deployment, publishing, production, permission or payment action.
- **Base:** integration `c95e22c4bf9dfca9d1b24054944c81fdfa7bc7d4`, tree `26a58f8bf4c648f6b5fd8c93668a27f581655564`. Branch `local/read-limit-01`.
- **In scope:** the list reads of `src/lib/db.ts` (invoices, payments, expenses, customers, products, couriers), one shared reader, the notice when products or customers cannot be read, "آخر الفواتير" on the home screen, tests, records.
- **Out of scope:** money formulas, database, migrations, permissions, the row limit of the server, dependencies, AUTH, ONBOARD and BUILD work, `main`, `lovable-sync`.

## Defect
Each list was one request. The API answers with at most `max_rows` rows (1000 by default) and only says so in a header that nobody read.
- Invoices, products and customers come newest first, so the oldest vanish, and with them old debts.
- Payments and expenses come oldest first, so the newest vanish, and with them today's collections.
- The limit also applies to the lines inside one invoice: 1200 lines arrive as 1000.

Separately, "آخر الفواتير" took the last three of a list that is newest first. It showed the three oldest invoices of every shop, also a small one.

## Contract
There is one reader, `src/lib/read-all.ts`; every list uses it.
1. Fixed order: `created_at`, then `id`. Rows written together share a time, so `id` decides.
2. A page starts after the last row read, not at a row number. A new row cannot shift the pages.
3. The server states with each page how many rows remain. The reader stops when a page holds all of them, whatever the limit is. The limit is neither assumed nor changed.
4. A list that fits in one page costs one request, as before. One request is one snapshot.
5. After several pages, one more light request compares the list with the server: the number of rows, and the 100 last changed rows. If they differ, the list is read again, at most three times.
6. If a page fails, the server gives no count, or the list never holds still, the read fails as a whole. The existing notices then say that the figures are not available or not complete. A part is never returned.
7. If the lines of an invoice are cut, they are read whole in the same way.
8. A failed read of products, customers or couriers is now said on the screen. Before, it looked like an empty list.

## Known limits
- **Each list is of one moment, the lists together are not.** Invoices and payments are separate reads, as before. If another device sells between the two, one list may show the sale a moment before the other, until the next read. The saved day close is computed by the server in one transaction and is not affected.
- **Expenses and payments have no `updated_at`.** Nobody can change a payment from outside the server's functions, and none of them does. An owner could change an expense by a direct API call; the page has no such button. Such a change during a read of more than one page is not noticed until the next read.
- **Cost.** A shop above the limit pays one request per page and one for the check, for each list, after every sale. This is right for some thousands of rows. For tens of thousands the figures should come from the server as sums. That is a separate task with a database change.
- **A list that never holds still** is refused after three reads. The page tries again by itself (React Query, three more times), and the button remains.
- **Not changed:** the MCP tools state their own limits; the last 30 day closes are a limit by design; the lists of the admin page come from functions and were not examined.

## Tests
- `tests/unit/read-all.test.ts`: the real supabase-js client against a small API with a row limit. Sizes around the limit, equal times, other limits, changes at every point of a read, failed pages, missing counts, a read that was given up.
- `tests/read-limit/browser.py`: the real page on a real local Supabase stack with `max_rows = 1000`. 999, 1000, 1001 and 2500 rows in each of the five lists, compared with SQL and with the saved day report; a sale, a collection and a deletion during a read; failed pages; a list that never holds still; an invoice of 1200 lines.
- `tests/read-limit/broken.mjs`: 13 broken copies. Each must fail the tests that are named for it.
- Workflows: the unit part runs in Quality, the browser part in the stack job of Day close. No existing step, test or limit was removed or relaxed.

## Results
Measured on the tested commit (see the receipt of the package), local PostgreSQL 17.6 and PostgREST with `max_rows = 1000`. The shop has 400 collected today and 300 of open debts, whatever its size.

| Rows in each list | Before: collected, debts | After: collected, debts | Requests per list, after |
|---|---|---|---|
| 999 | 400, 300 | 400, 300 | 1 |
| 1000 | 400, 300 | 400, 300 | 1 |
| 1001 | **390, 240** | 400, 300 | 3 |
| 2500 | **0, 0** | 400, 300 | 4 |

- Before: 0 of 13 scenarios pass. At 999 and 1000 rows only "آخر الفواتير" is wrong. From 1001 rows on, the oldest customer and product are missing too. The figures looked final; there was no warning.
- After: 13 of 13, and 10 of 10 broken pages are caught. The phone, SQL and the saved day report agree.
- The saved day report was right before the change too. The server computes it. The preview above the button was wrong: at 2500 rows it said 0, 0, 0.
- Time until the figures were complete, in the lab: 2500 rows, 2.0 s before and 3.0 s after; up to 1000 rows, no difference that can be told from noise.
- Unit tests: 154 pass, 140 before and 14 new.
- Finance: the nine jobs pass, each in its last run (see below), and the restore check with its 108 checks.
- Day close: the SQL contract, the fence, the rollback, the broken SQL copies and the role pass; the real page passes 34 of 34 across one real midnight; the verdict passes. The long lists ran inside this job too, in the order of the workflow: 23 of 23.
- Three of the nine finance jobs of the local lab stopped at first, before they reached any product code: the first synthetic sign-up got 502. After a database reset, Auth and Storage had swapped their addresses, and the local gateway kept the old ones. They were run again after a restart of the gateway. The receipt has all runs.

## What went wrong on the way
- The first version of the check asked for whole invoices with their lines. It took about 200 ms on the server; it now asks for three columns and takes about 10 ms.
- Two broken copies were not caught by the browser at first. In one, the check after the pages hid the fault, so that copy now has both parts removed. In the other, the scenario stopped for a reason that is not a finding, so it now looks for the "not complete" notice first.
- The first unit file used `node:test`. When two such files run in one `bun test` (1.2.14), the tests of one of them vanish without an error: 145 instead of 154. The new file uses `bun:test`. **This corrects the cause recorded for VERCEL-ENV-FENCE-01**, which named a top-level `await`. A second `node:test` file would bring it back; nothing guards against that yet.

## For the reviewer
- Merging with ONBOARD-FIRST-LOGIN-01, AUTH-SSR-FORM-01 or LOVABLE-BUILD-TARGET-01 conflicts in the record files and in the generated `candidate-63-source.json`, and with ONBOARD also in `day-close.yml`. No product file of this change conflicts with them. Regenerate the manifest after each merge and test the result again.
- `src/lib/db.ts` is on the list of financial files, so the release gate asks for the owner's approval of the exact commit.

## Before a release
- GitHub CI on the exact commit.
- One look at the real site: the answer to a list request must carry `Content-Range` with a total. Without it, the page refuses to show figures instead of showing wrong ones.
- How many rows the largest real shop has. This was not looked up; production was not contacted.

## Rollback
Revert the commits. No data step and no setting to undo.
