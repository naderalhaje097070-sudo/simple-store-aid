#!/usr/bin/env python3
"""The upgrade seed may choose its API only by what the base branch grants, and nothing else moved.

upgrade.py seeds a sale and a collection on main's schema. main withdrew the old functions from
clients in its C6 release, so the seed asks the database for that one grant first (pull request 115).
These tests run the real seed() against a small stand-in for the API and refuse:
  a choice made on anything but the grant, a second try through the other API, other amounts,
  a changed grant, an old function in the candidate phase, or any edit outside seed().
Each rule is also shown to catch a bent copy of upgrade.py. Standard library only, no database;
the same functions are checked on a real database by tests/close-day-for-date/contract.py.
"""
import ast
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile
import types
import unittest

FILE = Path(__file__).resolve().with_name('upgrade.py')
SOURCE = FILE.read_text()
OLD, KEYED = ('create_sale_with_items', 'collect_order_debt'), ('create_sale_with_items_idempotent', 'collect_order_debt_idempotent')
# Everything in upgrade.py except its docstring and seed(): EXPECTED, facts(), verify_upgrade(), main().
# Computed from main 249323d, before pull request 115. It changes only if the oracle or the candidate phase does.
OUTSIDE_SEED = '9b1adaf9ef4903e49dd2510806ffec92db8af211e9aa3df0b7ce1ba3d6997a7a'


def outside_seed(source):
    body = ast.parse(source).body
    seed = next(n for n in body if isinstance(n, ast.FunctionDef) and n.name == 'seed')
    cut = {*range(body[0].lineno, body[0].end_lineno + 1), *range(seed.lineno, seed.end_lineno + 1)}
    return ''.join(line for i, line in enumerate(source.splitlines(keepends=True), 1) if i not in cut)


def load(source):
    module = types.ModuleType('upgrade_under_test'); module.__file__ = str(FILE)
    exec(compile(source, str(FILE), 'exec'), module.__dict__)
    module.gate = types.SimpleNamespace(verify_migrations=lambda *a: ['1'])
    return module


class Stand:
    """Keeps the books the way the database would, from the calls it really gets."""
    source = 'x'

    def __init__(self, answer, refuse=(), stock_error=0):
        self.answer, self.refuse, self.stock_error = answer, refuse, stock_error
        self.controls, self.log, self.sales, self.paid, self.spent = [], [], [], [], 0

    def control(self, name, passed, **k):
        self.controls.append({'name': name, 'passed': bool(passed)})
        if not passed:
            raise AssertionError(name)

    def actors_state(self, private): return {'actors': {}}
    def fixture(self, label): return {'tenant': 't', 'uid': 'u'}
    def save(self, private, state): private.write_text(json.dumps(state))
    def seed_product(self, owner): return 'product'
    def customer_courier(self, owner): return 'customer', 'courier'

    def sql(self, text):
        self.log.append(('sql', text))
        spent = re.search(r"'upgrade-seed',(\d+),", text); self.spent += int(spent[1]) if spent else 0

    def query(self, text):
        self.log.append(('sql', text))
        if 'schema_migrations' in text: return ['1']
        if 'has_function_privilege' in text: return self.answer
        if 'information_schema' in text: return {'public.orders': ['id']}
        if 'md5(' in text: return {'count': 1, 'digest': 'd'}
        qty, paid = sum(q for q, _ in self.sales), sum(self.paid)
        total = qty * 100
        if 'public.orders' in text: return {'total': total, 'paid': paid, 'status': 'partial' if paid < total else 'paid'}
        if 'public.payments' in text: return {'count': len(self.paid), 'sum': paid}
        if 'public.products' in text: return 10 - qty + self.stock_error
        if 'public.day_closes' in text:
            return {'sales': total, 'collected': paid, 'expenses': self.spent, 'realized_profit': qty * 60 * paid / total, 'customer_debts': total - paid}
        raise AssertionError('unknown question: ' + text[:80])

    def rpc(self, owner, name, payload):
        self.log.append(('rpc', name, payload))
        if name in self.refuse:
            return 403, {'code': '42501'}
        if name.startswith('create_sale'):
            self.sales.append((sum(i['qty'] for i in payload['p_items']), payload['p_paid'])); self.paid.append(payload['p_paid'])
        elif name.startswith('collect'):
            self.paid.append(payload['p_amount'])
        return 200, {'success': True, 'order_id': '11111111-1111-4111-8111-111111111111'}


def run(module, answer, **k):
    s = Stand(answer, **k)
    with tempfile.TemporaryDirectory() as d:
        try:
            module.seed(s, Path(d) / 'private.json'); s.failed = None
        except AssertionError as e:
            s.failed = str(e)
    s.calls = [x for x in s.log if x[0] == 'rpc']; s.names = [x[1] for x in s.calls]
    return s


def by_grant(module):
    """The grant alone decides; only a real true means granted."""
    yield run(module, True).names == [*OLD, 'close_day']
    for answer in (False, None, 'true', 'f', 1, 0, {}, [True]):
        yield run(module, answer).names == [*KEYED, 'close_day']


def no_second_try(module):
    """A refused call ends the seed; the other API is never tried."""
    for answer, (sale, collect) in ((True, OLD), (False, KEYED)):
        s = run(module, answer, refuse=(sale,)); yield s.names == [sale] and s.failed is not None
        s = run(module, answer, refuse=(collect,)); yield s.names == [sale, collect] and s.failed is not None
        everything = (*OLD, *KEYED); s = run(module, answer, refuse=everything); yield s.names == [sale] and s.failed is not None


def same_amounts(module):
    """Both ways: two pieces, 100 paid, 40 collected, 5 spent, and the same independent result."""
    for answer in (True, False):
        s = run(module, answer); sale, collect = s.calls[0][2], s.calls[1][2]
        yield s.failed is None and s.controls[-2]['name'] == 'main_seed_matches_independent_oracle'
        yield [i['qty'] for i in sale['p_items']] == [2] and (sale['p_paid'], sale['p_method'], sale['p_delivery']) == (100, 'cash', 'direct')
        yield (collect['p_amount'], collect['p_method'], s.spent) == (40, 'cash', 5)
        keys = [c['p_idempotency_key'] for c in (sale, collect) if 'p_idempotency_key' in c]; yield len(set(keys)) == (0 if answer else 2)


def oracle_decides(module):
    """Replies of 200 are not enough: a wrong stored fact stops the seed on both ways."""
    for answer in (True, False):
        yield run(module, answer, stock_error=1).failed == 'main_seed_matches_independent_oracle'


def only_asks(module):
    """One question about clients' right to the old sale, before any money moves; no right is changed."""
    for answer in (True, False):
        s = run(module, answer); asked = [i for i, x in enumerate(s.log) if x[0] == 'sql' and 'has_function_privilege' in x[1]]
        yield len(asked) == 1 and asked[0] < next(i for i, x in enumerate(s.log) if x[0] == 'rpc')
        yield "'authenticated'" in s.log[asked[0]][1] and "'create_sale_with_items'" in s.log[asked[0]][1] and "'public'" in s.log[asked[0]][1]
        yield not any(re.search(r'\b(grant|revoke|alter|create|drop|set\s+(local\s+)?role)\b', x[1], re.I) for x in s.log if x[0] == 'sql')


def candidate_phase_untouched(source):
    """Outside seed() the file is main's, and there no old function is named."""
    rest = outside_seed(source)
    yield hashlib.sha256(rest.encode()).hexdigest() == OUTSIDE_SEED
    yield not {n.value for n in ast.walk(ast.parse(rest)) if isinstance(n, ast.Constant)} & {*OLD, 'create_sale_with_items_v2', '_create_sale_with_items_core'}


BEHAVIOUR = (by_grant, no_second_try, same_amounts, oracle_decides, only_asks)


def broken_rules(source):
    module = load(source)
    return [r.__name__ for r in BEHAVIOUR if not all(r(module))] + ([] if all(candidate_phase_untouched(source)) else ['candidate_phase_untouched'])


KEYED_SALE = "        p.control('main_keyed_sale'"
RETRY = "        if code != 200:\n            code, sale = p.rpc(owner, 'create_sale_with_items', {'p_customer_id': customer, 'p_delivery': 'direct', 'p_paid': 100, 'p_method': 'cash', 'p_items': items})\n"
BENT = {
    'always the old functions': ('if legacy is True:', 'if True:', 'by_grant'),
    'always the keyed functions': ('if legacy is True:', 'if False:', 'by_grant'),
    'anything that is not empty counts as granted': ('if legacy is True:', 'if legacy:', 'by_grant'),
    'a refused keyed sale is repeated through the old function': (KEYED_SALE, RETRY + KEYED_SALE, 'no_second_try'),
    'less paid on the keyed way': ("'p_courier_id': None, 'p_paid': 100, 'p_method': 'cash', 'p_items': items, 'p_courier_state'",
                                   "'p_courier_id': None, 'p_paid': 90, 'p_method': 'cash', 'p_items': items, 'p_courier_state'", 'same_amounts'),
    'one piece': ("'qty': 2}]", "'qty': 1}]", 'same_amounts'),
    'one key for both requests': ('str(uuid.uuid4())', "'k'", 'same_amounts'),
    'the stored facts are not compared': ("p.control('main_seed_matches_independent_oracle', observed == EXPECTED,",
                                          "p.control('main_seed_matches_independent_oracle', True,", 'oracle_decides'),
    'the old right is given back first': ('    items = [{', "    p.sql('grant execute on function public.create_sale_with_items to authenticated;')\n    items = [{", 'only_asks'),
    'the right of another role is asked': ("has_function_privilege('authenticated'", "has_function_privilege('postgres'", 'only_asks'),
    'another expected result': ("'stock': 8,", "'stock': 9,", 'candidate_phase_untouched'),
    'the candidate phase settles through the old function': ("first = p.rpc(owner, 'collect_order_debt_idempotent', request)",
                                                             "first = p.rpc(owner, 'collect_order_debt', request)", 'candidate_phase_untouched'),
}


class UpgradeSeed(unittest.TestCase):
    def test_the_real_file_keeps_every_rule(self):
        self.assertEqual(broken_rules(SOURCE), [])

    def test_each_bent_copy_is_caught_by_its_rule(self):
        for name, (old, new, rule) in BENT.items():
            with self.subTest(name):
                self.assertIn(old, SOURCE)
                self.assertIn(rule, broken_rules(SOURCE.replace(old, new)))


if __name__ == '__main__':
    unittest.main()
