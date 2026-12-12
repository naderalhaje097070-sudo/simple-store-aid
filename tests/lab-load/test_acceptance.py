"""Deterministic negative tests for LAB-LOAD-01 acceptance (no database).

Each test takes a report that passes and breaks exactly one condition; acceptance must then reject it.
Covers the Codex review of #114: missing original order ids, empty workloads, zero replay or conflict
counts, and worker failures that must reach the main process.
"""
import copy
from pathlib import Path
import sys
import threading
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from acceptance import EXPECTED_OPS, acceptance  # noqa: E402
import loadtest  # noqa: E402


def good():
    return {
        'ops': {op: {'n': 10} for op in EXPECTED_OPS},
        'error_total': 0, 'stale_request': 0, 'worker_failures': [],
        'invariants': {'successful_sales': 30, 'sales_without_order_id': 0, 'stock_conserved': True,
                       'order_count_matches_sales': True, 'replays': 10, 'replays_missing_order_id': 0,
                       'replays_mismatched': 0, 'conflicting_replays_refused': 10, 'conflicting_replays_accepted': 0},
    }


class Acceptance(unittest.TestCase):
    def rejects(self, mutate):
        r = copy.deepcopy(good())
        mutate(r)
        self.assertTrue(acceptance(r), 'mutation was accepted')

    def test_good_report_accepted(self):
        self.assertEqual(acceptance(good()), [])

    # Codex 1: a missing original order id fails replay validation
    def test_replay_missing_original_order_id(self):
        self.rejects(lambda r: r['invariants'].update(replays_missing_order_id=1))

    def test_replay_mismatch(self):
        self.rejects(lambda r: r['invariants'].update(replays_mismatched=1))

    def test_sale_without_order_id(self):
        self.rejects(lambda r: r['invariants'].update(sales_without_order_id=1))

    # Codex 2: an empty workload never passes, even with every counter equal at zero
    def test_empty_workload(self):
        def empty(r):
            r['ops'] = {}
            r['invariants'].update(successful_sales=0, replays=0, conflicting_replays_refused=0)
        self.rejects(empty)

    def test_missing_report_sections(self):
        self.assertTrue(acceptance({}))

    # Codex 3: every expected category must have run, replay and conflict included
    def test_each_category_required(self):
        for op in EXPECTED_OPS:
            with self.subTest(op=op):
                self.rejects(lambda r, op=op: r['ops'].pop(op))
                self.rejects(lambda r, op=op: r['ops'][op].update(n=0))

    def test_no_replays(self):
        self.rejects(lambda r: r['invariants'].update(replays=0))

    def test_no_conflicts_refused(self):
        self.rejects(lambda r: r['invariants'].update(conflicting_replays_refused=0))

    def test_conflict_accepted(self):
        self.rejects(lambda r: r['invariants'].update(conflicting_replays_accepted=1))

    # Codex 4: a worker failure is a rejection
    def test_worker_failure_rejected(self):
        self.rejects(lambda r: r.update(worker_failures=['OperationalError: connection refused']))

    def test_errors_stale_and_invariants(self):
        self.rejects(lambda r: r.update(error_total=1))
        self.rejects(lambda r: r.update(stale_request=1))
        self.rejects(lambda r: r['invariants'].update(stock_conserved=False))
        self.rejects(lambda r: r['invariants'].update(order_count_matches_sales=False))


class WorkerFailurePropagation(unittest.TestCase):
    def test_exception_escaping_a_worker_reaches_stats(self):
        original = loadtest.worker
        def boom(*_):
            raise RuntimeError('cannot connect')
        loadtest.worker = boom
        try:
            stats = loadtest.Stats()
            th = threading.Thread(target=loadtest.run_worker, args=('dsn', [], stats, 0, 1))
            th.start(); th.join()
        finally:
            loadtest.worker = original
        self.assertEqual(stats.worker_failures, ['RuntimeError: cannot connect'])
        report = good(); report['worker_failures'] = stats.worker_failures
        self.assertTrue(acceptance(report))


if __name__ == '__main__':
    unittest.main()
