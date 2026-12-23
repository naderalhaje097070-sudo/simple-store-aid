# SEC-HONO-01: Hono 4.13.28

- **Date:** 2026-12-23
- **Work mode:** Existing Project Change (NAADF-CMF), dependency security patch. Risk: low for the app.
- **Authority:** Nader's instruction in the Claude session: a local, isolated change only. No push, pull request, merge, deployment, production, permission or payment action. VERCEL-BUILD-PROOF is a separate task and was not touched.
- **Base:** head of draft pull request 116, `6a5bca53a8e97d1411547da239a7d492b9897798`, tree `510793e2234822dfd1777fbaf720710b62a2b92f`.

## Why
On that head 14 of 15 GitHub checks pass. Only `audit` fails, with one finding: Hono.

| Advisory | Severity | Affected 4.x | Was 4.13.16 affected? | Reported by `bun audit` on 2026-12-23? |
|---|---|---|---|---|
| [GHSA-fchq-xxfc-3c5m](https://github.com/advisories/GHSA-fchq-xxfc-3c5m) | low | <4.13.26 | yes | **yes, this is what fails the check** |
| [GHSA-mw99-gmf7-9h45](https://github.com/honojs/hono/security/advisories/GHSA-mw99-gmf7-9h45) | high | <4.13.28 | yes | not yet |
| [GHSA-c3fr-c59r-vjqg](https://github.com/honojs/hono/security/advisories/GHSA-c3fr-c59r-vjqg) | moderate | <4.13.28 | yes | not yet |
| [GHSA-fp85-3h2p-83r3](https://github.com/honojs/hono/security/advisories/GHSA-fp85-3h2p-83r3) | moderate | =4.13.27 | no | not yet |

The last three are published in the Hono repository, not yet in the global database. 4.13.26 would turn the check green today and red again once they arrive; 4.13.28 fixes all four.

## Change
- `package.json`: the existing `hono` pin in `overrides` and in `resolutions`, 4.13.16 -> 4.13.28.
- `bun.lock`: the pin line and the one `hono` row, 1 of 1070. `@hono/node-server` stays 2.1.6; its peer range `^4 || ^5.0.0-0` admits 4.13.28. Hono has no dependencies.
- **Release age:** published 2026-12-22T09:21:13.810Z, more than 24 hours before this change. `minimumReleaseAge` stays 86400 and there is no new exclusion.
- **How the lock was made:** the row is replaced in place with npm's published integrity, as in SEC-DEP-20261210. Bun 1.4.0 writes the same two lines but also moves unrelated Workbox/Ajv rows, which were left out.
- `package-lock.json` is an old file that no workflow uses. It is not touched.

## Controls
- `tests/sec-dep-20261210-glob/graph.py`, the active admission layer, requires the new bytes, the row, the publish time and the installed version. Its installed check used to call the earlier layers, which require Hono 4.13.16. It now reads the versions they reviewed as data and lets its own rows replace them. All their other versions are still required. It also refuses a second installed copy of Hono or of the node server.
- `test_graph.py`: refusals of an old or wrong version, pins that disagree, a second row, a changed node server and an early release age. The row and package cases also run with the pinned hash updated, so the rule itself has to refuse.
- `tests/unit/dependency-security.test.ts`: the Hono floor rises to 4.13.28.
- `tests/sec-dep-20261116` and the other historical layers are byte-identical. `candidate-63-source.json` is written by `candidate_identity.py --print-manifest`.
- No change in `src`, `supabase`, SQL, workflows or a financial expectation.

## Rollback
Revert the commit. That brings the advisories back. No data step.
