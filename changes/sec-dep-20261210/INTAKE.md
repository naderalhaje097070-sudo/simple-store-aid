# SEC-DEP-20261210: unblock the required `audit` check (in-range patches)

- **Date:** 2026-12-10
- **Work mode:** Existing Project Change (NAADF-CMF), dependency security patch.
- **Authority:** owner's standing delegation (`docs/governance/MERGE_DELEGATION.md`, 2026-11-16): "admitted
  dependency patches" into integration are routine. The 2026-12-10 instruction in the Claude session
  delegates planning and implementation to Claude Code, with Codex reviewing and deciding merge readiness.
  It authorizes no merge, deployment, production access or change to a financial contract or governance control.
- **Base:** integration `integration/g0-g1-reconcile-2026-10-18` at `1d352c995ba7e729dc86c4787c0a9abe3d06cf6a`.
  Its `package.json` and `bun.lock` are byte-identical to `183dc50` (the head admitted by SEC-DEP-C6-MAIN).

## Why
`audit` (integration-verification.yml) is one of the required checks for every PR into integration.
Integrated G0 run [47063952705](https://github.com/naderalhaje097070-sudo/simple-store-aid/actions/runs/47063952705),
job 144106053211, on #108 head `d25cf77`, failed in `bun audit` with six advisories. The lock rows involved
are unchanged on integration `1d352c9` and on main `1c5276f`: the same versions appear in both locks. The
advisories are new against unchanged rows, so every open PR into integration (#108, #109 and later ones) fails
`audit` until the lock is patched.

| Package | Locked | Advisory | Severity | Vulnerable | Dependents (lock) |
|---|---|---|---|---|---|
| cross-spawn | 7.0.6 | GHSA-ghv9-86vm-4v8m | critical | >=7.0.0 <7.1.0 | eslint, @modelcontextprotocol/sdk |
| ws | 8.21.0 | GHSA-37g9-w4hg-h9qr | high | >=8.0.0 <8.23.0 | @tanstack/devtools-event-bus |
| terser | 5.48.0 | GHSA-6jpm-p5cq-9q44 | moderate | >=5.0.0 <5.51.3 | vite (optional peer), @rollup/plugin-terser |
| minimatch | 11.0.1 | GHSA-cf2h-pxjq-68xw / GHSA-c859-jr93-m5j4 | high / moderate | <=11.0.6 / <=11.0.7 | global override (owner exception) |
| glob | 14.0.2 | GHSA-qxr8-q827-836c | moderate | >=13.0.5 <=14.0.5 | global override (owner exception) |

## Scope of this change (in-range only)
- `bun.lock`: three rows, nothing else.
  - cross-spawn 7.0.6 → 7.1.2
  - ws 8.21.0 → 8.23.1
  - terser 5.48.0 → 5.51.4
  - Dependency, peer and bin metadata are identical to the old rows (npm registry metadata).
  - The new rows use the default registry (`""`), like the reviewed hono rows. The npm integrity is taken from
    registry.npmjs.org. The old rows' integrity equals npm's, so the mirror serves npm's bytes.
  - Every dependent range admits the new version: `^7.0.5`, `^7.0.6`, `^8.18.3`, `^5.16.0`, `^5.17.4`.
- `package.json`: unchanged. No override is added.
- Release age (bunfig 24h, unchanged): npm publish times cross-spawn 7.1.2 `2026-11-29T03:57Z`, ws 8.23.1
  `2026-11-27T18:19Z`, terser 5.51.4 `2026-11-20T18:14Z`. ws 8.23.2 (2026-12-09) was deliberately not chosen.
- **Not in scope:** glob and minimatch. They are pinned by the owner-specific SEC-DEP-20261102 exception
  (`changes/sec-dep-20261102/OWNER_AUTHORIZATION.md`). Moving them requires a new decision; see `PROPOSAL.md`.

## Second batch: DOMPurify (same PR, separate commits)
- **Evidence.** The audit on #110 head `0a802be` (run 48532898631, job 149104616387) reports
  dompurify 3.4.17:
  - GHSA-hrxw-jjj6-2g2j: high, `<3.5.0`;
  - GHSA-qm7q-q8h9-jg8q: moderate, `<3.4.18`.
  The same run reports a second glob advisory, GHSA-c6wh-w8c3-cv3g (`<=14.0.5`). That one is in the proposal.
- **Change.** The existing `dompurify` override and resolution move 3.4.17 → 3.5.1. The lock changes in the
  override line and the row only.
  - Row metadata is unchanged.
  - npm published 3.5.1 on `2026-12-02T11:06Z`.
  - The only dependent, jspdf 4.2.1, declares the optional range `^3.3.1`.
  - The application does not call DOMPurify directly: no `src/` import, and invoice PDFs use
    html2canvas → `addImage`.
- **Why routine.** The override is a security floor that is already in place. The new version is inside the
  dependent's range, and no owner-specific exception names DOMPurify. G0-DOMPURIFY-01 (2026-10-15) authorized
  an earlier bounded bump. The 2026-11-16 delegation covers admitted dependency patches.
- **Compatibility evidence (local).**
  - The package file set and `exports` map are identical between 3.4.17 and 3.5.1.
  - The repository's existing browser cases were replayed in the preinstalled Chromium, with every request
    outside the local page blocked. They passed 10/10 (`tests/g0-dompurify/browser-cases.js`) and 4/4
    (`tests/b-dependency/sanitizer-cases.js`) on each of the official 3.4.17, 3.5.0 and 3.5.1 `dist/purify.js`.
  - The tarball dist was used, because no install was possible.
- **Controls.**
  - The `sanitizer.py` installed-version pin moves 3.4.17 → 3.5.1, and both case sets remain required.
  - The dompurify floor moves 3.4.17 → 3.5.0, which is stronger.
  - The admission layer pins the two-line package delta. It has 30 controls.
- **Not covered on the PR.** `b-dep-verify.yml`, which runs `sanitizer.py` on the installed package, runs only
  on push to integration and on PRs into main. No new advisory payload test was written; the fix is evidenced
  by the audit and the upstream fix range.

## Dependency admission (layered, no earlier control weakened)
- **20261102, 20261116:** unchanged. They still run on their fixed historical inputs.
- **C6-MAIN:** `graph.py` is unchanged. `test_graph.py` gains the optional prepared-directory argument, the
  same change #96 made to the 20261116 harness. CI runs all 24 controls on the exact b32d591 → 183dc50 inputs.
- **New, `tests/sec-dep-20261210/`:** admits exactly 1d352c9 → head.
  - `package.json` must be byte-identical.
  - `bun.lock` must be the base lock plus exactly the three reviewed rows.
  - A second, independent check on the parsed rows: the same 1070 paths, and exactly three changed rows.
  - For each changed row:
    - its version is at or above the advisory fix;
    - it uses the default registry;
    - its metadata is unchanged and its integrity is updated;
    - every recorded dependent range admits the new version;
    - no nested copy exists.
  - The hono and C6-MAIN pins stay in place.
  - `--installed` checks the installed versions.
  - 25 adversarial controls.
- **Floors:** `dependency-security.test.ts` adds cross-spawn ≥7.1.0, ws ≥8.23.0, terser ≥5.51.3 (stronger).
- **Identity:** `candidate-63-source.json` regenerated with `--print-manifest`; only the seven paths of this
  change differ, and the 63-migration ledger is unchanged.

## Verification
Local, with Python 3 and Bun 1.4.4, no `node_modules`. Dependency install was not permitted in this session;
see below.
- `python tests/sec-dep-20261210/graph.py`: pass. `test_graph.py`: 25/25 OK.
- `python tests/sec-dep-c6-main/test_graph.py <183dc50 inputs>`: 24/24 OK.
  - Without the prepared directory it fails `test_actual_delta`, as expected, because the head moved.
- `bun test tests/unit/dependency-security.test.ts`: 28 pass.
  - Negative control: with the 1d352c9 lock, the 3 new floors fail and the 25 old ones pass.
- `test_integrated_identity.py` 29 OK; `c-source/test_identity.py` 18 OK; `c4-sale/test_identity.py` 18 OK;
  `sec-dep-20261102/test_identity.py` 23 OK; `test_candidate_identity.py` 39 OK (after the repin);
  `b5-lifecycle/test_contract.py` 14 OK; `inventory.py` exit 0; `capture.py identity` exit 0.
- `tests/release/test_gate.py` 50 OK; `gate.py --base 1d352c9`: RELEASE_GATE_PASSED, 63 migrations preserved.
- **Not run locally:**
  - `bun install --frozen-lockfile`. The lock's mirror hosts are blocked by this session's network policy, and
    an install from the public registry through a rewritten scratch lock was refused by the permission system.
  - `graph.py --installed`, typecheck, lint, unit suite, build, `audit`, release-finance and the browser
    suites. These are proven only by CI on the PR head.

## Actual CI on head `0a802be` (first batch)
- `audit` failed with exactly the six advisories listed in PROPOSAL.md. cross-spawn, ws and terser are gone.
- `quality`, `compatibility`, `integrated-quality` and the release-finance suites are recorded on #110.

## Expected CI result
With DOMPurify included, `audit` is still expected to fail, on exactly glob (two moderate) and minimatch (high,
moderate), until the decision in `PROPOSAL.md` is made and implemented.
The PR is therefore not mergeable under the delegation on this head alone.

## Risks
- `ws` is reachable only through TanStack devtools (development); `cross-spawn` through ESLint and the MCP SDK's
  stdio client (Windows batch-file advisory); `terser` only in the build. No runtime code path or financial
  logic changes.
- Overlap: #109 and #108 also regenerate `candidate-63-source.json`. Whichever merges later must regenerate it
  again on the new base. That is mechanical, but it restarts head verification.

## Rollback
Revert the commits on integration through a PR (`git revert`). No production state, migration or data is involved.

## SEC-DEP-20261210-B — owner-approved matching engine update (candidate)

The owner explicitly approved the proposal to refresh the existing compatibility exception in draft PR #110. Exact scope: glob 14.0.9, minimatch 11.0.12, and the required nonrecursive-glob-match 1.1.0; the four existing compatibility additions are retained. The new patch SHA-256 is 2680539772a5bce1f37f2e1e778c4a525014604586e1e9c201358a605738a22e. The former patch is preserved as historical evidence. No audit or release-age exception is granted.

Isolated [preparation run 48544460310](https://github.com/naderalhaje097070-sudo/simple-store-aid/actions/runs/48544460310) validated the narrow lock on Bun 1.4.0 and 1.2.14, the official minimatch archive integrity, and all 37 installed file hashes with exactly the four compatibility files changed. Full audit returned an empty object and exit 0. Native lock generation introduced unrelated Workbox/Ajv hoisting; the candidate preserves that graph and carries only the three reviewed package rows from the generated lock plus the approved header changes. The isolated run is preparation evidence, not a substitute for the exact PR head check inventory or merge decision.

**Next:** review and verify every required check on the PR head before any integration merge. Keep #108/#109 on their existing branches pending reconciliation with the resulting base. No application source, migration ledger, production database or deployment change in this batch.

### First integrated CI correction

On PR head 24350d25, audit passed and the new graph and installed-engine controls passed.
The existing preprocessing-cap fixture now raises an explicit RangeError in minimatch 11.0.12;
it had previously asserted a capped result. The revised contract asserts that same fixture is
rejected, verifies ordinary patterns within the cap still match, and separately checks distinct
preprocessed literals. The new ordinary-matching test was reformatted to meet the lint rule.
