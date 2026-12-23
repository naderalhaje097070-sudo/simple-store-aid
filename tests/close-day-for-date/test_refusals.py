#!/usr/bin/env python3
"""A lost server or a wrong answer must never pass for a refusal, and must leave a report that names it.
No database: psql is replaced by a small program that can crash, the API by a local server that can
answer anything. The same rules on the real image: docs/stack-crash-diag-01/NOTES.md. Standard library only."""
from contextlib import redirect_stdout
from http.server import BaseHTTPRequestHandler, HTTPServer
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FAKE_PSQL = r'''
import json, os, pathlib, sys
state = pathlib.Path(os.environ['FAKE_STATE']); s = json.loads(state.read_text()); app = state.parent / os.environ['PGAPPNAME']
def lost(text): print(text, file=sys.stderr); sys.exit(2)
if s['down']: lost('psql: error: connection to server failed: FATAL:  the database system is in recovery mode')
app.write_text(os.environ['PGUSER']); sql = sys.stdin.read(); now = json.loads(state.read_text())
if now['crashes'] != s['crashes'] and not s['witness_blind']: lost('server closed the connection unexpectedly')
if 'application_name=' in sql: print(int((state.parent / sql.split("application_name='")[1].split("'")[0]).exists()))
elif 'checkpointer' in sql: print(json.dumps({'version': '17.6', 'postmaster_start': 'same', 'checkpointer_start': None if s['hidden'] else s['crashes']}))
elif 'aclexplode' in sql:
    may = s['open'] or ('grant execute' in sql and s['finds_grants'])
    print(json.dumps({'acl': None, 'known': 'sandbox_exec' not in sql, 'listed': may, 'may': may}) if s['exists'] else '')
elif 'CRASH' in sql:
    state.write_text(json.dumps({**now, 'crashes': now['crashes'] + 1, 'down': 'FOR GOOD' in sql})); lost('server closed the connection unexpectedly')
elif 'REFUSED' in sql: print('ERROR:  ' + s['refusal'], file=sys.stderr); sys.exit(3)
elif 'commit' in sql: print('ok')
'''
CLOSED = '42501: permission denied for function f'


def load(name, env):
    with mock.patch.dict(os.environ, env):
        spec = importlib.util.spec_from_file_location('tested_' + name, HERE / f'{name}.py'); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


class Fake(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); self.dir = Path(d.name)
        (self.dir / 'psql').write_text(f'#!{sys.executable} -IS\n{FAKE_PSQL}'); (self.dir / 'psql').chmod(0o755); self.state()
        env = {'PATH': f"{self.dir}:{os.environ['PATH']}", 'FAKE_STATE': str(self.dir / 'state'), 'CI_ISOLATED_SUPABASE': '1', 'PGHOST': '127.0.0.1',
               'PGPORT': '54322', 'PGUSER': 'postgres', 'PGDATABASE': 'postgres', 'API_URL': ''}
        p = mock.patch.dict(os.environ, env); p.start(); self.addCleanup(p.stop); self.c = load('contract', {})
        self.c.time = SimpleNamespace(time=time.time, sleep=lambda s: time.sleep(min(s, .01)))   # nothing here has to be waited for

    def state(self, **k):
        (self.dir / 'state').write_text(json.dumps({'crashes': 0, 'down': False, 'witness_blind': False, 'hidden': False, 'open': False, 'exists': True,
                                                    'finds_grants': True, 'refusal': CLOSED, **k}))


class Report(Fake):
    def run_cases(self, *cases):
        """main() over these cases: (name, tag, SQL that has to be refused)."""
        def body(sql):
            def ask():
                if 'UNNOTICED' in sql:   # the case itself ends well
                    self.c.Call(sql).p.wait(20); return
                self.c.eq(self.c.Call(sql).result().get('state'), '42501')
            return ask
        self.c.CASES[:] = [(n, (tag,), body(sql)) for n, tag, sql in cases]; out = self.dir / 'out.json'
        with mock.patch.object(sys, 'argv', ['contract.py', str(out)]), redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as stop:
            self.c.main()
        r = json.loads(out.read_text()); return stop.exception.code, r, {x['name']: x for x in r['results']}

    def test_a_quiet_run_passes(self):
        code, r, by = self.run_cases(('a', '@denied', 'REFUSED'), ('b', '@denied', 'REFUSED'), ('plain', '@x', 'REFUSED'))
        self.assertEqual((code, r['server'], r['server_survived'], r['passed'], r['total']), (0, '17.6', True, 3, 3)); self.assertTrue(by['a']['server']['witness_alive'])

    def test_a_crash_is_charged_to_its_own_case_and_the_report_is_written(self):
        for flags in ({}, {'hidden': True}, {'witness_blind': True}):   # both signs, then each sign alone
            self.state(**flags)
            with self.subTest(flags):
                code, r, by = self.run_cases(('first', '@denied', 'REFUSED'), ('guilty', '@denied', 'CRASH'), ('last', '@denied', 'REFUSED'))
                self.assertEqual((code, r['server'], r['passed'], r['total']), (1, '17.6', 2, 3))
                self.assertTrue(by['guilty']['error'].startswith('SERVER_CRASH during a refused call. ')); self.assertFalse(by['guilty']['passed'])
                self.assertEqual((by['first']['passed'], by['last']['passed']), (True, True))
                self.assertEqual({by['guilty']['server'][k]['postmaster_start'] for k in ('before', 'after')}, {'same'})   # it would have missed the crash

    def test_a_crash_after_a_real_refusal_still_fails(self):
        def both():
            self.c.Call('REFUSED').result()
            try:
                self.c.Call('CRASH').result()
            except AssertionError:
                pass
        with mock.patch.object(self.c, 'eq', lambda *a: both()):
            code, _, by = self.run_cases(('hides it', '@denied', 'REFUSED'))
        self.assertEqual((code, by['hides it']['passed']), (1, False)); self.assertIn('SERVER_CRASH', by['hides it']['error'])

    def test_a_crash_among_the_other_cases_fails_the_run(self):
        code, r, _ = self.run_cases(('plain', '@x', 'UNNOTICED CRASH'), ('a', '@denied', 'REFUSED'))
        self.assertEqual((code, r['passed'], r['total'], r['server_survived']), (1, 2, 2, False))

    def test_a_server_that_stays_away_fails_every_case_that_is_left(self):
        code, r, by = self.run_cases(('guilty', '@denied', 'CRASH FOR GOOD'), ('left', '@denied', 'REFUSED'))
        self.assertEqual((code, r['server'], r['server_survived'], r['passed']), (1, '17.6', False, 0))
        self.assertIn('SERVER_CRASH', by['guilty']['error']); self.assertEqual(by['left']['error'], 'not run: the server did not answer')

    def test_no_server_at_all_still_writes_a_report(self):
        self.state(down=True); code, r, by = self.run_cases(('a', '@denied', 'REFUSED'), ('plain', '@x', 'REFUSED'))
        self.assertEqual((code, r['server'], r['passed'], r['total']), (1, None, 0, 2)); self.assertEqual({x['error'] for x in by.values()}, {'not run: the server did not answer'})


class Refusal(Fake):
    def answer(self, status, body):
        class Api(BaseHTTPRequestHandler):
            def do_POST(self):
                self.rfile.read(int(self.headers['Content-Length'])); self.send_response(status); self.end_headers(); self.wfile.write(json.dumps(body).encode())

            def log_message(self, *_):
                pass
        s = HTTPServer(('127.0.0.1', 0), Api); threading.Thread(target=s.serve_forever, args=(.01,), daemon=True).start(); self.addCleanup(s.server_close); self.addCleanup(s.shutdown)
        os.environ.update(API_URL=f'http://127.0.0.1:{s.server_port}', API_JWT_SECRET='synthetic')

    def denied(self, role='anon', sql='REFUSED'):
        self.c.denied('u', role, 'public.f(text)', sql, {})

    def fails(self, text, **k):
        with self.assertRaises(AssertionError) as e:
            self.denied(**k)
        self.assertIn(text, str(e.exception))

    def test_the_real_refusal_is_accepted_and_signs_in_as_the_api_does(self):
        self.denied(); body = {'code': '42501', 'message': 'permission denied for function f'}
        self.answer(401, body); self.denied('anon'); self.answer(403, body); self.denied('authenticated'); self.denied('service_role')
        self.assertEqual({p.read_text() for p in self.dir.glob('cdfd-*')}, {'postgres', 'authenticator'})   # the catalogue is asked as postgres

    def test_other_sql_answers_are_not_a_refusal(self):
        for refusal in ('42501: account_inactive', '42501: permission denied for function g', '42883: function public.f(text) does not exist', 'P0001: forbidden_role', '57P03: the database system is starting up'):
            with self.subTest(refusal):
                self.state(refusal=refusal); self.fails('anon: ')
        self.state(); self.fails('anon: ', sql='commit'); self.fails('server closed the connection', sql='CRASH')

    def test_other_http_answers_are_not_a_refusal(self):
        good = {'code': '42501', 'message': 'permission denied for function f'}
        for role, status, body in (('anon', 404, {'code': 'PGRST202', 'message': 'not found'}), ('anon', 404, good), ('anon', 200, {}), ('anon', 500, good), ('anon', 503, {'code': 'PGRST001'}), ('anon', 403, good),
                                   ('anon', 401, {'code': 'PGRST301'}), ('anon', 401, {}), ('authenticated', 401, good), ('authenticated', 403, {'code': '42501', 'message': 'account_inactive'})):
            with self.subTest((role, status, body)):
                self.answer(status, body); self.fails('over HTTP', role=role)

    def test_the_catalogue_is_asked_and_the_question_can_find_a_right(self):
        self.state(exists=False); self.fails('does not exist'); self.state(open=True); self.fails('rights of anon'); self.state(finds_grants=False); self.fails('a right that was given')


class DatabaseLog(unittest.TestCase):
    def setUp(self):
        self.d = load('dblog', {})

    def test_only_the_crash_is_taken_and_nothing_private(self):
        t = '2026-12-22 18:43:31.712 UTC'
        text = (f"{t} [1] LOG:  server process (PID 828) was terminated by signal 11: Segmentation fault\n"
                f"{t} [1] DETAIL:  Failed process was running: select public.close_day('someone@example.com 11111111-2222-4333-8444-555555555555 eyJhbGciOi.eyJzdWIi.abc')\n"
                f"172.18.0.1 {t} [9] postgres@postgres LOG:  statement: alter role x password 'hunter2'\n"
                f"172.18.0.1 {t} [9] postgres@postgres ERROR:  duplicate key (email)=(someone@example.com)\n{t} [1] LOG:  all server processes terminated; reinitializing\n")
        lines = self.d.crash_lines(text)
        self.assertEqual(lines, [f'{t} server process (PID 828) was terminated by signal 11: Segmentation fault', f'{t} Failed process was running: a call of public.close_day', f'{t} all server processes terminated; reinitializing'])
        self.assertEqual(self.d.crash_lines(f"{t} [1] LOG:  server process (PID 1) was terminated by signal 11: Segmentation fault\n{t} [1] DETAIL:  Failed process was running: alter role x password 'hunter2'\n")[1:], [f'{t} Failed process was running: another statement'])
        self.assertLessEqual(len(self.d.crash_lines(text * 500)), self.d.LIMIT)

    def test_a_normal_start_is_not_a_crash(self):
        self.assertEqual(self.d.crash_lines('2026-12-22 18:39:57.1 UTC [1] LOG:  database system is ready to accept connections\n'), [])


class StillConnected(unittest.TestCase):
    def test_every_denied_case_uses_the_strict_check(self):
        cases = [c for c in (HERE / 'contract.py').read_text().split('\n@case(')[1:] if "'@denied')" in c.split('\n')[0]]
        self.assertEqual(len(cases), 7)
        for body in cases:
            self.assertTrue('denied(' in body or "want = ('42501', 'permission denied for table day_closes')" in body
                            or re.search(r"eq\(\(c, v\['code'\]\), \(401, '42501'\), 'anonymous( over HTTP)?'\)", body), body)

    def test_ci_runs_this_file_the_client_route_and_shows_the_log(self):
        flow, lab = (ROOT / '.github/workflows/day-close.yml').read_text(), (HERE / 'lab.py').read_text()
        self.assertEqual(flow.count('python tests/close-day-for-date/test_refusals.py'), 1)
        self.assertNotIn('--refuse-as', flow + lab)
        self.assertEqual(flow.count('tests/close-day-for-date/lab.py'), 1); self.assertEqual(len(re.findall(r'"\$RUNNER_TEMP/sql-lab" --only', flow)), 4)
        self.assertEqual(flow.count('| python tests/close-day-for-date/dblog.py || true\n'), 1); self.assertIn('exit "$code"', flow)


if __name__ == '__main__':
    unittest.main()
