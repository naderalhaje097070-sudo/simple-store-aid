#!/usr/bin/env python3
"""SERVER-DATE-01 contract for public.close_day_for_date(date, text). Synthetic data only.

Every case builds its own shops, so cases run side by side. Midnight is real server time:
the shop gets a time zone whose day ends a few seconds from now, and the test waits.
Needs an isolated local database holding every migration (lab.py builds one):
  CI_ISOLATED_SUPABASE=1 PGHOST=127.0.0.1 PGPORT=54322 PGUSER=postgres PGDATABASE=postgres
Optional, for the HTTP cases: API_URL and API_JWT_SECRET of the same local stack.
Calls that a role may not execute at all run last and alone (tag @denied), each beside its own open
connection: the Supabase image 17.6.1.106 crashes on such a call when the session signed in as
postgres (docs/stack-crash-diag-01/NOTES.md). Clients never do; PostgREST signs in as authenticator,
so these calls do too. --refuse-as postgres repeats the crash on that image. A crash is never a refusal.
The run is about a database that holds every migration, the fence of LEGACY-DAY-CLOSE-01 included: cases
tagged @open or @rollback do not run. --before-fence is for the time before that migration, --rolled-back for
the time after its rollback.sql; STAGES says which cases belong to which time. The caller says which one it is;
it is never read from the database.
usage: contract.py OUT.json [--cases '["name", "@legacy"]'] [--refuse-as authenticator|postgres] [--before-fence|--rolled-back]
OUT.json is always written, also when the server is lost. Exit 1 unless every case passed.
"""
import base64
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
import hashlib
import hmac
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid

E = os.environ
if (E.get('CI_ISOLATED_SUPABASE') != '1' or E.get('PGHOST') not in ('127.0.0.1', 'localhost') or E.get('PGPORT') != '54322'
        or E.get('PGUSER') != 'postgres' or E.get('PGDATABASE') != 'postgres'
        or any(E.get(k) for k in ('PGSERVICE', 'PGSERVICEFILE', 'PGHOSTADDR'))
        or (E.get('API_URL') and not re.fullmatch(r'http://(127\.0\.0\.1|localhost):\d+(/rest/v1)?', E['API_URL']))):
    sys.exit('CLOSE_DAY_FOR_DATE_BLOCKED: isolated loopback database only')

PSQL = ['psql', '-X', '-q', '-At', '-v', 'ON_ERROR_STOP=1', '-v', 'VERBOSITY=verbose']
# Hand-computed from shop(): see the rows there.
MONEY = {'sales': '440.35', 'collected': '150.10', 'expenses': '12.35', 'realized_profit': '95.05', 'customer_debts': '1199.00', 'unsettled_custody': '20.00'}
REPORT = {'realized_margin_before_expenses': '95.05', 'realized_net_profit': '82.70'}
CASES = []
REFUSE_AS = sys.argv[sys.argv.index('--refuse-as') + 1] if '--refuse-as' in sys.argv else 'authenticator'


def case(name, *tags):
    def add(f):
        CASES.append((name, tags, f)); return f
    return add


class Call:
    """One client request in its own connection."""
    def __init__(self, sql, stdin_open=False, login=E['PGUSER']):
        self.app = 'cdfd-' + uuid.uuid4().hex[:12]
        self.p = subprocess.Popen(PSQL, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env={**E, 'PGAPPNAME': self.app, 'PGUSER': login})
        self.p.stdin.write(sql + ("\nselect 'holding';\n" if stdin_open else '\n')); self.p.stdin.flush()
        if stdin_open:   # return only once its locks are really held
            self.until("state='idle in transaction' and query='select ''holding'';'", 'the holder did not get its locks')
        else:
            self.p.stdin.close(); self.p.stdin = None

    def send(self, sql):
        self.p.stdin.write(sql + '\n'); self.p.stdin.flush(); self.p.stdin.close(); self.p.stdin = None
        return self.result()

    def result(self):
        out, err = self.p.communicate(timeout=40)
        if not self.p.returncode:
            line = [x for x in out.splitlines() if x.strip()]
            return {'ok': True, 'value': line[-1] if line else ''}
        m = re.search(r'ERROR:\s+(\w{5}): (.*)', err); d = re.search(r'^DETAIL:\s+(\{.*\})$', err, re.M)
        if not m:
            raise AssertionError('no SQL error: ' + err[-300:])
        return {'ok': False, 'state': m[1], 'error': m[2], 'detail': json.loads(d[1]) if d else None}

    def until(self, state, problem):
        for _ in range(100):
            if q(f"select count(*) from pg_stat_activity where application_name='{self.app}' and {state}") == '1':
                return
            time.sleep(.05)
        raise AssertionError(problem)

    def waiting(self):
        self.until("wait_event_type='Lock'", 'the request did not wait for the lock')


def q(sql):
    r = Call(sql).result()
    assert r['ok'], r
    return r['value']


def claims(uid, role='authenticated'):
    c = json.dumps({'sub': uid, 'role': role or 'authenticated', 'aud': role or 'authenticated'})
    return (f"set local role {role};\n" if role else '') + f"select set_config('request.jwt.claims', '{c}', true), set_config('request.jwt.claim.sub', '{uid}', true);\n"


def by(uid, sql, role='authenticated', **kw):
    return Call('begin;\n' + claims(uid, role) + sql + (';' if kw.get('stdin_open') else ';\ncommit;'), **kw)


def rpc(day, note='n'):
    d = 'null' if day is None else f"'{day}'"
    return f"select public.close_day_for_date({d}::date, '{note}')"


LEGACY = "select public.close_day('n')"
OLD, DATED = 'public.close_day(text)', 'public.close_day_for_date(date,text)'
# A case with one of these tags runs at these times only; every other case runs at all of them.
STAGES = {'@open': {'before'},                     # the table can be written directly
          '@client': {'before', 'rolled back'},    # a signed-in user can call the old close
          '@fence': {'fenced'},                    # nobody but its owner can
          '@shut': {'fenced', 'rolled back'},      # nobody but its owner can write the table
          '@rollback': {'rolled back'}}
if '--before-fence' in sys.argv and '--rolled-back' in sys.argv:
    sys.exit('Give --before-fence or --rolled-back, not both.')
STAGE = 'before' if '--before-fence' in sys.argv else 'rolled back' if '--rolled-back' in sys.argv else 'fenced'
FENCED = STAGE == 'fenced'


def old(s, note='n', **kw):
    """The old close, for this person. Before the fence and after its rollback the owner of the store calls it as a
    client. Behind the fence only the owner of the database can, which is what close_day_for_date does."""
    return by(s.owner, f"select public.close_day('{note}')", None if FENCED else 'authenticated', **kw)


def closed(fn, *roles):
    """The catalogue closes fn to these roles, both in its list of grants and in the server's own answer.
    The question can find a right: each role is given one inside a transaction that never commits."""
    def ask(role, grant=''):
        v = q(f"""begin; {grant};
          select jsonb_build_object('acl', p.proacl::text, 'known', {role == 'PUBLIC'} or exists (select 1 from pg_roles where rolname = '{role}'), 'listed', exists (
              select 1 from aclexplode(coalesce(p.proacl, acldefault('f', p.proowner))) x left join pg_roles g on g.oid = x.grantee
              where x.privilege_type = 'EXECUTE' and coalesce(g.rolname, 'PUBLIC') = '{role}'),
            'may', (select has_function_privilege(r, p.oid, 'EXECUTE') from (select '{role.replace('PUBLIC', 'public')}' r) n where r = 'public' or exists (select 1 from pg_roles where rolname = r)))
          from pg_proc p where p.oid = to_regprocedure('{fn}'); rollback;""")
        assert v, f'{fn} does not exist'
        return json.loads(v)
    for role in roles:
        before = ask(role)
        if role == 'sandbox_exec' and not before['known']:   # a platform role; lab.py --only role creates it
            continue
        eq((before['listed'], before['may']), (False, False), f'rights of {role}'); given = ask(role, f'grant execute on function {fn} to {role}')
        eq((given['listed'], given['may']), (True, True), f'a right that was given to {role}'); eq(ask(role), before, 'rights afterwards')


def denied(uid, role, fn, sql, body):
    """The server refuses a role that may not execute fn, as SQL and, with an API, over HTTP. Only that refusal
    counts: not a lost server, not a missing function (42883, 404), not a refusal from inside the function."""
    closed(fn, role); name = fn.split('.')[1].split('(')[0]; want = ('42501', f'permission denied for function {name}')
    r = by(uid, sql, role, login=REFUSE_AS).result(); eq((r.get('state'), r.get('error')), want, role)
    if E.get('API_URL'):
        c, v = http(None if role == 'anon' else uid, body, name, role); eq((c, v.get('code'), v.get('message')), (401 if role == 'anon' else 403, *want), f'{role} over HTTP')


class Shop:
    pass


def person(label):
    uid = str(uuid.uuid4())
    q(f"insert into auth.users(instance_id,id,aud,role,email,encrypted_password,email_confirmed_at,raw_app_meta_data,raw_user_meta_data,created_at,updated_at)"
      f" values ('00000000-0000-0000-0000-000000000000','{uid}','authenticated','authenticated','{label}-{uid[:8]}@synthetic.invalid','',now(),'{{}}','{{}}',now(),now())")
    return uid


def ends_in(seconds):
    """A fixed-offset zone whose current day ends that many seconds from now."""
    west = int(q(f"select ((extract(epoch from clock_timestamp())::bigint % 86400) + {seconds}) % 86400"))
    return f'<LAB>+{west // 3600:02d}:{west // 60 % 60:02d}:{west % 60:02d}'


def shop(zone='Africa/Tripoli', data=True):
    s = Shop(); s.owner = person('owner'); s.staff = person('staff')
    r = by(s.owner, f"insert into public.tenants(name, owner_user_id) values ('Synthetic shop', '{s.owner}') returning id").result()
    assert r['ok'], r
    s.id = r['value']
    q(f"update public.tenants set timezone='{zone}' where id='{s.id}';"
      f" update public.profiles set tenant_id='{s.id}' where id='{s.staff}';"
      f" insert into public.user_roles(user_id, tenant_id, role) values ('{s.staff}','{s.id}','staff')")
    s.day = today(s)
    if data:
        q(f"""do $$ declare t uuid := '{s.id}'; m timestamptz := (((now() at time zone '{zone}')::date)::timestamp at time zone '{zone}'); y timestamptz := m - interval '1 microsecond';
          c uuid; k uuid; o uuid; begin
          insert into public.customers(tenant_id,name) values (t,'Synthetic customer') returning id into c;
          insert into public.couriers(tenant_id,name) values (t,'Synthetic courier') returning id into k;
          insert into public.orders(tenant_id,total,paid,status,delivery,created_at) values (t,100.10,100.10,'paid','direct',m) returning id into o;
          insert into public.order_items(tenant_id,order_id,name,qty,unit_price,unit_cost) values (t,o,'a',1,100.10,40.05);
          insert into public.payments(tenant_id,kind,method,amount,order_id,created_at) values (t,'sale','cash',100.10,o,m);
          insert into public.orders(tenant_id,customer_id,total,paid,status,delivery,created_at) values (t,c,200,50,'partial','direct',m) returning id into o;
          insert into public.order_items(tenant_id,order_id,name,qty,unit_price,unit_cost) values (t,o,'b',2,100,30);
          insert into public.payments(tenant_id,kind,method,amount,order_id,customer_id,created_at) values (t,'sale','cash',50,o,c,m);
          insert into public.orders(tenant_id,customer_id,total,paid,status,delivery,courier_id,courier_state,created_at) values (t,c,60.25,0,'debt','courier',k,'pending',m);
          insert into public.orders(tenant_id,customer_id,total,paid,status,delivery,courier_id,courier_state,collected_by_courier,created_at) values (t,c,80,0,'debt','courier',k,'delivered_partial',20,m);
          insert into public.expenses(tenant_id,type,amount,created_at) values (t,'today',12.35,m), (t,'yesterday',7,y);
          insert into public.orders(tenant_id,customer_id,total,paid,status,delivery,created_at) values (t,c,999,10,'partial','direct',y) returning id into o;
          insert into public.order_items(tenant_id,order_id,name,qty,unit_price,unit_cost) values (t,o,'c',1,999,900);
          insert into public.payments(tenant_id,kind,method,amount,order_id,customer_id,created_at) values (t,'sale','cash',10,o,c,y);
          end $$""")
    return s


def today(s, shift=0):
    return q(f"select (clock_timestamp() at time zone timezone)::date + {shift} from public.tenants where id='{s.id}'")


def closes(s):
    return json.loads(q(f"select coalesce(jsonb_agg(to_jsonb(d) order by closed_for),'[]') from (select id, closed_for::text, sales::text, collected::text, expenses::text, realized_profit::text, customer_debts::text, unsettled_custody::text, note, created_by from public.day_closes where tenant_id='{s.id}') d"))


def audits(s):
    return q(f"select count(*) from public.financial_audit_log where tenant_id='{s.id}' and entity_type='day_closes'")


def eq(a, b, what=''):
    assert a == b, f'{what}: {a!r} != {b!r}'


def same_money(got, want=MONEY):
    eq({k: Decimal(str(got[k])) for k in want}, {k: Decimal(v) for k, v in want.items()}, 'money')


def saved(r, day):
    assert r['ok'], r
    v = json.loads(r['value'], parse_float=str, parse_int=str); eq((v['success'], v['closed_for']), (True, day), 'result'); return v


def refused(r, error, state='P0001'):
    assert not r['ok'], f"saved instead of {error}: {r['value']}"
    eq((r['state'], r['error']), (state, error), 'refusal'); return r['detail']


def mismatch(r, expected, server):
    d = refused(r, 'expected_date_mismatch'); eq((d['expected_date'], d['server_date'], d['saved']), (expected, server, False), 'detail'); return d


def pass_midnight(s):
    for _ in range(400):
        if today(s) != s.day:
            return today(s)
        time.sleep(.05)
    raise AssertionError('midnight did not come')


@case('correct date saves one row; money, report and date agree')
def _():
    s = shop(); v = saved(by(s.owner, rpc(s.day, 'first')).result(), s.day); same_money(v); eq(v['timezone'], 'Africa/Tripoli', 'zone')
    [row] = closes(s); eq((row['closed_for'], row['note'], row['created_by']), (s.day, 'first', s.owner), 'row'); same_money(row)
    r = by(s.owner, "select jsonb_agg(to_jsonb(r)) from public.day_close_profit_report r").result()
    [rep] = json.loads(r['value'], parse_float=str, parse_int=str); eq(rep['closed_for'], s.day, 'report day'); same_money(rep, {**MONEY, **REPORT}); eq(audits(s), '1', 'audit rows')


@case('same numbers as the old contract on the same shop')
def _():
    s = shop(); was = old(s).result(); before = closes(s); new = by(s.owner, rpc(s.day)).result()
    n = json.loads(new['value'], parse_float=str); eq({k: v for k, v in n.items() if k not in ('closed_for', 'timezone')}, json.loads(was['value'], parse_float=str), 'result'); eq(closes(s), before, 'row')


@case('past, future and infinite dates are refused')
def _():
    s = shop()
    for bad in (today(s, -1), today(s, 1), today(s, -365), 'infinity', '-infinity'):
        mismatch(by(s.owner, rpc(bad)).result(), bad, s.day)
    eq((closes(s), audits(s)), ([], '0'), 'writes'); saved(by(s.owner, rpc(s.day, 'kept')).result(), s.day); kept = closes(s)
    for bad in (today(s, -1), today(s, 1)):
        mismatch(by(s.owner, rpc(bad, 'must not appear')).result(), bad, s.day)
    eq(closes(s), kept, 'saved row')


@case('NULL and missing dates are refused')
def _():
    s = shop(); refused(by(s.owner, rpc(None)).result(), 'expected_date_required')
    r = by(s.owner, "select public.close_day_for_date(p_note => 'x')").result(); eq(r.get('state'), '42883', 'missing argument'); eq(closes(s), [], 'writes')


@case('note is optional')
def _():
    s = shop(); saved(by(s.owner, f"select public.close_day_for_date(p_expected_date => '{s.day}')").result(), s.day); eq(closes(s)[0]['note'], None, 'note')


@case('repeating the same day keeps one row and follows new sales')
def _():
    s = shop(); a = saved(by(s.owner, rpc(s.day)).result(), s.day); first = closes(s); b = saved(by(s.owner, rpc(s.day)).result(), s.day)
    eq((b, closes(s), audits(s)), (a, first, '1'), 'repeat')
    q(f"insert into public.expenses(tenant_id,type,amount) values ('{s.id}','later',1.15)")
    v = saved(by(s.owner, rpc(s.day)).result(), s.day); same_money(v, {**MONEY, 'expenses': '13.50'}); [row] = closes(s); same_money(row, {**MONEY, 'expenses': '13.50'}); eq(row['id'], first[0]['id'], 'row id')


@case('two devices at once: both told the same day, one row')
def _():
    s = shop(); h = Call(f"begin; select 1 from public.tenants where id='{s.id}' for update;", True)
    a, b = by(s.owner, rpc(s.day, 'device a')), by(s.owner, rpc(s.day, 'device b')); a.waiting(); b.waiting(); h.send('commit;')
    eq(saved(a.result(), s.day), saved(b.result(), s.day), 'answers'); [row] = closes(s); same_money(row); assert row['note'] in ('device a', 'device b'); eq(audits(s), '1', 'audit rows')


@case('old and new contract at once on one day: one row')
def _():
    s = shop(); h = old(s, stdin_open=True); b = by(s.owner, rpc(s.day, 'new')); b.waiting(); assert h.send('commit;')['ok']
    saved(b.result(), s.day); [row] = closes(s); same_money(row); eq(row['note'], 'new', 'note')


@case('lock wait across midnight: old date is refused')
def _():
    s = shop(ends_in(6)); h = Call(f"begin; select 1 from public.tenants where id='{s.id}' for update;", True)
    c = by(s.owner, rpc(s.day)); c.waiting(); eq(today(s), s.day, 'setup too slow'); new = pass_midnight(s); assert h.send('commit;')['ok']
    eq(mismatch(c.result(), s.day, new)['transaction_date'], s.day, 'request started'); eq((closes(s), audits(s)), ([], '0'), 'writes')


@case('lock wait across midnight: new date is refused, then a new request saves it')
def _():
    s = shop(ends_in(6)); h = Call(f"begin; select 1 from public.tenants where id='{s.id}' for update;", True); new = today(s, 1)
    c = by(s.owner, rpc(new)); c.waiting(); eq(today(s), s.day, 'setup too slow'); pass_midnight(s); assert h.send('commit;')['ok']
    eq(mismatch(c.result(), new, new)['transaction_date'], s.day, 'request started'); eq(closes(s), [], 'writes')
    v = saved(by(s.owner, rpc(new)).result(), new); eq((Decimal(v['sales']), Decimal(v['collected'])), (0, 0), 'new day'); eq([r['closed_for'] for r in closes(s)], [new], 'rows')


@case('legacy close held across midnight: nothing is written')
def _():
    for end in ('rollback;', 'commit;'):
        s = shop(ends_in(6)); h = old(s, 'holder', stdin_open=True)
        c = by(s.owner, rpc(s.day, 'late')); c.waiting(); eq(today(s), s.day, 'setup too slow'); new = pass_midnight(s); assert h.send(end)['ok']
        mismatch(c.result(), s.day, new); eq([(r['closed_for'], r['note']) for r in closes(s)], [(s.day, 'holder')] if end == 'commit;' else [], 'rows after ' + end)


@case('late request: the day reviewed before midnight is refused after it')
def _():
    s = shop(ends_in(4)); new = pass_midnight(s); mismatch(by(s.owner, rpc(s.day)).result(), s.day, new); eq(closes(s), [], 'writes')


@case('time zone change during the request cannot move the day')
def _():
    s = shop('Pacific/Kiritimati'); h = Call(f"begin; update public.tenants set timezone='Pacific/Pago_Pago' where id='{s.id}';", True)
    c = by(s.owner, rpc(s.day)); c.waiting(); assert h.send('commit;')['ok']; eq(mismatch(c.result(), s.day, today(s))['timezone'], 'Pacific/Pago_Pago', 'zone'); eq(closes(s), [], 'writes')


@case('store time zone decides, not the device or session time zone')
def _():
    a, b = shop('Pacific/Kiritimati'), shop('Pacific/Pago_Pago'); assert a.day != b.day
    for s, other in ((a, b), (b, a)):
        for session in ('Pacific/Kiritimati', 'Pacific/Pago_Pago'):
            z = f"set local timezone='{session}'; set local datestyle='SQL, DMY';\n"
            mismatch(by(s.owner, z + rpc(other.day)).result(), other.day, s.day); same_money(saved(by(s.owner, z + rpc(s.day)).result(), s.day))
        eq([r['closed_for'] for r in closes(s)], [s.day], 'rows')


@case('unauthorised callers are refused and write nothing')
def _():
    s = shop(); other = person('no-shop'); call = rpc(s.day)
    refused(by(s.staff, call).result(), 'forbidden_role'); refused(by(other, call).result(), 'forbidden_tenant')
    q(f"update auth.users set banned_until=now()+interval '1 day' where id='{s.owner}'"); refused(by(s.owner, call).result(), 'account_inactive', '42501')
    q(f"update auth.users set banned_until=null, deleted_at=now() where id='{s.owner}'"); refused(by(s.owner, call).result(), 'account_inactive', '42501'); eq((closes(s), audits(s)), ([], '0'), 'writes')


@case('roles without the right to execute are refused by the server and write nothing', '@denied')
def _():
    s = shop()
    for role in ('anon', 'service_role'):
        denied(s.owner, role, DATED, rpc(s.day), {'p_expected_date': s.day, 'p_note': 'n'})
    eq((closes(s), audits(s)), ([], '0'), 'writes')


@case('owner role removed while waiting for the lock is refused')
def _():
    s = shop(); h = Call(f"begin; select 1 from public.tenants where id='{s.id}' for update; delete from public.user_roles where user_id='{s.owner}';", True)
    c = by(s.owner, call := rpc(s.day)); c.waiting(); assert h.send('commit;')['ok']; refused(c.result(), 'forbidden_role'); refused(by(s.owner, call).result(), 'forbidden_role'); eq(closes(s), [], 'writes')


@case('stores are isolated from each other')
def _():
    a, b = shop(), shop(data=False); saved(by(a.owner, rpc(a.day)).result(), a.day); kept = closes(a); v = saved(by(b.owner, rpc(b.day)).result(), b.day)
    eq({Decimal(v[k]) for k in MONEY}, {Decimal(0)}, 'other store money'); eq(closes(a), kept, 'first store'); eq(by(b.owner, "select string_agg(tenant_id::text, ',') from public.day_close_profit_report").result()['value'], b.id, 'visible rows')


@case('execute is granted to authenticated only')
def _():
    r = json.loads(q("select jsonb_build_object('roles', (select jsonb_agg(distinct coalesce(g.rolname,'PUBLIC')) from aclexplode(p.proacl) x left join pg_roles g on g.oid=x.grantee where x.privilege_type='EXECUTE'),"
                     " 'definer', prosecdef, 'config', proconfig, 'owner', proowner::regrole::text) from pg_proc p where oid='public.close_day_for_date(date,text)'::regprocedure"))
    eq((sorted(r['roles']), r['definer'], r['config'], r['owner']), (['authenticated', 'postgres'], True, ['search_path=pg_catalog, pg_temp'], 'postgres'), 'function')
    closed(DATED, 'PUBLIC', 'anon', 'service_role', 'sandbox_exec')


@case('sales are not blocked while a close is open')
def _():
    s = shop(); h = by(s.owner, rpc(s.day), stdin_open=True)
    r = Call(f"set lock_timeout='1s'; insert into public.orders(tenant_id,total,paid,status,delivery) values ('{s.id}',5,5,'paid','direct') returning id").result(); assert r['ok'], r; assert h.send('commit;')['ok']; same_money(closes(s)[0])


@case('old contract: same signature, result, access and day', '@legacy', '@client')
def _():
    eq(q("select pg_get_function_identity_arguments(oid)||' '||pg_get_function_result(oid) from pg_proc where oid='public.close_day(text)'::regprocedure"), 'p_note text jsonb', 'signature')
    s = shop(); r = by(s.owner, LEGACY).result(); v = json.loads(r['value'], parse_float=str, parse_int=str); eq(sorted(v), sorted(['success', *MONEY]), 'keys'); same_money(v)
    [row] = closes(s); eq(row['closed_for'], s.day, 'day'); same_money(row); refused(by(s.staff, LEGACY).result(), 'forbidden_role')


@case('old contract: anonymous callers are refused by the server', '@legacy', '@denied')
def _():
    s = shop(); denied(s.owner, 'anon', OLD, LEGACY, {'p_note': 'n'}); eq((closes(s), audits(s)), ([], '0'), 'writes')


# Withdrawn from clients in the C6 release; the page uses the keyed functions. See tests/release/test_upgrade_seed.py.
WITHDRAWN = ('create_sale_with_items', 'create_sale_with_items_v2', '_create_sale_with_items_core', 'collect_order_debt')


@case('old sale and collection functions: closed to every client role', '@legacy')
def _():
    names = ','.join(f"'{n}'" for n in WITHDRAWN)
    eq(q(f"select count(distinct proname) from pg_proc where pronamespace = 'public'::regnamespace and proname in ({names})"), str(len(WITHDRAWN)), 'functions present')
    open_ = ("select count(*) from pg_proc p, unnest(array['anon','authenticated']) r"
             f" where p.pronamespace = 'public'::regnamespace and p.proname in ({names}) and has_function_privilege(r, p.oid, 'EXECUTE')")
    eq(q(open_), '0', 'rights of clients')
    # The question can find a right: given and taken back inside one transaction that never commits.
    given = 'grant execute on function public.collect_order_debt(uuid, numeric, payment_method) to authenticated'
    eq(q(f'begin; {given}; {open_}; rollback;'), '1', 'a right that was given'); eq(q(open_), '0', 'rights afterwards')


@case('old sale and collection functions: a signed-in owner is refused by the server and nothing is written', '@legacy', '@denied')
def _():
    s = shop(); money = f"select (select count(*) from public.orders where tenant_id='{s.id}')||' '||(select count(*)||' '||sum(amount) from public.payments where tenant_id='{s.id}')"
    before = q(money); order = q(f"select id from public.orders where tenant_id='{s.id}' and total=200")
    denied(s.owner, 'authenticated', 'public.create_sale_with_items(uuid,delivery_kind,uuid,numeric,payment_method,jsonb)',
           "select public.create_sale_with_items(null::uuid, 'direct'::delivery_kind, null::uuid, 1, 'cash'::payment_method, '[]'::jsonb)",
           {'p_customer_id': None, 'p_delivery': 'direct', 'p_courier_id': None, 'p_paid': 1, 'p_method': 'cash', 'p_items': []})
    denied(s.owner, 'authenticated', 'public.collect_order_debt(uuid,numeric,payment_method)',
           f"select public.collect_order_debt('{order}'::uuid, 1, 'cash'::payment_method)", {'p_order_id': order, 'p_amount': 1, 'p_method': 'cash'})
    eq(q(money), before, 'orders and payments')


@case('KNOWN EXPOSURE, not fixed: old contract after midnight saves the unreviewed day', '@legacy', '@client')
def _():
    s = shop(ends_in(4)); new = pass_midnight(s); r = by(s.owner, LEGACY).result(); assert r['ok']; [row] = closes(s); eq((row['closed_for'], Decimal(row['sales'])), (new, 0), 'row')


@case('KNOWN EXPOSURE, not fixed: an owner can write any day straight into the table', '@legacy', '@open')
def _():
    s = shop(); r = by(s.owner, f"insert into public.day_closes(tenant_id, closed_for, sales) values ('{s.id}', '2020-01-01', 1) returning closed_for").result(); eq(r.get('value'), '2020-01-01', 'direct insert')


def http(uid, body, fn='close_day_for_date', role='authenticated', method='POST', path=None, prefer=None):
    b = lambda x: base64.urlsafe_b64encode(x).decode().rstrip('='); h = {'Content-Type': 'application/json', **({'Prefer': prefer} if prefer else {})}
    if uid:
        m = b(b'{"alg":"HS256","typ":"JWT"}') + '.' + b(json.dumps({'sub': uid, 'role': role, 'aud': role, 'exp': int(time.time()) + 600}).encode())
        h['Authorization'] = 'Bearer ' + m + '.' + b(hmac.new(E['API_JWT_SECRET'].encode(), m.encode(), hashlib.sha256).digest())
    try:
        with urllib.request.urlopen(urllib.request.Request(E['API_URL'] + (path or '/rpc/' + fn), None if body is None else json.dumps(body).encode(), h, method=method), timeout=20) as r:
            return r.status, json.loads(r.read() or b'null')
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b'{}')


@case('HTTP: save, refusals and two parallel requests', '@http')
def _():
    s = shop(); arg = {'p_expected_date': s.day, 'p_note': 'http'}; bad = today(s, -1)
    c, v = http(s.owner, {**arg, 'p_expected_date': bad}); eq((c, v['code'], v['message'], json.loads(v['details'])['server_date']), (400, 'P0001', 'expected_date_mismatch', s.day), 'mismatch')
    c, v = http(s.owner, {**arg, 'p_expected_date': None}); eq((c, v['message']), (400, 'expected_date_required'), 'null'); c, v = http(s.owner, {**arg, 'p_expected_date': '2026-02-30'}); eq((c, v['code']), (400, '22008'), 'impossible date')
    c, v = http(s.staff, arg); eq((c, v['message']), (400, 'forbidden_role'), 'staff'); eq(closes(s), [], 'writes')
    with ThreadPoolExecutor(2) as x:
        got = list(x.map(lambda _: http(s.owner, arg), range(2)))
    eq([(c, v['closed_for']) for c, v in got], [(200, s.day)] * 2, 'parallel'); [row] = closes(s); same_money(row)
    if not FENCED:
        c, v = http(s.owner, {'p_note': 'old'}, 'close_day'); eq((c, v['success']), (200, True), 'old contract')


@case('HTTP: an anonymous caller is refused and writes nothing', '@http', '@denied')
def _():
    s = shop(); c, v = http(None, {'p_expected_date': s.day, 'p_note': 'http'}); eq((c, v['code']), (401, '42501'), 'anonymous'); eq(closes(s), [], 'writes')


CLIENTS = ('PUBLIC', 'anon', 'authenticated', 'service_role', 'sandbox_exec')
# Every role that is neither a superuser, nor the owner of the database objects, nor one of PostgreSQL's own.
WRITERS = """select coalesce(jsonb_agg(r.rolname || ' ' || w.what order by r.rolname, w.what), '[]') from pg_roles r
  cross join (values ('INSERT'), ('UPDATE'), ('DELETE'), ('TRUNCATE')) w(what)
  where not r.rolsuper and r.rolname <> 'postgres' and r.rolname !~ '^pg_' and (has_table_privilege(r.oid, 'public.day_closes', w.what)
    or (w.what in ('INSERT', 'UPDATE') and has_any_column_privilege(r.oid, 'public.day_closes', w.what)))"""
ALL_CLOSES = "select count(*)||' '||md5(coalesce(string_agg(d::text, E'\\n' order by d.id), ''))||' '||(select count(*) from public.financial_audit_log where entity_type='day_closes') from public.day_closes d"


@case('fence: the old close keeps its signature and its numbers, and only its owner may run it', '@fence')
def _():
    eq(q("select pg_get_function_identity_arguments(oid)||' '||pg_get_function_result(oid)||' '||prosecdef||' '||proowner::regrole||' '||proacl::text from pg_proc"
         " where pronamespace = 'public'::regnamespace and proname = 'close_day'"), 'p_note text jsonb true postgres {postgres=X/postgres}', 'signature, owner and rights')
    closed(OLD, *CLIENTS)
    s = shop(); v = json.loads(old(s).result()['value'], parse_float=str, parse_int=str); eq(sorted(v), sorted(['success', *MONEY]), 'keys'); same_money(v); [row] = closes(s); eq(row['closed_for'], s.day, 'day'); same_money(row)


@case('fence: no role but the owner may write day closes, and only one function does', '@shut')
def _():
    eq(json.loads(q(WRITERS)), [], 'roles that may write')
    for grant, found in (('insert', ['authenticated INSERT']), ('update (note)', ['authenticated UPDATE'])):   # the question can find a right
        eq(json.loads(q(f'begin; grant {grant} on public.day_closes to authenticated; {WRITERS}; rollback;')), found, 'a right that was given')
    eq(q("select string_agg(polname||' '||polpermissive||' '||polcmd::text, ', ' order by polname) from pg_policy where polrelid='public.day_closes'::regclass"),
       'monjez_live_actor false *, tenant members read day_closes true r', 'policies')
    eq(q("select relrowsecurity from pg_class where oid='public.day_closes'::regclass"), 't', 'row security')
    writes = r"(insert\s+into|update|delete\s+from|merge\s+into|truncate(\s+table)?)\s+(only\s+)?(public\.)?\"?day_closes"
    found = "select string_agg(proname, ',' order by proname) from pg_proc where pronamespace in ('public'::regnamespace, 'monjez_private'::regnamespace) and prosrc ~* "
    eq((q(found + f"'{writes}'"), q(found + r"'\mclose_day\s*\('")), ('close_day', 'close_day_for_date'), 'functions that write, and that call the writer')


@case('fence: everyone is refused the old close by the server and nothing is written', '@fence', '@denied')
def _():
    s = shop(); before = q(ALL_CLOSES)
    for uid, role in ((s.owner, 'anon'), (s.owner, 'authenticated'), (s.staff, 'authenticated'), (s.owner, 'service_role')):
        denied(uid, role, OLD, LEGACY, {'p_note': 'n'})
    eq(q(ALL_CLOSES), before, 'day closes and audit'); saved(by(s.owner, rpc(s.day)).result(), s.day)


@case('fence: everyone is refused a direct write to day closes by the server and no row changes', '@shut', '@denied')
def _():
    a, b = shop(), shop(data=False); want = ('42501', 'permission denied for table day_closes')
    for s in (a, b):
        saved(by(s.owner, rpc(s.day, 'kept')).result(), s.day)
    before = q(ALL_CLOSES); open_ = []

    def ask(who, role, sql, method, path, body, prefer=None):
        r = by(who, sql, role, login=REFUSE_AS).result(); got = [(r.get('state'), r.get('error')) == want]
        if E.get('API_URL'):
            c, v = http(None if role == 'anon' else who, body, role=role, method=method, path='/day_closes' + path, prefer=prefer)
            v = v if isinstance(v, dict) else {}; got.append((c, v.get('code'), v.get('message')) == (401 if role == 'anon' else 403, *want))
        if not all(got):
            open_.append(f"{role} {'employee' if who == a.staff else 'owner'} {method} {path or 'new day'}")
    for who, role in ((a.owner, 'anon'), (a.owner, 'authenticated'), (a.staff, 'authenticated'), (a.owner, 'service_role')):
        for s in (a, b):
            mine = f"where tenant_id='{s.id}'"; row = {'tenant_id': s.id, 'closed_for': '2020-01-01', 'sales': 1}
            ask(who, role, f"insert into public.day_closes(tenant_id, closed_for, sales) values ('{s.id}', '2020-01-01', 1)", 'POST', '', row)
            ask(who, role, f"insert into public.day_closes(tenant_id, closed_for, sales) values ('{s.id}', '{s.day}', 1) on conflict (tenant_id, closed_for) do update set sales = 1",
                'POST', '?on_conflict=tenant_id,closed_for', {**row, 'closed_for': s.day}, 'resolution=merge-duplicates')
            ask(who, role, f"update public.day_closes set note = 'changed' {mine}", 'PATCH', f'?tenant_id=eq.{s.id}', {'note': 'changed'})
            ask(who, role, f'delete from public.day_closes {mine}', 'DELETE', f'?tenant_id=eq.{s.id}', None)
        r = by(who, 'truncate public.day_closes', role, login=REFUSE_AS).result()
        if (r.get('state'), r.get('error')) != want:
            open_.append(f'{role} TRUNCATE')
    eq((sorted(set(open_)), q(ALL_CLOSES)), ([], before), 'writes that were not refused, day closes and audit')


@case('fence: the owner and the employee read the closes of their own store and no other', '@shut', '@denied')
def _():
    a, b = shop(), shop(data=False)
    for s in (a, b):
        saved(by(s.owner, rpc(s.day, 'mine')).result(), s.day)
    count = "select count(*)||' '||count(*) filter (where tenant_id='{}') from public.day_closes"
    for who, own, other in ((a.owner, a, b), (a.staff, a, b), (b.owner, b, a), (b.staff, b, a)):
        eq([by(who, count.format(s.id)).result().get('value') for s in (own, other)], ['1 1', '1 0'], 'rows read')
        if E.get('API_URL'):
            got = [http(who, None, method='GET', path=f'/day_closes?select=tenant_id,note{f}') for f in ('', f'&tenant_id=eq.{other.id}')]
            eq(got, [(200, [{'tenant_id': own.id, 'note': 'mine'}]), (200, [])], 'rows read over HTTP')
    r = by(a.owner, 'select count(*) from public.day_closes', 'anon', login=REFUSE_AS).result(); eq((r.get('state'), r.get('error')), ('42501', 'permission denied for table day_closes'), 'anon')
    if E.get('API_URL'):
        c, v = http(None, None, method='GET', path='/day_closes?select=id'); eq((c, v['code']), (401, '42501'), 'anonymous over HTTP')


@case('rollback: signed-in users get the old close back and no other role does', '@rollback')
def _():
    eq(q("select array(select unnest(proacl)::text order by 1)::text from pg_proc where oid = 'public.close_day(text)'::regprocedure"), '{authenticated=X/postgres,postgres=X/postgres}', 'rights')
    closed(OLD, *(r for r in CLIENTS if r != 'authenticated'))


@case('rollback: service_role is refused the old close by the server and nothing is written', '@rollback', '@denied')
def _():
    s = shop(); before = q(ALL_CLOSES); denied(s.owner, 'service_role', OLD, LEGACY, {'p_note': 'n'}); eq(q(ALL_CLOSES), before, 'day closes and audit')


@case('HTTP: before the migration the dated close does not exist: 404 and nothing saved', '@http', '@absent')
def _():
    s = shop(); c, v = http(s.owner, {'p_expected_date': s.day, 'p_note': 'http'}); eq((c, v['code']), (404, 'PGRST202'), 'missing function'); eq((closes(s), audits(s)), ([], '0'), 'writes')


def server():
    """Version and start times, asked until the server answers; None if it does not within half a minute.
    A crash of one server process ends every connection and restarts the checkpointer, but not the postmaster:
    pg_postmaster_start_time() alone would call a crash a quiet run."""
    for _ in range(60):
        try:
            return json.loads(q("select jsonb_build_object('version', current_setting('server_version'), 'postmaster_start', pg_postmaster_start_time(),"
                                " 'checkpointer_start', (select backend_start from pg_stat_activity where backend_type = 'checkpointer'))"))
        except (AssertionError, OSError, subprocess.TimeoutExpired):
            time.sleep(.5)
    return None


def main():
    pick = json.loads(sys.argv[sys.argv.index('--cases') + 1]) if '--cases' in sys.argv else None
    chosen = [(n, t, f) for n, t, f in CASES if (set(t) & set(pick) or n in pick if pick else '@absent' not in t) and all(STAGE in STAGES[x] for x in t if x in STAGES)]
    skipped = [n for n, t, _ in chosen if '@http' in t and not E.get('API_URL')]

    def run(c):
        t0 = time.time()
        try:
            c[2](); return {'name': c[0], 'passed': True, 'seconds': round(time.time() - t0, 1)}
        except Exception as e:
            return {'name': c[0], 'passed': False, 'error': (str(e) or type(e).__name__)[:500]}

    def alone(c):
        """One refused call beside its own witness, so that a crash is charged to the call that caused it."""
        before, alive, r = server(), False, {'name': c[0], 'passed': False}
        if not before:
            return {**r, 'error': 'not run: the server did not answer'}
        try:
            witness = Call('begin;', True); r = run(c)
            if not r['passed']:
                time.sleep(1)   # until the server has noticed a lost process
            alive = witness.send('commit;')['ok']
        except (AssertionError, OSError, subprocess.TimeoutExpired):
            pass
        after = server(); r['server'] = {'before': before, 'after': after, 'witness_alive': alive}
        if not alive or after != before:
            r |= {'passed': False, 'error': ('SERVER_CRASH during a refused call. ' + r.get('error', ''))[:500]}
        return r
    start = server()   # first, so that a crash cannot take the version or the report with it
    todo = [c for c in chosen if c[0] not in skipped]
    with ThreadPoolExecutor(6) as x:
        results = list(x.map(run, [c for c in todo if '@denied' not in c[1]] if start else []))
    results += [alone(c) for c in todo if '@denied' in c[1]] if start else [{'name': c[0], 'passed': False, 'error': 'not run: the server did not answer'} for c in todo]
    rep = {'server': start and start['version'], 'server_survived': bool(start) and server() == start, 'results': results, 'passed': sum(r['passed'] for r in results), 'total': len(results), 'skipped': skipped}
    with open(sys.argv[1], 'w') as f:
        json.dump(rep, f, ensure_ascii=False, indent=1); f.write('\n')
    print(json.dumps(rep, ensure_ascii=False, indent=1))
    sys.exit(0 if results and rep['passed'] == rep['total'] and rep['server_survived'] else 1)


if __name__ == '__main__':
    main()
