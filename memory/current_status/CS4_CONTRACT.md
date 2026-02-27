# CS4 — Contract Registry Endpoint

## Freeze Statement
**Read-only contract registry. ZERO changes to compute_partb_site_table, summary_v1, or current_status_v1.**

## Endpoint
```
GET /api/dashboard/company-report/current_status_contract_v1
```

## Feature Flag
- Name: `FF_DASH_CURRENT_STATUS_CONTRACT_V1`
- Default: `DISABLED`
- Location: `backend/feature_flags.py`

## Flag Behavior

### DISABLED (default)
```json
{"error": "FF_DASH_CURRENT_STATUS_CONTRACT_V1 is DISABLED", "version": "current_status_contract_v1"}
```

### ENABLED
Returns full contract JSON with:
- `version`: "current_status_contract_v1"
- `applies_to`: "current_status_v1"
- `alias_of`: "summary_v1"
- `canonical_compute`: "compute_partb_site_table(company_id, from_date, to_date, site_ids)"
- `endpoints`: 3 endpoint paths (current_status, summary, drilldown)
- `fields.site_row_fields`: 12 monetary/derived fields
- `fields.company_totals_fields`: 11 fields (10 monetary + active_sites)
- `fields.derived_fields`: 1 entry (status_value with formula)
- `fields.context_fields`: 3 (site_id, site_name, is_office)
- `fields.counts_fields`: 5 (counts.bills, counts.payments, etc.)
- `drilldown.allowed_fields`: 13 fields (exact DRILLDOWN_FIELD_ENUM)
- `drilldown.field_mapping_notes`: 13 human-readable descriptions
- `change_policy`: 4 governance rules (add, deprecate, formula, client visibility)
- `meta.computed_at`: ISO8601 UTC timestamp

## Change Policy (Governance)
1. **add_field_rule**: "Registry-first additive-only in v1"
2. **deprecate_rule**: "Deprecate in v1, remove only in v2/v3"
3. **formula_change_rule**: "FORBIDDEN in v1; must be v2 compute + v2 endpoint"
4. **client_visibility_rule**: "Future: tag fields for erp/app if needed"

## Security
- JWT required (401 without token)
- Tenant isolation via `get_current_user`
- Cache headers: no-store, no-cache, must-revalidate + Vary: Authorization, Cookie, X-Client

## Performance
- Zero DB queries (static response)
- No compute_partb_site_table call

## Files Changed
1. `backend/feature_flags.py` — added `FF_DASH_CURRENT_STATUS_CONTRACT_V1`
2. `backend/routers/dashboard_widgets.py` — added `current_status_contract_v1` endpoint

## Date
2026-02-27
