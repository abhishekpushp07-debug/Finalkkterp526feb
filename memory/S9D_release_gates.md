# S9D — Release Gates SOP (Standard Operating Procedure)
## Version 1.0 | Feb 2026 | Feature Flag: release_gates_v1

---

## Purpose
Ensure every deploy is **safe, observable, and reversible** within 2 minutes.
This SOP is mandatory before any code reaches production.

---

## Gate Sequence (must be sequential — no skipping)

### GATE 1: Pre-Deploy Checklist
- [ ] All feature flags for new code = `DISABLED` or `SHADOW`
- [ ] `pip freeze > requirements.txt` matches local
- [ ] No `create_index()` at startup (indexes via `tools/create_indexes.py` only)
- [ ] CI pipeline pass: `ci_pipeline_master.sh` green
- [ ] Freeze-list modules unchanged: `ci_frozen_guard.py` pass

### GATE 2: Deploy + Warmup
- [ ] Deploy code (supervisor restart or container rollout)
- [ ] Warmup script runs automatically (supervisor `warmup` job)
- [ ] Verify warmup log: `grep "WARM|server_warm" /var/log/supervisor/backend.err.log`
- [ ] Expected: `WARM|server_warm|<N>ms|pool+plans precompiled` (N < 2000)

### GATE 3: Readiness Probe
- [ ] `curl /api/readyz` returns `{"ready": true}` (HTTP 200)
- [ ] `curl /api/livez` returns `{"alive": true}` (HTTP 200)
- [ ] If readyz returns 503 after 30s → ABORT + rollback

### GATE 4: Smoke Test (5 endpoints, 10s)
```bash
API=https://<your-domain>
TOKEN=$(curl -s -X POST "$API/api/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"company_code":"0001","phone":"9000000001","password":"admin"}' | python3 -c "import sys,json;print(json.load(sys.stdin)['access_token'])")

# Quick smoke
curl -s -o /dev/null -w "%{http_code}" -H "Authorization: Bearer $TOKEN" "$API/api/health"
curl -s -o /dev/null -w "%{http_code}" -H "Authorization: Bearer $TOKEN" "$API/api/kpi/pack"
curl -s -o /dev/null -w "%{http_code}" -H "Authorization: Bearer $TOKEN" "$API/api/dashboard/stats"
curl -s -o /dev/null -w "%{http_code}" -H "Authorization: Bearer $TOKEN" "$API/api/parties?limit=5"
curl -s -o /dev/null -w "%{http_code}" -H "Authorization: Bearer $TOKEN" "$API/api/sites"
```
- [ ] All 5 return HTTP 200
- [ ] No 5xx in backend logs

### GATE 5: Stage-6 Regression (60s)
```bash
# Run full regression against both services
python3 /app/backend/tools/stage6_regression.py --service erp-api
python3 /app/backend/tools/stage6_regression.py --service app-api
```
- [ ] erp-api: All endpoints return expected status codes
- [ ] app-api: All endpoints return expected status (403 on ERP-only endpoints)

### GATE 6: P95 Latency Gate (optional, recommended)
- [ ] Monitor PERF logs for 5 minutes post-deploy
- [ ] Dashboard analytics p95 < 100ms
- [ ] KPI pack p95 < 100ms
- [ ] checking/pending p95 < 100ms

### GATE 7: Feature Flag Promotion
- [ ] After 24h stable: move new flags from DISABLED → SHADOW
- [ ] After 7d shadow with 0 diffs: SHADOW → CANARY (20%)
- [ ] After 3d canary with 0 errors: CANARY → ENABLED
- [ ] Never skip: DISABLED → ENABLED is prohibited

---

## Emergency Rollback Trigger
If ANY gate fails or p95 spikes > 3x baseline:
1. Immediately execute rollback playbook (see S9D_rollback_playbook.md)
2. Disable all new feature flags → DISABLED
3. File incident report

---

## Audit Trail
Every deploy must log:
- `DEPLOY|<SERVICE_ROLE>|<timestamp>|startup` (automatic via server.py)
- Gate pass/fail results in `/app/memory/` or CI artifacts
- Feature flag state snapshot before and after
