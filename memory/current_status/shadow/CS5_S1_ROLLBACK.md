# CS5-S1 — Rollback Instructions

## 1-Line Rollback

In `backend/feature_flags.py`, set:
```python
"FF_DASH_CURRENT_STATUS_REGISTRY_V1": ("DISABLED", ...)
```
This is already the default. Hot reload immediate.

## Effect
- Endpoint returns `{"error": "FF_DASH_CURRENT_STATUS_REGISTRY_V1 is DISABLED", "version": "current_status_registry_v1"}`
- All existing endpoints (summary_v1, current_status_v1, contract_v1) completely unaffected
- ZERO DB impact (endpoint makes zero queries even when enabled)

## Nuclear Rollback
Delete `_BASE_SPEC`, `_CHANGE_POLICY`, `_spec_hash()`, and the endpoint function.
Remove flag entry. No other code depends on it.
