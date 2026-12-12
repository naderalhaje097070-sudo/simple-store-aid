"""Fail closed on incomplete VERIFY_C7_FINAL output before and after restore."""
import json
import sys

LEDGER = {'ledger_rows_ok', 'ledger_versions_ok', 'ledger_content_ok', 'f1_content_ok', 'f2_content_ok'}
FUNCTIONS = {'update_courier_outcome_v2', 'settle_courier_orders', 'close_day'}
CHECKS = {'body_ok', 'security_definer', 'search_path_public', 'owner_postgres',
          'authenticated_execute', 'anon_no_execute', 'public_no_execute'}


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError('duplicate C7 field')
    return result


def require_keys(value, expected, path):
    if not isinstance(value, dict) or value.keys() != expected:
        raise ValueError(f'incomplete or unexpected C7 fields at {path}')


def verify(report):
    require_keys(report, LEDGER | {'ro', 'ledger_rows', 'functions'}, 'root')
    if report['ro'] != 'on' or type(report['ledger_rows']) is not int or report['ledger_rows'] != 64:
        raise ValueError('expected read-only C7 ledger at 64')
    functions = report['functions']
    require_keys(functions, FUNCTIONS, 'functions')
    for key in LEDGER:
        if report[key] is not True:
            raise ValueError(f'C7 failed: {key}')
    for name, fields in functions.items():
        require_keys(fields, CHECKS, name)
        for key in CHECKS:
            if fields[key] is not True:
                raise ValueError(f'C7 failed: {name}.{key}')


if __name__ == '__main__':
    verify(json.load(sys.stdin, object_pairs_hook=unique_object))
    print('VERIFY all true: 26 boolean fields')
