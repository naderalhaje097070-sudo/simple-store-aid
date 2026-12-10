"""Actual delta plus adversarial controls for SEC-DEP-20261210."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import graph  # noqa: E402

root = Path(__file__).resolve().parents[2]
b_pkg, b_lock = graph.show(graph.BASE, 'package.json'), graph.show(graph.BASE, 'bun.lock')
prepared = Path(sys.argv.pop(1)) if len(sys.argv) > 1 else root
a_pkg, a_lock = graph.read(prepared / 'package.json'), graph.read(prepared / 'bun.lock')
WS_NEW = graph.LINES[2][1]


class Graph(unittest.TestCase):
    def deny(self, pkg=None, lock=None, base_pkg=None, base_lock=None):
        with self.assertRaises(ValueError):
            graph.verify(b_pkg if base_pkg is None else base_pkg, b_lock if base_lock is None else base_lock,
                         a_pkg if pkg is None else pkg, a_lock if lock is None else lock)

    def test_actual_delta(self):
        r = graph.verify(b_pkg, b_lock, a_pkg, a_lock)
        self.assertEqual(r['entries'], 1070)
        self.assertEqual(r['changed'], ['cross-spawn', 'dompurify', 'terser', 'ws'])

    def test_history_c6_main_still_proven(self):
        self.assertEqual(len(graph.c6_history()['changed']), 13)

    def test_base_equals_c6_main_head(self):
        for name in ['package.json', 'bun.lock']:
            self.assertEqual(graph.show(graph.C6_HEAD, name), graph.show(graph.BASE, name), name)

    # Wrong inputs
    def test_wrong_base_package(self): self.deny(base_pkg=b_pkg + ' ')
    def test_wrong_base_lock(self): self.deny(base_lock=b_lock + ' ')
    def test_unchanged_base_is_not_this_delta(self): self.deny(lock=b_lock)

    # package.json: only the existing dompurify pin moves, in both groups
    def test_package_unchanged_base(self): self.deny(pkg=b_pkg)
    def test_package_dompurify_one_group_only(self):
        self.deny(pkg=a_pkg.replace('"dompurify": "3.5.1"', '"dompurify": "3.4.17"', 1))
    def test_package_dompurify_other_version(self):
        self.deny(pkg=a_pkg.replace('"dompurify": "3.5.1"', '"dompurify": "3.5.0"'))
    def test_package_override_added(self):
        p = json.loads(a_pkg); p['overrides']['ws'] = '8.23.1'
        self.deny(pkg=json.dumps(p, indent=2) + '\n')
    def test_package_whitespace(self): self.deny(pkg=a_pkg.replace('{\n', '{ \n', 1))

    # Each reviewed row is required
    def test_each_row_reverted(self):
        for a, b in graph.LINES:
            with self.subTest(row=a[:20]):
                self.deny(lock=a_lock.replace(b, a))

    # Version, integrity, registry and metadata are pinned
    def test_dompurify_still_vulnerable(self):
        self.deny(lock=a_lock.replace('"dompurify@3.5.1"', '"dompurify@3.4.18"'))
    def test_dompurify_header_without_row(self):
        a, b = graph.LINES[4]
        self.deny(lock=a_lock.replace(b, a))
    def test_other_ws_version(self): self.deny(lock=a_lock.replace('"ws@8.23.1"', '"ws@8.23.2"'))
    def test_vulnerable_version_with_new_integrity(self):
        self.deny(lock=a_lock.replace('"cross-spawn@7.1.2"', '"cross-spawn@7.0.6"'))
    def test_integrity_swapped(self):
        i = a_lock.index(WS_NEW); j = a_lock.index('sha512-', i)
        self.deny(lock=a_lock[:j] + 'sha512-unreviewed' + a_lock[j + 20:])
    def test_registry_swap(self):
        self.deny(lock=a_lock.replace('["ws@8.23.1", ""', '["ws@8.23.1", "https://evil.example/ws-8.23.1.tgz"'))
    def test_dependency_metadata_changed(self):
        self.deny(lock=a_lock.replace('"cross-spawn@7.1.2", "", { "dependencies": { "path-key": "^3.1.0"',
                                      '"cross-spawn@7.1.2", "", { "dependencies": { "path-key": "^4.0.0"'))
    def test_peer_metadata_changed(self):
        self.deny(lock=a_lock.replace('"ws@8.23.1", "", { "peerDependencies": { "bufferutil": "^4.0.1"',
                                      '"ws@8.23.1", "", { "peerDependencies": { "bufferutil": "^5.0.0"'))

    # Graph shape
    def test_extra_hidden_copy(self):
        self.deny(lock=a_lock + '\n    "hidden/ws": ["ws@8.21.0", "", {}, "sha512-hidden"],\n')
    def test_removed_row(self):
        i = a_lock.index('    "zod": ['); j = a_lock.index('\n\n', i)
        self.deny(lock=a_lock[:i] + a_lock[j + 2:])
    def test_unrelated_row_changed(self): self.deny(lock=a_lock.replace('"zod@4.6.6"', '"zod@4.6.7"', 1))
    def test_hono_row_reverted(self):
        a, b = graph.graph_c6_main.graph_20261116.LINES[3]
        self.deny(lock=a_lock.replace(b, a))
    def test_lock_crlf_single_line(self): self.deny(lock=a_lock.replace('\n', '\r\n', 1))

    # The advisory floor and dependent ranges are enforced independently of the byte check
    def test_advisory_floor_is_enforced(self):
        saved = graph.CHANGED
        try:
            graph.CHANGED = {**saved, 'ws': ('8.21.0', '8.23.1', '8.24.0')}
            self.deny()
        finally:
            graph.CHANGED = saved

    def test_dependent_range_is_enforced(self):
        saved = graph.DEPENDENT_RANGES
        try:
            graph.DEPENDENT_RANGES = {**saved, 'terser': ['^5.52.0']}
            self.deny()
        finally:
            graph.DEPENDENT_RANGES = saved

    def test_caret_semantics(self):
        self.assertTrue(graph._caret('^7.0.6', '7.1.2'))
        self.assertFalse(graph._caret('^7.0.6', '8.0.0'))
        self.assertFalse(graph._caret('^7.1.3', '7.1.2'))

    def test_release_age_and_reviewed_files_unchanged(self):
        for name in graph.UNCHANGED:
            self.assertEqual((root / name).read_bytes(), graph.show(graph.BASE, name, binary=True), name)
        self.assertIn('minimumReleaseAge = 86400', (root / 'bunfig.toml').read_text())

    def test_recorded_publish_times_clear_release_age(self):
        # Recorded from the npm registry when this delta was reviewed (2026-12-10); all older than 24h.
        for when in graph.PUBLISHED.values():
            self.assertLess(when, '2026-12-09T00:00:00Z')


if __name__ == '__main__':
    unittest.main()
