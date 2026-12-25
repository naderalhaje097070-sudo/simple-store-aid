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
Revert the commit and generate the source manifest again. No data step.

## Results
Not yet recorded in this commit.
