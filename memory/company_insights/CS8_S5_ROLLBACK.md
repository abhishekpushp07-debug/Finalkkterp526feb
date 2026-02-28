# CS8-S5 Rollback Playbook

## 1-Step Revert
To fully rollback CS8-S5 registry freeze:

### Option A: Disable Flag (Recommended — Zero Risk)
```
In /app/backend/feature_flags.py:
Change: "FF_DASH_INSIGHTS_REGISTRY_V1": ("ENABLED", ...)
To:     "FF_DASH_INSIGHTS_REGISTRY_V1": ("DISABLED", ...)
```
Effect: Registry endpoint returns `{"error": "FF_DASH_INSIGHTS_REGISTRY_V1 is DISABLED"}`.
No compute load. No data leak. Frontend falls back gracefully.

### Option B: Revert Code
If the `_CATALOG_V1` constant or registry endpoint changes need full removal:
1. Revert `company_insights.py` to previous version (git revert).
2. The `_BASE_SPEC` will return to the shorter 22-entry kpi_catalog.
3. No other files are affected.

## Impact Assessment
- **insights_v1** compute endpoint: ZERO impact (no code touched).
- **insights_registry_v1**: Returns to pre-S5 shape (no catalog_v1 field).
- **Frontend**: CompanyInsightsPage does NOT depend on registry; it reads from insights_v1 only.
- **DB**: Zero writes, zero schema changes.
