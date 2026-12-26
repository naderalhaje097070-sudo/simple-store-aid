# READ-LIMIT-01: a long list is read whole, or it is not shown as a number

## Intake
- **Type and risk:** defect in the reads behind every money figure of the page. High impact: a shop sees wrong debts and wrong collections without a warning.
- **Authority:** the coordinator's order in the Claude session, 2026-12-24, on the owner's request: one task, local only. No push, pull request, merge, deployment, publishing, production, permission or payment action.
- **Base:** integration `c95e22c4bf9dfca9d1b24054944c81fdfa7bc7d4`, tree `26a58f8bf4c648f6b5fd8c93668a27f581655564`. Branch `local/read-limit-01`.
- **Now on:** integration `f3014d702daa279c1d9f424fe09273fc5d7bd0e2`, tree `62fa6aa029f569964c4367987191a193e7af3cef`, taken in by a merge on 2026-12-25; see "Update" below. The figures under "Results" were measured before it.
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
7. If the lines of an invoice are cut, they are read whole in the same way. They count only if the invoice is then still there, unchanged and as long (added on 2026-12-26, `changes/read-limit-01-lines-fix-01/INTAKE.md`).
8. A failed read of products, customers or couriers is now said on the screen. Before, it looked like an empty list.

## Known limits
- **Each list is of one moment, the lists together are not.** Invoices and payments are separate reads, as before. If another device sells between the two, one list may show the sale a moment before the other, until the next read. The saved day close is computed by the server in one transaction and is not affected.
- **Expenses and payments have no `updated_at`.** Nobody can change a payment from outside the server's functions, and none of them does. An owner could change an expense by a direct API call; the page has no such button. Such a change during a read of more than one page is not noticed until the next read.
- **Cost.** A shop above the limit pays one request per page and one for the check, for each list, after every sale. This is right for some thousands of rows. For tens of thousands the figures should come from the server as sums. That is a separate task with a database change.
- **More than 100 changes during one read** (Gemini, low, accepted as it is). The check compares the number of rows and the 100 last changed ones. If more than 100 rows change while a list of several pages is read and the number stays the same, a change to a row that was already read can go unnoticed until the next read.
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

## Update onto integration `f3014d7`, 2026-12-25

The owner's order, relayed by the coordinator: take in integration after pull request 122 by a merge, without force; keep every step of `day-close.yml`; generate the source manifest again; keep the message timer; run all tests; weaken none.

- **Commits:** merge `ad32982e8389aa96d9298bec1b45fc8bf880084a`, then `a21f193c4c3b0d49c90d34294b28dadc51cbd6a8` (one test file and the manifest), then this record. The second one is the tested commit.
- **Conflicts:** `day-close.yml`, `DECISIONS.md`, `PROJECT_STATE.md`, `TASKS.md` and the manifest, as expected. No product file. `src/lib/db.ts`, `src/lib/read-all.ts`, `src/features/`, `tests/read-limit/` and `tests/unit/` are byte for byte those of `1c49892`.
- **`day-close.yml`:** nothing was removed. In the stack job the first sign-in runs first and the long lists after it, both before the wait for midnight. The message step is in the page job.
- **`app.tsx`:** holds both changes, the timer of TOAST-TIMER-01 (`toastTimer`, `clearTimeout`) and the notice for lists that cannot be read.
- **The manifest** was printed by `candidate_identity.py --print-manifest`, not edited.

**One test needed a change.** On the merged page the message test failed 0 of 7 before its first step. Its stand-in server sent lists without a row count, and the reader refuses a list without a count: it may be cut. The real API always sends the count when it is asked. The stand-in server in `tests/toast-timer/browser.py` now does the same, and gives the number of lines of each invoice. No scenario, expected time or limit changed. Proof that it still finds the defect: the page from before TOAST-TIMER-01 fails the same five of seven with the same times (250, 250, 1600, 499 and 800 ms), and the six broken copies are still caught.

### Results of the update (the author's, on `a21f193`, isolated and with invented shops)

| Check | Result |
|---|---|
| Long lists, page built from `f3014d7` | 0 of 13: the defect |
| Long lists, page of this branch | 23 of 23 (13 scenarios, 10 broken pages caught), once alone and once inside the day-close job |
| Unit tests; broken copies at unit level | 154 pass; 10 of 10 caught |
| Messages (TOAST-TIMER-01) | 13 of 13 |
| First sign-in (ONBOARD-FIRST-LOGIN-01) | 53 of 53, 11 of 11 broken pages caught, verdict passes |
| Sign-in form (AUTH-SSR-FORM-01) | 34 of 34, 6 of 6 broken pages caught, verdict passes |
| Day close in SQL | before 7, after 28, fence 30, rollback 32, broken copies 7 and 25, role 12: all as required |
| Day close on the real page, across midnight in Tripoli, 2026-12-25 22:00 UTC | 34 of 34, verdict passes |
| Finance, nine jobs | journey 197 and 197 checks, collection 108, 88 and 111, sale 58, 38 and 59, quantity 69: none missing, none failed. The restore check passes for the three collection jobs |
| B5, the four jobs that run after a merge | lifecycle fresh 445, lifecycle upgrade 450, ssr 42, billing 207: none failed |
| Workflow jobs `integrated-quality` and `compatibility`, their own steps | every step that ran exits 0; the install steps were not repeated |
| Browser containment; audit (Bun 1.4.0, as in the workflow) | 67 scenarios, 0 failures; no finding |
| Lint | 0 errors, 18 warnings |

Time until the figures were complete with 2500 rows: 1.7 s before, 3.0 and 3.7 s after.

### What failed in this round
1. **The message test, 0 of 7 on the merge commit.** The only failure that led to a change in the repository; see above.
2. **Finance jobs 4 to 9, the SQL contracts, first sign-in, long lists and the midnight page in the first run of the lab.** The restore check of finance job 3 removes its database by design, and the script of the lab went on without starting a new one. No test ran in these: the connection was refused. The script was stopped and started again from job 4, with a new database after each restore check. All passed.
3. **`lifecycle` fresh and upgrade of B5, step 7, exit 2.** The script of the lab passed the proxy variables of its container, and the guard of the project refused them (`SEC_ENV_WRITE_HARNESS_BLOCKED`), as it should. They were left out; nothing in the repository was changed. Both jobs then ran once and passed.
4. **Release gate, candidate identity, inventory and B5 contract, first run.** The clone's `origin` was a local folder and not the repository on GitHub. With the right address all four pass.
5. **`bun audit` with Bun 1.2.14** does not exist. It ran with 1.4.0, as in the workflow.
6. **Browser containment inside the job** found its port taken by the lab. It ran alone.

**Older tests that fail here and on `f3014d7` alike,** with the same cases and the same text. No workflow of a pull request into integration calls them:
- `c4-sale/history` 2, `c5-collection/history` 2 and `c-source/quantity-bridge` 2: they pin `db.ts` and `app.tsx` to earlier states;
- `g0-qs/qs-contract` 1 of 15, and `account-lifecycle/test_owner_catalog_probe` 1 of 13.

### Not tested in this round
GitHub CI on this head; production, its real row limit and whether its answers carry the total; Safari and a real phone (the phone is Chromium at 390 by 844); `edge-runtime` in the local stack; Node 24 of the runners (22 here); more than 2500 rows on the real page.

## Verdict by name, 2026-12-26

Gemini accepted `36dead67af64a259561d4b576f5709223ffb7ebe` locally with one medium finding: the long-lists step of `day-close.yml` was decided by its exit code alone. A run in which a scenario or a broken page is missing also exits with 0. The coordinator ordered this repair only, before a push.

- **Commit:** `b7844b0aacfe7a9ebceeef5fb60bf2a0dc9d6d87`, tree `125a943006c6a907e6d09974826c9095a487aac9`, on top of the reviewed head. It is the tested commit; the record after it changes no test and no product file.
- **`required.json`:** a new part `read-limit` names the 13 scenarios and the 10 broken pages, and the field with the server version. The other parts are unchanged.
- **`day-close.yml`:** the last step of `day-close-stack` also hands over `read-limit.json` and calls `verdict.py read-limit … --server 17.6`, with the same source commit as the other results. The long-lists step still stops the job by its own exit code. Nothing was removed.
- **`verdict.py`:** only its usage line. Its rules already covered this.
- **`test_verdict.py`:** three new tests; the 24 before are unchanged. They refuse each missing, skipped, failed or uncaught case, another server and another commit. They also compare the list with `browser.py`, `broken.mjs` and the workflow.
- **The manifest** was printed by `candidate_identity.py --print-manifest`, not edited.

| Check | `36dead67` | `b7844b0a` |
|---|---|---|
| The last step of the job, taken from each workflow, over complete results | exit 0 | exit 0 |
| The same with one of the 23 cases missing, one at a time | exit 0, 23 of 23 times | exit 1, 23 of 23 times |
| The same with a case skipped, failed, uncaught, twice or unlisted; another server or none; no file or an empty one | exit 0, 9 of 9 | exit 1, 9 of 9 |
| Results of another commit, or no commit given | exit 1 | exit 1 |
| A real run of one scenario only (it exits with 0) | not refused | refused |
| Self-test of the verdict after a scenario, a size or a broken page is deleted, or the step runs fewer | passes, 5 of 5 | fails, 5 of 5; also without the verdict line or the hand-over |
| Long lists on a new local stack, PostgreSQL 17.6, 65 migrations | | 23 of 23, verdict passes |

In the third row a failed or an uncaught case would have stopped the job one step earlier, by the exit code. The other cases would have passed the whole job if the run ended with 0.

- **Also passed on `b7844b0a`:** the page job with its verdict (21, 21, 15, 7 and 6 by name), the checks of Quality, unit 154, unit-level broken copies 10 of 10, candidate identity 46, integrated identity 29, release gate and its 55 tests, G1 17, refusals of the SQL lab 14.
- **Failed first, all in the lab:** the first stack did not start, because the registry refused an image that these tests do not use; the first long-lists run then had no stack to read. The first copies for the self-test lacked `docs/`, so all of them failed, the unchanged one too. The stack was started without the unused services, the copies were completed, and both ran again.
- **Not repeated:** the SQL contracts, the fence, the rollback, first sign-in, the wait for a real midnight, finance and B5. No product file, migration or test of theirs changed since `a21f193`.
- **Not run:** GitHub CI on this head.
- **Rollback of this repair:** `git revert b7844b0aacfe7a9ebceeef5fb60bf2a0dc9d6d87`. The step then decides by its exit code again.

## For the reviewer
- On the update, look first at `git diff f3014d7..HEAD -- tests/toast-timer .github`: is anything there weaker than before?
- ONBOARD-FIRST-LOGIN-01, AUTH-SSR-FORM-01 and TOAST-TIMER-01 are in now (see "Update"). Merging with LOVABLE-BUILD-TARGET-01 or with pull request 114 still conflicts in the record files and in the generated `candidate-63-source.json`. Regenerate the manifest after each merge and test the result again.
- `src/lib/db.ts` is on the list of financial files, so the release gate asks for the owner's approval of the exact commit.

## Before a release
- GitHub CI on the exact commit.
- One look at the real site: the answer to a list request must carry `Content-Range` with a total. Without it, the page refuses to show figures instead of showing wrong ones.
- How many rows the largest real shop has. This was not looked up; production was not contacted.

## Rollback
- **Before a push:** drop the local branch. GitHub still has `1c49892`.
- **After a merge into integration:** `git revert -m 1 <merge commit>`, then print the source manifest again with `candidate_identity.py --print-manifest`. No data step and no setting to undo.
