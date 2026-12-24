# AUTH-SSR-FORM-01: what is typed into the sign-in form never leaves in an address

## Intake
- **Type and risk:** security repair, sign-in screen. High impact: every person passes here, and the defect exposes a password.
- **Authority:** the coordinator's order in the Claude session, 2026-12-24; local only. No push, pull request, merge, deployment, production, permission or payment action.
- **Base:** integration `c95e22c4bf9dfca9d1b24054944c81fdfa7bc7d4`, tree `26a58f8bf4c648f6b5fd8c93668a27f581655564`.
- **In scope:** the form in `src/routes/auth.tsx`, its browser test, its place in CI, the source manifest, records.
- **Out of scope:** Google sign-in, creating a store, the database, Auth settings, dependencies, the server.

## Defect
The server sends the sign-in form ready to use, before the page's script. If a person submits it then, the browser sends it itself, as a GET to the same page, with the email and the password in the address. From there they reach the browser history, the referrer of the following requests and the access log of the host. A slow connection is enough; with a script that fails or is blocked it happens every time.

A second, smaller one: a failed sign-in or sign-up wrote the whole error to the browser console. The text of an error can repeat the email.

The app has two modes, sign-in and sign-up. There is no password reset. Sign-up opens only with the script. `auth.tsx` holds the only password field in `src`.

## Contract
| Protection | What it stops |
|---|---|
| The fields and the button are disabled until the script runs | typing, Enter, click and the browser's own fill before the script: a form with a disabled button is not submitted, and disabled fields are not sent |
| No field has a `name`, at any time | a submission by the browser that happens anyway, for instance after an extension enabled the fields: a field without a name is not sent |
| Only the code of an error goes to the console | the email in an error text |

- The first two are independent: each alone keeps the values out of the address.
- **Waiting is said:** the button reads "جاري تجهيز الصفحة…". After three seconds a line advises to check the connection and reload. With JavaScript off, a message says that sign-in needs it. If the script never comes, nobody can sign in; that is the closed side.
- Password managers get `autocomplete` hints instead of names: `username`, `current-password`, `new-password`, `name`.
- With the script nothing else changes: the same requests to Auth, messages and destinations. The element ids stay.
- `method="post"` was not used: it would carry the password to the app's server, which has no use for it.

## Tests
`tests/auth-form`: the app as Vercel gets it, with its server page, on phone and desktop sizes.
- Every scenario makes a random email, name and password and looks for them in the address, the history, the address and referrer of every request, bodies sent to the app, the console and the server's access log.
- The values are never written down. Results hold names, counts and true/false; the run refuses to write a result that contains one. A screenshot is taken only with empty fields.
- 34 scenarios: before the script (Enter, click, filled by a script as the browser would, fields enabled from outside), scripts blocked, JavaScript off, early typing and then a normal sign-in, wrong and right password, sign-up, refusal, lost connection, repeated presses.
- 6 broken copies, each without a protection. Each must fail its named scenarios because of what the page did. They also show that each place that is searched can be found: `sent_to_the_app_in_a_body` exists for that reason.
- `--stack` sends sign-in and sign-up to a disposable local Supabase; without it the browser answers for Auth.
- `build.mjs --before COMMIT` builds the form as it was.

**CI:** one step in the existing job `quality`, which already has Node, the browser and the dependencies. No new workflow, job, check name or secret. `tests/day-close-wire/verdict.py` judges by name from `tests/auth-form/required.json`: a missing, skipped, repeated, unlisted or failed case fails the job. It takes about a minute. There, Auth is answered by the browser; the run with the local stack is a manual one.

`tests/auth-signup` stubs the router, so its stub gets `useHydrated`. Its 56 controls are unchanged.

## Files
| File | Why |
|---|---|
| `src/routes/auth.tsx` | the repair |
| `tests/auth-form/build.mjs`, `serve.mjs`, `browser.py`, `required.json` | the test, its broken copies, what must have run |
| `tests/auth-signup/router-stub.tsx` | the stub of the router needs the new function |
| `.github/workflows/quality.yml` | the step, and its result among the diagnostics |
| `tests/g01-acceptance/candidate-63-source.json` | the source manifest |
| `PROJECT_STATE.md`, `TASKS.md`, `DECISIONS.md`, this file | records |

## Limits
- Addresses that were already written to a history or a log stay there. Whether people signed in this way before, and what the host kept, cannot be seen from here. If the live site has the same form, its logs and the affected passwords are a question for the owner.
- Real password managers and their saving prompt were not tested, nor Safari, Firefox or a real phone.
- Someone who types before the page is ready has to type again. Before, those values were lost or sent.
- An extension that reads the page can still read what is typed.

## Merging with ONBOARD-FIRST-LOGIN-01
That branch does not change `auth.tsx` or `quality.yml`. Both change the source manifest and the three records, so the second one to be merged needs these resolved and the manifest regenerated.

## Rollback
Revert the commit. No data step. It brings the defect back.
