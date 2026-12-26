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

## Rollback
Revert the commit and print the source manifest again. No data step.
