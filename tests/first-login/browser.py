#!/usr/bin/env python3
"""ONBOARD-FIRST-LOGIN-01: the first sign-in, on the app as Vercel gets it.

The production build, its server function, the real router, Auth, PostgREST and PostgreSQL of a
disposable local stack. Only network faults are injected, between the page and that stack.
Synthetic accounts, loopback only. Every scenario counts the stores asked for and the stores stored.

usage: browser.py OUT --stack STATUS.json --pages DIR [--only TEXT] [--shots DIR]
Build DIR first:  node tests/first-login/build.mjs DIR STATUS.json
Every broken copy listed in DIR/broken.json must fail its named scenarios.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
import uuid

from playwright.sync_api import Error, expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'day-close-wire'))
import stack as st  # noqa: E402
from caught import page_caught, page_failed  # noqa: E402

API, APP, PASSWORD = 'http://127.0.0.1:54321', f'http://127.0.0.1:{st.PAGES}', 'Synthetic-pass-91x'
FORM, HOME, LOADING = 'أهلاً بك في منجز', 'إجراءات سريعة', 'جاري التحميل…'
UNKNOWN, RETRY, CREATE = 'تعذّر الوصول إلى بيانات محلك', 'إعادة المحاولة', 'إنشاء المحل والمتابعة'
NOT_CHECKED, NOT_CONFIRMED = 'ولم يُنشأ أي محل', 'لم يتأكد إنشاء المحل'
USER, PROFILE, STORES = '**/auth/v1/user', '**/rest/v1/profiles*', '**/rest/v1/tenants*'
READS = {'user check': USER, 'store read': PROFILE, 'owned stores read': STORES}
SCENARIOS = {}
FONTS = 'https://fonts.googleapis.com/'   # the app asks for them; no name but loopback resolves here
# The page gives a silent server 15 seconds for each read, and reads the user twice when it opens.
SOON, GIVES_UP = 10_000, 45_000


def scenario(name, *args):
    def add(f):
        assert name not in SCENARIOS, name
        SCENARIOS[name] = lambda t: f(t, *args)
        return f
    return add


def eq(a, b, what):
    assert a == b, f'{what}: {a!r} != {b!r}'


def reply(status, body):
    return lambda route: route.fulfill(status=status, content_type='application/json', body=json.dumps(body),
                                       headers={'Access-Control-Allow-Origin': '*', 'Access-Control-Expose-Headers': '*'})


FAULTS = {'503': reply(503, {'message': 'synthetic outage'}), 'disconnected': lambda route: route.abort('connectionreset'),
          'silent': lambda route: None, 'hidden': reply(200, [])}


class Person:
    """One synthetic account in one browser context."""
    def __init__(self, t, store=None, device='phone'):
        self.t, self.email = t, f'first-{uuid.uuid4().hex[:12]}@mongezz.test'
        body = {'email': self.email, 'password': PASSWORD, 'email_confirm': True}
        self.id = t.post('/auth/v1/admin/users', body, t.service)['id']
        self.token = t.s.token(self.id)
        self.first = t.post('/rest/v1/tenants', {'name': store, 'owner_user_id': self.id}, self.token)[0]['id'] if store else None
        look = {k: v for k, v in t.pw.devices['iPhone 13'].items() if k != 'default_browser_type'} if device == 'phone' else {'viewport': {'width': 1280, 'height': 800}}
        self.context = t.browser.new_context(**look, locale='ar', service_workers='block')
        t.contexts.append(self.context)
        self.context.add_cookies([{'name': 'build', 'value': t.build, 'url': APP}])
        self.asked, self.loads, self.faults = [], 0, 0
        t.people.append(self)
        self.context.on('request', self.seen)
        self.context.on('response', self.answered)
        self.page = self.tab()

    def tab(self):
        page = self.context.new_page()
        page.set_default_timeout(SOON)
        page.on('pageerror', lambda e: self.t.errors.append(str(e)[:200]))
        page.on('domcontentloaded', self.loaded)
        return page

    def loaded(self, _):
        self.loads += 1

    def seen(self, r):
        if not r.url.startswith((API + '/', APP + '/', 'data:', 'blob:', FONTS)):
            self.t.external.append(r.url.split('?')[0][:80])
        if r.method == 'POST' and r.url.split('?')[0].endswith('/rest/v1/tenants'):
            self.asked.append(json.loads(r.post_data))

    def answered(self, r):
        if r.url.startswith(APP + '/assets/') and r.status != 200:
            self.t.foreign.append(r.url.rsplit('/', 1)[1])

    def signs_in(self):
        """By the form, as a person does."""
        self.page.goto(APP + '/auth', wait_until='networkidle')
        # Before its script runs, the form is only a picture: what is typed there is lost.
        self.page.wait_for_function("Object.keys(document.querySelector('#auth-email')).some(k => k.startsWith('__reactProps'))")
        self.page.fill('#auth-email', self.email); self.page.fill('#auth-password', PASSWORD)
        self.page.click('form button[type=submit]')

    def signed_in(self, token=None):
        """Already signed in on this device."""
        session = {'access_token': token or self.token, 'refresh_token': 'synthetic', 'token_type': 'bearer', 'expires_in': 86400,
                   'expires_at': int(time.time()) + 86400, 'user': {'id': self.id, 'aud': 'authenticated', 'email': self.email}}
        self.context.add_init_script(f"localStorage.getItem('sb-127-auth-token') || localStorage.setItem('sb-127-auth-token', {json.dumps(json.dumps(session))})")
        return self

    def opens(self, path, page=None):
        (page or self.page).goto(APP + path, wait_until='domcontentloaded')
        return self

    def fault(self, read, kind):
        """Reads only: whatever the page writes reaches the server and is counted."""
        def answer(route):
            if route.request.method != 'GET':
                return route.continue_()
            self.faults += 1; FAULTS[kind](route)
        self.context.route(read, answer)

    def tried_again(self, faults):
        """A new read was sent, not only the old answer shown again."""
        end = time.time() + GIVES_UP / 1000
        while self.faults <= faults:
            assert time.time() < end, 'no new read'
            self.page.wait_for_timeout(50)

    def holds(self, read):
        """Keeps these reads waiting until release()."""
        self.held = []

        def answer(route):
            if route.request.method == 'GET' and self.held is not None:
                return self.held.append(route)
            route.continue_()
        self.context.route(read, answer)

    def release(self):
        held, self.held = self.held, None
        for route in held:
            route.continue_()
        return len(held)

    def heal(self):
        self.context.unroute_all(behavior='ignoreErrors')

    def at(self, path, timeout=SOON):
        try:
            self.page.wait_for_url(lambda url: url.split('?')[0] == APP + path, timeout=timeout)
        except Error:
            shown = ' '.join(self.page.inner_text('body').split())[:120]
            raise AssertionError(f"at {self.page.url.removeprefix(APP)!r}, not {path!r}; shown: {shown!r}") from None

    def heading(self, text, timeout=SOON):
        expect(self.page.get_by_role('heading', name=text)).to_be_visible(timeout=timeout)

    def sees_form(self, timeout=SOON):
        self.heading(FORM, timeout); self.at('/onboarding')

    def sees_home(self, timeout=SOON):
        expect(self.page.get_by_text(HOME, exact=True)).to_be_visible(timeout=timeout); self.at('/app')

    def sees_unknown(self, timeout=GIVES_UP):
        self.heading(UNKNOWN, timeout)
        expect(self.page.get_by_role('heading', name=FORM)).to_have_count(0)

    def says(self, text, timeout=SOON):
        expect(self.page.get_by_text(text)).to_be_visible(timeout=timeout)

    def button(self, name):
        return self.page.get_by_role('button', name=name, exact=True)

    def press(self):
        self.page.fill('form input', 'متجر تجريبي'); self.button(CREATE).click()

    def stores(self, *, asked, stored):
        """Stores the page asked for, stores in the database, and one owner role and one link for one store."""
        sql = self.t.s.psql
        eq(len(self.asked), asked, 'creates sent')
        eq(int(sql(f"select count(*) from public.tenants where owner_user_id='{self.id}'")), stored, 'stores')
        eq(int(sql(f"select count(*) from public.user_roles where user_id='{self.id}' and role='owner'")), stored, 'owner roles')
        eq(int(sql(f"select count(*) from public.profiles p join public.tenants t on t.id=p.tenant_id and t.owner_user_id=p.id where p.id='{self.id}'")), stored, 'linked')

    def shot(self, name):
        if self.t.shots and self.t.build == 'main':
            self.page.wait_for_timeout(300)
            self.page.screenshot(path=str(Path(self.t.shots) / f'{name}.png'))


class Run:
    def __init__(self, s, pw, browser, build, shots):
        self.s, self.pw, self.browser, self.build, self.shots = s, pw, browser, build, shots
        self.people = []
        self.service, self.contexts, self.errors, self.external, self.foreign = s.token(None, 'service_role'), [], [], [], []

    @staticmethod
    def post(path, body, token):
        r = urllib.request.Request(API + path, json.dumps(body).encode(), method='POST', headers={
            'apikey': token, 'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json', 'Prefer': 'return=representation'})
        with urllib.request.urlopen(r, timeout=20) as x:
            return json.loads(x.read())


# The first sign-in: the form, one store, the app, in one page load.

def first_sign_in(t, device, shot):
    p = Person(t, device=device); p.signs_in(); p.sees_form()
    if shot:
        p.shot(f'{device}-1-first-sign-in')
    p.stores(asked=0, stored=0)
    p.press(); p.sees_home()
    if shot:
        p.shot(f'{device}-2-after-creating')
    p.page.wait_for_timeout(500); p.sees_home(); p.stores(asked=1, stored=1)
    eq(p.loads, 1, 'page loads')


for _device in ('phone', 'desktop'):
    for _i in range(1, 11):
        scenario(f'first sign-in, {_device} {_i}', _device, _i == 1)(first_sign_in)


# A person who has a store.

for _device in ('phone', 'desktop'):
    @scenario(f'an owner signs in to the one store, {_device}', _device)
    def _(t, device):
        p = Person(t, store='محل قائم', device=device); p.signs_in(); p.sees_home(); p.stores(asked=0, stored=1); eq(p.loads, 1, 'page loads')


@scenario('an owner who opens the create page is taken to the store')
def _(t):
    p = Person(t, store='محل قائم').signed_in().opens('/onboarding'); p.sees_home(); p.stores(asked=0, stored=1)


def owner_reads_fail(t, read, kind):
    """Not known is said so: no form, no create, however often it is tried; then the one store."""
    p = Person(t, store='محل قائم').signed_in(); p.fault(READS[read], kind)
    p.opens('/app'); p.sees_unknown()
    if (read, kind) == ('store read', '503'):
        p.shot('phone-3-not-known')
    p.at('/app'); faults = p.faults; p.button(RETRY).click(); p.tried_again(faults); p.sees_unknown()
    p.stores(asked=0, stored=1)
    p.heal(); p.button(RETRY).click(); p.sees_home(); p.stores(asked=0, stored=1); eq(p.loads, 1, 'page loads')


for _read, _kind in [('user check', '503'), ('user check', 'disconnected'), ('user check', 'silent'), ('store read', '503'),
                     ('store read', 'disconnected'), ('store read', 'silent'), ('store read', 'hidden')]:
    scenario(f'owner, {_read}: {_kind}', _read, _kind)(owner_reads_fail)


@scenario('an owner on the create page while reads fail is not offered to create')
def _(t):
    p = Person(t, store='محل قائم').signed_in(); p.fault(PROFILE, '503'); p.opens('/onboarding'); p.sees_unknown()
    p.page.reload(); p.sees_unknown(); p.stores(asked=0, stored=1)
    p.heal(); p.page.reload(); p.sees_home(); p.stores(asked=0, stored=1)


@scenario('a slow read shows loading, never the form')
def _(t):
    p = Person(t, store='محل قائم').signed_in(); p.holds(PROFILE); p.opens('/app')
    expect(p.page.get_by_text(LOADING)).to_be_visible()
    for _ in range(12):
        p.page.wait_for_timeout(500); eq((p.page.get_by_text(LOADING).count(), p.page.locator('form').count()), (1, 0), 'loading, forms')
    assert p.release(), 'the read was never sent'
    p.sees_home(); p.stores(asked=0, stored=1)


# A person without a store.

@scenario('a new person whose first read fails gets the form after a retry')
def _(t):
    p = Person(t).signed_in(); p.fault(PROFILE, '503'); p.opens('/app'); p.sees_unknown(); p.stores(asked=0, stored=0)
    p.heal(); p.button(RETRY).click(); p.sees_form(); p.press(); p.sees_home(); p.stores(asked=1, stored=1)


def create_reads_fail(t, read, kind):
    """Every press reads first. While that fails, no press creates; afterwards one press creates one store."""
    p = Person(t).signed_in().opens('/onboarding'); p.sees_form(); p.fault(READS[read], kind)
    for i in range(2):
        faults = p.faults; p.press(); p.tried_again(faults); p.says(NOT_CHECKED, GIVES_UP); expect(p.button(CREATE)).to_be_enabled()
        p.stores(asked=0, stored=0); p.at('/onboarding')
        if i == 0 and (read, kind) == ('store read', '503'):
            p.shot('phone-4-create-not-checked')
    p.heal(); p.press(); p.sees_home(); p.stores(asked=1, stored=1); eq(p.loads, 1, 'page loads')


for _read in READS:
    for _kind in ('503', 'disconnected', 'silent'):
        scenario(f'create, {_read}: {_kind}', _read, _kind)(create_reads_fail)


@scenario('nothing is created while the reads of a press are still running')
def _(t):
    p = Person(t).signed_in().opens('/onboarding'); p.sees_form(); p.holds(STORES)
    p.press(); expect(p.button('...')).to_be_disabled()
    for _ in range(5):
        p.page.locator('form').evaluate('f => f.requestSubmit()'); p.page.wait_for_timeout(400)
    p.stores(asked=0, stored=0); eq(p.release(), 1, 'reads'); p.sees_home(); p.stores(asked=1, stored=1)


@scenario('two presses in one tick send one create')
def _(t):
    p = Person(t).signed_in().opens('/onboarding'); p.sees_form(); p.holds(STORES); p.page.fill('form input', 'متجر تجريبي')
    p.page.locator('form').evaluate('f => { f.requestSubmit(); f.requestSubmit(); }')
    p.page.wait_for_timeout(2000); reads = p.release()   # a second run would have asked by now, and both would hear "none"
    p.sees_home(); p.page.wait_for_timeout(1000); p.stores(asked=1, stored=1); eq(reads, 1, 'reads')


@scenario('the answer of a create is lost: the next press finds the store')
def _(t):
    p = Person(t).signed_in().opens('/onboarding'); p.sees_form(); lost = []

    def lose(route):
        if route.request.method == 'POST':
            lost.append(route.fetch().status); return route.abort('connectionreset')
        route.continue_()
    p.context.route(STORES, lose); p.press(); p.says(NOT_CONFIRMED); eq(lost, [201], 'stored, answer lost')
    p.stores(asked=1, stored=1); p.press(); p.sees_home(); p.stores(asked=1, stored=1)


@scenario('a refused create is said so and a new press creates one store')
def _(t):
    p = Person(t).signed_in().opens('/onboarding'); p.sees_form()
    p.context.route(STORES, lambda route: FAULTS['503'](route) if route.request.method == 'POST' else route.continue_())
    p.press(); p.says(NOT_CONFIRMED); p.stores(asked=1, stored=0)
    p.heal(); p.press(); p.sees_home(); p.stores(asked=2, stored=1)


@scenario('a form left open in another tab finds the store created meanwhile')
def _(t):
    p = Person(t).signed_in().opens('/onboarding'); p.sees_form(); other, p.page = p.page, p.tab()
    p.opens('/onboarding'); p.sees_form(); p.press(); p.sees_home(); p.stores(asked=1, stored=1)
    p.page = other; p.press(); p.sees_home(); p.stores(asked=1, stored=1)


def unlinked(t):
    p = Person(t, store='محل قائم'); t.s.psql(f"update public.profiles set tenant_id=null where id='{p.id}'")
    p.signed_in().opens('/onboarding'); p.sees_form(); return p


@scenario('an owned store the profile does not point to is linked')
def _(t):
    p = unlinked(t); p.press(); p.sees_home(); p.stores(asked=0, stored=1)


@scenario('linking an owned store fails: said so, nothing created')
def _(t):
    p = unlinked(t); p.context.route(PROFILE, lambda route: FAULTS['503'](route) if route.request.method == 'PATCH' else route.continue_())
    p.press(); p.says(NOT_CHECKED); eq(len(p.asked), 0, 'creates sent')
    p.heal(); p.press(); p.sees_home(); p.stores(asked=0, stored=1)


# As before the repair: platform administrators and people without a session.

@scenario('unchanged: an administrator without a store opens the platform page')
def _(t):
    p = Person(t); t.s.psql(f"insert into public.platform_admins(user_id, note) values ('{p.id}', 'synthetic')")
    p.signed_in().opens('/platform-admin'); p.heading('لوحة مشرف منصة منجز'); p.at('/platform-admin')
    p.fault(PROFILE, 'hidden'); p.page.reload(); p.heading('لوحة مشرف منصة منجز'); p.stores(asked=0, stored=0)


@scenario('unchanged: others are refused on the platform page')
def _(t):
    for store in (None, 'محل قائم'):
        p = Person(t, store=store).signed_in().opens('/platform-admin'); p.heading('ممنوع'); p.at('/platform-admin')
        expect(p.page.get_by_text('لوحة مشرف منصة منجز')).to_have_count(0); p.stores(asked=0, stored=int(bool(store)))


@scenario('unchanged: without a session every page leads to sign-in')
def _(t):
    p = Person(t)
    for path in ('/app', '/onboarding', '/platform-admin'):
        p.opens(path); p.at('/auth')
    p.stores(asked=0, stored=0)


@scenario('unchanged: a refused session leads to sign-in')
def _(t):
    p = Person(t); p.signed_in(token=p.token[:-6] + 'AAAAAA')
    p.context.route('**/auth/v1/token*', reply(400, {'code': 400, 'error_code': 'refresh_token_not_found', 'msg': 'synthetic'}))
    p.opens('/app'); p.at('/auth'); p.stores(asked=0, stored=0)


def play(s, build, name, shots):
    r, start = {'name': name}, time.time()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=['--disable-background-networking', '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1'])
        t = Run(s, pw, browser, build, shots)
        try:
            SCENARIOS[name](t)
            eq((t.errors, t.external, t.foreign), ([], [], []), 'page errors, external requests, files of another build')
            r['passed'] = True
        except Exception as e:   # noqa: BLE001 - every failure is a result
            sent = f'creates sent {sum(len(p.asked) for p in t.people)}; '
            r.update(passed=False, lab_problem=not page_failed(e) or bool(t.foreign), error=sent + re.sub(r'\x1b\[[0-9;]*m', '', str(e) or type(e).__name__)[:700])
        finally:
            for c in t.contexts:
                try:
                    c.unroute_all(behavior='ignoreErrors'); c.close()
                except Error:
                    pass
            browser.close()
    r['seconds'] = round(time.time() - start, 1)
    return r


def main():
    p = argparse.ArgumentParser()
    p.add_argument('out'); p.add_argument('--stack', required=True); p.add_argument('--pages', required=True)
    p.add_argument('--only'); p.add_argument('--shots')
    a = p.parse_args(); a.pg_bin = None
    out, pages = Path(a.out).resolve(), Path(a.pages).resolve()
    out.mkdir(parents=True, exist_ok=True)
    plan = json.loads((pages / 'broken.json').read_text())
    assert all(n in SCENARIOS for names in plan.values() for n in names), 'an unknown scenario is named in broken.json'
    jobs = [('main', n) for n in SCENARIOS] + [(b, n) for b, names in plan.items() for n in names]
    jobs = [j for j in jobs if not a.only or a.only in ' / '.join(j)]
    s = st.Running(a, Path(tempfile.gettempdir()))   # refuses anything but a disposable local stack
    report = {'clock': 'real'}
    server = subprocess.Popen(['node', str(Path(__file__).with_name('serve.mjs')), str(pages), str(st.PAGES)],
                              stdout=subprocess.PIPE, text=True, env={'PATH': os.environ['PATH']})
    try:
        if server.stdout.readline().strip() != 'ready':
            raise RuntimeError('the page server did not start')
        report['postgresql'] = s.psql('show server_version')
        with ThreadPoolExecutor(10) as x:
            done = list(x.map(lambda j: (j[0], play(s, *j, a.shots)), jobs))
        report['results'] = [r for b, r in done if b == 'main']
        report['broken'] = [{'broken': b, 'caught': page_caught([r for x, r in done if x == b]), 'results': [r for x, r in done if x == b]}
                            for b in plan if any(x == b for x, _ in done)]
    except Exception as e:   # noqa: BLE001
        report['error'] = (str(e) or type(e).__name__)[-1500:]
    finally:
        server.terminate(); server.wait(10)
    rows = report.get('results', [])
    copies = report.get('broken', [])
    (out / 'first-login.json').write_text(json.dumps(report, ensure_ascii=False, indent=1) + '\n')
    for r in rows:
        print('PASS' if r['passed'] else 'FAIL', r['seconds'], r['name'], r.get('error', ''))
    for r in copies:
        print('CAUGHT' if r['caught'] else 'MISSED', r['broken'], '' if r['caught'] else r['results'])
    good = sum(r['passed'] for r in rows) + sum(r['caught'] for r in copies)
    print(f"first-login.json: {good}/{len(rows) + len(copies)} {report.get('error', '')}", flush=True)
    sys.exit(0 if good and good == len(rows) + len(copies) and 'error' not in report else 1)


if __name__ == '__main__':
    main()
