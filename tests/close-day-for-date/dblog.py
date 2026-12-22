"""The few database log lines that explain a crash, cleaned for a public CI log. Standard library only.

usage: docker logs CONTAINER 2>&1 | dblog.py
Everything else in the log stays private: only lines of the forms below are taken, without the client
address and session, and a statement is cut to the name of the function it called.
"""
import importlib.util
from pathlib import Path
import re
import sys

# Under its own name: tests/c5-finance also has a module named verdict, and the money journey loads both.
_spec = importlib.util.spec_from_file_location('day_close_verdict', Path(__file__).resolve().parents[1] / 'day-close-wire/verdict.py')
_verdict = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_verdict)
clean = _verdict.clean

LINE = re.compile(r'(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d(?:\.\d+)? \w+) \[\d+\] (?:\S+@\S+ )?(?:LOG|DETAIL|PANIC|FATAL):  ?'
                  r'(server process \(PID \d+\) (?:was terminated by signal \d+: [\w ]+|exited with exit code \d+)|Failed process was running: .*'
                  r'|terminating any other active server processes|all server processes terminated; reinitializing'
                  r'|database system was (?:interrupted|not properly shut down)\b[\w ;,:.-]*|database system is ready to accept connections)')
CALL = re.compile(r'\b((?:public|monjez_private)\.\w+)\s*\(')
LIMIT = 24


def crash_lines(text):
    """At most LIMIT lines, the last ones; empty if no server process was lost."""
    found = []
    for when, what in LINE.findall(text):
        if what.startswith('Failed process was running'):
            called = CALL.search(what); what = 'Failed process was running: ' + (f'a call of {called[1]}' if called else 'another statement')
        found.append(clean(f'{when} {what}'))
    return found[-LIMIT:] if any('server process (PID' in x for x in found) else []


if __name__ == '__main__':
    lines = crash_lines(sys.stdin.read())
    print('\n'.join('DAY_CLOSE_DB_LOG ' + x for x in lines or ['no server process was lost']))
