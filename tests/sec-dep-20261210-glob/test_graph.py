"""Exact source and rejection checks for the reviewed changes after the #110 head."""
from datetime import datetime, timezone
from pathlib import Path
import sys
import unittest

import graph

historical = Path(sys.argv.pop(1))
paths = ('package.json', 'bun.lock')
args = [graph.preceding.read(root / name) for root in (historical, graph.ROOT) for name in paths]
args.extend((graph.ROOT / name).read_bytes() for name in (graph.PATCH, 'tests/sec-dep-20261102/engine.json'))


class Graph(unittest.TestCase):
    def test_exact_delta(self):
        result = graph.verify(*args)
        self.assertEqual(result['changed'], sorted([*graph.VERSIONS, *result['refreshed']]))
        self.assertEqual(len(result['refreshed']), 20)  # vite, rolldown, 15 bindings, wasm-runtime, 2 semver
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

    def test_release_age_boundary(self):
        with self.assertRaises(ValueError):
            graph.verify_release_age(datetime(2026, 12, 9, 17, 0, tzinfo=timezone.utc))
        graph.verify_release_age(datetime(2026, 12, 10, 0, 0, tzinfo=timezone.utc))


if __name__ == '__main__':
    unittest.main()
