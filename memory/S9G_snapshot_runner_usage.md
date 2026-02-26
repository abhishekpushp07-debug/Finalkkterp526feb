# S9G — Snapshot Runner Usage

## CLI (internal admin command)

### Run all snapshots for a company on a date:
```python
from snapshot_engine import run_snapshots_for_company
await run_snapshots_for_company("company_id", "2026-01-15")
```

### Run specific snapshot types:
```python
await run_snapshots_for_company("company_id", "2026-01-15", types=["daily_financials"])
```

### Run all companies:
```python
from snapshot_engine import run_snapshots_all_companies
await run_snapshots_all_companies("2026-01-15")
```

### Admin API endpoint:
```
POST /api/admin/snapshots/run  (requires admin auth)
```

### Rate Limiting:
- 50ms pause between snapshot types per company
- 100ms pause between companies in bulk run
- Feature flag: snapshot_v1 must be ENABLED