# S-KPI1 Schema Specification — 4 Pending KPIs

## Overview
This document defines the canonical schema fields required to unblock 4 currently-null KPIs (#31, #34, #35, #37) in the Company Insights dashboard.

---

## Field Definitions

### 1. `bills.retention_amount` (NEW)
| Attribute | Value |
|-----------|-------|
| Collection | `bills` |
| Field name | `retention_amount` |
| Type | `Number` (float) |
| Default | `0` |
| Nullable | No (default 0 for backward compat) |
| Unit | INR |
| Purpose | Amount held back from bill as retention/security deduction |
| Population | User-entered at bill create/edit time |
| Validation | `>= 0`, `<= grand_total` |
| Affects KPI | #31 `retention_money` = `SUM(bills.retention_amount)` |

### 2. `bills.due_date` (EXISTING — already in schema)
| Attribute | Value |
|-----------|-------|
| Collection | `bills` |
| Field name | `due_date` |
| Type | `String` (YYYY-MM-DD) |
| Default | `null` (nullable) |
| Current state | Field exists in BillCreate model + stored in DB. Most bills have `null`. |
| Population | User-entered explicit date at bill create/edit. Already supported in `transactions.py:77` as `Optional[str]`. |
| Validation | Must be valid ISO date if provided; should be >= bill_date |
| Affects KPIs | #35 `overdue_bills_count`, #37 `overdue_amount` |

### 3. `parties.security_deposit_amount` (NEW)
| Attribute | Value |
|-----------|-------|
| Collection | `parties` |
| Field name | `security_deposit_amount` |
| Type | `Number` (float) |
| Default | `0` |
| Nullable | No (default 0 for backward compat) |
| Unit | INR |
| Purpose | Security deposit amount maintained at party profile level |
| Population | Manual entry on party create/edit |
| Validation | `>= 0` |
| Affects KPI | #34 `security_deposit` = `SUM(parties.security_deposit_amount)` |

### 4. Outstanding Calculation for Overdue KPIs (NO NEW FIELD)
| Attribute | Value |
|-----------|-------|
| Depends on | `bills.due_date` (exists) + `payments.bill_references` (exists) |
| Computation | `outstanding = bill.grand_total - SUM(payments where bill_id in bill_references)` |
| Decision | Compute at query time from payments collection. No denormalized `paid_amount` on bills. |
| Rationale | Keeps single source of truth in payments. Avoids sync issues. Query is efficient with proper indexing. |
| Affects KPIs | #35 `overdue_bills_count` = `count(bills WHERE due_date < today AND outstanding > 0)`, #37 `overdue_amount` = `SUM(outstanding WHERE due_date < today AND outstanding > 0)` |

---

## Summary Table

| # | KPI | Field(s) Needed | Status | Action |
|---|-----|-----------------|--------|--------|
| 31 | retention_money | `bills.retention_amount` | NEW | Add field + UI input |
| 34 | security_deposit | `parties.security_deposit_amount` | NEW | Add field + UI input |
| 35 | overdue_bills_count | `bills.due_date` + payments lookup | EXISTS + EXISTS | Populate due_date in UI |
| 37 | overdue_amount | `bills.due_date` + payments lookup | EXISTS + EXISTS | Populate due_date in UI |

## Backward Compatibility
- All new fields have defaults (0 for numbers, null for dates)
- Existing documents remain valid — no migration needed for old docs
- KPI formulas return 0 (not null) once fields default to 0
- No breaking changes to any existing endpoint response shape
