#!/usr/bin/env python3
"""The sign-in form test must not turn green on its own (AUTH-SSR-FORM-01-HARNESS-FIX-01).

A value found after a scenario, or a look that was not possible, fails it. The first is the page's fault
and counts for a broken copy, the second is the lab's and does not. Real browser and the real serve.mjs on
a tiny page; build.mjs on a tiny repository with a stand-in for the build. No application, no database.
"""
from concurrent.futures import ThreadPoolExecutor
import http.client
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

import browser as B
from caught import page_caught
import verdict

HERE = Path(__file__).resolve().parent
SHA = 'a' * 40
FORM = '<form><input id="auth-email"><input id="auth-password" type="password"></form>'
PAGE = """export default { async fetch(request) {
  const headers = new Headers({ "content-type": "text/html" });
  if (request.url.endsWith("/cookies")) for (const c of ["a=1; Path=/", "b=2; Path=/"]) headers.append("set-cookie", c);
  return new Response(%s, { headers });
} };""" % json.dumps(FORM)


def pages(folder, code=PAGE, deployment='{}'):
    """A build as serve.mjs expects it, with this server function."""
    server = Path(folder) / 'main/functions/__server.func'; server.mkdir(parents=True)
    (server / 'index.mjs').write_text(code)
    if deployment is not None:
        (Path(folder) / 'deployment.json').write_text(deployment)
    return folder


def opened(t):
    return B.Visitor(t, 'desktop').opens()


def sends_it(v):
    """The defect of AUTH-SSR-FORM-01: the password in the address."""
    v.page.goto(f'{v.t.origin}/auth?password={v.password}')


def crashes(v):
    try:
        v.page.goto('chrome://crash')
    except B.Error:
        pass


def nothing_wrong(t):
    opened(t).clean()


def found_after_its_own_look(t):
    v = opened(t); v.clean(); sends_it(v)


def crashed(t):
    crashes(opened(t))


def closed(t):
    opened(t).page.close()


def closed_before_its_own_look(t):
    v = opened(t); v.page.close(); v.clean()


def found_and_crashed(t):
    v = opened(t); sends_it(v); crashes(v)


def found_and_closed(t):
    v = opened(t); sends_it(v); v.page.close()


def second_visitor_leaks(t):
    opened(t); sends_it(opened(t))


def second_visitor_closed(t):
    opened(t); opened(t).page.close()


def nobody_came(t):
    pass


def page_never_opened(t):
    real = t.browser.new_context

    def without_pages(**look):
        context = real(**look); context.new_page = mock.Mock(side_effect=B.Error('no page')); return context
    t.browser = SimpleNamespace(new_context=without_pages)
    opened(t)


def wrong_page_then_crashed(t):
    crashes(opened(t)); raise AssertionError('the page is wrong')


def lab_error_and_found(t):
    sends_it(opened(t)); raise B.Error('a click timed out')


GOOD, LEAK, LAB = (True, None, False), (False, False, True), (False, True, False)   # passed, lab_problem, found
CASES = {nothing_wrong: GOOD,
         found_after_its_own_look: LEAK, found_and_crashed: LEAK, found_and_closed: LEAK, second_visitor_leaks: LEAK, lab_error_and_found: LEAK,
         crashed: LAB, closed: LAB, closed_before_its_own_look: LAB, second_visitor_closed: LAB, nobody_came: LAB, page_never_opened: LAB,
         wrong_page_then_crashed: LAB}


class LastLook(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(B.SCENARIOS, {f.__name__: f for f in CASES}, clear=True):
            server = B.Server(pages(d), 'main')

            def one(f):
                try:
                    return B.play(f.__name__, server, None, None)
                except Exception as e:   # noqa: BLE001 - then the scenario has no result at all
                    return {'stopped': type(e).__name__}
            try:
                with ThreadPoolExecutor(4) as x:
                    cls.rows = dict(zip(CASES, x.map(one, CASES)))
            finally:
                server.process.terminate(); server.process.wait(10); server.process.stdout.close()

    def case(self, f):
        row, want = self.rows[f], CASES[f]
        self.assertEqual((row.get('passed'), row.get('lab_problem'), row.get('found')), want, row)
        self.assertIs(page_caught([row]), want == LEAK, 'does it count for a broken copy?')
        self.assertIs(self.accepted(row), want == GOOD, 'does the verdict of the workflow accept it?')

    def accepted(self, row):
        """The verdict over complete results in which one scenario ended like this."""
        required = json.loads((HERE / 'required.json').read_text()); (name, spec), = required['auth-form'].items()
        report = {**spec['facts'], **{w['key']: [{w['name']: n, w['passed']: True} for n in w['cases']] for w in spec['lists']}}
        report['results'][0] = {**row, 'name': report['results'][0]['name']}
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / name).write_text(json.dumps(report)); (Path(d) / 'source.txt').write_text(SHA)
            return verdict.judge('auth-form', d, SHA, required)['passed']

    def test_every_visitor_is_counted(self):
        self.assertEqual(self.rows[second_visitor_leaks].get('pages_requested'), 3)

    def test_the_first_reason_is_kept(self):
        self.assertRegex(str(self.rows[wrong_page_then_crashed].get('error')), 'the page is wrong; last look: ')

    def test_no_result_holds_a_typed_value(self):
        text = json.dumps(list(self.rows.values()), ensure_ascii=False)
        self.assertTrue(B.USED); self.assertFalse(any(v in text for v in B.USED))


for _f in CASES:
    setattr(LastLook, f'test_{_f.__name__}', lambda self, f=_f: self.case(f))


class PageServer(unittest.TestCase):
    def why(self, *page):
        with tempfile.TemporaryDirectory() as d, self.assertRaises(RuntimeError) as caught, mock.patch.object(B.subprocess, 'Popen', side_effect=self.start):
            B.Server(pages(d, *page), 'main')
        return str(caught.exception)

    def start(self, *a, **k):
        self.process = REAL_POPEN(*a, **k); self.addCleanup(self.process.stdout.close); self.addCleanup(self.process.wait); self.addCleanup(self.process.kill)
        return self.process

    def test_it_says_why_it_did_not_start(self):
        self.assertIn('ENOENT', self.why(PAGE, None))

    def test_its_message_holds_no_address_and_no_token(self):
        why = self.why('throw new TypeError("someone@example.com eyJhbGciOi.eyJzdWIi.abc went wrong");')
        self.assertIn('TypeError', why); self.assertIn('went wrong', why); self.assertNotRegex(why, r'someone@|eyJ')

    def test_a_typed_value_in_its_message_is_withheld(self):
        with mock.patch.object(B, 'USED', ['Canary-made-up']):
            why = self.why('throw new TypeError("Canary-made-up went wrong");')
        self.assertIn('withheld', why); self.assertNotIn('Canary', why)

    def test_one_that_still_runs_is_stopped(self):
        why = self.why('console.log("something else first");' + PAGE)
        self.assertIsNotNone(self.process.poll(), 'still running'); self.assertIn('something else first', why)

    def test_every_cookie_arrives(self):
        with tempfile.TemporaryDirectory() as d:
            server = B.Server(pages(d), 'main')
            try:
                c = http.client.HTTPConnection(server.origin.removeprefix('http://'), timeout=20); c.request('GET', '/cookies'); r = c.getresponse(); r.read(); c.close()
            finally:
                server.process.terminate(); server.process.wait(10); server.process.stdout.close()
        self.assertEqual([v for k, v in r.getheaders() if k.lower() == 'set-cookie'], ['a=1; Path=/', 'b=2; Path=/'])
        self.assertEqual(r.getheader('content-type'), 'text/html')


REAL_POPEN = subprocess.Popen
# Stands in for scripts/build.mjs: fails for the copies whose fields have names, if it is told to.
BUILD = """import { appendFileSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { setTimeout as wait } from "node:timers/promises";
const say = (word) => appendFileSync(%s, word + "\\n"), fails = %s;
say("started");
if (fails && readFileSync("src/routes/auth.tsx", "utf8").includes('name="email"')) {
  await wait(300); say("ended"); throw new Error("this build fails");
}
await wait(fails ? 1200 : 10);
mkdirSync(".vercel/output", { recursive: true }); writeFileSync(".vercel/output/page", "new"); say("ended");
"""


class Build(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(ignore_cleanup_errors=True); self.addCleanup(d.cleanup)
        self.root, self.tmp, self.out, self.said = (Path(d.name) / n for n in ('repo', 'tmp', 'out', 'said'))
        for folder in (self.root / 'src/routes', self.root / 'scripts', self.root / 'node_modules/one', self.tmp):
            folder.mkdir(parents=True)
        shutil.copy(HERE.parents[1] / 'src/routes/auth.tsx', self.root / 'src/routes/auth.tsx')
        (self.root / '.gitignore').write_text('node_modules\n'); self.said.write_text('')
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True, capture_output=True)

    def build(self, fails=False):
        (self.root / 'scripts/build.mjs').write_text(BUILD % (json.dumps(str(self.said)), json.dumps(fails)))
        r = subprocess.run(['node', str(HERE / 'build.mjs'), str(self.out)], cwd=self.root, capture_output=True, text=True, timeout=60,
                           env={'PATH': os.environ['PATH'], 'TMPDIR': str(self.tmp), 'HOME': str(self.tmp)})
        self.copies, self.words = sorted(p.name for p in self.tmp.iterdir()), self.said.read_text().split()
        return r

    def test_a_complete_build(self):
        r = self.build(); self.assertEqual(r.returncode, 0, r.stderr)
        plan = json.loads((self.out / 'broken.json').read_text())
        self.assertEqual({p.name for p in self.out.iterdir()}, {'main', 'broken.json', 'deployment.json', *plan})
        self.assertEqual((self.copies, self.words.count('ended')), ([], 1 + len(plan)))

    def test_after_a_failed_build_nothing_is_left_and_nothing_runs(self):
        r = self.build(fails=True); self.assertNotEqual(r.returncode, 0); self.assertIn('this build fails', r.stderr)
        self.assertEqual((self.copies, list(self.out.iterdir())), ([], []))
        self.assertEqual((self.words.count('started'), self.words.count('ended')), (4, 4))

    def test_a_folder_with_an_older_run_is_refused_and_kept(self):
        self.out.mkdir(); (self.out / 'broken.json').write_text('{"older": []}')
        r = self.build(); self.assertNotEqual(r.returncode, 0); self.assertIn('not empty', r.stderr)
        self.assertEqual({p.name: p.read_text() for p in self.out.iterdir()}, {'broken.json': '{"older": []}'}); self.assertEqual((self.copies, self.words), ([], []))


if __name__ == '__main__':
    unittest.main()
