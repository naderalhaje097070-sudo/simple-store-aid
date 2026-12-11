# Launch readiness: state at RELEASE_WINDOW step 0, 2026-12-11

- **Scope:** everything checkable from the repository and CI without production access.
- **Base:** integration `102d85498df2990fa7c95e64a0b97a045a8af5e0` (#112 merged).
- **Window procedure:** `docs/reviews/RELEASE_WINDOW.md`.
- **Plan:** top of `TASKS.md`.

## A. Ready
| Item | Evidence |
|---|---|
| Dependencies: full `bun audit` = `{}` | #110 (`8e52b92`); audit success on every later head |
| Courier refusal messages | #109 (`7d7d421`): owner receipt, 13/13 |
| C7 final bundle, fence and verifiers | #108 (`2b0148b`): owner receipt, review record only |
| Late request refused over Lovable (G1, G2) | Lab `cac0a567`, 2026-12-11. `c7-final/evidence/lovable-lab-late-original/RESULT.md` |
| Window checklist | `RELEASE_WINDOW.md`: every file and fingerprint checked against `STOP_RESUME.md` |
| Governance | #107: independent exact-head security review replaces Strix |
| Required integration checks | 13/13 on each merged head (quality, compatibility, integrated-quality, audit, release-finance 9/9) |
| Release candidate #111 (integration → main) | **36/36 check runs succeeded on the final head `102d854`**, including every main-only check and `suite (journey, upgrade)` in both the PR and push contexts |
| Sign-up does not reveal existing accounts (UI) | #89; `AUTH_SIGNUP_RESULT` controls pass in release-finance |
| Backup restore of the candidate | release-finance logical restore step (#98) |

## B. Open before or at the window

| # | Item | Owner of the next action | Notes |
|---|---|---|---|
| B1 | Release PR #111 fully green on its final head | Done | **36/36 on `102d854`.** The `suite (journey, upgrade)` timeouts on `2b0148b` (twice, in #111's PR context only, a 20 s wait for the expense toast, no failed control) did not recur: it passed in both the PR and push runs on `102d854`. Diagnosed as JOURNEY-FLAKE-01 under runner load; see C5 |
| B2 | `Release gate (trusted)` fails to start (`startup_failure`, 0 jobs) | **Owner** | Seen on #111 (`9dbd17f`, `7d7d421`) and on #77. The file is unchanged since it succeeded on #80. The reason is shown only in the GitHub UI. **Needed from the owner:** open run [48839503153](https://github.com/naderalhaje097070-sudo/simple-store-aid/actions/runs/48839503153) and copy the red error line shown above the (empty) job list, or check Settings → Actions → General (allowed actions policy, workflow permissions). The main ruleset requires no checks, so this does not block the merge, but without it the gate's governance check never runs |
| B3 | Choose the window time and announce the stop on financial writes | **Owner** | `RELEASE_WINDOW.md` §0 |
| B4 | Execute `RELEASE_WINDOW.md` §1–§6 (production prechecks, C6, C7 with the fence, VERIFY, main merge, Publish, live checks) | **Owner** | Agents have no production access (CLAUDE.md) |
| B5 | PR #77 (financial-core gate rule) into main before the release merge | **Owner** | `C6C7_PLAN.md` decision 1. It lets the trusted gate judge the release with the stronger rule, so it only takes effect once B2 is fixed |

## C. Recommended for a large launch (after the window, before scaling beyond the Pilot)
| # | Finding | Why it matters | Recommendation |
|---|---|---|---|
| C1 | Database advisors: 0 errors (CI enforces `--fail-on error`), but **45 warnings, 43 of them `auth_rls_initplan`**, recorded on the candidate. `auth.uid()` appears 92 times in the migrations and is never wrapped as `(select auth.uid())` | RLS policies re-evaluate `auth.uid()` per row. This is harmless at Pilot volume and costly with large tables | A forward migration that wraps `auth.uid()` in the affected policies, with the policy logic unchanged; release-finance plus an RLS denial matrix as acceptance. Ship it as its own reviewed change after the window, not inside the fixed C6/C7 bundles |
| C2 | Branch protection: integration has none; `main-protection` has `required_status_checks: []` | Merges are gated only by agent discipline | Owner: require the 13 integration checks on integration, and `trusted-release-gate` plus quality on main (`C6C7_PLAN.md` §5; `INTEGRATION_BRANCH_PROTECTION_PREP.md`) |
| C3 | Server-side account enumeration: Supabase Auth itself returns 422/429 for existing emails | #89 hides it in the UI, but the API still reveals it | Owner: review the Supabase Auth settings (email confirmation and rate limits) in Lovable Cloud |
| C4 | C-DEFPRIV-02: 45 functions with default privileges | Planned, without approval | Schedule a reviewed batch |
| C5 | JOURNEY-FLAKE-01 | Intermittent timeouts erode trust in the gate | Diagnose the expense-stage wait with saved traces. Do not raise timeouts blindly |
| C6 | Legacy PRs #27, #35, #39, #49 and #50 | Superseded work still open | Close after the main merge, with evidence links (`C6C7_PLAN.md` decision 2) |

## D. Not verified here
- **Production state:** ledger, data volume, Auth settings and the Lovable project settings.
- **Live-site performance under load:** no load test exists in the repository.
- **The startup reason of the trusted gate:** see B2.
