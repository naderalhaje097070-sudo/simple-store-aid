"""Admit only the reviewed dependency changes made after the reviewed #110 head.

SEC-DEP-20261210-B: the owner-approved glob/minimatch refresh.
SEC-DEP-20261222:   Vite 8.1.7 (GHSA-p4f5-76q4-ffq7) with the Rolldown ~1.1.7 it requires, and
                    semver 6.3.2 / 7.8.6 (GHSA-rfgr-cjwv-66j6).
SEC-HONO-01:        Hono 4.13.28 (GHSA-fchq-xxfc-3c5m, GHSA-mw99-gmf7-9h45, GHSA-c3fr-c59r-vjqg).
"""
import argparse
import hashlib
import importlib.util
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('preceding', ROOT / 'tests/sec-dep-20261210/graph.py')
preceding = importlib.util.module_from_spec(spec)
spec.loader.exec_module(preceding)

BASE = '6527c41a8f2240313f44082c913bb212c9451c93'
BASE_BLOBS = {'package.json': '72cb85f6bee9200801d1e17463e2d37e755cb62b',
              'bun.lock': '85ed1ecf832eaf08e46a628f953f5a2eea4020db'}
EXPECTED = {
    'package.json': '3e654db4165a13d1258681d0f3470d623b014916f88ad4031b50c7d4acf2b1d4',
    'bun.lock': '272af0ab8b8891c9ab4b8b1b58f28ffcd3107fbd87ca05ed199ec45b4a0d6432',
    'patches/minimatch@11.0.12.patch': '2680539772a5bce1f37f2e1e778c4a525014604586e1e9c201358a605738a22e',
    'tests/sec-dep-20261102/engine.json': 'df0526737b3fac23d512920d7bc5c21873a7b844b5c6d3f1df2b50c8f7f43f22',
}
VERSIONS = {'glob': '14.0.9', 'minimatch': '11.0.12', '@isaacs/nonrecursive-glob-match': '1.1.0'}
PUBLISHED = {'glob': '2026-12-08T18:26:02.858+00:00', 'minimatch': '2026-12-08T18:07:54.116+00:00',
             '@isaacs/nonrecursive-glob-match': '2026-11-05T21:38:25.286+00:00'}
PATCH = 'patches/minimatch@11.0.12.patch'
# Lock path -> (version, npm publish time). Rolldown holds the vulnerable Vite resolver.
REFRESH = {
    'vite': ('8.1.7', '2026-11-09T11:02:32.994+00:00'),
    'vite/rolldown': ('1.1.7', '2026-11-09T10:05:36.446+00:00'),
    'semver': ('6.3.2', '2026-11-02T19:47:36.521+00:00'),
    '@typescript-eslint/typescript-estree/semver': ('7.8.6', '2026-11-02T17:05:43.359+00:00'),
    'hono': ('4.13.28', '2026-12-22T09:21:13.810+00:00'),
}
BINDING = 'vite/rolldown/@rolldown/binding-'  # one row for each platform, always at Rolldown's version
WASM = {'vite/rolldown/@rolldown/binding-wasm32-wasi/@napi-rs/wasm-runtime': '@napi-rs/wasm-runtime@1.1.6'}
require = preceding.require


def verify(base_package, base_lock, package, lock, patch, engine):
    for name, source in [('package.json', base_package), ('bun.lock', base_lock)]:
        require(preceding.blob(source) == BASE_BLOBS[name], f'Wrong historical {name}')
    for name, contents in [('package.json', package.encode()), ('bun.lock', lock.encode()),
                           (PATCH, patch), ('tests/sec-dep-20261102/engine.json', engine)]:
        require(hashlib.sha256(contents).hexdigest() == EXPECTED[name], f'Unreviewed bytes: {name}')
    expected_package = json.loads(base_package)
    for group in ('overrides', 'resolutions'):
        expected_package[group].update({name: VERSIONS[name] for name in ('glob', 'minimatch')})
        expected_package[group]['hono'] = REFRESH['hono'][0]
    expected_package['patchedDependencies'] = {'minimatch@11.0.12': PATCH}
    expected_package['devDependencies']['vite'] = REFRESH['vite'][0]
    require(json.loads(package) == expected_package, 'Unreviewed package configuration')
    rows = preceding.graph_20261102.rows
    old, new = rows(base_lock), rows(lock)
    require(len(old) == len(new) == 1070 and set(old) == set(new), 'Lock path set changed')
    changed = {path for path in old if old[path] != new[path]}
    rolldown = REFRESH['vite/rolldown'][0]
    refreshed = {path: f"{path.rsplit('/', 1)[-1]}@{version}" for path, (version, _) in REFRESH.items()} | WASM
    refreshed |= {path: f"{path.removeprefix('vite/rolldown/')}@{rolldown}" for path in new
                  if path.startswith(BINDING) and path.count('/') == 3}
    require(changed == set(VERSIONS) | set(refreshed), 'Unexpected lock row change')
    require(all(new[path][0] == resolution for path, resolution in refreshed.items()), 'Unreviewed refresh')
    for name in ('vite', 'semver', 'hono'):
        copies = {path for path in new if new[path][0].startswith(name + '@')}
        require(copies <= set(REFRESH), f'Unreviewed copy: {name}')
    for name, version in VERSIONS.items():
        copies = [path for path in new if path == name or path.endswith('/' + name)]
        require(copies == [name] and new[name][0] == f'{name}@{version}', f'Unreviewed resolution: {name}')
    return {'base': BASE, 'entries': len(new), 'changed': sorted(changed), 'versions': VERSIONS,
            'refreshed': refreshed}


def verify_release_age(now):
    for name, published in [*PUBLISHED.items(), *((path, time) for path, (_, time) in REFRESH.items())]:
        require(now - datetime.fromisoformat(published) >= timedelta(hours=24), f'Release age: {name}')


def reviewed_installs():
    """Folder under node_modules -> (name, version). A later layer replaces an earlier one (hono)."""
    c6_main = preceding.graph_c6_main
    earlier = {name: row[1] for name, row in [*c6_main.graph_20261116.PINS.items(), *preceding.CHANGED.items()]}
    result = {name: (name, version) for name, version in (earlier | c6_main.INSTALLED | VERSIONS).items()}
    for path, (version, _) in REFRESH.items():
        parent, _, name = path.rpartition('/')
        result[f'{parent}/node_modules/{name}' if parent else name] = (name, version)
    return result


def installed(root=ROOT):
    modules, result = Path(root) / 'node_modules', {}
    for folder, reviewed in reviewed_installs().items():
        manifest = json.loads((modules / folder / 'package.json').read_text())
        require((manifest['name'], manifest['version']) == reviewed, f'Installed resolution drift: {folder}')
        result[folder] = reviewed[1]
    for name in ('hono', '@hono/node-server'):
        require(len(list(modules.rglob(name + '/package.json'))) == 1, f'Second installed copy: {name}')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('historical', type=Path)
    parser.add_argument('--installed', action='store_true')
    args = parser.parse_args()
    files = ['package.json', 'bun.lock']
    result = verify(*(preceding.read(args.historical / name) for name in files),
                    *(preceding.read(ROOT / name) for name in files),
                    (ROOT / PATCH).read_bytes(), (ROOT / 'tests/sec-dep-20261102/engine.json').read_bytes())
    verify_release_age(datetime.now(timezone.utc))
    if args.installed:
        result['installed'] = installed()
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
