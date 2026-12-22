#!/usr/bin/env python3
"""Runs the unchanged tests/c5-journey/browser.py money journey on the local stack.

CI runs the same journey through native.py on the Supabase image; this is the local stand-in.
usage: journey.py OUT --bundle DIR --pg-bin DIR --auth DIR --postgrest FILE
"""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stack as st

SERVED = Path('/tmp/monjez-c5sale/browser')   # fixed inside the journey


def main():
    p = argparse.ArgumentParser(); p.add_argument('out')
    for name in ('bundle', 'pg-bin', 'auth', 'postgrest'):
        p.add_argument('--' + name, required=True)
    a = p.parse_args(); a.faketime = None
    out = Path(a.out).resolve(); out.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix='journey-')); s = st.Stack(a, root); report = {}
    if SERVED.exists():
        sys.exit(f'{SERVED} exists already; not touching it')
    try:
        shutil.copytree(a.bundle, SERVED); s.up()
        os.environ.update(MONJEZ_RELEASE_TARGET='1', CONTRACT_MODE='local')
        spec = importlib.util.spec_from_file_location('collection_probe', st.ROOT / 'tests/c5-collection/native.py')
        prior = importlib.util.module_from_spec(spec); spec.loader.exec_module(prior)

        class Local(prior.FinanceProbe):
            def __init__(self):   # only the connection differs; every control is the probe's own
                self.source, self.evidence_dir, self.controls, self.targets = 'local', out, [], []
                self.base, self.anon, self.admin = f'http://127.0.0.1:{st.API}', s.token(None, 'anon'), s.token(None, 'service_role')
                self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                self.stage = 'setup'

            def sql(self, sql):
                # CI reaches psql through `docker exec`. Without that pause the journey's next click
                # races the page's own move to the recovered invoice, with or without this change.
                time.sleep(.4)
                return s.psql(sql)

        probe = Local(); private = root / 'private.json'; state = {'actors': {}}
        spec = importlib.util.spec_from_file_location('journey_browser', st.ROOT / 'tests/c5-journey/browser.py')
        journey = importlib.util.module_from_spec(spec); spec.loader.exec_module(journey)
        try:
            foreign = probe.fixture('Journey_foreign'); pid = probe.seed_product(foreign)
            probe.sql(f"update public.products set name='Journey foreign canary' where id='{pid}';")
            report['viewports'] = journey.run(probe, state, private)
            report['ok'] = True
        except Exception as e:   # noqa: BLE001
            report |= {'ok': False, 'stage': probe.stage, 'error': (str(e) or type(e).__name__)[:900]}
        report |= {'postgresql': s.psql('show server_version'), 'controls_passed': sum(c['passed'] for c in probe.controls), 'controls': probe.controls}
    except Exception as e:   # noqa: BLE001
        report |= {'ok': False, 'error': (str(e) or type(e).__name__)[-1500:]}
    finally:
        s.stop(); shutil.rmtree(root, ignore_errors=True); shutil.rmtree(SERVED, ignore_errors=True)
        (out / 'progress.json').unlink(missing_ok=True)
    (out / 'journey.json').write_text(json.dumps(report, ensure_ascii=False, indent=1) + '\n')
    print('journey:', 'PASS' if report['ok'] else 'FAIL', report.get('controls_passed'), 'controls', report.get('stage', ''), report.get('error', ''))
    sys.exit(0 if report['ok'] else 1)


if __name__ == '__main__':
    main()
