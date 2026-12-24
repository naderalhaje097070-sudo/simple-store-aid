#!/usr/bin/env python3
"""SERVER-DATE-01 lab: throwaway local PostgreSQL clusters, synthetic data only.

  clean     every migration on an empty database, then contract.py
  upgrade   every migration before the dated close, seeded and closed through the existing
            RPCs, then the dated close: nothing old may change; then contract.py
  fence     the same with the fence of LEGACY-DAY-CLOSE-01 as the last step: it may change three
            things only, no row among them; then contract.py
  rollback  rollback.sql behind the fence: it may give back one right, no write on the table, and the
            old page must work again; then the fence once more. Wider and empty copies must be caught
  negative  contract.py against deliberately broken copies of the new function; each
            broken copy must be caught by the named cases
  fence_negative  copies of the fence with one step missing must stop by themselves and change
            nothing; one right or policy given back must be caught by the named cases
  role      the platform role seen in production (sandbox_exec, with the default privileges
            read there) exists before both migrations: afterwards it can neither close a day nor write one

usage: lab.py OUT --pg-bin DIR [--auth DIR] [--postgrest FILE] [--only clean,upgrade,fence,rollback,negative,fence_negative,role]
       lab.py OUT --stack STATUS.json --only before|after|fence|rollback|negative|fence_negative|role
Run as a normal user. Listens on 127.0.0.1 only; everything is removed at the end.
--auth       directory of a supabase/auth release (binary `auth` and `migrations/`);
             without it a small stand-in auth schema is used.
--postgrest  PostgREST binary; without it the HTTP cases are reported as skipped.
Extensions this PostgreSQL does not have are replaced by empty stand-ins, and reported.

--stack uses a disposable Supabase CLI stack that is already running on this machine
(`supabase status -o json`, plus CI_ISOLATED_SUPABASE=1) instead of building one:
  before    on every migration before the dated close: the old contract, the absence of the new
            function, and a snapshot
  after     after the CLI applied the dated close: nothing else changed, then contract.py
  fence     after the CLI applied the fence too: as above, against the snapshot that `after` took
  rollback, negative, fence_negative, role   as above; what was reviewed is put back and compared at the end
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'day-close-wire')]
from caught import sql_not_caught  # noqa: E402
from dblog import clean, crash_lines  # noqa: E402

MIGRATIONS = HERE.parents[1] / 'supabase' / 'migrations'
NEW = '20261222110000_close_day_for_date_01.sql'
FENCE = '20261223190000_legacy_day_close_fence_01.sql'
ROLLBACK = HERE.parents[1] / 'docs' / 'legacy-day-close-01' / 'rollback.sql'
# What the fence takes away, as it was at 64 migrations; the fence mode proves that this is exact. The tests need it to
# stand before the fence again. It is not a rollback: rollback.sql gives back much less.
OLD_RIGHTS = """
GRANT EXECUTE ON FUNCTION public.close_day(text) TO authenticated, service_role;
GRANT INSERT, UPDATE ON TABLE public.day_closes TO authenticated;
GRANT INSERT, UPDATE, DELETE, TRUNCATE ON TABLE public.day_closes TO service_role;
CREATE POLICY "owners insert day_closes" ON public.day_closes FOR INSERT TO authenticated
  WITH CHECK (tenant_id = public.current_tenant_id() AND public.has_owner_role(auth.uid(), tenant_id));
CREATE POLICY "owners update day_closes" ON public.day_closes FOR UPDATE TO authenticated
  USING (tenant_id = public.current_tenant_id() AND public.has_owner_role(auth.uid(), tenant_id))
  WITH CHECK (tenant_id = public.current_tenant_id() AND public.has_owner_role(auth.uid(), tenant_id));
CREATE POLICY "owners delete day_closes" ON public.day_closes FOR DELETE TO authenticated
  USING (tenant_id = public.current_tenant_id() AND public.has_owner_role(auth.uid(), tenant_id));
"""
PORT, REST_PORT = 54322, 54399

AUTH_STUB = """
SET ROLE supabase_auth_admin;
CREATE TABLE auth.users (instance_id uuid, id uuid PRIMARY KEY, aud text, role text, email text,
  encrypted_password text, email_confirmed_at timestamptz, raw_app_meta_data jsonb, raw_user_meta_data jsonb,
  created_at timestamptz, updated_at timestamptz, deleted_at timestamptz, banned_until timestamptz);
CREATE FUNCTION auth.jwt() RETURNS jsonb LANGUAGE sql STABLE AS
  $$ select nullif(current_setting('request.jwt.claims', true), '')::jsonb $$;
CREATE FUNCTION auth.uid() RETURNS uuid LANGUAGE sql STABLE AS $$ select (auth.jwt() ->> 'sub')::uuid $$;
CREATE FUNCTION auth.role() RETURNS text LANGUAGE sql STABLE AS $$ select auth.jwt() ->> 'role' $$;
CREATE FUNCTION auth.email() RETURNS text LANGUAGE sql STABLE AS $$ select auth.jwt() ->> 'email' $$;
RESET ROLE;
"""
AUTH_GRANTS = """
GRANT ALL ON ALL TABLES IN SCHEMA auth TO postgres WITH GRANT OPTION;
GRANT ALL ON ALL ROUTINES IN SCHEMA auth TO postgres WITH GRANT OPTION;
GRANT EXECUTE ON FUNCTION auth.uid(), auth.role(), auth.email() TO PUBLIC;
"""
STUBS = {
    'pg_cron': """CREATE SCHEMA cron; CREATE TABLE cron.job (jobid bigserial, jobname text, schedule text, command text);
      CREATE FUNCTION cron.schedule(text, text, text) RETURNS bigint LANGUAGE sql AS
        $$ insert into cron.job(jobname, schedule, command) values ($1, $2, $3) returning jobid $$;
      CREATE FUNCTION cron.unschedule(text) RETURNS boolean LANGUAGE sql AS $$ delete from cron.job where jobname = $1; select true $$;
      GRANT ALL ON SCHEMA cron TO postgres; GRANT ALL ON ALL TABLES IN SCHEMA cron TO postgres;
      GRANT ALL ON ALL SEQUENCES IN SCHEMA cron TO postgres;""",
    'pg_net': 'CREATE SCHEMA net; GRANT USAGE ON SCHEMA net TO postgres;',
    'pgmq': """CREATE SCHEMA pgmq; CREATE FUNCTION pgmq.create(text) RETURNS void LANGUAGE sql AS $$ $$;
      GRANT USAGE ON SCHEMA pgmq TO postgres;""",
    'supabase_vault': 'CREATE SCHEMA vault; GRANT USAGE ON SCHEMA vault TO postgres;',
}
EXTENSION = re.compile(r'CREATE EXTENSION (?:IF NOT EXISTS )?(pg_cron|pg_net|pgmq|supabase_vault)\b[^;]*;')

# Broken copy -> (edits, cases that must fail). The function checks twice on purpose, so
# some copies need both checks removed before anything wrong can be written.
BEFORE, AFTER = 'p_expected_date = v_server_day AND p_expected_date = v_transaction_day', 'v_closed_for IS NULL OR v_server_day <> p_expected_date'
OLD_WAIT = 'lock wait across midnight: old date is refused'
NEW_WAIT = 'lock wait across midnight: new date is refused, then a new request saves it'
HELD = 'legacy close held across midnight: nothing is written'
NEGATIVE = {
    'no_date_check': ([(BEFORE, 'true'), (AFTER, 'false')], ['past, future and infinite dates are refused', OLD_WAIT]),
    'transaction_clock_only': ([('clock_timestamp()', 'now()')], [OLD_WAIT, HELD]),
    'wall_clock_only': ([(BEFORE, 'p_expected_date = v_server_day'), (AFTER, 'v_server_day <> p_expected_date')], [NEW_WAIT]),
    'no_tenant_lock': ([('     FOR NO KEY UPDATE;', '     ;')], ['time zone change during the request cannot move the day', 'owner role removed while waiting for the lock is refused']),
    'no_check_after_write': ([('::date;\n    SELECT d.closed_for', '::date;\n    v_server_day := p_expected_date;\n    SELECT d.closed_for')], [HELD]),
    'open_to_everyone': ([('(date, text) TO authenticated;', '(date, text) TO PUBLIC;')], ['execute is granted to authenticated only']),
    'null_treated_as_today': ([("RAISE EXCEPTION 'expected_date_required';", "p_expected_date := (now() AT TIME ZONE public.current_tenant_timezone())::date;")],
                              ['NULL and missing dates are refused']),
}

# The fence with one step missing. It asks the catalogue at its end, so each copy must refuse itself, for this reason.
FENCE_STEPS = {
    'function_step_missing': ('REVOKE ALL ON FUNCTION public.close_day(text) FROM PUBLIC, anon, authenticated, service_role;', 'authenticated EXECUTE close_day'),
    'table_step_missing': ('REVOKE INSERT, UPDATE, DELETE, TRUNCATE ON TABLE public.day_closes FROM PUBLIC, anon, authenticated, service_role;', 'authenticated INSERT day_closes'),
    'role_function_step_missing': ('    REVOKE ALL ON FUNCTION public.close_day(text) FROM sandbox_exec;', 'sandbox_exec EXECUTE close_day'),
    'role_table_step_missing': ('    REVOKE INSERT, UPDATE, DELETE, TRUNCATE ON TABLE public.day_closes FROM sandbox_exec;', 'sandbox_exec INSERT day_closes'),
    **{f'{x}_policy_step_missing': (f'DROP POLICY IF EXISTS "owners {x} day_closes" ON public.day_closes;', f'policy owners {x} day_closes') for x in ('insert', 'update', 'delete')},
}
# One thing given back behind the fence -> (what, how it is taken away again, cases that must fail).
F_FUNCTION = 'fence: the old close keeps its signature and its numbers, and only its owner may run it'
F_TABLE = 'fence: no role but the owner may write day closes, and only one function does'
F_CALLS = 'fence: everyone is refused the old close by the server and nothing is written'
F_WRITES = 'fence: everyone is refused a direct write to day closes by the server and no row changes'
F_READS = 'fence: the owner and the employee read the closes of their own store and no other'
OWNER_RULE = 'tenant_id = public.current_tenant_id() AND public.has_owner_role(auth.uid(), tenant_id)'
CLOSE, CLOSES = 'EXECUTE ON FUNCTION public.close_day(text)', 'ON TABLE public.day_closes'


def right(what, role):
    return f'GRANT {what} TO {role};', f'REVOKE {what} FROM {role};'


GIVEN_BACK = {
    'close_to_authenticated': (*right(CLOSE, 'authenticated'), [F_FUNCTION, F_CALLS]),
    'close_to_everyone': (*right(CLOSE, 'PUBLIC'), [F_FUNCTION, F_CALLS, 'old contract: anonymous callers are refused by the server']),
    'close_to_service_role': (*right(CLOSE, 'service_role'), [F_FUNCTION, F_CALLS]),
    **{f'{x.lower()}_to_authenticated': (*right(f'{x} {CLOSES}', 'authenticated'), [F_TABLE, F_WRITES]) for x in ('INSERT', 'UPDATE', 'DELETE', 'TRUNCATE')},
    'one_column_to_authenticated': (*right(f'UPDATE (note) {CLOSES}', 'authenticated'), [F_TABLE, F_WRITES]),
    'insert_to_anon': (*right(f'INSERT {CLOSES}', 'anon'), [F_TABLE, F_WRITES]),
    'insert_to_service_role': (*right(f'INSERT {CLOSES}', 'service_role'), [F_TABLE, F_WRITES]),
    'policy_alone': (f'CREATE POLICY "owners insert day_closes" ON public.day_closes FOR INSERT TO authenticated WITH CHECK ({OWNER_RULE});',
                     'DROP POLICY "owners insert day_closes" ON public.day_closes;', [F_TABLE]),
    'right_and_policy': (f'GRANT INSERT {CLOSES} TO authenticated; CREATE POLICY "owners insert day_closes" ON public.day_closes FOR INSERT TO authenticated WITH CHECK ({OWNER_RULE});',
                         f'REVOKE INSERT {CLOSES} FROM authenticated; DROP POLICY "owners insert day_closes" ON public.day_closes;', [F_TABLE, F_WRITES]),
    'read_of_every_store': ('CREATE POLICY open_read ON public.day_closes FOR SELECT TO authenticated USING (true);', 'DROP POLICY open_read ON public.day_closes;', [F_TABLE, F_READS]),
    'read_taken_away': (f'REVOKE SELECT {CLOSES} FROM authenticated;', f'GRANT SELECT {CLOSES} TO authenticated;', [F_READS]),
}

# rollback.sql with one thing too much -> (what, cases that must fail). The first is the file as it was before the review.
R_FUNCTION = 'rollback: signed-in users get the old close back and no other role does'
R_SERVICE = 'rollback: service_role is refused the old close by the server and nothing is written'
TOO_WIDE = {
    'every_old_right': (OLD_RIGHTS, [F_TABLE, F_WRITES, R_FUNCTION, R_SERVICE]),
    **{f'{x.lower()}_to_service_role': (right(f'{x} {CLOSES}', 'service_role')[0], [F_TABLE, F_WRITES]) for x in ('INSERT', 'UPDATE', 'DELETE', 'TRUNCATE')},
    'delete_to_authenticated': (right(f'DELETE {CLOSES}', 'authenticated')[0], [F_TABLE, F_WRITES]),
    'orphan_delete_policy': (f'CREATE POLICY "owners delete day_closes" ON public.day_closes FOR DELETE TO authenticated USING ({OWNER_RULE});', [F_TABLE]),
    'close_to_service_role': (right(CLOSE, 'service_role')[0], [R_FUNCTION, R_SERVICE]),
    'close_to_everyone': (right(CLOSE, 'PUBLIC')[0], [R_FUNCTION, R_SERVICE, 'old contract: anonymous callers are refused by the server']),
}
# Every role but superusers and the owner that has a right to write day closes, on the table or on a column; and every
# policy that would let a write through.
MAY_WRITE = """select coalesce(jsonb_agg(w order by w), '[]') from (
  select r.rolname || ' ' || x.what w from pg_roles r cross join (values ('INSERT'), ('UPDATE'), ('DELETE'), ('TRUNCATE')) x(what), pg_class c
   where c.oid = 'public.day_closes'::regclass and not r.rolsuper and r.oid <> c.relowner and not pg_has_role(r.oid, c.relowner, 'USAGE') and r.rolname !~ '^pg_'
     and (has_table_privilege(r.oid, c.oid, x.what) or (x.what in ('INSERT', 'UPDATE') and has_any_column_privilege(r.oid, c.oid, x.what)))
  union all select 'policy ' || polname from pg_policy where polrelid = 'public.day_closes'::regclass and polpermissive and polcmd <> 'r') s"""


# As observed in production in November 2026 (docs/reviews/c6-apply/replica_drift.sql).
ROLE_SETUP = """
CREATE ROLE sandbox_exec LOGIN BYPASSRLS;
GRANT USAGE ON SCHEMA public TO sandbox_exec;
GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA public TO sandbox_exec;
GRANT SELECT, USAGE ON ALL SEQUENCES IN SCHEMA public TO sandbox_exec;
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public GRANT SELECT, INSERT ON TABLES TO sandbox_exec;
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public GRANT SELECT, USAGE ON SEQUENCES TO sandbox_exec;
GRANT sandbox_exec TO postgres WITH SET TRUE;
"""
# Not observed in production: what would happen if new functions were also granted by default.
ROLE_FUNCTIONS = "ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public {} EXECUTE ON FUNCTIONS {} sandbox_exec;"
ROLE_REMOVE = """
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public REVOKE ALL ON TABLES FROM sandbox_exec;
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public REVOKE ALL ON SEQUENCES FROM sandbox_exec;
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM sandbox_exec;
REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM sandbox_exec;
REVOKE USAGE ON SCHEMA public FROM sandbox_exec;
DROP ROLE sandbox_exec;
"""


class Lab:
    def __init__(self, a, root):
        self.a, self.root, self.data = a, root, root / 'data'
        self.rest = self.stubbed = None
        self.secret = secrets.token_hex(24)

    def tool(self, name):
        return str(Path(self.a.pg_bin) / name)

    def psql(self, sql, user='postgres', check=True):
        r = subprocess.run([self.tool('psql'), '-X', '-q', '-At', '-v', 'ON_ERROR_STOP=1', '-h', '127.0.0.1',
                            '-p', str(PORT), '-U', user, '-d', 'postgres'], input=sql, capture_output=True, text=True, timeout=120)
        if check and r.returncode:
            raise RuntimeError(r.stderr.strip()[-1500:])
        return r.stdout.strip()

    def start(self):
        subprocess.run([self.tool('initdb'), '-D', self.data, '-U', 'supabase_admin', '-A', 'trust', '-E', 'UTF8',
                        '--locale=C.UTF-8', '--no-sync'], check=True, capture_output=True)
        lib = Path(self.a.pg_bin).parent / 'lib'
        preload = [x for x in ('pg_cron', 'pg_net') if (lib / f'{x}.so').exists()]
        with open(self.data / 'postgresql.conf', 'a') as f:
            f.write(f"\nlisten_addresses='127.0.0.1'\nport={PORT}\nunix_socket_directories='{self.root}'\nfsync=off\n"
                    f"timezone='UTC'\nshared_preload_libraries='{','.join(preload)}'\n")
        subprocess.run([self.tool('pg_ctl'), '-D', self.data, '-w', '-l', self.root / 'pg.log', 'start'], check=True, capture_output=True)
        self.psql((HERE / 'bootstrap.sql').read_text(), 'supabase_admin')
        if self.a.auth:
            env = {'PATH': os.environ['PATH'], 'GOTRUE_DB_DRIVER': 'postgres', 'GOTRUE_JWT_SECRET': self.secret,
                   'DATABASE_URL': f'postgres://supabase_auth_admin@127.0.0.1:{PORT}/postgres', 'GOTRUE_SITE_URL': 'http://127.0.0.1',
                   'API_EXTERNAL_URL': 'http://127.0.0.1', 'GOTRUE_DB_MIGRATIONS_PATH': str(Path(self.a.auth) / 'migrations')}
            r = subprocess.run([str(Path(self.a.auth) / 'auth'), 'migrate'], env=env, cwd=self.root, capture_output=True, text=True, timeout=120)
            if r.returncode:
                raise RuntimeError('auth migrate failed: ' + (r.stderr or r.stdout)[-800:])
        else:
            self.psql(AUTH_STUB, 'supabase_admin')
        self.psql(AUTH_GRANTS, 'supabase_admin')
        have = set(self.psql('select name from pg_available_extensions').split())
        self.stubbed = sorted(set(STUBS) - have)
        for name, stub in STUBS.items():   # privileged on the platform too, so created by the superuser
            self.psql(stub if name in self.stubbed else
                      f"CREATE EXTENSION {name}{' SCHEMA extensions' if name == 'pg_net' else ''};", 'supabase_admin')
            for schema in {'pg_cron': ['cron'], 'pg_net': ['net'], 'pgmq': ['pgmq']}.get(name, []):
                self.psql(f'GRANT ALL ON SCHEMA {schema} TO postgres; GRANT ALL ON ALL TABLES IN SCHEMA {schema} TO postgres;'
                          f' GRANT ALL ON ALL SEQUENCES IN SCHEMA {schema} TO postgres; GRANT ALL ON ALL ROUTINES IN SCHEMA {schema} TO postgres;', 'supabase_admin')

    def migrate(self, names, text=None):
        for name in names:
            sql = text if text is not None else (MIGRATIONS / name).read_text()
            sql = EXTENSION.sub(lambda m: 'SELECT 1;' if m[1] in self.stubbed and 'IF NOT' in m[0] else m[0], sql)
            if 'pg_cron' in self.stubbed:
                sql = sql.replace('    CREATE EXTENSION pg_cron;', '    NULL;')
            try:
                self.psql(sql)
            except RuntimeError as e:
                raise RuntimeError(f'{name}: {e}') from None

    def start_rest(self):
        if not self.a.postgrest:
            return {}
        self.stop_rest()   # a running one still holds the schema from before the last migration
        env = {'PATH': os.environ['PATH'], 'PGRST_DB_URI': f'postgres://authenticator@127.0.0.1:{PORT}/postgres', 'PGRST_DB_SCHEMAS': 'public',
               'PGRST_DB_ANON_ROLE': 'anon', 'PGRST_JWT_SECRET': self.secret, 'PGRST_SERVER_HOST': '127.0.0.1', 'PGRST_SERVER_PORT': str(REST_PORT)}
        self.rest = subprocess.Popen([self.a.postgrest], env=env, stdout=open(self.root / 'rest.log', 'w'), stderr=subprocess.STDOUT)
        for _ in range(100):
            try:
                urllib.request.urlopen(f'http://127.0.0.1:{REST_PORT}/', timeout=2).read()
                break
            except urllib.error.HTTPError as e:
                if e.code != 503:
                    break
            except OSError:
                pass
            time.sleep(.1)
        return {'API_URL': f'http://127.0.0.1:{REST_PORT}', 'API_JWT_SECRET': self.secret}

    def contract(self, out, cases=None, fenced=True, rolled_back=False):
        env = {'PATH': f"{self.a.pg_bin}:{os.environ['PATH']}", 'CI_ISOLATED_SUPABASE': '1', 'PGHOST': '127.0.0.1', 'PGPORT': str(PORT),
               'PGUSER': 'postgres', 'PGDATABASE': 'postgres', **self.start_rest()}
        r = subprocess.run([sys.executable, '-I', str(HERE / 'contract.py'), str(out), *(['--cases', json.dumps(cases)] if cases else []), *([] if fenced else ['--before-fence']), *(['--rolled-back'] if rolled_back else [])],
                           env=env, capture_output=True, text=True, timeout=240)
        if not out.exists():
            raise RuntimeError('contract.py stopped: ' + r.stderr[-1500:])
        return r.returncode, json.loads(out.read_text())

    def stop_rest(self):
        if self.rest:
            self.rest.terminate(); self.rest.wait(10); self.rest = None

    def stop(self):
        self.stop_rest()
        subprocess.run([self.tool('pg_ctl'), '-D', self.data, '-m', 'immediate', 'stop'], capture_output=True)


class Cli(Lab):
    """A disposable Supabase CLI stack that is already running; never started or stopped here."""
    def __init__(self, a, root):
        super().__init__(a, root)
        status = json.loads(Path(a.stack).read_text())
        if (os.environ.get('CI_ISOLATED_SUPABASE') != '1' or status.get('API_URL') != 'http://127.0.0.1:54321'
                or status.get('DB_URL') != f'postgresql://postgres:postgres@127.0.0.1:{PORT}/postgres'):
            raise SystemExit('LAB_BLOCKED: only a disposable local stack with its default loopback addresses')
        self.secret, self.stubbed, self.api = status['JWT_SECRET'], [], status['API_URL'] + '/rest/v1'

    def psql(self, sql, user='postgres', check=True):
        r = subprocess.run(['psql', '-X', '-q', '-At', '-v', 'ON_ERROR_STOP=1', '-h', '127.0.0.1', '-p', str(PORT), '-U', 'postgres', '-d', 'postgres'],
                           input=sql, capture_output=True, text=True, timeout=120, env={'PATH': os.environ['PATH'], 'PGPASSWORD': 'postgres'})
        if check and r.returncode:
            raise RuntimeError(r.stderr.strip()[-1500:])
        return r.stdout.strip()

    def start(self):
        pass

    def start_rest(self):
        """The API is running; it only has to see the functions as they are now."""
        present = self.psql("select to_regprocedure('public.close_day_for_date(date,text)') is not null") == 't'
        self.psql("notify pgrst, 'reload schema'")
        for _ in range(150):
            if (self.probe() == 404) != present:
                return {'API_URL': self.api, 'API_JWT_SECRET': self.secret, 'PGPASSWORD': 'postgres'}
            time.sleep(.2)
        raise RuntimeError('the API did not reload its schema')

    def probe(self):
        """GET, so nothing can be written even if the function answers: 404 means it does not exist."""
        import base64, hmac   # noqa: E401
        b = lambda x: base64.urlsafe_b64encode(x).decode().rstrip('=')   # noqa: E731
        m = b(b'{"alg":"HS256","typ":"JWT"}') + '.' + b(json.dumps({'role': 'authenticated', 'aud': 'authenticated', 'exp': int(time.time()) + 600}).encode())
        token = m + '.' + b(hmac.new(self.secret.encode(), m.encode(), hashlib.sha256).digest())
        r = urllib.request.Request(self.api + '/rpc/close_day_for_date?p_expected_date=2020-01-01',
                                   headers={'Authorization': 'Bearer ' + token, 'apikey': token})
        try:
            return urllib.request.urlopen(r, timeout=20).status
        except urllib.error.HTTPError as e:
            return e.code

    def stop(self):
        pass


SNAPSHOT = r"""
select jsonb_build_object(
 'functions', (select jsonb_object_agg(p.oid::regprocedure::text, md5(pg_get_functiondef(p.oid)) || ' ' || coalesce(p.proacl::text,'default'))
   from pg_proc p join pg_namespace n on n.oid=p.pronamespace where n.nspname in ('public','monjez_private') and p.prokind='f'),
 'relations', (select jsonb_object_agg(c.oid::regclass::text, coalesce(c.relacl::text,'default') || c.relrowsecurity || (select coalesce(string_agg(a.attname||':'||a.atttypid::regtype||':'||a.attnotnull||coalesce(a.attacl::text,''), ',' order by a.attnum),'') from pg_attribute a where a.attrelid=c.oid and a.attnum>0))
   from pg_class c join pg_namespace n on n.oid=c.relnamespace where n.nspname in ('public','monjez_private') and c.relkind in ('r','v')),
 'policies', (select jsonb_agg(to_jsonb(p) order by tablename, policyname) from pg_policies p where schemaname='public'),
 'constraints', (select jsonb_agg(conrelid::regclass||' '||conname||' '||pg_get_constraintdef(oid) order by conrelid::regclass::text, conname) from pg_constraint where connamespace='public'::regnamespace),
 'triggers', (select jsonb_agg(pg_get_triggerdef(oid) order by tgrelid::regclass::text, tgname) from pg_trigger where not tgisinternal),
 'default_acl', (select jsonb_agg(x order by x) from (select defaclnamespace::regnamespace||' '||defaclobjtype::text||' '||defaclacl::text x from pg_default_acl) o))
"""
TABLES = """select c.oid::regclass from pg_class c join pg_namespace n on n.oid=c.relnamespace
  where n.nspname in ('public','monjez_private') and c.relkind='r' order by 1"""


DROP = 'DROP FUNCTION public.close_day_for_date(date, text)'
DEFINITION = """select pg_get_functiondef(p.oid) || coalesce(p.proacl::text, 'default') || coalesce(obj_description(p.oid, 'pg_proc'), '')
  from pg_proc p where p.oid = to_regprocedure('public.close_day_for_date(date,text)')"""


def counts(c):
    """What the CI log shows of a contract run: the counts, then each failed case by name."""
    return '; '.join([f"{c['passed']}/{c['total']}, skipped {len(c['skipped'])}", *(clean(f"FAILED {r['name']}: {r.get('error')}") for r in c['results'] if r['passed'] is not True)])


def refused(lab, sql):
    try:
        lab.psql(sql)
    except RuntimeError as e:
        return str(e)
    return ''


def rights_in_order(x):
    """A right that was taken and given again moves to the end of its list; the order means nothing."""
    if isinstance(x, dict):
        return {k: rights_in_order(v) for k, v in x.items()}
    return re.sub(r'\{([^{}]*=[^{}]*)\}', lambda m: '{' + ','.join(sorted(m[1].split(','))) + '}', x) if isinstance(x, str) else x


def catalogue(lab, first=''):
    """The catalogue half of the snapshot; with `first`, as these statements would leave it. They are not kept."""
    return rights_in_order(json.loads(lab.psql(f'begin; {first}\n{SNAPSHOT}; rollback;' if first else SNAPSHOT).splitlines()[-1]))


def snapshot(lab):
    s = catalogue(lab)
    s['rows'] = {t: lab.psql(f"select count(*)||' '||md5(coalesce(string_agg(x::text, E'\\n' order by x::text),'')) from {t} x")
                 for t in lab.psql(TABLES).split()}
    return s


def main():
    p = argparse.ArgumentParser()
    p.add_argument('out'); p.add_argument('--pg-bin'); p.add_argument('--auth'); p.add_argument('--postgrest'); p.add_argument('--stack')
    p.add_argument('--only', default='clean,upgrade,fence,rollback,negative,fence_negative,role')
    a = p.parse_args()
    if bool(a.stack) == bool(a.pg_bin):
        sys.exit('Give either --pg-bin (build a database) or --stack (use a running disposable one).')
    if os.geteuid() == 0:
        sys.exit('Run as a normal user: PostgreSQL refuses to run as root.')
    out = Path(a.out).resolve(); out.mkdir(parents=True, exist_ok=True)
    names = sorted(x.name for x in MIGRATIONS.glob('*.sql')); assert names[-2:] == [NEW, FENCE], 'the dated close and its fence must be the last two'
    text, fence_text = (MIGRATIONS / NEW).read_text(), (MIGRATIONS / FENCE).read_text()
    head = {'migrations': len(names), 'new_migration': NEW, 'new_sha256': hashlib.sha256(text.encode()).hexdigest(),
            'fence': FENCE, 'fence_sha256': hashlib.sha256(fence_text.encode()).hexdigest(),
            'chain_sha256': hashlib.sha256(''.join(hashlib.sha256((MIGRATIONS / n).read_bytes()).hexdigest() + n for n in names).encode()).hexdigest()}
    failed = False

    def run(mode, body):
        nonlocal failed
        root = Path(tempfile.mkdtemp(prefix='close-day-lab-')); lab = (Cli if a.stack else Lab)(a, root)
        try:
            lab.start(); r = body(lab)
            r = {'mode': mode, **head, 'postgresql': lab.psql('show server_version'), 'stand_in_extensions': lab.stubbed,
                 'auth_schema': 'platform' if a.stack else 'supabase/auth migrations' if a.auth else 'stand-in',
                 'http': bool(a.postgrest or a.stack), **r}
        except Exception as e:
            log = root / 'pg.log'
            r = {'mode': mode, **head, 'ok': False, 'error': str(e)[-1500:], 'log': log.read_text()[-1500:] if log.exists() else ''}
        finally:
            lab.stop()
            if not r['ok'] and (root / 'pg.log').exists():
                r['db_log'] = crash_lines((root / 'pg.log').read_text())
            shutil.rmtree(root, ignore_errors=True)
        (out / f'{mode}.json').write_text(json.dumps(r, ensure_ascii=False, indent=1) + '\n')
        failed |= not r['ok']
        print(f"{mode}: {'PASS' if r['ok'] else 'FAIL'} {r.get('summary', r.get('error', ''))}", flush=True)

    def clean(lab):
        lab.migrate(names); code, c = lab.contract(out / 'clean-contract.json')
        return {'ok': code == 0, 'summary': counts(c)}

    def upgrade(lab):
        lab.migrate(names[:-2])
        _, legacy = lab.contract(out / 'upgrade-legacy-before.json', ['@legacy'], fenced=False)
        before = snapshot(lab); lab.migrate([NEW])
        return compare(lab, legacy, before)

    def before(lab):
        assert lab.psql("select to_regprocedure('public.close_day_for_date(date,text)') is null") == 't', 'the new migration is already applied'
        code, legacy = lab.contract(out / 'before-contract.json', ['@legacy', '@absent'], fenced=False)
        (out / 'before-state.json').write_text(json.dumps({'legacy': legacy, 'snapshot': snapshot(lab)}) + '\n')
        return {'ok': code == 0, 'summary': counts(legacy)}

    def after(lab):
        state = json.loads((out / 'before-state.json').read_text())
        return compare(lab, state['legacy'], state['snapshot'])

    def compare(lab, legacy, before):
        after = snapshot(lab)
        sig = 'close_day_for_date(date,text)'; added = after['functions'].pop(sig, None)
        same = {k: before[k] == after[k] for k in before}
        code, c = lab.contract(out / 'upgrade-contract.json', fenced=False)
        (out / 'after-state.json').write_text(json.dumps(snapshot(lab)) + '\n')
        return {'ok': code == 0 and all(same.values()) and bool(added) and sig not in before['functions'] and legacy['passed'] == legacy['total'],
                'summary': counts(c), 'legacy_before_upgrade': f"{legacy['passed']}/{legacy['total']}",
                'unchanged_by_the_migration': same, 'rows_before': before['rows'], 'added_function_acl': (added or '').split(' ', 1)[-1]}

    def fence(lab):
        if a.stack:
            before = json.loads((out / 'after-state.json').read_text())
        else:
            lab.migrate(names[:-1]); lab.contract(out / 'fence-open.json', ['@legacy'], fenced=False)
            before = snapshot(lab); lab.migrate([FENCE])
        after = snapshot(lab); undone = catalogue(lab, OLD_RIGHTS)
        moved = {k: sorted(n for n in before[k] if before[k][n] != after[k].get(n)) for k in ('functions', 'relations')}
        gone = sorted(p['policyname'] for p in before['policies'] if p not in after['policies'])
        body = [s['functions'].get('close_day(text)', '').split(' ')[0] for s in (before, after)]
        checks = {
            'every row of every table is unchanged, and there are day closes among them': before['rows'] == after['rows'] and not before['rows']['day_closes'].startswith('0 '),
            'columns, constraints, triggers and default privileges are unchanged': all(before[k] == after[k] for k in ('constraints', 'triggers', 'default_acl')) and all(set(before[k]) == set(after[k]) for k in moved),
            'the rights of close_day(text) changed, its body did not, and no other function changed': moved['functions'] == ['close_day(text)'] and body[0] == body[1] != '',
            'the rights of day_closes changed and those of no other table or view': moved['relations'] == ['day_closes'],
            'the three owner write policies are gone and every other policy is unchanged': gone == [f'owners {x} day_closes' for x in ('delete', 'insert', 'update')] and all(p in before['policies'] for p in after['policies']),
            'the list of old rights in this lab is exactly what the fence took': undone == {k: v for k, v in before.items() if k != 'rows'},
        }
        code, c = lab.contract(out / 'fence-contract.json')
        return {'ok': code == 0 and all(checks.values()), 'summary': counts(c) + f'; {sum(checks.values())}/{len(checks)} comparisons', 'results': [{'name': k, 'passed': v} for k, v in checks.items()],
                'rows_before': before['rows']}

    def rollback(lab):
        if not a.stack:   # stores and closes that must survive every step
            lab.migrate(names); assert lab.contract(out / 'rollback-seed.json', [F_READS])[0] == 0, 'the stores and closes for this mode could not be made'
        script = ROLLBACK.read_text(); body = re.sub(r'^(BEGIN|COMMIT);$', '', script, flags=re.M)
        reviewed, old = snapshot(lab), 'close_day(text)'; code_of, _, acl = reviewed['functions'][old].partition(' ')
        shut = {k: v for k, v in reviewed.items() if k != 'rows'}
        wanted = {**shut, 'functions': {**shut['functions'], old: code_of + ' {authenticated=X/postgres,postgres=X/postgres}'}}

        def inside(sql, ask):
            """The answer in a transaction that is never kept."""
            return json.loads(lab.psql(f'begin; {sql}\n{ask}; rollback;').splitlines()[-1])
        checks = {
            'the fence is closed at the start and there are day closes': acl == '{postgres=X/postgres}' and inside('', MAY_WRITE) == [] and not reviewed['rows']['day_closes'].startswith('0 '),
            'in a transaction that is not kept: one right is given back and nothing else changes': catalogue(lab, body) == wanted,
            'in the same transaction no role may insert, update, delete or truncate day closes': inside(body, MAY_WRITE) == [],
            'negative control: the same question finds TRUNCATE, DELETE and the orphan policy when they are given': (
                [inside(body + TOO_WIDE[x][0], MAY_WRITE) for x in ('truncate_to_service_role', 'delete_to_service_role', 'orphan_delete_policy')]
                == [['service_role TRUNCATE'], ['service_role DELETE'], ['policy owners delete day_closes']]),
            'that transaction left nothing behind': snapshot(lab) == reviewed,
        }
        lab.psql(script); lab.psql(script)
        checks['rollback.sql committed, twice: the same single right and no row changed'] = snapshot(lab) == {**wanted, 'rows': reviewed['rows']}
        code, c = lab.contract(out / 'rollback-contract.json', rolled_back=True)
        checks['the whole contract passes after the rollback: the old page works and direct writes are refused'] = code == 0 and not c['skipped']
        rows = []
        for name, (extra, expected) in TOO_WIDE.items():
            lab.psql(extra)
            code, x = lab.contract(out / f'rollback-too-wide-{name}.json', ['@shut', '@rollback', *[n for n in expected if n.startswith('old ')]], rolled_back=True)
            why = sql_not_caught(expected, code, x)
            lab.migrate([FENCE]); lab.psql(script); same = catalogue(lab) == wanted   # the fence takes it all away again
            rows.append({'broken': name, 'exit': code, 'caught_by': [r['name'] for r in x['results'] if not r['passed']], 'expected': expected, 'not_caught': why, 'taken_back': same, 'ok': not why and same})
        kept = snapshot(lab)['rows']; lab.migrate([FENCE])
        checks['the fence applied again gives exactly the reviewed state and changes no row'] = snapshot(lab) == {**shut, 'rows': kept}
        code, again = lab.contract(out / 'refenced-contract.json')
        checks['the whole contract passes behind the fence again'] = code == 0 and not again['skipped']
        # A rollback without its one grant is caught. By the catalogue only: a refused call outside @denied crashes the image.
        code, x = lab.contract(out / 'rollback-empty.json', [R_FUNCTION], rolled_back=True)
        checks['negative control: a rollback without its one grant is caught'] = sql_not_caught([R_FUNCTION], code, x) == []
        good = sum(checks.values()) + sum(r['ok'] for r in rows)
        return {'ok': good == len(checks) + len(rows), 'summary': f"{counts(c)}; {sum(checks.values())}/{len(checks)} checks; {sum(r['ok'] for r in rows)}/{len(rows)} wider copies caught",
                'rollback_sha256': hashlib.sha256(script.encode()).hexdigest(), 'results': [{'name': k, 'passed': v} for k, v in checks.items()], 'too_wide': rows}

    def fence_negative(lab):
        if not a.stack:
            lab.migrate(names)
        reviewed, steps, rows = catalogue(lab), [], []
        # The state the fence meets in production: the old rights, and the platform role with all of its own.
        lab.psql(OLD_RIGHTS + ROLE_SETUP + right(CLOSE, 'sandbox_exec')[0]); opened = catalogue(lab)

        def stops(name, sql, reason):
            error = ''
            try:
                lab.migrate([FENCE], sql)
            except RuntimeError as e:
                error = str(e)
            steps.append({'broken': name, 'refusal': error[-400:], 'ok': 'legacy_day_close_fence: ' in error and reason in error and catalogue(lab) == opened})
        for name, (step, reason) in FENCE_STEPS.items():
            assert fence_text.count(step + '\n') == 1, name
            stops(name, fence_text.replace(step + '\n', ''), reason)
        for name, (give, take), reason in (('unknown_role_can_write', right(f'UPDATE {CLOSES}', 'dashboard_user' if a.stack else 'supabase_auth_admin'), ' UPDATE day_closes'),
                                           ('unknown_role_can_write_one_column', right(f'UPDATE (note) {CLOSES}', 'dashboard_user' if a.stack else 'supabase_auth_admin'), ' UPDATE day_closes.note')):
            kept = opened; lab.psql(give); opened = catalogue(lab); stops(name, fence_text, reason); lab.psql(take); opened = kept
        dated, kept = lab.psql(DEFINITION), opened; lab.psql(right('EXECUTE ON FUNCTION public.close_day_for_date(date, text)', 'authenticated')[1]); opened = catalogue(lab)
        stops('dated_close_not_granted', fence_text, 'close_day_for_date is not ready')
        lab.psql(DROP); opened = catalogue(lab); stops('dated_close_missing', fence_text, 'close_day_for_date is not ready')
        lab.migrate([NEW]); opened = kept
        assert lab.psql(DEFINITION) == dated and catalogue(lab) == opened, 'the dated close was not put back'
        lab.migrate([FENCE]); lab.psql(ROLE_REMOVE); back = catalogue(lab) == reviewed
        for name, (give, take, expected) in GIVEN_BACK.items():
            lab.psql(give)
            code, c = lab.contract(out / f'given-back-{name}.json', ['@fence', '@shut', *[n for n in expected if not n.startswith('fence: ')]])
            why = sql_not_caught(expected, code, c); lab.psql(take); same = catalogue(lab) == reviewed
            rows.append({'broken': name, 'exit': code, 'caught_by': [x['name'] for x in c['results'] if not x['passed']], 'expected': expected, 'not_caught': why, 'taken_back': same, 'ok': not why and same})
        good = sum(r['ok'] for r in steps + rows)
        return {'ok': back and good == len(steps + rows), 'summary': f'{good}/{len(steps + rows)} broken copies caught', 'reviewed_rights_put_back': back, 'missing_steps': steps, 'given_back': rows}

    def negative(lab):
        rows = []
        original = absent(lab)
        for name, (edits, expected) in NEGATIVE.items():
            broken = text
            for old, new in edits:
                assert old in broken, name
                broken = broken.replace(old, new)
            lab.migrate([NEW], broken)
            code, c = lab.contract(out / f'negative-{name}.json')
            caught = [x['name'] for x in c['results'] if not x['passed']]
            why = sql_not_caught(expected, code, c)
            rows.append({'broken': name, 'exit': code, 'caught_by': caught, 'expected': expected, 'ran': len(c['results']), 'not_caught': why, 'ok': not why})
            lab.psql(DROP)
        back = restored(lab, original)
        return {'ok': back and all(r['ok'] for r in rows), 'summary': f"{sum(r['ok'] for r in rows)}/{len(rows)} broken copies caught",
                'reviewed_function_put_back': back, 'broken_copies': rows}

    def absent(lab):
        """Leaves the database without the new function; returns its definition if it was there."""
        if not a.stack:
            lab.migrate(names)
        original = lab.psql(DEFINITION); assert original, 'the new migration is not applied'
        lab.psql(DROP)
        return original

    def restored(lab, original):
        lab.migrate([NEW])
        return lab.psql(DEFINITION) == original

    def role(lab):
        acl = "select coalesce(jsonb_agg(defaclnamespace::regnamespace||' '||defaclobjtype::text||' '||defaclacl::text order by defaclnamespace, defaclobjtype, defaclacl::text), '[]') from pg_default_acl"
        original, before = absent(lab), lab.psql(acl)
        can = "select has_function_privilege('sandbox_exec', 'public.close_day_for_date(date,text)', 'EXECUTE')"
        call = "begin; set local role sandbox_exec; select public.close_day_for_date(current_date, 'role'); commit;"
        rows = "select count(*) from public.day_closes where note = 'role'"
        checks = {}
        can_write = "select concat_ws(',', " + ', '.join(f"case when has_table_privilege('sandbox_exec', 'public.day_closes', '{x}') then '{x}' end" for x in ('SELECT', 'INSERT', 'UPDATE', 'DELETE', 'TRUNCATE')) + ')'
        insert = ("begin; set local role sandbox_exec; with x as (insert into public.day_closes(tenant_id, closed_for, note)"
                  " select id, date '2019-01-01', 'role' from public.tenants limit 1 returning 1) select count(*) from x; {};")
        if not a.stack:   # an empty database has no store to close for and no close to protect
            assert lab.contract(out / 'role-seed.json', ['@legacy'])[0] == 0, 'the stores for this mode could not be made'
            lab.psql("insert into public.day_closes(tenant_id, closed_for, note) select id, date '2019-01-02', 'there before' from public.tenants limit 1")
        lab.psql(ROLE_SETUP); lab.migrate([NEW])
        # What the fence is for: until then the role writes this table directly, past RLS.
        checks['before the fence the role can insert a day close directly'] = lab.psql(insert.format('rollback')) == '1' and lab.psql(can_write) == 'SELECT,INSERT'
        lab.migrate([FENCE])
        checks['the fence takes every right to write day closes from the role and leaves it reading'] = lab.psql(can_write) == 'SELECT'
        writes = {'insert': insert.format('commit'), **{x: f'begin; set local role sandbox_exec; {sql}; commit;' for x, sql in
                  (('update', "update public.day_closes set note = 'role'"), ('delete', 'delete from public.day_closes'), ('truncate', 'truncate public.day_closes'))}}
        count = "select count(*)||' '||count(*) filter (where note = 'role') from public.day_closes"; there = lab.psql(count)
        checks['direct writes by the role are refused by the server and no row changes'] = (
            all('permission denied for table day_closes' in refused(lab, sql) for sql in writes.values()) and lab.psql(count) == there and there.endswith(' 0') and there != '0 0')
        checks['the old close is refused to the role by the server'] = 'permission denied for function close_day' in refused(lab, "begin; set local role sandbox_exec; select public.close_day('role'); commit;") and lab.psql(rows) == '0'
        lab.psql(ROLLBACK.read_text())
        checks['rollback.sql gives the role nothing: it still only reads and is refused the old close'] = (
            lab.psql(can_write) == 'SELECT' and lab.psql("select has_function_privilege('sandbox_exec', 'public.close_day(text)', 'EXECUTE')||' '||has_function_privilege('authenticated', 'public.close_day(text)', 'EXECUTE')") == 'false true'
            and all('permission denied for table day_closes' in refused(lab, sql) for sql in writes.values()) and lab.psql(count) == there)
        lab.migrate([FENCE])
        code, c = lab.contract(out / 'role-contract.json')
        checks['the whole contract passes while the role exists'] = code == 0 and not c['skipped']
        checks['the default privileges of the role do not reach the new function'] = lab.psql(can) == 'f'
        refusal = refused(lab, call)
        checks['a call by the role is refused and writes nothing'] = 'permission denied for function close_day_for_date' in refusal and lab.psql(rows) == '0'
        checks['the role gained nothing else from the migration'] = lab.psql(
            "select count(*) from pg_proc p where p.pronamespace in ('public'::regnamespace, 'monjez_private'::regnamespace)"
            " and has_function_privilege('sandbox_exec', p.oid, 'EXECUTE') and not exists (select 1 from aclexplode(coalesce(p.proacl, acldefault('f', p.proowner))) x where x.grantee = 0)") == '0'
        # The check above can fail: with a default EXECUTE grant, which production did not have, it does.
        lab.psql(DROP + ';' + ROLE_FUNCTIONS.format('GRANT', 'TO')); lab.migrate([NEW])
        checks['negative control: a default EXECUTE grant would be detected'] = lab.psql(can) == 't'
        checks['even then the function refuses a caller who is not a signed-in owner'] = 'ERROR' in refused(lab, call) and lab.psql(rows) == '0'
        lab.psql(DROP + ';' + ROLE_FUNCTIONS.format('REVOKE', 'FROM')); back = restored(lab, original)
        lab.psql(ROLE_REMOVE)
        checks['role removed, default privileges and function as before'] = back and lab.psql(acl) == before and lab.psql("select count(*) from pg_roles where rolname = 'sandbox_exec'") == '0'
        return {'ok': all(checks.values()), 'summary': f'{sum(checks.values())}/{len(checks)}', 'results': [{'name': k, 'passed': v} for k, v in checks.items()], 'refusal': refusal[-200:]}

    both = {'fence': fence, 'rollback': rollback, 'negative': negative, 'fence_negative': fence_negative, 'role': role}
    modes = {'before': before, 'after': after, **both} if a.stack else {'clean': clean, 'upgrade': upgrade, **both}
    chosen = a.only.split(',')
    if set(chosen) - set(modes):
        sys.exit('unknown mode; choose from ' + ', '.join(modes))
    for mode in chosen:
        run(mode, modes[mode])
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
