## READ-LIMIT-01 — a long list is read whole, or it is not shown as a number (updated onto `f3014d7`, local branch, awaiting independent review), 2026-12-25

- **State before:** integration `f3014d702daa279c1d9f424fe09273fc5d7bd0e2`. This branch is on GitHub at `1c49892`, made from the older base `c95e22c`. `main` stays at `249323d`.
- **Defect:** the page read each list with one request. Above the row limit of the API (1000 by default) the oldest invoices, customers and products and the newest payments and expenses vanished without a warning. With 2500 rows a phone showed 0 collected and 0 debts instead of 400 and 300.
- **Change:** one shared reader, `src/lib/read-all.ts`, reads every list page by page in a fixed order and checks it against the server. A list that cannot be read whole is an error on the screen, never a figure. "آخر الفواتير" shows the newest three; it showed the oldest. A failed read of products, customers or couriers is said on the screen. Contract, limits and results: `changes/read-limit-01/INTAKE.md`.
- **Update:** integration is merged into the branch, so a push needs no force. No product file conflicted. The timer of TOAST-TIMER-01 is kept, and so are all the steps of `day-close.yml`. One test file changed: the stand-in server of the message test counts its rows as the real API does.
- **Unchanged:** money formulas, database, migrations, permissions, the limit of the server, dependencies, every scenario, expected value and time limit of the existing tests.
- **Results, the author's:** tested commit `a21f193c4c3b0d49c90d34294b28dadc51cbd6a8`. Long lists: 0 of 13 without the change, 23 of 23 with it, twice. Unit 154 of 154. First sign-in 64 of 64, messages 13 of 13, sign-in form 40 of 40. Day close: the SQL contracts, the fence, the rollback and 34 of 34 on the real page across midnight in Tripoli (2026-12-25 22:00 UTC). Finance: nine of nine jobs. B5: four of four. What failed on the way, and the older tests that fail on integration too, are in `changes/read-limit-01/INTAKE.md`.
- **Not verified:** GitHub CI on this commit, production and its real row limit, Safari and a real phone. Publish and Pilot stay on HOLD.
- **Verdict by name, 2026-12-26:** Gemini accepted `36dead67` locally with one medium finding: CI decided the long lists by an exit code. Commit `b7844b0aacfe7a9ebceeef5fb60bf2a0dc9d6d87` adds the 13 scenarios and 10 broken pages to `required.json` and to the last step of `day-close-stack`. No product file changed. 23 of 23 again, and a run with a missing case is now refused.
- **Pull request 123, 2026-12-26:** opened for testing only with `186030a1`. Gemini reports 15 of 15 jobs passed and rejects the head for a merge: an unpaid invoice with more than 1000 lines that is deleted during the read was shown as profit without a cost.
- **Repair, local only (the owner, 2026-12-26 10:32):** commit `9d89237343bb98ca47555da29fa59a2f0bec0ee5` refuses such a read and lets it be repeated. 27 of 27 long lists, unit 161, money journey 197. Card: `changes/read-limit-01-lines-fix-01/INTAKE.md`.
- **Next:** a review of the repair, then the owner's word for a push.
- **Rollback:** drop the local branch; after a merge, revert it and generate the source manifest again. No data step.

---

## Record: pull request 122 (TOAST-TIMER-01) is merged and closed, 2026-12-25

- **Merge:** head `d54f4d718a2140c6b8fcc22803467eac267ab969` into integration `dfcbc1941484024ff73fa09f49412d009ce0b6e9`, 19:45:02Z, by the owner's account. Merge commit `f3014d702daa279c1d9f424fe09273fc5d7bd0e2`, tree `62fa6aa029f569964c4367987191a193e7af3cef`, which is the tree of the reviewed head.
- **Checks before the merge:** 15 of 15. In the first attempt `day-close-stack` failed: `first sign-in, phone 9`, 52 of 53. One repeat of that job passed with 53 of 53.
- **Cause of that failure:** not proven. The recorded text is the same as when one read of the signed-in person or of the store gets one error, on this head and on its base alike. GitHub kept no record of the requests. The follow-up is in task 7 of `TASKS.md`.
- **Reviews on that head:** Gemini and an independent Claude session, the second in place of Codex by the owner's decision for this head only (`DECISIONS.md`).
- **Checks after the merge:** 19 of 19 on `f3014d70`, first attempt, the last one at 20:30:35Z.
- **Still open:** Safari and a real phone are untested. Publish and Pilot stay on HOLD.

---

## TOAST-TIMER-01 — a message keeps its own two seconds (local branch, awaiting independent review), 2026-12-25

- **State before:** integration `dfcbc1941484024ff73fa09f49412d009ce0b6e9`, tree `f3a84afddb3149f7abaa96997a89ff674edca4df`. `main` stays at `249323d`.
- **Defect:** a message within two seconds of another one was hidden by the first one's timer, in the example after 0.25 s. "تم تسجيل المصروف" could be missed although the expense was saved.
- **Change:** `showToast` in `src/routes/_authenticated/app.tsx` stops the timer before it starts a new one. Two seconds stay two seconds.
- **Test:** 7 scenarios on the real page with a controlled clock and 6 broken copies, in the existing job `day-close-page`, judged by name. Contract, results and limits: `changes/toast-timer-01/INTAKE.md`.
- **Unchanged:** the money calculations, permissions, database, dependencies, the money journey and every existing test.
- **Results, the author's:** old page 2 of 7, tested commit `e2d05647` 7 of 7 and 6 of 6 broken copies in six runs; the unchanged money journey 197 of 197 on a new and on an upgraded local stack.
- **Not verified:** GitHub CI on this commit. Whether this was the cause of the failed journey in the first attempt of pull request 121 is likely, not proven.
- **Next:** Gemini's review of the exact head, then the coordinator's order for the push. The task is not complete before a pull request and its CI.
- **Rollback:** drop the local branch; after a merge, revert it and generate the source manifest again. No data step.

---

## Record: pull request 121 (ONBOARD-FIRST-LOGIN-01) is merged and closed, 2026-12-25

- **Merge:** head `b70777c46000bf74ebb70750c2b568f873a381b6` into integration `b13410de18d145f3eaecf38ce3ef81240b64bb14`, 15:34:19Z, by the owner's account. Merge commit `dfcbc1941484024ff73fa09f49412d009ce0b6e9`, with the tree of the reviewed head.
- **Checks before the merge:** 15 of 15. The first attempt had 13: `suite (journey, upgrade)` failed and `suite (collection, upgrade)` hung while installing the Supabase tool. The owner approved one repeat of these two jobs; both passed.
- **Reviews on that head:** Gemini accepted it; the receipt of a separate Claude session is comment 8070014937 of the pull request. Codex gave none.
- **Checks after the merge:** 19 of 19 on `dfcbc194`, first attempt: first sign-in 53 of 53, money journey 197 controls in both suites, financial suites 9 of 9, B5 4 of 4.
- The merge commit holds only a title, so the evidence that `MERGE_DELEGATION.md` (condition 6) asks for stands here.
- **Still open:** two devices at the same moment can create two stores; Safari and a real phone are untested. Publish and Pilot stay on HOLD.

---

## ONBOARD-FIRST-LOGIN-01 — the first sign-in shows the form, and a failed read never creates a store (updated onto `b13410d`, local branch, awaiting independent review), 2026-12-25

- **State before:** pull request 120 (AUTH-SSR-FORM-01) is merged into integration as `b13410de18d145f3eaecf38ce3ef81240b64bb14`, tree `523ee347cbd1029545bc89c299308aa4ec65c4de`; its 19 GitHub checks passed. This branch is on GitHub at `4748629`, made from the older base `c95e22c`. `main` stays at `249323d`.
- **Defects:** a new person saw a blank page after the first sign-in until a reload. During an outage an owner was taken for a person without a store and could create a second one.
- **Change:** one rule reads the store for both screens. "Not known" is separate from "no store", has its own screen with a retry button, and never leads to a create. Contract, limits and results: `changes/onboard-first-login-01/INTAKE.md`.
- **Update:** integration `b13410d` is merged into the branch, so a push needs no force. No product, test or workflow file was edited for it; the sign-in form repair of pull request 120 is kept as it is.
- **Test:** 53 browser scenarios and 11 broken copies on the Vercel build and a real local stack, judged by name in the existing job `day-close-stack`. The results of the update are in the INTAKE file.
- **Unchanged:** migrations, permissions, dependencies, the money calculations, the policy on several stores, Google sign-in, every existing branch.
- **Not verified:** GitHub CI on this commit, a real Vercel deployment, a real phone. Publish and Pilot stay on HOLD.
- **Open, server side:** two devices at the same moment can still create two stores.
- **Next:** an independent review (Gemini) of the local package, then the coordinator's order for the push.
- **Rollback:** drop the local branch; no data step.

---

## AUTH-SSR-FORM-01-HARNESS-FIX-01 — the sign-in form test cannot pass with a leak (local branch, awaiting independent review), 2026-12-25

- **State before:** pull request 120 is open at `e5551d6`; its 15 GitHub checks passed. The independent review accepts the repair of the form and blocks the merge: a defect of the test tool, six open threads, no recorded security receipt, no Codex receipt.
- **Defect:** the last look after a scenario could find a typed value, or fail, and the scenario stayed "passed".
- **Change:** a leak fails the scenario as the page's fault, a look that was not possible fails it as the lab's. Four smaller repairs in the same three files, one new test file, one line in Quality. Contract, results and limits: `changes/auth-ssr-form-01-harness-fix-01/INTAKE.md`.
- **Unchanged:** `src`, `verdict.py`, the required cases, migrations, permissions, dependencies, every existing branch.
- **Not verified:** GitHub CI on this commit.
- **Next:** an independent review of the local package, then the owner decides on the push. The Codex condition is a separate decision of the owner.
- **Rollback:** drop the branch; no data step.

---

## AUTH-SSR-FORM-01 — what is typed into the sign-in form never leaves in an address (local branch, awaiting independent review), 2026-12-24

- **State before:** VERCEL-ENV-FENCE-01 is merged into integration as `c95e22c` (pull request 119). `main` stays at `249323d`. ONBOARD-FIRST-LOGIN-01 is a separate local branch under independent review; this one does not contain it.
- **Defect:** submitted before the page's script had loaded, the sign-in form was sent by the browser itself, with the email and the password in the address. A failed sign-in also wrote the whole error to the console.
- **Change:** the form is disabled until the script runs, and says so; its fields have no name at any time; only the code of an error is logged. A browser test on the Vercel build runs in the existing `quality` job. Contract, results and limits: `changes/auth-ssr-form-01/INTAKE.md`.
- **Unchanged:** Google sign-in, creating a store, migrations, Auth settings, dependencies, every existing branch.
- **Not verified:** GitHub CI on this commit, a real Vercel deployment, real password managers, Safari, Firefox, a real phone. Publish and Pilot stay on HOLD.
- **For the owner:** the file is the same on `main`, so the live site may have the defect. Old addresses in histories and logs are not repaired by this.
- **Next:** an independent review, then the owner decides on the push.
- **Rollback:** drop the branch; no data step.

---

## VERCEL-ENV-FENCE-01 — a Vercel build and its runtime must belong to the same environment (as delivered; merged since as `c95e22c`), 2026-12-24

- **State before:** pull request 118 is merged into integration as `8de2d95`. The coordinator relayed an independent PASS of the B5 gate on it (Gemini). `main` stays at `249323d`.
- **Defect:** the build contract never read `VERCEL_ENV`. A production deployment could be built with the preview target, and a preview build could be started as production.
- **Change:** `production` accepts the production target only, `preview` only `preview` or `staging`, `development` only loopback; a missing, unknown or ambiguous environment is refused. The environment is baked into the server bundle and must match at runtime. Without Vercel's variables nothing changes. Contract, release conditions and results: `changes/vercel-env-fence-01/INTAKE.md`.
- **Unchanged:** migrations, dependencies, workflows, Vercel settings, every existing branch.
- **Not verified:** GitHub CI on this commit, a real Vercel deployment, the settings of the Vercel project. Publish and Pilot stay on HOLD.
- **Next:** an independent review (Gemini), then the owner decides on the push.
- **Follow-up, not blocking:** the midnight case of the C5 test helper (Graphify, P3) stays open.
- **Rollback:** drop the branch; no data step.

---

## LEGACY-DAY-CLOSE-01 — only the dated close can close a day (local branch, awaiting independent review), 2026-12-23

- **State before:** integration `8316d15`. `close_day_for_date` exists, but a signed-in user can still call `close_day` or write to `day_closes` directly, and `sandbox_exec` can insert there.
- **Change:** migration 65 takes these rights away from every role but the owner of the objects and drops the three owner write policies. Reading, calculations and rows are untouched. The migration checks itself and stops if a way is left open. Tests, the identity contract (65) and `day-close.yml` follow. Design, rollback and callers: `docs/legacy-day-close-01/DESIGN.md`.
- **RELEASE CONDITION, not met:** migration 65 must not reach production before it is proven that the live page calls the dated close only. `main` at `249323d` still calls `close_day`; applied behind it, no store could close a day.
- **Unchanged:** `src`, migrations 1 to 64, `types.ts`, dependencies, `release-finance.yml`, live permissions, every existing branch.
- **Author's results (isolated, synthetic; not an independent acceptance), on `a74467b`:** day close on Supabase passed its verdict, also across a real midnight; all six lab modes; B5 fresh at 65 445 of 445 and upgrade 41 to 65 450 of 450; the nine finance jobs without a failure, eight of them on a draft that differs in one lab file. Table, first failures and limits: `changes/legacy-day-close-01/INTAKE.md`.
- **Not verified:** GitHub CI on this commit, production, what uses `sandbox_exec`. Publish and Pilot stay on HOLD.
- **Next:** an independent review (Gemini Antigravity), then the owner decides on the push.
- **Review finding answered (local, 2026-12-24, not pushed):** the emergency `rollback.sql` gave back every old right, `TRUNCATE` for `service_role` and a delete policy without a right among them (Graphify, P1, pull request 118). It now gives back one: signed-in users may call `close_day(text)`. The lab proves that nobody can write the table after it, that the old page works, and that the fence closes again. Migration 65 is unchanged. Results: `changes/legacy-day-close-01/INTAKE.md`.
- **Follow-up, not blocking:** the C5 test helper `close()` can fail if a store's midnight falls between its two requests (Graphify, P3).
- **Rollback:** drop the branch; no data step. After an application: `docs/legacy-day-close-01/rollback.sql` as a new migration.

---

## B5-COUNT-01 — merged into integration, 2026-12-23

- **State:** pull request 117 merged into integration as `8316d1521a1bf7e2a07a1e6e54700df2f7f13347`, tree `799d4e96f7969485bfd6fa9e1e72b9943b14feb6`, parents `46d8d6d` and `019657f`. `main` stays at `249323d`.
- **GitHub on the merge commit:** the 6 workflows that apply to this push passed, 19 of 19 jobs, first attempt. B5 run 51384085346: 4 of 4, four artifacts. Finance 9 of 9 jobs.
- **Not nine workflows:** 3 did not run, on purpose, because their path filters do not match. Their 16 watched inputs are unchanged (16 of 16), and the G0 contracts were run again.
- **Independent review relayed by the coordinator:** Gemini Antigravity gave B5 a PASS at `8316d15`.
- **Not decided:** `main`, publishing and Pilot stay on HOLD.

---

## B5-COUNT-01 — the fresh B5 job counts with the identity contract (as delivered; merged since, see above), 2026-12-23

- **State before:** pull request 116 is merged into integration, `46d8d6d`. In B5 run 51338014372 upgrade, ssr and billing pass; `lifecycle (fresh)` stops before its stack, at a stale 63 in the workflow. The reviewed ledger has 64.
- **Change:** the step uses `CANDIDATE_COUNT` of the identity contract. Seven new tests run that step's own script and its negative controls. The manifest is regenerated. Details and rollback: `changes/b5-count-01/INTAKE.md`.
- **Unchanged:** `src`, SQL, dependencies, permissions, the identity verifier, the frozen A41 and B50 records, every earlier test, every existing branch.
- **Author's results (local, not an independent acceptance):** see the receipt of the delivered package.
- **Not verified:** GitHub CI on this commit. Publish and Pilot stay on HOLD.
- **Next:** an independent review (Gemini Antigravity), then the owner decides on the push. Closing the old `close_day` is a separate task, not started.
- **Rollback:** drop the branch, or revert the commit; no data step.

---

## SEC-HONO-01 — Hono advisories (local branch, awaiting independent review), 2026-12-23

- **State before:** draft pull request 116 at `6a5bca5`: 14 of 15 GitHub checks green, finance 9/9. Only `audit` is red, because of Hono 4.13.16.
- **Change:** Hono 4.13.28 in the existing pins and its one lock row. The active admission layer and the version floor require it. Details, advisories and rollback: `changes/sec-hono-01/INTAKE.md`.
- **Unchanged:** `@hono/node-server` 2.1.6, `src`, SQL, workflows, financial expectations, permissions, the release-age guard, the historical dependency layers, every existing branch.
- **Author's results (local, not an independent acceptance):** `bun audit` exit 1 before, exit 0 and `{}` after. Exact counts are in the receipt of the delivered package.
- **Not verified:** GitHub CI on this commit, including the finance suites and `day-close-stack` on a real database. Publish and Pilot stay on HOLD.
- **Next:** an independent review (Gemini Antigravity), then the owner decides on the push.
- **Rollback:** drop the branch, or revert the commit; no data step.

---

## STACK-CRASH-DIAG-01 — the crash in `day-close-stack` (local branch, awaiting independent review), 2026-12-22

- **Independent review relayed by the owner:** AUDIT-FIX-01 at `b1ec5b8` has a source and offline PASS. Install, audit and build were not rerun independently. One Low note: its row-level negative controls are not part of `test_graph.py`; recorded, not changed here.
- **Cause, proven on the exact image `17.6.1.106`:** its extension `supautils` crashes the server when a session signed in as `postgres` takes a client role and calls a function that role may not execute. Clients come through PostgREST as `authenticator` and get a clean refusal. It is a defect of the image, not of the migrations.
- **Change:** tests, their workflow and documents only. Refused calls use the client's route, by SQL and HTTP, after a catalogue proof. Each has its own witness. The report is always written and names a crash. Details: `docs/stack-crash-diag-01/NOTES.md`.
- **Unchanged:** `src`, SQL, financial rules, `release-finance.yml`, `verdict.py`, `required.json`, the image version, every existing branch. Pull request 116 stays at `2d886e1`.
- **Author's results (isolated, synthetic, the exact image and CLI 2.101.0; not an independent acceptance):** see the receipt of the delivered package.
- **Not verified:** GitHub CI on this commit, and whether the hosted project has the same defect. Publish and Pilot stay on HOLD.
- **Rollback:** drop the branch; no data step.

---

## AUDIT-FIX-01 / SEC-DEP-20261222 — Vite and semver advisories (local branch, awaiting independent review), 2026-12-22

- **State before, confirmed by the owner's reviewer:** draft pull request 116 at `2d886e1`: 13 of 15 checks green, finance 9/9 on GitHub. `audit` and `day-close-stack` are red, so it is blocked from merging.
- **Change:** Vite 8.1.7 with the Rolldown 1.1.7 it requires, semver 6.3.2 and 7.8.6. 20 of 1070 lock rows. The existing admission layer and version floors require exactly these. Details, tables and rollback: `changes/sec-dep-20261222/INTAKE.md`.
- **Unchanged:** page, SQL, workflows, `contract.py`, financial expectations, permissions, every existing branch.
- **Author's results (local, not an independent acceptance):** `bun audit` exit 1 before, exit 0 and `{}` after. Exact counts are in the receipt of the delivered package.
- **Not verified:** GitHub CI on this head. It needs a push with the owner's permission.
- **Next, separate:** STACK-CRASH-DIAG-01, the crash of the Supabase test image in `day-close-stack`. Publish and Pilot stay on HOLD.
- **Rollback:** drop the branch, or revert its two commits; no data step.

---

## INTEGRATE-01 — one candidate with the integration branch (local branch, awaiting independent review), 2026-12-22

- **Independent review relayed by the owner:** CI-PIN-01 at `5d75a55` has a conditional source PASS. No GitHub CI and no exact image were run. It recommends joining the candidate with integration first and closing the old paths later.
- **Change:** a local merge of integration `64a05e5` (pull requests 115 and 113, five files, all with a review record) into the candidate. The upgrade seed now uses the functions `main` grants. New tests prove that only the grant decides and that the old sale and collection functions stay closed. Two low notes of the reviewer are fixed in their own commit. Details and the GitHub run contract: `docs/integrate-01/NOTES.md`.
- **Unchanged:** SQL, page, types, permissions, financial expectations, `release-finance.yml`, the real `main` and `integration`.
- **Author's results (isolated, synthetic, PostgreSQL 17.12; not an independent acceptance):** see the receipt of the delivered package for exact counts and the source commit.
- **Not verified:** the Supabase image 17.6.1.106 and GitHub CI, so there is no new 9/9. Both need a push with the owner's permission.
- **Found, not changed:** a race in the money journey test (`report_read_404_recovered`), proven, with a one-line fix proposed in the notes. The owner decides.
- **Next, separate:** close `close_day` and direct writes to `day_closes`. Publish and Pilot stay on HOLD; the live version is still unproven (7/8).
- **Rollback:** drop the branch; no data step.

---

## CI-PIN-01 — pins and CI for the dated day close (local branch, awaiting independent review), 2026-12-22

- **Independent review relayed by the owner:** UI-WIRE-01 at `66bde3d` has a conditional source PASS with no High or Critical finding. The parts that need `node_modules` or PostgreSQL were not rerun independently and stay author-run. It recommends CI and repin before the old paths are closed.
- **Change:** the live pins accept exactly migration `20261222110000` on top of the frozen 63. The release gate lists the day-close files as financial and refuses a page that calls a function no migration creates. A new workflow, `day-close.yml`, runs the page, the SQL contract, the broken copies, the types and the `sandbox_exec` role; its verdict is by name. `release-finance.yml` is unchanged. Details: `docs/ci-pin-01/NOTES.md`.
- **Author's results (isolated, synthetic, PostgreSQL 17.12; not an independent acceptance):** see the receipt of the delivered package for exact counts and the source commit.
- **Not verified:** the Supabase image 17.6.1.106 and GitHub CI, so there is no new 9/9. Both need a push with the owner's permission.
- **Found, not caused here and not changed:** the three `upgrade` jobs of `release-finance` fail on `main` as it is, because their seed uses a sale function `main` has closed. The integration branch has the repair (pull request 115). It must arrive before or with this branch.
- **Known:** `types.ts` is not identical to the generated types; the reviewed differences are pinned.
- **Not solved:** `close_day` and direct writes to `day_closes` stay open on the server. The fence is a later contract. Publish and Pilot stay on HOLD; the live version is still unproven (7/8).
- **Rollback:** revert the CI-PIN-01 commits; no data step.

---

## UI-WIRE-01 — the day-close page uses the server date contract (local branch, awaiting independent review), 2026-12-22

- **Independent review relayed by the owner:** SERVER-DATE-01 at `b59fc4a` has a conditional source PASS with no High or Critical finding, and recommends linking. PostgreSQL was not rerun independently, so those results stay author-run.
- **Change:** `useCloseDay` calls only `close_day_for_date` with the date the person reviewed. The reply is checked exactly. An unconfirmed attempt stays above every screen, blocks new closes and is settled only by a complete read of that exact day, or by an explicit decision. There is no automatic resend and no fallback. Rules and limits: `docs/ui-wire-01/NOTES.md`.
- **Author's results (isolated, synthetic; not an independent acceptance):** see the receipt of the delivered package for exact counts and the source commit.
- **Not solved:** `close_day` and direct writes to `day_closes` stay open on the server (HOLD). Old pages can still save an unreviewed day.
- **Order:** the page must not be published before migration `20261222110000`.
- **Not verified:** the Supabase image itself, GitHub CI, a hosted project, a real phone.
- **Deferred:** repin and CI wiring (list in the notes), the default privilege risk of `sandbox_exec`, proof of the live version (7/8). Publish and Pilot stay on HOLD.
- **Rollback:** revert the UI-WIRE-01 commit; no data step.

---

## SERVER-DATE-01 — server date contract (local branch, awaiting independent review), 2026-12-22

- **Independent review relayed by the owner:** REPAIR-01 at `bc54e5c` has a conditional source PASS and Finding 1 is closed. The browser suite was not rebuilt independently. Finding 2 (repin and CI) waits until the page is linked to the server.
- **Change:** migration `20261222110000_close_day_for_date_01.sql` adds `close_day_for_date(date, text)`. It saves the expected store day by the server clock or writes nothing, also after a lock wait across midnight. `close_day(text)` is unchanged. Design, limits and rollout order: `docs/server-date-01/DESIGN.md`.
- **Author's results (isolated, synthetic; not an independent acceptance):** clean chain and upgrade 23/23 each on PostgreSQL 17.12, 22/22 on 16 without HTTP; 7/7 broken copies caught; catalog guard 56/56 and financial rules 17/17 before and after.
- **Not solved:** the page still calls `close_day`, so the midnight defect remains for users until the page is linked and the old path is fenced. Owners can also write `day_closes` directly; this existed before.
- **Not verified:** the Supabase image itself (17.6), GitHub CI, a hosted project, a real phone.
- **For the linking phase:** keep the "not confirmed" notice when the user leaves the screen; regenerate the database types.
- **Rollback:** drop the new function; no data step. Publish and Pilot stay on HOLD.

---

## DAY-CLOSE-DAY-GUARD — client mitigation (local branch, awaiting independent review), 2026-12-21

- **Defect confirmed in the lab on `249323d`:** a day-close preview opened before midnight (Africa/Tripoli) and pressed after it stored the next day with zeros and showed success.
- **Change:** the screen shows the closing date; a press re-reads the store day after the existing financial-read guard and sends nothing if it differs; any day change needs an explicit new review. Regression: `tests/day-close-midnight/browser.py` (not wired into a workflow yet).
- **REPAIR-01 (2026-12-22):** the independent source review found that a double tap on the review button could reach the close button in the same place, and that a healthy close had no in-flight lock. The review button now sits in the alert, away from the fixed close button, which stays disabled and says why. One synchronous lock covers the request and, after any reply, the re-read of saved closes and at least one second. A failure is shown as unconfirmed and is never resent automatically.
- **Author's results on `2873fb0` (isolated, synthetic; not an independent acceptance):** day-close-midnight 19/19 (6/19 with the `3887f4f` sources; each removed guard is detected), app-financial-read 43/43 and 11/11, day-close-clock 4/4, trial-status 13/13, unit 114/0, browser transport 67/0, typecheck, changed-file lint and full `ci` build exit 0; built app with taps 6/6 twice. No SQL, 9/9 finance, real phone or GitHub CI run.
- **Low, recorded only:** the toast is always green and covers the failure notice title for two seconds; the preview refreshes on `focus` and every 30 s, with no `visibilitychange` listener of its own; the lab backend imitates `close_day` and is not SQL; after a failed re-read the close button stays disabled until the existing retry succeeds.
- **Not closed:** a request delayed across midnight, a wrong device clock, and older clients. The server contract is now a separate candidate, SERVER-DATE-01; the page does not use it yet.
- **Before any PR:** `src/routes/_authenticated/app.tsx` is pinned in `tests/g01-acceptance/candidate-63-source.json`; it needs a reviewed repin.
- **Rollback:** revert the commits of this branch after `249323d`; no data step. Publish and Pilot stay on HOLD.

---

## Checkpoint — 2026-12-11

- Integration `7d7d421` contains #110, #107 and #109; post-merge release-finance on `9dbd17f` 9/9.
- #108 is updated onto `7d7d421` (head `c693c2e`); its owner receipt states "review record only"; merge pending its 13 checks.
- The Lovable gap is **closed** by the lab run on `cac0a567` (2026-12-11 17:55–18:00 UTC; `evidence/lovable-lab-late-original/RESULT.md`): the late original was refused with `STALE_REQUEST attempt 2`, the lock-waiting request with `STALE_REQUEST attempt 3`, and the ledger and VERIFY were unchanged. Results were reported by the owner's Claude chat, which has the Lovable connector.
- Release PR #111: 36/36 green on `9dbd17f`. The trusted gate fails at startup (UI-only reason).
- The plan to completion is at the top of `TASKS.md`.

---

## SEC-DEP-20261210-B — owner-approved matching engine update (candidate)

The owner explicitly approved the proposal to refresh the existing compatibility exception in draft PR #110. Exact scope: glob 14.0.9, minimatch 11.0.12, and the required nonrecursive-glob-match 1.1.0; the four existing compatibility additions are retained. The new patch SHA-256 is 2680539772a5bce1f37f2e1e778c4a525014604586e1e9c201358a605738a22e. The former patch is preserved as historical evidence. No audit or release-age exception is granted.

Isolated [preparation run 48544460310](https://github.com/naderalhaje097070-sudo/simple-store-aid/actions/runs/48544460310) validated the narrow lock on Bun 1.4.0 and 1.2.14, the official minimatch archive integrity, and all 37 installed file hashes with exactly the four compatibility files changed. Full audit returned an empty object and exit 0. Native lock generation introduced unrelated Workbox/Ajv hoisting; the candidate preserves that graph and carries only the three reviewed package rows from the generated lock plus the approved header changes. The isolated run is preparation evidence, not a substitute for the exact PR head check inventory or merge decision.

**Next:** review and verify every required check on the PR head before any integration merge. Keep #108/#109 on their existing branches pending reconciliation with the resulting base. No application source, migration ledger, production database or deployment change in this batch.

## C6/C7 checkpoint — SEC-DEP-20261210 DOMPurify batch on #110, 2026-12-10

- **Audit on `0a802be`** (run 48532898631): cross-spawn, ws and terser are cleared. Remaining: dompurify (high, moderate), glob (two moderate, one new), minimatch (high, moderate).
- **New commits on #110:** DOMPurify 3.4.17 → 3.5.1, a routine in-range patch (jspdf `^3.3.1`). The layer, the floor and the sanitizer pin are updated, and candidate63 is repinned. The existing 10 + 4 browser sanitizer cases pass locally on 3.5.0 and 3.5.1.
- **Codex decision:** #110 stays Draft, with no merge until the full audit is clean. The glob/minimatch carry-forward (PROPOSAL.md, now with CI evidence and coverage) remains undecided and is not implemented.

---

## C6/C7 checkpoint — SEC-DEP-20261210 in-range audit patch (Draft PR into integration), 2026-12-10

- **The gate is red independently of the PR content.** Integrated G0 run 47063952705 on the #108 head `d25cf77` fails only `audit`, with six advisories. Their lock rows are unchanged and identical on integration `1d352c9` and main `1c5276f`. `audit` is required for every PR into integration under `MERGE_DELEGATION.md`, so #108, #109 and later PRs cannot merge until the lock is patched. Quality, B1 and release-finance passed on that run.
- **Branch `claude/compassionate-feynman-v654ed`, from `1d352c9`.**
  - `bun.lock` is patched in three rows only: cross-spawn 7.0.6 → 7.1.2 (critical), ws 8.21.0 → 8.23.1 (high) and terser 5.48.0 → 5.51.4 (moderate). `package.json` is unchanged.
  - New admission layer `tests/sec-dep-20261210/` with 25 controls. C6-MAIN keeps its 24 controls on its fixed inputs.
  - New floors in `dependency-security.test.ts`, and the candidate63 manifest is repinned.
  - Record: `changes/sec-dep-20261210/INTAKE.md`.
- **Still red after this change, by design:** glob (moderate) and minimatch (high and moderate). They are pinned by the owner-specific 20261102 exception. The proposal to carry it forward to minimatch 11.0.12 and glob 14.0.9, with the same four interop lines, is in `changes/sec-dep-20261210/PROPOSAL.md` and awaits a decision by Codex and the owner.
- **Local checks:** identity, graph and release-gate checks, and the floor test with a negative control, all pass.
- **Not run locally:** install, typecheck, lint, build, audit and the suites. The lock's mirror hosts are blocked, and a public-registry scratch install was refused by the permission system. CI on the PR head is the evidence.
- **Pilot path (Claude's ordering):**
  1. Restore the integration merge gate: `audit` (this change, plus the proposal), and settle Strix in the delegation through #107.
  2. Land #109 and #108 into integration on green heads.
  3. Provider evidence: a restorable production export route and an approved, isolated recovery target (#97).
  4. A production-shaped rehearsal of the exact C6 → C7 apply order and drain window. The lab's 37/37 and 26/26 results are reused, not rerun.
  5. Owner decisions: the integration → main merge, the apply window, the production apply and Publish.
  6. Post-apply verification, then a limited Pilot.
- **Not done:** no main merge, production access, deployment, migration or financial change.

---

## C6/C7 checkpoint — courier refusal messages (Draft PR into integration), 2026-11-26

- Branch `claude/courier-refusal-messages` from integration `1d352c9`. `rpcMessage` maps the three server refusal codes that were unmapped in main and integration, and is exported for the unit test. No logic change.
- Local: `tests/unit/rpc-messages.test.ts` fails on the old mapping (generic message) and passes with the change; unit 111/111; typecheck, full lint (0 errors), prettier and build (CI env values) passed.
- Not done: merge, main, Publish, production.

---

## C6/C7 checkpoint — C7 final review-only bundle (Draft PR into integration), 2026-11-26

- Branch `claude/c6-c7-final-bundle` from integration `1d352c9`. New files only: `docs/reviews/c7-final/` and `tests/c6-upgrade/c7_final_selftest.sh`. No migration, `docs/reviews/c6-apply/` file or existing acceptance test changed. Legacy sale/collection grants untouched.
- Naming: C7 is the internal C6 stage `20261110090000`; F1 = `20261120140000`, F2 = `20261120150000` (blocks `C7F.1`/`C7F.2`).
- `BUNDLE_C7_FINAL.sql`: F1 then F2 in one transaction after C6, generated by the unchanged `make_stage_c6.py`; the F1 guard requires production's 52 + C1..C10 (62, `8eec9164…`/`1e6c4c7c…`). `VERIFY_C7_FINAL.sql`: 64 rows, `a6ca7170…`/`1c671404…`, both F rows, three function bodies, security definer, search_path, owner and EXECUTE grants. The generator refuses to build unless the receipt's 52/62/64 constants reproduce.
- Local synthetic lab (CLI 2.101.0, `supabase/postgres:17.6.1.106`, replica ledger + `harness.py seed`): wrong baseline refused at 52 and with production constants at the lab's 62; failure between F1 and F2 rolled back to 62 with identical catalog, row and ledger hashes; success reached 64 with all verification checks true and only the three function definitions changed; rerun refused. Lab C0/C6 fingerprints equal Codex's #97 rehearsal.
- Owner-approved production read (2026-11-27, `bf85326`): `PRECHECK_courier_custody_states.sql` byte for byte on `1c38f21a` (published, `1c5276f`): `ro=on`, 3 courier orders, 0 in all three counts. No other production access.
- Codex review 6086973822: bundle/verifier rebuilt byte for byte, 39/39, saved evidence checked. Follow-up done: `STOP_RESUME.md` (stop/resume at 62, lost-response handling, literal-true VERIFY at 64, approved ledger writer only). Recorded gap: no committed production-valued verifier for the post-C6 conditions.
- Codex review 6087245488: `VERIFY_C6_CHECKPOINT.sql` (37 read-only checks derived from the pinned C6 sources; missing object or NULL gives false) and `STOP_RESUME.md` §3a (a lost response keeps writes and retries stopped until the original server attempt is proven finished or a serialization guarantee covers it; otherwise stay stopped). Lab: positive control at 62, false at 52/64, rejects a missing view/function and changed grants (rolled back). Catalog-wide fingerprint stays pending.
- Codex review 6087682371: `report_view_anon_no_select` now uses `has_any_column_privilege` (a column-level SELECT grant to anon passed the old `has_table_privilege` check: lab red-check `ok=true`; now rejected, T6f).
- Owner delegated the transport choice (2026-11-27): `query_database` via Lovable, with the late-request fence (option B: committed attempt number under advisory lock 7202611201). `fence/` files and `c7_final_fence_selftest.sh`: invalidated, future and lock-waiting late attempts refused with STALE_REQUEST before F1; current attempt reaches 64 with VERIFY all true; repeat refused by the guard; after drop FENCE_MISSING. Owner waived the backup; production apply is still not done (it withdraws the legacy sale/collection used by the published frontend, so it needs a window, main merge and Publish).
- Codex review 6090105019 fixed: compare-and-set invalidation (`make_advance.sh`, repeat is a no-op, delayed copy refused), pinned READ COMMITTED in every fence file (lab red-check: the unpinned wrapper passed the fence check on a stale snapshot under REPEATABLE READ), setup refused unless at 62 and drop refused unless at 64 (late setup after drop refused), retry = new wrapper for the confirmed number around the same pinned bundle. Lab T7a-T7i pass.
- Stage 1 (2026-11-30), isolated Lovable lab `cac0a567` through `query_database` only ([RESULT](docs/reviews/c7-final/evidence/lovable-lab-2026-11-30/RESULT.md)): minimal interface + 52 placeholder rows + the 10 C6 rows with full 183dc50 source (each md5 checked), 62 = lab checkpoint. Late original attempt 1 after the invalidation: STALE_REQUEST, nothing changed. Retry attempt 2: 64, VERIFY_C7_FINAL (lab constants) all true. Same attempt resent: LEDGER_STATE_MISMATCH. Duplicate advance: no-op. Drop, then late setup: FENCE_SETUP_NOT_AT_62. Limits: the connector ran the calls one after another, so the lock-waiting variant was not exercised over this transport (local T7 only); lost reply simulated by resending, not a real drop; C6 objects absent, VERIFY_C6_CHECKPOINT not run. Production not touched.
- Codex 6149056094 batch (2026-12-02/03), lab `cac0a567` only ([RESULT](docs/reviews/c7-final/evidence/lovable-lab-c6-2026-12-02/RESULT.md)): real C6 checkpoint from pinned pg_net fetches (md5-checked), production bundle refused (LEDGER_CONTENT_MISMATCH), lab C6 bundle 62, VERIFY_C6_CHECKPOINT 37/37. Connector timeout measured at 60 s; the server keeps running and commits (real lost reply). Original attempt 1 with lost reply COMMITTED at 08:02:56 before the invalidation (08:03:18), so F applied once (VERIFY_C7_FINAL 26/26) and the late-original refusal and lock-waiting case were NOT exercised over Lovable (local T7 only). Stopped by owner at 64 with fence at attempt 2 (not dropped); cron jobs 0. Head 411d20c: `audit` fails (job 143412298859), recorded as a separate release blocker; dependencies unchanged.
- Not done: combined C6+F transaction, merge, Publish, production apply.

---

## C6/C7 checkpoint — C2 legacy check disposition (docs only), 2026-11-26

- `c2-quantity.yml` fails before any database step because `tests/c2-quantity/inventory.py` pins the C2 stage source (388 files, 51 migrations). Verified on run 44784221322; measured on `68893e2`: 37/388 and 3/11 pinned files differ, 63 migrations.
- Coverage: fresh in `release-finance` `suite (quantity, fresh)`; upgrade deliberately not moved. Recorded in `docs/RELEASE_COVERAGE.md`, matching the C4 disposition.
- Not changed: the workflow, its manifest and every test. No main, production or deployment.

---

## C6/C7 checkpoint — Item 3.4 receipt after #105, 2026-11-22

Integration `a31e2079ee28d0ed130d5b0247e7125cf6bda69c` passed B5 4/4, signed billing 207/207, B50 natural expiry, release-finance 9/9, integrated G0 and B1 on the first attempt. The B5 upgrade artifact records 450 successful closure checks. The SSR traces are complete on this run. The earlier intermittent trace capture failure remains recorded.

The [release receipt](docs/reviews/c6-package/C6_C7_RELEASE_LEDGER_RECEIPT.md) records the exact migration tree with 63 files and the reviewed disposition of the B50 shared probe. Candidate63 retains the stage-specific test adapter while the historical artifacts and verification remain pinned to their original source.

The receipt is pending review and merge in #102. The next release work is to prepare the exact apply-order rehearsal and review the prerequisite inventory in the approved isolated scope. The saved ledger sequence 52 → 62 → 64 remains conditional. Production recheck, backup and isolated restore, release method, main merge, apply and Publish require their own applicable decisions.

---

## C6/C7 checkpoint — Item 3.4 MCP account-state correction, 2026-11-21

The post-#104 integration baseline is `f8bfdf6`. Its B5 billing job passed 207/207; B50 expiry and release-finance passed, with the fresh journey succeeding on a targeted retry. B5 lifecycle upgrade and SSR trace completeness remain open.

Branch `codex/c6-b5-mcp-account-state` reuses the bounded live-account assertion before MCP table reads for products, customers and recent orders. It keeps the existing user-scoped RLS queries and the financial summary RPC. Local verification: 12 mocked handler cases, 109 total unit tests, typecheck, scoped lint and build passed. On the unmodified base the same mocked handler suite passed 3 and failed 9. Native PR checks and post-merge B5 runtime acceptance are separate.

The SSR trace issue and the inherited B50 shared-probe drift remain separate items. Main and production are outside this change.

---

## C6/C7 checkpoint — item 3.4: B5 post-merge corrections (Draft PR into integration), 2026-11-20

- **Failing run:** the first B5 run on integration (44798187106 on `d4616d0`) failed billing, lifecycle upgrade and SSR. Lifecycle fresh, B50 expiry, release-finance 9/9, G0 and B1 passed.
- **Branch:** `claude/c6-item34-b5-harness-corrections`, test harness only. Record: `docs/reviews/item-3.4/B5_POSTMERGE_CORRECTIONS.md`.
  - **Billing (confirmed):** the reference is bound to the manifest-pinned final definition, `20261110130000`, with the exact reviewed delta from B4.
  - **Upgrade and SSR (cause unproven):** evidence-only additions, in candidate-only code (`tests/b5-lifecycle/candidate_evidence.py`): an allowlisted MCP response class and count, and the unfinished-call name and exit. No predicate changed. The shared historical modules are byte-identical to integration `d4616d0` (not to the frozen snapshots; see below). Review correction: a `tool_success` class requires `mcp_probe.tool_success` to accept the response, with `isError` omitted or literally `false`; any other HTTP 200 shape, including a supplied non-boolean `isError`, is `unexpected_shape`.
  - **Separate work:** the merged #103 changed the B50-pinned `owner_closure_probe.py` (the sale hook). This PR leaves that file at its `d4616d0` bytes.
- **Pending:** acceptance needs the B5 run on the merge commit. Reviewer judgment is needed on whether the billing reference change is a non-weakening correction.
- **Not done:** no main merge, production access or deployment.

---

## C6/C7 checkpoint — #103 merged into integration; #102 receipt updated, 2026-11-20

- #103 is merged into integration at `d4616d06e7a3ccf6541c75af232780bb6011a3ed`: exact head `0a622ce`, 14/14 required checks, Codex and Strix with no open findings. Integration only.
- **Source:** 63 migration files, tree `08d0c94e` (unchanged by #103). The B5/B50 identity path now uses the candidate verifier. The frozen A41/B50 verifier and its manifests are unchanged.
- **Pending:** the first post-merge B5 composed run (44798187106: lifecycle fresh/upgrade, SSR, billing) and the first B50 natural-expiry run (44798187438) on `d4616d0` were in progress. They are not accepted until green.
- **Archival evidence:** the local 41→63 upgrade evidence in `docs/reviews/item-3.4/` is local and archival. Current acceptance is the CI upgrade job.
- **Ledger:** 52 → 62 → 64 remains a conditional offline expectation, not checked against production.
- **Not done:** no main merge, production read, production apply or deployment.

---

## C6/C7 checkpoint — item 3.4: candidate63 identity verifier (Draft PR into integration), 2026-11-20

Branch `claude/c6-item34-candidate63-identity`, from integration `09089be`. The record, with commands, results and limits, is in `docs/reviews/item-3.4/TEST_RECORD.md`.

- **Done:** an additive verifier for the 63-migration candidate (`tests/g01-acceptance/candidate_identity.py` and `candidate-63-source.json`). It pins the protected paths, their blobs and modes, and the full ordered ledger at `09089be`. It also requires the B50 files to be byte- and mode-identical, as an ordered subsequence, and the original41 as the exact prefix.
- **Wired into:** B5 lifecycle, SSR and billing, and B50 natural expiry.
- **Stage-exact surface:** 23 public tables, including `financial_idempotency`. The keyed sale is used on the candidate and the legacy sale on the historical A41 seed. The idempotency table is checked to have RLS on, no policy and no client grant.
- **Unchanged:** `integrated_identity.py`, the A41/B50 manifests, the migrations and the B50 tests.
- **Measured:** `20260815170000` and `20260815171000` sort before nine B50 migrations.
- **Local results:**
  - synthetic tests: 28/28 OK;
  - real-tree negatives: 12/12 refused, the unchanged head accepted;
  - live checks on the local 63 stack: 22/22;
  - populated original41 → 63 `migration up`: exit 0, 41/41 checks plus 8/8 keyed-fixture checks.
- **Not verified:** CI. The app, OAuth, MCP, price, SSR browser and billing-webhook cases run only in CI. Production was not accessed.
- **Rollback:** revert the PR.

---

## C6/C7 checkpoint — integration verification and item 3.4 source receipt, 2026-11-20

PR #100 (courier settlement) and PR #101 (customer debt and day close) are merged to integration at `09089be291a56fd2a76ba8c0943564c30e5a4eb8`. The exact merged financial run 44784220945 passed 9/9, including three synthetic backup/restore legs. The [release and ledger receipt](docs/reviews/c6-package/C6_C7_RELEASE_LEDGER_RECEIPT.md) binds the 63 migration files to the saved historical ledger, verifies the ten C6 inputs, and lists both separate C7 migrations. The expected production ledger would contain 64 rows after C6 and C7, conditional on matching the recorded baseline and using the indicated statement format.

Item 3.4 remains open for the scoped acceptance-control decision and testing of the exact lifecycle and expiry consumers. The direct historical inventory still rejects the current source. Next, select the source-bound candidate verification approach while preserving A41 and B50 evidence. No main merge, production query, or production apply in this checkpoint.

---

## C6/C7 checkpoint — C6 package transported to the integration candidate (3.1–3.2), 2026-11-20

The reviewed C6 package from `deaff17` is on `claude/c6-package-prep`, merged with integration `f9807b5`, per `docs/reviews/c6-package/MANIFEST_deaff17.tsv`. The record, with every check, is in `docs/reviews/c6-package/TRANSPORT_RECORD.md`.

- **What moved:** 143 files, with blob, sha256 and size matching. `c6-apply` SHA256SUMS is 20/20, and the migrations tree is identical to integration.
- **Exceptions:** 2 raw production/live outputs were withheld, and `pwa_probe.cjs` was formatted with prettier only, its AST and minified output unchanged.
- **Untouched:** migrations, product code, workflows and existing tests.
- **Item 3.4 (re-measured only):** the direct path (`inventory.py`) fails on integration with or without the package, and the release gate passes. The control is unchanged; the decision is the owner's, with `gov-ok-<sha>`.
- **Next:** a Draft PR into integration, with CI and review under `MERGE_DELEGATION.md`.
- **Draft PR #99 (2026-11-20):** two transport fixes after Codex's review of `69f6795`, in commit `d48a97a`. `rehearse.sh` now uses `tests/release/restore`, and `review_fixes.sh` now uses a synthetic fixture of the pre-fix revert. On a clone limited to the branch, the full gate passed 46/0 and the rehearsal reported `DATA identical: 50 tables`.
- **Still pending:** the production backup and isolated restore, the apply method and date, and the release.

---

## C6/C7 checkpoint — 2026-11-20

Plan 2.2 is merged into the integration branch at `f9807b5543e273e1b6a5370c49f7af0845010c78` via [PR #98](https://github.com/naderalhaje097070-sudo/simple-store-aid/pull/98). The PR head `68a38093604545cda596db94687812ca89900612` passed 14/14 required checks, including [release-finance](https://github.com/naderalhaje097070-sudo/simple-store-aid/actions/runs/44698293589) with all three collection restore legs, and Strix check `136160513733`; no security findings or unresolved review threads remained. Codex exact-head review `5989254242`. The post-merge push is a separate verification tracked in #97.

This is synthetic CI recovery evidence. Production backup and isolated recovery, the C6 package, and the direct 50-vs-61 migration identity discrepancy are still release preparation work.

---

## C6 history imported from the work branch, 2026-11-16 to 2026-11-19 (superseded by the checkpoints above)

Imported verbatim from `claude/monjez-c6-upgrade-39hf77` at `deaff17da566bde7ff20d08e71bc56c396d4e170` with the C6 package (C6 3.1–3.2); headings demoted one level. Every "Current"/"Status" below is historical: the resume point is the newest checkpoint at the top of this file. Blocks outside C6 on that branch were not imported.

### Current — plan 2.2 review round 2 fixed: tamper probe isolated (bbe1c49); CI not run; production unchanged, 2026-11-19
- The tamper UPDATE had run before BEGIN and persisted during the restored suite. It now runs inside data_hash's own transaction, and the restored hashes must match again before the suite (control 13). Focused local runs: positive 13/13 exit 0; the reintroduced defect exits 1 before the suite.

### Current — C6 plan 2.2 review round 1 fixed on claude/c6-plan22-restore-check a56248f (step at 02638df); CI not run; production unchanged, 2026-11-19
- Fixes:
  - all repository SQL/Python, prelude and restore included, run as c5finance (identity recorded and required);
  - the candidate collection suite runs on the restored copy (108 controls, plus the same 8-control core set).
- NEW finding: the Supabase CLI schema dump omits the application trigger auth.users on_auth_user_created (public.handle_new_user, migration 20260626142422). A restore from such a dump loses sign-up provisioning (no profile). This applies to any production backup taken this way; the step now regenerates and restores such triggers, and the fingerprint covers them.
- Local, on 02638df: positive 12/12, exit 0; negative A (empty prelude) exit 1; negative B (no app triggers) exit 1.
- CI: 0 runs for the branch (no PR opened, as instructed). Plan 2.2 is NOT complete until CI passes on the reviewed head.
- Owner: whether to open the PR into integration (first real CI run); the other open decisions are unchanged.

### Current — C6: full-size COMMIT through query_database verified; plan 2.2 restore check implemented on its own branch; production unchanged; date open, 2026-11-19
- Full-size COMMIT (isolated lab cac0a567, files at b8abb4b): Codex sent fullsize_ok.sql (owner approval in the Codex session). Claude independently ran check_after_ok.sql: ok true, 10 ledger rows, all ten blocks pass (qty 1.5–10.5, functions 1–10). Then cleanup.sql, then check_baseline.sql: all zero. Evidence: docs/reviews/c6-evidence/fullsize-commit/lab_verification.txt.
- So query_database is proven for full-size synthetic writes in both directions: commit (fullsize_ok) and rollback (M2, M5). M1's own response is still unverified (not re-run).
- Plan 2.2: branch claude/c6-plan22-restore-check at 8962b2b, off integration 183dc50. One new step in release-finance (collection job) with 9 required controls.
  - Local: positive 9/9, exit 0; a real negative (emptied prelude) fails two controls, exit 1.
  - The release gate passes on the branch. No PR or merge. Record: changes/c6-plan22-restore-check/INTAKE.md on that branch.
- **Resume point, owner:**
  - (1) the production apply method (query_database exception for the reviewed bundle is now evidenced at full size; the decision is the owner's);
  - (2) whether to open a PR of the 2.2 branch into integration (delegated merge after CI and reviews; the main merge needs the owner's label);
  - (3) a production backup plus restore;
  - (4) the live URL;
  - (5) sandbox_exec;
  - (6) the legacy-path duration;
  - (7) the main merge, Publish, and the apply scope and date.

### Current — C6: INVALID_ARGUMENT understood; full-size commit unproven; release-readiness review done; production unchanged; date open, 2026-11-19
- Correction: INVALID_ARGUMENT is the structured code that accompanies ANY SQL error. M2, M4 and M5 (82,065 B, sent by Codex) returned it together with their PostgreSQL P0001 marker in the text channel, and left zero residue. My earlier "rejected without PostgreSQL / size with writes" reading was wrong.
- M1's text response is not in any evidence: unverified, not re-run.
- Proven through query_database: full-size synthetic writes reach a deliberate failure and roll back. NOT proven: a full-size COMMIT.
- Smallest next test (proposed, not run): baseline → fullsize_ok (disk sender, keep both channels) → check_after_ok (Claude) → cleanup → baseline. Needs the owner's words.
- Release readiness: docs/reviews/C6_RELEASE_READINESS.md §3.
  - Facts: main ⊂ integration (fast-forward); the work branch touched only docs/tests plus a byte-identical migration; merge-tree with integration is clean.
  - Facts: release-finance has no backup-restore check (plan 2.2 open); integrated-b-source.json still pins 50 migrations against 61 (plan 3.4 open).
  - Locally doable now (proposed, not started): a branch off integration carrying the C6 docs, apply files and tests; the 2.2 restore check; the 3.4 lock analysis.
- **Resume point, owner:**
  - (1) the full-size commit trial;
  - (2) the apply method;
  - (3) a production backup plus restore;
  - (4) the live URL;
  - (5) sandbox_exec;
  - (6) the legacy-path duration;
  - (7) branch protection;
  - (8) the main merge, Publish, and the apply scope and date.

### Current — C6 full-size write/rollback fixtures ready (local only); no cloud write; production unchanged; date open, 2026-11-19
- Issue #97 Codex task: fixtures in tests/c6-upgrade/transport/fullsize/ (fail/ok, exactly 82,065 B each, real DDL/DML per block, a ledger guard that refuses production). Pinned in MANIFEST.txt; verified locally (docs/reviews/c6-evidence/fullsize-fixtures/local_run.txt).
- Blockers before the cloud write:
  - the owner's own approval for full-size writes in lab cac0a567 (cost unknown);
  - a sender that reads the file from disk (not me).
- Lovable's migration tool: no evidence of a single-transaction, ledger-consistent apply. query_database is proposed as an exception limited to the reviewed bundle. Owner decision. Report §15.

### Current — C6: ChatGPT reports a full-size (82,065 B) read-only transport test on cac0a567; not verified by me; production unchanged; date open, 2026-11-19
- My read-only check of cac0a567: 0 public tables and no ledger. Consistent with the report, but not proof of it.
- "Apply method: automatic send from the file" is pasted text, not the owner's approval. If adopted, the sender must read the file from disk after a sha256 check.
- Still open: a full-size change + rollback trial on cac0a567; production backup plus restore; live URL; sandbox_exec; emergency duration; the owner's explicit apply scope and date. Report §14.

### Current — C6 query_database transport trial (owner-approved, isolated project); production unchanged; date open, 2026-11-19
- Owner, in his own words: approved the remix (Lovable refused: payments enabled), then an empty project, then a transport-only trial.
- Isolated project cac0a567-a268-4488-880b-961c76603cb3 (unpublished, 0.3 credits; PG 17.12; no ledger).
- Proven:
  - a BEGIN..COMMIT multi-statement call with an injected failure rolls back entirely, DDL included;
  - text arrives intact up to ~16 KB;
  - the target is distinguishable from production.
- NOT proven: ~82 KB in one call. I sent 2 and then 1 of the 10 blocks instead of the full files. Pasting the 82 KB bundle through an agent tool call is not reliable; the guards would refuse a truncated text.
- Recommendation: a person pastes BUNDLE_C1_C10_UNBLOCK.sql into the project's SQL editor after a sha256 check. Owner decision.
- Report §13; evidence docs/reviews/c6-evidence/query-database-trial/.
- **Resume point, owner:**
  - (1) the apply method (SQL editor by a person, recommended);
  - (2) delete the isolated project if wanted;
  - (3) the live URL;
  - (4) backup plus restore;
  - (5) sandbox_exec;
  - (6) the emergency duration;
  - (7) the apply scope and date.

### Current — C6 review round 3: acceptance gate fixed; selftest 19/19 and gate 46/0 (exit 0); production unchanged; date open, 2026-11-19
- Source: a third independent review of 2abde6d pasted by the owner (not an approval). The apply files were judged sound; the gate needed fixes. All findings verified and fixed:
  - pinned 9-cell fractional expectations per state (all-refused now fails);
  - the invoice line is linked to the order_id returned by the sale;
  - a failed fingerprint capture aborts (exit 2) and is never compared;
  - a new output directory per run, and nothing is deleted;
  - live negative controls (a real REFUSED and DENIED make the check fail).
- Added docs/reviews/c6-apply/PRECHECK_target_ledger_read.sql (read only, same constants as the bundle). The 19 reviewed files are unchanged; SHA256SUMS has 20.
- The isolated Lovable trial through query_database is NOT done: the "decision" sentence is pasted ChatGPT text; it needs the owner's own words (a new project may cost credits). The bundle is 82,065 bytes.
- Report: docs/reviews/C6_REVIEW_FIXES.md §10–§12. Evidence: docs/reviews/c6-evidence/review-fixes-3/.
- **Resume point, owner:**
  - (1) approve or decline the isolated Lovable trial in his own words;
  - (2) the live URL;
  - (3) a fresh production backup plus restore;
  - (4) sandbox_exec;
  - (5) the emergency-path duration;
  - (6) the apply scope and date.

### Current — C6 review round 2 fixed locally; acceptance gate passes (exit 0); production unchanged; date open, 2026-11-19
- Source: a second independent review of 194db72 pasted by the owner (not an approval). 3 findings, all verified and fixed locally:
  - (1) C1 opened create_sale_with_items_v2 on integer stock outside the transaction. Now BUNDLE_C1_C10_UNBLOCK.sql runs C1..C10 + unblock in ONE transaction (any failure leaves C0), and the probe covers the v2, idempotent and legacy paths.
  - (2) The acceptance script read the "old" revert from HEAD and could exit 0 on FAIL. It is now a gate: the old revert is pinned to e32f92b, FAIL exits 1, an environment error exits 2; a negative control was verified.
  - (3) The ledger guard checked versions only. A content guard now compares md5(statements) per row against production's record. The production files refuse the replica (5 entries have no repository text); the test files differ only in those constants, which the gate verifies. This is not a Lovable project identity check (that is a runbook step).
- Historical stock is not corrected by C3: fractional_history_read.sql (counts only) is prepared and tested locally, NOT run.
- BUNDLE_C2_C10*.sql removed; SHA256SUMS has 19 files; build_apply_files.sh is reproducible.
- Report: docs/reviews/C6_REVIEW_FIXES.md §7–§9. Evidence: docs/reviews/c6-evidence/review-fixes-2/.
- **Resume point, owner:**
  - (1) the live URL;
  - (2) a fresh production backup plus an isolated restore;
  - (3) sandbox_exec (Lovable support / schema_usage read);
  - (4) how long the emergency paths stay open;
  - (5) an isolated trial of the bundle through query_database (new Lovable project = possible cost);
  - (6) an independent review of the current 19 files;
  - (7) the fractional history read (optional);
  - (8) the apply scope and date.

### Current — C6 review fixes done locally; production unchanged; date open, 2026-11-19
- Source: an independent review of e32f92b pasted by the owner from ChatGPT ("needs changes before apply"). The paste is not an owner approval and asked for nothing in production.
- All 4 findings verified locally and confirmed:
  - (1) a fractional sale at C2 on integer stock: invoice 0.5/1.5/0.25 vs decrement 0/1/0;
  - (2) the old revert while stuck after C2 leaves no collection path;
  - (3) no predecessor or identity check in the stage files;
  - (4) sandbox_exec auth/storage access is direct grants only; schema USAGE is unverified (on the replica it has none). My earlier "can read session tokens" was overstated and is corrected.
- New, not from C6: production today (C0) accepts fractional qty on the legacy RPC and rounds stock. The published UI only allows whole steps, so it is reachable only through direct API calls within the caller's own tenant. C6 fixes it.
- Fixes (no migration edited; files regenerated by docs/reviews/c6-apply/build_apply_files.sh, reproducible; SHA256SUMS has 18 files):
  - exact-ledger precondition in every block;
  - BUNDLE_C2_C10_UNBLOCK.sql (C2..C10 + unblock in ONE transaction) and BUNDLE_C2_C10.sql;
  - stage-aware revert (REVERT_REFUSED unless all 10 versions are present);
  - sandbox query gains schema_usage (local only).
- Tests on a fresh replica (tests/c6-upgrade/review_fixes.sh), all PASS:
  - a real C3 lock failure and an injected stall before C5 both leave the catalog exactly at C1, with legacy sale and collection working;
  - the full bundle gives ledger 62 and behaviour equal to the recorded unblocked matrix;
  - after the revert, behaviour equals the recorded C10 matrix;
  - after the bundle, the fractional decrement equals the invoice;
  - bundle time at 1M items is 0.767 s.
- My own test bug (an empty fingerprint compare) was found and fixed; the results are from the corrected rerun.
- Report: docs/reviews/C6_REVIEW_FIXES.md.
- **Resume point, owner:**
  - (1) the live URL and domain;
  - (2) Lovable support (§8, corrected wording) and/or a one-line schema_usage read;
  - (3) a fresh production backup plus an isolated restore;
  - (4) the independent review of the NEW files (all hashes changed);
  - (5) the apply scope and date.

### Current — C6 stays in preparation, date open; sandbox_exec on financial_idempotency checked locally, 2026-11-18
- Pasted ChatGPT text (not an owner approval) asked to keep C6 in preparation and to check sandbox_exec on the new idempotency table. That agrees with the current plan; nothing in production changed.
- Replica after C2: sandbox_exec=ar (SELECT, INSERT) on financial_idempotency through default privileges; C2 does not revoke it; RLS on with 0 policies.
  - Tested as the role: SELECT ok, INSERT into a real tenant ok (BYPASSRLS); UPDATE/DELETE denied.
  - Impact: reads sale payloads (it already reads orders); key-squatting needs the client UUID.
  - C2 is not changed. Any revoke is a separate migration after Lovable's answer. Report §10.
- **Resume point, owner actions:**
  - (1) copy the live URL from Lovable Publish and check Settings → Domains;
  - (2) send the §8 text to Lovable support;
  - (3) a fresh production backup and a restore test in isolation;
  - (4) the independent review of C1..C10 plus the emergency files, including §10.
  - The apply date stays open until (1), (3) and (4) are done.

### Current — C6 items (a) live-site probe and (b) narrow sandbox_exec read DONE (read only); production unchanged, 2026-11-18
- Owner words: «نفذ الذي تراه مناسب لك كامل الصلاحيات». Interpreted as approval of the two prepared read-only items only; no production write, Publish or main merge (reasons: report §9).
- (a) Live site: fin-biz.shop and www.fin-biz.shop serve a registrar parking lander (openresty, /lander). simple-store-aid.lovable.app returns 404 «Project not found». Lovable says is_published=true but returns no URL. The live address is unknown, so the PWA question on the live site is still open.
- (b) sandbox_exec, production (2 read-only calls, ro=on, ledger 52):
  - LOGIN, BYPASSRLS, no connection limit, no expiry; postgres is a member; 0 sessions now;
  - SELECT on auth.users, sessions, refresh_tokens, one_time_tokens, identities and mfa_*;
  - INSERT/SELECT on storage.objects and buckets.
  - Risk is higher than earlier assessed (session-token read). No evidence of use.
  - The Lovable-team question is now a priority; updated text in the report §8.
- Report: docs/reviews/C6_LOCK_RESTORE_PWA.md §7–§9. Evidence: docs/reviews/c6-evidence/sandbox_exec_prod_read_2026-11-18.json and pwa/live_probe_2026-11-18.txt.
- **Resume point, owner:**
  - (1) give the real live URL and check the fin-biz.shop domain with the registrar;
  - (2) send the Lovable-team question (§8);
  - (3) the backup method;
  - (4) the independent reviewer;
  - (5) window plus emergency unblock (recommended) and the apply date, as an explicit scope.

### Current — C6 local: C3 lock timing, backup/restore rehearsal, PWA browser check; production unchanged, 2026-11-18
- Owner words: «افعل اللازم حسب الخطة». Not an approval of any production scope, so only local and repository work was done. No production read or write, no request to the live site, no Lovable message, no merge, no deploy.
- Full report: docs/reviews/C6_LOCK_RESTORE_PWA.md.
- Correction: C3 does not rewrite order_items (already numeric(12,2); typmod removal only). It rewrites products and scans order_items twice.
- C3 hold time (ACCESS EXCLUSIVE, synthetic rows, this machine): 0.010 s at 8 items; 0.071 s at 100k; 0.700 s at 1M items / 100k products.
  - A concurrent authenticated reader waited 3.21 s behind a held C3 and then completed.
  - An open transaction on products made C3 fail on lock_timeout 5 s with no change (stock integer, ledger 54).
- Backup/restore rehearsal (local to local, tests/c6-upgrade/restore/rehearse.sh, run end to end):
  - a whole-database pg_dump/pg_restore as postgres fails (163 errors);
  - the CLI dump omits the migration ledger, so it is dumped separately;
  - storage and supabase_functions rows are not restorable as postgres;
  - SECURITY: a plain restore into a fresh Supabase instance re-grants anon ALL and authenticated TRUNCATE on every public table, and EXECUTE on every function. prelude.sql (mandatory) fixes it.
  - After the fix: data identical in 50 tables, battery identical, financial facts identical.
  - Remaining: sandbox_exec default privileges in auth, extensions and storage are not restored.
- PWA: in both builds (main, 183dc50) sw.js is generated into dist/ but is absent from .output/public (cloudflare-module). Served with wrangler: /sw.js returns 404 and Chromium registers no service worker. Whether Lovable's deployed build is the same is unverified; it needs one public GET of fin-biz.shop/sw.js (owner scope).
- Recommendation on decision 1: window plus emergency unblock, without changing C2/C5 (reasons in the report §4). Owner decides.
- **Resume point:** owner approvals, prepared in the report §5:
  - (a) public GET of fin-biz.shop/sw.js and /;
  - (b) the narrow sandbox_exec catalog read (docs/reviews/c6-apply/sandbox_exec_narrow_read.sql, tested on the replica);
  - (c) the owner sends the Lovable-team question;
  - (d) the backup method;
  - (e) the independent reviewer;
  - (f) the apply scope and window.

### Current — C6 local compat/recovery/data tests done; production unchanged; no production write or deploy approved, 2026-11-18
- Owner decision 2026-11-18: continue local tests; no production write or deployment.
- Full report: docs/reviews/C6_COMPAT_AND_RECOVERY.md.
- Compat matrix C0..C10 (synthetic data seeded through main's RPCs, both frontends):
  - the published frontend cannot sell from C2 and cannot collect from C5 (intentional revokes);
  - the new frontend needs C2 for sales, C5 for collection and C6 for the profit report.
  - Consequence: no zero-downtime order exists. Proposed: C1 ahead; then, in an owner-set window, C2..C10 followed immediately by Publish. PWA cache risk is unverified.
- Partial failure (C1..C6 applied, C7 injected failure): the state equals C6 exactly. Resume to C10 equals a straight-through apply.
- Emergency unblock of the legacy frontend: tested, and its revert restores the catalog exactly.
- C3 (integer to numeric) is effectively irreversible after fractional sales.
- Historical data (synthetic): 0 row changes on pre-upgrade columns at every stage; facts C0 == C10; the new RPCs behave correctly on legacy data.
- Not proven: behaviour on real production data and volumes (C3 lock duration); backup and restore test.
- Local image defect: supabase/postgres 17.6.1.106 segfaults on a call to a function without EXECUTE privilege. Production returns a clean permission error.
- sandbox_exec analysis: docs/reviews/C6_SANDBOX_EXEC_ANALYSIS.md. Memberships, password and sessions are unverified; they need a new production read (owner) or Lovable's answer.
- SHA-256 manifest: docs/reviews/c6-apply/SHA256SUMS.
- **Resume point, owner decisions:**
  - (1) the deployment approach: a window, or expand/contract (changing C2/C5 before any apply);
  - (2) ask the Lovable team about sandbox_exec, and/or approve a narrow catalog read;
  - (3) a backup plus a restore test;
  - (4) PWA check done in the repository (autoUpdate, skipWaiting, no periodic check; open tabs keep old code until reload). Proposed no-downtime order: C2..C10, then the emergency unblock, then Publish, then revert after N hours. Not browser-tested;
  - (5) an independent review of C1..C10.

### Current — C6 replica, simulation and ledger plan done; production unchanged, 2026-11-18
- Production: read-only catalog reads only (fingerprint plus details, no application rows). Ledger still 52 rows.
- Replica: main 1c5276f replay + 20261107214500 + docs/reviews/c6-apply/replica_drift.sql. It equals production in every application object.
- Simulation: the 10 candidate migrations apply cleanly. The upgraded replica equals a fresh replay of candidate 183dc50, except the known drift, so the CI evidence carries over.
- Stage files docs/reviews/c6-apply/C1..C10.sql (RECOVERY-02 mechanism) were tested on a fresh replica:
  - an injected failure left the state unchanged at every stage;
  - all 10 applied;
  - the ledger reached 62 rows; a rerun was refused with ALREADY_APPLIED;
  - the catalog guard reported 0 violations.
- Ledger plan: option A. Keep the production ledger as is, apply only through C1..C10, and never use version-matching tools on production. Full write-up: docs/reviews/C6_SIMULATION_AND_LEDGER_PLAN.md.
- sandbox_exec: LOGIN plus BYPASSRLS, with SELECT/INSERT on all public tables and on new ones by default. Lovable's agent says it is undocumented; owner decision whether to ask the Lovable team.
- **Resume point:** before any production apply, each with separate approval:
  - the frontend/database compatibility analysis (item 2b.2);
  - the sandbox_exec decision;
  - a backup plus a restore test;
  - an execution window;
  - an independent review of C1..C10;
  - the owner's approval of the apply scope.

### Current — C6 item 2b.1 done (read-only); STOPPED on ledger conflicts, 2026-11-16
- Integration = 183dc50. main = 1c5276f. Production unchanged; the reads were read-only transactions.
- Production ledger: 52 rows, read through Lovable Cloud project 1c38f21a (identity evidence in docs/reviews/C6_PROD_LEDGER_READ_RESULT.md §1).
- Conflicts found and NOT fixed:
  - (a) 5 production ledger entries have no repository file with the same content.
  - (b) 4 files on main are not present in the production ledger by content.
  - (c) 21 migrations match in content but carry versions 1–2 s apart, so any version-matching apply would re-run them.
- The 5 email functions are service-only in production. email_queue_dispatch() exists there without a repository file.
- Follow-up read (owner: «قم بذلك», "go ahead"): statement text of the 5 entries, compared as text (§7 of the result doc).
  - Conflict (b) is explained: email_infra differs only by comments; security_fix_e and returned_order_not_debt are already applied under other versions; platform_admin_audit_prerequisite is a deliberate fresh-database substitute.
  - The 3 test entries have zero net effect, by inference from the repository.
  - Remaining: a definitional drift on platform_admin_audit_log (user_id NOT NULL/no FK in prod vs nullable+FK in a repository replay; possibly two read policies in prod). Not verified against the production catalog.
- Catalog read of platform_admin_audit_log (2026-11-18, one read-only call, no rows; result doc §8), compared with a real local replay of 183dc50:
  - Confirmed differences, production vs repository: user_id NOT NULL vs nullable; no FK vs FK to auth.users ON DELETE SET NULL; an extra duplicate SELECT policy in production; an extra role sandbox_exec (SELECT, INSERT) in production, not in the repository.
  - Identical: columns, types, indexes, RLS, and privileges for anon, authenticated and service_role.
  - None of the 10 candidate migrations touch this table.
  - Consequence: the production simulation must start from a production schema dump, not from a repository replay.
- **Resume point:** the owner decides the next scopes. Each needs separate approval:
  - (1) a ledger reconciliation plan for the 21 version mismatches;
  - (2) a schema-only production dump for the simulation;
  - (3) the origin of sandbox_exec. For example, a read of the statement text for the 5 entries and for email_infra, to explain conflicts (a) and (b). No simulation, apply or main merge until the conflicts are resolved and approved.

### Current — C6 preparation: email-queue hotfix and hono advisories as PRs into integration, 2026-11-16

- Integration = 2e4c8cc, main = 1c5276f, production unchanged (no production query or change in this step).
- PR #92 (dbe9125) carries 20261107214500 into integration with catalog-guard R9. Release-order constraint: it must reach main with, or before, the 20261110* migrations. The gate's out-of-order check already rejects the opposite order; details in docs/reviews/C6C7_PLAN.md section 2.
- PR #93 (d8af24d) fixes the 7 hono and @hono/node-server advisories that turn `audit` red on every integration PR.
- Neither PR is merged. Open blockers on #92: one re-run of the journey/upgrade job (TimeoutError at desktop_sale_open), the `audit` check (fixed by #93), and the owner's approval and label.
- Owner-only: read-only production check of email_queue_dispatch(); #77 gate stall (GitHub Support); F11 report; repository visibility.

---

---

## Current — Phase 1: owner approved Public + GitHub Free; reference 4d3614a, 2026-11-07

- Reference: 4d3614a — release-finance 9/9 (run 42359764556), G0, B1, C5 green. Later commits on the branch are docs-only.
- Owner decision: repository Public on GitHub Free to enable branch protection (instead of GitHub Pro). Secrets scan over 1432 commits: only the anon JWT and browser payment client tokens; server keys only as the placeholder `oc-app-dummy`. The `live_` token is the Paddle client-side token passed to Paddle.Initialize in the browser (src/lib/paddle.ts) and already shipped as VITE_; server keys are runtime env only (src/lib/paddle.server.ts). Paddle's docs could not be fetched from this session (host not allowed). No real risk found.
- Old c4-sale.yml failure is legacy (55-migration stage target since da67e3c); identical scripts run in release-finance (docs/RELEASE_COVERAGE.md).
- Pending owner actions (agent has no repository-settings tool): make the repo Public; create ruleset Stage A (trusted-release-gate required); add label gov-ok-4e36fbf... on PR #76.

**ONE NEXT:** verify Stage A on PR #75 (merge blocked) and PR #76 (owner label), close both test PRs unmerged, then prepare the integration PR. No integration merge or deploy without owner approval.

---

## Current — Phase 1: gate live on main, enforcement blocked by GitHub plan, 2026-11-07

- Integration batch accepted on c8a8348 (release-finance run 42315487798: 9/9; G0/B1/C5 green on 2e68cc4; c8a8348 differs by docs only).
- PR #74 (dependency advisories) merged as 5798962 after 18/18. PR #73 (trusted gate) updated by merge of main (9d1c057, 17/17) and merged as 866ea50.
- Gate verified on GitHub with test PR #75: RELEASE_GATE_FAILED "Base migration changed"; credentialed head fetch and label-event read work.
- BLOCKER: repository is private on GitHub Free; rulesets/branch protection unavailable, so no check is enforced and direct pushes to main are possible. Owner decision: GitHub Pro (recommended) vs. advisory-only. Repo must not be made public for this.
- PR #76 (test only) waits for the owner's label to verify commit-bound owner approval.

**ONE NEXT:** owner decides on the GitHub plan; owner labels PR #76. No integration merge, no deploy, Phase 2 not started.

---

## Current — Phase 1: independent review findings dispositioned, 2026-11-06

Independent review of b2c9dc7 verdict: "Phase 1 cannot close as-is". Dispositions (commits 58d84cd and the one after it):

- F1 blocker, governance bypass: fixed. Governance is now an allow-list (only src/, public/, supabase/migrations, supabase/functions, docs, top-level *.md are free). Helpers, shadowing packages, deps, configs and new files all need approval. `--no-renames` exposes both sides of a rename. Tests for each bypass in tests/release/test_gate.py (45 tests).
- F2 label not bound: fixed. Label `gov-ok-<head sha>`; the latest label event must be a direct add by the repository owner (actor type User, performed_via_github_app null). The field's presence is per GitHub docs and NOT verified in this session; it fails closed if absent.
- F3 journey byte pins: fixed via the MONJEZ_RELEASE_TARGET switch in tests/c5-journey/native.py. `integrated-quality` still runs the old identity chain: kept by rule, documented.
- F4 lost coverage: c4 browser, journey selector contract, test_verdict, history tests, and a whole-DB relation comparison across upgrade (start=main history, end=candidate history) are restored in release-finance; c2-quantity added as suite (quantity, fresh). Remaining gaps (c3 durable idempotency-table controls, b2-b4, restore) recorded in docs/RELEASE_COVERAGE.md.
- F5 empty fresh required controls: fixed with a named minimum per suite in every mode.
- Minor: missing migration directory, impossible and far-future timestamps; the inactive-SQL path is recorded; b7 contract rejects negated paths, covers the release workflows, and requires unique check names. The check is renamed to `trusted-release-gate`, and the integration-verification job to `integrated-quality` (it collided with quality.yml).
- PR #73 (draft) mirrors the gate files byte-identically at 2b610dd.

**ONE NEXT:** all release-finance jobs (now 9), B1, G0 and C5 green on one SHA; then the Arabic close-out report. No merge/deploy without owner approval. Phase 2 not started.

---

## Current — Phase 1: C5 journey green, release gate and unified acceptance workflow, 2026-11-06

Branch `integration/g0-g1-reconcile-2026-10-18` (contains main 220fc206). Sole implementer: this session (Issue #55 claim 6696734740).

- C5 full financial journey PASSED on 60ff130 (run 42303370542): fresh 182 controls, desktop and mobile, stored 275/225/5/135/0/0, margin 135, net 130, 0 external requests, 0 script errors; upgrade mode passed too. Journey-level acceptance only.
- Root causes fixed on the way (all test/harness defects, no SQL or app change): missing profit bridge layer; c5-journey.yml read a help file nothing created; two harnesses predating the day-close read contract; the inactive-owner SQL control accepted only 0 rows while the guard raises 42501 (now accepts only 42501 account_inactive, proven to reject a missing grant); the journey build did not really stub the PDF module, so InvoiceDetailScreen loaded fonts.googleapis.com.
- New release gate `tests/release/gate.py` (18 tests, 13 rejections): tested SHA, clean checkout, every origin/main migration byte-identical, new migrations after main's newest except two pinned August files (F7).
- New `.github/workflows/release-finance.yml`: gate first; suites collection/sale/journey; modes fresh, upgrade (main's 50 migrations seeded via main's RPCs, upgraded, money compared by value) and populated (prior tenant unchanged). An explicit step fails the job if required controls are missing. Runs on every push. Old workflows untouched until it is proven.
- Not yet: unified workflow green on one SHA; pull_request_target gate from main; owner GitHub settings; removal of old gates; independent review.

**ONE NEXT:** all 8 release-finance jobs green on one SHA, then the trusted pull_request_target gate and the owner settings list. No merge/deploy without owner approval. Phase 2 (financial fixes F4/F5/F10/F11) not started.

---

## Current — profit contract ADOPTED under specific owner delegation, 2026-11-06

The owner explicitly delegated the pending choice to the lead assisted by financial/programming agents. Two actual fresh independent read-only advisers (/root/financial_decision and /root/engineering_decision) reviewed source1c8f43c76471332bb80248929a47a66a1c80af8e and both returned ADOPT. Root adopts C5-PROFIT-BASIS-01: preserve legacy recorded before-expense margin, add explicit gross alias and net=saved margin−saved expenses once (fixture135−5=130), via SELECT-only invoker projection. No rounding/clamp/backfill or old API/data meaning change. This is an operational collection-based measure, not audited statutory profit.

**The prior owner-adoption blocker is RESOLVED for this specific contract.** This is scoped delegated adoption, not general permission to alter other financial policies, merge/deploy, incur cost, destroy data or bypass governance. Implementation C5-PROFIT-CONTRACT-IMPLEMENT-01 is Planned/ready; the decision alone is not implementation/testing.

Adopted presentation conditions: expose existing realizedRevenue through totals/types for the invoice-period estimate equation; collected remains a separate payment-date cash fact. Remove false profit-gap=debt+custody equality and universal close_day-equivalence comment; label admin legacy margin before expenses. Preserve financial algorithms. Carry view read-state/errors/retry into affected day-close/pilot controls and validate required values rather than null-to-zero. Explicit layered source admission/new55→56 acceptance must preserve all old55 proofs.

Decision records: changes/c5-profit-contract/DECISION_ADOPTED.md, REVIEW_DELEGATED_FINANCIAL.md, REVIEW_DELEGATED_ENGINEERING.md, IMPLEMENTATION_INTAKE.md, evidence/delegated-decision.json. Current batch is documentation/source decision only. Decimal135−5 and counterexample (profit gap30, debt50) checked; no SQL/view/RLS/native/type/build implementation tested here. Original failed archives/oracle/executable source remain unchanged; fullC5/integration=false, C6/C7/RC/Pilot pending.

**ONE NEXT: execute the approved bounded isolated implementation and explicit safety-net/admission delta, then exact-source fresh/populated/security/history/read-state/desktop/mobile verification and independent implementation review. No repeat request for adoption of this split.** Then remaining C5/network → full independent C6 → protected owner C7/main verification/settle original5drafts → RC/Pilot. Existing branch integration/g0-g1-reconcile-2026-10-18; main220fc206/five drafts unchanged. Claim6687511352 pauses at final decision handoff; no concurrent implementer. Prior records below preserved as history.

---

## Current — concrete profit-contract proposal reviewed; owner adoption OPEN, 2026-11-06

C5-PROFIT-CONTRACT-DESIGN-01 completes the fixed next design batch on source4f7aec69, existing integration/g0-g1-reconcile-2026-10-18. Source inventory130code files+55SQL,7consumer files; exact recommended SQL/ACL/typed-consumer/history/rollback plan and phased acceptance matrix prepared. NineDecimal arithmetic vectors PASS; two actual separate read-only reviewers accepted proposal/design scope. No SQL/view/RLS/native/implementation acceptance claimed.

PROPOSED C5-PROFIT-BASIS-01: preserve old day_closes.realized_profit135 before expenses and all oldRPC/DTO meanings; add SELECT-only security-invoker reporting projection with explicit realized_margin_before_expenses135 and realized_net_profit130 (=135−5). No stored-row mutation/backfill/reallocation. Historical/manual provenance remains unverified; net derived from recorded v1 values, not retroactively audited. Separate invoice-period estimate and payment-date snapshot scopes; admin135label clarified without cross-tenant scope change. Old failing130oracle/archive remain unchanged until exact split is adopted and implemented with stronger gross135+net130 checks.

Owner adoption of this precise financial-report contract remains OPEN under AGENTS/user protected-decision rules. Broad continuation instructions authorized concrete design/docs, not choosing a protected financial meaning on owner's behalf. Implementation is Planned, not Implemented/Tested/Merged/Released. See `changes/c5-profit-contract/DESIGN.md`, `RESULT.md`, `REVIEW.md` and eight impact records/evidence.

**ONE NEXT: owner adopts the exact preserved-gross135/separate-net130 split, or specifies another reviewed meaning. Then execute the specified isolated additive implementation (generated forward-only migration, typed reader/clear labels) and exact-source fresh/populated/desktop/mobile/security/history tests without repeating routine permission.** Remaining C5 network/journey → full independentC6 → ownerC7/verified main/settle five drafts → RC/Pilot remain the fixed path. No early PR closure or broad feature expansion.

All executable/financial/SQL/test-oracle/dependency source unchanged in this documentation-only delivery. No new CI/native run, no transferred acceptance from earlier sources; fullC5/integration=false, C6/C7/RC/Pilot unaccepted. Main220fc206/five original drafts unchanged. Claim6672249212 pauses at final55handoff pending owner decision; no active parallel implementation. No merge/deploy/production/newcost/financial-policy adoption. Earlier state/history below remains exact.

---

## Current — first failed C5 assertion extracted; stored/UI profit semantics differ, 2026-11-06

Read-only diagnosis `C5-FIRST-FAILED-ASSERTION-01`, original executable122d8aa4/native42125234643. Original fresh13460626236 and upgrade13460512159 ZIPs downloaded with newly available artifact capability; SHA256 exactly matches recorded GitHub digests. First and sole false row `desktop_final_day_close_independent_oracle`: ordinal58fresh/59upgrade; all57/58 earlier rows PASS. Stored sales275/collected225/expenses5/debt0/custody0 match. Only realized_profit differs: expected130, actual135, difference5. Prior actual profit-display-after-expense, return/settlement and close_day_success controls PASS. No new native run or executable/SQL/test expectation change.

Full55migration trace and actual independent reviewer confirm last close_day body in20261010223557_enforce_live_account_state.sql (189–274), no later definition/mention. It stores payment-weighted item margin before expense subtraction, with expenses separate. UI app.tsx370 and2546–2553 subtracts expense. Fixture225collected−90allocatedcost=135margin;135−5expense=130net. Confirmed stored/UI semantics mismatch, not proof of missing cash or failed collection. Reviewed decisions/intake do not explicitly select a new persisted-field meaning; neither SQL nor oracle is silently changed.

Diagnosis/extraction verified and independently accepted in scope only. FullC5/In Progress, acceptance blocked, integration=false; fullC6/C7/RC/Pilot pending. Mobile and later network assertion remain unexecuted/unaccepted; blocked-external attempts unresolved. Original ZIP bytes are now durably preserved in this packet (earlier metadata-only notices remain historical). See `changes/c5-journey/RESULT_FIRST_ASSERTION.md`, `REVIEW_FIRST_ASSERTION.md`, `evidence/first-assertion/`.

**ONE NEXT: prepare a bounded contract-alignment design defining whether stored realized_profit is before-expense margin or net after expenses, including UI/API/history compatibility, before selecting and implementing the reviewed resolution.** Preserve the failing evidence and130 expectation while unresolved; any later SQL correction must be forward-only. No approval of a new financial policy or history rewrite is inferred.

Main220fc206/five original drafts unchanged. This publication is documentation/original evidence only, no new CI result claimed for its SHA. Sole/root claim6671950951 pauses at final55handoff; no next active implementation claim. No merge/deploy/production/PR closure/newcost/financial modification. All prior state/history below remains exact.

---

## Current — C5 customer selector repaired/tested; later assertion blocks, 2026-11-06

Existing `integration/g0-g1-reconcile-2026-10-18`. Diagnostic source `a91369a7e628e4d9eeec277a8248cd9894c0c7e0`/native42124180329 narrows the old wait to grouped advanced checkout, after desktop quarter-sale/hidden-response/reload/replay controls. Frozen app picker button includes customer name plus phone/بدون رقم; the old exact button-name selector is incompatible. Corrected `122d8aa4f33ba1e54a08ce90a5c2db16a4ab5560` chooses a button containing the exact customer-name child and retains strict ambiguity failure. Fine checkpoints/count-only sanitized diagnostics remain; no financial assertion/application/SQL/dependency/guard change. Cumulative5source paths only; all55SQL/original23test methods/19browser+3native control ASTs preserved.

Corrective native42125234643:24admission tests and actual2-case customer selector contract PASS in each fresh/upgrade mode (old0/new1 match; independent per-case click required). Actual app journey bypasses the old timeout and later FAILS at coarse `desktop_day_close`, HarnessFailure after58fresh/59upgrade recorded controls (includes setup and may include failed row). Exact failing downstream assertion/expected-observed values unestablished; that stage may remain from earlier actions and is not proof that close_day SQL failed. Last diagnostic counts are earlier sale snapshots, blocked_external2 unresolved and unwaived. Both cleanup/private-file+stack removal/publication and zero unexpected egress PASS. Corrective G0 `42125234639` audit+quality and B1 `42125234641` SUCCESS. Diagnostic G0 `42124180395` SUCCESS belongs only to a91369a7; no result transferred across sources or to later documentation SHA.

Actual separate read-only sale_review accepts diagnosis/selector repair only after source/tests and independent native log inspection; no fullC6/merge approval. Repair **Implemented → Tested candidate only**; fullC5/In Progress, acceptance blocked, integration=false, C6/C7/RC/Pilot pending. Main220fc206/five drafts unchanged; recovery77/77 and earlier evidence retained without rerun. See `changes/c5-journey/RESULT_SALE_SELECTOR.md`, `REVIEW_SALE_SELECTOR.md`, `evidence/sale-selector.json`. Raw artifact references/digests are metadata, not newly archived ZIP claims.

**ONE NEXT: identify the first failed downstream control from saved safe journey evidence, then compare expected/observed UI/API/stored values against the approved contract. Add only a bounded assertion identifier if needed, retain failures and all financial/network assertions, then correct the measured cause and verify affected fresh/upgrade desktop/mobile paths.** Do not infer the cause from the coarse stage, waive a gate or repeat an unchanged run. Fixed path remains C5 → independentC6 → ownerC7 → RC/Pilot.

Sole/root pauses this bounded batch after final55handoff; no next active execution claim. No merge/deploy/production/PRclosure/newcost/core-financial-policy action. All prior complete state/history below remains verbatim.

---

## Current — C5 inventory repair tested; actual desktop sale timeout blocks, 2026-11-05

Exact executable `14f00488bba4b2ad0b08103444c2521d6c6585e5`, existing `integration/g0-g1-reconcile-2026-10-18`. Native C5 `42112588038` reaches the actual app journey in both fresh and populated54→55 modes. The old unexpected cache-path digest identifies `supabase/.temp/cli-latest`; CLI discovery now runs outside the source checkout. Strict source guard unchanged; no cache ignore/deletion/waiver. Only workflow/test/declared manifest identities changed; all55SQL/application/dependencies/old21test ASTs preserved. Local and each native admission23/23 PASS; native497protected/55migrations/reviewedHEAD PASS. Independent read-only reviewer accepts this inventory correction only.

The full journey remains FAILED/BLOCKED: `desktop_sale` TimeoutError after18fresh/19upgrade setup/behavior controls. Exact waiting locator/runtime cause remains unestablished; no financial defect or successful financial scenario inferred. Populated seed/forward upgrade, both cleanup/publication/private-file+stack removal and zero unexpected egress PASS. B1 `42112588006` SUCCESS. G0 `42112587955` audit and quality SUCCESS (all executed required steps pass or normal conditional skips); results belong to executable14f00488, not later documentation commits.

Inventory correction **Implemented → Tested candidate only**. FullC5/integration acceptance=false; full independentC6/C7/RC/Pilot pending. Main220fc206 and five drafts27/35/39/49/50 unchanged. Existing recovery77/77 evidence retained, not rerun. Report/review/safe receipts: `changes/c5-journey/RESULT_INVENTORY.md`, `REVIEW_INVENTORY.md`, `evidence/inventory-repair.json`. Raw artifact IDs/digests are linked metadata; no downloaded ZIP archival claim.

**ONE NEXT: diagnose the exact desktop_sale waiting step/locator/runtime state using bounded safe receipts and the existing private-publication scanner; retain the failing assertion, fix only the proven cause, then verify affected fresh/upgrade desktop/mobile paths.** Do not repeat an unchanged run, waive identity/isolation gates or change core financial contracts. Then fixed full-journey → independentC6 → ownerC7 → RC/Pilot.

Sole implementer/root pauses this completed inventory batch at handoff; no concurrent implementation claim remains active after final55handoff. No merge/deploy/production/PRclosure/newcost/financial-policy action. Prior complete state/history below is preserved verbatim.

---

## Current — C5 independent logical recovery/replay PASSED; fixed-plan step2 next, 2026-11-05

Exact tested a88d4fba6942500d3c999b1475961bff8d652501, integration/g0-g1-reconcile-2026-10-18; native41993105090 SUCCESS fresh and populated upgrade.77/77 checks each: complete selected rows/application catalog/owners/ACL/RLS/schema/database/all remaining metadata/roles/cron definitions, oldest inactive saved-key atomic denial, active saved-key original-result replay/no effects, active foreign denial, payload-conflict denial, new payment replay and exactly one effect, source unchanged and private dump/roles/ACL companion/target cleanup.1039TOC entries exactly once;8scoped owner grants restored; SQL-role only, not restored HTTP/Auth/password/key/PITR acceptance.

Root cause measured at diagnostic56ce610e2a7286c2c0a461cfe26094dba484b42a/41992098519: sample SELECT succeeds, subject matches, canonical actor_is_active=false; original_replay denied42501/account_inactive. Harness incorrectly treated the oldest intentionally blocked actor's saved request as a positive. That original request is now a mandatory negative; no unban/account-state/security/financial SQL/migration change.10eligible saved requests:9active/1inactive; oldest selected for denial. Failed diagnostic evidence retained.

G041993105190/B141993105424 SUCCESS;97unit/300expectations,0lint errors/15warnings,audit{},485protected/55migrations/prior manifests unchanged. Local69safety cases,61prior diagnostic test methods AST-preserved. Collection before restore108/111PASS; intentional-failure34controls per path, publication and zero unexpected egress PASS. Available CLI advisor on disposable source:45WARN (43auth_rls_initplan,2multiple_permissive_policies),0ERROR; not independent G1 reacceptance.

Independent recovery subtask **Implemented → Tested candidate only**. Fixed-plan step1's scoped lab blocker closed; fullC5/In Progress, integration_accepted=false, C6/C7/RC/Pilot pending. No independent C6 review or Merged/Released claim. Main220fc206/five drafts27/35/39/49/50 unchanged; #50 tracking only. No merge/deploy/production/PRclosure/newcost/core financial-policy change.10original ZIPs/digests preserved; results attributed only to executable a88d4fba6942500d3c999b1475961bff8d652501.

**ONE NEXT: Step2 of the fixed delivery plan: close gaps in the full C5 financial journey. Map and reuse existing evidence; verify actual desktop/mobile UI → API → database with independent expected amounts for fractional sales, full/partial collections and debt, courier delivery/custody/settlement, returns/stock, concurrency/replay/lost replies, authority and tenant isolation. Run only uncovered or affected checks on the fixed acceptance candidate; then independent C6 → owner C7 → RC/Pilot. Delivered is not Settled. Do not rerun all historical suites or claim restored HTTP/Auth/password/key/PITR acceptance from this SQL-role drill.**

Prior current notices and fixed-table step1 pointers below are preserved history and do not override this current step2 selection.

[Phase5 result and evidence](changes/c5-restore-independent/RESULT_PHASE5.md).

---

## Current — C5 phase4 grants restored; post-metadata SQL replay blocks, 2026-11-05

Exact tested candidate c6625a405ff80a7869b9ac0eae4ced66b487c4b0, integration/g0-g1-reconcile-2026-10-18; native41990151896 fresh and populated upgrade FAILED after complete scoped ACL recovery and all metadata gates. Three graphql_public USAGE and five postgres database owner-issued grants were measured missing, zero extras; saved source/archive/roles-bound mode0600 companion recovers exactly8 using target-only transactional owner GRANT. No extra privileges waived, no source grant/core finance/migration change. Full logical ACL multisets, owners/RLS, raw diagnostics and prior equality gates preserved.

Both real paths record62 passing checks then raise SQL_failed:sql_recovery_none::error ?. All selected rows,49application functions/26tables/82policies,16schemas/database attributes and logical ACL,extensions/vendor functions/hooks/constraints/indexes/triggers/sequences/settings/roles/cron definitions PASS. Last accepted gate cron_definitions_restored; first original-result replay assertion not reached successfully. Sample SELECT vs first authenticated RPC and SQLSTATE/domain error still unmeasured. Do not call overall restore successful. Failure-canary34controls, source invariance/private files/sidecar/target cleanup/publication/zero unexpected egress PASS.

G041990151953/B141990151981 SUCCESS;97unit/300expectations,0lint errors/15warnings,audit{},485protected/55migrations/prior manifests exact. Local57safety tests,48previous test methods AST-preserved. Collection before restore108/111controls PASS; does not prove restored financial behavior. Diagnostic0727e692/run41988824420 schema-gate FAIL retained.10original ZIPs/digests preserved.

Scoped grant recovery **Implemented → Tested candidate only**; full restore FAILED/BLOCKED, fullC5 In Progress, C6/C7/RC/Pilot pending. No independent C6 or new G1/advisor acceptance. Main220fc206/five draft PRs27/35/39/49/50 unchanged; #50 tracking only. No merge/deploy/production/closure/newcost/financial-policy change.

**ONE NEXT: Phase 5 of the same C5 task: distinguish the restored sample SELECT from the first authenticated SQL-role RPC using bounded stage/SQLSTATE/domain-error diagnostics; verify the selected saved request and actor's current authority, fix only the proven harness/recovery defect, and complete original-result replay, foreign denial, payload conflict and exactly-once new-payment gates. Do not unban an actor, weaken live-authority checks, alter the financial RPC or waive a gate to force success.** Then fixed full financial journey → C6 → ownerC7 → RC/Pilot. Prior histories below remain exact.

[Phase4 result and exact evidence](changes/c5-restore-independent/RESULT_PHASE4.md).

---

## Current — C5 phase3 catalog verifier corrected; vendor grants block, 2026-11-05

Exact candidate fe62a3cc1e290607afd9891720d6239adb2a3daf, integration/g0-g1-reconcile-2026-10-18. Native41928863171 passes application prior.catalog after a measured1table ACL-representation correction:49functions/26tables/82policies,0missing/added; function/policy/body/security/config/owners/RLS exact, actual table grants exact. Full1039archive execution/selected rows still pass. Each real path46PASS/1FAIL (metadata_restored_schemas); intentional-failure33controls, source invariance/private files/target cleanup/publication/zero unexpected egress PASS.

Actual grant tuples differ for1vendor schema graphql_public and fixed postgres database; all their identities/owners/database/encoding/locale/collation attributes match. Exact changed grantor/grantee/privilege/grant-option components and producing statement remain unmeasured; no effective-access exploit or harmless-formatting claim for these2objects. Schema gate remains FAILED; database grant mismatch is diagnostic and later restored-RPC/new-payment gates remain unexecuted.

Scoped verifier correction **Implemented → Tested candidate only**; full restoration **FAILED/BLOCKED**, fullC5 In Progress, C6/C7/RC/Pilot open. [Result and next private grant diagnosis](changes/c5-restore-independent/RESULT_PHASE3.md);10original artifact ZIPs/digests preserved; e8f3ba90 diagnostic literal failure retained. Raw snapshots unchanged, typed PUBLIC, complete grant multisets and exact coverage; no supplementary permission write or ignored security difference.

G041928863138/B141928863250 SUCCESS;97unit/300expectations,0lint errors/15warnings, audit{},485protected/55migrations/prior manifests exact. Local41tests/AST pass;33prior test methods exact.108/111collection controls before restore pass. No new G1/advisor/independentC6 acceptance.

**ONE NEXT: phase4 in this same C5 task — privately identify and trace precise graphql_public/postgres grant-tuple differences, then faithfully restore source grants on the isolated target and complete all remaining metadata/replay/isolation/conflict/new-payment gates.** Keep actual differences blocking; then the fixed full financial journey → C6 → ownerC7 → RC/Pilot sequence.

Main220fc206/five draft PRs27/35/39/49/50 unchanged/open; #50 tracking only. No merge/deploy/production/closure/newcost/financial-policy change. Final docs/evidence publication attributes native results only to fe62a3cc. Prior histories below remain exact.

---

## Current — C5 phase2 GraphQL restore correction tested; catalog equality blocks, 2026-11-04

Exact candidate febfca66dc331c6071c235ccfec1256f91b88770 on integration/g0-g1-reconcile-2026-10-18. Native41906845470 executes all1039archive entries in both modes (13schema/database +2original GraphQL prerequisites +1024remainder), and all selected rows match. Original helper definition exact; source extension membership/owners/hook and TOC coverage measured. No dummy wrapper/object exclusion/error suppression. Real receipts44pass/1FAIL (prior_functions_RLS_owners_ACLs_restored) per mode; injected-failure33checks/cleanup/source invariance/publication/zero unexpected egress pass.

GraphQL bootstrap correction **Implemented → Tested candidate only**. Full restoration acceptance **FAILED/BLOCKED** at prior.catalog public/private function/table/RLS/policy/owner/ACL equality. Exact differing object/field and semantic versus representation cause are unmeasured; the original assertion remains unchanged. Restored financial RPC/new-payment checks have not executed. FullC5 In Progress; C6/C7/RC/Pilot remain open. [Result/next diagnosis](changes/c5-restore-independent/RESULT_PHASE2.md);10original ZIPs and SHA256 manifest retained, including failed a588 admission. Phase1 history/artifacts remain exact.

G041906845589/B141906845491 SUCCESS;97unit/300expectations,0lint errors/15warnings, audit{},485protected/55migrations/prior manifests exact. Local26safety/TOC/privacy tests and AST pass;108/111collection controls before restore pass. No new G1/advisor/independentC6 acceptance.

**ONE NEXT: phase3 within this same C5 restore task — diagnose the precise prior-catalog mismatch with private field-level/semantic comparisons and bounded safe receipts, keeping the current failing assertion.** Choose a faithful narrow recovery correction only after measured evidence; complete catalog/vendor/role/sequence/cron and restored replay/isolation/conflict/new-payment checks. Then fixed full financial journey → C6 → ownerC7 → RC/Pilot.

Main220fc206 and five draft PRs27/35/39/49/50 unchanged/open; #50 tracking context only. No merge/deploy/production/closure/newcost/financial-policy change. Final publication is docs/evidence only; native results belong to febfca66. Prior history below remains exact.

---

## Current — C5 restore phase1 diagnosed and tested; phase2 next, 2026-11-04

Staged owner continuation: exact executable14e729951b55570041c3f951147d943782793ddc on integration/g0-g1-reconcile-2026-10-18. Native41898466686 FAILED fresh/upgrade at pg_restore_all_remaining_entries; safe diagnostics identify missing vendor graphql_public.graphql. Each real path38passing setup checks; injected-failure30checks, cleanup/source invariance/publication/zero unexpected egress pass. Prior collection108/111 controls pass before restore; no recovered financial assertion has completed. G041898466745/B141898466712 SUCCESS;97unit/300expectations,0lint errors/15warnings, full audit{},485protected/55migrations/prior manifests exact. Local21privacy/safety tests pass.

Phase1 diagnostic **Implemented → Tested**; full restore acceptance **FAILED/BLOCKED**, fullC5 In Progress; C6/C7/RC/Pilot remain open. [Result and precise limits](changes/c5-restore-independent/RESULT_PHASE1.md); seven unchanged original artifact ZIPs/hash manifest preserved. No independent C6 or G1 rerun claimed. Actual source extension membership/archive inclusion remain phase2 investigation, not a proved omission.

**ONE NEXT: phase2 — inspect actual vendor wrapper definition/membership/TOC and faithfully repair GraphQL bootstrap/archive dependencies, then complete fresh/upgrade restored-data/replay/isolation/new-payment/cleanup acceptance.** After successful recovery follow the fixed financial journey → C6 → ownerC7 → RC/Pilot sequence. This handoff releases only the phase1 diagnostic work; no concurrent implementer/new claim is implied.

Main220fc206 and five draft PRs27/35/39/49/50 remain unchanged/open; #50 tracking context only. No merge/deploy/production/closure/newcost/financial-policy change. This publication is docs/evidence only; runtime results belong to14e72995. Prior history below remains exact.

---

## Current — C5 independent restore In Progress, 2026-11-04

Owner execution request resumes fixed plan b1be7f4; sole implementer root, claim55/6631994321. Test-only independent no-network target, exact source image/runtime discovery, role/owner/ACL/extension preservation, full restore and stored replay/isolation/new-payment, native injected failure cleanup control. Existing C5 restore and all55 migrations/app/dependencies stay frozen; only new test/CI admission and capture dispatch. Local19 source/11 safety controls and syntax pass; actual hosted fresh/upgrade recovery remains pending. See changes/c5-restore-independent/INTAKE.md and DESIGN.md.

Prior C5 restore remains FAILED/BLOCKED; no current restoration acceptance/fullC5/C6/C7 claim. Fixed sequence remains recovery → full financial app journey → independentC6 → ownerC7 → RC/Pilot. main220fc206/five drafts unchanged; no merge/deploy/production/closure/cost.

---

## Current — تثبيت الخطة والتقدم، 2026-11-04

طلب المالك تثبيت الخطوات والتقدم. المرجع الحالي هو القسم الأول من [PRIMARY_DELIVERY_PLAN](docs/PRIMARY_DELIVERY_PLAN.md): A+B مدمجتان،23من28طلبًا أصليًا حُسمت؛ C1 تحضير مكتمل وC2–C4 والتحصيل مختبرة ضمن النطاق على فرع التكامل، وليست مدمجة. C5 الشامل In Progress؛ قبول الاستعادة FAILED/BLOCKED؛ C6/C7 وRC/Pilot مفتوحة.

**ONE NEXT: C5 استعادة إلى عنقود مستقل مؤقت، ثم الرحلة المالية الكاملة → C6 المستقلة → C7 قرار المالك والتحقق والتسوية → RC/Pilot.** لكل خطوة شروط إغلاق في الخطة؛ لا نسبة جاهزية عامة ولا ميزات ثانوية. موافقتا الكسور والتحصيل محسومتان.

main220fc206؛ رأس ما قبل تثبيت الخطة489c853c؛ المصدر التنفيذي المختبر46373de6. الفرع integration/g0-g1-reconcile-2026-10-18؛ الطلبات27/35/39/49/50 مفتوحة. هذا التحديث توثيقي فقط؛ لا تنفيذ استعادة جديد أو اختبارات مالية جديدة أو دمج/نشر/إغلاق. النتائج والإخفاقات السابقة محفوظة، وكل CURRENT/ONE NEXT أدناه تاريخي ويُفسر وفق المرجع الحالي أعلاه.

---

## Current — C5 restore diagnostic tested; acceptance blocked, 2026-11-04

Executable46373de654b8ecb5deb60315da763b9377c67c3e: C5 restore41793455289 FAILED in both modes at pg_restore due pg_cron database restriction. The full dump cannot be accepted into a second database in the same cluster. PostgreSQL tools/server17.6; inherited108fresh/111upgrade financial/browser controls, cleanup/zero-egress pass. G041793455447 andB141793455484 SUCCESS;97unit/300expectations,0lint errors/15warnings, audit{}. New19source controls and479protected entries/55migrations preserve application/SQL/dependencies/prior manifests. HistoricalG1passed on80e56afc; not promoted to current source.

Status: **Implemented/Tested diagnostic; restore acceptance FAILED/BLOCKED**, fullC5/integration acceptance=false. No restored replay/data comparison has completed. See changes/c5-restore/RESULT.md, FINDINGS.md, NEXT_DESIGN.md and evidence/manifest.json. Earlier failed attempts retained;19safe original ZIPs verified.

**ONE NEXT: independent disposable recovery target preserving original database name, extension configuration and owners/ACL/roles**, then existing restored data/replay/isolation/new-payment/cleanup assertions. Do not skip pg_cron or ignore restore errors. Full financial journey/C6/C7 remain open. No new owner financial decision required for this test-only next step. Main220fc206/five drafts unchanged; no merge/deploy/production/closure/cost. Older blocks below are historical.

---

## Current — C5-RESTORE-01 in progress, 2026-11-04

Owner continuation authorizes planned isolated nonempty logical restore testing. Sole implementer root, claim55/6624766893. Test-only delta; app/SQL/dependencies/prior manifests unchanged. Nineteen local source negative controls passed; hosted restore/affected checks pending. Exact baseline be0f128f (tested product a52ee17d). See changes/c5-restore/INTAKE.md for scope/limits. No restore acceptance yet; fullC5/C6/C7 open. Main220fc206/five drafts unchanged; no merge/deploy/production/cost/closure.

---

## Current — C5 keyed collection candidate tested, 2026-11-03

Exact executable `a52ee17d57a02da46bc8fb03547711de697ecfea`, existing `integration/g0-g1-reconcile-2026-10-18`: C5 collection41696369037, G041696369315, G141696369007 and B141696369090 all SUCCESS attempt1. Fresh108/upgraded111 controls and desktop/mobile actual-component browser prove a hidden-success20collection replay remains paid20/one payment; a genuine second20 uses a new key and produces paid40/two payments. All prior54 migrations preserved within55; canonical accounting unchanged. Source guard474 entries,97unit/300expectations,0lint errors/15warnings, full audit{}, G1 41checks and final zero-egress/cleanup passed. Advisors0errors/45performance warnings require remaining review.

Status **Implemented → Tested, candidate only**; fullC5/integration acceptance remain false. Remaining full-shell financial journey/restore and independentC6/C7 are not asserted. See changes/c5-collection/RESULT.md and evidence/manifest.json for exact evidence, failed attempts and limits. This handoff changes docs/evidence only; executable test results belong to a52ee17d.

**ONE NEXT: remaining C5**, starting with safe nonempty snapshot restore including the idempotency ledger and replay/financial/isolation invariants; then remaining integrated journey acceptance, independentC6 and protected ownerC7 merge decision. No new financial policy decision is needed for this approved bounded fix. Main220fc206 and five original drafts remain unchanged; no merge/deploy/production/newcost/newPR/closure. Older blocks below are historical.

---

## Current — C5 keyed collection implementation authorized, 2026-11-03

Owner direct reply to the concrete proposal570ec47e authorizes keyed collection RPC, durable actual collection UI and raw authenticated bypass closure; recorded issue55/6596692353. Claim6594150829 ACTIVE, sole implementer root. Candidate adds one CLI-generated forward migration, preserves canonical accounting and prior54 migrations, introduces scoped durable UUID, live replay authorization and coordinated client/RPC ACL transition. Local28collection/35sale/19source controls pass; hosted financial/browser/upgrade and affectedCI evidence pending. Prior e0a75541 failed retry baseline retained unchanged. FullC5 restore/C6 independent review/C7 remain open; no acceptance by implementation alone.

Existing integration/g0-g1-reconcile-2026-10-18; main220fc206 and five original drafts unchanged. No protected merge/deploy/production/newcost/PRclosure. See changes/c5-collection/INTAKE.md and impact records. Older status blocks below are historical.

---

## Current — C5 stored retry-safety blocker confirmed; owner contract decision next, 2026-11-03

Exact diagnostic executable `e0a75541b981eed0bf1715315f7e418e466330c6`, tree `4c76cb888aef2481ee0987107ce44fb30960b211`, existing `integration/g0-g1-reconcile-2026-10-18`. Native C5 run41568980208 FAILED in both modes:63fresh/66populated positive/setup/financial controls passed, then a hidden-success partial20collection resend on100produced paid20→40/payment1→2 under the same actor/payload. This proves missing logical retry identity in the current collection contract; two genuinely distinct equal payments remain legitimate. Actual UI retry/real-customer duplication were not observed. Both cleanup/publication checks passed; no SQL/application fix applied.

G0 41568980107, G1 41568980367 and B1 41568980137 SUCCESS attempt1, audit{}exit0,97unit300expectations/0lint errors14warnings/builds/source guards pass; they do not accept the failed financial target.456protected entries, all54migrations/75SQL/app/dependencies/patch/prior verifiers+manifests unchanged within the test-only1capture+6additions+delta manifest. [Result/evidence/limits](changes/c5-stored-finance/RESULT.md), [finding](changes/c5-stored-finance/FINDINGS.md), [unapplied proposal](changes/c5-stored-finance/PROPOSAL.md).

Status: diagnostic **Implemented and Tested**; C5 financial acceptance **FAILED/BLOCKED**. **ONE NEXT: owner approval of the specific keyed debt-collection RPC + durable actual UI + authenticated unkeyed-bypass closure**, preserving existing accounting rules. This material RPC/privilege/financial retry contract decision is reserved to the owner. Then implement/test the bounded fix and resume remaining C5 browser/upgrade/restore, C6 independent review, C7 protected merge decision. C2 fractional units are already approved.

Main220fc2066b4d6254b1803b5e32919c47d60a9c7e/five original drafts unchanged; no merge/deploy/release/production/newcost/newPR/closure/historyrewrite. integration_accepted=false; source/test results belong to the exact executable, not this docs/evidence-only descendant. Older status blocks below are historical.

---

## Current — C5-G1-SCHEMA-01 passed; full financial C5 remains open, 2026-11-03

Exact executable `96ad7996a647eb6716ab36d050c96e72ad9963e1`, tree `3afb8cf6ffc0cf2150b12c3e3a13a31d009215f2`, existing `integration/g0-g1-reconcile-2026-10-18`: G1 native/runtime+environment41547084595, G041547084637 and B1 compatibility41547084623 all SUCCESS, attempt1. New pinned54 source/actual DB history contract preserves original41 migration identities. Native41checks prove actual Cloudflare SSR/desktop-mobile Auth UI/named runtime-target denial/unchanged public fixture/zero finance/complete bounded egress/cleanup.449protected source entries and all54migrations/75SQL/app/dependency/frozenA+B+C+C4+SEC bytes preserved within the explicit3testCIedits+5additions+source manifest. New40negative/source tests and old controls pass;97unit300expectations,0lint errors/14warnings, builds and supported complete audit{}exit0 pass.

[Result, evidence and limits](changes/c5-g1-schema/RESULT.md). The old exact41 G1 target blocker is resolved on this candidate; historical failure remains preserved. Status **Implemented → Tested for this bounded C5 subtask**; full C5 is **In Progress**, independentC6/C7 remain open. Main220fc2066b4d6254b1803b5e32919c47d60a9c7e and five originals unchanged; no merge/release/deploy/closure. This delivery changes docs/evidence only and has no new CI/runtime result.

**ONE NEXT: remaining C5 integrated stored-financial/browser/restore acceptance**, reusing existing C3/C4 harnesses with independent expected financial values, concurrency/replay/tenant+actor isolation and actual browser→API→DB on safe fresh/upgraded/nonempty restored databases. Delivered ≠ Settled. C2 fractional units already approved. Nonfinancial G1 success is not full product/financial acceptance; integration_accepted=false. Prior blocks below are historical.

---

## Current — SEC-DEP-20261102 implemented and tested, 2026-11-02

Owner authorized the specific declared-range/export-interop exception (#55/6581232804). Exact executable `552ce47b924dd90b6b8403670989eced07bb82cf`, tree `411b79dd616b75efe350274069750498c291af87`, on existing `integration/g0-g1-reconcile-2026-10-18`: six affected workflows SUCCESS; full supported audit `{}` / exit 0, normal frozen install, typecheck, 0 lint errors / 14 warnings, 97 unit / 300 expectations, both builds and actual-consumer/security/source guards passed. Official complete lock generation and 441 protected entries / all 54 migrations (75 SQL files repository-wide) / unchanged app src and frozen A+B+C4 are proven. Status **Implemented → Tested**, candidate only.

Automatic legacy G1 41492623347 still FAILED `exact41_migrations`; environment and cleanup passed. No bypass or full financial acceptance. [Final result, exact runs, evidence and limits](changes/sec-dep-20261102/IMPLEMENTATION_RESULT.md). Independent review/C5/C6/C7 remain open. Main `220fc2066b4d6254b1803b5e32919c47d60a9c7e` and five original drafts unchanged; no merge, release, deployment or closure. Specific owner authorization is not a general upgrade or scan waiver.

**ONE NEXT: C5** — reconcile legacy G1 41-target with the actual 54-migration history, then complete persisted financial, concurrency/replay, isolation, browser→API→database and restore acceptance on fresh/upgraded safe databases. C2 fractional units are already approved. This delivery changes documentation/evidence only; tests belong to exact source 552ce47, not its documentation descendant. Prior status blocks below are historical and superseded by this block.

---

## SEC-DEP-20261102 — concrete interop proposal prepared; owner exception decision required,2026-11-02

Sole claim55/6580198545; investigation base b587742231287219e9302d6af70dc128e19e25e0, main220fc206 and original five draftheads unchanged. No application/package/lock/54SQL/CI source or installed project dependency change. Existing430protected source entries and prior C4/frozenA+B admission remain unchanged. This is investigation/proposal only, not a financial or release completion.

Exact application package2b01ba68/lock6d017ff0 checked before local supportedBun1.4audit: actualexit1,twoModerate glob/minimatch records.37official archives verified,29also exact locked integrity.40consumer cases across baseline/scoped/blind/native-patch/vendor variants give37pass+3specific expected blind-override failures; actual config-array/eslintrc ESM imports require default compatibility. Actual small-tree cancellation control reproduces12post-rejection reads on lockedglob11,0on14; bounded minimatch controls verify the new expansion cap and second-phase cutoff.

Prepared exact proposal: officialglob14.0.2/minimatch11.0.1 plus1783byte Bun export-interop patch, SHA2561c2e49a5e9608bdf3b904c9f3ee62b02cc8677e46167ec9d70f117cd3dc07015. Four engine export/declaration entries change;33official engine files exact. Native patch prototype has fresh frozenBun1.2.14 install+8/8consumer boundaries+supported public-subset audit raw{}exit0. This is a33package public fixture, not the1099entry application. Pure nested rules emitv3 and fail old consumer; native patch from realv1 baseline works with explicitly verified terminal-LF normalization. Failed/fresh-baseline/hash/audit-scheduling probes retained.

Current intake explicitly forbids a global major override. This proposal crosses publisher-declared ranges and patches third-party exports locally; do not adopt it under routine continuation or reuse the earlier esbuild exception. ONE NEXT owner decision on changes/sec-dep-20261102/PROPOSAL.md. If authorized, apply that exact bounded exception, generate/review full lock, extend fail-closed SEC source admission/pin patch+installed engine bytes, and run full affected project gates. No current clean-app audit, full project compatibility, independent review or actual financial acceptance is claimed. C5/C6/C7 stay open; integration_accepted=false.

Evidence/proposal/capsule: changes/sec-dep-20261102/REPORT.md, PROPOSAL.md, proposal/minimatch@11.0.1.patch and COMPATIBILITY_INVESTIGATION.zip (88377bytes/SHA256d11121099576605b5f03dac964aabfa6ef20918db2b36bbb988ae6ceafd46f9b,72indexed files). No merge/deploy/production/newcost/newPR/closure/historyrewrite. Prior notices below are historical.

## C4 / FIN-03 — stored and browser contracts passed on candidate; audit remains blocked, 2026-11-02

Tested executable `2d8c030f2e4a86196ac854a462d66df3e4997e67`, tree `1a25a3fb049092a63b1dbf76dffa8da72c0378a1`, on existing integration/g0-g1-reconcile-2026-10-18. Main220fc206 and all five original drafts27/35/39/49/50 remain unchanged/open. C4 is Implemented+Tested within its candidate scope, not on main and not accepted as full financial/release readiness. Sole claim55/6524048529 completes this bounded implementation/verification batch.

C4 workflow41450072822 SUCCESS: fresh54 schema58 stored controls; populated54 schema59 controls; desktop/mobile × quick/normal4 recording-browser cases. Actual current hook+SDK/Auth/RPC proves lost/null committed-response recovery after process reload+31minutes, exact same key/request, one stored order/payment/stock effect, parallel replay, samekey conflict/rollback, staff/fractional/courier controls and preserved seeded rows. Both final credential-free canaries, zero unexpected IPv4/IPv6 rejects, stack/status/state/private-JSON cleanup pass. Advisor45WARN/0ERROR per stack remain unresolved. Browser transport is synthetic recording; it is not a browser-to-database end-to-end acceptance claim.

Final G0 quality41450072541/job125292807938 SUCCESS: frozenBun1.2.14, full types/lint0errors14warnings,94unit291expectations,35current callback+2history controls, B29/C18/C4-18 source mutation controls,67 containment browser cases, financial-read fixtures, both builds and source invariance. B1 compatibility41450072561 SUCCESS. All430 protected entries/all54SQL/frozenA+B and prior SECmanifest verified; package/lock/vendor unchanged. SEC41066452097 attempt2 SUCCESS on original42406 source only; it is not a final-head rerun.

Full supported Bun1.4 audit on final source FAILED with2Moderate records: glob GHSA-3g3m-2fjr-6pw4 and minimatch GHSA-g3hv-75wg-m249. No suppression/waiver or clean-current-audit claim. Original zero-step attempts and demonstrated read-fixture/cleanup/browser-observation/redundant-inventory failures remain historical and preserved. Twelve digest-verified raw ZIPs,8 complete non-native logs, safe native marker receipts, metadata and source/limits in changes/c4-sale-identity/RESULTS_20261102.md and hosted-20261102/.

ONE NEXT: focused SEC-DEP-20261102 compatibility remediation design for these new registry findings, then C5 full54-schema integrated financial/browser/restore and oldG1 exact41 target reconciliation, independentC6 and ownerC7. Read-only official metadata/consumer/export triage is prepared; latest direct parents still demand vulnerable major lines, so do not blindly override callable minimatch3/5 with object-export11 or claim publisher compatibility. No new dependency exception, package change, merge/deploy/production/newcost/PRclosure/history rewrite. integration_accepted=false. Notices below are historical and superseded where they conflict.

## C4/FIN-03 — implementation saved; local checks pass; hosted execution blocked before steps, 2026-10-30

Sole claim55/6524048529 ACTIVE/PAUSED at execution infrastructure. Executable candidate42406e869fff080d733a10ab3688d82629543c95/treea07714713214b1f5e330ad5bcc93a8f68a8c5f3b on existing integration, main220fc206 and original five Cdraft heads unchanged. Current caller now uses typed C3 idempotentRPC with explicit durable operationUUID; both sale paths retain identity, persist before outbound write, and expose scoped recovery after reload. No pending TTL/single-slot replacement or unvalidated-result clearing. Actor/environment/tenant scope, WebLock serialization, live Auth verification and validated server success protect retries. All54SQL/package/lock/frozenA+B+SECmanifest/verifiers remain exact; no new money/quantity/authorization policy.

Local35actual hook/module contracts PASS;18synthetic C4 source-admission mutation cases PASS; focusedTypeScript5.9.3 on currentdb/saleoperation/recovery with exact locked SDK2.110.5/Query5.100.1/Reacttypes PASS, syntax/lockedPrettier PASS, actual cart/payment/recovery recording-browser bundle builds. These are not full project frozen install/typecheck/lint/build or live SQL/browser acceptance. Detailed provenance/limitations in changes/c4-sale-identity/LOCAL_EVIDENCE.json.

Current hosted attempts41066452421(C4fresh54/populated54/browser),41066452343(G0),41066452195(B1),41066452097(SEC),41066452296(G1) allFAILED with9jobs/0steps/emptyrunnernames; joblog404BlobNotFound,0artifacts. Each check has2annotations, but connector rejects annotation endpoint and returns no detailed cause. Do not infer billing cause or code/assertion failure. No rerun or spending/billing config change. Local pinnedPlaywright1.62 install succeeded, but Chromiumarchive download failed invalidZIP;0browsercases ran. No localDocker/psql/Supabase runtime. No native stored acceptance and no independentreview.

ONE NEXT: inspect actual GitHub Actions run failure annotations and restore permitted runner execution, then run the already-prepared exact-source C4 native/browser/affectedCI gates and fix demonstrated failures. C4 remains unaccepted; do not advance to C5 or repeat C3/SEC completed work. C5fullfinance/restore/oldG1exact41 target reconciliation, independentC6 and ownerC7 remain open; integration_accepted=false. No merge/deploy/production/newcost/newPR/PRclosure/historyrewrite. Unknown-after-denial records remain conservatively pending; shared-browser local storage is scoped but not encrypted, and legacy unscoped drafts require explicit reconciliation. Earlier notices below are historical.

## SEC-DEP-20261029 — dependency remediation and affected G0 checks passed on candidate, 2026-10-30

Owner explicitly authorized package-name/version disclosure to npm (55/6509972254), resolving the prior automatic review blocker. Existing integration tested executable 5dcc330ee5c43cbd76b3e33f3e854ca8b009f9c7/tree7f1d37b57f31e93cfc96a9bdb38786bae1a3245d; main220fc2066b4d6254b1803b5e32919c47d60a9c7e and original five financial drafts unchanged. Official seroval1.6.11/node-server2.1.3 with generator-owned lock (2/1099records changed), unchanged age rule/vendor; no suppression/manual lock edit.

Final IntegratedG0 40967812727 SUCCESS quality+supportedBun1.4audit(raw{}actualexit0), B1compat40967812714 SUCCESS, SECcontracts40967812725 SUCCESS. Normal frozenBun1.2.14 consumer, C414identity/all54SQL/frozenA+B, B29+C18mutationtests,94unit291expectations, types/lint0errors13warnings, actual callback10+7/bridge3/clock4+2controls, browser containment/financial-readUI, both builds/source invariance pass. Earlier request-boundary40966773248/B7regressions40966773290 pass ondb4; unchanged dependency/control blobs verified, not rerun claimed. Failed AST comparison/formatter/clock harness runs and final receipts preserved in changes/sec-dep-20261029.

Only test harnesses/explicit C inventory extended for known C2; all application src/54SQL/frozenA+B/originalB verifier/tests preserved byte-exact. Full C financial/production acceptance and independent review NOT performed. Incidental originalG1runtime40966773360 FAILED old exact41_migrations contract; environment and complete cleanup passed, public artifacts retained. This remains an open integrated-C5 target/migration contract, not waived or retried unchanged. C3 legacy sale stays revoked; current UI/typeddb still needs C4 idempotent bridge. overall integration_accepted=false.

ONE NEXT: C4/FIN-03 durable unresolved sale identity and typedRPC/UI transport/outcome bridge, preserving fractions and server idempotency; then C5 integrated54schema/browser/restore acceptance, C6 independent financial/security/dependency/source review, C7 owner merge decision. No merge/deploy/production/newcost/newPR/closure/historyrewrite. Old notices below are historical.

## C3 — composed financial SQL candidate tested; current dependency audit blocks integration, 2026-10-29

C3/FIN-02 implemented and tested on existing integration source9aaadb5ee392f693fabd1dc5a92a171dd73268c7/tree1f8fcc59312f848802cc5fd55599587a831ecf30; main220fc2066b4d6254b1803b5e32919c47d60a9c7e unchanged. Original51SQL/405baseline entries and frozen A/B/C2 manifests exact; original49/50twoSQL imported byte-exact plus CLI-generated20261029044024 correction. One canonical core/legacy adapters, six direct live actor guards, raw two-decimal quantity guard and idempotency revokes preserved. No new money/courier policy or src/package/lock change.

Final native40820588171 SUCCESS both jobs: fresh25expected-red→77after; populated51seed21+53baseline6→77after54. Actual catalog/ACL/owner/config and numeric schema identical, row fingerprints retained; stored fractions/cents/replay/conflict/concurrent/rollback, safe courier/customer attachment and owner/two staff/foreign/anon/banned-old-token/bypass/table denials pass. Advisor local fail-on-error exit0:45WARN/0reportedERROR; raw reports retained, warnings unresolved. Both canary/zerounexpectedv4v6/stack/state/status cleanup pass. Compatibility40820588150 SUCCESS. Counts include setup/invariance, not coverage percentages.

Source6aea native40820179230 remains FAILED after77behaviorchecks due report-directory Permission denied; failedZIPs/log retained. Safe install600/real advisor exit correction tested on9aaa; no SQL/assertion weakening. Latest G0quality40820588138 remains FAILED frozenB identity, and fullaudit FAILED6records (3High/3Moderate in seroval1.6.7/node-server1.19.15). Neither waived; explicit C identity and dependency remediation required. Overall integration_accepted=false.

C3 is SQL candidate-only, not fixed on main. Original50 rightly revokes legacy sale; current typed db/UI needs C4 durable identity/transport/outcome bridge before product acceptance. FullC5/restore/browser/independentC6/C7 remain open; no independent review claimed. Five original C drafts unchanged/open; no merge/deploy/production/secrets/newcost/newPR/closure. Final docs publication/receipt in55/70; source-bound results in changes/c3-financial-composition/RESULT.md. Earlier notices retained history.

ONE NEXT: SEC-DEP-20261029 isolated remediation of current full-audit findings, with official metadata/interface checks and generator-owned lock/current age rule, no suppression; then C4/C5/C6/C7. Quantity choice resolved; do not ask again.

## C2 — fractional quantity candidate implemented/tested; C3 next, 2026-10-28

Owner explicitly approved partial units for weight/metres. Tested source3726567d06d2ca21c5fb0d724571bf126c74be7c on existing integration. Native40777141082all3jobs SUCCESS:69fresh,13expected-red baseline+60populated-upgrade checks, desktop/mobile actual-component controls; cleanup/zero unexpected egress. B1compatibility40777140992and audit job123129252794pass. Local18quantity+5cent controls and5synthetic actual-callback controls pass. Counts are setup/invariance/scenarios, not vulnerability totals. Raw failed/final artifacts and metadata/hashes preserved in changes/c2-fractional-quantity.

Current two-decimal quantities persist exactly through stock/sale/return/delete/concurrent writes; excess precision/nonfinite input rejects atomically. Inventory/two sale paths allow decimals; invalid drafts cannot complete stale values. Domain creation totals match existing SQL per-line cent rounding (12.50×.25→3.13), preserving stored invoice/debt/margin rules. All50originalSQL, signatures/live actor/staff checks and both frozen manifests preserved; one CLI-generated later migration.384old protected entries exact and4declared source changes; additive files pinned. Main220fc206/originalfiveCheads unchanged; no merge/deploy/production/new cost/PR closure.

IntegratedG0identity40777141124remains FAILED Protected source path set changed; never relabeled or weakened. Explicit Cmanifest/adapter and full C5/C6acceptance remain required. Firsta547native snapshotSQLfailure and earlier successes remain source-bound; no native run attributed to documentation-only descendants. No independent review/full-sale-browser/whole-C/RC/Pilot/release acceptance. Historical inconsistent balances are preserved, not auto-corrected; hostile-history preflight failure/rollback remains unexercised. Overall integration_accepted=false.

ONE NEXT: C3—forward composition of original49/50 with A+B+C2, preserving raw quantity/decimal schema/cent-policy and live actor/tenant/staff/grants, then C4and full C5. C2is Implemented+Tested on candidate only, not fixed-on-main. Final documentation/head preservation and claim handoff are recorded in55/70. Earlier notices are retained history.

## C2 — fractional quantity implemented; native validation pending, 2026-10-28

Owner explicitly requires fractional units (weight/metres), resolving C1 policy choice. Claim55/6481133997. Base5601d634, main220fc206 unchanged. Existing integration carries a bounded two-decimal candidate: exact numeric stock/item constraints without coercive typemod rounding, raw legacy-sale validation before writes, existing inventory form and both sale carts with shared quantity editor/helpers. CLI generated20261028213608_fractional_quantity_01.sql; prior50SQL/authorization/grants and unrelated source preserved. No old49/50 code imported, no C3/C4 change.

Local18 quantity cases and syntax/locked formatting pass. Current native fresh51/populated50→51/Auth/atomic return/delete/concurrency and desktop/mobile component workflows are newly wired; actual outcomes must be recorded on this source before technical acceptance. Frozen A/B manifests unchanged; explicit C2 inventory permits only3known source changes and additive files, not a historical gate waiver. No independent review/C5full finance/RC/Pilot/release acceptance. No merge/deploy/production/new cost/closure. ONE NEXT: collect current native C2 evidence and fix any demonstrated issue, then C3forward financial composition; do not ask the resolved quantity choice again. Earlier notices below remain history.

## C1 — financial reconciliation and diagnostic baseline prepared, 2026-10-28

Owner continuation «استمر حسب الخطة», sole claim55/6480449800. Accepted main220fc206 remains unchanged; existing integration receives documentation/evidence only. Original27/35/39/49/50 stay open with unchanged heads/bases. C1 inventory/caller/order reconciliation and Gate0–3 packet complete; executable financial composition and C2–C7 acceptance are NOT complete.

Source diagnosis: main50 plus original August2 produces order-dependent legacy sale and courier adapters; restore only through a later forward C3 correction preserving accepted live guards/grants. Current main UI/typeddb needs semantic integration, not whole-file replacement by old50. Actual callback9cases give5safe controls/4unsafe-boundary reproductions, including TTL/reload, pending-slot replacement and null-result clearing; synthetic transport/model, no stored DB proof.262 exact selective source records verified; not a full checkout/install/build.17original historical design/evidence Markdown blobs restored; code/test/SQL/workflow snapshots remain inert in replayZIP. No source388/50SQL/workflow/lock/formula/policy change. No new independent review or native financial acceptance.

ONE NEXT: C2 quantity contract — does the product sell whole pieces only or also fractions by weight/length? Whole units are recommended for the existing integer-stock MVP; see changes/c1-reconciliation-2026-10-28/DECISION_C2.md. Do not silently round/widen schema or infer a protected financial policy. C3/C4 technical designs and C-interface test admission are prepared. Overall integration_accepted=false; financial/concurrency/restore/Pilot/product/RC/release remain open. No merge/deploy/production/new cost/PR closure. Final publication SHA, exact preservation and claim disposition are recorded in55/70. Earlier notices below are retained history.

## PACKAGE-B — owner-authorized merge and all15 requests settled, 2026-10-28

Owner explicitly approved the concrete PR71 B merge/main-verification/coverage-settlement proposal. PR71 merged `36f99bf025341ef5dfc66b54b1cfe15ad92ffde5` with parents18700dee/086986fd; its actual tree83ccbf2dc504b4f51b1e1b3f84174b42da65862b equals the reviewed/tested086 source. All388 protected entries, both manifests and50SQL match on actual main. Postmerge Quality40764573247 SUCCESS with all actual job steps passed or normal conditional skips. Fresh exact-head ancestry verifies all15 originalBheads including sibling67; original branches/heads remain preserved.

B7 complete:71merged;56–69closed as incorporated/superseded only after actual main verification and per-request linked evidence. Open requests20→5:27/35/39/49/50, all C drafts. The completion documentation imports the exact previously reviewed immutable353 evidence capsule and retained notices, then prepends this outcome; prior notices remain full-byte suffixes. No extra native acceptance is attributed to this documentation-only checkpoint. Final publication/tree-preservation/current automatic Quality result is recorded in55/70 and changes/b7-merge-2026-10-28. Do not select old ONE NEXT notices below as current scheduling.

ONE NEXT: C1 — reconcile existing financial candidates49/50 and original27/35/39 against accepted A+B, prepare bounded intake/impact and identify one executable batch. No C implementation claim starts here. Overall integration_accepted=false; financial quantity/idempotency/concurrency/restore/Pilot/product/RC/release gates and B's documented provider/staff/rollback limits remain. Owner approval covered B merge and planned settlement only; no deployment, production data/SQL, cost or financial-policy action. Unknown protection requirements after403 were not bypassed; ordinary expected-head merge succeeded. Reversal, if separately approved, uses an additive revert of merge36f99bf (mainline1); any applied database state needs its forward compensation policy, never history rewrite or editing applied SQL.

> CURRENT — B7 technical verification complete; owner merge decision OPEN —28October2026.
> Tested PR71 source `086986fd5ab36a4718e38e7a86a84705cc6fdc7e`, tree `83ccbf2dc504b4f51b1e1b3f84174b42da65862b`. All12PR+5integration native runs SUCCESS, attempt1: fullaudit{}, frozen compatibility/types/lint/build/wire/identity388, actualentry/HTTP/sanitizer, dependency/query/resolver regressions, lifecycle441/446, signedbilling206/defaultCloudflareSSR42 and genuine180-second expiry with real212.483-second wait/81checks/35pathobservations/0refresh. Cleanup and preservedhistory receipts pass. Counts include setup/invariance;12inheritedlintwarnings/45advisorWARN remain.
> Current dependency graph patches all recorded advisories without suppression. The exact official Rollup parent has a disclosed deterministic static-default clone patch to remove its sole unused deepmerge dependency; no application/Vite/SQL/financial/business contract changes. CurrentSSR graph34modules, no recorded eager/helpercycle; earlier35count remains historical.
> PR71 stays on the actual tested086source; this separate evidence/state delivery preserves388protected tuples/bothmanifests/all50SQL and claims no extra native run. Its immutable deliverySHA and publication-review receipt are recorded in PR71 and #55/#70. All prior notices remain exact below.
> ONE NEXT: owner's explicit protected merge decision for PR71/packageB only, then actual main/content verification before settling15B requests. Main `18700dee8ecdda2e457c0aa18c4f83a81b042019` unchanged;20original requests open. C5/financial concurrency/restore/Pilot/product/RC/release/deploy/provider/staff-after-owner-closure and rollback-drill acceptance remain separate/unverified as scoped. Branch-protection reads403: requirements unknown, never bypassed. No merge, closure, deployment, production, new spending or financial-policy action.
> See changes/b7-security-refresh/RESULT.md, COVERAGE, RUNS, INDEX and scoped final review. Current review scopes and source boundaries supersede earlier pending blocker notices; earlier failed audits/comparisons/preparation and all evidence remain preserved.

> CURRENT — B5 composed acceptance and B6 independent review COMPLETE on integration only;23October2026.
> Tested source `f34f55072be5ae401e25c6cfaecd7986ff958aac`, tree `ddccd95372cb7d086d75a8c40f3939b61bbdcf42`; accepted main remains `18700dee8ecdda2e457c0aa18c4f83a81b042019`, where these B corrections are absent.
> All current native39956471869/39956471865/39956471703/39956471712 SUCCESS: composed fresh441/populated original41→50 upgrade446/signed billing206/actualCloudflareSSR42; frozen94unit/291expectations, full lint0errors/12inheritedwarnings, types/build/wire/generation,376protected/50SQL with29identity negative controls, actualentry3/NodeHTTP11/sanitizer14 and full supported audit{}.
> Actual OAuth, retained nonempty sale/payment/stock/audit history, named old/new-token REST/RPC/MCP/price refusals, scanner/entitlement controls and zero unintended egress are proved. DefaultCloudflare matching200, desktop/mobile AuthUI, exact named runtime-conflict guard, both native traces/lineage and full cleanup pass. Signed billing is handler/localSQL proof, not HTTP middleware;45advisorWARN/0ERROR remain.
> Minimal reviewed build correction only: SSR intermediate codeSplitting:false prevents the observed eager CommonJS-helper cycle; package/lock/handlers/generatedroutes/security/business/financial policies and all50SQL remain unchanged. Controlled variants preserve49public file hashes; server bytes+4,566/cold-start and deployment limits unmeasured. Failed attempts and exact-source attribution are retained.
> Independent B6: Approved for human merge within bounded package-B technical scope; no unresolved introduced Critical/High/Medium finding. Review SHA256 `6bbf070336fbc2e9673bcfa257651a6eae5724be3fb010b5c9190b8fc112ccf8`; receipt `53c19110e180345df62b4e5852f003b02a7d8c81371f39256de9b0e22cf32fff`. Current441/446/42 are named setup/behavior/invariance controls, not distinct vulnerabilities or complete product coverage. OC-EVID-02 Low historical label/count precision remains deferred documentation debt.
> ONE NEXT: B7 — prepare the existing PR71 against main with exact preserved source/coverage and checks, then the owner's concrete protected merge decision; only after authorized merge verify and settle15B requests. C5requests/product/RC/release remain separate. No merge/deploy/originalPRmutation/closure/provider/production/new spending/history rewrite occurred in B5/B6;20originaldrafts remain.
> Claim6354262307 completes/releases through final55 handoff after independent docs-only publication preservation. No native rerun is attributed to the later evidence/documentation SHA. See `changes/b5-lifecycle/RESULT.md`, COVERAGE/ARTIFACTS/RUNS/INDEX and final review. This notice supersedes older CURRENT/ONE NEXT below; their complete texts remain exact.

> CURRENT — B-DEP-IDENTITY-01 verified on integration only;23October2026.
> Exact tested source `2de022a5e50a2e1d1761bfad92344505d146a750`, tree `5ed3276420424cd5ed5536d49b269be27a46ef5b`; accepted main remains `18700dee8ecdda2e457c0aa18c4f83a81b042019`, where these B corrections are absent.
> Current native39872844085/39872844063/39872844084 all SUCCESS: frozen compatibility94unit/291expectations, full supported audit{}/exit0, types/full lint/wire/build/generation,369protected/50SQL identity with29negative controls, actual entry3/realNodeHTTP11, offline sanitizer14, current webhook4+22 and foundation/browser regressions.
> Official whole-lock patches SDK1.32.0/Hono4.13.11/launch-editor2.14.2/Vite8.1.6/DOMPurify3.4.17/ip-address10.7.4; explained Vite build graph delta, no advisory suppression or release-age exception. Handwritten MCP request limits precede existing dispatch; generated routes/auth audience/business/financial contracts remain unchanged.
> The new exact B inventory preserves frozen A/original41; all50 applied SQL anchor independently to fixed B base59c8a0c. Historical failed audits, socket reset, lazy-Request replay and webhook comparison remain preserved with explicit dispositions.
> Independent final review accepts this dependency/request-boundary/B-identity technical batch only; no unresolved introduced blocking source findings in scope. Formal whole-head verdict: Blocked pending missing evidence (B5/B6). See review/FINAL_SCOPED_REVIEW.md and FINAL_SCOPED_RECEIPT.json; final docs-only preservation is recorded externally after publication.
> Whole-head/B5/B6/B7/B/RC acceptance remains blocked pending composed runtime evidence. Prior9266G1 run39871214992 fails exact41_migrations before scenarios against B50; successful cleanup/credential scan is preserved. No new G1green or current authenticated lifecycle is claimed.
> ONE NEXT: separately claim B5 fixed-source fresh50 and populated-upgrade account/REST/RPC/MCP/server-entry acceptance, reconcile effective50 runtime assertions while preserving original41, then B6 independent review. B7 owner merge/settlement and C remain open under canonical #70/comment6263266625.
> No merge/deploy/original draft mutation/closure/provider/production/new spending/history rewrite;20 original drafts remain (B15/C5). Claim6348079134 completes/releases through final #55 handoff after publication preservation; no next execution claim is implied.
> See `changes/b-dep-identity/RESULT.md`, coverage, provenance/index and final independent review. Native evidence belongs to2de022a5; docs-only publication is source-preserved, not a new native test run. This notice supersedes older CURRENT/ONE NEXT blocks below; their full history remains unchanged.

> CURRENT — B4 / APP-02 technically accepted on integration only; delivery 2026-10-22 (native tests 2026-10-21).
> Exact executable `f3b702440a4ffd17038f3c668a2f446620a97919`, tree `6bc91e3b942dccfa5beab67b57f0c22c15b78917`; accepted main remains `18700dee8ecdda2e457c0aa18c4f83a81b042019`, where B corrections are absent.
> Native39614265434: fresh50 has206 passing controls; populated47 baseline53 reproduces old-handler failures; corrected50 has169. Frozen compatibility passes76 original tests plus22 signed-handler tests, types/lint/wire/build/generated-file invariance. Both disposable stacks are removed. Each artifact retains45 advisor WARN and0 ERROR; no clean-advisor claim.
> Independent final review accepts APP-02 only and completes the scoped B4 technical review. Formal current-head verdict: **Changes required**, because DEP-20261021 High and the preserved A source-manifest barrier remain open. No whole-B/B5/B6/RC/release acceptance.
> Current source identity358 protected paths/50SQL;349 of350 prior protected paths and all47 original SQL remain exact, with only the intended old webhook route replaced. Applied48/49 remain exact; CLI-generated50 changes only application refusal SQLSTATE40001 toP0001. Dependencies/signature helper/B2/B3 protections remain unchanged.
> ONE NEXT: separately claim dependency remediation and B source-identity reconciliation, then satisfy B5/B6 under canonical #70/comment6263266625. No suppression, manifest weakening or inherited-A waiver.
> No merge, deployment, PR closure, provider call, production operation or new spending;20 original draft heads/bases remain unchanged. B4 claim #55/comment6312231207 is completed/released through the final handoff in #55; no next execution claim is implied.
> See `changes/b4-app02/RESULT.md`, `COVERAGE.md`, final native evidence and `review/FINAL_B4_REVIEW.md`. The docs-only publication SHA and independent preservation receipt are recorded in #55 after publication, without altering tested source.
> This notice supersedes older CURRENT / ONE NEXT notices below; historical evidence follows unchanged.

> CURRENT — B3 / AC-02 runtime verified on integration only, 2026-10-21.
> Exact executable `117f59289a01c56aeb764be27acfbb45663ec439`; accepted main remains `18700dee8ecdda2e457c0aa18c4f83a81b042019`, where B2/B3 are absent.
> Native39568502042: fresh47 has240 passing controls; populated46 baseline52 reproduces client trial/billing writes and entitlement-helper bypass; corrected47 has211 passing controls. Existing346 protected paths and46SQL are exact; current350/47. Legitimate onboarding/settings/default14day trial and trusted service rights remain supported.
> Independent scoped review accepts AC-02 and completes B3 technical review. Formal current-head merge outcome: Changes required due to DEP-20261021 High; no package-B merge/RC approval.
> General merge blocker DEP-20261021: current G0 full audit exits1 with8 distinct advisories/3 High on unchanged dependencies. The old A manifest also rejects the B protected-source superset. No audit/identity waiver or whole-B/RC acceptance; B4/B5/B6/B7 remain open.
> ONE NEXT: B4 / APP-02 subscription-event persistence acknowledgment, no real provider calls. Resolve current dependency findings and source-identity reconciliation before B5/B6 final acceptance.
> No merge, deployment, new/closed PR or production action;20 original draft PR heads/bases remain unchanged. Claim #55/comment6311099521 is completed/released at final handoff; no new execution claim implied.
> See `changes/b3-ac02/RESULT.md`, `COVERAGE.md`, `DEPENDENCY_AUDIT_BLOCKER.md`, native receipts and independent review.
> This notice supersedes older CURRENT / ONE NEXT notices below; historical evidence follows unchanged.

> CURRENT — B2 / AC-01 corrected on the integration candidate, 2026-10-20.
> Exact executable source `7a4fb5811c35a053109860c3155074087b930489`; accepted main remains `18700dee8ecdda2e457c0aa18c4f83a81b042019`, where this correction is absent.
> Final native fresh46:95 checks; populated45-to46 upgrade:48 baseline controls reproduce the old bypass and59 corrected-state checks pass. All original B1 paths and45 SQL remain byte/mode exact.
> Independent scope is AC-01 only; B3/B4/B5/B6/B7 and the owner merge decision remain open. Early Medium B2-EVID-UPLOAD-01 is corrected; original failure and its review remain preserved.
> ONE NEXT: B3 / AC-02 — protect client INSERT/UPDATE trial/billing fields while preserving legitimate onboarding/settings and the existing business policy.
> See `changes/b2-ac01/RESULT.md` and its coverage/native/review packet. No B merge, deployment or PR closure occurred;20 requests remain open.
> This notice supersedes every older CURRENT / ONE NEXT notice below; historical A/B1 material follows unchanged.

> CURRENT — B1 composition complete, 2026-10-20.
> Accepted A remains on main `18700dee8ecdda2e457c0aa18c4f83a81b042019`. B is staged for review only.
> This notice supersedes older ONE NEXT notices below and in imported B documents.
> Scope: compose PR56–71 plus sibling67 without losing A; preserve all41 original migrations and four exact B additions.
> B2 AC-01, B3 AC-02 and B4 APP-02 corrections remain pending, followed by B5 lifecycle validation and B6 independent acceptance review.
> No B merge, deployment, production operation or PR closure is authorized by this composition step.
> ONE NEXT: B2 / AC-01 — scope the privileged security scan correction and verify regular-user denial with admin/service positive controls.
> Native frozen composition run39452262035 passed76 unit tests, original wire regression and build; lifecycle acceptance remains pending.
> See `changes/b1-composition/RESULT.md` and `changes/b1-composition/INTAKE.md`; the full original B71 document is archived beside it as `historical-B71-PROJECT_STATE.md`. Existing A history follows unchanged.

## FOUNDATION-A — merged on main and all8 requests settled, 2026-10-20

Owner explicitly approved the A8 merge. PR72 actual merge0c138a970a03d00084631f1fe51fd3713c424874 has the exact reviewed ad73a947 tree8aaf45565280e7c1761696cd9193780ecd36cb63. Post-merge main Quality39448069522 SUCCESS. All288 protected blobs/modes, manifest/41SQL,28original documents,18PR48paths,78acceptance files/77index hashes and51–54ancestry verified on main before closure. Native G0/G1 on tested source51 and all five final PR workflows remain correctly attributed. Main now contains the bounded accepted A fixes; this is not whole-product acceptance.

A8 complete:72merged;51automatically recognized merged via72;32/33/48/52/53/54closed with main-coverage evidence and replacement links. Open PRs28→20: B15 and C5. Branches/history preserved. Actual merge/coverage/ancestry/settlement receipts are in docs/foundation-a-merge-2026-10-20. This follow-up completion checkpoint changes documentation only; final publication and automatic Quality results are recorded in55/70, with protected source identities unchanged from the merge.

ONE NEXT: B1 under the existing70/comment6263266625 plan — reconcile account/permission/subscription chain56–71 above accepted A, explicitly inspect sibling67 and preserve A guards, using existing71 as representative. No B implementation claim begins in this completion record. B/C, account/billing/webhook and financial/populated/concurrency/restore/Pilot/release gates remain open; integration_accepted=false for the overall project. No deployment/production/cost/policy action occurred; further protected merge/deploy decisions remain with the owner. Earlier A8-pending blocks below are retained history.

## FOUNDATION-A — final source51 tested and reviewed; A8 owner decision, 2026-10-20

Final protected candidate51b09a6f33a672704f8424cbf2bbed7a2be682ca/tree923cd6035c5ee102e159e8035d520ba7e6fd1a3f. Native G0run39444611013 and G1run39444611354 attempt1 SUCCESS: full audit{}, frozen/typecheck/full lint/build/generation,43read,10Chromium,40G1,288source blobs/41SQL,22stable table fingerprints and complete cleanup. Independent supplemental review: Approved for human merge within A; see docs/foundation-a-acceptance-2026-10-20/review-ESBUILD_LIFECYCLE_REVIEW.md. Earlier421 acceptance remains historical, not relabeled.

Final A8 preparation exposed historical esbuild proof39396201730 failing at its whole-package-manifest baseline on c789; scripts alone differ from original73e133, lock/dependencies remain identical. Source51 changes only that protected workflow and its manifest hash: manual historical proof, checkout fixed to73e133, all assertions/security/Windows/compatibility/audit unchanged. The failure stays failed; no new Windows runtime on51 is claimed. Current integrated gates remain and were actually rerun on51 by automatic source pushes. The app/tests/package/lock/all41SQL are unchanged from421.

Existing integration branch and existing PR72/main represent A. Final documentation publication, exact preserved-source check and current automatic PR Quality are recorded in55/70/PR72. Canonical repo naderalhaje097070-sudo/simple-store-aid; main43d6edb unchanged;28PRs open/none closed or merged. Source51 full main delta865paths/153outside evidence/state; documentation descendants add evidence only. Coverage/28original design docs/PR48matrix7exact11successor retained.

ONE NEXT: owner A8 merge decision for PR72/package A only, after final PR checks and independent documentation preservation confirmation. Then verify accepted coverage on main before settling8requests and proceeding to B. integration_accepted=false for the whole project; B/C and release/production/Pilot remain unaccepted. No merge/deploy/closure/production/cost/policy action is authorized by the review itself. Nothing is claimed fixed on main.

## FOUNDATION-A — tested source and focused review; owner A8 decision pending, 2026-10-20

Canonical repository: naderalhaje097070-sudo/simple-store-aid. Existing integration/g0-g1-reconcile-2026-10-18 and existing PR72 represent package A (#32/#33/#48/#51/#52/#53/#54/#72). The approved A/B/C plan is #70/comment6263266625. Executable acceptance source421774f4bb2f6e541be8ca03faf3714e7c81bab8; documentation publication head is recorded in #55/#70/PR72. main43d6edbccb66fb06ce0fcb93734ad59532d1aeae is unchanged. Nothing is claimed fixed on main.

A1–A6 source/evidence requirements passed. Actual native G0run39393958554: frozen install, supported full audit, full lint/typecheck, 66unit, 16identity, 10callback, 43read, 13trial, 4clock, 6changed-lint controls, Chromium10/10, 67transport controls, two real builds and tracked-source invariance. Native G1run39393958506:40/40, exact SSR/Auth environment assertions,22stable table fingerprints, credential scan and cleanup. Actual stored close_day run39391279328 used fabb481, three timezone fixtures, nonempty disposable data, authenticated SQL/upsert/source-table preservation and cleanup. Final421 preserves both actual arithmetic memo bodies and all41SQL byte-for-byte; independent final-memo/stored-fixture replay3/3 bridges that evidence. SQL was not rerun on421; broader financial concurrency/populated-upgrade/REST transport remains C.

A7 independently reproduced and verified repairs for leading-dash ESLint option injection (636afcb), unavailable timezone settings yielding healthy daily zeros/close (a445808), and the dependent Pilot RangeError (421774f). Scoped final source verdict: Approved for human merge within A. Original Changes required evidence remains preserved. Documentation capsule16c0a586 contains57 evidence files plus28 byte-identical original design documents from32/33; final documentation preservation review is linked in docs/foundation-a-acceptance-2026-10-20. The288 protected source blobs, unchanged manifest and41original migrations are the acceptance boundary; documentation-only descendants do not claim native runs that did not occur.

A5/A8 coverage: PR48's18paths have7exact and11explained reconciliations;51→52→53→54→72 ancestry is preserved. Historical32/33 financial acceptance proposals remain tracked under C5 rather than being declared implemented. PR_COVERAGE.md records every A request and its conditional disposition. No merge/deploy/closure/production/new spending;28PRs remain open at this checkpoint. A8 preparation uses the existing72 branch via fast-forward and base main; no new PR, force-push or rewritten history.

ONE NEXT: owner A8 merge decision for PR72/package A only, after its current automatic Quality result and final docs identity check. Only after explicit permission and verified merge to main may the eight coverage rows be settled and superseded requests closed; then begin B. integration_accepted=false for the overall project; B/C, account lifecycle/billing/webhook and finance/quantity/migration/idempotency/populated/concurrency/restore/Pilot acceptance remain open. No release approval is inferred.

## FOUNDATION-A — implementation preserved; acceptance pending, 2026-10-19

Canonical repository naderalhaje097070-sudo/simple-store-aid; existing integration/g0-g1-reconcile-2026-10-18. Owner continuation after stalled Work session recovered APP-01 and completed bounded APP-01/APP-03/APP-04/CI-1 source candidates. Final acceptance source fabb481836f2f79d8feeda5e407147a66b76ea25; source commits f72b452,5526025,d706b110,f44972c9 plus acceptance wiring/snapshot. Original72/main remain unchanged;28PRs open,0closed/merged in cleanup.

Actual local: APP34/34,trial13/13,clock4/4,Git/ESLint5/5,identity16/16,callback10 and two unchanged financial memo bodies. Typecheck/changed-source lint pass on available local tooling. Native G0/G1 final-source runs39281934875/39281934868 queued without runner/steps at checkpoint; old823results are historical. Browser install403blocked;8browser cases wired in CI, not locally executed. Local build exit0 is not locked-native/invariance proof: available esbuild differs from lock and generator reordered routeTree, which was not published. No stored isolated close-day result comparison or fresh independent A7review.

Report/impact/review request/failure and success receipts: docs/foundation-a-2026-10-19. Snapshot288protected blobs/41originalSQL; dependencies/SQL/RPC/formulas/providers unchanged. New snapshot pins identity only, not independent approval. Outcome Blocked pending missing evidence; integration_accepted=false. No merge/deploy/production, PR creation/closure, history rewrite or cost configuration.

ONE NEXT: A6 final-source acceptance evidence on fabb481, then A7independent review and owner A8decision before B. The implementation claim is handed off without hidden file ownership; continuation must freshly verify head/claims. The approved A/B/C checklist70/6263266625 remains authoritative; do not restart triage or expand to B/C before A acceptance.

## REVIEW-ALL — independent review completed, 2026-10-19

Owner requested review of previous work; read-only claim55/6262477661. Three fresh independent reviewers covered application/contracts, CI/source/generation/trace, and the account chain. The lead reviewed financial49/50 and dependencies; two financial source findings received an additional independent challenge. All28open PR relationships were reconciled. Reviewed sources: foundation823cbcaf/docs1028441558; account final71/7f74b704; financial49/3106b471→50/193412a0. These remain separate unmerged candidates.

**Gate6 outcome: Changes required.** Five High and five Medium findings after deduplication. High: APP-01 failed financial reads become healthy zeros; APP-02 webhook persistence errors return200 (before paid billing); FIN-01 fractional quantity/integer stock mismatch; FIN-02 October59 overwrites49's guarded courier adapter in composition; FIN-03 unresolved50sale retry silently receives a new key after30minutes. Medium: missing trial projection, stale day-close timezone memo, scanner admin bypass, owner-writable billing/trial fields, and CI diff-error masking. Exact scope, severity, reproduction, fix and limits: docs/integration-g0-g1/reviews/2026-10-19.

No newly confirmed executable defect was found in the latest integration delta. Independent reviewers corroborated279protected blobs,41original SQL files,9generated hashes and exact native G0/G1 results/ZIP digests; they replayed focused offline tests and actual app callbacks. Account source/catalog checks and45migration identities passed. Financial counterexamples are source/fixture evidence, not new persisted SQL or production results. Direct financial DML bypass and unconditional duplicate-integer-SKU overselling claims were rejected/not proven by effective revokes/checks. Earlier40/40G1 remains valid on823; earlier39/40 remains failed.

No app, SQL, dependency, lock, permission, migration, original PR/main or production change occurred in this review. No native CI/browser/DB/Auth/crypto/provider/full-financial suite was rerun. Reports/evidence/state only; no new PR, closure, merge or deployment. Gate6 review is completed with changes required, not approval for human merge. integration_accepted=false; no RC/Pilot/release acceptance.

**ONE NEXT: FIN-READ-FAIL-CLOSED-01** for APP-01, using NEXT_TASK.md. Preserve financial query loading/error/completeness and known cached amounts; do not change formulas, RPCs, SQL, providers or dependencies. Other findings remain open. Quantity/trial/business-policy and protected merge/deploy decisions remain with the owner. This block supersedes prior ONE NEXT selections; historical records remain below. Final55/70handoff records the review publication head and claim closure.

## INTEGRATION-RESUME — G0/G1 foundation candidate, 2026-10-18

Standing owner authorization/claim55/6255004200. Isolated branch integration/g0-g1-reconcile-2026-10-18; executable823cbcaf4a83ae8b4bea44e314df4c1215a9ba3b/tree296028d452d6a18c9058c9069cd15d9d969fc0c7. OriginalDraft72 remains6da4dad, base54 remains57fb508b, main43d6edb unchanged. No originalPR/branch update/closure/newPR/merge/deploy.

NativeG0 run39172903511 SUCCESS: measured full lint567errors/13warnings→0errors/13visible warnings, supported fullaudit raw{} exit0 on unchanged72lock, typecheck66unit174expect,8wrapper/67dummybrowser, two real builds and tracked-source invariance;279exact protected blobs/original41SQL before/after and16failclosed fixtures. Nine emitted-runtime files/10actual callback scenarios preserve same client/RPC/payload/results except two explicit null TypeError diagnostics and aliases; no DB/provider call in that proof. Stored invoice product reference truthfully nullable; new-sale item remainsstring. Known9generated outputs use explicit pinned hash/formatter postprocessing after successful realbuild; unknown output fails, no upstreamgenerator modification or gitreset masking.

Affected nativeG1 run39172903470 SUCCESS40/40 on same823cbcaf: actual localCloudflare-emulatedSSR/Auth desktop/mobile, exact named mismatch500 (not generic500 acceptance), nativecounters IPv41→1/IPv60→0, complete traces/no unmapped nonloopback task/no readfailure,22stabletable fingerprints/sevenemptyfinancialtables/secretsquarantine/cleanup4/4. Earlier44df8e8/run39171846934 FAILED39/40 remainsfailed; exact historical readfailure unknown. Independently reproduced observer defect corrected by live-task enumeration;10fixtures+9privacytests+actual nativepointer-only tracer pass; localptrace denied/notpassed. Terminal observation does not fabricate attribution or hide live unreadable identity.

Report, exact60path delta, consolidated8impactdocs, reviewrequest, native excerpts and durable sanitized failure/success receipts in docs/integration-g0-g1. This is source-snapshot label reviewed_integrated_source, not fresh independent approval. Gate6 independent review NOT performed. KnownG2account-chain/preissuedbannedJWT issue,49/50financial and August/OctoberRPC collision, populatedupgrade/concurrency/restore/production/Pilot remain NOTaccepted; integration_accepted=false. All historical evidence retained.

ONE NEXT: fresh independent review of exact823cbcaf and inherited72 scope via REVIEW_REQUEST.md, before any protected merge proposal. This checkpoint supersedes older scheduling below. Routine implementation is paused at this review boundary; final55/70handoff records claim disposition/publication head. Documentation-only publication after823cbcaf does not claim final-head CI.

## G0-LINT-FORMAT-03 — ten-file candidate, 2026-10-18

Owner-authorized existing Draft72 batch from3b4a312, sole claim55/6249300481. Source8916bec5ed6f14159b9323d860ee388b3b485a27/treefe63a2de6f1c17c442247a66250b47975c96d613. Saved ranking reused; current accepted-ten lint117formatter→0,0othererrors/0warnings. Initial guide23 excluded after diagnostic JSX-cooking proof failure and never modified; next eligible onboarding7 replaces it. Initial candidate133 is not final117 or global. Baseline provenance is nine actual original records+one actual replacement pre-format CLI record; failed first proof/excluded-guide lint retained.

Exact pinned formatter/source-types/runtime/comments/meaningfulJSX/idempotence proof and one independent nine-control batch review pass; inherited suppressions2+2 identical, not newly accepted. Local frozen/typecheck/acceptedlint/diff check PASS. Existing native Quality39123211326 attempt1/job117662896770 SUCCESS on8916bec5, all19step metadata successful. One raw-log download failed at redirected productionresultssa1.blob.core.windows.net (exit1,0bytes, no exactHTTPstatus established); no native counts/log-checkout claim or rerun. Current synthetic mergec4f6a7bf tree equals tested source; not actual merge. No logic/types/Hooks/dependency/lock/esbuild/config/rules/ignores/generated/tests/workflow/app/earlier FORMAT-02/guide/SQL changes.

Report/table/archived evidence/exclusion/review/rollback in docs/g0-lint-format-03; intake/impact in changes/g0-lint-format-03. Final docs head and linked70/55handoff/claimclosure recorded there; after-source delta docs/evidence/state only, no native final-doc-head run. Additive restore only accepted ten paths from3b4a312 to withdraw, preserving all earlier fixes. Reachedten accepted; lower saved candidates not exhausted or newly measured. Remaining guide proof/mixed rules/Hook warnings/inherited suppressions/generated/.cjs and G0/integration/release gates stay open. ONE NEXT is planning remaining bounded G0 disposition, stable-source identity/affectedG1 after cleanup; no expansion/securityhistorical/audit/G1/merge/deploy. This checkpoint supersedes older scheduling below.

## G0-LINT-FORMAT-02 — five-file candidate, 2026-10-18

Owner-authorized batch froma9915102, sole claim55/6248999708. Source dcd3688de41cd3aef422eb22792566c9b9434d10/tree dd30692bee4d8fde052f35794415488c9854ced3. Saved FORMAT-01 handwritten ranking reused; fresh selected-file ESLint: platform-admin62/Pilot37/Home33/Inventory29/Couriers25, total186→0formatter errors and0othererrors/0warnings. No new repository-wide count. Higher mixed-rule files/app.tsx/generated excluded; all five selected files passed proof.

Exact locked Prettier3.8.3 output only; source/types/runtime/meaningful JSX/comments comparison and one independent batch review pass. Existing suppressed diagnostics5+6 remain identical, no new/wider suppression. Local frozen/typecheck/targetedlint/diff check PASS. Existing unchanged Quality39121437943 attempt1/job117657692664 SUCCESS on source dcd3688; every19 step metadata successful. One raw-log download failed at redirected results-receiver.actions.githubusercontent.com (exit1; exactHTTPstatus unestablished); no native test-count/log-checkout claim or job rerun. Current synthetic merge8c2a304f tree equals tested source; not actual merge. No tests/workflow/logic/type/Hook/dependency/lock/esbuild/rules/config/generated/app.tsx/SQL changes.

Evidence/report/independent review/rollback: docs/g0-lint-format-02; intake/impact: changes/g0-lint-format-02. Final docs head, linked delivery and claim closure are recorded in55/70; after-source delta docs/evidence/checkpoints only, no native docs-head rerun claimed. Restore only five table files additively froma9915102 to withdraw, retaining prior security and missing-customer fix. Candidate only; G0/.cjs/generated/other rules/integration remain open. ONE NEXT: planning remaining bounded lint, then stable-source identity/affectedG1; no expansion, historicalsecurity/audit/G1, merge/deploy. This checkpoint supersedes older scheduling below.

## APP-DEBT-MISSING-CUSTOMER-01 — bounded UI candidate, 2026-10-18

Owner-authorized PR72 UI repair from42ef3866; executable source82623c7189de21c0a03c5e4b3b6539ff5c74320e/treecdcd9d3ecc16785fa578a7afefe24c6cb6e58431; appblob6c73cdc377a9bbf9f2566ff5570b925c0af115ff. Missing customer rows retain debt60 and show real query loading/unavailable state; invalid clicks return without navigation. Details use selected customer ID to retain known invoices/amounts through metadata disappearance, with status/Back and invalid collection blocked. No financial formulas/data calls/RPC/SQL/permissions/dependency/lock/esbuild exception/Hook dependency/rules/generated-source changes.

Actual original React/Chromium reproduction retained. New local component regression9/9 and independent9/9 pass with zero page errors/network attempts; existing typecheck/changedlint0errors1knownuseMemowarning/66unit174expect/8wrapper/67containment/twoisolatedbuilds/generationinvariance pass. Original frozen install succeeds after verified cache population; Python tooling is pinned, local system Chromium override documented. Existing hosted Quality39120188797/attempt1/job117654045458 SUCCESS on82623c7; every required step metadata successful. Raw native log download blocked403 at storage host: native counts/exact checkout not claimed from inaccessible logs. Current synthetic merge3e122695 tree equals tested source; not actual merge. Independent focused review found no introduced blocker in scope; full authenticated/backend/write journeys unverified.

API initially blocked; owner supplied current55/70 status and local authorization. Actual API access later restored and full current claims/head reconciled before sole claim55/6248860942 and fast-forward push to existing same Draft72. Final documentation head and linked delivery/claim closure are recorded in55/70. Reports/reproduction/raw local logs/hosted metadata/review/rollback: docs/app-debt-missing-customer-01; intake/impact: changes/app-debt-missing-customer-01. After-test delta documentation/evidence/checkpoints only; no native final-doc-head rerun claimed.

Candidate behavior repaired/tested, not fixed on main or release-approved. G0/integration remain open; no G1/historical security/audit/merge/deploy. .cjs coverage and remaining lint stay separate. Unavailable invoice-read handling is a separate existing risk. ONE NEXT returns to planning remaining bounded G0 lint; source identity/affectedG1 reconciliation follows stable cleanup. This checkpoint supersedes older scheduling below; preserve historical records.

## G0-APP-LINT-01 — bounded app lint candidate, 2026-10-17

Owner-approved existing PR72 batch; intake8e1fdf62, sole claim55/6241778855. Tested executable source `e58bc5db7e09defe9a07011ae712c484d5778301`, tree `e8cb804c0f24145673a4a49ddc405efa011df302`, appblob `de992dbc7837877364ff32db0887bec92bc04b2e`. Actual file-only diagnostics17errors(16any+1expression)/1warning ->0errors/1warning; tenantTz useMemo warning deliberately unchanged. Types derive from AppCtx and actual hooks/CreateSaleInput/LucideIcon; no added coercive assertion or suppression. Set conditional becomes equivalent if/else; error optional-property receiver preserved with unknown narrowing. No formulas/data calls/RPC payload/Hook dependency change.

Unchanged Quality [39072945731](https://github.com/naderalhaje097070-sudo/simple-store-aid/actions/runs/39072945731) attempt1 SUCCESS: frozen1.2.14/typecheck/changedlint0errors1warning/66unit174expect/8offlinewrapper/67dummybrowser0failures/twoisolatedbuilds/trackedgenerationinvariance. Synthetic checkout4691f1c tree exactly equals tested source; no actual merge. Independent source/contract/34callback/5negativeASTcontrol review is saved under docs/g0-app-lint-01; no independent second native build/browser/DB run claimed.

Separate inherited Medium issue: debt row customer lookup can be undefined; click still fails TypeError before setter/navigation, now explicit and with clarified message. No silent row removal/fallback/nonnull assertion, underlying behavior **not fixed**; separate loading/missing-customer design/regression task required. Existing shared type looseness remains outside scope. Full-repo lint not remeasured; prior887 is historical before this batch, not a new count. .cjs coverage and all other lint work remain separate.

Evidence/report/rollback in docs/g0-app-lint-01 and changes/g0-app-lint-01. Final documentation commit identity in70/55/PR72; after-test delta documentation/evidence/checkpoints only, no final-doc-head native rerun claimed. Package/lock/esbuild exception/config/workflow/other source/generated/SQL/source54guard remain fixed; no G1/audit/historical advisory rerun, production, merge/deploy/newPR or billing change. Restore app.tsx alone additively from8e1fdf62 to withdraw. G0/integration/release acceptance remain open. ONE NEXT belongs to planning remaining bounded lint and the separate missing-customer issue, then final-source reconciliation/affectedG1 after source stabilizes. This checkpoint supersedes older scheduling below.

## G0-LINT-FORMAT-01 — bounded formatter candidate, 2026-10-17

Owner-approved one-file formatting on Draft72: intakeff7a0daa; preparation source6e1bb937 / post-format appblobbd154115c1e782521fe4299cc7cc558e88eafff7; published3c6d611ce3f616c2c519a3acdc2a9f743837fab2 tree059dcc3cdd4898b0ae9c463159fd6ffae97fe783 equals reconstructed preparation tree+that app. LockedPrettier3.8.3 only in src/routes/_authenticated/app.tsx. Current full lint1210→887errors,13warnings unchanged; prettier1148→825, app323→0format with17othererrors/1warning unchanged. Source/type/runtime JSX AST/comments and all other diagnostics preserved; no types/Hooks/logic/rules/ignores/dependencies/lock/esbuild exception/generated-source change.

Preparation39071094844 SUCCESS: frozen1.2.14/typecheck/66unit174expect/twoisolatedbuilds/post-generation blob invariant. Published-source Quality39071253858 **FAILS** at inherited17nonformat app errors; frozen/typecheckPASS, subsequent stepsSKIPPED. Do not credit preparation results to skipped Quality steps. First comparator failure retained. Independent focused review finds no introduced formatter blocker; broader acceptance Changes required. Full raw archives, receipts, actual logs/review/rollback: docs/g0-lint-format-01. Temporary preparation workflow retired; final metadata-only identity in70/55/PR72, no native final-doc-head run claimed.

G0/integration remain open for lint, .cjs coverage and final-source reconciliation/affectedG1 later. No historical security or liveG1 rerun; source54guard/manifest, finance/account/SQL/main/production preserved; no merge/deploy/newPR/billing change. ONE NEXT: planning selects next bounded lint batch from current inventory; stabilize cleanup before identity reconciliation/G1. Claims55/6233216181 and6233219827 close at linked final70/55 handoff; stop.

## G0-ESBUILD-COMPAT-PROOF-01 — bounded candidate tested, 2026-10-17

Owner explicitly authorized exact esbuild0.28.1 override beyond unchanged mcp-js0.20.1^0.27.0; this is project compatibility evidence, not publisher support. Start1b7a1a01; tested source73e133b25a8a5167c6730eb82cf364268ad44373/tree0704600984e277d6090d87c5d3c53777f6cf86f7. Official complete Bun1.4-generated lock8db84562 changes only esbuild+26platforms plus override; all prior security fixes/SDK/app/SQL preserved. Final delivery identity is in70/55/PR72, documentation/evidence plus one no-behavior EOF blank-line restoration in the retired SEC-CI workflow after tested source; app/graph/test bytes unchanged.

Native Windows0.27.7 baseline39025616246:5cases3PASS/2specific traversalFAIL, rawexit1/controller0. Final Windows and Linux39026053191 each5/5, clean frozen1.2.14, real resolved/native versions,57officialMCPfilehashes/wholegraph/source invariance pass. Linux3actual MCP generator/CLI contracts,4adapter/SDK contracts,11guardcontrols/affectedlint pass. Quality39026056460 SUCCESS:66unit/174expect,8stubwrapper/67dummybrowser,typecheck/changedlint/twoisolatedbuilds/post-generation sourceinvariance. Synthetic Quality checkout tree equals tested source; not actual merge. Full supported audit raw{} exit0; exactly last esbuild advisory removed/no new. Missing-rg preparation and new-fixture formatting failures retained. docs/g0-esbuild contains report/raw/source/run/review/rollback.

Targeted dependency advisory item proved on draft only. G0/integration remain open: inherited full-repo lint not accepted, liveG1 not rerun, source54 fail-closed identity guard/manifest untouched; final-source reconciliation and remaining affected runtime/transport/SSR/auth/isolation/state/counter/secrets/cleanup proof need separate packet. No finance/account/SQL/production/main/merge/deploy/fork publication or billing configuration changes. ONE NEXT is planning that remaining evidence packet; close current claim after70/55 handoff and stop.

## G0-MCP-JS-COMPAT-01 — official decision checkpoint, 2026-10-17

Completed the owner-authorized read-only version investigation using exactly one diagnostic run39011125934/attempt1/SUCCESS on56170b8792337649458c3cbb6bc1aee7a8d03bc3. Official HTTP200 metadata contains33 newer stable+48 newer prereleases; all81 requireesbuild^0.27.0 and reject published patched0.28.1/0.28.2. No compatible official candidate exists in this captured snapshot. No candidate archive/install or binary comparison was performed. docs/g0-mcp-js/REPORT.md and exact raw official-inspection.zip preserve receipts, commands, source/run/artifact identity and limits.

Project package/lock and all prior security floors remain unchanged. Diagnostic trigger and temporary scripts are retired in this delivery; normal SEC-CI workflow restored to0540e266. No Quality/G1, finance/account/SQL, main, merge/deploy or billing configuration change. Decision investigation complete; remediation/G0/integration remain blocked. ONE NEXT for planning: a separately authorized design/source-inspection packet for a narrowly scoped parent contract patch/upstream option, not broad mcp-js/SDK upgrade or silent override. Stop after55/70 handoff.

## Bounded candidate handoff — G0-NODE-SERVER-01, 2026-10-16

Owner-authorized adapter remediation on existing Draft PR72 above54, starting `5cbf198d88b0f091a30371676fb09abf92903dc8`. Authoritative tested source `15688194725fdb2c25e53d55d63cfe605295ec68`, tree `a2405b8051fbeeba6e966188369c180c7e3e57c6`. Final publication identity and sole claim55/6222380561 closure are recorded in #55/#70. This block supersedes lower scheduling; main remains43d6edbccb66fb06ce0fcb93734ad59532d1aeae.

Official npm HTTP200 metadata plus verified tarball prove fixed1.19.15 is published and installable; no major upgrade needed. SDK1.31.0 accepts its unchanged ^1.19.9 || ^2.0.5 range; adapter Node>=18.14.1, peer Hono^4 and exports unchanged. Paired1.19.15 constraints and approved complete Bun1.4-generated lock blob1a0791b4bfb849e2345d087ddfebde2c33a59f74 change only adapter/override. Hono4.13.7, qs6.16.0, DOMPurify3.4.16, Babel7.29.7, esbuild and every other graph record preserved.

Native Windows old1.19.14 baseline38951595338 executes8 cases:6PASS and exactly2 encoded-backslash prefix bypass FAIL, raw Node exit1/controller0. Source1568819 verification38952644379: actual Windows8/8 and Linux8/8; real locked SDK Node HTTP/init/list/invoke/errors, benign static/auth/HEAD/range and negative paths pass. One physical/resolved copy; frozen1.2.14, whole graph,10 actual Bun guard controls, affected lint and source invariance pass. Failed UTF8 collection, single-use SDK fixture and CRLF checkout runs remain preserved; only harness/CI were corrected, no weakened assertions or application workaround.

Quality38952653426 SUCCESS:65unit/145 expectations including4 MCP,8 stub wrapper,67 dummy browser cases, typecheck/changed lint/two approved isolated builds. Synthetic checkout tree equals tested source; no actual merge. Full supported audit removes exactly GHSA-frvp-7c67-39w9, no new/Critical/High, leaves sole esbuild Low GHSA-g7r4-m6w7-qqqr; real exit1 and Ubuntu audit jobFAIL retained. Independent review and raw proofs: docs/g0-node-server; reviewer replay scope is explicit, not independent Windows/Bun/application execution.

G0 remains open for esbuild and inherited lint; no new full-repo lint count or acceptance. No live G1 rerun or historic40/40 credit to this lock. Unchanged fail-closed source54 identity guard/manifest requires explicit reviewed reconciliation on the final source/lock plus affected runtime/transport/SSR/Auth/isolation/state/counter/secrets/cleanup proof before integration acceptance. All122 app/41 migrations/43 SQL blobs unchanged. No finance/account/production/merge/deploy/new PR/PR48 closure. Candidate Implemented/Tested only. ONE NEXT belongs to planning: choose separate remaining G0 disposition, retain G1 prerequisites, stop after #55/#70 handoff.

## Bounded candidate handoff — G0-BABEL-01, 2026-10-16

Owner-authorized Babel core remediation on existing Draft72 above54, branch test/g0-g1-acceptance-runtime-2026-10-14. Starting86d5a87bc8b38c1bd0c173a0fb28987c0291dfa0; tested source1e80a33d5f0c766c89259aad9b9db4fce2492fdd/tree4c28eb6b86369774f554f8cc1c16b097a34d813a. Final publication identity is recorded in55/70; sole claim55/6214726307 closes there. This checkpoint supersedes scheduling below; main unchanged.

Rootcore7.29.0 corrected to7.29.7 without downgrading existing nested7.29.7 copies; global pin7.29.7 is the smallest shared compatible version because TanStack parents require^7.29.7. Paired constraints and official Bun1.4-generated complete lock9d67e2d531d27fc7e5204204526e01a71bc477b6 preserve lockformat1/CI1.2.14. Generator223Babel-only path changes are hoisting/necessary resolution, zero new versions/retained metadata/non-Babel changes; exact six obsolete versions removed, five dependent adjustments justified before adoption. All Hono/qs/DOMPurify floors retained. Details docs/g0-babel/GRAPH_ANALYSIS.md.

Actual baseline18cases16PASS/2outside-rootFAIL on7.29.0, both safe7.29.7 distributions6/6. Patched6/6unique-distribution cases with all five unchanged parents sharing the same installed7.29.7; no skipped cases, four legitimate map/plain controls preserved, default inputSourceMap remains enabled. Nine Bun guard controls/frozen/graph/80parent ranges/affectedlint/sourceinvariance PASS. Audit removes exactlytargetGHSA-4x5r-pxfx-6jf8, noNew/CH, leaves node-serverModerate+esbuildLow; rawexit1/job38896279667FAIL retained. Quality38896289565SUCCESS64unit/141expect incl4MCP,8wrapper,67dummybrowser,typecheck/changedlint/two builds, synthetic tree equal to tested source.

Independent review reruns Python/static/hash/semver/Node guard-adapter/raw-evidence/log checks, not actual Bun/Babel transform/browser/DB. No new bounded engineering blocker; overall Blocked pending missing evidence. G0 remains open for two advisories/inherited lint. No G1 live rerun or old40/40 credit to this lock; unchanged source54 fail-closed identity guard requires explicit approved final-source reconciliation and affected runtime/isolation/state/counter/secrets/cleanup proof before integration acceptance. All122app/41migrations/43SQL and sourcemap config unchanged; no finance/account/production/Paddle/merge/deploy/newPR/PR48closure. Candidate Implemented/Tested only. ONE NEXT: planning chooses a separate remaining G0 disposition; stop at55/70 handoff.

## Bounded candidate handoff — G0-DOMPURIFY-01, 2026-10-16

Owner-authorized DOMPurify-only candidate on existing Draft72 above54, branch test/g0-g1-acceptance-runtime-2026-10-14. Starting5623a6ea09101dfa97f36909a66d8ea3a81956f4; tested executable sourcea5edd17a420814133bba559911efb871f4b0633e/tree8d8cf609ebeadf485b5f2a3a071b81b7e35a8c33. Final publication identity is recorded in55/70; sole claim55/6202123085 closes there. This checkpoint supersedes scheduling below; main unchanged.

Paired3.4.16 constraints and complete official Bun1.4-generated lockd630ca04096a126cbeb021d083ee248085f2efea change DOMPurify only, preserving jsPDF4.2.1/optional^3.3.1, Hono4.13.7, qs6.16.0 and every other graph record. Actual installed3.4.11 browser control has5ordinaryPASS+exact5securityFAIL across3GHSA (expected-red controllerexit0); patched10/10PASS. Both graphs actually install the optional package; final all-copy/parent resolution PASS. Eight guard controls, frozen1.2.14/wholegraph/affectedlint/source-invariance PASS. Full audit removes exactly3targetIDs, noNew/CH, leaves3findings2Low/1Moderate; rawexit1 and verification38887412161FAIL retained.

Unchanged real invoice exporter creates110539-byte1-page1-imagePDF, exactfilename,UTF8,iframecleanup/network0. Independent reviewer found synthetic response encoding defect; explicit UTF8 fixed only harness, same oracle then passed; two failed archives retained. Quality38887419454SUCCESS63unit/137expect incl4MCP,8wrapper,67dummybrowser,typecheck/changedlint/two builds, synthetic tree equal to testedsource. Independent review reruns static/Python/Node codec/hash/evidence/log checks, not Bun/Playwright/DB; packet docs/g0-dompurify.

G0 remains open for Babel/node-server/esbuild and inherited lint. No G1 live rerun or old40/40 credit to this lock; unchanged fail-closed source54 identity guard requires explicit approved final-lock/source reconciliation and affected real-runtime/isolation/state/counter/secrets/cleanup proof before integration acceptance. All122app/41migrations/43SQL unchanged; no financial/account/production/Paddle/merge/deploy/newPR/PR48closure. Candidate Implemented/Tested, not Merged/Released. ONE NEXT: planning chooses a separate remaining G0 disposition, retaining G1 requirements; worker stops at55/70 handoff.

## Bounded candidate handoff — G0-QS-01, 2026-10-15

Owner-authorized qs-only candidate on existing Draft72 above54, branch test/g0-g1-acceptance-runtime-2026-10-14. Tested sourcefc6d621e955d3666ecc0e7fbc79dd402f39b3ee8; final publication identity is recorded in55/70. Starting15710d48301e4130ece09c733b1f102ade20501f; main43d6edbccb66fb06ce0fcb93734ad59532d1aeae unchanged. Sole claim55/6201151721 closes with final linked handoff. This top block supersedes scheduling below, preserving historical evidence.

Paired qs6.16.0 pins and official Bun1.4 generator-owned lockae751828a88ffb99a782cae124cb8021d1df1c45 change only qs; Express5.2.1/body-parser2.3.0/SDK/Hono/all other records unchanged. Actual6.15.3 baseline15contracts:12normalPASS/3specificadvisoryFAIL; same contracts patched15/15PASS. Includes strict comma/bracket limit, both hostile parse→stringify options, ordinary arrays/nesting/Buffer and real loopback parent parsing/resolution. All-copy stable6.x floor>=6.16 plus prior guards preserved, sixmutationcontrols PASS. Frozen/graph/affected lint/source-invariance pass; full supported audit removes exactly two targetIDs,6remaining2Moderate/4Low/noNew/CH, exit1 and38799630354FAIL retained. Quality38799635683SUCCESS62unit/133expect incl4MCP,8wrapper,67dummybrowser,two builds/typecheck; synthetic tree equals tested source. Independent review finds no new bounded engineering issue; reviewer static/Python/hash/raw-evidence replay only, not independent Bun/DB execution. Evidence/review: docs/g0-qs.

G0 remains open for six other advisories and inherited lint. No live G1 rerun; old40/40 belongs to dbc870/old lock. Source54 identity guard/manifest intentionally retained, rejecting changed package/lock/test/checkpoints until explicit reviewed baseline reconciliation and affected-runtime proof. No application/41SQL/finance/account or later-branch changes, production/customer/Paddle/merge/deploy/new PR. PR48 remains open. ONE NEXT: planning chooses the next separate G0 disposition; worker stops after55/70 handoff.

## Bounded candidate handoff — G0-HONO-01, 2026-10-15

This checkpoint supersedes scheduling below, without changing historical results. Owner-authorized Hono-only security patch on existing Draft72, branch test/g0-g1-acceptance-runtime-2026-10-14 above54. Tested source e38cf18d007ebaa6f9a9c0e314283a33960d89db; final publication identity is recorded in55/70. Main43d6edbccb66fb06ce0fcb93734ad59532d1aeae unchanged. Claim55/6199980098 closes in linked final handoff.

Paired overrides/resolutions pin Hono4.13.7; approved official Bun1.4 generator changes one package entry only, blob53af3224f706081966e756916c155a6874ce613e. Existing all-copy guard enforces stable4.x>=4.13.7; previous guards unchanged. Final verification38791526145 passed frozen Bun1.2.14/graph/five mutation cases/vendor/lint diagnostics; supported scanner1.4 audit finds eight remaining4Low/4Moderate, eight targeted IDs absent, no new/CH. Audit exit1/jobFAIL remain real. Quality38791533893 SUCCESS:61unit/129expect, four MCP fixtures, typecheck/changed lint/8wrapper/67dummy browser/two builds; synthetic tree equals tested source. Independent review found no new engineering issue in this bounded delta; overall PR Blocked pending missing evidence. Report/review/raw failures/complete audit: docs/g0-hono.

CJS measurement16+41 format errors; candidate/main app each340/1 with same messages except fix byte offsets. No broad lint fix or fresh full-repo count. G0 remains open. No live G1 rerun: old40/40 belongs to dbc870 and old lock. Legacy source54 identity guard/manifest is retained and will reject new dependency/security-test/checkpoint content; future G1 needs explicit reviewed identity reconciliation, never a silent waiver. All app/41 SQL unchanged, no later MCP/lifecycle/finance branches, production/Paddle/merge/deploy or new PR. ONE NEXT: planning selects the next separate G0 disposition; execution stops at55/70 handoff.

## Bounded handoff — G1-EGRESS-TRACE-01, 2026-10-15

Draft72 remains above54 on test/g0-g1-acceptance-runtime-2026-10-14. Tested dbc870fcc278781b650860273ac4e1116f629f85 / runtime38742289056:40/40 PASS, cleanup4/4, secrets PASS. Native IPv4 REJECT stays1 at every phase, IPv6zero. Diagnostic e3be/run38708299333 preserves+16 blocked packets and attributes Node getaddrinfo to workers.cloudflare.com via127.0.0.53:53. Pinned Miniflare source plus actual-vendor3case fixture proves optional cf metadata fetch; one official CLOUDFLARE_CF_FETCH_ENABLED=false test-env literal suppresses it. Same firewall/counters, no DNS stub or exception. Exact named mismatch+500, realSSR/Auth desktop/mobile,22table invariance, financezero/source PASS. Quality38742298220 PASS. Two precredential vendor-oracle failures remain documented, not runtime passes. All app/dependency/41SQL unchanged. Report/review/durable evidence: docs/g1-egress-trace.

Only this missing G1 portion is executed and passing; no global G0/G1/G2 or launch acceptance. G0 lint/advisories and G2 remain separate; #48 stays open. No production/Paddle/finance/account/merge/deploy. Sole claim #55/6188008835 closes at linked #55/#70 delivery. ONE NEXT belongs to planning: review bounded G1 evidence and dispose of separate G0/release blockers; no next implementation. Stop after handoff.

## Final handoff — G1-CLI-CLEANUP-01, 2026-10-15

Existing Draft72 / test/g0-g1-acceptance-runtime-2026-10-14 remains unmerged above54. Final executed source819291c85825d73854262d76d2030736470ef92b / run38702788681: all39 missing runtime checks executed,38PASS and native unexpected-outbound gateFAIL. Exact named mismatch+500,22-table invariance, financial-zero, source/credential checks and cleanup4/4 PASS. IPv4REJECT1→17, eight blocked packets per emulator startup; IPv6zero. CLI2.101.0/actionBun1.3.10 installed successfully with12 phases/120s bound; old stall's underlying cause remains unproven. Final executable Quality38702796165 SUCCESS;6cleanup+17existing fixtures PASS. Evidence/report/independent review: docs/g1-cli-cleanup. G0/G1/G2 unaccepted; #48 open. This is a documentation/evidence handoff above tested819; no executable change, merge, deployment or acceptance. ONE NEXT belongs to planning: bounded emulator startup connect/DNS attribution under the same reject firewall. Sole claim6187165138 closes only in final linked #55/#70 delivery; stop then.

## Final handoff — G1-ACCEPTANCE-REPAIR-01, 2026-10-14

Existing Draft PR72 retained; main43d6edbccb66fb06ce0fcb93734ad59532d1aeae and original48/51–54 unchanged. Tested source7d30e65c7bfb454fda4bf6bc6224e8510174c200: semantic CI17tests/6safechecks and automatic Quality PASS. Runtime38605846901 CANCELLED during CLI setup before DB/SSR; cleanup receipt3/4, process oracle failed for a user never created. No new liveSSR/after-state/native-counter acceptance. Exact reports, raw receipts and independent review: docs/g1-acceptance-repair/REPORT.md and REVIEW.md. These supersede the intake status below.

Outcome: Blocked pending missing evidence; G0/G1 unaccepted. #48 stays open without formal superseded. All application/auth/dependency/41SQL/financial contracts preserved. Delivery is metadata/evidence only above tested7d; root fingerprints updated explicitly, no executable test change or failure waiver. #55/6173791297 closes only in the final linked handoff. ONE NEXT: bounded installer diagnosis plus absent-user cleanup-oracle proof and exact SSR/after-state/counter execution; no blind version upgrade, account/financial expansion, merge or deploy.

## Current checkpoint — G1-ACCEPTANCE-REPAIR-01, 2026-10-14

Canonical repository naderalhaje097070-sudo/simple-store-aid; owner continued after G0/G1 delivery. PR72/eef73a0ad14cce993741c5880bcefc4c0ad46b0a is the starting candidate; main43d6edbccb66fb06ce0fcb93734ad59532d1aeae remains unchanged. #55/6173791297 is the single active continuation claim. Prior delivery #55/6169708623 remains valid historical failed evidence, not acceptance.

One outcome: repair the stale visual CI test contract and diagnose/complete exact named SSR denial plus after-state/native counters. Application/auth/dependencies/41migrations/financial contracts remain unchanged; original CI run body changes only for equivalent stronger semantic proof. No G0 waiver, broad lint cleanup, dependency upgrade, account chain or financial candidates. G0 remains unaccepted (1117errors/13warnings and11Moderate/5Low); existing G2 preissued-banned-JWT defect remains known. See docs/g1-acceptance-repair/INTAKE.md.

Status: bounded implementation/verification in progress, not accepted. ONE NEXT: complete affected G1 evidence and independent review, save exact SHA and handoff, then stop without merge/deploy. Historical checkpoints below are preserved.

## Current execution checkpoint — PRIMARY-ENV-001 real native runner, 2026-10-10

A capable disposable Vercel sandbox executed exact PR54 source `84c3444fcdf5fa2825809192cda5b15561c950cf`, preserving reviewed implementation0e616d0013fd72de244686f10c8de5a12488f312. All356 tracked blobs matched before and after execution. Main remains43d6edbccb66fb06ce0fcb93734ad59532d1aeae; no merge/deployment occurred.

Fresh experimental Supabase CLI2.120.0 native PostgreSQL/Auth/PostgREST stack applied all41 migrations on a non-root runner. Initial Auth users/tenants/orders were0. Bun1.2.14 frozen install, Gate4, Auth preflight,60 unit tests/125 expectations, typecheck and isolated production build passed. Existing Auth UI smoke passed on desktop1440/mobile390 with Playwright1.62.0/matching Chromium151 and strict browser containment. Screenshots and redacted logs are saved in changes/primary-env-001/native-runner; details in NATIVE_RUNNER_VERIFICATION.md. Repository CLI2.101.0/Docker workflow remains unchanged.

Actual Auth/tenant probe:22 passed checks and2 retained duplicate owner-role seed conflicts. Existing tenant trigger already created the roles; independent aggregate proves exactly2 correct rows. Own/foreign tenant metadata cases passed for both real user JWTs. No comprehensive tenant/RPC/financial acceptance is inferred.

**ENV-NATIVE-01 blocks acceptance:** banning fixtureB rejected new login400 but its previously issued JWT still read its own tenant via PostgREST200. This violates the strict disabled-account baseline; no cross-tenant exposure was observed. No account-lifecycle fix was implemented. Existing isolated write-test gates stay closed.

Final aggregates:2 Auth users/2 tenants,0 orders/products/customers. No financial harness, production access, old cloud-project restore, billing/payment change, migration edit, merge or deploy. The sandbox was stopped after retrieval; no snapshot/public route. This removes the earlier database-runtime availability blocker only. Experimental native tooling and external execution do not replace matching hosted CI, independent gate acceptance, full authorization evidence, existing security/lint/PWA blockers or remaining11Moderate/5Low findings.

ONE NEXT: independent review of this real isolation packet and a focused gated resolution of ENV-NATIVE-01, then remaining authorization/hosted evidence before financial write tests. Older checkpoints below remain historical.

## Current execution checkpoint — PRIMARY-ENV-001 runner feasibility, 2026-10-10

Source verified directly from GitHub: draft PR54 head `0e616d0013fd72de244686f10c8de5a12488f312`, base PR53 `54c930166a776828566876771efdec86a997fa53`; main remains `43d6edbccb66fb06ce0fcb93734ad59532d1aeae`. No merge/release occurred. This read-only/runtime-feasibility packet supersedes the older assumption that Docker is the only possible local runtime, without approving a toolchain change.

The old `mongezz-pr35-validation` cloud project is INACTIVE in a Free organization. Metadata does not expose pause date, schema/data provenance or exact-candidate migration compatibility. No restore, keys, SQL, backup download or cloud provisioning was performed; it is not accepted as a test target.

Current official Supabase documentation supports experimental native local stacks in CLI >=2.119.0. Downloaded scratch CLI2.120.0 was verified against the official release SHA256 and its help. A clean-environment/default-config native bootstrap failed before starting PostgreSQL: **PostgreSQL cannot be run as root**. This runtime maps only UID/GID0; both non-root transition and user-namespace probes fail. No container runtime/socket exists either. A new CLI executable alone cannot overcome these runtime restrictions; the repository CLI2.101.0 pin and application source remain unchanged.

GitHub Quality run38073032780/job114274195972 on the reviewed head is failure with runner_id0 and empty steps. No new retry was requested; current specific startup annotation remains unverified. Prior billing/quota evidence remains historical, not a new billing inspection.

Evidence: changes/primary-env-001/RUNNER_FEASIBILITY.md and runner-feasibility.json. No new unit/browser/application/database/financial test passed in this packet; preserve the previous bounded67-case evidence without promoting it to integration acceptance.

ONE NEXT: run the exact candidate on a capable disposable runner: preferably the existing Docker/CLI2.101.0 workflow once hosted capacity returns; alternatively assess CLI2.120.0 native on a supported non-root runner as an explicit experimental tooling change. Prove fresh migrations/Auth/RLS/two-tenant/disabled-user isolation and obtain its gate acceptance before financial write tests. No new cost, production access, merge or deployment.

## Current execution checkpoint — PRIMARY-ENV-001 Astra remediation, 2026-10-10

This top checkpoint supersedes the initial ENV review/capacity status below. Existing draft PR54 is extended additively; main remains43d6edbccb66fb06ce0fcb93734ad59532d1aeae. Only naderalhaje0970-droid/simple-store-aid is active.

Independent Astra review resumed and found three browser transport gaps: redirected requests escaped routing, WebSockets were unintercepted, and auth/destructive policies allowed unrelated loopback origins. The shared context guard now blocks redirects without retries, intercepts/closes WebSockets before pages, and pins the exact app/API HTTP origins. Rereview also corrected the existing font dependency with an exact offline stylesheet stub and standardized local/CI prerequisites on the production-built emulator. Screenshots use fallback fonts. No application, schema, financial or dependency change.

Actual browser evidence: original47 cases/36 failures; final67 cases/0 failures on recorded substitute Chromium153. Astra independently reproduced67 passing cases and closed the three initial findings and font compatibility defect for the reviewed source. Outcome remains **Blocked pending missing evidence**, not release/merge approval. Source fingerprints and logs are in changes/primary-env-001/remediation-evidence.json; final review in ASTRA_REVIEW_FINAL.md. Initial60 unit/125 expectations,8 wrapper/stub cases, typecheck/build evidence remains applicable to unchanged application source; changed Gate4/lint/Python/shell/YAML/diff checks passed.

No working Docker/Podman/Supabase/PostgreSQL tooling is present; the loopback fixtures are not an application/database stack. Real migration/Auth/RLS/tenant/disabled-user and financial/concurrency/rollback evidence is missing. Hosted checks still lack runner execution under the quota/spending blocker. Prior security/full-lint/PWA gates and11Moderate/5Low findings remain open. No database writes, migration, production access, merge, deployment or payment/budget change occurred.

ONE NEXT: obtain a capable isolated runner and execute the exact candidate's fresh stack/production-build Auth and tenant-isolation sequence in ISOLATED_STACK_READINESS.md, then obtain matching hosted checks and gate acceptance before financial write tests. Preserve main and current draft history.

## Historical initial ENV checkpoint — 2026-10-10

This checkpoint supersedes older scheduling below. Work continues only in naderalhaje0970-droid/simple-store-aid. main remains 43d6edbccb66fb06ce0fcb93734ad59532d1aeae. The owner authorized local ENV implementation despite hosted Actions limits; security/release acceptance gates remain open.

Prepared an isolated reconciliation candidate by reusing PR48 head31958e53438b377a9896dd0bf7e9c268c1f14aef on PR53 head54c930166a776828566876771efdec86a997fa53. Removed implicit production fallback, enforce explicit build/runtime target identity, guarded write preflights and context browser routing. Corrected privileged-public-key acceptance with before/after regression, proxy-contaminated positive fixtures with explicit proxy negatives, and page-only auth/destructive interception. Package/lock match PR53 unchanged.

Local evidence: 60/60 unit tests,125 expectations; Gate4 E1-E10 target-green; eight real server-wrapper cases with a stub entry; typecheck, changed-source lint, explicit-env build and mode-file build passed. Python/bash syntax and diff evidence are in changes/primary-env-001/VERIFICATION.md/evidence.json. Builds retain existing PWA glob/precache/chunk warnings; no offline/PWA release acceptance.

Independent Astra review was attempted but failed at usage limit before reviewing source. No independent acceptance. Hosted checks, real isolated database/browser/auth/tenant/financial execution and previous security/full-lint gates remain unverified. No database test writes, production data access, migration, merge or deployment occurred.

Billing clarification: earlier startup annotation listed payment failure OR spending limit; subsequent account inspection showed no outstanding invoice, October billed $0 and Actions budget $0 with stop-usage. A quota/spending restriction is the supported explanation, not proof of an unpaid invoice. No payment/budget changes were made. Do not repeat runnerless jobs while this remains unchanged.

ONE NEXT: independent exact-candidate ENV review when reviewer capacity is available; then close findings and obtain isolated integration/required CI evidence before financial write tests. Safe planning may continue meanwhile.

## Current execution checkpoint — PRIMARY-SEC-002, 2026-10-10

This top block supersedes older current checkpoints below. Application main still remains unmodified at `43d6edbccb66fb06ce0fcb93734ad59532d1aeae`. A second focused security candidate batch is prepared in this working tree, continuing from PRIMARY-SEC-001, and is not merged or released.

Resolved the remaining current Critical/High dependency-audit groups by pinning compatible patched transitive versions for MCP SDK, proxy address parsing, shell quoting, brace expansion, browserslist, URI/IP/YAML parsing, PostCSS, NanoID and source-map parsing. `bun audit` changed from 65 package/advisory records with 2 Critical and 33 High records to 16 records with 0 Critical and 0 High records. Remaining findings are Low/Moderate only and are not release-accepted.

Native evidence: Bun 1.3.14 frozen install passed; Bun 1.2.14 frozen install passed; typecheck passed; unit tests passed at 40/40 with 86 expectations; build passed using local Supabase fixture values; changed-file lint for the dependency guard passed; `git diff --check` passed. Hosted Quality attempts on PR53 failed before runner execution (`runner_id:0`, empty steps), so they are infrastructure evidence only. Details: `changes/primary-sec-002/VERIFICATION.md` and `evidence.json`.

Known limits: no successful hosted CI, accepted final-candidate review, application MCP/auth/tenant test, financial write test, migration, merge, or deployment ran. PRIMARY-SEC-001 acceptance blockers still apply until exact-head PR/CI/review evidence exists.

Review checkpoint (2026-10-10): draft PR #53 already exists, stacked on PR #52, with reviewed head `4a5dda42d6470ded52edfb667d582d04d2a28165`. The manifest, lock and dependency guard were matched to that remote tree by Git blob hashes. A separate source/evidence review is recorded in `changes/primary-sec-002/REVIEW.md`; outcome: Changes required. Four isolated Lovable/MCP compatibility checks passed, but they do not prove application authorization or tenant isolation. The original manual brace-expansion lock edits conflict with the generated-file rule; independent clean generation reproduces all four entries, while a full regenerated graph has broader changes that were not adopted. Hosted CI still has no executed steps; its specific cause remains unverified.

Remediation checkpoint (2026-10-10; after PR53 head `479b0cef278497d8d7d455facd4aa797aa2af30b`): replaced the manually edited lock with Bun 1.4.0 generator output starting from the verified original PR52 lock. Removed unsupported brace-expansion resolution paths and pinned the already-resolved Lovable MCP version 0.20.1. Independent regeneration produced the identical lock; retained package versions/metadata are unchanged versus the previous candidate. Generator pruning removed 30 unique optional/orphan package versions; see `changes/primary-sec-002/LOCK_REGENERATION.md`. Moved the four synthetic MCP checks into `tests/unit` so the existing Quality job includes them. Bun 1.2.14 and 1.3.14 frozen installs passed; Bun 1.2.14 ran 44/44 tests with 94 expectations; typecheck, isolated build, changed-source lint and diff check passed. Audit remains 0 Critical / 0 High / 11 Moderate / 5 Low. SEC2-R2 is remediated in the candidate, pending final review.

CI diagnosis is now proven from the signed-in GitHub run page for run `38035862590` / job `114166024458`: GitHub prevented startup because recent account payments failed or the spending limit needs increasing. The annotation does not distinguish these two conditions. No account billing or spending setting was changed. Actual hosted execution is still missing; SEC2-R1 remains an acceptance blocker.

ONE NEXT: owner resolves the GitHub Billing & plans blocker; then run required checks and independent review on the final candidate. Do not repeat runnerless jobs while billing is unchanged. PRIMARY-ENV-001 follows stable security evidence; no financial write-capable tests before isolation proof.

## Current execution checkpoint — PRIMARY-SEC-001, 2026-10-09

This top block supersedes the planning-only status below. Application main remains43d6edbccb66fb06ce0fcb93734ad59532d1aeae. A focused security candidate is prepared on sec/primary-sec-001-tanstack-2026-10-09, stacked on PR51's planning branch. It is a draft, not accepted on main or released.

Pinned compatible TanStack transport/router/plugin and Seroval1.6.7; generated lock/route tree; corrected two provider error-boundary prop annotations. Native frozen install, typecheck and isolated build pass;29/29 unit tests pass. Full lint remains1117errors/13warnings; changed-file lint fails on340pre-existing errors/1warning in app.tsx, with zero added diagnostics proven by text comparison.

Wider audit:65 package/advisory records (2Critical/33High/25Moderate/5Low),25 fewer than baseline and no new records. These are untriaged scanner reports, not proof of deployed exploitation. Hosted runners still lack usable evidence; CI Bun1.2.14 cannot enforce minimumReleaseAge and Node is unpinned. Independent review and runtime/auth/finance validation remain pending. Details and source fingerprints: changes/primary-sec-001/VERIFICATION.md and evidence.json.

ONE NEXT: PRIMARY-SEC-002, triage remaining Critical/High dependency chains and exploit conditions into focused fixes. Security gate is open; PRIMARY-ENV-001 follows. No financial write harness, migration, merge or deployment ran.

# Project State

Last reconciled: 2026-10-09 (Africa/Tripoli).

## Current state — authoritative within this review branch

- Repository: `naderalhaje0970-droid/simple-store-aid` (original Lovable project).
- Verified main: `43d6edbccb66fb06ce0fcb93734ad59532d1aeae`.
- Packet: `PRIMARY-GOV-001` — start plan pinned as documentation candidate.
- Plan: [PRIMARY_DELIVERY_PLAN.md](docs/PRIMARY_DELIVERY_PLAN.md).
- Code baseline remains a functional MVP with financial/security blockers.
- This branch contains documentation only; no runtime, dependency or DB fix is accepted.
- Historical main/PR statuses below are not current task instructions.
- No main merge, release, pilot or production-data authorization is granted by this packet.

## ONE NEXT

`PRIMARY-SEC-001`: prepare a focused TanStack dependency-security candidate.
Start by re-reading live main, applicable governance, package/lock resolution,
Lovable compatibility and open PRs. Follow the detailed four-step task and
applicable intake/safety requirements in the plan. Native verification gaps
keep the candidate blocked; no security override or unsafe environment fallback.

Following dependency: reconcile PR48/environment isolation, then financial gate
and PR49, followed by PR50/idempotency. No financial write test before isolation proof.

## Current evidence limits

Main confirmed at the SHA above; PR48/49/50 metadata re-read, all unmerged.
No application tests, database runs or dependency upgrade performed in this
documentation session. CI and independent review results belong to the actual
PR head and must be recorded separately, not inferred from earlier green runs.
Detailed audit and remaining acceptance conditions are summarized in the plan.

## Historical state — superseded scheduling, retained evidence

The following 2026-08-09 snapshot is retained verbatim as history. Its headings
such as Current stage / Immediate next task do not override the current block.
Existing financial invariants and release controls remain effective.

---

# Project State

Last updated: 2026-08-09

## Current stage

`RELEASE-BASELINE-RECON-002` — reconcile the effective `main` branch with the fixed Pilot RC1 plan before any new P0 implementation is authorized.

Reconciliation start `main`:

`a0f3b8c30743860ec0c06dd37e8e5d43b34e6c5b`

Accepted current Phase-0 baseline after human merge of PR #44:

`975a34a854c510f3da7dbe45caa9791bb0375e2d`

The current P0 Gate-4 workstreams were created from or stacked on the older governed baseline:

`983b746e5c6639dcdc5e6557381ad5619abaa046`

At reconciliation start, `main` was 11 commits ahead of that older baseline and changed five paths. Before PR #44 was merged, additional direct repository history landed. The accepted current `main` is now 21 commits ahead of the older Gate-4 baseline with net changes across nine paths:

- `.github/workflows/isolated-auth-smoke.yml`
- `.lovable/plan.md` removed/moved into a dated plan file
- `.lovable/plan/اختبار-الضغط-المتكرر-على-زر-بيع-وحفظ-الفاتورة-mobile-390px-2026-08-09.md`
- `package.json`
- `bun.lock`
- `src/features/layout/BottomNav.tsx`
- `src/routes/_authenticated/app.tsx`
- `docs/rapid-click-sale-results.md`
- `tests/e2e/rapid-click-sale.py`

The application source drift still consists of the client-side sale-save guards already classified as defense in depth. The later rapid-click files are test/planning/evidence artifacts; they do not provide server-side idempotency and are not authorized for production execution.

The project remains a Functional MVP being stabilized into a reproducible, financially safe owner-only release candidate. No pilot or production-release authorization exists yet.

## Current release freeze

Until Pilot RC1 is explicitly approved:

- no new product features enter the release critical path;
- no employee accounts, payroll, attendance, GPS, chat, commissions, multi-branch, AI, or broad analytics;
- no direct product/dependency change to `main` outside a reviewed PR path;
- no automatic merge or deploy;
- no production data/secrets are used by isolated verification;
- any Critical/High financial-correctness or tenant-isolation defect blocks pilot;
- published Lovable-linked history is not rewritten;
- applied migrations remain immutable and corrections use forward-only migrations.

## Completed / resolved

### Governance and financial design

- Governance bootstrap merged through PR #19.
- Employee-account prototype PR #17 was superseded and closed without merge.
- AUDIT-001 baseline restoration merged through PR #23.
- FIN-COURIER-001 Gates 0–3 were owner-approved and merged through PR #24.
- SEC-CI-001, SEC-ENV-001, and FIN-IDEM-001 Gates 0–3 were owner-approved on 2026-07-28; their implementation remains gated.

### OPS-GHA-001 / Issue #36

Resolved on 2026-08-01. GitHub-hosted Actions again reaches real workflow steps and logs after the monthly Actions quota reset. Remaining failures are repository/test evidence, not runner acquisition failures.

### BASELINE-RUNTIME-001 / Issue #42

Resolved by explicit human merge of PR #44 as `975a34a854c510f3da7dbe45caa9791bb0375e2d`.

Evidence sequence:

- Phase-0 PR #41 originally reached a successful isolated Supabase start, QA seed, and production build, then failed before Playwright because the generated Worker compatibility date was `2026-08-09` while the local workerd binary supported through `2026-08-08`.
- PR #43 tested a dependency rollback hypothesis and reproduced the same failure, so it was closed without merge.
- PR #44 changed one local Auth Smoke command only, passing `--compatibility-date 2026-08-08` to `wrangler dev`.
- On PR #44 exact head `7e12e9c2af64ce12fbfe09c88f52d787df44a937`, Quality, Ephemeral Financial Rules / T1–T15, and Isolated Auth UI Smoke all passed; Playwright executed successfully.
- No application logic, financial logic, dependency rollback, production access, or deployment was performed.

## Current P0 workstreams

### 1. SEC-CI-001 / Issue #29

Goal: deterministic and secret-safe release CI.

Current evidence:

- Gate-4 PR #37 is Draft and unmerged.
- SEC-CI Gate-4 policy probe reached real execution and passed.
- Standard Quality reached lint/format validation and failed on formatting in `tests/gate4/sec-ci/probe.ts`.
- Gate 4 is **NOT APPROVED**.

Required before implementation:

- reconcile the Gate-4 branch to the accepted current release baseline;
- correct test-quality failures without weakening the contract;
- prove the final stable Supabase CLI/tool pin on a real runner;
- preserve T1–T15 and Auth Smoke;
- independently review exact-head evidence;
- explicit human Gate-4 approval.

### 2. SEC-ENV-001 / Issue #30

Goal: local/CI/preview/staging must fail closed and must not silently target production Supabase.

Current evidence:

- Gate-4 PR #38 is Draft and unmerged.
- SEC-ENV Gate-4 isolation probe reached real execution and passed.
- Standard Quality reached repository validation and failed on `explicit-any`/formatting in `tests/gate4/sec-env/probe.ts`.
- Gate 4 is **NOT APPROVED**.

Approved target remains:

`MONGEZZ_DEPLOY_TARGET = local | ci | preview | staging | production`

Non-production requires explicit non-production configuration and rejects the production target. Production requires explicit production intent and explicit approved configuration. No source-code production fallback is accepted.

The newly landed `tests/e2e/rapid-click-sale.py` reinforces this requirement: its historical evidence says it used an injected owner session and could leave undeletable paid test orders. The script is not wired into an approved release gate and must not be run against production; future execution must use an isolated tenant and fail-closed environment proof.

### 3. FIN-COURIER-001 / Issue #22

Priority: P0 financial workflow blocker.

Approved business contract remains unchanged:

- direct fully paid: customer optional;
- direct debt: customer required;
- courier pending: customer optional and outside settlement;
- courier fully collected: customer optional; collected money is courier custody and becomes immediately settlement-eligible;
- courier partial/none that creates customer debt: customer required;
- courier-collected money does not enter store receipts before settlement;
- Advanced Sale is primary; Quick Sale is a secondary direct/cash/fully-paid shortcut;
- Delivered is not Settled.

Current exact-head evidence on PR #27 head `86f2b552db3ff83a9091ee2df58b7f4e547717b7`:

- Quality: GREEN;
- Ephemeral Financial Rules / T1–T15: GREEN;
- Isolated Auth UI Smoke: GREEN;
- FIN-COURIER UI contract: GREEN;
- FIN-COURIER backend contract: real execution reached the consolidated safety net and failed with exit code `3`.

This is a real Gate-4 evidence failure, not infrastructure failure. Gate 4 is **NOT APPROVED**. PR-A / PR-B / PR-C remain blocked.

The effective `main` contains client-side sale-save guards in BottomNav, Quick Sale, and PaymentSheet. The rapid-click QA artifact reports 6/6 human-style duplicate-click scenarios passed on one injected session, but this remains UI evidence only and does not alter the approved financial or idempotency contract.

### 4. FIN-IDEM-001 / Issue #31

Priority: P0 financial retry-safety blocker.

Current state:

- Gates 0–3: owner-approved.
- PR #39 is preparation/readiness only and remains dependency-blocked by the canonical FIN-COURIER sale v2.
- Current UI `saving`/`busy` guards and rapid-click results do not satisfy server-side idempotency.

Required contract:

- scope key by `tenant_id + operation + idempotency_key`;
- same key + same canonical request returns original result without a second financial effect;
- same key + different request fails deterministically;
- concurrent same-key calls commit one financial effect;
- failed transaction does not poison the key;
- replay still requires normal authorization and tenant isolation.

## Baseline drift impact

Compared with old Gate-4 baseline `983b746e5c6639dcdc5e6557381ad5619abaa046`, accepted current `main` `975a34a854c510f3da7dbe45caa9791bb0375e2d` is 21 commits ahead with nine changed paths. Material categories are:

1. client-side duplicate-click/save guards in the sale UI;
2. `@lovable.dev/vite-tanstack-config` `2.7.7` → `2.9.1` and lockfile changes;
3. planning-history relocation/update;
4. rapid-click sale QA script/results artifacts;
5. isolated Auth Smoke local-emulator compatibility-date containment merged through PR #44.

Therefore no P0 Gate-4 approval may rely solely on stale exact-head evidence. Each workstream must reconcile its relevant assumptions to the accepted release baseline and run authoritative checks on its final exact head.

Client-side duplicate-click protection remains defense-in-depth only. It does not replace `FIN-IDEM-001`.

## Fixed critical path

1. Complete `RELEASE-BASELINE-RECON-002` and human-merge it.
2. Record the resulting `main` SHA.
3. SEC-CI Gate 4 reconciliation → exact-head proof → independent review → human approval.
4. SEC-CI focused implementation → exact-head verification → human merge.
5. SEC-ENV Gate 4 reconciliation → exact-head proof → independent review → human approval.
6. SEC-ENV focused implementation → exact-head verification → human merge.
7. FIN-COURIER Gate 4 backend-failure diagnosis/reconciliation → exact-head proof → independent financial review → human approval.
8. FIN-COURIER PR-A → PR-B → PR-C, each focused and release-verified.
9. FIN-IDEM Gate 4 against canonical sale v2 → human approval → focused implementation.
10. Create one exact Pilot RC1 commit and run all financial/security/reliability/UX/recovery gates together.
11. Explicit human RC1 approval.
12. Controlled owner-only pilot with 3–5 stores.

## Financial decisions that must not change

- Sale is not Cash.
- Delivered is not Settled.
- Customer debt is not Courier custody.
- Returned orders create no customer debt and no courier custody and restore stock only through the approved return transaction.
- A customer is required only when an operation creates customer debt.
- Money explicitly recorded as collected by a courier is custody, not store cash, until settlement.
- Pending courier delivery remains outside settlement until an outcome is recorded.
- Financial writes use authorized server-side/database transactional boundaries.
- Tenant isolation is enforced server-side and with RLS.
- No UI-only control is accepted as the sole protection for financial correctness or authorization.

## Pilot scope

The first pilot remains owner-only and targets 3–5 directly supervised stores. Employee accounts remain deferred until owner-only pilot evidence is reviewed.

Pilot entry is blocked by:

- FIN-COURIER-001;
- SEC-CI-001;
- SEC-ENV-001;
- FIN-IDEM-001;
- final exact-head Pilot RC1 verification;
- explicit human release approval.

## Immediate next task

Complete exact-head checks on Phase-0 PR #41 after synchronizing its tree to accepted `main = 975a34a854c510f3da7dbe45caa9791bb0375e2d`, preserving all concurrent repository history. Then require an explicit human merge. After that merge, record the resulting `main` SHA and begin SEC-CI reconciliation from that exact baseline.

Do not begin SEC-CI implementation, SEC-ENV implementation, FIN-COURIER PR-A/B/C, FIN-IDEM implementation, pilot execution, or deployment before their stated gate is satisfied.

## Standard verification

```bash
git diff --check
bun install --frozen-lockfile
bun run typecheck
bun run lint
bun run test:unit
bun run build
```

When a change affects financial or authenticated application behavior, the appropriate isolated financial and authenticated UI suites are additionally mandatory. GitHub checks on the exact final PR head are the authoritative verification source.

