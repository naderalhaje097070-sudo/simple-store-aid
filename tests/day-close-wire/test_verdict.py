#!/usr/bin/env python3
"""The verdict must not turn green on its own: every way of losing or bending a result is refused.
Also: required.json and the workflow still name what the tests contain.  Standard library only."""
import copy
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import verdict  # noqa: E402

REQUIRED = json.loads((HERE / 'required.json').read_text())
SHA, OTHER = 'a' * 40, 'b' * 40


def complete(kind):
    """Results in which everything required ran and passed."""
    out = {}
    for name, spec in REQUIRED[kind].items():
        out[name] = {**spec.get('facts', {}), **({spec['server']: '17.6'} if 'server' in spec else {})}
        for want in spec.get('lists', []):
            out[name][want['key']] = [{want['name']: n, want['passed']: n not in want.get('must_fail', [])} for n in want['cases']]
    return copy.deepcopy(out)


def judge(kind, files, source=SHA, stamp=SHA, server='17.6', required=REQUIRED):
    with tempfile.TemporaryDirectory() as d:
        if stamp is not None:
            (Path(d) / 'source.txt').write_text(stamp + '\n')
        for name, data in files.items():
            (Path(d) / name).write_text(data if isinstance(data, str) else json.dumps(data))
        return verdict.judge(kind, d, source, required, server)


def every_list():
    for kind, files in REQUIRED.items():
        for name, spec in files.items():
            for want in spec.get('lists', []):
                yield kind, name, want


class Verdict(unittest.TestCase):
    def refused(self, kind, files, text, **k):
        v = judge(kind, files, **k)
        self.assertFalse(v['passed'], text); self.assertTrue(any(text in p for p in v['problems']), (text, v['problems'][:3]))

    def test_complete_results_pass(self):
        for kind in REQUIRED:
            v = judge(kind, complete(kind)); self.assertEqual((v['problems'], v['passed']), ([], True))

    def test_each_missing_case_is_refused(self):
        for kind, name, want in every_list():
            for i, case in enumerate(want['cases']):
                files = complete(kind); del files[name][want['key']][i]
                with self.subTest(file=name, case=case):
                    self.refused(kind, files, 'did not run: ' + case)

    def test_each_case_with_the_opposite_result_is_refused(self):
        for kind, name, want in every_list():
            for i, case in enumerate(want['cases']):
                files = complete(kind); row = files[name][want['key']][i]; row[want['passed']] = not row[want['passed']]
                with self.subTest(file=name, case=case):
                    self.refused(kind, files, 'not caught by: ' if case in want.get('must_fail', []) else 'failed: ')

    def test_only_a_real_true_counts(self):
        for value in ('true', 1, None, [], 'passed'):
            for kind, name, want in every_list():
                files = complete(kind); files[name][want['key']][0][want['passed']] = value
                with self.subTest(file=name, value=value):
                    self.assertFalse(judge(kind, files)['passed'])

    def test_extra_and_repeated_cases_are_refused(self):
        for kind, name, want in every_list():
            files = complete(kind); files[name][want['key']].append({want['name']: 'something new', want['passed']: True})
            self.refused(kind, files, 'not on the required list')
            files = complete(kind); files[name][want['key']].append(files[name][want['key']][0])
            self.refused(kind, files, 'ran twice')

    def test_missing_empty_or_broken_file_is_refused(self):
        for kind, spec in REQUIRED.items():
            for name in spec:
                for text in (None, '', '{', '[]', 'null', '{}'):
                    files = complete(kind); files.pop(name)
                    if text is not None:
                        files[name] = text
                    with self.subTest(file=name, text=text):
                        self.refused(kind, files, name)

    def test_each_fact_is_checked(self):
        for kind, spec in REQUIRED.items():
            for name, s in spec.items():
                for field, value in s.get('facts', {}).items():
                    files = complete(kind); files[name][field] = 'other' if value is not True else 1
                    self.refused(kind, files, field)
                    files = complete(kind); del files[name][field]
                    self.refused(kind, files, 'no usable result')

    def test_skipped_cases_and_stand_in_extensions_are_refused(self):
        files = complete('stack'); files['upgrade-contract.json']['skipped'] = ['HTTP']
        self.refused('stack', files, 'skipped')
        files = complete('stack'); files['after.json']['stand_in_extensions'] = ['supabase_vault']
        self.refused('stack', files, 'stand_in_extensions')

    def test_other_server_or_other_commit_is_refused(self):
        for name, spec in REQUIRED['stack'].items():
            if 'server' in spec:
                files = complete('stack'); files[name][spec['server']] = '17.12'
                self.refused('stack', files, 'ran on server')
        for source, stamp in ((SHA, OTHER), (SHA, None), (SHA, ''), ('', ''), ('main', 'main')):
            self.assertFalse(judge('page', complete('page'), source=source, stamp=stamp)['passed'], (source, stamp))

    def test_requiring_nothing_is_refused(self):
        self.refused('page', {}, 'nothing is required', required={'page': {}})

    def test_the_command_exits_with_the_verdict(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / 'source.txt').write_text(SHA)
            for name, data in complete('page').items():
                (Path(d) / name).write_text(json.dumps(data))
            run = [sys.executable, str(HERE / 'verdict.py'), 'page', d, SHA]
            self.assertEqual(subprocess.run(run, capture_output=True).returncode, 0)
            (Path(d) / 'broken-unit.json').unlink()
            self.assertEqual(subprocess.run(run, capture_output=True).returncode, 1)

    def test_nothing_private_is_printed(self):
        text = verdict.clean('x eyJhbGciOi.eyJzdWIi.abc-_1 someone@example.com 11111111-2222-4333-8444-555555555555\x1b[31m\n::set-output')
        self.assertNotRegex(text, r'eyJ|@|11111111|\x1b|\n')


class StillConnected(unittest.TestCase):
    """The list of required cases is not the only copy: the sources must still have exactly those."""

    def cases(self, file, key):
        return next(w['cases'] for s in REQUIRED.values() for n, spec in s.items() if n == file for w in spec.get('lists', []) if w['key'] == key)

    def test_contract(self):
        found = {m[1]: m[2] for m in re.finditer(r"^@case\('((?:[^'\\]|\\.)+)'(.*)\)$", (ROOT / 'tests/close-day-for-date/contract.py').read_text(), re.M)}
        self.assertGreater(len(found), 20)
        self.assertEqual(sorted(self.cases('upgrade-contract.json', 'results')), sorted(n for n, t in found.items() if '@absent' not in t))
        self.assertEqual(sorted(self.cases('before-contract.json', 'results')), sorted(n for n, t in found.items() if '@absent' in t or '@legacy' in t))
        n = len(self.cases('before-contract.json', 'results'))   # lab.py reports the same run once more, as a summary
        self.assertEqual(REQUIRED['stack']['after.json']['facts']['legacy_before_upgrade'], f'{n}/{n}')

    def test_screen(self):
        found = {m[1]: m[2] for m in re.finditer(r"^@scenario\('((?:[^'\\]|\\.)+)'(.*)\)$", (HERE / 'browser.py').read_text(), re.M)}
        self.assertGreater(len(found), 20)
        self.assertEqual(sorted(self.cases('running.json', 'results')), sorted(n for n, t in found.items() if "'absent'" not in t))
        self.assertEqual(sorted(self.cases('absent.json', 'results')), sorted(n for n, t in found.items() if "'absent'" in t))

    def test_the_workflow_runs_the_verdict_and_cannot_be_skipped(self):
        text = (ROOT / '.github/workflows/day-close.yml').read_text()
        for line in ('verdict.py page "$RUNNER_TEMP/evidence" "$EXPECTED_SOURCE"', 'verdict.py stack "$e" "$EXPECTED_SOURCE" --server 17.6',
                     'python tests/release/test_upgrade_seed.py', "branches: [main, integration/g0-g1-reconcile-2026-10-18]", 'contents: read'):
            self.assertEqual(text.count(line), 1, line)
        for word in ('continue-on-error', 'paths:', 'paths-ignore', 'secrets.', 'pull_request_target', ': write'):
            self.assertNotIn(word, text)
        # one conditional step only: removing the stack
        self.assertEqual(re.findall(r'^\s+if: (.*)$', text, re.M), ['always()'])
        for name in REQUIRED['stack']:
            self.assertRegex(text, r'\b' + re.escape(name.removesuffix('.json')) + r'\b')


if __name__ == '__main__':
    unittest.main()
