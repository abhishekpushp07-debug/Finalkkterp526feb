# Rollback Instructions — Backend Safe Patch v1

## Tag
`pre_ledger_safe_patch_v1` — git tag created before any changes.

## 1-Command Rollback (instant, no DB change needed)
```bash
cd /app
git checkout pre_ledger_safe_patch_v1 -- backend/feature_flags.py backend/routers/transactions.py backend/routers/uploads.py
sudo supervisorctl restart backend
```

## What gets reverted
- `feature_flags.py` — removes 4 new flags
- `transactions.py` — removes include_links param + entity_id logic + due/advance summary
- `uploads.py` — removes Content-Type/Disposition hardening

## What does NOT need rollback
- No DB schema changes → DB unchanged
- No data migrations → DB data unchanged
- No new collections/indexes → DB structure unchanged

## Verification after rollback
```bash
curl GET /api/ledgers/{party_id}?include_links=true
# entity_id should NOT appear (flag removed)
```

## Time to rollback: ~30 seconds
