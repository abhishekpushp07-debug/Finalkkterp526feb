# S9M — Archive Plan

## Strategy: TTL + Scheduled Archive Job

### Phase 1: TTL Indexes (safe, automatic)
- `audit_logs`: TTL index on `created_at`, expire after 90 days
- `export_jobs`: TTL index on `created_at`, expire after 30 days (status=done only)
- `report_jobs_v1`: TTL index on `done_at`, expire after 30 days

### Phase 2: Archive Job (retention_v1 flag, DRY-RUN first)
- Runs nightly, moves docs > threshold to `<collection>_archive`
- DRY-RUN mode: logs what would be moved, doesn't actually move
- Feature flag: retention_v1 must be ENABLED

### Phase 3: Cold Storage (future)
- Monthly export of archive collections to JSON/BSON files
- Store in /app/backups/archive/

### Safety
- retention_v1 flag defaults to DISABLED
- DRY-RUN mode logs only, no data modification
- Rollback: disable flag → no more archiving