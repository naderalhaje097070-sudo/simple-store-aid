#!/usr/bin/env python3
"""One verdict over the day-close results: what must have run is written down in required.json.

usage: verdict.py page|stack|first-login|read-limit EVIDENCE_DIR SOURCE_SHA [--server PREFIX] [--required FILE]
Fails if a result file is missing, unreadable or from another commit, if a required case is
absent, repeated, skipped or not passed, or if an unlisted case appears. Counts are not enough:
a deleted test would lower both sides. Prints names, true/false and a short cleaned error only.
Evidence is written by a less trusted user, so it is only parsed here, never executed or copied.
"""
import json
from pathlib import Path
import re
import sys


def clean(text):
    text = re.sub(r'eyJ[\w-]+(\.[\w-]+)*', '<token>', str(text))
    text = re.sub(r'\S+@\S+|\b[0-9a-f]{8}-[0-9a-f-]{27}\b', '<id>', text)
    return re.sub(r'\s+', ' ', re.sub(r'[^\x20-\x7e\u0600-\u06ff]', ' ', text))[:240]


def rows(data, key):
    found = data.get(key)
    if not isinstance(found, list) or not all(isinstance(r, dict) for r in found):
        raise ValueError(f'no list {key!r}')
    return found


def judge(kind, folder, source, required, server=None):
    problems, seen = [], {}
    if not re.fullmatch('[0-9a-f]{40}', source or ''):
        problems.append('no source commit given')
    try:
        stamp = (Path(folder) / 'source.txt').read_text().strip()
    except OSError:
        stamp = None
    if stamp != source:
        problems.append('the results are not from the tested commit')
    for name, spec in required[kind].items():
        try:
            data = json.loads((Path(folder) / name).read_text())
            lists = [(want, rows(data, want['key'])) for want in spec.get('lists', [])]
            facts = {field: data[field] for field in [*spec.get('facts', {}), *([spec['server']] if 'server' in spec else [])]}
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
            problems.append(f'{name}: no usable result ({type(e).__name__})')
            continue
        for field, value in spec.get('facts', {}).items():
            if facts[field] != value or type(facts[field]) is not type(value):
                problems.append(f'{name}: {field} is not {json.dumps(value)}')
        if server and 'server' in spec and not str(facts[spec['server']]).startswith(server):
            problems.append(f"{name}: ran on server {clean(facts[spec['server']])}, not {server}")
        for want, got in lists:
            label, ok, cases, broken = want['name'], want['passed'], want['cases'], want.get('must_fail', [])
            names = [str(r.get(label)) for r in got]
            problems += [f'{name}: did not run: {n}' for n in cases if n not in names]
            problems += [f'{name}: not on the required list: {clean(n)}' for n in names if n not in cases]
            problems += [f'{name}: ran twice: {n}' for n in cases if names.count(n) > 1]
            for n, r in zip(names, got):
                if n in broken:
                    if r.get(ok) is not False:
                        problems.append(f'{name}: the broken copy was not caught by: {clean(n)}')
                elif r.get(ok) is not True:
                    why = r.get('error') or [x.get('error') for x in r.get('results', []) if isinstance(x, dict) and x.get('lab_problem')] or ''
                    problems.append(f'{name}: failed: {clean(n)} {clean(why)}')
            seen[f"{name} {want['key']}"] = {'required': len(cases), 'as_required': sum(r.get(ok) is (n not in broken) for n, r in zip(names, got) if n in cases)}
    if not required[kind]:
        problems.append('nothing is required')
    return {'kind': kind, 'source': source, 'files': seen, 'problems': problems, 'passed': not problems}


def main(argv):
    kind, folder, source, *rest = argv
    option = dict(zip(rest[::2], rest[1::2]))
    required = json.loads(Path(option.get('--required', Path(__file__).with_name('required.json'))).read_text())
    verdict = judge(kind, folder, source, required, option.get('--server'))
    print('DAY_CLOSE_VERDICT ' + json.dumps(verdict, ensure_ascii=False))
    return 0 if verdict['passed'] else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
