# S8B — Index Migration Plan

## Change Summary
Removed all `create_index()` calls from `server.py` startup path (`@app.on_event("startup")`).

### Before (REMOVED):
```python
@app.on_event("startup")
async def create_kpi_indexes():
    await db.challans.create_index([("company_id", 1), ("challan_date", 1), ("site_id", 1)])
    await db.bills.create_index([("company_id", 1), ("bill_date", 1), ("site_id", 1)])
    # ... 9 total indexes on startup
```

### After:
No index creation on startup. All indexes managed by the migration script.

## Migration Script
**Path:** `/app/backend/tools/create_indexes.py`

### How to Run
```bash
cd /app/backend
python tools/create_indexes.py
```

### Features
- **Idempotent:** Checks existing indexes before creating (skips if already exists)
- **Non-blocking:** Uses `background=True` for all index builds
- **Safe:** Handles `IndexKeySpecsConflict` gracefully
- **Comprehensive:** Covers all 12 collections with 40+ indexes based on actual query patterns
- **Documented:** Each index has a comment explaining which query shape it serves

### When to Run
1. After initial deployment (one-time setup)
2. After adding new collections
3. After this STEP 8 update (to ensure new STEP 8 indexes are created)

### Collections Covered
- bills, challans, payments, expenses, parties, items
- bank_accounts, ledgers, govt_receipts, salary_entries
- site_transfers, loans, checking entries

## Verification
```bash
# Verify no startup index creation
grep -n "create_index" /app/backend/server.py
# Should return 0 lines

# Verify migration script exists and is idempotent
python /app/backend/tools/create_indexes.py
# Output shows CREATED/EXISTS for each index
```
