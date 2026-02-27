# CS1 — Current Status Alias Endpoint Contract

## Freeze Statement
**Alias only. No formula change. summary_v1 unchanged.**
`compute_partb_site_table()` is NOT modified. Zero logic change.

## Endpoint
```
GET /api/dashboard/company-report/current_status_v1
```

## Feature Flag
- Name: `FF_DASH_CURRENT_STATUS_V1`
- Default: `DISABLED`
- Location: `backend/feature_flags.py`

## Flag Behavior

### When DISABLED (default)
```json
{
  "error": "FF_DASH_CURRENT_STATUS_V1 is DISABLED",
  "version": "current_status_v1"
}
```

### When ENABLED
```json
{
  "version": "current_status_v1",
  "filters": {
    "site_id": "all",
    "from_date": "2025-04-01",
    "to_date": "2026-02-27",
    "party_type": null
  },
  "company_totals": { ... },
  "site_table": [ ... ],
  "drilldown_fields": ["bg_amount", "bill_value", ...],
  "drilldown_base": "/api/simple-reports/company/partb-drilldown",
  "meta": {
    "alias_of": "summary_v1",
    "computed_at": "2026-02-27T...",
    "perf": {"time_ms": N, "db_queries": 12}
  }
}
```

## Schema: Identical to summary_v1
- Same `company_totals` keys (11 fields)
- Same `site_table` shape (per-site rows with counts)
- Same `drilldown_fields` (13 enum values, sorted)
- Same `drilldown_base` path
- Only differences:
  - `version` = `"current_status_v1"` (instead of `"summary_v1"`)
  - `meta.alias_of` = `"summary_v1"` (additive, not in summary_v1)

## Query Params (same as summary_v1)
| Param | Type | Default |
|-------|------|---------|
| site_id | string | "all" |
| from_date | YYYY-MM-DD | FY start (Apr 1) |
| to_date | YYYY-MM-DD | Today UTC |
| party_type | string | null |

## Security
- JWT required (401 without token)
- Tenant isolation via `user["company_id"]` from JWT
- Cache headers: `private, no-store` + `Vary: Authorization, Cookie, X-Client`
- Middleware: `ServiceIsolationMiddleware` at `/api/dashboard/company-report/` path

## Performance
- Same query budget as summary_v1: 12 DB queries, ~6ms warm
- No N+1. Identical code path via `compute_partb_site_table()`.

## Files Changed
1. `backend/feature_flags.py` — added `FF_DASH_CURRENT_STATUS_V1`
2. `backend/routers/dashboard_widgets.py` — added `current_status_v1` endpoint

## Date
2026-02-27
