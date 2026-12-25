# AUTH-SSR-FORM-01-HARNESS-FIX-01: the sign-in form test cannot pass with a leak, or without having looked

## Intake
- **Type and risk:** repair of a test tool. Medium: a leak could have been reported as a pass. Nothing that ships changes.
- **Authority:** the owner's answer to the Change Gate 0 card, relayed by the coordinator in the Claude session on 2026-12-25: "نعم، إصلاح واختبار محلي فقط". No push, comment, resolved thread, merge, deployment, Codex, cost or new library.
- **Base:** `e5551d65fe6c55a7dd7c70095851f36fa3c18149`, the head of pull request 120, tree `9ec169d1ef99ae78c16a71ab64c719c44182aa56`.
- **In scope:** `tests/auth-form/{browser.py,build.mjs,serve.mjs}`, a new `tests/auth-form/test_browser.py`, one line in the existing Quality step, the source manifest, records.
- **Out of scope:** everything under `src`, `verdict.py`, the lists of required cases, the database, permissions, other branches, the Codex condition of `MERGE_DELEGATION.md`.

## Defects
| Source | Defect | Effect before |
|---|---|---|
| Found while checking the review | The last look after a scenario found a value | the scenario stayed "passed" and the verdict accepted it |
| Thread 1 | The last look failed, or the page was closed before it | the same |
| Thread 5 | Only the first visitor was looked at | a second one could hide a leak; no scenario has two today |
| Thread 2 | One build failed | the command ended at once: other builds ran on, their copies stayed in the temporary folder, and a `broken.json` of an earlier run in the same folder stayed valid |
| Thread 3 | A reply with several `Set-Cookie` | only the last arrived; the app sends none on this page |
| Thread 6 | The page server did not start | no reason was given, and one that still ran was left running |

Thread 4 (`cpSync` does not create folders) is a false alarm: it does, and the step has run on GitHub.

## Contract
| Last look, over all visitors | Scenario | `lab_problem` | Counts for a broken copy |
|---|---|---|---|
| Nothing found, every place looked at | keeps its result | keeps | as before |
| A value was found | fails | `false` | yes |
| A look was not possible, or nobody came | fails | `true` | no |
| Both | fails | `false` | yes: the leak is certain |

- The same rule holds for the look a scenario makes itself.
- The first reason of a failure is kept and the reason of the last look is added to it. Results still hold names of places only.
- `build.mjs` accepts a new or empty folder only. It never deletes what it did not write. After a failure it starts nothing, waits for the builds that run, and empties the folder.
- The message of a server that did not start is one line without addresses and tokens; it is withheld if it holds a typed value.

## Tests
`tests/auth-form/test_browser.py`, 24 cases, about 15 seconds: the real `play()` with the real browser and `serve.mjs` on a tiny page, where pages really crash and close and passwords really reach the address; the real `build.mjs` on a tiny repository. Every row also goes through `page_caught` and the workflow's verdict. It uses the interface that the old tool has too, so the old tool fails by what it does.

It runs in the Quality step before the form is built. `tests/day-close-wire/test_verdict.py` could not hold it: that one runs before the browser is installed.

## Limits
- Someone who edits the tool and its test together can still weaken both. The source manifest makes such a change visible.
- A process that is killed from outside while it builds still leaves its temporary copy.

## Rollback
Before a push: drop the branch. After it: revert the commits. No data step, and the application is the same with or without them.

## Results (2026-12-25, isolated, synthetic data; the author's, not an independent acceptance)
Tested commit: `10056758cc3ab9f7da6bf1c9c29a4b8d07d73c79`. The commit that adds this section changes this file only.

| Check | Old tool (`e5551d6`) | Tested commit |
|---|---|---|
| `test_browser.py`, the same file | 21 of 24 fail; the 3 controls pass | 24 of 24 pass |
| A password found by the last look | scenario passed, verdict accepts | scenario failed, `lab_problem` false, verdict refuses |
| The page crashed or was closed before the last look | scenario passed, verdict accepts | scenario failed, `lab_problem` true, verdict refuses |
| The real form, as in CI | 34 of 34, 6 of 6 copies caught | the same names, three runs in a row; 0 leaks, 0 looks that were not possible |
| The form of the base `c95e22c` | 18 scenarios refused, 16 with a leak | the same 18 and 16 |

- The form ran as a restricted user that could reach only loopback, and each of the three results passed the verdict of the workflow.
- **No real leak was found.** The earlier passes of the form were not false: the results of the old tool that were kept show no found value and no failed look in a passed scenario. The detailed result of the GitHub run could not be downloaded; its log shows no found value.
- **Also passed:** unit 140, typecheck, lint of the changed files (0 errors), format, server boundary, the Quality build, the financial read page, `tests/auth-signup` 56, changed-file lint, release gate and its 55 tests, identity 46, integrated 29, G1 17, B5 contract 22, sale identity 18, verdict 22, refusals 14, upgrade seed 2.

Failed first: the first run of the new test gave 9 of 24 on the new tool. Fourteen because the new method had the name of an attribute that the tool already used for the screen size; one because the message of the page server showed a line of code in place of the error. Both were mistakes of this change, not leaks. The second run passed.

Not run: GitHub CI on this commit, the nine finance jobs, the day-close stack, B5 with its database, the form against a local Supabase stack. This change touches none of their files except the source manifest.
