#!/bin/bash
# STEP11 Regression Runner
# PATH: /app/memory/step11/tools/step11_regression.sh
# Usage: bash /app/memory/step11/tools/step11_regression.sh

set -euo pipefail

API_URL="https://kkt-construction-erp--0j3lwram.preview.emergentagent.com"
TOKEN=$(curl -s -X POST "${API_URL}/api/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"company_code":"0001","phone":"9000000001"}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['token'])")

SITE_A1="f466c9a4-36bd-5f50-b8a5-2d52f20cab57"
DF="2025-04-01"
DT="2026-02-28"
PASS=0; FAIL=0; TOTAL=0

assert_test() {
  local label="$1" url="$2" expect_code="$3" expect_grep="$4" auth="$5"
  TOTAL=$((TOTAL+1))
  if [ "$auth" = "yes" ]; then
    HTTP_CODE=$(curl -s -o /tmp/_reg_body -w "%{http_code}" -H "Authorization: Bearer $TOKEN" "$url")
  else
    HTTP_CODE=$(curl -s -o /tmp/_reg_body -w "%{http_code}" "$url")
  fi
  BODY=$(cat /tmp/_reg_body)
  if [ "$HTTP_CODE" = "$expect_code" ] && echo "$BODY" | grep -q "$expect_grep"; then
    PASS=$((PASS+1))
    echo "[PASS] $label  HTTP $HTTP_CODE  assert=ok(\"$expect_grep\")"
  else
    FAIL=$((FAIL+1))
    echo "[FAIL] $label  HTTP $HTTP_CODE  expected=$expect_code  grep=\"$expect_grep\"  body=${BODY:0:120}"
  fi
}

echo "══════════════════════════════════════════════════════"
echo "STEP11 REGRESSION — $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "API: $API_URL   Company: 0001"
echo "══════════════════════════════════════════════════════"
echo ""

echo "── A: summary_v1 ──"
assert_test "A1 summary_v1 all-sites FY" \
  "${API_URL}/api/dashboard/company-report/summary_v1?from_date=${DF}&to_date=${DT}" "200" "summary_v1" "yes"
assert_test "A2 summary_v1 single-site" \
  "${API_URL}/api/dashboard/company-report/summary_v1?site_id=${SITE_A1}&from_date=${DF}&to_date=${DT}" "200" "SITE_A1" "yes"
assert_test "A3 summary_v1 invalid-site empty" \
  "${API_URL}/api/dashboard/company-report/summary_v1?site_id=bad-uuid&from_date=${DF}&to_date=${DT}" "200" '"active_sites":0' "yes"
assert_test "A4 summary_v1 no-dates FY-default" \
  "${API_URL}/api/dashboard/company-report/summary_v1" "200" "summary_v1" "yes"

echo ""
echo "── B: widget1_v2 flag-off ──"
assert_test "B1 widget1_v2 flag-DISABLED" \
  "${API_URL}/api/dashboard/company-report/widget1_site_summary_v2" "200" "DISABLED" "yes"

echo ""
echo "── C: auth-guard ──"
assert_test "C1 summary_v1 no-token 401" \
  "${API_URL}/api/dashboard/company-report/summary_v1" "401" "Not authenticated" "no"

echo ""
echo "── D: drilldown enum ──"
assert_test "D1 drilldown valid bill_value" \
  "${API_URL}/api/simple-reports/company/partb-drilldown?site_id=${SITE_A1}&field=bill_value&from_date=${DF}&to_date=${DT}" "200" "rows" "yes"
assert_test "D2 drilldown invalid HACKED reject" \
  "${API_URL}/api/simple-reports/company/partb-drilldown?site_id=${SITE_A1}&field=HACKED&from_date=${DF}&to_date=${DT}" "200" "Invalid drilldown field" "yes"

echo ""
echo "── E: old-endpoints zero-regression ──"
assert_test "E1 detailed-analysis" \
  "${API_URL}/api/simple-reports/company/detailed-analysis?from_date=${DF}&to_date=${DT}" "200" "sites" "yes"
assert_test "E2 net-profit" \
  "${API_URL}/api/simple-reports/company/net-profit?from_date=${DF}&to_date=${DT}" "200" "tiles" "yes"
assert_test "E3 money-summary" \
  "${API_URL}/api/simple-reports/company/money-summary?from_date=${DF}&to_date=${DT}" "200" "tiles" "yes"
assert_test "E4 kpi-pack" \
  "${API_URL}/api/kpi/pack?from_date=${DF}&to_date=${DT}" "200" "bills" "yes"
assert_test "E5 dashboard-stats" \
  "${API_URL}/api/dashboard/stats" "200" "challans" "yes"

echo ""
echo "── F: cache-headers old-paths ──"
TOTAL=$((TOTAL+1))
HDRS=$(curl -s -D - -o /dev/null -H "Authorization: Bearer $TOKEN" "${API_URL}/api/report/company/v1/summary")
if echo "$HDRS" | grep -qi "vary.*Authorization"; then
  PASS=$((PASS+1)); echo "[PASS] F1 report/company/v1/summary  Vary=Authorization present"
else
  FAIL=$((FAIL+1)); echo "[FAIL] F1 report/company/v1/summary  Vary header missing"
fi

TOTAL=$((TOTAL+1))
HDRS2=$(curl -s -D - -o /dev/null -H "Authorization: Bearer $TOKEN" "${API_URL}/api/masters/sites")
if echo "$HDRS2" | grep -qi "vary.*Authorization"; then
  PASS=$((PASS+1)); echo "[PASS] F2 masters/sites  Vary=Authorization present"
else
  FAIL=$((FAIL+1)); echo "[FAIL] F2 masters/sites  Vary header missing"
fi

echo ""
echo "══════════════════════════════════════════════════════"
echo "TOTAL: $PASS PASS, $FAIL FAIL (out of $TOTAL)"
echo "══════════════════════════════════════════════════════"
exit $FAIL
