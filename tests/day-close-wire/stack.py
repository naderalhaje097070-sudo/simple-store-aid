"""UI-WIRE-01 stack: the lab's throwaway PostgreSQL plus Auth, PostgREST and one local gateway.

Synthetic data and loopback only. The database clock can be moved with libfaketime, so real
midnight passes on the server without waiting for it. Auth and PostgREST keep the real clock.
"""
import base64
import hashlib
import hmac
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.util
import json
import mimetypes
import os
from pathlib import Path
import subprocess
import threading
import time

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


class Stack(lab.Lab):
    def __init__(self, args, root):
        super().__init__(args, root)
        self.auth = self.server = self.gateway = None
        self.clock_file = root / 'clock'

    def token(self, uid, role='authenticated'):
        def b(x):
            return base64.urlsafe_b64encode(x).decode().rstrip('=')
        body = {'role': role, 'exp': int(time.time()) + 7 * 86400, **({'sub': uid, 'aud': 'authenticated'} if uid else {})}
        m = b(b'{"alg":"HS256","typ":"JWT"}') + '.' + b(json.dumps(body).encode())
        return m + '.' + b(hmac.new(self.secret.encode(), m.encode(), hashlib.sha256).digest())

    def up(self):
        self.start()
        self.migrate(sorted(x.name for x in lab.MIGRATIONS.glob('*.sql')))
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

    def before_midnight(self, seconds, zone='Africa/Tripoli'):
        """Moves the database clock to that many seconds before the store's next real midnight."""
        self.move(0)
        ahead = int(float(self.psql(f"select extract(epoch from (((clock_timestamp() at time zone '{zone}')::date + 1)::timestamp at time zone '{zone}') - clock_timestamp())")))
        self.move(ahead - seconds)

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
