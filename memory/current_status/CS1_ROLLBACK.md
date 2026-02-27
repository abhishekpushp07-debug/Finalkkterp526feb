# CS1 — Rollback Instructions

## 1-Line Rollback

In `backend/feature_flags.py`, set:

```python
"FF_DASH_CURRENT_STATUS_V1": ("DISABLED", ...)
```

This is already the default. If the flag was enabled and needs rollback:
- Change `"ENABLED"` back to `"DISABLED"` in the FLAG_REGISTRY entry.
- Hot reload picks it up automatically. No restart needed.

## Effect
- `/api/dashboard/company-report/current_status_v1` returns `{"error": "FF_DASH_CURRENT_STATUS_V1 is DISABLED", "version": "current_status_v1"}`
- `summary_v1` is completely unaffected (separate flag, separate code path)
- Zero impact on any existing functionality

## Nuclear Rollback (if needed)
Delete the `current_status_v1` endpoint function from `dashboard_widgets.py` and remove the flag entry.
No other code depends on it.
