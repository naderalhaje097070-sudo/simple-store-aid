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
