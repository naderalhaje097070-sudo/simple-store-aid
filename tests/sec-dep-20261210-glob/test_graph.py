"""Exact source and rejection checks for the reviewed changes after the #110 head."""
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

import graph

historical = Path(sys.argv.pop(1))
paths = ('package.json', 'bun.lock')
args = [graph.preceding.read(root / name) for root in (historical, graph.ROOT) for name in paths]
args.extend((graph.ROOT / name).read_bytes() for name in (graph.PATCH, 'tests/sec-dep-20261102/engine.json'))


class Graph(unittest.TestCase):
    def test_exact_delta(self):
        result = graph.verify(*args)
        self.assertEqual(result['changed'], sorted([*graph.VERSIONS, *result['refreshed']]))
        self.assertEqual(len(result['refreshed']), 21)  # vite, rolldown, 15 bindings, wasm-runtime, 2 semver, hono
        self.assertEqual(result['entries'], 1070)

    def test_reject_every_mutated_input(self):
        for index, content in enumerate(args):
            with self.subTest(index=index):
                mutated = list(args)
                mutated[index] = content + (b' ' if isinstance(content, bytes) else ' ')
                with self.assertRaises(ValueError):
                    graph.verify(*mutated)

    def test_reject_old_minimatch(self):
        mutated = list(args)
        mutated[3] = mutated[3].replace('"minimatch@11.0.12"', '"minimatch@11.0.1"')
        with self.assertRaises(ValueError):
            graph.verify(*mutated)

    def deny_beyond_bytes(self, message, index, old, new, count=1):
        """The rule itself must refuse, even if the pinned hash of the changed file had been updated with it."""
        self.assertEqual(args[index].count(old), count)
        mutated = list(args)
        mutated[index] = args[index].replace(old, new)
        with self.assertRaisesRegex(ValueError, 'Unreviewed bytes'):
            graph.verify(*mutated)
        digest = hashlib.sha256(mutated[index].encode()).hexdigest()
        with mock.patch.dict(graph.EXPECTED, {paths[index - 2]: digest}), self.assertRaisesRegex(ValueError, message):
            graph.verify(*mutated)

    def test_reject_hono_package_pins(self):
        pin, old = '"hono": "4.13.28"', '"hono": "4.13.16"'
        self.deny_beyond_bytes('Unreviewed package configuration', 2, pin, old, count=2)
        for group in args[2].split('"resolutions"'):  # only overrides, then only resolutions, goes back
            self.deny_beyond_bytes('Unreviewed package configuration', 2, group, group.replace(pin, old))

    def test_reject_hono_lock_rows(self):
        row = next(line for line in args[3].splitlines() if line.startswith('    "hono": ['))
        old = next(line for line in args[1].splitlines() if line.startswith('    "hono": ['))
        server = '"@hono/node-server@2.1.6"'
        self.deny_beyond_bytes('Unexpected lock row change', 3, row, old)
        self.deny_beyond_bytes('Unreviewed refresh', 3, '"hono@4.13.28"', '"hono@4.13.27"')
        self.deny_beyond_bytes('Lock path set changed', 3, row, row + '\n\n' + row.replace('"hono"', '"nested/hono"', 1))
        self.deny_beyond_bytes('Unexpected lock row change', 3, server, '"@hono/node-server@2.1.5"')

    def test_release_age_boundary(self):
        day = timedelta(hours=24)
        for now, name in [(datetime(2026, 12, 9, 17, 0, tzinfo=timezone.utc), 'glob'),
                          (datetime(2026, 12, 10, 0, 0, tzinfo=timezone.utc), 'hono')]:  # glob is old enough here
            with self.assertRaisesRegex(ValueError, f'Release age: {name}$'):
                graph.verify_release_age(now)
        published = datetime.fromisoformat(graph.REFRESH['hono'][1])
        with self.assertRaisesRegex(ValueError, 'Release age: hono$'):
            graph.verify_release_age(published + day - timedelta(milliseconds=1))
        graph.verify_release_age(published + day)

    def test_reject_installed_drift(self):
        # Synthetic manifests: one workflow runs this file before the install.
        def write(folder, name, version):
            file = Path(root) / 'node_modules' / folder / 'package.json'
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(json.dumps({'name': name, 'version': version}))
            return file

        with tempfile.TemporaryDirectory(prefix='monjez-installed-') as root:
            for folder, reviewed in graph.reviewed_installs().items():
                write(folder, *reviewed)
            result = graph.installed(root)
            self.assertEqual((result['hono'], result['@hono/node-server']), ('4.13.28', '2.1.6'))
            for name, old in (('hono', '4.13.16'), ('@hono/node-server', '2.1.5')):
                write(name, name, old)
                with self.assertRaisesRegex(ValueError, f'Installed resolution drift: {name}$'):
                    graph.installed(root)
                write(name, name, result[name])
                second = write(f'@modelcontextprotocol/sdk/node_modules/{name}', name, result[name])
                with self.assertRaisesRegex(ValueError, f'Second installed copy: {name}$'):
                    graph.installed(root)
                second.unlink()
            self.assertEqual(graph.installed(root), result)


if __name__ == '__main__':
    unittest.main()
