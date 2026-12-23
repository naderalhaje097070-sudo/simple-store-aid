"""UI-WIRE-01 stack: the lab's throwaway PostgreSQL plus Auth, PostgREST and one local gateway.

Synthetic data and loopback only. The database clock can be moved with libfaketime, so real
midnight passes on the server without waiting for it. Auth and PostgREST keep the real clock.

Running (below) is the other way: a disposable Supabase CLI stack that is already up, with its
own untouched clock. Its stores live in the time zone whose midnight comes next, and the tests
wait for it, up to an hour.

usage: stack.py STATUS.json --pg-bin DIR --auth DIR --postgrest FILE [--absent] -- COMMAND...
Runs COMMAND beside a local stand-in for a CLI stack: same ports, same status file, real clock.
--absent leaves the dated close out, and with it the fence, which refuses to be without it.
"""
import argparse
import base64
from datetime import datetime, timedelta
import hashlib
import hmac
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.util
import json
import mimetypes
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location('close_day_lab', ROOT / 'tests/close-day-for-date/lab.py')
lab = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lab)
API, AUTH_PORT = 54321, 54398
NEW = ROOT / 'supabase/migrations' / lab.NEW


class Gateway(BaseHTTPRequestHandler):
    """Serves the built page and forwards /rest/v1 and /auth/v1, as the platform gateway does."""
    protocol_version = 'HTTP/1.1'
    static = None

    def log_message(self, *_):
        pass

    def handle(self):
        try:
            super().handle()
        except ConnectionError:   # the test closed the page
            pass

    def reply(self, status, headers, body):
        self.send_response(status)
        for k, v in headers:
            if k.lower() not in ('transfer-encoding', 'connection', 'content-length', 'date', 'server') and not k.lower().startswith('access-control-'):
                self.send_header(k, v)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Expose-Headers', '*')
        if self.command == 'OPTIONS':
            self.send_header('Access-Control-Allow-Methods', 'GET, POST, PATCH, PUT, DELETE, HEAD')
            self.send_header('Access-Control-Allow-Headers', self.headers.get('Access-Control-Request-Headers', '*'))
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(body)

    def serve(self):
        body = self.rfile.read(int(self.headers.get('Content-Length') or 0))
        if self.command == 'OPTIONS':
            return self.reply(204, [], b'')
        for prefix, port in (('/rest/v1', lab.REST_PORT), ('/auth/v1', AUTH_PORT)):
            if self.path.startswith(prefix + '/'):
                headers = {k: v for k, v in self.headers.items() if k.lower() not in ('host', 'connection', 'origin')}
                c = HTTPConnection('127.0.0.1', port, timeout=60)
                try:
                    c.request(self.command, self.path[len(prefix):], body, headers)
                except ConnectionRefusedError:   # still starting
                    return self.reply(502, [], b'')
                r = c.getresponse()
                return self.reply(r.status, r.getheaders(), r.read())
        name = self.path.split('?')[0].lstrip('/') or 'index.html'
        file = (Path(self.static) / name).resolve()
        if Path(self.static).resolve() not in file.parents or not file.is_file():
            return self.reply(404, [], b'')
        self.reply(200, [('Content-Type', mimetypes.guess_type(name)[0] or 'text/plain'), ('Cache-Control', 'no-store')], file.read_bytes())

    do_GET = do_POST = do_PATCH = do_PUT = do_DELETE = do_HEAD = do_OPTIONS = serve


def token(secret, uid, role='authenticated'):
    def b(x):
        return base64.urlsafe_b64encode(x).decode().rstrip('=')
    body = {'role': role, 'exp': int(time.time()) + 7 * 86400, **({'sub': uid, 'aud': 'authenticated'} if uid else {})}
    m = b(b'{"alg":"HS256","typ":"JWT"}') + '.' + b(json.dumps(body).encode())
    return m + '.' + b(hmac.new(secret.encode(), m.encode(), hashlib.sha256).digest())


class Stack(lab.Lab):
    page_origin, page_dir, zone = f'http://127.0.0.1:{API}', None, 'Africa/Tripoli'

    def __init__(self, args, root):
        super().__init__(args, root)
        self.auth = self.server = self.gateway = None
        self.clock_file = root / 'clock'

    def token(self, uid, role='authenticated'):
        return token(self.secret, uid, role)

    def up(self, absent=False):
        self.start()
        self.migrate([x.name for x in sorted(lab.MIGRATIONS.glob('*.sql')) if not (absent and x.name in (lab.NEW, lab.FENCE))])
        if self.a.faketime:
            subprocess.run([self.tool('pg_ctl'), '-D', self.data, '-w', '-m', 'fast', 'stop'], check=True, capture_output=True)
            self.clock_file.write_text('+0')
            self.server = subprocess.Popen(
                [self.tool('postgres'), '-D', str(self.data)], stdout=open(self.root / 'pg-moved.log', 'w'), stderr=subprocess.STDOUT,
                env={'PATH': os.environ['PATH'], 'LANG': 'C.UTF-8', 'LD_PRELOAD': self.a.faketime, 'FAKETIME_TIMESTAMP_FILE': str(self.clock_file),
                     'FAKETIME_NO_CACHE': '1', 'FAKETIME_DONT_FAKE_MONOTONIC': '1'})
            self.wait(lambda: self.psql('select 1') == '1')
        self.start_rest()
        env = {'PATH': os.environ['PATH'], 'GOTRUE_DB_DRIVER': 'postgres', 'GOTRUE_JWT_SECRET': self.secret, 'GOTRUE_JWT_AUD': 'authenticated',
               'GOTRUE_JWT_ADMIN_ROLES': 'service_role', 'GOTRUE_JWT_DEFAULT_GROUP_NAME': 'authenticated', 'GOTRUE_JWT_EXP': '7200',
               'DATABASE_URL': f'postgres://supabase_auth_admin@127.0.0.1:{lab.PORT}/postgres', 'GOTRUE_SITE_URL': f'http://127.0.0.1:{API}',
               'API_EXTERNAL_URL': f'http://127.0.0.1:{API}', 'GOTRUE_API_HOST': '127.0.0.1', 'PORT': str(AUTH_PORT), 'GOTRUE_EXTERNAL_EMAIL_ENABLED': 'true',
               'GOTRUE_DB_MIGRATIONS_PATH': str(Path(self.a.auth) / 'migrations')}
        self.auth = subprocess.Popen([str(Path(self.a.auth) / 'auth'), 'serve'], env=env, cwd=self.root,
                                     stdout=open(self.root / 'auth.log', 'w'), stderr=subprocess.STDOUT)
        self.gateway = ThreadingHTTPServer(('127.0.0.1', API), Gateway)
        threading.Thread(target=self.gateway.serve_forever, daemon=True).start()
        self.wait(lambda: self.get('/auth/v1/health')[0] == 200)
        # Identifies the synthetic shops of contract.py to this process only.
        os.environ.update(PATH=f"{self.a.pg_bin}:{os.environ['PATH']}", CI_ISOLATED_SUPABASE='1', PGHOST='127.0.0.1', PGPORT=str(lab.PORT),
                          PGUSER='postgres', PGDATABASE='postgres')

    @staticmethod
    def wait(ready, seconds=20):
        end = time.time() + seconds
        while time.time() < end:
            try:
                if ready():
                    return
            except (OSError, RuntimeError):
                pass
            time.sleep(.1)
        raise RuntimeError('local service did not become ready')

    def get(self, path, headers={}):
        c = HTTPConnection('127.0.0.1', API, timeout=10)
        c.request('GET', path, headers=headers)
        r = c.getresponse()
        return r.status, r.read()

    def before_midnight(self, seconds):
        """Moves the database clock to that many seconds before the store's next real midnight."""
        zone = self.zone
        self.move(0)
        ahead = int(float(self.psql(f"select extract(epoch from (((clock_timestamp() at time zone '{zone}')::date + 1)::timestamp at time zone '{zone}') - clock_timestamp())")))
        self.move(ahead - seconds)
        return zone

    def pass_midnight(self, crossed):
        """Twenty minutes on, once."""
        if not crossed():
            self.move(self.offset + 1200)

    def move(self, offset):
        self.offset = offset
        # Swapped in whole: libfaketime stops a process that reads a half-written file.
        new = self.clock_file.with_suffix('.new')
        new.write_text(f'+{offset}')
        new.replace(self.clock_file)
        if abs(self.now() - time.time() - offset) > 5:
            raise RuntimeError('the database clock did not move')

    def now(self):
        return float(self.psql('select extract(epoch from clock_timestamp())'))

    def stop(self):
        for p in (self.auth, self.server):
            if p:
                p.terminate()
        if self.gateway:
            self.gateway.shutdown(); self.gateway.server_close()
        self.stop_rest()
        for p in (self.auth, self.server):
            if p:
                try:
                    p.wait(10)
                except subprocess.TimeoutExpired:
                    p.kill(); p.wait()
        super().stop()


# One place per offset, none with a daylight saving change ahead. The nearest midnight is at most an hour away.
ZONES = ('Pacific/Pago_Pago', 'Pacific/Honolulu', 'Pacific/Marquesas', 'Pacific/Gambier', 'Pacific/Pitcairn', 'America/Phoenix',
         'America/Costa_Rica', 'America/Lima', 'America/Caracas', 'America/Argentina/Buenos_Aires', 'America/Noronha',
         'Atlantic/Cape_Verde', 'Africa/Abidjan', 'Africa/Algiers', 'Africa/Tripoli', 'Asia/Riyadh', 'Asia/Tehran', 'Asia/Dubai',
         'Asia/Kabul', 'Asia/Tashkent', 'Asia/Kolkata', 'Asia/Kathmandu', 'Asia/Dhaka', 'Asia/Yangon', 'Asia/Bangkok', 'Asia/Singapore',
         'Australia/Eucla', 'Asia/Tokyo', 'Australia/Darwin', 'Australia/Brisbane', 'Pacific/Guadalcanal', 'Pacific/Tarawa',
         'Pacific/Tongatapu', 'Pacific/Kiritimati')
PAGES = 4173


class Pages(BaseHTTPRequestHandler):
    """Serves several built pages from one port: /N/... is a file of page N."""
    protocol_version = 'HTTP/1.1'
    folders = []

    def log_message(self, *_):
        pass

    def do_GET(self):
        n, _, name = self.path.split('?')[0].lstrip('/').partition('/')
        folder = self.folders[int(n)] if n.isdigit() and int(n) < len(self.folders) else None
        file = folder and (folder / (name or 'index.html')).resolve()
        found = bool(file) and folder in file.parents and file.is_file()
        body = file.read_bytes() if found else b''
        self.send_response(200 if found else 404)
        self.send_header('Content-Type', mimetypes.guess_type(file.name)[0] or 'text/plain' if found else 'text/plain')
        self.send_header('Cache-Control', 'no-store'); self.send_header('Content-Length', str(len(body))); self.end_headers()
        self.wfile.write(body)


CALM, LEAD, SETUP = 45 * 60, 100, 30   # seconds: no midnight near; opened before midnight; needed before that


def until_midnight(zone, now):
    local = datetime.fromtimestamp(now, ZoneInfo(zone))
    midnight = datetime.combine(local.date() + timedelta(days=1), datetime.min.time(), ZoneInfo(zone))
    return midnight.timestamp() - now


class Running(lab.Cli):
    """A disposable Supabase CLI stack that is already up. Nothing here moves a clock."""
    page_origin = f'http://127.0.0.1:{PAGES}'   # as in the app, the page does not live where its API does

    def __init__(self, args, root):
        super().__init__(args, root)
        self.meeting = self.server = None; self.lock = threading.Lock()
        os.environ.update(PGHOST='127.0.0.1', PGPORT=str(lab.PORT), PGUSER='postgres', PGDATABASE='postgres', PGPASSWORD='postgres')

    def up(self):
        if abs(self.now() - time.time()) > 5:
            raise RuntimeError('the database clock is not the clock of this machine')
        self.server = ThreadingHTTPServer(('127.0.0.1', PAGES), Pages)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def stop(self):
        if self.server:
            self.server.shutdown(); self.server.server_close()

    def page_url(self, folder, url):
        """The same address for every page; which files answer is decided here."""
        folder = Path(folder).resolve()
        with self.lock:
            if folder not in Pages.folders:
                Pages.folders.append(folder)
        return f'{self.page_origin}/{Pages.folders.index(folder)}' + url[len(self.page_origin):]

    def token(self, uid, role='authenticated'):
        return token(self.secret, uid, role)

    wait, get = staticmethod(Stack.wait), Stack.get

    def now(self):
        return float(self.psql('select extract(epoch from clock_timestamp())'))

    def before_midnight(self, seconds):
        """Returns the store's zone. A test that needs midnight is held until shortly before it; all of
        them that arrive together share one midnight."""
        if seconds >= 600:
            return next(z for z in ZONES if CALM < until_midnight(z, time.time()) < 86400 - 300)
        with self.lock:
            if not self.meeting or self.meeting[1] - LEAD + 5 < time.time():
                left, zone = min((until_midnight(z, time.time()), z) for z in ZONES if until_midnight(z, time.time()) > LEAD + SETUP)
                self.meeting = (zone, time.time() + left)
                print(f'waiting {left / 60:.0f} minutes for midnight in {zone}', flush=True)
            zone, midnight = self.meeting
        time.sleep(max(0, midnight - LEAD - time.time()))
        return zone

    def pass_midnight(self, crossed):
        if crossed():
            raise RuntimeError('this machine was too slow: midnight had passed before the test was ready')
        self.wait(crossed, LEAD + 60)


def main():
    """Local stand-in for `supabase start`, so everything the CI job runs can be run without Docker."""
    at = sys.argv.index('--') if '--' in sys.argv else len(sys.argv)
    p = argparse.ArgumentParser(); p.add_argument('status'); p.add_argument('--absent', action='store_true')
    for name in ('pg-bin', 'auth', 'postgrest'):
        p.add_argument('--' + name, required=True)
    a = p.parse_args(sys.argv[1:at]); a.faketime = None
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))   # so that `finally` stops the servers
    root = Path(tempfile.mkdtemp(prefix='stand-in-')); s = Stack(a, root); code = 1
    try:
        s.up(a.absent)
        Path(a.status).write_text(json.dumps({'API_URL': f'http://127.0.0.1:{API}', 'DB_URL': f'postgresql://postgres:postgres@127.0.0.1:{lab.PORT}/postgres',
                                              'JWT_SECRET': s.secret}))
        code = subprocess.run(sys.argv[at + 1:], env={**os.environ, 'CI_ISOLATED_SUPABASE': '1'}).returncode
    finally:
        s.stop(); shutil.rmtree(root, ignore_errors=True); Path(a.status).unlink(missing_ok=True)
    sys.exit(code)


if __name__ == '__main__':
    main()
