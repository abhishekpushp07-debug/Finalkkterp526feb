# CS5-S1 — Current Status UI Registry Contract

## Freeze Statement
**Read-only UI registry. ZERO formula changes. ZERO DB queries. compute_partb_site_table() untouched.**

## Endpoint
```
GET /api/dashboard/company-report/current_status_registry_v1
```

## Feature Flag
- Name: `FF_DASH_CURRENT_STATUS_REGISTRY_V1`
- Default: `DISABLED`

## Response (flag ON)
```json
{
  "version": "current_status_registry_v1",
  "base_spec_hash": "sha256:<hex>",
  "effective_spec_hash": "sha256:<hex>",
  "override_present": false,
  "base_spec": { card, filters_ui, sections, fields },
  "effective_spec": { same as base in S1 },
  "change_policy": { allowed_without_version_bump, requires_new_version, hard_blocked, enforcement_rule },
  "meta": { "computed_at": "ISO8601", "db_queries": 0 }
}
```

## base_spec Content
- **card**: id=current_status, title="Current Status", subtitle="Site Summary · Drilldown", icon=ActivityPulse
- **filters_ui**: allowed=[site_id, from_date, to_date], defaults={all, FY_START, TODAY}
- **sections**: 2 (company_card: 10 fields, site_cards: 10 fields)
- **fields**: 14 total
  - 9 clickable with drilldown_key mapping (money format)
  - 1 non-clickable money field (status_value, derived)
  - 4 context fields (transfer_sent, transfer_received, is_office, counts)

## Hash Rules
- `json.dumps(obj, sort_keys=True, separators=(",",":"))` → UTF-8 bytes → SHA-256
- Prefix: `sha256:`
- In S1: base_spec_hash == effective_spec_hash (no overrides)

## change_policy
- **allowed_without_version_bump**: rename labels, reorder, icons, hide/show, regroup, add UI-only fields
- **requires_new_version**: formula change, new computed field, DB change, meaning change, drilldown semantics
- **hard_blocked**: tenant IDs, collection names, public caching
- **enforcement_rule**: canonical field divergence → FAIL + rollback

## Security
- JWT required (401 without token)
- Cache: no-store, no-cache, must-revalidate + Vary: Authorization, Cookie, X-Client
- ZERO tenant data in response

## Files Changed
1. `backend/feature_flags.py` — added `FF_DASH_CURRENT_STATUS_REGISTRY_V1`
2. `backend/routers/dashboard_widgets.py` — added `_BASE_SPEC`, `_CHANGE_POLICY`, `_spec_hash()`, `current_status_registry_v1` endpoint, `import json`

## Date
2026-02-27
