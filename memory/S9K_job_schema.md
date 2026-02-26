# S9K — Job Schema

## Collection: `report_jobs_v1`

```json
{
  "job_id": "uuid[:12]",
  "type": "snapshot_export|...",
  "params": {
    "date": "2026-01-15",
    "snap_type": "daily_financials"
  },
  "params_hash": "sha256[:16]",
  "company_id": "uuid",
  "status": "pending|running|done|failed",
  "progress": "0-100",
  "created_at": "ISO8601",
  "created_by": "user_id",
  "started_at": "ISO8601|null",
  "done_at": "ISO8601|null",
  "result_path": "/app/backend/exports/job_xxx.json|null",
  "error": "string|null"
}
```

## Dedup
- Same params_hash within 5 min TTL returns existing job
- Prevents duplicate heavy computation

## Rate Limits
- MAX_CONCURRENT_JOBS = 2
- JOB_TIMEOUT_SECONDS = 120
- Feature flag: report_job_v1 (default DISABLED)