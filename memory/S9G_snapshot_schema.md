# S9G — Snapshot Schema

## Collections
- `report_snapshots_daily_v1`: Daily granularity snapshots
- `report_snapshots_monthly_v1`: Monthly granularity snapshots

## Document Schema
```json
{
  "id": "snap_<type>_co_<cid8>_<period>_<site|all>",
  "snap_type": "daily_financials|daily_challans|daily_outstanding|monthly_summary|monthly_party_dues",
  "version": 1,
  "company_id": "uuid",
  "site_id": "uuid or null",
  "period_start": "YYYY-MM-DD or YYYY-MM",
  "period_end": "YYYY-MM-DD or YYYY-MM-DD",
  "computed_at": "ISO8601",
  "checksum": "sha256 first 16 chars",
  "build_ms": 12.3,
  "payload": {
    "aggregated_metrics": "..."
  }
}
```

## Indexes Required
- `{company_id: 1, snap_type: 1, period_start: 1}` (unique lookup)
- `{id: 1}` (upsert key)