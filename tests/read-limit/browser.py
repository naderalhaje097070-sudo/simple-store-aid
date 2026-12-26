#!/usr/bin/env python3
"""READ-LIMIT-01: the phone, the database and the saved day report show the same figures, however long the lists are.

The real page, React Query, supabase-js, PostgREST with its row limit, SQL functions and PostgreSQL. Only the
moment of a change or a failure is chosen here, between the page and the server. Synthetic shops on a disposable
local stack that is already up; every sale, collection and removal is made by the functions the page uses.

usage: browser.py OUT --stack STATUS.json --bundle DIR [--broken DIR] [--only NAME]   ("--only broken": every broken page)
Build DIR first:  node tests/c5-journey/build.mjs DIR      (--broken: node tests/read-limit/broken.mjs DIR)
With --broken every broken page must fail its named scenarios, because of what it shows.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import time

from playwright.sync_api import Error, expect, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'tests/day-close-wire'), str(ROOT / 'tests/close-day-for-date')]
import stack as st
from caught import page_caught, page_failed

LISTS = ('orders', 'payments', 'expenses', 'customers', 'products')
MONEY_FAILED, NOT_COMPLETE, UNAVAILABLE = 'تعذّر تحميل البيانات المالية', 'الملخص المالي غير مكتمل', 'غير متاح'
OLD_CUSTOMER, OLD_PRODUCT = 'زبون قديم', 'صنف قديم'
SCENARIOS = {}


def scenario(name):
    def add(f):
        SCENARIOS[name] = f; return f
    return add


def eq(a, b, what=''):
    assert a == b, f'{what}: {a!r} != {b!r}'


class Shop:
    """`n` rows in every list. The oldest five invoices are debts of 100, each with 40 collected today; the others
    are cash sales of 10, the newest twenty of today. Customers and products are written in one moment, after the
    ones that the sales use. n is at least 25."""
    def __init__(self, n):
        s = C.shop(st_run.before_midnight(600), data=False)
        self.id, self.owner, self.day = s.id, s.owner, s.day
        C.q("update auth.users set confirmation_token='', recovery_token='', email_change_token_new='', email_change='',"
            " email_change_token_current='', phone_change='', phone_change_token='', reauthentication_token='' where confirmation_token is null")
        C.q(f"""insert into public.customers(tenant_id,name,created_at) values ('{s.id}','{OLD_CUSTOMER}',now()-interval '60 days');
          insert into public.products(tenant_id,name,price,cost,stock,created_at) values ('{s.id}','{OLD_PRODUCT}',10,6,1000000,now()-interval '60 days')""")
        self.customer = C.q(f"select id from public.customers where tenant_id='{s.id}'")
        self.product = C.q(f"select id from public.products where tenant_id='{s.id}'")
        self.ask(f"""insert into public.customers(tenant_id,name) select '{s.id}','عميل '||i from generate_series(2,{n}) i;
          insert into public.products(tenant_id,name,price,cost,stock) select '{s.id}','صنف '||i,1,0.5,1000 from generate_series(2,{n}) i;
          insert into public.expenses(tenant_id,type,amount) select '{s.id}','نقل',1 from generate_series(1,{n}) i;
          select count(*) from (select {self.sale(0, 10, True)} from generate_series(1,5)) x;
          select count(*) from (select {self.sale(10, 1)} from generate_series(6,{n})) x""")
        self.ask(f"select count(*) from (select public.collect_order_debt_idempotent(gen_random_uuid(),id,40,'cash') from public.orders where tenant_id='{s.id}' and paid=0) x")
        # The functions write now(). The rows are spread over the past without running the triggers.
        when = f"case when r<=5 then now()-interval '45 days' when r<={n - 20} then now()-interval '40 days'+r*(interval '38 days'/{n}) else now()-({n}-r)*interval '1 second' end"
        C.q(f"""set session_replication_role=replica;
          with x as (select id,tenant_number r from public.orders where tenant_id='{s.id}') update public.orders o set created_at={when},updated_at={when} from x where x.id=o.id;
          update public.payments p set created_at=case when p.kind='sale' then o.created_at else now()-interval '30 seconds' end from public.orders o where o.id=p.order_id and p.tenant_id='{s.id}';
          with x as (select id,row_number() over (order by id) r from public.expenses where tenant_id='{s.id}') update public.expenses e set created_at={when} from x where x.id=e.id;
          select count(*) from public.orders where tenant_id='{s.id}'""")
        for table in LISTS:
            eq(int(C.q(f"select count(*) from public.{table} where tenant_id='{s.id}'")), n, f'seeded {table}')

    def ask(self, sql):
        """As the owner, with the rights of a signed-in person."""
        r = C.by(self.owner, sql).result()
        assert r['ok'], r
        return r['value']

    def sale(self, paid, qty, credit=False):
        items = f"jsonb_build_array(jsonb_build_object('productId','{self.product}','qty',{qty}))"
        return f"public.create_sale_with_items_idempotent(gen_random_uuid(),{repr(self.customer) if credit else 'null'},'direct',null,{paid},'cash',{items},null)"

    def truth(self):
        """The figures of the database: sums over all rows, and the server's own summary of today."""
        got = json.loads(C.q(f"""select jsonb_build_object(
          'debts',(select sum(total-paid) from public.orders where tenant_id='{self.id}' and customer_id is not null),
          'orders',(select count(*) from public.orders where tenant_id='{self.id}'),
          'recent',(select jsonb_agg(x order by x desc) from (select tenant_number x from public.orders where tenant_id='{self.id}' order by created_at desc,id desc limit 3) z))"""))
        today = json.loads(self.ask('select public.get_tenant_today_estimate()'))
        return {**got, 'collected': today['collected'], 'expenses': today['expenses'], 'sales': today['sales']}


class Phone:
    def __init__(self, t, shop):
        self.t, self.shop, self.asked = t, shop, []
        c = t.browser.new_context(viewport={'width': 390, 'height': 844}, locale='ar', service_workers='block'); t.contexts.append(c)
        c.route(st_run.page_origin + '/**', lambda r: r.continue_(url=st_run.page_url(t.page, r.request.url)))
        self.page = p = c.new_page(); p.set_default_timeout(20_000); t.phones.append(self)
        p.on('request', lambda r: self.asked.append(r.url) if r.method == 'GET' and '/rest/v1/' in r.url else None)
        p.on('pageerror', lambda e: t.errors.append(str(e)[:200]))
        p.add_init_script('window.journeyFixture=' + json.dumps(
            {'url': f'http://127.0.0.1:{st.API}', 'anon': st_run.token(None, 'anon'), 'token': st_run.token(shop.owner), 'refresh': 'synthetic'}))

    def on(self, table, act, when=lambda url: 'or=' in url):
        """Calls act() while a request for this list is held back: by default a later page."""
        def handle(route):
            if when(route.request.url):
                reply = act()
                if reply:
                    return route.fulfill(**reply)
            route.continue_()
        self.page.route(re.compile(rf'/rest/v1/{table}\?'), handle)

    def open(self):
        self.page.goto(st_run.page_origin + '/')
        expect(self.page.get_by_text('إجراءات سريعة', exact=True)).to_be_visible()
        self.done()
        return self

    def done(self):
        """No list is being read any more, so what is shown is final."""
        expect(self.page.get_by_text('جارٍ تحميل البيانات المالية', exact=True)).to_have_count(0, timeout=30_000)
        expect(self.page.get_by_text('جارٍ تحديث البيانات المالية', exact=True)).to_have_count(0, timeout=30_000)
        self.page.wait_for_load_state('networkidle')

    def figure(self, label):
        card = self.page.get_by_text(label, exact=True).filter(visible=True).first
        near = card.locator('xpath=ancestor::*[.//*[contains(concat(" ",@class," ")," num ")]][1]')
        return int(near.locator('.num').first.inner_text(timeout=5000).replace(',', '')) if near.count() else None

    def recent(self):
        """The invoice numbers under "آخر الفواتير", from the top. A row shows the last two digits, then the whole number."""
        box = self.page.get_by_text('آخر الفواتير', exact=True).locator('xpath=../..')
        return [int(x) for x in re.findall(r'#(\d+)', box.inner_text())][1::2]

    def tab(self, name):
        self.page.get_by_role('button', name=name, exact=True).filter(visible=True).last.click()

    def section(self, name):
        self.tab('المحل'); self.page.get_by_role('button', name=re.compile(f'^{name}')).filter(visible=True).first.click()

    def close_preview(self):
        self.page.get_by_role('button', name=re.compile('^إقفال اليوم')).filter(visible=True).first.click()
        return self.figure('دخل فعلًا اليوم'), self.figure('مصروفات اليوم'), self.figure('ديون لم تُحصّل')

    def shows(self, truth):
        """Home, then the preview of the day close."""
        eq((self.figure('المحصّل فعليًا'), self.figure('ديون العملاء')), (truth['collected'], truth['debts']), 'home: collected today, debts')
        eq(self.recent(), truth['recent'], 'the last invoices')
        eq(self.close_preview(), (truth['collected'], truth['expenses'], truth['debts']), 'day close: collected, expenses, debts')

    def refused(self):
        """No figure, in part or as a zero, and it says so."""
        expect(self.page.get_by_text(NOT_COMPLETE, exact=True)).to_be_visible(timeout=40_000)
        expect(self.page.get_by_text(MONEY_FAILED, exact=True)).to_be_visible(timeout=40_000)


class Run:
    def __init__(self, browser, page):
        self.browser, self.page, self.contexts, self.phones, self.errors, self.notes = browser, page, [], [], [], {}


FAILED = {'status': 500, 'content_type': 'application/json', 'headers': {'Access-Control-Allow-Origin': '*'}, 'body': '{"message":"synthetic failure"}'}


def size(n):
    @scenario(f'{n} rows in every list: phone, database and saved report agree')
    def _(t):
        """Every figure is taken first and compared at the end, so a failure shows all of them."""
        s = Shop(n); truth = s.truth()
        eq((truth['collected'], truth['debts'], truth['expenses'], truth['orders']), (400, 300, 20, n), 'the shop as designed')
        t0 = time.time(); p = Phone(t, s).open()
        t.notes |= {'seconds to complete figures': round(time.time() - t0, 1), 'requests': {x: sum(f'/{x}?' in u for u in p.asked) for x in LISTS}}
        expect(p.page.get_by_text(NOT_COMPLETE, exact=True)).to_have_count(0)
        home = (p.figure('المحصّل فعليًا'), p.figure('ديون العملاء')); recent = p.recent()
        close = p.close_preview()
        p.page.get_by_role('button', name='تثبيت إقفال اليوم', exact=True).click()
        expect(p.page.get_by_text('تم حفظ إقفال اليوم', exact=True)).to_be_visible()
        report = C.q(f"select collected||' '||expenses||' '||customer_debts||' '||closed_for from public.day_close_profit_report where tenant_id='{s.id}'")
        eq(report, f"{truth['collected']:.2f} {truth['expenses']:.2f} {truth['debts']:.2f} {s.day}", 'saved report and database')

        def rows(word, oldest):
            return p.page.get_by_text(re.compile(rf'^{word} \d+$')).count() + p.page.get_by_text(oldest, exact=True).count(), p.page.get_by_text(oldest, exact=True).count()
        p.open(); p.section('العملاء'); customers = rows('عميل', OLD_CUSTOMER)
        p.tab('المخزون'); products = rows('صنف', OLD_PRODUCT)
        ever = []
        for name in ('المصروفات', 'المحصّل فعليًا'):
            p.section(name); p.page.get_by_role('button', name='الكل', exact=True).first.click()
            ever.append(p.figure(re.compile(r'(المصروفات|المحصّل) · كل الفترات')))
        t.notes['phone'] = {'home: collected, debts': home, 'last invoices': recent, 'day close: collected, expenses, debts': close,
                            'customers, oldest': customers, 'products, oldest': products, 'expenses and collected, all time': ever}
        want = {'home: collected, debts': (truth['collected'], truth['debts']), 'last invoices': truth['recent'],
                'day close: collected, expenses, debts': (truth['collected'], truth['expenses'], truth['debts']),
                'customers, oldest': (n, 1), 'products, oldest': (n, 1), 'expenses and collected, all time': [n, (n - 5) * 10 + 200]}
        eq({k: v for k, v in t.notes['phone'].items() if v != want[k]}, {}, f'phone against database {want}')


for rows in (999, 1000, 1001, 2500):
    size(rows)


@scenario('a small shop: one request for each list, and the newest invoices on the home screen')
def _(t):
    s = Shop(30); p = Phone(t, s).open()
    eq({x: sum(f'/{x}?' in u for u in p.asked) for x in LISTS}, dict.fromkeys(LISTS, 1), 'requests')
    p.shows(s.truth())


def during(name, list_, change):
    @scenario(name)
    def _(t):
        """The list that was being read shows the change. The other lists are reads of their own and may be of just
        before it; opened again, everything agrees."""
        s = Shop(1001); s.ask(f"select {s.sale(0, 5, True)}"); before, done = s.truth(), []   # a new debt of 50, on the first page
        p = Phone(t, s); p.on(list_, lambda: None if done else done.append(s.ask(change(s))))
        p.open(); eq(len(done), 1, 'changes during the read')
        after = s.truth(); assert after != before
        if list_ == 'orders':
            eq((p.figure('ديون العملاء'), p.recent()), (after['debts'], after['recent']), 'debts and last invoices after the change')
        else:
            eq(p.figure('المحصّل فعليًا'), after['collected'], 'collected after the change')
        p.open().shows(after)


NEWEST = "(select id from public.orders where tenant_id='{0.id}' order by created_at desc, id desc limit 1)"
during('a sale while the invoices are read', 'orders', lambda s: f"select {s.sale(10, 1)}")
during('a sale while the payments are read', 'payments', lambda s: f"select {s.sale(10, 1)}")
during('a debt on the first page is collected while the second is read', 'orders',
       lambda s: f"select public.collect_order_debt_idempotent(gen_random_uuid(),{NEWEST.format(s)},50,'cash')")
during('an invoice on the first page is deleted while the second is read', 'orders',
       lambda s: f"select public.delete_order_with_restore_stock({NEWEST.format(s)})")


@scenario('a later page of a money list fails: no figure from the part that was read, then a retry is whole')
def _(t):
    s = Shop(1001)
    for table, label in (('orders', 'ديون العملاء'), ('payments', 'المحصّل فعليًا'), ('expenses', None)):
        p = Phone(t, s); p.on(table, lambda: FAILED); p.open(); p.refused()
        if label:
            card = p.page.get_by_text(label, exact=True).locator('xpath=..')
            expect(card.get_by_text(UNAVAILABLE, exact=True)).to_be_visible(); eq(card.locator('.num').count(), 0, f'figures of {table}')
        p.page.get_by_role('button', name=re.compile('^إقفال اليوم')).filter(visible=True).first.click()
        expect(p.page.get_by_text('الملخص المالي غير متاح حتى تكتمل قراءة البيانات المطلوبة.', exact=True)).to_be_visible()
        eq(p.page.get_by_role('button', name='تثبيت إقفال اليوم', exact=True).count(), 0, 'close button')
        p.page.get_by_role('button', name='الرجوع', exact=True).click()
        p.page.unroute_all(behavior='wait')
        p.page.get_by_role('button', name='إعادة تحميل البيانات المالية', exact=True).click()
        expect(p.page.get_by_text(NOT_COMPLETE, exact=True)).to_have_count(0, timeout=30_000); p.done(); p.shows(s.truth())


@scenario('a later page of products or customers fails: said on the screen, not an empty list, then a retry is whole')
def _(t):
    s = Shop(1001)
    for table, name, go, row in (('products', 'المنتجات', lambda p: p.tab('المخزون'), 'صنف'), ('customers', 'العملاء', lambda p: p.section('العملاء'), 'عميل')):
        p = Phone(t, s); p.on(table, lambda: FAILED); p.open(); notice = p.page.get_by_role('alert').filter(has_text=f'تعذّر تحميل {name}')
        expect(notice).to_be_visible(); go(p); expect(notice).to_be_visible(); eq(p.page.get_by_text(re.compile(rf'^{row} \d+$')).count(), 0, 'rows of a part')
        p.page.unroute_all(behavior='wait'); p.page.get_by_role('button', name=f'إعادة تحميل {name}', exact=True).click()
        expect(p.page.get_by_text(re.compile(rf'^{row} \d+$'))).to_have_count(1000, timeout=20_000); expect(notice).to_have_count(0)


@scenario('invoices that change during every read are not shown as a figure')
def _(t):
    s = Shop(1001); p = Phone(t, s)
    p.on('orders', lambda: s.ask(f"select {s.sale(10, 1)}") and None, lambda url: 'limit=' in url)
    p.open(); p.refused(); eq(sum('/orders?' in u and 'limit=' in u for u in p.asked), 3, 'reads before giving up')


@scenario('an invoice with more lines than the limit: its whole cost is in the profit')
def _(t):
    s = Shop(1300)
    s.ask(f"""select public.create_sale_with_items_idempotent(gen_random_uuid(),null,'direct',null,1200,'cash',
      (select jsonb_agg(jsonb_build_object('productId',id,'qty',1)) from (select id from public.products where tenant_id='{s.id}' and price=1 limit 1200) x),null)""")
    eq(C.q(f"select max(c) from (select count(*) c from public.order_items where tenant_id='{s.id}' group by order_id) x"), '1200', 'lines in the database')
    p = Phone(t, s).open(); p.section('الربح التقديري')
    # Today: 20 cash sales with a cost of 6, and 1200 lines with a cost of a half.
    eq(p.figure('− تكلفة البضاعة المخصّصة للتقدير'), 20 * 6 + 600, 'cost of the goods')


def long_sale(shop, paid):
    """One invoice of today with 1200 lines, each sold for 1 with a cost of a half. Unpaid, it is a debt of the old customer."""
    return shop.ask(f"""select public.create_sale_with_items_idempotent(gen_random_uuid(),{'null' if paid else repr(shop.customer)},'direct',null,{paid},'cash',
      (select jsonb_agg(jsonb_build_object('productId',id,'qty',1)) from (select id from public.products where tenant_id='{shop.id}' and price=1 limit 1200) x),null)""") and C.q(
        f"select order_id from public.order_items where tenant_id='{shop.id}' group by order_id having count(*)=1200 order by max(created_at) desc limit 1")


def profit(p):
    """The expected profit of today on its page: sales, cost of the goods, gross profit. None where there is no figure."""
    p.section('الربح التقديري')
    return p.figure('المبيعات'), p.figure('تكلفة البضاعة المباعة'), p.figure('الربح الإجمالي')


def gone(t, when):
    s = Shop(1300); order, done = long_sale(s, 0), []   # today without the long invoice: 20 cash sales of 10 with a cost of 6
    p = Phone(t, s); p.on('order_items', lambda: None if done else done.append(s.ask(f"select public.delete_order_with_restore_stock('{order}')")), when)
    p.open(); eq((len(done), C.q(f"select count(*) from public.orders where id='{order}'")), (1, '0'), 'deleted during the read')
    eq(profit(p), (None, None, None), 'sales, cost and gross profit with an invoice that is gone')
    p.page.get_by_role('button', name='إعادة تحميل البيانات المالية', exact=True).first.click(); p.done()
    p.open(); eq(profit(p), (200, 120, 80), 'sales, cost and gross profit after a retry'); p.open().shows(s.truth())


@scenario('a long invoice is deleted before its lines are read: no profit from it, then a retry is whole')
def _(t):
    gone(t, lambda url: 'or=' not in url)


@scenario('a long invoice is deleted between two pages of its lines: no profit from it, then a retry is whole')
def _(t):
    gone(t, lambda url: 'or=' in url)


@scenario('two shops with a long invoice each: a deletion in one changes nothing in the other')
def _(t):
    a, b = Shop(1300), Shop(1300); mine, other, done = long_sale(a, 0), long_sale(b, 0), []
    p = Phone(t, a); p.on('order_items', lambda: None if done else done.append(b.ask(f"select public.delete_order_with_restore_stock('{other}')")), lambda url: True)
    p.open(); eq(len(done), 1, 'deletions in the other shop'); p.shows(a.truth()); p.open()
    eq(profit(p), (1400, 720, 680), 'the shop that kept its invoice'); eq(any(other in u for u in p.asked), False, 'the other invoice was asked for')
    q = Phone(t, b).open(); q.shows(b.truth()); q.open(); eq(profit(q), (200, 120, 80), 'the shop that deleted its own')
    for table, column in (('orders', 'id'), ('order_items', 'order_id')):
        eq(b.ask(f"select count(*) from public.{table} where {column}='{mine}'"), '0', f'{table} of the other shop')
    r = C.by(b.owner, f"select public.delete_order_with_restore_stock('{mine}')").result(); eq(r['ok'], False, 'deleting the invoice of the other shop')
    eq(C.q(f"select count(*) from public.order_items where order_id='{mine}'"), '1200', 'lines left')


def play(browser, name, page):
    t, r, t0 = Run(browser, page), {'name': name}, time.time()
    try:
        SCENARIOS[name](t); eq(t.errors, [], 'page errors'); r['passed'] = True
    except Exception as e:   # noqa: BLE001 - every failure is a result
        r.update(passed=False, lab_problem=not page_failed(e), error=re.sub(r'\x1b\[[0-9;]*m', '', str(e) or type(e).__name__)[:600])
    finally:
        if os.environ.get('READ_SHOTS') and t.phones:
            try:
                p = t.phones[0].page; p.goto(st_run.page_origin + '/') if r['passed'] and 'rows' in name else None; p.wait_for_timeout(1500)
                p.screenshot(path=f"{os.environ['READ_SHOTS']}/{re.sub('[^a-z0-9]+', '-', name)[:60]}.png", full_page=True)
            except Error:
                pass
        for c in t.contexts:
            for x in c.pages:
                x.unroute_all(behavior='ignoreErrors')
            c.close()
    return {**r, **t.notes, 'seconds': round(time.time() - t0, 1)}


def main():
    global C, st_run
    p = argparse.ArgumentParser(); p.add_argument('out')
    p.add_argument('--stack', required=True); p.add_argument('--bundle', required=True); p.add_argument('--broken'); p.add_argument('--only')
    a = p.parse_args(); out = Path(a.out).resolve(); out.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix='read-limit-')); st_run = st.Running(a, root); report = {}
    try:
        st_run.up()
        argv, sys.argv = sys.argv, ['contract.py']
        import contract as C
        sys.argv = argv
        pages = [(None, a.bundle, list(SCENARIOS))]
        if a.broken:
            plan = json.loads((Path(a.broken) / 'broken.json').read_text())
            pages += [(b, Path(a.broken) / b, names) for b, names in sorted(plan.items())]
        assert all(n in SCENARIOS for _, _, names in pages for n in names)
        jobs = [(b, folder, n) for b, folder, names in pages for n in names if not a.only or a.only in (f'broken {b}' if b else n)]

        def one(job):
            with sync_playwright() as pw:
                browser = pw.chromium.launch(args=['--disable-background-networking'])
                try:
                    return job[0], play(browser, job[2], job[1])
                finally:
                    browser.close()
        with ThreadPoolExecutor(4) as x:
            done = list(x.map(one, jobs))
        results = [r for b, r in done if b is None]
        broken = [{'broken': b, 'caught': page_caught([r for x, r in done if x == b]), 'results': [r for x, r in done if x == b]} for b in sorted({b for b, _ in done if b})]
        report = {'server': C.q('show server_version'), 'results': results, 'broken': broken,
                  'passed': sum(r['passed'] for r in results) + sum(b['caught'] for b in broken), 'total': len(results) + len(broken)}
    except Exception as e:   # noqa: BLE001
        report |= {'passed': 0, 'total': 1, 'error': (str(e) or type(e).__name__)[-1500:]}
    finally:
        st_run.stop(); shutil.rmtree(root, ignore_errors=True)
    (out / 'read-limit.json').write_text(json.dumps(report, ensure_ascii=False, indent=1) + '\n')
    for r in report.get('results', []):
        print('PASS' if r['passed'] else 'FAIL', r['seconds'], r['name'], r.get('error', ''), r.get('requests', ''))
    for r in report.get('broken', []):
        print('CAUGHT' if r['caught'] else 'MISSED', r['broken'], '' if r['caught'] else [x.get('error') for x in r['results']])
    print(f"read-limit: {report['passed']}/{report['total']} {report.get('error', '')}", flush=True)
    sys.exit(0 if report['total'] and report['passed'] == report['total'] else 1)


if __name__ == '__main__':
    main()
