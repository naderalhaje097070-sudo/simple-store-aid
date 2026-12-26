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
import caught  # noqa: E402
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

    def test_long_lists_need_every_case_on_this_server_from_this_commit(self):
        """READ-LIMIT-01: its own exit code says nothing about a case that never ran."""
        name, key = 'read-limit.json', 'read-limit'
        for lost in ('results', 'broken'):
            files = complete(key); files[name][lost] = []
            self.refused(key, files, 'did not run: ')
            files = complete(key); del files[name][lost]
            self.refused(key, files, 'no usable result')
            for i, want in enumerate(REQUIRED[key][name]['lists'][lost == 'broken']['cases']):
                files = complete(key); files[name][lost][i] = {**files[name][lost][i], 'skipped': True}; del files[name][lost][i]['passed' if lost == 'results' else 'caught']
                with self.subTest(skipped=want):
                    self.refused(key, files, 'failed: ' + want)
        for server in ('17.12', '15.8', '', None):
            files = complete(key); files[name]['server'] = server
            self.refused(key, files, 'ran on server')
        files = complete(key); del files[name]['server']
        self.refused(key, files, 'no usable result')
        for source, stamp in ((SHA, OTHER), (OTHER, SHA), (SHA, None), (SHA, '')):
            self.refused(key, complete(key), 'not from the tested commit', source=source, stamp=stamp)

    def test_long_lists_command_exits_with_the_verdict(self):
        with tempfile.TemporaryDirectory() as d:
            file = Path(d) / 'read-limit.json'; (Path(d) / 'source.txt').write_text(SHA)
            run = [sys.executable, str(HERE / 'verdict.py'), 'read-limit', d, SHA, '--server', '17.6']
            good = complete('read-limit')['read-limit.json']; one = {**good, 'results': good['results'][:1], 'broken': [], 'passed': 1, 'total': 1}
            for data, code in ((good, 0), (one, 1), ({**good, 'server': '17.12'}, 1), (good, 0)):
                file.write_text(json.dumps(data)); self.assertEqual(subprocess.run(run, capture_output=True).returncode, code)
            file.unlink(); self.assertEqual(subprocess.run(run, capture_output=True).returncode, 1)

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


class Caught(unittest.TestCase):
    """A broken copy counts as caught only because of what it does, never because the lab failed."""

    def row(self, error):
        return {'passed': False, 'lab_problem': not caught.page_failed(error), 'error': str(error)}

    def test_a_wrong_page_is_caught(self):
        wrong = self.row(AssertionError('dates sent: 2 != 1'))
        self.assertTrue(caught.page_caught([wrong])); self.assertTrue(caught.page_caught([wrong, wrong]))

    def test_a_browser_or_lab_error_catches_nothing(self):
        class BrowserError(Exception):
            """Playwright's Error and TimeoutError are plain exceptions like this one."""
        wrong = self.row(AssertionError('wrong'))
        for e in (BrowserError('Page.goto: net::ERR_CONNECTION_REFUSED'), BrowserError('Locator.click: Timeout'), TimeoutError(), RuntimeError('slow'),
                  OSError('gone'), KeyError('x'), AssertionError('no SQL error: server closed the connection unexpectedly'),
                  AssertionError("{'ok': False, 'state': '53100', 'error': 'could not extend file: No space left on device', 'detail': None}")):
            with self.subTest(repr(e)):
                self.assertFalse(caught.page_caught([self.row(e)])); self.assertFalse(caught.page_caught([wrong, self.row(e)]))

    def test_no_result_or_a_passing_scenario_catches_nothing(self):
        wrong = self.row(AssertionError('wrong'))
        for rows in ([], [{'passed': True}], [wrong, {'passed': True}], [{'passed': False}], [{'passed': None, 'lab_problem': False}]):
            self.assertFalse(caught.page_caught(rows), rows)

    def contract(self, *failed, skipped=()):
        return {'results': [{'name': 'other', 'passed': True}, *({'name': n, 'passed': False, 'error': e} for n, e in failed)], 'skipped': list(skipped)}

    def test_sql_copy(self):
        good = self.contract(('named', 'row saved: 1 != 0'))
        self.assertEqual(caught.sql_not_caught(['named'], 1, good), [])
        for text, expected, code, report in (
                ('not caught by: named', ['named'], 1, self.contract(('other one', 'x'))),
                ('skipped: HTTP', ['named'], 1, self.contract(('named', 'x'), skipped=['HTTP'])),
                ('lost the server: named', ['named'], 1, self.contract(('named', 'SERVER_CRASH during a refused call. x'))),
                ('lost the server: last', ['named'], 1, self.contract(('named', 'x'), ('last', 'SERVER_CRASH during a refused call. '))),
                ('lost the server: named', ['named'], 1, self.contract(('named', 'no SQL error: server closed the connection unexpectedly'))),
                ('lost the server: named', ['named'], 1, self.contract(('named', "anon: '53100' != '42501'"))),
                ('exit 0', ['named'], 0, good), ('exit 2', ['named'], 2, good), ('nothing is expected', [], 1, good)):
            with self.subTest(text):
                self.assertIn(text, caught.sql_not_caught(expected, code, report))

    def test_the_runners_use_these_rules(self):
        page, sql = (HERE / 'browser.py').read_text(), (ROOT / 'tests/close-day-for-date/lab.py').read_text()
        self.assertEqual(page.count("'caught': page_caught("), 2); self.assertEqual(len(re.findall(r"'caught':", page)), 2)
        self.assertEqual(page.count('lab_problem=not page_failed(e)'), 1); self.assertEqual(page.count('lab_problem='), 1)
        self.assertRegex(page, r"try:\n\s+self\.page\.goto\("); self.assertEqual(page.count('.goto('), 1)
        self.assertEqual((sql.count('why = sql_not_caught(expected, code, c)'), sql.count('why = sql_not_caught(expected, code, x)')), (2, 1))   # the dated close and its fence; the rollback
        self.assertEqual((sql.count("'not_caught': why, 'ok': not why}"), sql.count("'not_caught': why, 'taken_back': same, 'ok': not why and same}")), (1, 2))


class StillConnected(unittest.TestCase):
    """The list of required cases is not the only copy: the sources must still have exactly those."""

    def cases(self, file, key):
        return next(w['cases'] for s in REQUIRED.values() for n, spec in s.items() if n == file for w in spec.get('lists', []) if w['key'] == key)

    def test_contract(self):
        found = {m[1]: m[2] for m in re.finditer(r"^@case\('((?:[^'\\]|\\.)+)'(.*)\)$", (ROOT / 'tests/close-day-for-date/contract.py').read_text(), re.M)}
        self.assertGreater(len(found), 20)
        self.assertEqual(sorted(self.cases('upgrade-contract.json', 'results')), sorted(n for n, t in found.items() if '@absent' not in t and not any(x in t for x in ('@fence', '@shut', '@rollback'))))
        self.assertEqual(sorted(self.cases('fence-contract.json', 'results')), sorted(n for n, t in found.items() if '@absent' not in t and not any(x in t for x in ('@open', '@client', '@rollback'))))
        self.assertEqual(sorted(self.cases('rollback-contract.json', 'results')), sorted(n for n, t in found.items() if '@absent' not in t and not any(x in t for x in ('@open', '@fence'))))
        self.assertEqual({x: sum(f"'{x}'" in t for t in found.values()) for x in ('@open', '@client', '@fence', '@shut', '@rollback')}, {'@open': 1, '@client': 2, '@fence': 2, '@shut': 3, '@rollback': 2})
        self.assertEqual({n for n, t in found.items() if ('@open' in t or '@client' in t) and '@legacy' not in t}, set())
        self.assertEqual(sorted(self.cases('before-contract.json', 'results')), sorted(n for n, t in found.items() if '@absent' in t or '@legacy' in t))
        n = len(self.cases('before-contract.json', 'results'))   # lab.py reports the same run once more, as a summary
        self.assertEqual(REQUIRED['stack']['after.json']['facts']['legacy_before_upgrade'], f'{n}/{n}')

    def test_fence(self):
        """What the fence is tested against is named here as well: a broken copy cannot leave both lists unseen."""
        text = (ROOT / 'tests/close-day-for-date/lab.py').read_text(); sys.path.insert(0, str(ROOT / 'tests/close-day-for-date'))
        import lab
        self.assertEqual(self.cases('fence_negative.json', 'given_back'), list(lab.GIVEN_BACK))
        steps = self.cases('fence_negative.json', 'missing_steps')
        self.assertEqual(steps[:len(lab.FENCE_STEPS)], list(lab.FENCE_STEPS)); self.assertEqual(len(steps), len(lab.FENCE_STEPS) + 4)
        for name in steps[len(lab.FENCE_STEPS):] + self.cases('fence.json', 'results') + self.cases('role.json', 'results'):
            self.assertIn(name, text)
        # Every statement of the fence that takes something away has a copy without it.
        fence = (lab.MIGRATIONS / lab.FENCE).read_text(); taken = re.findall(r'^ *(?:REVOKE|DROP POLICY) .*;$', fence, re.M)
        self.assertEqual(sorted(taken), sorted(step for step, _ in lab.FENCE_STEPS.values())); self.assertEqual(len(taken), 7)

    def test_rollback(self):
        """rollback.sql is one grant. What the fence takes away and it does not give back is tested by name."""
        import lab
        sql = [x.strip() for x in re.sub(r'^--.*$', '', lab.ROLLBACK.read_text(), flags=re.M).split(';') if x.strip()]
        self.assertEqual(sql, ['BEGIN', "SET LOCAL lock_timeout = '5s'", 'GRANT EXECUTE ON FUNCTION public.close_day(text) TO authenticated', 'COMMIT'])
        self.assertEqual(self.cases('rollback.json', 'too_wide'), list(lab.TOO_WIDE))
        for right in ('INSERT', 'UPDATE', 'DELETE', 'TRUNCATE'):
            self.assertIn(f'{right.lower()}_to_service_role', lab.TOO_WIDE); self.assertIn(right, lab.OLD_RIGHTS)
        text = (ROOT / 'tests/close-day-for-date/lab.py').read_text()
        for name in self.cases('rollback.json', 'results'):
            self.assertEqual(text.count(f"'{name}'"), 1, name)

    def test_screen(self):
        found = {m[1]: m[2] for m in re.finditer(r"^@scenario\('((?:[^'\\]|\\.)+)'(.*)\)$", (HERE / 'browser.py').read_text(), re.M)}
        self.assertGreater(len(found), 20)
        self.assertEqual(sorted(self.cases('running.json', 'results')), sorted(n for n, t in found.items() if "'absent'" not in t))
        self.assertEqual(sorted(self.cases('absent.json', 'results')), sorted(n for n, t in found.items() if "'absent'" in t))

    def test_first_login(self):
        """Its scenarios are compared by the verdict itself: one that is not listed, or not run, fails."""
        made = re.findall(r'^  ([a-z_]+): \[$', (ROOT / 'tests/first-login/build.mjs').read_text(), re.M)
        self.assertEqual(sorted(REQUIRED['first-login']['first-login.json']['lists'][1]['cases']), sorted(made))
        cases = REQUIRED['first-login']['first-login.json']['lists'][0]['cases']
        for device in ('phone', 'desktop'):
            self.assertEqual([n for n in cases if n.startswith(f'first sign-in, {device} ')], [f'first sign-in, {device} {i}' for i in range(1, 11)])

    def test_toast_timer(self):
        """Its scenarios, its broken copies and its step in the job are the ones that are required."""
        page = (ROOT / 'tests/toast-timer/browser.py').read_text(); wire = (HERE / 'broken.mjs').read_text()
        self.assertEqual(self.cases('toast-timer.json', 'results'), re.findall(r"^@?scenario\('([^']+)'", page, re.M))
        copies = wire[wire.index('const TOAST = {'):wire.index('const [target')]
        self.assertEqual(self.cases('toast-timer.json', 'broken'), re.findall(r'^  ([a-z_]+): \[', copies, re.M))
        self.assertEqual((page.count("'caught': page_caught("), page.count('lab_problem=not page_failed(e)')), (1, 1))
        job = (ROOT / '.github/workflows/day-close.yml').read_text().split('\n  stack:\n')[0]
        for line in ('node tests/c5-journey/build.mjs "$RUNNER_TEMP/toast/main"\n', 'node tests/day-close-wire/broken.mjs "$RUNNER_TEMP/toast/broken" --toast\n',
                     'python tests/toast-timer/browser.py "$RUNNER_TEMP/evidence" --pages "$RUNNER_TEMP/toast"\n'):
            self.assertEqual(job.count(line), 1, line)

    def test_long_lists(self):
        """Its scenarios, its broken pages and its step in the job are the ones that are required."""
        page = (ROOT / 'tests/read-limit/browser.py').read_text(); copies = (ROOT / 'tests/read-limit/broken.mjs').read_text()
        sizes = re.search(r'^for rows in \(([\d, ]+)\):\n    size\(rows\)$', page, re.M)[1].split(', ')
        by_size = re.findall(r"^    @scenario\(f'\{n\}( [^'{}]+)'\)$", page, re.M); self.assertEqual(len(by_size), 1)
        named = re.findall(r"^(?:@scenario|during)\('([^']+)'", page, re.M)
        self.assertEqual(self.cases('read-limit.json', 'results'), [n + by_size[0] for n in sizes] + named)
        self.assertEqual(len(re.findall(r'@scenario\(', page)), 1 + 1 + len(re.findall(r'^@scenario\(', page, re.M)))   # by size, by change, by name: no other way
        plan = dict(re.findall(r'^  ([a-z_]+): \{\n(.*?)^  \},$', copies[copies.index('const BROKEN = {'):copies.index('const [target')], re.M | re.S))
        self.assertEqual(self.cases('read-limit.json', 'broken'), sorted(n for n, body in plan.items() if re.search(r'^    page: \[\w', body, re.M)))
        self.assertEqual(page.count("'caught': page_caught("), 1); self.assertEqual(page.count('lab_problem=not page_failed(e)'), 1)
        job = (ROOT / '.github/workflows/day-close.yml').read_text().split('\n  stack:\n')[1]
        for line in ('node tests/read-limit/broken.mjs /tmp/day-close-pages/read-limit\n',
                     '"$RUNNER_TEMP/as-tester" tests/read-limit/browser.py --bundle /tmp/day-close-pages/main --broken /tmp/day-close-pages/read-limit 2> "$RUNNER_TEMP/read-limit-private.log" \\\n',
                     'verdict.py read-limit "$e" "$EXPECTED_SOURCE" --server 17.6 || bad=1\n'):
            self.assertEqual(job.count(line), 1, line)
        copied = re.search(r'^          for f in (.+); do$', job, re.M)[1].split()   # results the job hands to the verdict
        self.assertEqual(sorted(copied), sorted(n.removesuffix('.json') for k in ('stack', 'first-login', 'read-limit') for n in REQUIRED[k] if n != 'types-match.json'))

    def test_the_workflow_runs_the_verdict_and_cannot_be_skipped(self):
        text = (ROOT / '.github/workflows/day-close.yml').read_text()
        for line in ('verdict.py page "$RUNNER_TEMP/evidence" "$EXPECTED_SOURCE"', 'verdict.py stack "$e" "$EXPECTED_SOURCE" --server 17.6 || bad=1',
                     'verdict.py first-login "$e" "$EXPECTED_SOURCE" --server 17.6 || bad=1', 'exit "$bad"',
                     'python tests/release/test_upgrade_seed.py', "branches: [main, integration/g0-g1-reconcile-2026-10-18]", 'contents: read'):
            self.assertEqual(text.count(line), 1, line)
        for word in ('continue-on-error', 'paths:', 'paths-ignore', 'secrets.', 'pull_request_target', ': write'):
            self.assertNotIn(word, text)
        # one conditional step only: removing the stack
        self.assertEqual(re.findall(r'^\s+if: (.*)$', text, re.M), ['always()'])
        for name in [*REQUIRED['stack'], *REQUIRED['first-login']]:
            self.assertRegex(text, r'\b' + re.escape(name.removesuffix('.json')) + r'\b')


if __name__ == '__main__':
    unittest.main()
