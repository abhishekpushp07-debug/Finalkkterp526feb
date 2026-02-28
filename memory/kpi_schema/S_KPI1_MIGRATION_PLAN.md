# S-KPI1 Migration Plan — 4 Pending KPIs

## Phase 1: Schema Additions (S-KPI2 — next stage)

### Step 1A: Add `retention_amount` to Bill Model
- File: `backend/routers/transactions.py`
- Add `retention_amount: float = 0` to `BillCreate` Pydantic model
- Include in bill creation dict and update dict
- UI: Add optional "Retention Amount" input field on bill form
- Flag: `FF_BILL_RETENTION_AMOUNT` (default OFF)

### Step 1B: Add `security_deposit_amount` to Party Model
- File: `backend/routers/parties.py` (or equivalent)
- Add `security_deposit_amount: float = 0` to PartyCreate/PartyUpdate model
- Include in party creation dict and update dict
- UI: Add optional "Security Deposit" input field on party profile form
- Flag: `FF_PARTY_SECURITY_DEPOSIT` (default OFF)

### Step 1C: Validate `due_date` population strategy
- `due_date` already exists in schema (`transactions.py:77`)
- No model change needed
- UI: Ensure bill form prominently shows due_date input (may need frontend adjustment)
- Backfill: For existing bills without due_date, leave as null (KPI gracefully handles null)

## Phase 2: Backfill Existing Documents (optional, low priority)

### Option A: Lazy Migration (Recommended)
- New docs get fields automatically via defaults
- Old docs without fields: KPI queries use `$ifNull` or `$cond` with default 0
- No downtime, no batch job needed

### Option B: Batch Migration (if needed later)
```python
# One-time idempotent migration script
db.bills.update_many(
    {"retention_amount": {"$exists": False}},
    {"$set": {"retention_amount": 0}}
)
db.parties.update_many(
    {"security_deposit_amount": {"$exists": False}},
    {"$set": {"security_deposit_amount": 0}}
)
```
- Safe: only adds missing fields with default 0
- Idempotent: running twice is safe
- Rollback: `$unset` the fields

## Phase 3: KPI Logic Update (S-KPI3 — after schema additions)

### KPI #31: retention_money
```
SUM(bills.retention_amount WHERE company_id = X AND bill_date BETWEEN from_date AND to_date)
```

### KPI #34: security_deposit
```
SUM(parties.security_deposit_amount WHERE company_id = X AND status = 'active')
```

### KPI #35: overdue_bills_count
```
COUNT(bills WHERE company_id = X AND due_date < today AND due_date IS NOT NULL
      AND outstanding(bill) > 0)
```

### KPI #37: overdue_amount
```
SUM(outstanding(bill) WHERE company_id = X AND due_date < today AND due_date IS NOT NULL
    AND outstanding(bill) > 0)
WHERE outstanding(bill) = bill.grand_total - SUM(payments linked to bill)
```

## Indexes Required
```
bills: {company_id: 1, due_date: 1}         -- for overdue queries
bills: {company_id: 1, retention_amount: 1}  -- for retention sum
parties: {company_id: 1, security_deposit_amount: 1}  -- for deposit sum
```

## Rollback
- Phase 1: Disable feature flags → fields stop being collected. Old data unaffected.
- Phase 2: `$unset` migration (safe, idempotent)
- Phase 3: Disable KPI-specific flags → KPIs revert to null
