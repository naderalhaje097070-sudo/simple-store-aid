"""Exact source and rejection checks for the reviewed changes after the #110 head."""
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import sys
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
        self.assertEqual(result['changed'], sorted(graph.VERSIONS))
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

    def test_reject_other_lovable_wrapper(self):
        """The rules themselves refuse, even if the pinned hash of the changed file is updated with it."""
        name, old = f'"{graph.LOVABLE}": ', f'"{graph.LOVABLE}@2.28.0"'
        for index, before, after, message in [
            (2, name + '"2.28.0"', name + '"2.26.5"', 'Unreviewed package configuration'),
            (2, name + '"2.28.0"', name + '"^2.28.0"', 'Unreviewed package configuration'),
            (3, old, f'"{graph.LOVABLE}@2.28.1"', 'Unreviewed resolution'),
        ]:
            with self.subTest(after=after):
                self.assertEqual(args[index].count(before), 1)
                mutated = list(args)
                mutated[index] = args[index].replace(before, after)
                digest = hashlib.sha256(mutated[index].encode()).hexdigest()
                with mock.patch.dict(graph.EXPECTED, {paths[index - 2]: digest}):
                    with self.assertRaisesRegex(ValueError, message):
                        graph.verify(*mutated)

    def test_release_age_boundary(self):
        with self.assertRaises(ValueError):
            graph.verify_release_age(datetime(2026, 12, 9, 17, 0, tzinfo=timezone.utc))
        graph.verify_release_age(datetime(2026, 12, 10, 0, 0, tzinfo=timezone.utc))


if __name__ == '__main__':
    unittest.main()
