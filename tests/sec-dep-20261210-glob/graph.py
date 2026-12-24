"""Admit only the reviewed dependency changes made after the reviewed #110 head.

SEC-DEP-20261210-B:       the owner-approved glob/minimatch refresh.
LOVABLE-BUILD-TARGET-01:  Lovable's own update of its Vite wrapper, 2.26.5 -> 2.28.0 (d8eb281).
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
    'package.json': 'b4aa2fb03440ae7f8f1461e0b460eaf701ec6263cb42f28ec47f3e19d8707ee3',
    'bun.lock': '66e3097a4264cb579204b82ebffa0bf17d1ec9638e1687a4deb4616df78488a8',
    'patches/minimatch@11.0.12.patch': '2680539772a5bce1f37f2e1e778c4a525014604586e1e9c201358a605738a22e',
    'tests/sec-dep-20261102/engine.json': 'df0526737b3fac23d512920d7bc5c21873a7b844b5c6d3f1df2b50c8f7f43f22',
}
LOVABLE = '@lovable.dev/vite-tanstack-config'
VERSIONS = {'glob': '14.0.9', 'minimatch': '11.0.12', '@isaacs/nonrecursive-glob-match': '1.1.0', LOVABLE: '2.28.0'}
PUBLISHED = {'glob': '2026-12-08T18:26:02.858+00:00', 'minimatch': '2026-12-08T18:07:54.116+00:00',
             '@isaacs/nonrecursive-glob-match': '2026-11-05T21:38:25.286+00:00', LOVABLE: '2026-11-26T09:51:08.677+00:00'}
PATCH = 'patches/minimatch@11.0.12.patch'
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
    expected_package['devDependencies'][LOVABLE] = VERSIONS[LOVABLE]
    expected_package['patchedDependencies'] = {'minimatch@11.0.12': PATCH}
    require(json.loads(package) == expected_package, 'Unreviewed package configuration')
    rows = preceding.graph_20261102.rows
    old, new = rows(base_lock), rows(lock)
    require(len(old) == len(new) == 1070 and set(old) == set(new), 'Lock path set changed')
    changed = {path for path in old if old[path] != new[path]}
    require(changed == set(VERSIONS), 'Unexpected lock row change')
    for name, version in VERSIONS.items():
        copies = [path for path in new if path == name or path.endswith('/' + name)]
        require(copies == [name] and new[name][0] == f'{name}@{version}', f'Unreviewed resolution: {name}')
    return {'base': BASE, 'entries': len(new), 'changed': sorted(changed), 'versions': VERSIONS}


def verify_release_age(now):
    for name, published in PUBLISHED.items():
        require(now - datetime.fromisoformat(published) >= timedelta(hours=24), f'Release age: {name}')


def installed():
    # C6-MAIN reviewed the wrapper at 2.26.5; this layer replaces that version and keeps its other checks.
    preceding.graph_c6_main.INSTALLED[LOVABLE] = VERSIONS[LOVABLE]
    result = preceding.installed()
    for name, version in VERSIONS.items():
        manifest = json.loads((ROOT / 'node_modules' / name / 'package.json').read_text())
        require((manifest['name'], manifest['version']) == (name, version), f'Installed resolution drift: {name}')
        result[name] = version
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
