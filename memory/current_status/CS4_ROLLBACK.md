# CS4 — Rollback Instructions

## 1-Line Rollback

In `backend/feature_flags.py`, set:

```python
"FF_DASH_CURRENT_STATUS_CONTRACT_V1": ("DISABLED", ...)
```

This is already the default. Hot reload picks it up immediately.

## Effect
- `/api/dashboard/company-report/current_status_contract_v1` returns:
  `{"error": "FF_DASH_CURRENT_STATUS_CONTRACT_V1 is DISABLED", "version": "current_status_contract_v1"}`
- `summary_v1` and `current_status_v1` are completely unaffected (separate code paths)
- Zero impact on any existing functionality — endpoint is read-only with zero DB queries

## Nuclear Rollback
Delete the `current_status_contract_v1` function from `dashboard_widgets.py` and remove the flag entry.
No other code depends on it.
