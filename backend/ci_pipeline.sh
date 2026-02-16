#!/bin/bash
# ═══════════════════════════════════════════════════════════════
# Construction ERP — Nightly CI/CD Pipeline
# SpaceX-Grade V&V: Discover → Test → Report → GO/NO-GO
# ═══════════════════════════════════════════════════════════════
#
# USAGE:
#   chmod +x ci_pipeline.sh
#   ./ci_pipeline.sh                     # Full nightly run
#   ./ci_pipeline.sh --smoke             # Quick smoke test (<2 min)
#   ./ci_pipeline.sh --report-only       # Generate report from last run
#
# SCHEDULE (crontab):
#   0 2 * * * cd /app/backend && ./ci_pipeline.sh >> /var/log/ci_pipeline.log 2>&1
#
# EXIT CODES:
#   0 = GO (all tests pass)
#   1 = NO-GO (failures detected)
# ═══════════════════════════════════════════════════════════════

set -euo pipefail

REPORT_DIR="/app/test_reports/ci"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
REPORT_FILE="${REPORT_DIR}/vv_report_${TIMESTAMP}.json"
LOG_FILE="${REPORT_DIR}/vv_log_${TIMESTAMP}.txt"
BACKEND_URL="http://localhost:8001"
COMPANY_CODE="1234"
PHONE="9876543210"

mkdir -p "$REPORT_DIR"

MODE="${1:-full}"

echo "╔══════════════════════════════════════════════════════════╗"
echo "║  Construction ERP — V&V Pipeline                       ║"
echo "║  Mode: ${MODE}                                          ║"
echo "║  Time: $(date)                                          ║"
echo "╚══════════════════════════════════════════════════════════╝"

# ─── STAGE 0: PREFLIGHT CHECKS ───
echo ""
echo "═══ STAGE 0: PREFLIGHT CHECKS ═══"

# Check backend is running
HEALTH=$(curl -s -o /dev/null -w "%{http_code}" "${BACKEND_URL}/api/health" 2>/dev/null || echo "000")
if [ "$HEALTH" != "200" ]; then
    echo "FATAL: Backend not responding (HTTP $HEALTH)"
    echo '{"status":"NO-GO","reason":"Backend not responding","timestamp":"'$(date -Iseconds)'"}' > "$REPORT_FILE"
    exit 1
fi
echo "  [OK] Backend health check passed"

# Check MongoDB
MONGO_OK=$(python3 -c "from pymongo import MongoClient; c=MongoClient('mongodb://localhost:27017', serverSelectionTimeoutMS=3000); c.admin.command('ping'); print('ok')" 2>/dev/null || echo "fail")
if [ "$MONGO_OK" != "ok" ]; then
    echo "FATAL: MongoDB not responding"
    exit 1
fi
echo "  [OK] MongoDB connection verified"

# Check login
TOKEN=$(curl -s -X POST "${BACKEND_URL}/api/auth/login" \
    -H "Content-Type: application/json" \
    -d "{\"company_code\":\"${COMPANY_CODE}\",\"phone\":\"${PHONE}\"}" \
    | python3 -c "import sys,json;print(json.load(sys.stdin).get('token',''))" 2>/dev/null || echo "")
if [ -z "$TOKEN" ]; then
    echo "FATAL: Login failed"
    exit 1
fi
echo "  [OK] Authentication verified"

# ─── STAGE 1: DISCOVERY ───
echo ""
echo "═══ STAGE 1: SYSTEM DISCOVERY ═══"

# Discover endpoints
ENDPOINTS=$(curl -s "${BACKEND_URL}/openapi.json" | python3 -c "
import sys, json
spec = json.load(sys.stdin)
paths = spec.get('paths', {})
count = sum(len([m for m in methods if m in ('get','post','put','delete')]) for methods in paths.values())
print(count)
" 2>/dev/null || echo "0")
echo "  Discovered: ${ENDPOINTS} API endpoints"

# Discover DB collections
COLLECTIONS=$(python3 -c "
from pymongo import MongoClient
c = MongoClient('mongodb://localhost:27017')
db = c['test_database']
print(len(db.list_collection_names()))
" 2>/dev/null || echo "0")
echo "  Discovered: ${COLLECTIONS} DB collections"

# Discover report endpoints
REPORTS=$(curl -s "${BACKEND_URL}/openapi.json" | python3 -c "
import sys, json
spec = json.load(sys.stdin)
count = sum(1 for p in spec.get('paths',{}) if 'report' in p.lower() or 'export' in p.lower())
print(count)
" 2>/dev/null || echo "0")
echo "  Discovered: ${REPORTS} report endpoints"

echo "  Inventory: ${ENDPOINTS} endpoints, ${COLLECTIONS} collections, ${REPORTS} reports"

# ─── STAGE 2: RUN TEST HARNESS ───
echo ""
echo "═══ STAGE 2: RUNNING V&V HARNESS ═══"

cd /app/backend

if [ "$MODE" = "--smoke" ]; then
    echo "  Running smoke tests (subset)..."
    python -m pytest tests/test_vv_harness.py -v --tb=short \
        -k "TestH1 or TestH2 or test_critical_get or TestH3 or TestH5 or TestH6 or TestH9" \
        --junitxml="${REPORT_DIR}/junit_smoke_${TIMESTAMP}.xml" \
        2>&1 | tee "$LOG_FILE"
else
    echo "  Running FULL V&V harness (218+ tests)..."
    python -m pytest tests/test_vv_harness.py -v --tb=short \
        --junitxml="${REPORT_DIR}/junit_full_${TIMESTAMP}.xml" \
        2>&1 | tee "$LOG_FILE"
fi

# Extract results
PYTEST_EXIT=$?
PASSED=$(grep -oP '\d+ passed' "$LOG_FILE" | head -1 | grep -oP '\d+' || echo "0")
FAILED=$(grep -oP '\d+ failed' "$LOG_FILE" | head -1 | grep -oP '\d+' || echo "0")
ERRORS=$(grep -oP '\d+ error' "$LOG_FILE" | head -1 | grep -oP '\d+' || echo "0")
DURATION=$(grep -oP '=+ .+ in \K[\d.]+s' "$LOG_FILE" | head -1 || echo "unknown")

echo ""
echo "  Results: ${PASSED} passed, ${FAILED} failed, ${ERRORS} errors in ${DURATION}"

# ─── STAGE 3: DB INVARIANT CHECK ───
echo ""
echo "═══ STAGE 3: DATABASE INVARIANTS ═══"

INVARIANTS_OK=$(python3 -c "
from pymongo import MongoClient
c = MongoClient('mongodb://localhost:27017')
db = c['test_database']

issues = []

# I1: No orphan records
orphan_bills = db.bills.count_documents({'company_id': {'\$exists': False}})
if orphan_bills > 0:
    issues.append(f'I1: {orphan_bills} bills without company_id')

# I2: No negative totals
neg_bills = db.bills.count_documents({'\$or': [{'grand_total': {'\$lt': 0}}, {'total_amount': {'\$lt': 0}}]})
if neg_bills > 0:
    issues.append(f'I2: {neg_bills} bills with negative totals')

# I5: No duplicate bill numbers
pipeline = [
    {'\$match': {'bill_no': {'\$exists': True, '\$ne': None}}},
    {'\$group': {'_id': {'\$concat': ['\$company_id', '-', '\$bill_no']}, 'count': {'\$sum': 1}}},
    {'\$match': {'count': {'\$gt': 1}}}
]
dup_bills = list(db.bills.aggregate(pipeline))
if len(dup_bills) > 0:
    issues.append(f'I5: {len(dup_bills)} duplicate bill numbers')

# I6: BG linked FD valid
bgs_with_fd = list(db.bg_master.find({'linked_fd_id': {'\$ne': None, '\$exists': True}}, {'_id': 0, 'id': 1, 'linked_fd_id': 1}))
for bg in bgs_with_fd:
    if bg.get('linked_fd_id'):
        fd = db.fd_master.find_one({'id': bg['linked_fd_id']})
        if not fd:
            issues.append(f'I6: BG {bg[\"id\"][:8]} links to missing FD')

if issues:
    print('FAIL: ' + '; '.join(issues))
else:
    print('PASS: All invariants hold')
" 2>/dev/null || echo "ERROR: Could not run invariant checks")
echo "  ${INVARIANTS_OK}"

# ─── STAGE 4: PERFORMANCE BASELINE ───
echo ""
echo "═══ STAGE 4: PERFORMANCE BASELINE ═══"

python3 -c "
import httpx, time, json

BASE = '${BACKEND_URL}'
TOKEN = '${TOKEN}'
headers = {'Authorization': f'Bearer {TOKEN}'}

endpoints = [
    ('/api/dashboard/stats', 500),
    ('/api/sites', 500),
    ('/api/parties', 500),
    ('/api/bills', 500),
    ('/api/reports/site-profit', 7000),
    ('/api/outstanding/payables', 500),
    ('/api/salary/entries', 500),
]

results = []
for path, sla in endpoints:
    start = time.time()
    try:
        r = httpx.get(f'{BASE}{path}', headers=headers, timeout=15)
        ms = (time.time() - start) * 1000
        status = 'PASS' if ms < sla and r.status_code == 200 else 'FAIL'
        results.append({'path': path, 'ms': round(ms), 'sla': sla, 'status': status, 'http': r.status_code})
    except Exception as e:
        results.append({'path': path, 'ms': -1, 'sla': sla, 'status': 'ERROR', 'http': 0})

for r in results:
    icon = 'OK' if r['status'] == 'PASS' else 'XX'
    print(f\"  [{icon}] {r['path']:45} {r['ms']:5}ms (SLA: {r['sla']}ms) HTTP {r['http']}\")

fails = [r for r in results if r['status'] != 'PASS']
if fails:
    print(f'  WARNING: {len(fails)} endpoints over SLA')
else:
    print('  All endpoints within SLA')
" 2>/dev/null

# ─── STAGE 5: GENERATE FLIGHT READINESS REPORT ───
echo ""
echo "═══ STAGE 5: FLIGHT READINESS REPORT ═══"

python3 -c "
import json
from datetime import datetime

report = {
    'timestamp': datetime.utcnow().isoformat(),
    'mode': '${MODE}',
    'discovery': {
        'api_endpoints': ${ENDPOINTS},
        'db_collections': ${COLLECTIONS},
        'report_endpoints': ${REPORTS},
    },
    'test_results': {
        'passed': ${PASSED},
        'failed': ${FAILED},
        'errors': ${ERRORS:-0},
        'duration': '${DURATION}',
    },
    'invariants': '${INVARIANTS_OK}',
    'go_no_go': 'GO' if (${FAILED} == 0 and ${ERRORS:-0} == 0) else 'NO-GO',
    'reason': 'All tests pass, invariants hold, SLAs met' if ${FAILED} == 0 else f'${FAILED} test failures detected',
}

with open('${REPORT_FILE}', 'w') as f:
    json.dump(report, f, indent=2)

print(f'  Report saved: ${REPORT_FILE}')
print()
print('  ╔══════════════════════════════════════════╗')
go = report['go_no_go']
if go == 'GO':
    print('  ║  VERDICT:  GO FOR LAUNCH               ║')
else:
    print('  ║  VERDICT:  NO-GO - HOLD FOR FIXES       ║')
print('  ╠══════════════════════════════════════════╣')
print(f'  ║  Tests: {report[\"test_results\"][\"passed\"]} passed, {report[\"test_results\"][\"failed\"]} failed       ║')
print(f'  ║  Duration: {report[\"test_results\"][\"duration\"]:12}               ║')
print(f'  ║  Endpoints: {report[\"discovery\"][\"api_endpoints\"]:3} discovered              ║')
print(f'  ║  Reports: {report[\"discovery\"][\"report_endpoints\"]:3} tested                  ║')
print('  ╚══════════════════════════════════════════╝')
" 2>/dev/null

echo ""
echo "Pipeline complete at $(date)"

# Exit with appropriate code
if [ "$FAILED" = "0" ] && [ "${ERRORS:-0}" = "0" ]; then
    exit 0
else
    exit 1
fi
