#!/usr/bin/env python3
"""UI-WIRE-01: the real page against real Auth, PostgREST and PostgreSQL, with real midnight.

The page, React Query, supabase-js and SQL are the actual ones; only the network faults are
injected, between the page and the server. Synthetic data on throwaway local clusters.

usage: browser.py OUT --bundle DIR --pg-bin DIR --auth DIR --postgrest FILE --faketime LIB
                  [--broken DIR] [--part I/N] [--only NAME]
       browser.py OUT --bundle DIR --broken DIR --stack STATUS.json [--absent] [--only NAME]
Build DIR first:  node tests/c5-journey/build.mjs DIR
With --broken (made by broken.mjs) every broken page must fail its named scenarios.
--stack uses a disposable Supabase CLI stack that is already up, with its real clock: the real
page and all broken pages in one run, the ones that need midnight together at the next one.
--absent is for a stack without the new migration: only the page's behaviour there is run.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from decimal import Decimal
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import time
from zoneinfo import ZoneInfo

from playwright.sync_api import Error, expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stack as st

RPC, OLD = 'close_day_for_date', 'close_day'
CLOSE, SAVED = 'تثبيت إقفال اليوم', 'تم حفظ إقفال اليوم'
REVIEW, SETTLE = 'راجعت أرقام اليوم الجديد', 'احسم محاولة الإقفال السابقة أعلى الصفحة'
BLOCKED = 'راجع اليوم الجديد أعلى الصفحة أولًا'
APPROVE, AGAIN = 'راجعت أرقام هذا اليوم، اسمح بتكرار التثبيت', 'تحقّق من السجل مرة أخرى'
ACK_SAVED, ACK_NONE = 'اطّلعت على الإقفال المحفوظ', 'فهمت أن ذلك اليوم غير محفوظ'
REFUSED, UNSURE = 'رفض الخادم الإقفال ولم يحفظه', 'لم يتأكد حفظ الإقفال'
CLOSED = '✓ تم إقفال اليوم مسبقًا — رجوع'
SCENARIOS, TAGS = [], {}


def json_reply(body):
    return lambda route: route.fulfill(status=200, content_type='application/json', body=body)


def scenario(name, *tags):
    """midnight: the store's day ends during it. alone: it changes the database for everyone.
    absent: only for a database without the new migration."""
    def add(f):
        SCENARIOS.append((name, f)); TAGS[name] = tags; return f
    return add


class Device:
    """One browser context: its own clock, storage and account."""
    def __init__(self, t, shop, who='owner', ahead=0, context=None):
        self.t, self.shop = t, shop
        self.context = context or t.browser.new_context(viewport={'width': 390, 'height': 844}, timezone_id='America/Lima', locale='ar')
        if context is None:
            t.contexts.append(self.context)
            self.context.clock.install(time=t.s.now() + ahead)
            if t.page_dir:
                self.context.route(t.s.page_origin + '/**', lambda route: route.continue_(url=t.s.page_url(t.page_dir, route.request.url)))
        self.page = self.context.new_page()
        self.page.set_default_timeout(10_000)
        self.sent, self.old = [], []
        self.page.on('request', self.seen)
        self.page.on('pageerror', lambda e: t.errors.append(str(e)[:200]))
        fixture = {'url': f'http://127.0.0.1:{st.API}', 'anon': t.s.token(None, 'anon'), 'token': t.s.token(getattr(shop, who)), 'refresh': 'synthetic'}
        self.page.add_init_script('window.journeyFixture=' + json.dumps(fixture))
        t.devices.append(self)
        self.load()

    def seen(self, r):
        path = r.url.split('?')[0]
        if not r.url.startswith((f'http://127.0.0.1:{st.API}/', self.t.s.page_origin + '/')) and not r.url.startswith(('data:', 'blob:')):
            self.t.external.append(path[:80])
        if r.method == 'POST' and path.endswith('/rpc/' + RPC):
            self.sent.append(json.loads(r.post_data))
        if r.method == 'POST' and path.endswith('/rpc/' + OLD):
            self.old.append(json.loads(r.post_data))

    def load(self):
        self.page.goto(self.t.s.page_origin + '/')
        try:
            self.page.wait_for_function('window.journeyReady===true')
            expect(self.page.get_by_text('إجراءات سريعة', exact=True)).to_be_visible()
        except (Error, AssertionError) as e:
            raise RuntimeError('the page did not start: ' + str(e)[:300]) from None

    def button(self, name):
        return self.page.get_by_role('button', name=name, exact=True)

    def open_close(self):
        self.page.get_by_role('button', name=re.compile('إقفال اليوم')).filter(visible=True).first.click()
        expect(self.page.get_by_role('heading', name='إقفال اليوم', exact=True)).to_be_visible()
        return self

    def home(self):
        self.button('الرئيسية').filter(visible=True).first.click()
        expect(self.page.get_by_text('إجراءات سريعة', exact=True)).to_be_visible()

    def shows(self, day, collected=None):
        expect(self.page.locator('time')).to_have_attribute('datetime', day)
        if collected is not None:
            row = self.page.get_by_text('دخل فعلًا اليوم', exact=True).locator('..').locator('..')
            expect(row.locator('.num')).to_have_text(collected)

    def unknown(self, day):
        """The SDK repeats failed reads for a few seconds before giving up."""
        expect(self.card(day, 'unknown')).to_be_visible(timeout=20_000)

    def card(self, day, status):
        return self.page.locator(f'section[data-day="{day}"][data-status="{status}"]')

    def no_card(self):
        expect(self.page.locator('section[data-status]')).to_have_count(0)

    def press(self):
        expect(self.button(CLOSE)).to_be_enabled()
        self.button(CLOSE).click()

    def saved(self):
        expect(self.page.get_by_text(SAVED, exact=True)).to_be_visible()

    def not_saved(self):
        expect(self.page.get_by_text(SAVED, exact=True)).to_have_count(0)

    def days_sent(self, *days):
        eq([x['p_expected_date'] for x in self.sent], list(days), 'dates sent')

    def on_close(self, handler):
        self.page.route(f'**/rest/v1/rpc/{RPC}', handler)

    def heal(self):
        self.page.unroute(f'**/rest/v1/rpc/{RPC}')

    def lose_after(self):
        """The server stores the close; its answer never arrives."""
        def handler(route):
            self.reply = route.fetch().status
            route.abort('connectionreset')
        self.on_close(handler)

    def lose_before(self):
        self.on_close(lambda route: route.abort('connectionreset'))

    def answer(self, status, body):
        self.on_close(lambda route: route.fulfill(status=status, content_type='application/json', body=body))

    def hold(self):
        self.held = []
        self.on_close(lambda route: self.held.append(route))

    def wait_held(self):
        for _ in range(100):
            if self.held:
                return
            self.page.evaluate('1')   # lets the sync API deliver the route
            time.sleep(.05)
        raise AssertionError('no request reached the network')

    def release(self):
        """The delayed request finally reaches the server."""
        return self.held.pop(0).fetch()

    def clock(self):
        """Sets this device to the server's time."""
        self.context.clock.set_system_time(self.t.s.now())
        self.page.evaluate("window.dispatchEvent(new Event('focus'))")

    def network(self, on):
        self.context.set_offline(not on)
        # The lab has no outside network, so the browser itself sees no change to announce.
        self.page.evaluate("name => window.dispatchEvent(new Event(name))", 'online' if on else 'offline')
        time.sleep(.3)

    def unresolved(self, count):
        """Nothing can be sent, by button or by a direct call, until the person settles it."""
        expect(self.button(SETTLE)).to_be_disabled()
        self.button(SETTLE).evaluate('e => { e.disabled = false; e.click(); e.disabled = true; }')
        eq(len(self.sent), count, 'requests while unresolved')


def eq(a, b, what=''):
    assert a == b, f'{what}: {a!r} != {b!r}'


class Run:
    def __init__(self, s, browser, page_dir=None):
        self.s, self.browser, self.page_dir = s, browser, page_dir
        self.contexts, self.devices, self.errors, self.external = [], [], [], []

    def shop(self, seconds=600, **kw):
        """A store with contract.py's hand-computed day, that many seconds before its midnight."""
        s = C.shop(self.s.before_midnight(seconds), **kw)
        C.q("update auth.users set confirmation_token='', recovery_token='', email_change_token_new='', email_change='',"
            " email_change_token_current='', phone_change='', phone_change_token='', reauthentication_token='' where confirmation_token is null")
        s.next = C.today(s, 1)
        return s

    def left(self, s):
        """Seconds until this store's midnight."""
        return float(C.q(f"select extract(epoch from (((clock_timestamp() at time zone timezone)::date + 1)::timestamp at time zone timezone) - clock_timestamp()) from public.tenants where id='{s.id}'"))

    def zone_on(self, day):
        return next(z for z in reversed(st.ZONES) if str(datetime.fromtimestamp(self.s.now(), ZoneInfo(z)).date()) == day and st.until_midnight(z, self.s.now()) > 900)

    def midnight(self, s, device=None):
        self.s.pass_midnight(lambda: C.today(s) != s.day)
        eq(C.today(s), s.next, 'server day after midnight')
        if device:
            device.clock()

    def rows(self, s, *days):
        got = C.closes(s)
        eq([r['closed_for'] for r in got], list(days), 'saved days')
        return got


@scenario('a normal close sends the shown date once and stores the shown money')
def _(t):
    s = t.shop(); d = Device(t, s).open_close(); d.shows(s.day, '150'); d.press(); d.saved(); d.no_card()
    eq(d.sent, [{'p_expected_date': s.day}], 'request'); [row] = t.rows(s, s.day); C.same_money(row)
    d.load(); d.open_close(); expect(d.button(CLOSED)).to_be_visible()
    for label, value in (('هامش التحصيل المحفوظ قبل المصروفات', C.REPORT['realized_margin_before_expenses']), ('صافي ربح التحصيل المحفوظ بعد المصروفات', C.REPORT['realized_net_profit'])):
        text = d.page.get_by_text(label, exact=True).locator('..').locator('..').locator('.num').inner_text()
        eq(text.replace(',', ''), f'{Decimal(value):.0f}', label)   # the page shows whole units


@scenario('presses in one tick and repeated clicks send one close')
def _(t):
    s = t.shop(); d = Device(t, s).open_close(); d.hold(); expect(d.button(CLOSE)).to_be_enabled()
    d.button(CLOSE).evaluate('e => { e.click(); e.click(); e.dispatchEvent(new MouseEvent("click", {bubbles: true})); }')
    d.wait_held(); d.page.get_by_role('button', name='جارٍ الحفظ والتحقق…').evaluate('e => { e.disabled = false; e.click(); }')
    d.not_saved(); d.held.pop(0).continue_(); d.saved(); d.days_sent(s.day); t.rows(s, s.day)


@scenario('slow device clock: the server refuses, then a new review saves the new day', 'midnight')
def _(t):
    s = t.shop(30); d = Device(t, s, ahead=-3600).open_close(); d.shows(s.day, '150'); t.midnight(s); d.press()
    expect(d.page.get_by_text(REFUSED, exact=True)).to_be_visible(); d.not_saved(); d.no_card(); t.rows(s)
    expect(d.page.get_by_text('تاريخ هذا الجهاز لا يطابق الخادم', exact=False)).to_be_visible(); expect(d.button(BLOCKED)).to_be_disabled()
    d.context.clock.run_for(65_000); d.days_sent(s.day)
    d.clock(); d.shows(s.next, '0'); expect(d.button(BLOCKED)).to_be_disabled(); d.button(REVIEW).click(); d.press(); d.saved(); d.days_sent(s.day, s.next)
    [row] = t.rows(s, s.next); eq(Decimal(row['sales']), 0, 'new day sales')


@scenario('fast device clock: a day the server has not reached is refused')
def _(t):
    s = t.shop(600); d = Device(t, s, ahead=t.left(s) + 3000).open_close(); d.shows(s.next, '0'); d.press()
    expect(d.page.get_by_text(REFUSED, exact=True)).to_be_visible(); d.not_saved(); d.no_card(); t.rows(s)
    d.clock(); d.shows(s.day, '150'); d.button(REVIEW).click(); d.press(); d.saved(); d.days_sent(s.next, s.day); [row] = t.rows(s, s.day); C.same_money(row)


@scenario('store time zone changed while the page is open: refused, then the new day is reviewed')
def _(t):
    s = t.shop(600); d = Device(t, s).open_close(); d.shows(s.day); C.q(f"update public.tenants set timezone='{t.zone_on(s.next)}' where id='{s.id}'"); eq(C.today(s), s.next, 'setup')
    d.press(); expect(d.page.get_by_text(REFUSED, exact=True)).to_be_visible(); t.rows(s); d.shows(s.next)
    d.button(REVIEW).click(); d.press(); d.saved(); d.days_sent(s.day, s.next); t.rows(s, s.next)


@scenario('reply lost after saving: shown as saved only after reading that day, across screens and reload')
def _(t):
    s = t.shop(); d = Device(t, s).open_close(); d.lose_after(); d.press()
    expect(d.card(s.day, 'saved')).to_be_visible(); eq(d.reply, 200, 'server stored it'); d.not_saved(); expect(d.card(s.day, 'saved')).to_contain_text('150')
    expect(d.button(CLOSED)).to_be_visible(); d.home(); expect(d.card(s.day, 'saved')).to_be_visible(); d.load(); expect(d.card(s.day, 'saved')).to_be_visible()
    d.button(ACK_SAVED).click(); d.no_card(); d.load(); d.no_card(); d.days_sent(s.day); [row] = t.rows(s, s.day); C.same_money(row)


@scenario('request lost before saving: not called failed, blocked until approved, then saved once')
def _(t):
    s = t.shop(); d = Device(t, s).open_close(); d.lose_before(); d.press()
    expect(d.card(s.day, 'open')).to_be_visible(); expect(d.page.get_by_text(UNSURE, exact=True)).to_be_in_viewport(); d.not_saved(); d.unresolved(1); t.rows(s)
    d.home(); expect(d.card(s.day, 'open')).to_be_visible(); d.load(); expect(d.card(s.day, 'open')).to_be_visible(); d.context.clock.run_for(65_000); d.days_sent(s.day)
    d.heal(); d.open_close(); d.unresolved(1); d.button(APPROVE).click(); d.press(); d.saved(); d.no_card(); d.days_sent(s.day, s.day); [row] = t.rows(s, s.day); C.same_money(row)


@scenario('lost after saving, then midnight: the attempted day is checked, not the new one', 'midnight')
def _(t):
    s = t.shop(30); d = Device(t, s).open_close(); d.lose_after(); d.page.route('**/rest/v1/day_close_profit_report*closed_for=eq*', lambda r: r.abort()); d.press()
    d.unknown(s.day); d.heal(); t.midnight(s, d); d.shows(s.next, '0'); d.unresolved(1)
    d.page.unroute('**/rest/v1/day_close_profit_report*closed_for=eq*'); d.button(AGAIN).click(); expect(d.card(s.day, 'saved')).to_contain_text('150')
    expect(d.button(CLOSE)).to_have_count(0); d.button(ACK_SAVED).click(); d.no_card(); d.button(REVIEW).click(); d.press(); d.saved()
    d.days_sent(s.day, s.next); new, old = sorted(t.rows(s, s.day, s.next), key=lambda r: r['closed_for'], reverse=True); C.same_money(old); eq(Decimal(new['sales']), 0, 'new day')


@scenario('lost before saving, then midnight: reported as not in the record, then the new day is reviewed', 'midnight')
def _(t):
    s = t.shop(30); d = Device(t, s).open_close(); d.lose_before(); d.press(); expect(d.card(s.day, 'open')).to_be_visible(); d.heal()
    t.midnight(s, d); expect(d.card(s.day, 'elsewhere')).to_be_visible(); d.unresolved(1); expect(d.button(APPROVE)).to_have_count(0); t.rows(s)
    d.button(ACK_NONE).click(); d.no_card(); expect(d.button(CLOSE)).to_have_count(0); d.button(REVIEW).click(); d.press(); d.saved(); d.days_sent(s.day, s.next); t.rows(s, s.next)


@scenario('request delayed past the wait limit: unconfirmed, and a late save is found by checking')
def _(t):
    s = t.shop(); d = Device(t, s).open_close(); d.hold(); d.press(); d.wait_held(); d.context.clock.run_for(21_000)
    expect(d.card(s.day, 'open')).to_be_visible(); d.not_saved(); d.unresolved(1); eq(d.release().status, 200, 'late save'); t.rows(s, s.day)
    d.button(AGAIN).click(); expect(d.card(s.day, 'saved')).to_be_visible(); d.days_sent(s.day)


@scenario('request delayed past midnight: the server refuses it and nothing is stored', 'midnight')
def _(t):
    s = t.shop(60); d = Device(t, s).open_close(); d.hold(); d.press(); d.wait_held(); d.context.clock.run_for(21_000); expect(d.card(s.day, 'open')).to_be_visible()
    t.midnight(s, d); r = d.release(); eq((r.status, r.json()['message']), (400, 'expected_date_mismatch'), 'late request'); t.rows(s)
    d.button(AGAIN).click(); expect(d.card(s.day, 'elsewhere')).to_be_visible(); d.days_sent(s.day)


@scenario('a refused repeat does not settle the first attempt, which had been saved late', 'midnight')
def _(t):
    s = t.shop(60); d = Device(t, s, ahead=-3600).open_close(); d.hold(); d.press(); d.wait_held(); d.context.clock.run_for(21_000); expect(d.card(s.day, 'open')).to_be_visible()
    d.button(APPROVE).click(); eq(d.release().status, 200, 'first attempt saved late'); d.heal(); t.midnight(s); check = '**/rest/v1/day_close_profit_report*closed_for=eq*'
    d.page.route(check, lambda r: r.abort()); d.press(); d.unknown(s.day); d.not_saved(); d.days_sent(s.day, s.day)
    d.load(); d.unknown(s.day); d.page.unroute(check); d.button(AGAIN).click(); expect(d.card(s.day, 'saved')).to_contain_text('150'); t.rows(s, s.day)


@scenario('a failed check proves nothing: blocked, not saved and not missing')
def _(t):
    s = t.shop(); d = Device(t, s).open_close(); d.lose_before(); server = '**/rest/v1/rpc/get_tenant_today_estimate'; row = '**/rest/v1/day_close_profit_report*closed_for=eq*'
    d.page.route(row, lambda r: r.fulfill(status=503, content_type='application/json', body='{"message":"x"}')); d.press(); d.unknown(s.day); d.unresolved(1)
    d.page.unroute(row)
    for url, body in ((server, '{"today":null}'), (row, '{}'), (row, '[{"closed_for":"%s"}]' % s.next)):
        d.page.route(url, json_reply(body)); d.button(AGAIN).click()
        expect(d.card(s.day, 'checking')).to_have_count(0); d.unknown(s.day); d.unresolved(1); d.page.unroute(url)
    d.button(AGAIN).click(); expect(d.card(s.day, 'open')).to_be_visible()


@scenario('malformed, wrong-day and error replies are never success and never resent')
def _(t):
    good = {'success': True, 'timezone': 'Africa/Tripoli', **{k: 1 for k in C.MONEY}}
    s = t.shop(); d = Device(t, s).open_close()
    for i, (status, body) in enumerate([(200, {}), (200, None), (200, good), (200, {**good, 'closed_for': s.next}), (200, {**good, 'closed_for': s.day, 'success': 'true'}),
                                        (200, {**good, 'closed_for': s.day, 'sales': '1'}), (500, {'code': '57014', 'message': 'timeout'}),
                                        (400, {'code': 'P0001', 'message': 'expected_date_mismatch', 'details': '{"saved":true}'})]):
        d.answer(status, json.dumps(body)); d.press(); expect(d.card(s.day, 'open')).to_be_visible(); d.not_saved(); d.unresolved(i + 1); d.heal()
        d.button(APPROVE).click(); d.context.clock.run_for(5_000)
    t.rows(s); d.press(); d.saved(); d.no_card(); t.rows(s, s.day)


@scenario('the dated function is missing: refused plainly, the old function is never called', 'alone')
def _(t):
    s = t.shop(); d = Device(t, s).open_close(); path = f'/rest/v1/rpc/{RPC}?p_expected_date={s.day}'; auth = {'Authorization': 'Bearer ' + t.s.token(s.owner)}
    C.q("drop function public.close_day_for_date(date, text); notify pgrst, 'reload schema'")
    try:
        t.s.wait(lambda: t.s.get(path, auth)[0] == 404); d.press(); expect(d.page.get_by_text('إقفال اليوم غير متاح على الخادم الآن', exact=False)).to_be_visible(); d.not_saved(); d.no_card()
        d.context.clock.run_for(65_000); d.days_sent(s.day); eq(d.old, [], 'old function'); t.rows(s)
    finally:
        t.s.psql(st.NEW.read_text()); C.q("notify pgrst, 'reload schema'"); t.s.wait(lambda: t.s.get(path, auth)[0] != 404)


@scenario('before the migration: refused plainly, nothing is saved, the old function is never called', 'absent')
def _(t):
    s = t.shop(); d = Device(t, s).open_close(); eq(C.q("select to_regprocedure('public.close_day_for_date(date,text)') is null"), 't', 'migration absent')
    d.press(); expect(d.page.get_by_text('إقفال اليوم غير متاح على الخادم الآن', exact=False)).to_be_visible(); d.not_saved(); d.no_card()
    d.context.clock.run_for(65_000); d.days_sent(s.day); eq(d.old, [], 'old function'); t.rows(s)


@scenario('offline press: nothing is sent, not even after the connection returns')
def _(t):
    s = t.shop(); d = Device(t, s).open_close(); expect(d.button(CLOSE)).to_be_enabled(); d.network(False); d.button(CLOSE).click(); time.sleep(1)
    told = d.page.get_by_text('فلم يُرسل', exact=False).is_visible(); d.not_saved(); d.no_card(); d.network(True); d.context.clock.run_for(65_000); time.sleep(1)
    d.days_sent(); t.rows(s); assert told, 'the person was not told that nothing was sent'; d.load(); d.open_close(); d.press(); d.saved(); d.days_sent(s.day)


@scenario('two devices press together: one row, both told that day')
def _(t):
    s = t.shop(); a, b = Device(t, s).open_close(), Device(t, s, ahead=5).open_close()
    for d in (a, b):
        d.hold(); d.press(); d.wait_held()
    for d in (a, b):
        d.held.pop(0).continue_()
    a.saved(); b.saved(); [row] = t.rows(s, s.day); C.same_money(row); eq(C.audits(s), '1', 'audit rows')


@scenario('one device lost its request while another saved the day')
def _(t):
    s = t.shop(); a, b = Device(t, s).open_close(), Device(t, s).open_close(); a.lose_before(); a.press(); expect(a.card(s.day, 'open')).to_be_visible(); b.press(); b.saved()
    a.button(AGAIN).click(); expect(a.card(s.day, 'saved')).to_contain_text('أو من جهاز آخر'); a.days_sent(s.day); t.rows(s, s.day)


@scenario('a second tab of the same account is blocked by the first tab, another account is not told')
def _(t):
    s, other = t.shop(), None; a = Device(t, s).open_close(); b = Device(t, s, context=a.context).open_close(); expect(b.button(CLOSE)).to_be_enabled(); a.lose_before(); a.press()
    expect(a.card(s.day, 'open')).to_be_visible(); expect(b.card(s.day, 'open')).to_be_visible(); b.unresolved(0)
    other = C.shop(); C.q("update auth.users set confirmation_token='', recovery_token='', email_change_token_new='', email_change='' where confirmation_token is null")
    c = Device(t, other, context=a.context).open_close(); c.no_card(); c.press(); c.saved(); expect(a.card(s.day, 'open')).to_be_visible(); t.rows(s); t.rows(other, other.day)


@scenario('the person moved to another screen before the reply: told there, not moved')
def _(t):
    s = t.shop(); d = Device(t, s).open_close(); d.hold(); d.press(); d.wait_held(); d.home(); d.page.get_by_role('button', name='المحل', exact=True).filter(visible=True).first.click()
    d.page.get_by_role('button').filter(has_text='المصروفات').filter(visible=True).first.click()
    heading = d.page.get_by_role('heading', name='المصروفات', exact=True); expect(heading).to_be_visible(); d.held.pop(0).continue_(); d.saved(); expect(heading).to_be_visible(); time.sleep(.5); expect(heading).to_be_visible(); d.days_sent(s.day)


@scenario('staff are refused by the server and nothing is left pending')
def _(t):
    s = t.shop(); d = Device(t, s, who='staff').open_close(); d.press(); expect(d.page.get_by_text('ليست لديك صلاحية', exact=False)).to_be_visible(); d.not_saved(); d.no_card(); t.rows(s)


def play(s, browser, name, f, page_dir=None):
    t, t0 = Run(s, browser, page_dir), time.time()
    r = {'name': name}
    try:
        f(t)
        eq([x for d in t.devices for x in d.old], [], 'calls to the old close_day')
        eq((t.errors, t.external), ([], []), 'page errors and external requests')
        r['passed'] = True
    except Exception as e:   # noqa: BLE001 - every failure is a result
        r.update(passed=False, lab_problem=isinstance(e, (RuntimeError, OSError)), error=re.sub(r'\x1b\[[0-9;]*m', '', str(e) or type(e).__name__)[:900])
        if os.environ.get('WIRE_SHOTS') and t.devices:
            try:
                t.devices[0].page.screenshot(path=f"{os.environ['WIRE_SHOTS']}/{len(name)}-{int(t0)}.png", full_page=True)
            except Error:
                pass
    finally:
        for c in t.contexts:
            for x in [c, *c.pages]:   # a reply still held back by a test must not outlive it
                x.unroute_all(behavior='ignoreErrors')
            c.close()
    r['seconds'] = round(time.time() - t0, 1)
    return r


def caught(results):
    """Every named scenario failed, and because of the page: a lab that was slow or down proves nothing."""
    return bool(results) and all(not r['passed'] and not r.get('lab_problem') for r in results)


def play_running(s, a):
    """Everything on one running stack: the calm scenarios side by side, then the one that changes the
    database, then all that need midnight at the same one."""
    pages = [(None, a.bundle, [n for n, _ in SCENARIOS if ('absent' in TAGS[n]) == a.absent])]
    if a.broken:
        plan = json.loads((Path(a.broken) / 'broken.json').read_text())
        pages += [(b, Path(a.broken) / b, expected) for b, expected in sorted(plan.items())]
    run = dict(SCENARIOS); assert all(n in run for _, _, names in pages for n in names)
    jobs = [(page, folder, n) for page, folder, names in pages for n in names if not a.only or a.only in (page or n)]

    def one(job):
        page, folder, n = job
        with sync_playwright() as pw:
            browser = pw.chromium.launch(args=['--disable-background-networking'])
            try:
                return page, play(s, browser, n, run[n], folder)
            finally:
                browser.close()

    done = []
    for tag, workers in ((None, 4), ('alone', 1), ('midnight', len(jobs))):
        group = [j for j in jobs if (tag in TAGS[j[2]] if tag else not {'alone', 'midnight'} & set(TAGS[j[2]]))]
        if group:
            with ThreadPoolExecutor(workers) as x:
                done += x.map(one, group)
    results = [r for page, r in done if page is None]
    broken = [{'broken': b, 'caught': caught([r for p, r in done if p == b]), 'results': [r for p, r in done if p == b]}
              for b in sorted({p for p, _ in done if p})]
    return {'results': results, 'broken': broken, 'passed': sum(r['passed'] for r in results) + sum(r['caught'] for r in broken), 'total': len(results) + len(broken)}


def play_moved(s, a, part, parts):
    """One scenario after another on the lab's own database, whose clock can be moved."""
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=['--disable-background-networking'])
        try:
            if a.broken:
                rows = []
                plan = sorted(json.loads((Path(a.broken) / 'broken.json').read_text()).items())
                known = {n for n, _ in SCENARIOS}
                for i, (name, expected) in enumerate(plan):
                    assert set(expected) <= known, name
                    if i % parts == part - 1 and (not a.only or a.only == name):
                        st.Gateway.static = Path(a.broken) / name
                        got = [play(s, browser, n, f) for n, f in SCENARIOS if n in expected]
                        rows.append({'broken': name, 'caught': caught(got), 'results': got})
                return {'broken': rows, 'passed': sum(r['caught'] for r in rows), 'total': len(rows)}
            st.Gateway.static = a.bundle
            chosen = [x for i, x in enumerate(x for x in SCENARIOS if 'absent' not in TAGS[x[0]]) if i % parts == part - 1 and (not a.only or a.only in x[0])]
            got = [play(s, browser, n, f) for n, f in chosen]
            return {'results': got, 'passed': sum(r['passed'] for r in got), 'total': len(got)}
        finally:
            browser.close()


def main():
    global C
    p = argparse.ArgumentParser()
    p.add_argument('out')
    p.add_argument('--bundle', required=True); p.add_argument('--stack'); p.add_argument('--absent', action='store_true')
    for name in ('pg-bin', 'auth', 'postgrest', 'faketime'):
        p.add_argument('--' + name, required='--stack' not in sys.argv)
    p.add_argument('--broken'); p.add_argument('--part', default='1/1'); p.add_argument('--only')
    a = p.parse_args()
    if a.absent and not a.stack:
        sys.exit('--absent needs --stack')
    if os.geteuid() == 0:
        sys.exit('Run as a normal user: PostgreSQL refuses to run as root.')
    part, parts = map(int, a.part.split('/'))
    out = Path(a.out).resolve(); out.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix='wire-')); s = (st.Running if a.stack else st.Stack)(a, root); report = {'part': a.part}
    try:
        s.up()
        sys.path.insert(0, str(st.ROOT / 'tests/close-day-for-date'))
        argv, sys.argv = sys.argv, ['contract.py']
        import contract as C
        sys.argv = argv
        report |= {'postgresql': s.psql('show server_version'), 'stand_in_extensions': s.stubbed}
        report |= {'clock': 'real', **play_running(s, a)} if a.stack else play_moved(s, a, part, parts)
    except Exception as e:   # noqa: BLE001
        report |= {'passed': 0, 'total': 1, 'error': (str(e) or type(e).__name__)[-1500:]}
        for log in ('auth.log', 'pg-moved.log', 'rest.log'):
            if (root / log).exists():
                report[log] = (root / log).read_text(errors='replace')[-600:]
    finally:
        s.stop(); shutil.rmtree(root, ignore_errors=True)
    name = ('absent' if a.absent else 'running') + '.json' if a.stack else ('broken' if a.broken else 'wire') + f'-{part}of{parts}.json'
    (out / name).write_text(json.dumps(report, ensure_ascii=False, indent=1) + '\n')
    for r in report.get('results', []):
        print('PASS' if r['passed'] else 'FAIL', r['seconds'], r['name'], r.get('error', ''))
    for r in report.get('broken', []):
        print('CAUGHT' if r['caught'] else 'MISSED', r['broken'])
    print(f"{name}: {report['passed']}/{report['total']} {report.get('error', '')}", flush=True)
    sys.exit(0 if report['total'] and report['passed'] == report['total'] else 1)


if __name__ == '__main__':
    main()
