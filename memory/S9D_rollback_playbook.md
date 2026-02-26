# S9D — Rollback Playbook
## Version 1.0 | Feb 2026 | Target: < 2 min total rollback time

---

## When to Rollback
- Any Gate (3-6) fails in release SOP
- P95 latency > 3x pre-deploy baseline for > 2 minutes
- Error rate > 1% on any critical endpoint
- DB connection pool saturation (POOL_SLOW logs > 10/min)
- User-reported data corruption or incorrect calculations

---

## Rollback Levels (choose the minimum required)

### Level 1: Feature Flag Kill Switch (< 10s)
**Use when:** New feature causing issues, old code path is safe.

```bash
# In feature_flags.py, set the offending flag to DISABLED:
# Example: "hot_cache_v1": ("DISABLED", ...)
# Server hot-reloads automatically — no restart needed
```

**Verification:**
```bash
curl -s /api/admin/feature-flags | python3 -c "import sys,json; d=json.load(sys.stdin); print(d['flags']['hot_cache_v1'])"
# Should show: {"state": "DISABLED", ...}
```

### Level 2: Service Restart (< 30s)
**Use when:** Memory leak, stuck connections, or process-level corruption.

```bash
sudo supervisorctl restart backend
# Wait for warmup
sleep 5
curl -s /api/readyz
# Must return {"ready": true}
```

For app-api:
```bash
sudo supervisorctl restart app-api
sleep 5
curl -s localhost:8002/api/readyz
```

### Level 3: Code Rollback (< 2 min)
**Use when:** Bug in core logic, not gated by feature flags.

**Option A — Emergent Platform (preferred):**
- Use the "Rollback" button in the Emergent chat UI
- Select the last known-good checkpoint
- Platform auto-redeploys

**Option B — Git revert (manual):**
```bash
# Find last good commit
git log --oneline -10
# Revert to it
git checkout <good-commit-hash> -- backend/
sudo supervisorctl restart backend app-api
```

### Level 4: Database Rollback (LAST RESORT)
**Use when:** Data corruption from a migration or seed script.

```bash
# Restore from backup (if taken pre-deploy)
mongorestore --uri="$MONGO_URL" --db=site_pe_db /app/backups/local/pre_deploy/
```

**IMPORTANT:** This is destructive. Only use after exhausting Levels 1-3.

---

## Post-Rollback Checklist
- [ ] Verify `/api/readyz` returns 200
- [ ] Run smoke test (Gate 4 from release SOP)
- [ ] Check PERF logs — p95 back to baseline
- [ ] Disable all new feature flags (Level 1)
- [ ] File incident report with:
  - Timeline (deploy time, issue detected, rollback initiated, resolved)
  - Root cause (if known)
  - Artifacts (PERF logs, error traces, flag states)
- [ ] Schedule post-mortem within 24h

---

## Contact Chain
1. Run rollback immediately (don't wait for approval)
2. Notify team in Slack/chat within 5 minutes
3. Post-mortem doc within 24 hours
