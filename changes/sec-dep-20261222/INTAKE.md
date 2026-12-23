# SEC-DEP-20261222: Vite and semver advisories (AUDIT-FIX-01)

- **Date:** 2026-12-22
- **Work mode:** Existing Project Change (NAADF-CMF), dependency security patch. Risk: low for the app, high if left open.
- **Authority:** the owner's instruction in the Claude session: this fix only, local only. No push, pull request, rerun, merge, publish, production, permission or payment action. The crash of `day-close-stack` is a separate later task.
- **Base:** candidate `2d886e12726f766324f46ab450e5f14f9f943887`, chosen by the owner so that the joined results stay together. The independent reviewer (Gemini) suggested integration `64a05e5`. `package.json` and `bun.lock` are byte-identical on both and on `main` `249323d`, so the fix commit fits either.

## Why
`audit` failed on pull request 116 ([job](https://github.com/naderalhaje097070-sudo/simple-store-aid/actions/runs/51109518343/job/157825826679)). The lock had not changed since it passed on 2026-12-12; the advisories are new.

| Package | Before | After | Advisory | Severity | Affected range |
|---|---|---|---|---|---|
| vite | 8.1.6 | 8.1.7 | [GHSA-p4f5-76q4-ffq7](https://github.com/advisories/GHSA-p4f5-76q4-ffq7) | critical | >=8.0.0 <8.1.7 |
| semver | 6.3.1 | 6.3.2 | [GHSA-rfgr-cjwv-66j6](https://github.com/advisories/GHSA-rfgr-cjwv-66j6) | moderate | >=6.0.0 <6.3.2 |
| semver (typescript-estree) | 7.7.4 | 7.8.6 | same | moderate | >=7.0.0 <7.8.6 |

**The Vite advisory is relevant here.** It concerns a development server that is reachable from the network. `@lovable.dev/vite-tanstack-config` sets `server.host` to `::`, which is all interfaces, so `bun run dev` and the Lovable sandbox meet that condition. The built site does not run this server. The advisory links the catalog of known exploited vulnerabilities (CISA).

## What had to move with Vite
| Lock rows | Before | After | Reason |
|---|---|---|---|
| `vite/rolldown` | 1.1.5 | 1.1.7 | Vite 8.1.7 requires `~1.1.7`; the advisory says the fix is in Rolldown 1.1.7 |
| 15 `vite/rolldown/@rolldown/binding-*` | 1.1.5 | 1.1.7 | Rolldown names its platform packages exactly |
| `.../binding-wasm32-wasi/@napi-rs/wasm-runtime` | 1.2.5 | 1.1.6 | the 1.1.7 wasm package names exactly `1.1.6`; not installed on Linux, macOS or Windows |

In total 20 of 1070 rows. No path is added or removed. Rolldown 1.1.8 exists and was not taken.

- **Peer ranges:** identical in Vite 8.1.6 and 8.1.7, as are its engines and its other dependencies. semver has no dependencies or peers. Its users declare `^6.3.1` and `^7.7.3`.
- **Release age:** all were published between 2026-11-02 and 2026-11-09. The 24-hour guard is unchanged.
- **Not moved:** the other Rolldown copy, 1.1.0, used by Nitro for the server build. The advisory does not list it, the audit does not report it, and Vite's development server does not use it.
- **`package-lock.json`** is an old file that no workflow uses (it holds Vite 8.1.0). It was stale before and is not touched.

## How the lock was made
- The Vite rows come from official Bun 1.4.0 (`install --lockfile-only`) with the release-age guard raised in a scratch copy, so that nothing after 2026-11-10 could be chosen. As on 2026-12-10, Bun also moved unrelated Workbox/Ajv rows; they were left out.
- The two semver rows are replaced in place with npm's published integrity, the method of SEC-DEP-20261210. Removing them made Bun resolve the whole lock again, which was discarded.

## Controls
- `tests/sec-dep-20261210-glob/graph.py` is the admission layer CI runs on the head. It now requires the new exact bytes, the 20 rows, no other Vite or semver copy, the publish times and the installed versions. It is extended, not copied, so no workflow changes. Its earlier glob/minimatch requirements stay.
- `tests/unit/dependency-security.test.ts`: the Vite floor rises to 8.1.7; semver gets a floor for each major version.
- `candidate-63-source.json` is written by `candidate_identity.py --print-manifest`, in a separate commit.
- No change in `src`, `supabase`, SQL, workflows, `contract.py` or a financial expectation. No audit exception.

## Moving it to integration later
Cherry-pick the fix commit, then this file, then write the manifest again with the project tool on that base. The entries in TASKS, PROJECT_STATE and DECISIONS go on top of whatever that base has.

## Rollback
Revert the two commits. That brings both advisories back. No data step.
