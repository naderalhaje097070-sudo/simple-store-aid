"""When does a deliberately broken copy count as caught? Only because of what it does, in a full run.
Used by browser.py and tests/close-day-for-date/lab.py; tested by test_verdict.py. Standard library only.
(Its own file: tests/c5-finance also has a module named verdict, and the money journey loads both.)
"""
import re

# A crash or lost connection, and the SQLSTATE classes of a server in trouble: connection, resources (a full disk),
# operator intervention, system error, internal error. No contract here expects one of them.
LOST = re.compile('SERVER_CRASH|server closed the connection|terminating connection|the database system is|connection to server|Connection refused'
                  "|'(?:08|53|57|58|XX)[0-9A-Z]{3}'")


def page_failed(error):
    """Only a wrong page counts: what was seen or sent was not what had to be. A program error of the
    browser (the page did not open, a click timed out, the browser closed) can come from the lab,
    and so can a check that lost the database."""
    return isinstance(error, AssertionError) and not LOST.search(str(error))


def page_caught(results):
    """A broken page is caught if every scenario named for it failed, and each because of the page."""
    return bool(results) and all(r['passed'] is False and r.get('lab_problem') is False for r in results)


def sql_not_caught(expected, code, report):
    """Why a broken SQL copy does not count as caught; empty if it does. The named cases must have failed
    in a full run: nothing skipped, no case that lost the server."""
    failed = {r['name']: str(r.get('error')) for r in report['results'] if r['passed'] is not True}
    why = [f'not caught by: {n}' for n in expected if n not in failed]
    why += [f'skipped: {n}' for n in report['skipped']] + [f'lost the server: {n}' for n, e in failed.items() if LOST.search(e)]
    return why + ([] if expected else ['nothing is expected']) + ([] if code == 1 else [f'exit {code}'])
