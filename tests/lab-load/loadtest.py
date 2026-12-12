#!/usr/bin/env python3
"""LAB-LOAD-01: concurrent multi-tenant load against a DISPOSABLE local or lab database. Never production.

It seeds N synthetic tenants, each with an owner, products, customers and a courier. Then W worker
threads run, for DURATION seconds, a mix of the operations the published frontend calls, each
as the tenant owner (role authenticated plus request.jwt claims, as PostgREST does), one transaction
per call:
  sale_paid     create_sale_with_items_idempotent, direct sale, fully paid
  sale_debt     create_sale_with_items_idempotent on credit, then collect_order_debt_idempotent in full
  courier       courier sale (pending), then update_courier_order_state delivered_full, then settle_courier_orders
  hot_sale      paid sale of one shared "hot" product in tenant 0, which stresses the stock row lock
  replay        re-sends an earlier sale's idempotency key; it must return the same order and create nothing
Reports p50/p95/p99 latency per operation, errors by SQLSTATE (deadlock 40P01, lock_not_available
55P03, serialization 40001, query_canceled 57014) and STALE_REQUEST occurrences. Then it checks invariants:
stock conservation per product, the order count against successful sales, and replays that created
no rows.
usage: loadtest.py --dsn DSN [--tenants 20] [--workers 16] [--duration 60] [--label before] --out report.json
"""
import argparse
import json
import random
import statistics
import threading
import time
import uuid

try:
    import psycopg
except ImportError:  # only the database phases need it; acceptance and run_worker are testable without it
    psycopg = None

from acceptance import acceptance

NS = uuid.UUID('7a1b0c55-10ad-4e57-9a1f-000000000000')
INITIAL_STOCK = 1_000_000


def claims(uid):
    return json.dumps({'sub': uid, 'role': 'authenticated', 'aud': 'authenticated'})


def as_owner(cur, uid):
    cur.execute("set local role authenticated")
    cur.execute("select set_config('request.jwt.claims', %s, true), set_config('request.jwt.claim.sub', %s, true)",
                (claims(uid), uid))


def items(pairs):
    return json.dumps([{'productId': p, 'qty': q} for p, q in pairs])


def seed(dsn, n):
    tenants = []
    with psycopg.connect(dsn, autocommit=False) as conn:
        for i in range(n):
            uid = str(uuid.uuid5(NS, f'owner{i}'))
            with conn.cursor() as cur:
                cur.execute("insert into auth.users(instance_id,id,aud,role,email,encrypted_password,email_confirmed_at,"
                            "raw_app_meta_data,raw_user_meta_data,created_at,updated_at) values "
                            "('00000000-0000-0000-0000-000000000000',%s,'authenticated','authenticated',%s,'',now(),'{}','{}',now(),now())",
                            (uid, f'load{i}@lab.invalid'))
                as_owner(cur, uid)
                cur.execute("insert into public.tenants(name, owner_user_id) values (%s, %s) returning id", (f'Load shop {i}', uid))
                tid = str(cur.fetchone()[0])
                prods = []
                for j in range(5):
                    price = 10 + 5 * j
                    cur.execute("insert into public.products(tenant_id,name,price,cost,stock,is_discount) values (%s,%s,%s,%s,%s,false) returning id",
                                (tid, f'P{j}', price, price // 2, INITIAL_STOCK))
                    prods.append((str(cur.fetchone()[0]), price))
                custs = []
                for j in range(3):
                    cur.execute("insert into public.customers(tenant_id,name,phone) values (%s,%s,null) returning id", (tid, f'C{j}'))
                    custs.append(str(cur.fetchone()[0]))
                cur.execute("insert into public.couriers(tenant_id,name,phone) values (%s,'K',null) returning id", (tid,))
                courier = str(cur.fetchone()[0])
            conn.commit()
            tenants.append({'uid': uid, 'tenant': tid, 'products': prods, 'customers': custs, 'courier': courier})
    return tenants


class Stats:
    def __init__(self):
        self.lock = threading.Lock()
        self.lat = {}
        self.errors = {}
        self.stale = 0
        self.sales_ok = 0
        self.replays = []          # (key, original order id, order id returned by the replay)
        self.keys = []             # (tenant index, key, order id, exact sale args) of successful sales
        self.conflicts_refused = 0
        self.sales_without_order_id = 0
        self.worker_failures = []  # exceptions that escaped a worker (e.g. it could not connect)
        self.conflicts_accepted = 0

    def ok(self, op, ms):
        with self.lock:
            self.lat.setdefault(op, []).append(ms)

    def err(self, op, e):
        state = getattr(getattr(e, 'diag', None), 'sqlstate', None) or type(e).__name__
        msg = str(e).splitlines()[0][:80]
        with self.lock:
            self.errors.setdefault(f'{op}|{state}|{msg}', 0)
            self.errors[f'{op}|{state}|{msg}'] += 1
            if 'STALE_REQUEST' in msg:
                self.stale += 1


def rpc(conn, uid, sql, args):
    with conn.cursor() as cur:
        as_owner(cur, uid)
        cur.execute(sql, args)
        row = cur.fetchone()
    conn.commit()
    return row[0] if row else None


SALE = ("select to_jsonb(public.create_sale_with_items_idempotent(p_idempotency_key => %s, p_customer_id => %s,"
        " p_delivery => %s::public.delivery_kind, p_courier_id => %s, p_paid => %s, p_method => 'cash'::public.payment_method,"
        " p_items => %s::jsonb, p_courier_state => %s::public.courier_state))")


def order_id(res):
    if isinstance(res, dict):
        return res.get('order_id') or res.get('id') or (res.get('result') or {}).get('order_id')
    return None


def run_worker(dsn, tenants, stats, stop_at, seed_value):
    try:
        worker(dsn, tenants, stats, stop_at, seed_value)
    except BaseException as e:  # noqa: BLE001 - recorded and propagated through acceptance()
        with stats.lock:
            stats.worker_failures.append(f'{type(e).__name__}: {str(e).splitlines()[0][:120] if str(e) else ""}')


def worker(dsn, tenants, stats, stop_at, seed_value):
    rnd = random.Random(seed_value)
    with psycopg.connect(dsn, autocommit=False) as conn:
        while time.monotonic() < stop_at:
            op = rnd.choices(['sale_paid', 'sale_debt', 'courier', 'hot_sale', 'replay', 'conflict'], [44, 20, 20, 10, 3, 3])[0]
            ti = 0 if op == 'hot_sale' else rnd.randrange(len(tenants))
            t = tenants[ti]
            t0 = time.perf_counter()
            try:
                if op in ('sale_paid', 'hot_sale'):
                    pid, price = t['products'][0] if op == 'hot_sale' else rnd.choice(t['products'])
                    qty = rnd.choice([1, 2])
                    key = str(uuid.uuid4())
                    args = (key, None, 'direct', None, price * qty, items([(pid, qty)]), None)
                    res = rpc(conn, t['uid'], SALE, args)
                    oid = order_id(res)
                    with stats.lock:
                        stats.sales_ok += 1
                        stats.sales_without_order_id += oid is None
                        stats.keys.append((ti, key, oid, args))
                elif op == 'sale_debt':
                    pid, price = rnd.choice(t['products'])
                    key = str(uuid.uuid4())
                    args = (key, rnd.choice(t['customers']), 'direct', None, 0, items([(pid, 1)]), None)
                    res = rpc(conn, t['uid'], SALE, args)
                    oid = order_id(res)
                    with stats.lock:
                        stats.sales_ok += 1
                        stats.sales_without_order_id += oid is None
                        stats.keys.append((ti, key, oid, args))
                    rpc(conn, t['uid'], "select to_jsonb(public.collect_order_debt_idempotent(p_idempotency_key => %s,"
                        " p_order_id => %s, p_amount => %s, p_method => 'cash'::public.payment_method))",
                        (str(uuid.uuid4()), oid, price))
                elif op == 'courier':
                    pid, price = rnd.choice(t['products'])
                    key = str(uuid.uuid4())
                    args = (key, rnd.choice(t['customers']), 'courier', t['courier'], 0, items([(pid, 1)]), 'pending')
                    res = rpc(conn, t['uid'], SALE, args)
                    oid = order_id(res)
                    with stats.lock:
                        stats.sales_ok += 1
                        stats.sales_without_order_id += oid is None
                        stats.keys.append((ti, key, oid, args))
                    rpc(conn, t['uid'], "select to_jsonb(public.update_courier_order_state(%s, 'delivered_full', %s))", (oid, price))
                    rpc(conn, t['uid'], "select to_jsonb(public.settle_courier_orders(%s, array[%s]::uuid[]))", (t['courier'], oid))
                elif op == 'replay':  # identical resend of an earlier sale: same order, nothing created
                    with stats.lock:
                        prev = rnd.choice(stats.keys) if stats.keys else None
                    if prev is None:
                        continue
                    pti, key, oid, args = prev
                    res = rpc(conn, tenants[pti]['uid'], SALE, args)
                    with stats.lock:
                        stats.replays.append((key, oid, order_id(res)))
                else:  # conflict: an earlier key with a different payload must be refused (idempotency_conflict)
                    with stats.lock:
                        prev = rnd.choice(stats.keys) if stats.keys else None
                    if prev is None:
                        continue
                    pti, key, oid, args = prev
                    changed = (key, args[1], args[2], args[3], args[4] + 1, args[5], args[6])
                    try:
                        rpc(conn, tenants[pti]['uid'], SALE, changed)
                        with stats.lock:
                            stats.conflicts_accepted += 1
                    except psycopg.Error as e:
                        conn.rollback()
                        if 'idempotency_conflict' not in str(e):
                            raise
                        with stats.lock:
                            stats.conflicts_refused += 1
                stats.ok(op, (time.perf_counter() - t0) * 1000)
            except Exception as e:  # noqa: BLE001 - every failure is counted, none is hidden
                try:
                    conn.rollback()
                except Exception:  # noqa: BLE001
                    pass
                stats.err(op, e)


def pct(xs, p):
    xs = sorted(xs)
    return round(xs[min(len(xs) - 1, int(round(p / 100 * (len(xs) - 1))))], 1) if xs else None


def order_count(dsn, tenants):
    with psycopg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("select count(*) from public.orders where tenant_id = any(%s::uuid[])", ([t['tenant'] for t in tenants],))
        return cur.fetchone()[0]


def invariants(dsn, tenants, stats, orders_at_start):
    out = {}
    with psycopg.connect(dsn) as conn, conn.cursor() as cur:
        tids = [t['tenant'] for t in tenants]
        cur.execute("""select p.id, p.stock, coalesce(sum(oi.qty) filter (where o.id is not null
                         and coalesce(o.courier_state::text, '') <> 'returned'), 0)
                       from public.products p left join public.order_items oi on oi.product_id = p.id
                       left join public.orders o on o.id = oi.order_id
                      where p.tenant_id = any(%s::uuid[]) group by p.id, p.stock""", (tids,))
        bad = [(str(pid), float(stock), float(sold)) for pid, stock, sold in cur.fetchall()
               if abs(float(stock) - (INITIAL_STOCK - float(sold))) > 1e-9]
        out['stock_conserved'] = not bad
        out['stock_mismatches'] = bad[:10]
        cur.execute("select count(*) from public.orders where tenant_id = any(%s::uuid[])", (tids,))
        created = cur.fetchone()[0] - orders_at_start
        out['orders_created_during_run'] = created
        out['successful_sales'] = stats.sales_ok
        out['order_count_matches_sales'] = created == stats.sales_ok
        out['replays'] = len(stats.replays)
        out['replays_missing_order_id'] = sum(1 for _, a, b in stats.replays if a is None or b is None)
        out['replays_mismatched'] = sum(1 for _, a, b in stats.replays if a is not None and b is not None and a != b)
        out['replays_same_order'] = bool(stats.replays) and out['replays_missing_order_id'] == 0 and out['replays_mismatched'] == 0
        out['sales_without_order_id'] = stats.sales_without_order_id
        out['conflicting_replays_refused'] = stats.conflicts_refused
        out['conflicting_replays_accepted'] = stats.conflicts_accepted
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dsn', required=True)
    ap.add_argument('--tenants', type=int, default=20)
    ap.add_argument('--workers', type=int, default=16)
    ap.add_argument('--duration', type=int, default=60)
    ap.add_argument('--label', default='run')
    ap.add_argument('--out', required=True)
    ap.add_argument('--seed-only', action='store_true')
    ap.add_argument('--tenants-file')
    a = ap.parse_args()
    if a.tenants_file and not a.seed_only:
        tenants = json.load(open(a.tenants_file))
    else:
        tenants = seed(a.dsn, a.tenants)
        if a.tenants_file:
            json.dump(tenants, open(a.tenants_file, 'w'))
        if a.seed_only:
            print(json.dumps({'seeded_tenants': len(tenants)}))
            return
    stats = Stats()
    orders_at_start = order_count(a.dsn, tenants)
    stop_at = time.monotonic() + a.duration
    threads = [threading.Thread(target=run_worker, args=(a.dsn, tenants, stats, stop_at, 1000 + i)) for i in range(a.workers)]
    t0 = time.monotonic()
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    elapsed = time.monotonic() - t0
    report = {
        'label': a.label, 'tenants': len(tenants), 'workers': a.workers, 'duration_s': round(elapsed, 1),
        'ops': {op: {'n': len(v), 'p50_ms': pct(v, 50), 'p95_ms': pct(v, 95), 'p99_ms': pct(v, 99),
                     'mean_ms': round(statistics.fmean(v), 1)} for op, v in sorted(stats.lat.items())},
        'throughput_ops_s': round(sum(len(v) for v in stats.lat.values()) / elapsed, 1),
        'errors': stats.errors, 'error_total': sum(stats.errors.values()), 'stale_request': stats.stale,
        'lock_problems': {k: v for k, v in stats.errors.items() if k.split('|')[1] in ('40P01', '55P03', '40001', '57014')},
        'invariants': invariants(a.dsn, tenants, stats, orders_at_start),
    }
    report['worker_failures'] = stats.worker_failures
    report['acceptance_failures'] = acceptance(report)
    json.dump(report, open(a.out, 'w'), indent=2, ensure_ascii=False)
    print(json.dumps(report, ensure_ascii=False))
    if report['acceptance_failures']:
        raise SystemExit('LOAD_ACCEPTANCE_FAILED ' + json.dumps(report['acceptance_failures']))


if __name__ == '__main__':
    main()
