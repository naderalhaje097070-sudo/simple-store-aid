# ONBOARD-FIRST-LOGIN-01: the first sign-in shows the form, and a failed read never creates a store

## Intake
- **Type and risk:** defect repair, sign-in and store creation. High impact: every new person passes here, and a wrong answer creates a second store.
- **Authority:** the coordinator's order in the Claude session, 2026-12-24: the plan of NEXT-LOCAL-01, local only. No push, pull request, merge, deployment, production, permission or payment action.
- **Base:** integration `c95e22c4bf9dfca9d1b24054944c81fdfa7bc7d4`, tree `26a58f8bf4c648f6b5fd8c93668a27f581655564`.
- **In scope:** `src/routes/_authenticated/route.tsx`, `src/routes/_authenticated/onboarding.tsx`, one shared helper, their browser test, its place in CI, the source manifest, records.
- **Out of scope:** the policy on several stores, Google sign-in, migrations, permissions, dependencies, an atomic create on the server.

## Defects
1. **Blank page.** The layout decided by `window.location`, which changes before the screen does, and nothing made it decide again. A new person saw nothing until a reload.
2. **"Could not read" was taken for "has no store".** Both files ignored the error of the reads. An owner was asked to create a store during an outage, and the press created a second one.

They are repaired together: the first alone would show the form at once to an owner during an outage.

## Contract
One rule, `src/lib/store-membership.ts`, used by both files. Two copies of it were the reason why both had the same defect.

| What the server said | Result | Screen |
|---|---|---|
| nothing yet | reading | "جاري التحميل…" |
| error, no connection, no answer in 15 seconds, profile not readable | not known | "تعذّر الوصول إلى بيانات محلك" with "إعادة المحاولة" and sign-out |
| signed in, profile without a store | no store | the form |
| signed in, profile with a store | store | the app |
| no session, or the session is refused | signed out | sign-in, as before |

- The layout decides by the screen that is shown. "No store" counts only for the screen it was read for, so after creating it is read again.
- Every press on "create" reads the user, the profile and the owned stores again. A create is sent only after all three answered and there is no store. A second press while one runs does nothing.
- If the answer of a create is lost, the next press finds the store.
- An owned store that the profile does not point to is linked, as before. If linking fails, that is now said.
- The platform page still decides for itself, also when the store is not known.
- A server in trouble (5xx, 408, 429) or a lost connection no longer sends a signed-in person to sign-in.

## Tests
`tests/first-login`: the app as Vercel gets it, its server function, the real router, Auth, REST and PostgreSQL of a disposable stack, synthetic accounts. Only network faults are injected.
- 53 scenarios. Each counts the creates sent, the stores, the owner roles and the link.
- 11 broken copies, each without one protection; each must fail its named scenarios because of what the page did.
- `build.mjs --before COMMIT` builds the two screens as they were.

**CI:** three steps in the existing job `day-close-stack`, which already has the stack, the restricted user, the browser and the verdict. No new workflow, job, check name or stack. `tests/day-close-wire/verdict.py` judges them by name from `required.json`: a missing, skipped, repeated, unlisted or failed case fails the job. That job also waits for a real midnight, so its answer can take over an hour.

## Limits
- Two devices that press at the same moment can still create two stores. Only the server can prevent that; it is a separate decision.
- If the server is silent, the page asks twice before it says so: up to 30 seconds.

## Rollback
Revert the commit. No data step.

## Found on the way, not changed
- **The password can end up in the address of the page.** `src/routes/auth.tsx` sends its form by the browser itself if "دخول" is pressed before the script has loaded, as a GET: `/auth?email=…&password=…`. The address can stay in the browser history and in server logs. Shown on the build of the base with the scripts held back; the file is the same on `main` at `249323d`. It needs its own task.
- Google sign-in answers 404 outside Lovable's hosting (NEXT-LOCAL-01).

## Results (2026-12-24, isolated, synthetic data; the author's, not an independent acceptance)
Tested commit: `221ed8a3d151804d70ee53278ed308b02ddba28b`. The commit that adds this section changes this file only.

| Check | Base (`c95e22c`, its two screens) | Tested commit |
|---|---|---|
| First sign-in without a reload, one store, one owner role: phone | 0 of 10 | 10 of 10 |
| The same, desktop | 0 of 10 | 10 of 10 |
| All browser scenarios | 10 of 53 | 53 of 53 |
| A create after a failed read (user, profile or owned stores; 503, disconnected, silent) | sent in 4 of 9 cases | 0 of 9 |
| Two presses in one tick | 2 creates | 1 |
| Broken copies caught by their named scenarios | | 11 of 11 |

- Not every failure of the base is a harmful one: with a failed user check it sent nothing, and some scenarios fail there only because the new texts do not exist. The scenarios for administrators and people without a session pass on both.
- The run used the restricted user and the three loopback ports of the CI job, and the verdict of that job: passed.
- **Also passed:** unit 140, typecheck, lint (0 errors), changed-file lint, identity 46, integrated 29, G1 17, B5 contract 22 and inventory, sale identity 18, release gate and its 55 tests, routing 17, verdict 23, refusals 14, upgrade seed 2, the focused regressions, the server boundary and the financial read page of Quality, the Quality build.

Failed first:
- The first run failed 53 of 53: the page server did not get the variables that the deployment guard wants at run time.
- The first version of "two presses" did not catch its broken copy: the first create was finished before the second press read. The reads are now held until both presses are in.
- One sign-in failed because the test typed before the page's script had loaded. That led to the finding on the address above. The test now waits for the script.
- One of 64 failed on `c32b6cd`, an earlier draft: "a refused session leads to sign-in". It did not come back in 170 repeats of that scenario. The likely cause was found in the lab: several builds in one thread gave the page file names of another build, 182 of 200 requests in a direct test. Each build now has its own thread (0 of 800), and a file of another build fails the scenario and never counts as "caught". Two full runs after that passed 64 of 64. The link to that one failure is an inference.

Not run: GitHub CI on this commit, the whole job `day-close-stack` with its midnight, the finance jobs, the B5 stacks, a real Vercel deployment, Safari or a real phone. The local stack ran without `edge-runtime`, which cannot start here, and Node 22, not the 24 of the job.
