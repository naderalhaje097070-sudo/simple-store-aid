# Gates 5–8 evidence check and V4 candidate search, 2026-12-21

- **Requested by:** the owner (Nader), via the user, in the Claude Code session of 2026-12-21.
- **Branch:** `claude/clever-franklin-po4xee`, created from main `249323d07393fc713faf8afe6e47731ac300fa34`. Docs only. No push to main, no Publish, no production access, no secrets, no customer data, no new cost, no protection change.
- **Scope rule from the owner:** the #111 merge does not prove Publish or that the site is ready, and a lab result is not production evidence.

## 1. What was checked (read only)

| Source | Revision | Finding |
|---|---|---|
| `TASKS.md`, `PROJECT_STATE.md`, `DECISIONS.md`, `docs/reviews/RELEASE_WINDOW.md` | main `249323d` | The state files on main stop **before** the release merge. Gate 7 is shown as not started. |
| `TASKS.md`, `docs/reviews/LAUNCH_READINESS.md`, `docs/reviews/release-window-2026-12-11/RECEIPT.md` | integration `64a05e5` (#113 and #115 merged on 2026-12-12; not in main) | The receipt records §1–§4 as reported by the owner's Claude chat, and §5 (main merge) as done. **Publish, the §6 live checks and lifting the write stop are listed as pending.** No later result has been added. |
| Issue #97 (latest comments, 2026-12-12) | — | Codex and Claude handoffs for #114 and #115. Codex: "A successful trusted gate execution remains unverified. No main or production action." No Publish report. |
| Open PR #114 | head `6ff435a` | A lab at 64 for the RLS initplan rewrite. Lab evidence only; draft; not production evidence. |

## 2. The V4 candidate `81e4c6e`

| Search | Result |
|---|---|
| `git cat-file -t 81e4c6e` after `git fetch origin --prune` (all 224 remote refs) | `fatal: Not a valid object name 81e4c6e` |
| `gh api repos/naderalhaje097070-sudo/simple-store-aid/commits/81e4c6e` | HTTP 422 `No commit found for SHA: 81e4c6e` |
| GitHub search of issues and PRs for `81e4c6e` | No results |
| Search of issues and PRs for `V4` | Only #36 (2026-08, Actions) and #100 (2026-11, C7); neither is a V4 candidate |
| Repository files for `81e4c6e` or a V4 bundle | None |

**Conclusion:** the candidate is not visible in this environment, neither as a commit nor as a documented package. Per the owner's instruction, it was **not** rebuilt from memory.

## 3. Staging environment

- The container has no `MONGEZZ_DEPLOY_TARGET`, `SUPABASE_*` or `VITE_SUPABASE_*` variables. There is no `.env`, only `.env.example`.
- GitHub environments and Actions variables cannot be read through the agent proxy (HTTP 403).
- No record in the repository names an approved staging Supabase project. Issue #30 (SEC-ENV-001) is still open.
- **Conclusion:** there is no authorized staging environment available to this session.

## 4. Safe test actually run (on main `249323d`, not on V4)

This is the only part of the requested test that does not need the candidate or a staging project. It proves the configuration contract that `vite.config.ts` (line 35) runs on every build. It is **not** a build of V4 and **not** a staging deployment.

1. `bun test tests/unit/supabase-build-config.test.ts` (bun 1.4.4): **16 pass, 0 fail**, 30 assertions.
2. A direct probe of `resolveSupabaseBuildConfig` with dummy values only (the script was kept in the session scratchpad and not committed):

| Input | Result |
|---|---|
| Empty environment | REJECT: `SEC_ENV_CONFIG_ERROR: MONGEZZ_DEPLOY_TARGET is required` |
| `staging` with no URL or key | REJECT: `missing explicit Supabase configuration: SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY, SUPABASE_PROJECT_ID` |
| `staging` pointing at the production host and project | REJECT: `staging target cannot use the production Supabase host/project` |
| `staging` with a dedicated dummy `https://<ref>.supabase.co` | ACCEPT |

**Missing configuration is an explicit error on the reviewed main.**

## 5. Not run, and why

| Requested step | Blocker | Evidence needed to do it |
|---|---|---|
| Build the V4 candidate with an explicit staging configuration | No candidate (§2) and no staging project (§3). In addition, `bun install` cannot run here: `bun.lock` resolves from `europe-west1-npm.pkg.dev` and `europe-west4-npm.pkg.dev`, and the agent proxy rejects them (HTTP 403). | The full SHA of V4 pushed to this repository, or its package with a SHA256 manifest. The name of the authorized staging project, with its public URL, key and ref supplied as environment settings, never in chat. |
| Reconcile the day close with SQL | No test database. There is no Docker daemon (`/var/run/docker.sock` missing) and no Supabase CLI in this container. | Either an authorized staging database with dummy data, or a CI run of `release-finance` on the V4 head. Its journey suite already covers the day close. |
| Old and new frontend compatibility on a test database | Same as above, plus no V4 to compare. | The old frontend `1c5276f` (published before the window) and V4, each run against a database at 64 with dummy data. Expected from C6: the old frontend's legacy sale and collection are refused at 64. That is why Publish is required right after the apply. |

## 6. Gates 5–8: evidence status

| Gate | Plan requirement | Current evidence | Status |
|---|---|---|---|
| 5. Trusted release gate starts | The gate runs on the release PR | `startup_failure` on #111. Codex (2026-12-12): the event policy was changed, but "a successful trusted gate execution remains unverified" | **HOLD.** Needed: one successful run of `Release gate (trusted)`, with its run ID. |
| 6. Release candidate green | All main-only checks green on the final head | #111: 36/36 on `102d854`. Main tree `4acc3aa4…` equals the tested tree (receipt §5) | **Met for `102d854` and `249323d` only.** It does not cover V4 or anything after main. |
| 7. Release window | Production at 64, VERIFY true, **published**, smoke checks pass | §1–§4: reported by the owner's chat, not re-read by any repository agent. §5: main merge `249323d`. **Publish: no evidence. §6 live checks: no evidence.** The write stop has not been recorded as lifted. | **HOLD.** The main merge is not Publish. Needed: (a) a Lovable record of Publish at `249323d` with "In sync with GitHub", including time and the published version; (b) the §6 results on the published site (keyed sale, collection, courier order through settlement, day close), each with time and outcome and no customer data; (c) the time the write stop was lifted. |
| 8. Pilot | The owner accepts the Pilot | Nothing | **HOLD.** Depends on 7. |

Lab results (`cac0a567`, #114) remain lab evidence. None of them is used above as production evidence.

## 7. Risk while gate 7 stays open

If production is at 64 and the published frontend is still the version before the window, then sale and collection fail on the live site. This is because C6 withdraws the legacy grants (`RECEIPT.md`, "Pending"). The repository cannot tell which frontend is live. The owner should confirm this first.

## 8. Rollback

This change adds one docs file and checkpoint lines. To roll it back, revert this commit on the branch. No code, migration, workflow or setting was changed.
