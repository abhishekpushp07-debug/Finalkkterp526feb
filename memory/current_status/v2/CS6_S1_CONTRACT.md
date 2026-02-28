# CS6-S1 Contract: Born-Versioned "Current Status v2" Skeleton

**Stage:** CS6-S1
**Date:** 2026-02-28
**Scope:** v2 endpoint + v2 contract registry (skeleton only, no formulas)
**v1 Status:** FROZEN FOREVER — zero changes

---

## Endpoints

### 1. GET /api/dashboard/company-report/current_status_v2
- **Flag:** FF_DASH_CURRENT_STATUS_V2 (default: DISABLED)
- **Auth:** Required (401 without token)
- **Headers:** Cache-Control: no-store, no-cache, must-revalidate | Vary: Authorization, Cookie, X-Client
- **DB Queries:** 0 (skeleton stage)

#### Response (flag OFF):
```json
{
  "error": "FF_DASH_CURRENT_STATUS_V2 is DISABLED",
  "version": "current_status_v2"
}
```

#### Response (flag ON):
```json
{
  "version": "v2",
  "company_totals": {},
  "site_table": [],
  "drilldown_fields": [],
  "drilldown_base": {},
  "meta": {
    "perf_ms": <number>,
    "db_queries": 0,
    "source": "current_status_v2",
    "flags": { "FF_DASH_CURRENT_STATUS_V2": true },
    "computed_at": "<ISO 8601>"
  }
}
```

### 2. GET /api/dashboard/company-report/current_status_contract_v2
- **Flag:** FF_DASH_CURRENT_STATUS_CONTRACT_V2 (default: DISABLED)
- **Auth:** Required (401 without token)
- **Headers:** Cache-Control: no-store, no-cache, must-revalidate | Vary: Authorization, Cookie, X-Client
- **DB Queries:** 0 (pure static JSON)

#### Response (flag ON):
```json
{
  "version": "v2",
  "base_spec": { "spec_version": "2.0.0", "card": {...}, "fields": [], "sections": [] },
  "hashes": {
    "base_spec_sha256": "sha256:5934d7...",
    "change_policy_sha256": "sha256:67a64a..."
  },
  "change_policy": {
    "ui_only_changes_allowed": true,
    "formula_change_requires_new_version": true,
    "proof_gates": ["flag_off_by_default", "rollback", "parity", "golden_diff", "staged_rollout"],
    "v1_is_frozen_forever": true
  },
  "meta": { "db_queries": 0, "computed_at": "<ISO 8601>" }
}
```

---

## Flag Rules
| Flag | Default | Purpose |
|------|---------|---------|
| FF_DASH_CURRENT_STATUS_V2 | DISABLED | Gates v2 data endpoint |
| FF_DASH_CURRENT_STATUS_CONTRACT_V2 | DISABLED | Gates v2 contract registry |

---

## Header Rules (enforced on both endpoints)
- `Cache-Control: no-store, no-cache, must-revalidate`
- `Vary: Authorization, Cookie, X-Client`
- Applied via FastAPI JSONResponse headers parameter
