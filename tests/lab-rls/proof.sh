# Source from the disposable RLS proof workflow. The caller sets D, out and psql_.
check_second_pass() {
  psql_ -At < "$D/GENERATE.sql" > "$out/second.sql" || return 1
  if [[ -s "$out/second.sql" ]]; then
    echo 'Policy generator emitted output on second pass' >&2
    return 1
  fi
  echo 'idempotent: second run emits 0'
}

capture_advisors() {
  local file="$out/advisors-$1.json"
  supabase db advisors --local --fail-on error -o json > "$file" || return 1
  python3 -IB - "$file" > "$out/$1.count" <<'PY'
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path('tests/account-lifecycle').resolve()))
from correction_probe import advisory_summary

rows = json.loads(Path(sys.argv[1]).read_text())
advisory_summary(rows)  # existing pinned CLI schema, severity and duplicate checks
if any(not isinstance(r.get('name'), str) or not r['name'].strip() for r in rows):
    raise SystemExit('Missing advisor name')
print(sum(r['name'] == 'auth_rls_initplan' for r in rows))
PY
}

compare_advisors() {
  local before after
  read -r before < "$out/before.count" || return 1
  read -r after < "$out/after.count" || return 1
  echo "auth_rls_initplan findings: before=$before after=$after" | tee -a "$out/counts.txt"
  [[ "$before" -gt 0 && "$after" -eq 0 ]]
}
