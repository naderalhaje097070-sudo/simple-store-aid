"""LAB-LOAD-01 acceptance: decide pass or fail from a load report alone. Pure Python, no database.

A run is accepted only if every condition below holds. An empty or partial workload can never pass:
  - no worker failed to start or crashed (worker_failures empty)
  - error_total == 0 and no STALE_REQUEST
  - every expected operation category ran at least once (n > 0): sale_paid, sale_debt, courier, hot_sale,
    replay, conflict
  - at least one successful sale, and every successful sale returned an order id
  - stock conserved for every product; orders created during the run == successful sales
  - at least one identical replay, none missing its original or returned order id, all returning the same order
  - at least one conflicting replay refused, none accepted
"""

EXPECTED_OPS = ('sale_paid', 'sale_debt', 'courier', 'hot_sale', 'replay', 'conflict')


def acceptance(report):
    """Return the list of failed conditions; an empty list means accepted."""
    fail = []
    ops = report.get('ops') or {}
    inv = report.get('invariants') or {}
    if report.get('worker_failures'):
        fail.append(f"worker_failures: {len(report['worker_failures'])}")
    if report.get('error_total') != 0:
        fail.append(f"error_total: {report.get('error_total')}")
    if report.get('stale_request') != 0:
        fail.append(f"stale_request: {report.get('stale_request')}")
    for op in EXPECTED_OPS:
        if (ops.get(op) or {}).get('n', 0) <= 0:
            fail.append(f'no {op} operations')
    if not inv.get('successful_sales', 0) > 0:
        fail.append('no successful sales')
    if inv.get('sales_without_order_id') != 0:
        fail.append(f"sales_without_order_id: {inv.get('sales_without_order_id')}")
    if inv.get('stock_conserved') is not True:
        fail.append('stock not conserved')
    if inv.get('order_count_matches_sales') is not True:
        fail.append('order count differs from successful sales')
    if not inv.get('replays', 0) > 0:
        fail.append('no identical replays')
    if inv.get('replays_missing_order_id') != 0:
        fail.append(f"replays_missing_order_id: {inv.get('replays_missing_order_id')}")
    if inv.get('replays_mismatched') != 0:
        fail.append(f"replays_mismatched: {inv.get('replays_mismatched')}")
    if not inv.get('conflicting_replays_refused', 0) > 0:
        fail.append('no conflicting replays refused')
    if inv.get('conflicting_replays_accepted') != 0:
        fail.append(f"conflicting_replays_accepted: {inv.get('conflicting_replays_accepted')}")
    return fail
