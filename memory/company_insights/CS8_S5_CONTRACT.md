# CS8-S5 Contract: insights_registry_v1 Frozen Catalog
# Date: 2026-02-28
# Status: FROZEN

## Endpoint
`GET /api/dashboard/company-insights/insights_registry_v1`

## Auth
- Requires valid JWT token in `Authorization: Bearer <token>` header.
- Returns 401 without token.
- Tenant-isolated via `user.company_id` (although no DB queries).

## Flag Gate
- `FF_DASH_INSIGHTS_REGISTRY_V1` must be ENABLED.
- When DISABLED: returns `{"error": "FF_DASH_INSIGHTS_REGISTRY_V1 is DISABLED"}`.

## Response Schema
```json
{
  "version": "v1",
  "base_spec": {
    "spec_version": "1.0.0",
    "tabs": ["financial", "operational", "adhoc"],
    "sections": [ {key, tab, title, order} x 6 ],
    "kpi_catalog": [ {kpi_key, label, format, section, order, click_rule} x 41 ]
  },
  "catalog_v1": [
    {
      "id": 1..41,
      "kpi_key": "string (unique)",
      "label": "string",
      "tab": "financial|operational|adhoc",
      "section": "financial_summary|financial_kpis|operational_summary|operational_kpis|adhoc_summary|adhoc_kpis",
      "format": "money|count|percent|days|text",
      "unit": "INR|#|%|days|text|INR/mo",
      "card_order": int,
      "definition": "string (WHAT IS THIS)",
      "formula_text": "string (for modal display)",
      "compute_source": "partb_wrapper|insights_own_query|derived_only",
      "filter_matrix": {
        "from_to": "apply|ignore|derived|na|tbd",
        "site_id": "apply|ignore|derived|na|tbd",
        "party_type": "apply|ignore|derived|na|tbd"
      },
      "status_semantics": "string (P0-locked include/exclude rules)",
      "parity_map": {
        "target": "S10A KPI#X label | null",
        "rule": "MUST|SHOULD|INSIGHTS_ONLY",
        "note": "string"
      },
      "theme": {
        "theme_key": "string (color family)",
        "category_label": "string (badge text)",
        "category_icon": "string (lucide icon name)",
        "badge_color": "#hex",
        "accent_color": "#hex"
      },
      "drilldown": null | {"type": "drilldown", "source": "string"},
      "tap_label": "string"
    }
  ],
  "catalog_stats": {
    "total_kpis": 41,
    "ids": [1..41],
    "tabs": ["adhoc", "financial", "operational"],
    "sections": [...6 unique],
    "compute_sources": ["derived_only", "insights_own_query", "partb_wrapper"],
    "by_tab": {"financial": 13, "operational": 17, "adhoc": 11},
    "by_section": {...}
  },
  "hashes": {
    "base_spec_sha256": "sha256:...",
    "catalog_v1_sha256": "sha256:...",
    "change_policy_sha256": "sha256:..."
  },
  "change_policy": {
    "ui_only_changes_allowed": true,
    "kpi_add_delete_rename_regroup_allowed_via_registry": true,
    "formula_change_requires_new_version": true,
    "proof_gates": ["flag_off_by_default", "rollback", "parity", "golden_diff", "staged_rollout"],
    "v1_contract_stable": true
  },
  "meta": {"db_queries": 0, "computed_at": "ISO8601"}
}
```

## Key Invariants
- `meta.db_queries` MUST be exactly 0.
- `catalog_v1` MUST contain exactly 41 entries with unique ids 1..41 and unique kpi_keys.
- Tabs count: financial=13, operational=17, adhoc=11.
- Sections: financial_summary=3, financial_kpis=10, operational_summary=8, operational_kpis=9, adhoc_summary=5, adhoc_kpis=6.
- `hashes` provide content integrity verification.
- `parity_map.rule` values: MUST (2 KPIs), SHOULD (9 KPIs), INSIGHTS_ONLY (30 KPIs).

## Backward Compatibility
- `base_spec` field is preserved unchanged for existing consumers.
- `catalog_v1` is a NEW field appended (no existing fields renamed/removed).
- `hashes` now includes `catalog_v1_sha256` in addition to existing hashes.
