# Proposal for decision: carry the SEC-DEP-20261102 minimatch/glob exception forward to patched versions

**Status:** proposed, not implemented. **Decision owner:** Codex, for review and readiness. The owner decides
if Codex judges this to be a new security exception under `MERGE_DELEGATION.md` ("security exceptions" are
not delegated). Recommendation: treat it as an extension of the existing exception, which needs the owner's
one-line approval, because the authorization names exact versions and an exact patch hash.

## Facts (read on 2026-12-10)
- **The exception today.** On 2026-11-02 the owner authorized the following
  (`changes/sec-dep-20261102/OWNER_AUTHORIZATION.md`):
  - global overrides `glob 14.0.2` and `minimatch 11.0.1`;
  - a Bun interop patch adding four export lines, SHA-256 `1c2e49a5…7015`.
  The verifiers pin these exact versions:
  - `installed.py` and `engine.json`: 37 files, of which 4 are changed;
  - `contracts.cjs`: versions 11.0.1 and 14.0.2;
  - `graph.py`: the integrity hashes;
  - `dependency-security.test.ts`: floors 11.0.1 and 14.0.2.
- **Advisories on these versions** (integrated audit, run 47063952705):
  - minimatch GHSA-cf2h-pxjq-68xw: high, `>=11.0.0 <=11.0.6`;
  - minimatch GHSA-c859-jr93-m5j4: moderate, `>=7.4.0 <=11.0.7`;
  - glob GHSA-qxr8-q827-836c: moderate, `>=13.0.5 <=14.0.5`.
  While they remain, the required `audit` check fails on every PR into integration.
- **Patched versions** on npm:

  | Version | Published | Dependencies |
  |---|---|---|
  | minimatch 11.0.12 | 2026-12-08T18:07Z | `brace-expansion ^5.0.12`, `@isaacs/nonrecursive-glob-match ^1.1.0` |
  | minimatch 11.0.11 | 2026-12-07 | same |
  | glob 14.0.9 | 2026-12-08T18:26Z | `minimatch ^11.0.8` |
  | glob 14.0.8 | 2026-12-06 | same |

  `@isaacs/nonrecursive-glob-match` 1.1.0 was published on 2026-11-05. The lock has 1.0.3, so a fourth row
  must move.
- **The patch carries forward.** The minimatch 11.0.12 tarball has the same 37-file set as 11.0.1. The
  last three lines of `dist/commonjs/index.js`, `dist/esm/index.js` and both `index.d.ts` files, which are the
  patch hunks' context, are identical. The same four export lines apply. Only the patch's `index` blob ids
  and hunk offsets differ, so the patch file bytes and its SHA-256 change.

## Proposed decision
Authorize SEC-DEP-20261210-B as a follow-up commit on the same PR, under these limits:

1. **Overrides and resolutions.** Set `minimatch 11.0.12` and `glob 14.0.9`. The patch moves to
   `patchedDependencies: { "minimatch@11.0.12": "patches/minimatch@11.0.12.patch" }`. It carries exactly the
   same four added lines. No other package.json change, no release-age exclusion, no audit waiver.
2. **Lock.** Exactly the minimatch, glob and `@isaacs/nonrecursive-glob-match` rows change, plus the
   override/patch header lines. The new rows use npm integrity and unchanged path sets.
3. **Generation.** The lock comes from Bun-official generation in CI (`bun install --lockfile-only`, the
   precedent of `sec-dep-20261102-prepare.yml`), or as a reviewed byte edit like #93. A fresh frozen install
   on Bun 1.2.14 and 1.4.0 must succeed, and `bun audit` must be `{}` with exit 0.
4. **Controls, layered and not weakened.**
   - The old patch file and the 20261102 graph and identity verifiers stay byte-identical and keep running
     on their historical inputs.
   - The installed-engine check moves to the new version with the same strength: a new `engine.json` with
     the official per-file hashes for 11.0.12, 37 files and exactly 4 changed.
   - The `contracts.cjs` version assertions are updated, and its callable/default/named-import and
     braceExpandMax/quadratic tests are kept.
   - The floors rise to minimatch 11.0.8 and glob 14.0.6.
   - Codex reviews whether the in-place version-pin update of `installed.py` and `contracts.cjs` is
     non-weakening. If not, these checks are duplicated into a new layer and the old copies run only in the
     manual workflow.
5. **Acceptance.** The same CI inventory as any integration PR. The installed bytes are proven by CI
   (`installed.py`), not locally.

## Alternatives considered
- **Waive or suppress the advisories:** rejected (security exception, and it weakens `audit`).
- **Drop the global minimatch override:** it would bring back the older vulnerable 3.x/5.x/10.x copies that
  20261102 removed.
- **Keep 11.0.1 and wait:** `audit` stays red, and every integration merge stays blocked.

## Risk
minimatch and glob are build-time and lint-time dependencies (ESLint, typescript-estree, workbox-build,
filelist). The application runtime and financial logic are not involved.
