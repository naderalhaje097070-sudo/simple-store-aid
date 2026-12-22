#!/usr/bin/env python3
"""SERVER-DATE-01 lab: throwaway local PostgreSQL clusters, synthetic data only.

  clean     every migration on an empty database, then contract.py
  upgrade   every migration except the new one, seeded and closed through the existing
            RPCs, then the new migration: nothing old may change; then contract.py
  negative  contract.py against deliberately broken copies of the new function; each
            broken copy must be caught by the named cases

usage: lab.py OUT --pg-bin DIR [--auth DIR] [--postgrest FILE] [--only clean,upgrade,negative]
Run as a normal user. Listens on 127.0.0.1 only; everything is removed at the end.
--auth       directory of a supabase/auth release (binary `auth` and `migrations/`);
             without it a small stand-in auth schema is used.
--postgrest  PostgREST binary; without it the HTTP cases are reported as skipped.
Extensions this PostgreSQL does not have are replaced by empty stand-ins, and reported.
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
MIGRATIONS = HERE.parents[1] / 'supabase' / 'migrations'
NEW = '20261222110000_close_day_for_date_01.sql'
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

    def contract(self, out, cases=None):
        env = {'PATH': f"{self.a.pg_bin}:{os.environ['PATH']}", 'CI_ISOLATED_SUPABASE': '1', 'PGHOST': '127.0.0.1', 'PGPORT': str(PORT),
               'PGUSER': 'postgres', 'PGDATABASE': 'postgres', **self.start_rest()}
        r = subprocess.run([sys.executable, '-I', str(HERE / 'contract.py'), str(out), *(['--cases', json.dumps(cases)] if cases else [])],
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


SNAPSHOT = r"""
select jsonb_build_object(
 'functions', (select jsonb_object_agg(p.oid::regprocedure::text, md5(pg_get_functiondef(p.oid)) || ' ' || coalesce(p.proacl::text,'default'))
   from pg_proc p join pg_namespace n on n.oid=p.pronamespace where n.nspname in ('public','monjez_private') and p.prokind='f'),
 'relations', (select jsonb_object_agg(c.oid::regclass::text, coalesce(c.relacl::text,'default') || c.relrowsecurity || (select coalesce(string_agg(a.attname||':'||a.atttypid::regtype||':'||a.attnotnull||coalesce(a.attacl::text,''), ',' order by a.attnum),'') from pg_attribute a where a.attrelid=c.oid and a.attnum>0))
   from pg_class c join pg_namespace n on n.oid=c.relnamespace where n.nspname in ('public','monjez_private') and c.relkind in ('r','v')),
 'policies', (select jsonb_agg(to_jsonb(p) order by tablename, policyname) from pg_policies p where schemaname='public'),
 'constraints', (select jsonb_agg(conrelid::regclass||' '||conname||' '||pg_get_constraintdef(oid) order by conrelid::regclass::text, conname) from pg_constraint where connamespace='public'::regnamespace),
 'triggers', (select jsonb_agg(pg_get_triggerdef(oid) order by tgrelid::regclass::text, tgname) from pg_trigger where not tgisinternal),
 'default_acl', (select jsonb_agg(defaclnamespace::regnamespace||' '||defaclobjtype::text||' '||defaclacl::text order by 1) from pg_default_acl))
"""
TABLES = """select c.oid::regclass from pg_class c join pg_namespace n on n.oid=c.relnamespace
  where n.nspname in ('public','monjez_private') and c.relkind='r' order by 1"""


def snapshot(lab):
    s = json.loads(lab.psql(SNAPSHOT))
    s['rows'] = {t: lab.psql(f"select count(*)||' '||md5(coalesce(string_agg(x::text, E'\\n' order by x::text),'')) from {t} x")
                 for t in lab.psql(TABLES).split()}
    return s


def main():
    p = argparse.ArgumentParser()
    p.add_argument('out'); p.add_argument('--pg-bin', required=True); p.add_argument('--auth'); p.add_argument('--postgrest')
    p.add_argument('--only', default='clean,upgrade,negative')
    a = p.parse_args()
    if os.geteuid() == 0:
        sys.exit('Run as a normal user: PostgreSQL refuses to run as root.')
    out = Path(a.out).resolve(); out.mkdir(parents=True, exist_ok=True)
    names = sorted(x.name for x in MIGRATIONS.glob('*.sql')); assert names[-1] == NEW, 'the new migration must be the last one'
    text = (MIGRATIONS / NEW).read_text()
    head = {'migrations': len(names), 'new_migration': NEW, 'new_sha256': hashlib.sha256(text.encode()).hexdigest(),
            'chain_sha256': hashlib.sha256(''.join(hashlib.sha256((MIGRATIONS / n).read_bytes()).hexdigest() + n for n in names).encode()).hexdigest()}
    failed = False

    def run(mode, body):
        nonlocal failed
        root = Path(tempfile.mkdtemp(prefix='close-day-lab-')); lab = Lab(a, root)
        try:
            lab.start(); r = body(lab)
            r = {'mode': mode, **head, 'postgresql': lab.psql('show server_version'), 'stand_in_extensions': lab.stubbed,
                 'auth_schema': 'supabase/auth migrations' if a.auth else 'stand-in', 'http': bool(a.postgrest), **r}
        except Exception as e:
            log = root / 'pg.log'
            r = {'mode': mode, **head, 'ok': False, 'error': str(e)[-1500:], 'log': log.read_text()[-1500:] if log.exists() else ''}
        finally:
            lab.stop(); shutil.rmtree(root, ignore_errors=True)
        (out / f'{mode}.json').write_text(json.dumps(r, ensure_ascii=False, indent=1) + '\n')
        failed |= not r['ok']
        print(f"{mode}: {'PASS' if r['ok'] else 'FAIL'} {r.get('summary', r.get('error', ''))}", flush=True)

    def clean(lab):
        lab.migrate(names); code, c = lab.contract(out / 'clean-contract.json')
        return {'ok': code == 0, 'summary': f"{c['passed']}/{c['total']}, skipped {len(c['skipped'])}"}

    def upgrade(lab):
        lab.migrate(names[:-1])
        _, legacy = lab.contract(out / 'upgrade-legacy-before.json', ['@legacy'])
        before = snapshot(lab); lab.migrate([NEW]); after = snapshot(lab)
        sig = 'close_day_for_date(date,text)'; added = after['functions'].pop(sig, None)
        same = {k: before[k] == after[k] for k in before}
        code, c = lab.contract(out / 'upgrade-contract.json')
        return {'ok': code == 0 and all(same.values()) and bool(added) and sig not in before['functions'] and legacy['passed'] == legacy['total'],
                'summary': f"{c['passed']}/{c['total']}, skipped {len(c['skipped'])}", 'legacy_before_upgrade': f"{legacy['passed']}/{legacy['total']}",
                'unchanged_by_the_migration': same, 'rows_before': before['rows'], 'added_function_acl': (added or '').split(' ', 1)[-1]}

    def negative(lab):
        lab.migrate(names[:-1]); rows = []
        for name, (edits, expected) in NEGATIVE.items():
            broken = text
            for old, new in edits:
                assert old in broken, name
                broken = broken.replace(old, new)
            lab.migrate([NEW], broken)
            code, c = lab.contract(out / f'negative-{name}.json')
            caught = [x['name'] for x in c['results'] if not x['passed']]
            rows.append({'broken': name, 'exit': code, 'caught_by': caught, 'expected': expected, 'ok': code == 1 and set(expected) <= set(caught)})
            lab.psql('DROP FUNCTION public.close_day_for_date(date, text)')
        return {'ok': all(r['ok'] for r in rows), 'summary': f"{sum(r['ok'] for r in rows)}/{len(rows)} broken copies caught", 'broken_copies': rows}

    for mode, body in (('clean', clean), ('upgrade', upgrade), ('negative', negative)):
        if mode in a.only.split(','):
            run(mode, body)
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
