#!/usr/bin/env python3
"""TOAST-TIMER-01: a message keeps its own two seconds, whatever was shown before it.

The real app page of the money journey (tests/c5-journey/build.mjs, unchanged) with React Query and
supabase-js. Only its server is a stub, with synthetic rows. The clock of the page is Playwright's and
stands still unless the test moves it, so the times below are the page's own and do not depend on how
fast the machine is.

usage: browser.py OUT --pages DIR [--only NAME]
  DIR/main     the page            node tests/c5-journey/build.mjs DIR/main
  DIR/broken   its broken copies   node tests/day-close-wire/broken.mjs DIR/broken --toast   (without them the verdict fails)
Writes OUT/toast-timer.json. tests/day-close-wire/verdict.py judges it by name: a case that is missing,
skipped or not listed fails there, and so does a broken copy that no scenario noticed.
"""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
import functools
import http.server
import json
from pathlib import Path
import re
import sys
import threading
import time
from urllib.parse import urlsplit

from playwright.sync_api import Error, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'day-close-wire'))
from caught import page_caught, page_failed  # noqa: E402

API = 'http://127.0.0.1:54321'   # the only address the page's client accepts; nothing listens, the test answers
STAYS, SLACK, STEP = 2000, 30, 10   # milliseconds of the page's clock
WHOLE, RETURNED, EXPENSE = '✓ سُلِّمت كاملة — دخلت العهدة', '✓ أُرجعت — لا دين ولا عهدة', 'تم تسجيل المصروف'
SHEET = 'إضافة مصروف سريع'
NOW = '2026-12-21T10:00:00+00:00'
USER, SHOP, CUSTOMER, COURIER = [f'{i}0000000-0000-4000-8000-000000000000' for i in range(1, 5)]
SCENARIOS = {}

# When each text appeared and went, by the page's own clock.
WATCH = '''window.seen = []; const on = {};
new MutationObserver(() => {
  const text = document.body ? document.body.textContent : '';
  for (const t of %s) if (text.includes(t) !== !!on[t]) { on[t] = !on[t]; seen.push([t, on[t], Date.now()]); }
}).observe(document, { subtree: true, childList: true, characterData: true });''' % json.dumps([WHOLE, RETURNED, EXPENSE, SHEET])


def scenario(name, width=390):
    def add(f):
        SCENARIOS[name] = (f, width); return f
    return add


def part(data):
    return base64.urlsafe_b64encode(json.dumps(data).encode()).decode().rstrip('=')


class Shop:
    """The page of one shop, two orders with the courier, and a clock that waits for the test."""

    def __init__(self, page, origin):
        self.page, self.origin, self.expenses, self.strange = page, origin, [], []
        self.state = {f'{i}0000000-0000-4000-8000-000000000009': 'pending' for i in (1, 2)}
        page.set_default_timeout(10_000)
        page.on('pageerror', lambda e: self.strange.append(str(e)[:200]))
        page.route('**/*', self.answer)
        token = '.'.join([part({'alg': 'HS256', 'typ': 'JWT'}), part({'sub': USER, 'role': 'authenticated', 'exp': 4102444800}), part('synthetic')])
        page.add_init_script('window.journeyFixture=' + json.dumps({'url': API, 'anon': 'synthetic', 'token': token, 'refresh': 'synthetic'}))
        page.add_init_script(WATCH)
        page.clock.install(time=NOW)
        page.goto(origin)
        page.wait_for_function('window.journeyReady===true')
        page.get_by_text('إجراءات سريعة', exact=True).wait_for()
        page.get_by_text('طلبات توصيل غير مكتملة').first.wait_for()
        page.clock.pause_at(self.now() / 1000 + 1)   # in seconds

    def answer(self, route):
        r = route.request; path = urlsplit(r.url).path; name = path.split('/')[-1]
        cors = {'access-control-allow-origin': '*', 'access-control-allow-headers': '*', 'access-control-allow-methods': '*'}
        def reply(data, status=200, headers=None):
            route.fulfill(status=status, headers={**cors, **(headers or {})}, content_type='application/json', body=json.dumps(data))
        if r.url.startswith((self.origin, 'data:', 'blob:')):
            return route.continue_()
        if not r.url.startswith(API + '/'):
            self.strange.append(r.url.split('?')[0][:80]); return route.abort()
        if r.method == 'OPTIONS':
            return reply({})
        if path.startswith('/auth/v1/user'):
            return reply({'id': USER, 'aud': 'authenticated', 'role': 'authenticated', 'app_metadata': {}, 'user_metadata': {}, 'created_at': NOW})
        if name == 'update_courier_order_state':
            sent = r.post_data_json; self.state[sent['p_order_id']] = sent['p_state']; return reply({'ok': True})
        if name == 'get_tenant_today_estimate':
            return reply({'today': NOW[:10], 'timezone': 'Africa/Tripoli', 'sales': 0, 'collected': 0, 'expenses': 0, 'realized_profit': 0})
        if name == 'expenses' and r.method == 'POST':
            self.expenses.append(r.post_data_json); return reply([], 201)
        if r.method != 'GET' or '/rpc/' in path:
            self.strange.append(f'{r.method} {path}'); return reply({}, 400)
        rows = {'profiles': [{'tenant_id': SHOP}], 'user_roles': [{'role': 'owner'}],
                'tenants': [{'id': SHOP, 'name': 'Synthetic', 'timezone': 'Africa/Tripoli', 'business_type': 'retail', 'trial_ends_at': None}],
                'customers': [{'id': CUSTOMER, 'name': 'Synthetic customer', 'phone': None}], 'couriers': [{'id': COURIER, 'name': 'Synthetic courier', 'phone': None}],
                'expenses': [{'id': f'{i}0000000-0000-4000-8000-000000000008', 'type': e['type'], 'amount': e['amount'], 'method': e['method'], 'note': None, 'created_at': NOW}
                             for i, e in enumerate(self.expenses, 1)],
                'orders': [{'id': o, 'number': i, 'tenant_number': i, 'total': 50, 'paid': 0, 'customer_id': CUSTOMER, 'status': 'debt', 'delivery': 'direct' if s == 'returned' else 'courier',
                            'courier_id': None if s == 'returned' else COURIER, 'courier_state': s, 'collected_by_courier': 50 if s == 'delivered_full' else 0, 'created_at': NOW, 'updated_at': NOW, 'order_items': [], 'lines': [{'count': 0}]}
                           for i, (o, s) in enumerate(self.state.items(), 1)]}.get(name, [])
        # Like the real API: a list that is asked to be counted says how many rows there are (tests/read-limit has the real one).
        counted = 'count=exact' in (r.headers.get('prefer') or '')
        total = {'access-control-expose-headers': 'Content-Range', 'content-range': f'0-{len(rows) - 1}/{len(rows)}' if rows else '*/0'} if counted else {}
        reply((rows[0] if rows else None) if 'vnd.pgrst.object' in (r.headers.get('accept') or '') else rows, headers=total)

    # The clock.  React and the network work while it stands still; timers do not.
    def now(self):
        return self.page.evaluate('Date.now()')

    def draw(self):
        self.page.evaluate('() => new Promise(done => { const c = new MessageChannel(); let n = 3; c.port1.onmessage = () => --n ? c.port2.postMessage(0) : done(); c.port2.postMessage(0); })')

    def until(self, what, ready):
        """Real time for the network and the drawing, one millisecond of the page's clock per look."""
        end = time.monotonic() + 10
        while not ready():
            if time.monotonic() > end:
                raise RuntimeError('did not happen: ' + what)
            self.page.clock.run_for(1); self.page.wait_for_timeout(15)

    def go_to(self, at, what):
        """Moves the page's clock to a given moment, in small steps so that every change is seen in time."""
        left = at - self.now()
        if left < 0:
            raise RuntimeError(f'{what}: the page was already {-left} ms further')
        while left > 0:
            self.page.clock.run_for(min(STEP, left)); self.draw(); left -= STEP

    def when(self, text, shown=True):
        return [at for t, on, at in self.page.evaluate('seen') if t == text and on is shown]

    # What the person does.
    def click(self, name):
        button = self.page.get_by_role('button', name=name, exact=isinstance(name, str)).filter(visible=True).first
        self.until(f'the button {name} can be pressed', lambda: button.count() and button.is_enabled())   # after a save the page reads again
        button.click()

    def home(self):
        back = self.page.get_by_role('button', name='عودة للرئيسية', exact=True).filter(visible=True)
        back.first.click() if back.count() else self.click('الرئيسية')
        self.page.get_by_text('إجراءات سريعة', exact=True).wait_for()

    def custody(self):
        self.click(re.compile('طلبات توصيل غير مكتملة'))
        self.page.get_by_role('heading', name='عهدة المندوب', exact=True).wait_for()

    def deliver(self, how, message, at=None):
        self.click('تحديث حالة التسليم ←'); self.click(how)
        if at is not None:
            self.go_to(at, message)
        self.click('تأكيد')
        self.until(message, lambda: self.when(message))
        return self.when(message)[-1]

    def expense(self, at=None):
        """Records one expense. Its message starts in the same moment in which the sheet closes."""
        self.click('إضافة مصروف')
        self.page.get_by_placeholder('0', exact=True).fill('5')
        self.page.get_by_placeholder('مثال: نقل', exact=True).fill('Synthetic expense')
        if at is not None:
            self.go_to(at, 'the expense')
        before = len(self.when(SHEET, False)); self.click('حفظ المصروف')
        self.until('the expense is saved', lambda: len(self.when(SHEET, False)) > before)
        return self.when(SHEET, False)[-1]

    def stays(self, text, start):
        """The message is there from its start for two seconds, and then it is gone."""
        self.go_to(start + STAYS + 1500, text)
        shown = self.when(text); gone = [at for at in self.when(text, False) if at > start]
        if not any(abs(at - start) <= SLACK for at in shown):
            raise AssertionError(f'never shown: {text}')
        if not gone:
            raise AssertionError(f'still shown {STAYS + 1500} ms after its start: {text}')
        if abs(gone[0] - start - STAYS) > SLACK:
            raise AssertionError(f'stayed {gone[0] - start} ms, not {STAYS}: {text}')
        if len([at for at in shown if at > start + SLACK]):
            raise AssertionError(f'came back: {text}')


def within(first, second, low, high):
    if not low <= second - first <= high:
        raise RuntimeError(f'the second message came {second - first} ms after the first; this case needs {low} to {high}')


def returned_then_expense(shop):
    """The order of the money journey that failed on GitHub (run 51801272308): a return, then an expense."""
    shop.custody(); first = shop.deliver('أُرجعت', RETURNED); shop.home()
    second = shop.expense(first + 1750); within(first, second, 1750, 1950)
    shop.stays(EXPENSE, second)


scenario('a return, then an expense 1.8 s later: its message keeps its own two seconds, phone')(returned_then_expense)
scenario('a return, then an expense 1.8 s later: its message keeps its own two seconds, desktop', 1280)(returned_then_expense)


@scenario('a message 0.4 s after another one replaces it and keeps its own two seconds')
def soon(shop):
    shop.custody(); first = shop.deliver('سُلِّمت كاملة', WHOLE)
    second = shop.deliver('أُرجعت', RETURNED, first + 400); within(first, second, 400, 1000)
    if not [at for at in shop.when(WHOLE, False) if at <= second + SLACK]:
        raise AssertionError('the first message is still shown beside the second')
    shop.stays(RETURNED, second)


@scenario('three messages in a row: only the last one decides when it goes')
def three(shop):
    shop.custody(); shop.deliver('سُلِّمت كاملة', WHOLE)
    second = shop.deliver('أُرجعت', RETURNED); shop.home()
    third = shop.expense(second + 1500); within(second, third, 1500, 1950)
    shop.stays(EXPENSE, third)


@scenario('the same message twice: two seconds from the second one')
def twice(shop):
    first = shop.expense(); second = shop.expense(first + 1200); within(first, second, 1200, 1950)
    gone_early = [at for at in shop.when(EXPENSE, False) if at <= second]
    if gone_early:
        raise RuntimeError('the first message was gone before the second')
    shop.go_to(second + STAYS + 1500, 'the second expense')
    gone = shop.when(EXPENSE, False)
    if len(gone) != 1 or abs(gone[0] - second - STAYS) > SLACK:
        raise AssertionError(f'gone {[at - second for at in gone]} ms after the second message, not once after {STAYS}')
    if len(shop.expenses) != 2:
        raise AssertionError(f'{len(shop.expenses)} expenses sent, not 2')


@scenario('unchanged: one message alone goes after two seconds')
def alone(shop):
    shop.stays(EXPENSE, shop.expense())


@scenario('unchanged: a message after the first one is gone keeps two seconds')
def later(shop):
    shop.custody(); first = shop.deliver('أُرجعت', RETURNED); shop.home()
    second = shop.expense(first + 2500); within(first, second, 2500, 3500)
    if not shop.when(RETURNED, False):
        raise AssertionError('the first message never went')
    shop.stays(EXPENSE, second)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def play(job):
    build, name, folder = job
    run, width = SCENARIOS[name]; r = {'name': name}; start = time.time()
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(folder)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            shop = None
            try:
                context = browser.new_context(viewport={'width': width, 'height': 900}, locale='ar', service_workers='block')
                shop = Shop(context.new_page(), f'http://127.0.0.1:{server.server_port}/')
                run(shop)
                if shop.strange:
                    raise RuntimeError(f'unexpected: {shop.strange[:3]}')
                r['passed'] = True
            except Exception as e:   # noqa: BLE001 - every failure is a result
                r.update(passed=False, lab_problem=not page_failed(e) or bool(shop and shop.strange), error=re.sub(r'\x1b\[[0-9;]*m', '', str(e) or type(e).__name__)[:500])
            finally:
                try:
                    zero = shop.when(WHOLE) + shop.when(RETURNED) + shop.when(EXPENSE) if shop else []
                    r['shown'] = [[t, 'shown' if on else 'gone', at - min(zero)] for t, on, at in shop.page.evaluate('seen') if t != SHEET] if zero else []
                except Error:
                    pass
                browser.close()
    except Exception as e:   # noqa: BLE001
        r.update(passed=False, lab_problem=True, error=(str(e) or type(e).__name__)[:500])
    finally:
        server.shutdown(); server.server_close()
    r['seconds'] = round(time.time() - start, 1)
    return build, r


def main():
    p = argparse.ArgumentParser()
    p.add_argument('out'); p.add_argument('--pages', required=True); p.add_argument('--only')
    a = p.parse_args(); out, pages = Path(a.out).resolve(), Path(a.pages).resolve()
    out.mkdir(parents=True, exist_ok=True); result = out / 'toast-timer.json'
    result.unlink(missing_ok=True)   # an older answer must never be read as this one
    listed = pages / 'broken' / 'broken.json'
    plan = json.loads(listed.read_text()) if listed.exists() else {}
    assert all(names and all(n in SCENARIOS for n in names) for names in plan.values()), 'broken.json names no scenario, or an unknown one'
    jobs = [('main', n, pages / 'main') for n in SCENARIOS] + [(b, n, pages / 'broken' / b) for b, names in plan.items() for n in names]
    jobs = [j for j in jobs if not a.only or a.only in ' / '.join(j[:2])]
    with ThreadPoolExecutor(4) as x:
        done = list(x.map(play, jobs))
    rows = [r for b, r in done if b == 'main']
    copies = [{'broken': b, 'caught': page_caught([r for x, r in done if x == b]), 'results': [r for x, r in done if x == b]} for b in plan if any(x == b for x, _ in done)]
    result.write_text(json.dumps({'clock': 'controlled', 'results': rows, 'broken': copies}, ensure_ascii=False, indent=1) + '\n')
    for r in rows:
        print('PASS' if r['passed'] else 'FAIL', r['seconds'], r['name'], r.get('error', ''))
    for c in copies:
        print('CAUGHT' if c['caught'] else 'MISSED', c['broken'], '|', '; '.join(r.get('error', 'passed') for r in c['results']))
    good = sum(r['passed'] for r in rows) + sum(c['caught'] for c in copies)
    print(f'toast-timer.json: {good}/{len(rows) + len(copies)}', flush=True)
    sys.exit(0 if good and good == len(rows) + len(copies) else 1)


if __name__ == '__main__':
    main()
