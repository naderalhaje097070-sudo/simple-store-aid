"""Exercise every required C7 path offline, including missing functions."""
import copy
import json
import unittest

from verify_c7_report import CHECKS, FUNCTIONS, LEDGER, unique_object, verify


class VerifyC7(unittest.TestCase):
    def setUp(self):
        self.good = dict(ro='on', ledger_rows=64, functions={
            name: dict.fromkeys(CHECKS, True) for name in FUNCTIONS
        }, **dict.fromkeys(LEDGER, True))

    def test_complete(self):
        self.assertEqual(len(LEDGER) + len(FUNCTIONS) * len(CHECKS), 26)
        verify(self.good)

    def test_required_paths(self):
        paths = [(key,) for key in LEDGER] + [
            ('functions', name, key) for name in FUNCTIONS for key in CHECKS]
        paths += [('functions', name) for name in FUNCTIONS] + [('functions',)]
        for path in paths:
            for value in (None, False, 1, 'true', 'missing'):
                with self.subTest(path=path, value=value), self.assertRaises(ValueError):
                    report = copy.deepcopy(self.good)
                    parent = report
                    for key in path[:-1]:
                        parent = parent[key]
                    if value == 'missing':
                        del parent[path[-1]]
                    else:
                        parent[path[-1]] = value
                    verify(report)

    def test_ledger_and_shape(self):
        for changes in (dict(ro='off'), dict(ledger_rows=63), dict(ledger_rows='64'), dict(extra=True)):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                verify({**self.good, **changes})
        with self.assertRaises(ValueError):
            json.loads('{"x":false,"x":true}', object_pairs_hook=unique_object)


if __name__ == '__main__':
    unittest.main()
