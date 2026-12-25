#!/usr/bin/env python3
"""AUTH-SSR-FORM-01: what is typed into the sign-in form never leaves by an address or a log.

The app as Vercel gets it, with its server page. A person types before the script has run, while it
is blocked or late, or with JavaScript off; and signs in or up as usual. Every scenario makes its own
random email, name and password and then looks for them in: the address, the history, the address and
the referrer of every request, bodies sent to the app, the browser console, the server's log.
They may only stand in the body of the one request to Auth.

The values are never written down: results hold names, counts and true/false, and the run fails if
its own result or output contains one.

After every scenario all its visitors are looked at once more. A value that is found then fails the
scenario; so does a look that was not possible, as a problem of the lab. test_browser.py proves both.

usage: browser.py OUT --pages DIR [--stack STATUS.json] [--only TEXT] [--shots DIR]
Build DIR first:  node tests/auth-form/build.mjs DIR
Without --stack the browser answers for Auth. With it, sign-in and sign-up reach a disposable local
stack; only the scenarios about refusals and lost connections are still answered here.
"""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import threading
import time
from urllib.parse import quote, quote_plus
import urllib.request

from playwright.sync_api import Error, expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'day-close-wire'))
from caught import page_caught  # noqa: E402
from verdict import clean as without_secrets  # noqa: E402

API = 'http://127.0.0.1:54321'
WAITING, SIGN_IN, SIGN_UP, NEW = 'جاري تجهيز الصفحة…', 'دخول', 'إنشاء حساب', 'حساب جديد'
WRONG, NEEDS_JS, SLOW = 'بيانات الدخول غير صحيحة', 'يحتاج تسجيل الدخول إلى JavaScript', 'إذا طال التجهيز'
SENT_MAIL, REFUSED, FAILED = 'إذا كان هذا البريد غير مسجّل', 'تعذّر إنشاء الحساب الآن', 'حدث خطأ، حاول مرة أخرى'
NOT_LOOKED = 'not every place could be looked at'
SCENARIOS, USED = {}, []


def scenario(name, *args):
    def add(f):
        for device in ('phone', 'desktop'):
            SCENARIOS[f'{name}, {device}'] = lambda t, d=device: f(Visitor(t, d), *args)
        return f
    return add


def eq(a, b, what):
    assert a == b, f'{what}: {a!r} != {b!r}'


class Visitor:
    """One person with made-up credentials in one browser context."""
    def __init__(self, t, device):
        self.t, key = t, secrets.token_hex(8)
        self.email, self.password, self.name = f'canary-{key}@mongezz.test', f'Canary-{secrets.token_hex(10)}!9', f'canary name {key}'
        self.values = {v for x in (self.email, self.password, self.name, key) for v in (x, quote(x), quote_plus(x))}
        USED.extend(self.values)
        look = {k: v for k, v in t.pw.devices['iPhone 13'].items() if k != 'default_browser_type'} if device == 'phone' else {'viewport': {'width': 1280, 'height': 800}}
        self.look = {**look, 'locale': 'ar', 'service_workers': 'block'}
        self.device, self.seen, self.sent, self.documents, self.held = device, [], [], 0, None

    def opens(self, scripts='run', javascript=True):
        """scripts: run | late (until release) | blocked"""
        self.context = self.t.browser.new_context(**self.look, java_script_enabled=javascript)
        self.t.visitors.append(self)
        self.context.on('request', self.request)
        self.context.on('console', lambda m: self.note('console', m.text))
        self.context.on('weberror', lambda e: self.note('console', str(e.error)))
        if scripts == 'blocked':
            self.context.route('**/*.js', lambda route: route.abort())
        if scripts == 'late':
            self.held = []
            self.context.route('**/*.js', lambda route: route.continue_() if self.held is None else self.held.append(route))
        self.page = self.context.new_page()
        self.page.set_default_timeout(10_000)
        self.page.on('framenavigated', lambda f: self.note('address', f.url))
        self.page.goto(self.t.origin + '/auth', wait_until='commit')
        self.page.locator('#auth-password').wait_for()
        return self

    def release(self):
        held, self.held = self.held, None
        for route in held:
            route.continue_()

    def note(self, channel, text):
        self.seen.append((channel, text))

    def request(self, r):
        self.note('request address', r.url); self.note('referrer', r.headers.get('referer', ''))
        self.documents += r.is_navigation_request()
        if not r.url.startswith(API + '/auth/v1/'):
            self.note('body to the app', r.post_data or '')
        elif r.method == 'POST':
            self.sent.append(r.url.split('?')[0].rsplit('/', 1)[1])

    def search(self):
        """Where a value was found (names of places only), and whether every place could be looked at."""
        try:
            self.note('address', self.page.url)
            self.note('history', self.page.evaluate('JSON.stringify(navigation.entries().map(e => e.url))'))
            whole = True
        except Exception:   # noqa: BLE001 - the page crashed, was closed or never opened: its history cannot be read
            whole = False
        self.note('server log', '\n'.join(self.t.log))
        return sorted({channel for channel, text in self.seen if any(v in text for v in self.values)}), whole

    def clean(self):
        found, whole = self.search()
        eq(found, [], 'found in')
        if not whole:
            raise Error(NOT_LOOKED)

    def answers(self, kind):
        """What Auth says: right | wrong | new | refused | down | hold. The first three are real with --stack."""
        if self.t.stack and kind in ('right', 'wrong', 'new'):
            if kind == 'right':
                self.t.create(self.email, self.password)
            return
        user = {'id': '00000000-0000-4000-8000-0000000000f1', 'aud': 'authenticated', 'role': 'authenticated', 'email': self.email,
                'app_metadata': {}, 'user_metadata': {}, 'created_at': '2026-12-24T00:00:00Z', 'identities': [{'id': 'x', 'provider': 'email'}]}
        part = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).decode().rstrip('=')   # noqa: E731
        token = '.'.join((part({'alg': 'none', 'typ': 'JWT'}), part({'sub': user['id'], 'exp': int(time.time()) + 3600}), 'x'))
        session = {'access_token': token, 'refresh_token': 'synthetic', 'token_type': 'bearer', 'expires_in': 3600, 'user': user}
        replies = {'right': (200, session), 'hold': (200, session), 'new': (200, user),
                   'wrong': (400, {'code': 'invalid_credentials', 'message': 'Invalid login credentials'}),
                   'refused': (400, {'code': 'email_address_invalid', 'message': f'Email address "{self.email}" is invalid'})}

        def answer(route):
            path = route.request.url.split('?')[0]
            if route.request.method == 'POST' and '/auth/v1/' in path:
                if kind == 'down':
                    return route.abort('connectionreset')
                if kind == 'hold':
                    return self.waiting.append(lambda: say(route, *replies[kind]))
                return say(route, *replies[kind])
            say(route, 200, user if path.endswith('/user') else [])

        def say(route, status, body):
            route.fulfill(status=status, content_type='application/json', body=json.dumps(body),
                          headers={'Access-Control-Allow-Origin': '*', 'X-Supabase-Api-Version': '2024-01-01', 'Access-Control-Expose-Headers': '*'})
        self.waiting = []
        self.context.route(API + '/**', answer)

    def button(self, name):
        return self.page.locator('form').get_by_role('button', name=name, exact=True)

    def types(self):
        """As fingers do: whatever the page allows."""
        for field, text in (('#auth-email', self.email), ('#auth-password', self.password)):
            self.page.locator(field).click(force=True); self.page.keyboard.type(text)

    def submits(self, how):
        if how == 'Enter':
            self.page.keyboard.press('Enter')
        else:
            self.page.locator('form button[type=submit]').click(force=True, no_wait_after=True)

    def tries_early(self, how):
        """Before the script: types and submits, or the browser fills the fields and something submits the form."""
        if how in ('Enter', 'click'):
            self.types(); self.submits(how)
        else:
            self.page.evaluate("""([email, password, enable]) => {
                if (enable) document.querySelectorAll('fieldset').forEach((f) => f.removeAttribute('disabled'));
                document.querySelector('#auth-email').value = email;
                document.querySelector('#auth-password').value = password;
                document.querySelector('form').requestSubmit();
            }""", [self.email, self.password, how == 'fields enabled from outside'])
        self.page.wait_for_timeout(1000)
        self.page.locator('#auth-password').wait_for()
        self.clean(); eq(self.sent, [], 'requests to Auth')
        if how in ('Enter', 'click'):
            eq(self.documents, 1, 'pages requested'); self.waits()

    def waits(self):
        expect(self.button(WAITING)).to_be_disabled()
        for field in ('#auth-email', '#auth-password'):
            expect(self.page.locator(field)).to_be_disabled(); expect(self.page.locator(field)).to_have_value('')

    def ready(self):
        expect(self.button(SIGN_IN)).to_be_enabled()
        expect(self.page.get_by_text(SLOW)).to_have_count(0)

    def fills(self):
        self.page.fill('#auth-email', self.email); self.page.fill('#auth-password', self.password)

    def says(self, text):
        expect(self.page.get_by_text(text)).to_be_visible()

    def leaves(self):
        try:
            self.page.wait_for_url(lambda url: '/auth' not in url)
        except Error:
            raise AssertionError('still on the sign-in page') from None
        self.page.wait_for_timeout(500)

    def shot(self, name):
        """Only with empty fields."""
        if self.t.shots:
            for field in self.page.locator('form input').all():
                if field.is_enabled():
                    field.fill('')
                assert field.input_value() == '', 'a screenshot of a filled form'
            self.page.wait_for_timeout(300)
            self.page.screenshot(path=str(Path(self.t.shots) / f'{self.device}-{name}.png'))


# Before the script.

for _how in ('Enter', 'click', 'filled by the browser', 'fields enabled from outside'):
    @scenario(f'before the script, {_how}', _how)
    def _(v, how):
        v.opens(scripts='late'); v.tries_early(how)
        if how == 'Enter':
            v.shot('1-before-the-script')


@scenario('scripts blocked')
def _(v):
    v.opens(scripts='blocked'); v.tries_early('Enter'); v.tries_early('click')
    v.page.wait_for_timeout(2500); expect(v.page.get_by_text(SLOW)).to_have_css('opacity', '1'); v.shot('2-scripts-blocked')


@scenario('JavaScript off')
def _(v):
    v.opens(javascript=False); v.tries_early('Enter'); v.tries_early('click'); says = v.page.locator('noscript p')   # the text search skips this element
    expect(says).to_be_visible(); expect(says).to_contain_text(NEEDS_JS); v.shot('3-javascript-off')


@scenario('typed early, then signed in once the script is there')
def _(v):
    v.opens(scripts='late'); v.answers('right'); v.tries_early('Enter'); v.release(); v.ready()
    v.fills(); v.submits('Enter'); v.leaves(); eq(v.sent, ['token'], 'requests to Auth'); eq(v.documents, 1, 'pages requested'); v.clean()


# With the script: as before.

@scenario('ready: no field has a name, password managers get a hint')
def _(v):
    v.opens(); v.ready(); v.shot('4-ready')
    eq(v.page.locator('form [name]').count(), 0, 'fields with a name')
    hint = lambda: [x.get_attribute('autocomplete') for x in v.page.locator('form input').all()]   # noqa: E731
    eq(hint(), ['username', 'current-password'], 'hints')
    v.page.get_by_role('button', name=NEW, exact=True).click(); eq(hint(), ['name', 'username', 'new-password'], 'hints'); v.shot('5-sign-up')


for _how in ('Enter', 'click'):
    @scenario(f'wrong password, {_how}', _how)
    def _(v, how):
        v.opens(); v.answers('wrong'); v.ready(); v.fills(); v.submits(how); v.says(WRONG); v.ready()
        eq(v.sent, ['token'], 'requests to Auth'); eq(v.documents, 1, 'pages requested'); v.clean(); v.shot('6-wrong-password')

    @scenario(f'right password, {_how}', _how)
    def _(v, how):
        v.opens(); v.answers('right'); v.ready(); v.fills(); v.submits(how); v.leaves()
        eq(v.sent, ['token'], 'requests to Auth'); eq(v.documents, 1, 'pages requested'); v.clean()


@scenario('pressed again and again while Auth is slow: one request')
def _(v):
    v.opens(); v.answers('hold'); v.ready(); v.fills()
    v.page.locator('form button[type=submit]').dblclick(); v.page.locator('#auth-password').press('Enter'); v.page.locator('#auth-password').press('Enter')
    v.page.wait_for_timeout(500); eq(v.sent, ['token'], 'requests to Auth'); expect(v.button('...')).to_be_disabled()
    v.waiting[0](); v.leaves(); eq(v.sent, ['token'], 'requests to Auth'); v.clean()


@scenario('connection lost: said so, nothing found')
def _(v):
    v.opens(); v.answers('down'); v.ready(); v.fills(); v.submits('Enter'); v.says(FAILED); eq(v.documents, 1, 'pages requested'); v.clean()


def signs_up(v, kind, how):
    v.opens(); v.answers(kind); v.ready(); v.page.get_by_role('button', name=NEW, exact=True).click()
    v.page.fill('#auth-name', v.name); v.fills(); expect(v.button(SIGN_UP)).to_be_enabled(); v.submits(how)


for _how in ('Enter', 'click'):
    @scenario(f'sign-up, {_how}', _how)
    def _(v, how):
        signs_up(v, 'new', how)
        if v.t.stack:
            v.leaves()   # the local stack confirms at once
        else:
            v.says(SENT_MAIL); expect(v.page.locator('#auth-password')).to_have_value('')
        eq(v.sent, ['signup'], 'requests to Auth'); eq(v.documents, 1, 'pages requested'); v.clean()


@scenario('sign-up refused with the email in the answer')
def _(v):
    signs_up(v, 'refused', 'Enter'); v.says(REFUSED); eq(v.sent, ['signup'], 'requests to Auth'); v.clean()


class Run:
    def __init__(self, pw, browser, server, stack, shots):
        self.pw, self.browser, self.stack, self.shots = pw, browser, stack, shots
        self.origin, self.log, self.visitors = server.origin, server.log, []

    def create(self, email, password):
        key = self.stack['SERVICE_ROLE_KEY']
        body = json.dumps({'email': email, 'password': password, 'email_confirm': True}).encode()
        r = urllib.request.Request(API + '/auth/v1/admin/users', body, {'apikey': key, 'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'})
        urllib.request.urlopen(r, timeout=20).read()


class Server:
    """One build in its own process. Its log is kept in memory only."""
    def __init__(self, pages, build):
        self.process = subprocess.Popen(['node', str(Path(__file__).with_name('serve.mjs')), str(pages), build], text=True,
                                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env={'PATH': os.environ['PATH']})
        port = self.process.stdout.readline().strip()
        if not port.isdigit():
            raise RuntimeError(f'the page server of {build} did not start: {self.last_words(port)}')
        self.origin, self.log = f'http://127.0.0.1:{port}', []
        threading.Thread(target=lambda: self.log.extend(iter(self.process.stdout.readline, '')), daemon=True).start()

    def last_words(self, first):
        """Why it did not start, in one line without a typed value, an address or a token. It is stopped if it still runs."""
        try:
            self.process.wait(5)
        except subprocess.TimeoutExpired:
            self.process.kill(); self.process.wait(10)
        lines = [line for line in (first, *self.process.stdout.read().splitlines()) if line.strip()]
        line = next((line for line in lines if re.match(r'\W?\w*Error\b', line)), lines[0] if lines else 'it said nothing')
        return 'its message is withheld' if any(v in line for v in USED) else without_secrets(line)


def settle(r, visitors):
    """The last look at every visitor. A value that is found fails the scenario because of the page, whatever
    else went wrong. A look that was not possible, or nobody to look at, fails it because of the lab, so that
    a broken copy does not count as caught by it."""
    looks = [v.search() for v in visitors]
    found = sorted({place for places, _ in looks for place in places})
    whole = bool(looks) and all(complete for _, complete in looks)
    r.update(found=bool(found), found_in=found if found or whole else None,
             auth_requests=sum(len(v.sent) for v in visitors), pages_requested=sum(v.documents for v in visitors))
    if found or not whole:
        why = f'last look: found in {found}' if found else f'last look: {NOT_LOOKED}'
        r.update(passed=False, lab_problem=not found, error='; '.join(filter(None, (r.get('error'), why))))


def play(name, server, stack, shots):
    start, r = time.time(), {'name': name}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=['--disable-background-networking', '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1'])
        t = Run(pw, browser, server, stack, shots)
        try:
            SCENARIOS[name](t); r['passed'] = True
        except Exception as e:   # noqa: BLE001 - every failure is a result
            # The browser's own messages can repeat what was typed: keep the first line, and only if it is clean.
            line = str(e).split('\n')[0][:200]
            r.update(passed=False, lab_problem=not isinstance(e, AssertionError), error=type(e).__name__ if any(v in line for v in USED) else line)
        settle(r, t.visitors)
        for x in t.visitors:
            x.context.unroute_all(behavior='ignoreErrors'); x.context.close()
        browser.close()
    r['seconds'] = round(time.time() - start, 1)
    return r


def main():
    p = argparse.ArgumentParser()
    p.add_argument('out'); p.add_argument('--pages', required=True); p.add_argument('--stack'); p.add_argument('--only'); p.add_argument('--shots')
    a = p.parse_args()
    out, pages = Path(a.out).resolve(), Path(a.pages).resolve()
    out.mkdir(parents=True, exist_ok=True)
    stack = json.loads(Path(a.stack).read_text()) if a.stack else None
    if stack and (os.environ.get('CI_ISOLATED_SUPABASE') != '1' or stack['API_URL'] != API):
        sys.exit('only a disposable local stack with its default loopback address')
    plan = json.loads((pages / 'broken.json').read_text())
    assert all(n in SCENARIOS for names in plan.values() for n in names), 'an unknown scenario is named in broken.json'
    jobs = [j for j in [('main', n) for n in SCENARIOS] + [(b, n) for b, names in plan.items() for n in names] if not a.only or a.only in ' / '.join(j)]
    servers = {}
    try:
        for build, _ in jobs:
            servers.setdefault(build, None)
        for build in servers:
            servers[build] = Server(pages, build)
        with ThreadPoolExecutor(6) as x:
            done = list(x.map(lambda j: (j[0], play(j[1], servers[j[0]], stack, a.shots if j[0] == 'main' else None)), jobs))
    finally:
        for s in filter(None, servers.values()):
            s.process.terminate(); s.process.wait(10)
    rows = [r for b, r in done if b == 'main']
    copies = [{'broken': b, 'caught': page_caught(got), 'results': got} for b in plan if (got := [r for x, r in done if x == b])]
    report = {'auth': 'local stack' if stack else 'answered in the browser', 'results': rows, 'broken': copies}
    lines = [f"{'PASS' if r['passed'] else 'FAIL'} {r['seconds']} {r['name']} found={str(r['found']).lower()} {r.get('error', '')}" for r in rows]
    lines += [f"{'CAUGHT' if c['caught'] else 'MISSED'} {c['broken']} found={str(any(r['found'] for r in c['results'])).lower()}" for c in copies]
    good = sum(r['passed'] for r in rows) + sum(c['caught'] for c in copies)
    text = json.dumps(report, ensure_ascii=False, indent=1)
    if any(v in text or v in '\n'.join(lines) for v in USED):
        sys.exit('AUTH_FORM_RESULT_WITHHELD: it contains a typed value')
    (out / 'auth-form.json').write_text(text + '\n')
    print('\n'.join(lines)); print(f'auth-form.json: {good}/{len(rows) + len(copies)}', flush=True)
    sys.exit(0 if good and good == len(rows) + len(copies) else 1)


if __name__ == '__main__':
    main()
