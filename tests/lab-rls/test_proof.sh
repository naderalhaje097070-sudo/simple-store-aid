#!/usr/bin/env bash
# No Docker or database. Exercise the exact lab functions with command doubles.
set -euo pipefail
cd "$(dirname "$0")/../.."
source tests/lab-rls/proof.sh
out=$(mktemp -d)
trap 'rm -rf -- "$out"' EXIT
D=docs/reviews/perf-rls-initplan
target='{"name":"auth_rls_initplan","level":"WARN","cache_key":"a"}'
other='{"name":"other","level":"WARN","cache_key":"b"}'
supabase() { printf '%s\n' "$report"; return "$status"; }
psql_() { printf '%s' "$second"; return "$status"; }
reject() {
  local label=$1; shift
  if "$@" >"$out/stdout" 2>"$out/stderr"; then
    echo "Unexpected pass: $label" >&2; exit 1
  fi
  echo "Rejected: $label"
}

status=0; second=''
check_second_pass
second='ALTER POLICY unexpected;'
reject residual-policy check_second_pass
second=''; status=2
reject failed-generator check_second_pass
report="[$target,$other]"
reject failed-advisor-before capture_advisors before
status=0
capture_advisors before
report="[$other]"
status=1
reject failed-advisor-after capture_advisors after
status=0
for report in '' 'error' '{}' '[null]' '[{"level":"WARN","cache_key":"a"}]' \
  '[{"level":"ERROR","cache_key":"a","name":"other"}]' "[$other,$other]"; do
  reject invalid-report capture_advisors after
done
report="[$target]"
capture_advisors after
reject unchanged compare_advisors
another='{"name":"auth_rls_initplan","level":"WARN","cache_key":"c"}'
report="[$target,$another]"
capture_advisors before
reject partial-reduction compare_advisors
report="[$other]"
capture_advisors before
capture_advisors after
reject zero-baseline compare_advisors
report="[$target,$other]"
capture_advisors before
report="[$other]"
capture_advisors after
compare_advisors
echo 'PASS lab proof controls'
