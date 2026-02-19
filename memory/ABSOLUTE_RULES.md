# Site Pe ERP — ABSOLUTE RULES
> Version: 1.0 | Effective: December 2025
> These rules are NON-NEGOTIABLE. Any PR/change that violates them is REJECTED immediately.

---

## 🔒 RULE 0: FREEZE LIST — DO NOT TOUCH

The following modules are **production-frozen**. No internal logic changes allowed.
You may only READ their data (via existing APIs or DB collections).

| # | Module | Files | Frozen Collections |
|---|--------|-------|--------------------|
| F1 | Real Stock Status Report | `routers/real_stock_status.py` | `inventory_stock`, `stock_transactions` |
| F2 | Salary Module (v2) | `routers/salary_v2.py`, `routers/salary.py` | `salary_payments`, `salary_staff`, `salary_entries` |
| F3 | Site-to-Site Transfer Module | `routers/site_transfers.py` | `site_transfers_v2`, `site_transfer_bills` |
| F4 | P2 Module | `routers/p2.py` | `p2_deals` |
| F5 | Wallet / Roznamcha Module | `routers/roznamcha.py` | `roznamcha_expenses`, `roznamcha_transfers` |
| F6 | Bills Module (data entry) | `routers/transactions.py` (bills) | `bills`, `challans` |
| F7 | Payments Module (data entry) | `routers/transactions.py` (payments) | `payments` |
| F8 | Company Report on Dashboard | `pages/CompanyReportPage.js` (KPI logic) | — |
| F9 | Ledgers Module | `pages/LedgersPage.js` | — |
| F10 | Other Expenses Module | `routers/other_expenses.py` | `expenses` |
| F11 | Loan Module (v2) | `routers/loans.py` | `loans_v2`, `loan_payments_v2`, `loan_schedule_v2` |

### What "Frozen" Means
- ❌ No internal logic changes
- ❌ No collection schema changes
- ❌ No field renames
- ✅ You MAY read their data in reports
- ✅ You MAY fix UI-only bugs (CSS, labels) with explicit user approval
- ✅ You MAY add new endpoints in a SEPARATE file if needed

---

## 🎯 RULE 1: CANONICAL SOURCE — ALWAYS

> "Audited results MUST follow canonical source. Always."

All reports, KPIs, and calculations must use the canonical source defined in `/app/memory/canonical_logic.md`.

### The Golden Formula Chain
```
Revenue     = govt_receipts.net_amount + other_income.total_amount
Bills       = bills.grand_total WHERE bill_type != 'site_transfer_bill'
Salary      = salary_payments.amount (SALARY MODULE — NOT expenses)
Interest    = loan_schedule_v2.interest_due_final (LOAN MODULE — NOT interest_entries)
DK          = expenses.amount WHERE expense_type != 'salary'
BG Charges  = bg_expenses.amount (site-tagged)
Roznamcha   = roznamcha_expenses.amount
P2 Comm     = p2_deals.commission_amount

Gross Profit = Revenue - Bills - non_supplier_payments - DK
Net Profit   = Revenue - Bills - non_supplier_payments - DK - Salary - Interest - BG - Roznamcha - P2
```

### Banned Sources
| ❌ Wrong Source | ✅ Canonical Replacement | Reason |
|----------------|--------------------------|--------|
| `db.loans` | `db.loans_v2` | Legacy collection, orphaned |
| `db.interest_entries` | `db.loan_schedule_v2` | Orphaned, not in Loan Module |
| `expenses WHERE expense_type='salary'` | `salary_payments` | Salary Module is canonical |
| `bills.total_amount` | `bills.grand_total` | grand_total includes tax+charges |
| All bills (including transfer) | `bill_type != site_transfer_bill'` | Transfers are internal, not P&L |

---

## 🚩 RULE 2: FEATURE FLAGS — EVERY CHANGE

Every logic change in reports or calculations MUST be gated behind a feature flag.

### Implementation
Feature flags are stored in `/app/backend/feature_flags.py`.

```python
# Example usage in a report:
from feature_flags import flag_enabled

if flag_enabled('USE_CANONICAL_BILLS_ANALYSIS_V2', company_id=cid):
    # new logic
else:
    # old logic (fallback)
```

### Flag Naming Convention
```
{MODULE}_{CHANGE_TYPE}_V{VERSION}
Examples:
  BILLS_ANALYSIS_GRAND_TOTAL_V2
  OUTSTANDING_PAYABLES_WITH_OB_V2
  SUPPLIER_ANALYSIS_CANONICAL_V2
```

### Flag States
- `SHADOW` — runs new + old, logs diff, returns old result (safe testing)
- `CANARY` — enabled for 10% of requests
- `ENABLED` — fully on
- `DISABLED` — rollback state

---

## 🔄 RULE 3: ROLLBACK PROTOCOL

### Stable Tags
Before any batch of changes:
```bash
git tag -a stable-YYYYMMDD -m "Stable before <batch_name>"
```

### DB Backup Before Risky Changes
```bash
# Backup
mongodump --uri=$MONGO_URL --db=$DB_NAME --out=/app/backups/backup-YYYYMMDD/

# Restore
mongorestore --uri=$MONGO_URL --db=$DB_NAME /app/backups/backup-YYYYMMDD/$DB_NAME/
```

### Kill Switch
If anything breaks in production:
1. Set flag to `DISABLED` in `/app/backend/feature_flags.py`
2. Restart backend: `sudo supervisorctl restart backend`
3. No code revert needed (flags are the safety net)

---

## 📦 RULE 4: GOLDEN DATASET

### Fixture File Location
`/app/backend/tests/fixtures/golden_dataset.json`

### What It Contains
- 1 synthetic company (`GOLDEN_CO`) with known, deterministic numbers
- 3 sites, 5 suppliers, 2 lenders
- 12 months of bills, payments, receipts
- Salary, loans, BG charges — all with manually computed expected outputs

### Usage in Tests
```python
from tests.fixtures.loader import load_golden_dataset
# All report outputs must match golden_dataset.expected[report_name]
```

### Expected Outputs (canonical)
See `/app/backend/tests/fixtures/EXPECTED_OUTPUTS.md` for manually verified numbers.

---

## 📋 RULE 5: PR / CHANGE RULES

1. **Max batch size**: 10 reports per PR, or 1 module feature
2. **Every PR must include**:
   - Changelog entry
   - Proof pack (API output before/after)
   - Canonical source mapping for each changed report
   - Feature flag name + state
3. **Ambiguous reports**: Never guess. Ask user, 1-by-1.
4. **No silent changes**: If a number changes, document WHY.

---

## ⚡ RULE 6: TEST REQUIREMENTS

Before any report change is merged:

### Mandatory Tests
1. **Reconciliation test**: `total == sum(breakdown)` for every section
2. **Canonical match test**: `report_total == profit_engine output` for same filters
3. **Exclusion test**: `site_transfer_bill not in P&L totals`
4. **Regression E2E**: Open report → change filters → drilldown totals match
5. **Data contract test**: API response shape matches previous schema

### Test Files
- Backend: `/app/backend/tests/test_canonical_assertions.py`
- CI: `/app/backend/ci_pipeline.sh`

---

## 🗂 RULE 7: PHASE TRACKER

See `/app/memory/PHASE_TRACKER.md` for the 180-report audit phases.

No report is modified without being in the tracker with status: `AUDITED`.

---

## Summary Checklist (before every change)

```
[ ] Is the module in the FREEZE LIST? → STOP if yes
[ ] Does the change follow canonical source? → Fix if not
[ ] Is a feature flag created? → Create if not
[ ] Is the golden dataset test updated? → Update
[ ] Is the phase tracker updated? → Update
[ ] Is the proof pack ready? → Prepare
[ ] Is a rollback plan documented? → Document
```
