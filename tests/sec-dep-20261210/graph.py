"""SEC-DEP-20261210: admit four in-range advisory patches into integration.

Layered on the earlier admissions, which stay unchanged and keep proving their own deltas:
  20261102:    50530716 -> 2e4c8cc  (tests/sec-dep-20261102)
  20261116:    2e4c8cc  -> b32d591  (tests/sec-dep-20261116, hono)
  C6-MAIN:     b32d591  -> BASE     (tests/sec-dep-c6-main, main's Lovable sync)
This verifier admits exactly one further delta, BASE -> working tree:
  package.json: BASE with only the existing dompurify override and resolution 3.4.17 -> 3.5.1 (two lines).
  bun.lock:     BASE's lock, byte-exact, with only the lines below replaced: four package rows and the
                dompurify override line. Each new row keeps the old row's dependency, bin and peer
                metadata; only the version, the registry field and the npm integrity change. Every
                dependent range already admits the new version.
Advisories reported by `bun audit` on BASE (Integrated G0 run 47063952705, job 144106053211):
  cross-spawn GHSA-ghv9-86vm-4v8m (critical, >=7.0.0 <7.1.0)
  ws          GHSA-37g9-w4hg-h9qr (high,     >=8.0.0 <8.23.0)
  terser      GHSA-6jpm-p5cq-9q44 (moderate, >=5.0.0 <5.51.3)
  dompurify   GHSA-hrxw-jjj6-2g2j (high, <3.5.0), GHSA-qm7q-q8h9-jg8q (moderate, <3.4.18)
              (reported by the audit on #110 head 0a802be, run 48532898631, job 149104616387)
glob and minimatch are pinned by the owner-specific SEC-DEP-20261102 exception and are not changed here.
"""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


graph_20261102 = _load('graph_20261102', 'tests/sec-dep-20261102/graph.py')
graph_c6_main = _load('graph_c6_main', 'tests/sec-dep-c6-main/graph.py')

BASE = '1d352c995ba7e729dc86c4787c0a9abe3d06cf6a'  # integration head; inputs identical to C6-MAIN's reviewed head
C6_HEAD = '183dc50d5d3a4f9b42a883f4b3acd28503866aeb'  # merge of #96, the head C6-MAIN reviewed
BLOBS = {
    'package.json': '65c6df77389d0c6d36610b604c37d79424193dec',
    'bun.lock': 'ae6919d4bc1597027c6ed8e7e6b4ae5eac0a4c6b',
}
_MIRROR = 'https://europe-west1-npm.pkg.dev/lovable-core-prod/sandbox-npm-cache/'
LINES = [
    ('    "cross-spawn": ["cross-spawn@7.0.6", "", { "dependencies": { "path-key": "^3.1.0", "shebang-command": "^2.0.0", "which": "^2.0.1" } }, "sha512-uV2QOWP2nWzsy2aMp8aRibhi9dlzF5Hgh5SHaB9OiTGEyDTiJJyx0uy51QXdyWbtAHNua4XJzUKca3OzKUd3vA=="],',
     '    "cross-spawn": ["cross-spawn@7.1.2", "", { "dependencies": { "path-key": "^3.1.0", "shebang-command": "^2.0.0", "which": "^2.0.1" } }, "sha512-8BPK2r+sKWC8sDinRwLwrFMq2lXTBBwzYYEB9LiCznfMurOi4FOvQflq3XOLGG+HPdMSVpe+k/s96+AtDEOgPg=="],'),
    ('    "terser": ["terser@5.48.0", "' + _MIRROR + 'terser/-/terser-5.48.0.tgz", { "dependencies": { "@jridgewell/source-map": "^0.3.3", "acorn": "^8.15.0", "commander": "^2.20.0", "source-map-support": "~0.5.20" }, "bin": { "terser": "bin/terser" } }, "sha512-J/9An6vs9Us6wKRriSFXBWdRZapREHqFzdNUKk0pmu804EMR6dr6winwo7e5JDxN4xahxQsuysyYFwlwj4XN/Q=="],',
     '    "terser": ["terser@5.51.4", "", { "dependencies": { "@jridgewell/source-map": "^0.3.3", "acorn": "^8.15.0", "commander": "^2.20.0", "source-map-support": "~0.5.20" }, "bin": { "terser": "bin/terser" } }, "sha512-VPi1CkDvCWLGUVIToctNBG+NdHbSXwOPjHJnQ3pdB0XknaldnI76wSkAFOGxV2ZdkzOP5d6gpQ5c58XvDghRvw=="],'),
    ('    "ws": ["ws@8.21.0", "' + _MIRROR + 'ws/-/ws-8.21.0.tgz", { "peerDependencies": { "bufferutil": "^4.0.1", "utf-8-validate": ">=5.0.2" }, "optionalPeers": ["bufferutil", "utf-8-validate"] }, "sha512-Vsp28b7DRcimFQvrqu2Wek3z1iYxDCWqHYB8Qsnk/S4RfaCQzPGPyBNuVjJV3cd6UiKtUtp6sNM77gWvzcCH+g=="],',
     '    "ws": ["ws@8.23.1", "", { "peerDependencies": { "bufferutil": "^4.0.1", "utf-8-validate": ">=5.0.2" }, "optionalPeers": ["bufferutil", "utf-8-validate"] }, "sha512-1rzWDSN0NOi3tpwgHsQExjWRoKUGtjCkJ2gZRaaRtzhYLboMytOI9pj9PU7yCgY37auqdd4OyLofZDbkeuZmPA=="],'),
    ('    "dompurify": "3.4.17",', '    "dompurify": "3.5.1",'),
    ('    "dompurify": ["dompurify@3.4.17", "", { "optionalDependencies": { "@types/trusted-types": "^2.0.7" } }, "sha512-B/pSlYVHQ58kqISD/yDjuJ1yfzI34m1gF4lAod2bwSRhiN4K5Cl3H8Af7hqB2PmTL911tdEudnnXn5FnhRoz0w=="],',
     '    "dompurify": ["dompurify@3.5.1", "", { "optionalDependencies": { "@types/trusted-types": "^2.0.7" } }, "sha512-9fRTM0QJhaSDzR2y4Ym59AW3J3wvNIsQrFQmDilCsExEA/Daks2t5UXh75tE38PB7v8S2/3+JP1UT89Zo9YvEg=="],'),
]
# package.json: the existing dompurify pin, in both overrides and resolutions, and nothing else.
PKG_LINE = ('    "dompurify": "3.4.17",', '    "dompurify": "3.5.1",')
PKG_GROUPS = ('overrides', 'resolutions')
# name -> (old version, new version, first patched version from the advisory)
CHANGED = {'cross-spawn': ('7.0.6', '7.1.2', '7.1.0'), 'terser': ('5.48.0', '5.51.4', '5.51.3'),
           'ws': ('8.21.0', '8.23.1', '8.23.0'), 'dompurify': ('3.4.17', '3.5.1', '3.5.0')}
# The locked ranges of every dependent, read from BASE; each must admit the new version.
DEPENDENT_RANGES = {'cross-spawn': ['^7.0.5', '^7.0.6'], 'terser': ['^5.16.0', '^5.17.4'], 'ws': ['^8.18.3'],
                    'dompurify': ['^3.3.1']}  # dompurify: jspdf 4.2.1 optionalDependencies
# npm publish times (registry "time" field, read 2026-12-10) for the bunfig 24h minimumReleaseAge review.
PUBLISHED = {'cross-spawn@7.1.2': '2026-11-29T03:57:00.653Z', 'terser@5.51.4': '2026-11-20T18:14:23.263Z',
             'ws@8.23.1': '2026-11-27T18:19:04.388Z', 'dompurify@3.5.1': '2026-12-02T11:06:40.950Z'}
UNCHANGED = ['bunfig.toml', 'patches/minimatch@11.0.1.patch',
             'vendor/rollup-plugin-node-resolve-16.0.3-b7.tgz']
ENTRIES = 1070


def require(ok, message):
    if not ok:
        raise ValueError(message)


def blob(text):
    raw = text.encode()
    return hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


show, read = graph_c6_main.show, graph_c6_main.read


def _version(v):
    return tuple(int(x) for x in v.split('.'))


def _caret(rng, version):
    """Bun/npm caret range for a >=1.0.0 base: same major, not lower than the base."""
    require(rng.startswith('^'), 'Unsupported range: ' + rng)
    low, v = _version(rng[1:]), _version(version)
    return v[0] == low[0] and v >= low


def verify(base_package, base_lock, after_package, after_lock):
    require(blob(base_package) == BLOBS['package.json'], 'Wrong exact package.json baseline')
    require(blob(base_lock) == BLOBS['bun.lock'], 'Wrong exact bun.lock baseline')
    old, new = PKG_LINE
    require(base_package.count(old) == 2, 'Baseline dompurify pin is not exactly the two override lines')
    require(after_package == base_package.replace(old, new), 'package.json differs from the two-line dompurify delta')
    want = json.loads(base_package)
    for group in PKG_GROUPS:
        require(want[group].get('dompurify') == '3.4.17', 'Baseline dompurify pin missing: ' + group)
        want[group]['dompurify'] = '3.5.1'
    require(json.loads(after_package) == want, 'Undeclared package contract change')
    expected = base_lock
    for a, b in LINES:
        require(expected.count(a) == 1, 'Baseline row not unique: ' + a[:60])
        expected = expected.replace(a, b)
    require(after_lock == expected, 'Lock differs from BASE plus the reviewed lines')
    # Independent check on parsed rows: same path set, exactly the four reviewed rows changed.
    old_rows, new_rows = graph_20261102.rows(base_lock), graph_20261102.rows(after_lock)
    require(len(old_rows) == ENTRIES and len(new_rows) == ENTRIES, 'Unreviewed lock entry count')
    require(set(old_rows) == set(new_rows), 'Unreviewed added or removed lock path')
    changed = sorted(p for p in old_rows if old_rows[p] != new_rows[p])
    require(changed == sorted(CHANGED), 'Unreviewed changed lock row: ' + ','.join(changed))
    for name, (old, new, fixed) in CHANGED.items():
        o, n = old_rows[name], new_rows[name]
        require(o[0] == f'{name}@{old}' and n[0] == f'{name}@{new}', 'Unreviewed version: ' + name)
        require(_version(new) >= _version(fixed), 'Still inside the advisory range: ' + name)
        require(n[1] == '', 'New row must use the default registry: ' + name)
        require(o[2] == n[2], 'Dependency/bin/peer metadata changed: ' + name)
        require(len(n) == 4 and n[3].startswith('sha512-') and n[3] != o[3], 'Integrity not updated: ' + name)
        for rng in DEPENDENT_RANGES[name]:
            require(f'"{name}": "{rng}"' in base_lock, 'Recorded dependent range missing: ' + name + rng)
            require(_caret(rng, new), 'Dependent range rejects new version: ' + name + rng)
    # No other locked copy of these packages exists, before or after.
    for name in CHANGED:
        copies = [p for p in new_rows if p == name or p.endswith('/' + name)]
        require(copies == [name], 'Unexpected nested copy: ' + ','.join(copies))
    # Every earlier admission's pinned rows stay in place.
    for n in graph_c6_main.graph_20261116.PINS:
        require(new_rows[n] == graph_c6_main.graph_20261116.NEW_ROWS[n], 'Hono admission lost: ' + n)
    for n, (_, b) in graph_c6_main.CHANGED.items():
        require(new_rows[n][0] == f'{n}@{b}', 'C6-MAIN admission lost: ' + n)
    return {'base': BASE, 'entries': ENTRIES, 'changed': changed,
            'versions': {n: [o, v] for n, (o, v, _) in CHANGED.items()}, 'published': PUBLISHED}


def installed(root=ROOT):
    seen = graph_c6_main.installed(root)
    for name, (_, version, _) in CHANGED.items():
        meta = json.loads((Path(root) / 'node_modules' / name / 'package.json').read_text())
        require(meta['name'] == name and meta['version'] == version, 'Installed version drift: ' + name)
        seen[name] = version
    return seen


def c6_history():
    """The unchanged C6-MAIN verifier on the exact b32d591 -> C6_HEAD delta it reviewed."""
    data = graph_c6_main.inputs()
    return graph_c6_main.verify(data[(graph_c6_main.HEAD16, 'package.json')],
                                data[(graph_c6_main.HEAD16, 'bun.lock')],
                                data[(graph_c6_main.MAIN, 'bun.lock')],
                                show(C6_HEAD, 'package.json'), show(C6_HEAD, 'bun.lock'))


def main():
    for name in ['package.json', 'bun.lock']:
        require(blob(show(C6_HEAD, name)) == BLOBS[name], 'BASE input differs from the C6-MAIN head: ' + name)
    history = c6_history()
    prepared = Path(sys.argv[1]) if len(sys.argv) > 1 and not sys.argv[1].startswith('--') else ROOT
    receipt = verify(show(BASE, 'package.json'), show(BASE, 'bun.lock'),
                     read(prepared / 'package.json'), read(prepared / 'bun.lock'))
    for name in UNCHANGED:
        require((ROOT / name).read_bytes() == show(BASE, name, binary=True), 'Reviewed file changed: ' + name)
    receipt['unchanged'] = UNCHANGED
    receipt['history_c6_main_changed'] = history['changed']
    if '--installed' in sys.argv:
        receipt['installed'] = installed()
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    main()
