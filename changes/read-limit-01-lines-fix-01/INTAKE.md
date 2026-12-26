# READ-LIMIT-01-LINES-FIX-01: a removed invoice is not shown as profit without a cost

## Change Gate 0
- **Type and risk:** defect in the list reads of READ-LIMIT-01. Medium by the reviewers, on a financial file (`src/lib/db.ts`): a wrong profit was shown without a warning. Nothing that is stored is wrong.
- **Work mode:** existing project change, local only.
- **Authority:** the owner's words, 2026-12-26 10:32 Libya time, relayed by the coordinator: «نعم، إصلاح محلي فقط». No push, change of pull request 123, merge, deployment, Lovable, real database, key, payment, library, migration, or removed or weaker check.
- **Base of the repair:** `186030a1304a83aa3aa5025013136c8ec2386531`, tree `97a838739cf1e75f2702d71ba422b9fcf3c3095f`, the head of pull request 123. Its base is integration `f3014d702daa279c1d9f424fe09273fc5d7bd0e2`.
- **Source:** thread `discussion_r5057766013` of the Codex connector on `src/lib/db.ts:565` (P2). Gemini confirmed it in the source and rejected the head for a merge.
- **In scope:** the second read of cut invoice lines in `useInvoices`, its check in `src/lib/read-all.ts`, tests for it, the lists of required cases, the source manifest, records.
- **Out of scope:** every money formula, how other lists are read, the row limit, the database, permissions, the text and look of the page, the other known limits of READ-LIMIT-01.

## Defect
The limit of the API also cuts the lines inside one invoice. The page then reads these lines as a list of their own. If the invoice is deleted between the two reads, its lines are gone too: the server answers "0 of 0", which is a whole list. The page kept the invoice with its total and gave it no lines, so its cost was 0 and its whole total counted as profit.

Only an unpaid invoice can be deleted, so the wrong figures are the sales, the gross and the expected profit of the period, the debts, and the margin on the page of the invoice. It needs an invoice with more lines than the limit (1000) and a deletion within a fraction of a second. The next read corrects it.

## Contract
Lines that were read separately belong to the invoice only if a last look shows, in one answer:
1. the invoice is still there;
2. it was not changed since it was read (`updated_at`);
3. it has as many lines as when it was read, and exactly that many were read.

Otherwise the read of the invoices fails as a whole with `IncompleteReadError`, as for a list that keeps changing. React Query already repeats a failed read up to three times in the app, and the notice with its button remains. The page never shows the part.
- An invoice that is not cut costs no further request. A cut one costs one more.

## Acceptance
- A deletion at each point of the second read fails on the old head and passes on the new one, on the real page and database.
- Unit: no invoice, 0 lines, fewer or more lines, a changed invoice, a failed look, a right long invoice.
- Two shops: a deletion in one changes nothing in the other, and neither can read or delete the invoice of the other.
- New broken copies are caught. All 13 scenarios and 10 broken pages of before stay required and pass.

## Results (2026-12-26, isolated, invented shops; the author's, not an independent acceptance)
Tested commit: `9d89237343bb98ca47555da29fa59a2f0bec0ee5`, tree `c6571beca6d06e647193ca0b7a46a7bbf5a259e8`. The commit after it holds records only.

A shop with sales of 200, a cost of 120 and a gross profit of 80 today, and one unpaid invoice of 1200 lines, total 1200, that is deleted during the read. Real page, local PostgreSQL 17.6 and PostgREST with `max_rows = 1000`:

| Deleted | `186030a1`: sales, cost, gross profit | `9d892373` |
|---|---|---|
| Before its lines are read | **1400, 120, 1280** | no figure; after a retry 200, 120, 80 |
| Between two pages of its lines | **1400, 120, 1280** | no figure; after a retry 200, 120, 80 |

| Check | Result |
|---|---|
| Long lists on the page of `186030a1`, the three new scenarios | 1 of 3. The two above fail; two shops pass, as they should |
| Long lists on this commit | 27 of 27: 16 scenarios (13 before) and 11 broken pages (10 before); the verdict passes with server 17.6 |
| The last step of `day-close-stack` with one case missing or bent | complete: exit 0; 39 of 39 others refused, each of the 27 names among them |
| Self-test of the verdict | 27 of 27; 7 of 7 bent links between tests, list and workflow noticed |
| Unit | 161 of 161 (154 before and 7 new) |
| Broken copies at unit level | 15 of 15 caught (10 before) |
| Money journey on a new local stack, not changed | 197 of 197 controls, realized profit 135 as expected |
| Sale: contracts and four browser tests without a database; profit report | pass |
| Job `day-close-page` with its verdict | 21, 21, 15, 7 and 6 by name, passes |
| Quality checks, build, typecheck, lint of changed files, release gate and its 55 tests, candidate identity 46, integrated identity 29, G1 17 | pass |

- **Unchanged:** every formula, `src/domain/finance`, `app.tsx`, the workflows, and every scenario, expected value and time limit of before. The three lines of `required.json` for the new cases and the new broken page are additions.
- **Two shops:** the shop that kept its invoice shows 1400, 720, 680 while the other deletes its own. It never asks for the other invoice. The other owner reads 0 rows of it and is refused when deleting it.

### What failed on the way
- The two new scenarios on the old head: the defect. At first they were one scenario, which stopped at the first moment; they were separated so that each shows it.
- Nothing else failed. The earlier failures stay recorded in `changes/read-limit-01/INTAKE.md`.

### Limits
- An invoice that is changed, not deleted, during this read is refused as well and read again. This is stricter than before and only for cut invoices.
- The test page does not repeat a failed read by itself; the app does (React Query, up to three times). That was read in the source, not measured.
- If the invoice is deleted after the last look, the page shows it whole, with its cost, until the next read. This holds for every list.

### Not run
GitHub CI on this commit; `day-close-stack` as a whole (the SQL contracts, first sign-in, a real midnight), the other finance jobs, B5; production and its real row limit; Safari and a real phone. No file of these suites changed.

### For the reviewer
The order was local only: nothing was pushed, and the thread on the pull request was neither answered nor resolved. Pull request 123 still shows `186030a1`.

## Rollback
`git revert 9d89237343bb98ca47555da29fa59a2f0bec0ee5`, then print the source manifest again with `candidate_identity.py --print-manifest`. No data step. Before a push it is enough to drop the local branch.
