# S9J — Read Replica Drill: Blocked Reason

## Status: BLOCKED (Environment Limitation)

## Reason
The preview/staging environment does not have a separate MongoDB read replica instance available.
`READ_REPLICA_URL` environment variable is not set.

## What Exists (from STEP 8D)
- Feature flag: `db_replica_reads` = DISABLED in `feature_flags.py`
- Replica client code in `deps.py` (lines 63-80): configures secondary `AsyncIOMotorClient` when `READ_REPLICA_URL` is set
- `db_read` variable falls back to primary when no replica URL is configured
- Design doc: `/app/memory/S8D_replica_design.md`
- Guardrails doc: `/app/memory/S8D_replica_guardrails.md`

## What's Needed to Unblock
1. A MongoDB replica set (or Atlas cluster with read preference secondaryPreferred)
2. Set `READ_REPLICA_URL` in backend/.env
3. Enable flag `replica_drill_v1` (and `db_replica_reads`)
4. Route only app-api heavy GET/report endpoints to replica
5. Verify: ERP p95 does not regress, replica failure falls back to primary

## Drill Plan (ready to execute when replica available)
1. Set READ_REPLICA_URL in .env
2. Enable replica_drill_v1 flag
3. Run Stage-6 regression on erp-api → confirm no regression
4. Run 10-thread flood on app-api → confirm reads go to replica
5. Kill replica → confirm fallback to primary (db_read = db)
6. Measure ERP p95 during replica ON vs OFF

## Failover Design (already implemented)
```python
# deps.py line 80:
db_read = db  # fallback to primary when no replica configured
```
This means even if replica_drill_v1 is ENABLED but READ_REPLICA_URL is empty,
all reads go to primary. Zero-risk failover by design.
