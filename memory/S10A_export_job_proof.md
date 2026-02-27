# S10A — Export Job Proof

## Test: Create Export Job
```
POST /api/report/company/v1/export
Body: {"from_date":"2026-01-01","to_date":"2026-03-01"}
```

### Response
```json
{
  "filters_hash": "e20b779c9f259400",
  "dedup": false,
  "job": {
    "job_id": "8fe2f3f0-91c",
    "type": "company_report_export",
    "params_hash": "2fd742621ea16530",
    "status": "pending",
    "progress": 0,
    "created_at": "2026-02-27T03:44:35.583214+00:00"
  }
}
```

## Test: Dedup (Same Request)
```
POST /api/report/company/v1/export (same body)
```

### Response
```json
{
  "filters_hash": "e20b779c9f259400",
  "dedup": true,
  "job": {
    "job_id": "8fe2f3f0-91c",
    "status": "pending"
  }
}
```

**Dedup works**: Same params_hash within 5 min TTL returns existing job.
Same job_id returned — no duplicate computation.

## Feature Flag
- `report_job_v1` must be ENABLED for export to work
- When DISABLED: returns `{"skipped": true, "reason": "report_job_v1 flag is DISABLED"}`
