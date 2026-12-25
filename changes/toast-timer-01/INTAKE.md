# TOAST-TIMER-01: a message keeps its own two seconds

## Intake
- **Type and risk:** defect repair in the page, low risk. No money calculation, permission, database or dependency is involved.
- **Authority:** the owner's explicit approval, relayed by the coordinator in the Claude session, 2026-12-25: this repair first, as its own pull request, before the long lists. Local only until Gemini has reviewed the new head: no push, pull request, merge or deployment.
- **Base:** integration `dfcbc1941484024ff73fa09f49412d009ce0b6e9`, tree `f3a84afddb3149f7abaa96997a89ff674edca4df`. No branch or pull request with this name existed.
- **In scope:** `showToast` in `src/routes/_authenticated/app.tsx`, a regression test, its place in CI, the generated source manifest, records.
- **Out of scope:** the two seconds themselves, the texts, the existing money journey (`tests/c5-journey`), the other short timers of the page (copied, shared, saved marks), the long lists, everything else.

## Defect
Every message started a timer of two seconds that hides *the* message, not *its* message, and nobody stopped the one before. A second message within two seconds was hidden by the first one's timer.

Example, on the real page: an order is returned, and 1.75 s later an expense is saved. "تم تسجيل المصروف" went after 0.25 s. The expense was saved, but the person could miss the confirmation and enter it again.

The line has been there since `81c3b48` (2026-06-26) and is also on `main`.

It is the **likely**, not the proven, cause of the failed `suite (journey, upgrade)` in the first attempt of pull request 121: that job waited for this very message, right after a return. The job kept no picture of that moment. This repair does not promise that the journey can no longer fail.

## Contract
- A new message stops the timer of the one before and starts its own: 2000 ms, as before.
- One message alone, and a message that comes after the first is gone, behave as before.
- Text, colour, place and every call of `showToast` are unchanged.
- No clean-up when the page is left: a late timer then sets a state nobody shows, which does nothing, as before. Adding one would widen the change without an effect that a test could see.

## Test
`tests/toast-timer/browser.py`: the real app page, built by the unchanged builder of the money journey, with React Query and `supabase-js`. Only the server is a stub with synthetic rows; there is no database and no request leaves the page. Messages are caused by real presses: deliver or return an order, save an expense.

The page's clock is controlled and stands still unless the test moves it. Times are therefore the page's own: they do not depend on the speed of the machine, and no real waiting time was made longer. Tolerance: 30 ms.

- 7 scenarios: 5 with a message soon after another, 2 that must pass before and after the repair.
- 6 broken copies of the page: the old behaviour, a timer that is forgotten at the next drawing, only the first timer counts, no timer, 1.5 s, 3 s. Each must fail its named scenarios because of what the page did; a browser or lab error does not count.

**CI:** one step in the existing job `day-close-page`. No new workflow, job or check name. The verdict of that job requires every scenario and copy by name (`tests/day-close-wire/required.json`, only additions). No existing test, time limit or assertion was changed.

## Rollback
Before a push, drop the local branch. After a merge, revert the merge commit and generate the source manifest again. No data step.

## Results (2026-12-25, isolated, synthetic data; the author's, not an independent acceptance)
Tested commit: `e2d05647dcc2354b8727dbce3f0c279cfb4d96cb`, tree `a92627d67200b3006c6b3a5663d2e0731a7654ff`. The commit that adds this section changes Markdown only.

| Scenario: how long the later message stayed | Page of integration `dfcbc194` | Tested commit |
|---|---|---|
| A return, then an expense 1.75 s later, phone and desktop | 250 ms, fails | 2000 ms |
| A message 0.4 s after another | 1601 ms, fails | 2000 ms |
| Three messages in a row, the last | 499 ms, fails | 2000 ms |
| The same message twice, from the second | 800 ms, fails | 2000 ms |
| One message alone; a message after the first is gone | 2000 ms, passes | 2000 ms |
| **Scenarios passed** | **2 of 7** | **7 of 7** |
| **Broken copies caught** | | **6 of 6** |

Times are within 2 ms, by the page's clock. The right column holds for six full runs: four with Node 22, one with the job's Node 24.22.1, one with eight busy processes on four processors. The verdict of `day-close-page` passed on the complete evidence of that job and refuses the result of the old page.

**The money journey, unchanged, on this commit:** `suite (journey, fresh)` and `suite (journey, upgrade)` with the workflow's own commands on a new local stack each: 197 of 197 controls twice.

**The wait of that journey, repeated in real time** with a stubbed server, the expense message 1.62 to 1.94 s after that of the return, 12 runs each: it missed the message in 11 of 12 on the old page (which stayed 61 to 365 ms) and in 0 of 12 on this commit (1998 to 2002 ms). The expense was saved in all 24.

**Also passed:** unit 140, typecheck, lint (0 errors, the same 18 warnings as before), changed-file lint, generated format, identity 46, integrated 29, G1 17, B5 contract 22 and inventory, sale identity 18, release gate and its 55 tests, routing 17, verdict 24 (23 before this task), refusals 14, upgrade seed 2, the focused regressions, the server boundary 8, the financial read page 11, sign-up 56, the four sale pages without a database, browser containment 67, midnight 21 with its broken page and 15 unit controls, the Quality build, and the builds of all other broken copies.

**First failures, while the test was being written, none in the app:** the stub's token had a last part that the client could not read; the clock was set in milliseconds where seconds were meant, so the session looked expired; a press on "تأكيد" came while the page was still reading again. All were repaired in the test before the commit.

**Not run:** GitHub CI on this commit; `day-close-stack` with its real midnight, the other seven finance suites and the B5 stacks (a pull request runs the first two, the push after a merge all); Safari, Firefox, a real phone. The local stack ran without `edge-runtime`, which cannot start here.

**For the merge:** the open pull request 114 changes the same source manifest, `PROJECT_STATE.md` and `TASKS.md`. Whichever is merged second has to bring these up to date.
