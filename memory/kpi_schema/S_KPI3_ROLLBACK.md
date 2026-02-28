# S-KPI3 Rollback

## 1-Step Rollback
Disable flag: `FF_KPI_SCHEMA_BACKFILL_V1 → DISABLED`

## Revert Backfilled Data (if needed)
```javascript
// MongoDB shell commands to revert backfilled fields
db.bills.updateMany(
  {company_id: "<company_id>", retention_amount: 0.0},
  {$unset: {retention_amount: ""}}
)
db.parties.updateMany(
  {company_id: "<company_id>", security_deposit_amount: 0.0},
  {$unset: {security_deposit_amount: ""}}
)
// Note: due_date revert is destructive (removes auto-filled dates).
// Only revert if confirmed that due_date data was not user-entered.
db.bills.updateMany(
  {company_id: "<company_id>"},
  {$set: {due_date: null}}
)
```

## Full Code Revert
1. Remove `routers/kpi_schema_backfill.py`
2. Remove router registration from `server.py`
3. Remove flag entry from `feature_flags.py`

## Risk: LOW
- Backfill data is all defaults (0.0) or copies (due_date = bill_date)
- No computation depends on these yet (KPI logic update is next stage)
