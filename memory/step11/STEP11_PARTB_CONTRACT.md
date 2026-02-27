# STEP11 — Summary KPI Card (Part-B) — Canonical Contract
# PATH: /app/memory/step11/STEP11_PARTB_CONTRACT.md

---

## Endpoints

### 1. Summary Card (NEW)
```
GET /api/dashboard/company-report/summary_v1
Feature Flag: FF_DASH_SUMMARY_V1 (default DISABLED)
Auth: Bearer token required (company_id derived from JWT, NEVER from query)
```

### 2. KPI Card Legacy (backward compat)
```
GET /api/dashboard/company-report/widget1_site_summary_v2
Feature Flag: FF_DASH_WIDGET1_V2 (default DISABLED)
```

### 3. Drilldown (existing, now with strict enum guard)
```
GET /api/simple-reports/company/partb-drilldown?site_id=X&field=Y
```

---

## Single Source of Truth

Both endpoints delegate to one canonical function:
```python
async def compute_partb_site_table(company_id, from_date, to_date, site_ids=None)
    -> (sites_list, company_totals, db_queries)
```
File: `backend/routers/dashboard_widgets.py`

---

## Input Filters

| Param | Type | Default | Behavior |
|-------|------|---------|----------|
| `site_id` | string | `"all"` | `"all"` = all active sites; specific ID = single site; invalid ID = empty result (0.0 totals) |
| `from_date` | YYYY-MM-DD | Current FY start (Apr 1) | Inclusive lower bound |
| `to_date` | YYYY-MM-DD | Today | Inclusive upper bound |
| `party_type` | string | null | **Accepted but NOT filtered.** Reserved for future use. Does not affect any calculation. |

---

## Response Shape (summary_v1)

```json
{
  "version": "summary_v1",
  "filters": {"site_id": "...", "from_date": "...", "to_date": "...", "party_type": null},
  "company_totals": {
    "total_bill_value": 0.0,
    "non_supplier_cost": 0.0,
    "other_cost": 0.0,
    "transfer_net_effect": 0.0,
    "total_cost": 0.0,
    "total_expense": 0.0,
    "gross_received": 0.0,
    "cheque_received": 0.0,
    "income_from_source": 0.0,
    "status_value": 0.0,
    "active_sites": 0
  },
  "site_table": [
    {
      "site_id": "uuid",
      "site_name": "string",
      "is_office": false,
      "total_bill_value": 0.0,
      "non_supplier_cost": 0.0,
      "other_cost": 0.0,
      "transfer_sent": 0.0,
      "transfer_received": 0.0,
      "transfer_net_effect": 0.0,
      "total_cost": 0.0,
      "total_expense": 0.0,
      "gross_received": 0.0,
      "cheque_received": 0.0,
      "income_from_source": 0.0,
      "status_value": 0.0,
      "counts": {"bills": 0, "payments": 0, "other_cost_entries": 0, "govt_receipts": 0, "transfers": 0}
    }
  ],
  "drilldown_fields": ["bg_amount", "bill_value", ...],
  "drilldown_base": "/api/simple-reports/company/partb-drilldown",
  "meta": {"computed_at": "ISO8601", "perf": {"time_ms": N, "db_queries": N}}
}
```

### Context-only fields (NOT computed, UI helper)
- `is_office`: boolean — identifies office site for display grouping
- `transfer_sent`: float — raw sent amount (before netting)
- `transfer_received`: float — raw received amount (before netting)
- `counts.*`: int — document counts per category (for UI badges)

These fields do NOT participate in any Data #1-#10 formula.

---

## Canonical Formulas (Data #1 — #10)

### Data #1: `total_bill_value`
```
SUM(bills.grand_total)          ← uses $ifNull(grand_total, total_amount) for bills
WHERE bill_type != "site_transfer_bill"                                    missing grand_total field
  AND company_id = {auth.company_id}
  AND site_id = X
  AND bill_date >= from_date AND bill_date <= to_date
```
**Fallback note:** `$ifNull["$grand_total", "$total_amount"]` is used to handle legacy bills that may not have `grand_total` field. This matches old Part-B behavior (line 1585: `b.get("grand_total", b.get("total_amount", 0))`).

### Data #2: `non_supplier_cost`
```
SUM(payments.amount)
WHERE party_type != "supplier"
  AND company_id = {auth.company_id}
  AND site_id = X
  AND payment_date >= from_date AND payment_date <= to_date
```

### Data #3: `other_cost`
```
other_cost = DK + Salary(allocated) + Wallet + P2 + BG
```
All sub-components are site-tagged (`site_id = X`):

| Sub-component | Collection | Date field | Date filtered? | Query |
|---------------|------------|------------|----------------|-------|
| Daily Kharch (DK) | `expenses` | `expense_date` | YES (DB-level) | `expense_type != "salary"` |
| Salary (allocated) | `salary_payments` → `salary_staff.site_allocations` | `payment_date` | YES (DB-level) | Distributed by `allocation_pct / total_pct` per staff |
| Wallet (Roznamcha) | `roznamcha_expenses` | `entry_date` OR `expense_date` | YES (Python-level) | In-memory filter after fetch |
| P2 Commission | `p2_deals` | **NONE** | **NO** | Matches old Part-B (line 1506). P2 deals are not date-filtered — all deals for the company are included. |
| BG Charges | `bg_expenses` | `expense_date` | YES (DB-level) | Site-tagged BG charges |

**P2 Commission date filter stance:**
Old Part-B code (`reports_simple.py:1506`) uses `p2_q = {"company_id": cid}` with NO date filter. New code matches this exactly. This is canonical behavior. If date filtering is desired in the future, it must be applied to BOTH old and new simultaneously.

**Wallet/Roznamcha date filter stance:**
Date filtering is done in Python (`if edate < df or edate > dt: continue`) rather than DB-level `$match`. This matches old Part-B behavior. The collection does not have a consistent single date field (some docs use `entry_date`, some `expense_date`), requiring the OR logic in Python. Performance impact: negligible for typical volumes (<50K docs per company).

### Data #4: `transfer_net_effect`
```
transfer_net_effect = SUM(sent) - SUM(received)
FROM site_transfers_v2
WHERE company_id = {auth.company_id}
  AND transfer_date >= from_date AND transfer_date <= to_date
  AND status = "completed"                    ← WORLD-BEST IMPROVEMENT
  AND (source_site_id = X OR destination_site_id = X)
```
- `sent` = total_amount WHERE source_site_id = X (outgoing from this site)
- `received` = total_amount WHERE destination_site_id = X (incoming to this site)

**Transfer status filter stance:**
Old Part-B (`reports_simple.py:1512`) has NO status filter. New code adds `status = "completed"` as a world-best safety improvement to prevent draft/cancelled transfer leak. Parity holds because all existing transfer documents in DB are `status = "completed"`. If a non-completed transfer is ever inserted, old Part-B would count it (legacy bug), new code would correctly exclude it.

### Data #5: `total_cost` (derived)
```
total_cost = non_supplier_cost + other_cost
           = Data #2 + Data #3
```

### Data #6: `gross_received`
```
SUM(govt_receipts.gross_amount)
WHERE company_id = {auth.company_id}
  AND site_id = X
  AND receipt_date >= from_date AND receipt_date <= to_date
```

### Data #7: `cheque_received`
```
SUM(govt_receipts.net_amount)
WHERE company_id = {auth.company_id}
  AND site_id = X
  AND receipt_date >= from_date AND receipt_date <= to_date
```

### Data #8: `income_from_source`
```
SUM(other_income.total_amount)
WHERE company_id = {auth.company_id}
  AND site_id = X
  AND income_date >= from_date AND income_date <= to_date
```

### Data #9: `status_value` (derived — NO drilldown)
```
If transfer_net_effect >= 0:
    status_value = (cheque_received + income_from_source + transfer_net_effect) - total_expense
If transfer_net_effect < 0:
    status_value = (cheque_received + income_from_source) - (total_expense + ABS(transfer_net_effect))
```
Both branches are mathematically equivalent to:
```
status_value = cheque_received + income_from_source + transfer_net_effect - total_expense
```
The if/else form is preserved for readability and to match old Part-B (lines 1622-1630).

**status_value has NO drilldown** — it is a derived field computed from #7 + #8 + #4 - #10.

### Data #10: `total_expense` (derived)
```
total_expense = total_bill_value + total_cost
              = Data #1 + Data #5
```

---

## Company Totals Computation Method

```
company_totals[field] = SUM(site_row[field]) for all included sites
```

This is a **sum of per-site rounded values**, then `round(float(sum), 2)`.

**Rounding drift stance:** Old Part-B (`reports_simple.py:1632-1660`) uses the identical method — accumulating per-site rounded values, then rounding the total. New code matches exactly. Maximum theoretical drift: ±0.01 per field per 100 sites. For parity, this method is LOCKED.

---

## Sorting

Sites sorted by: `(is_office ASC, name ASC)`
- Non-office sites first, alphabetically by name
- Office site(s) last

---

## Rounding

All monetary fields: `round(x, 2)` — 2 decimal places.

---

## Type Stability

| Field category | Type guarantee |
|----------------|---------------|
| `company_totals` monetary fields | Always `float` (0.0 for empty, never None) |
| `company_totals.active_sites` | Always `int` |
| `site_table[].site_id` | `string` (UUID) |
| `site_table[].site_name` | `string` |
| `site_table[].is_office` | `bool` |
| `site_table[]` monetary fields | `float` (round 2) |
| `site_table[].counts.*` | `int` |

---

## Drilldown Field Enum

### Total: 13 fields = 9 Part-B drillable + 4 Company KPI

**9 Part-B drillable fields** (Data #1-#10, minus #9 status_value which has no drilldown):

| # | Drilldown key | Maps to | Source table + filters |
|---|---------------|---------|----------------------|
| 1 | `bill_value` | Data #1 total_bill_value | `bills` WHERE bill_type != site_transfer_bill, grand_total, date-filtered |
| 2 | `non_supplier_cost` | Data #2 | `payments` WHERE party_type != supplier, date-filtered |
| 3 | `other_cost` | Data #3 | Category breakdown: DK + Salary + Wallet + P2 + BG (all site-tagged) |
| 4 | `transfer_net` | Data #4 transfer_net_effect | `site_transfers_v2` transfer list with from/to/amount, status=completed |
| 5 | `total_cost` | Data #5 | Combined: payments (non-supplier) + other expenses |
| 6 | `gross_received` | Data #6 | `govt_receipts.gross_amount`, date-filtered |
| 7 | `cheque_received` | Data #7 | `govt_receipts.net_amount`, date-filtered |
| 8 | `income_from_source` | Data #8 | `other_income.total_amount`, date-filtered, by source |
| 9 | `total_expense` | Data #10 | Combined: bills + payments + expenses |

**`status_value` (Data #9): NO drilldown.** It is a derived field.

**4 Company KPI drilldown fields** (not Part-B per-site computed, but company-level KPIs that exist in the drilldown handler):

| # | Drilldown key | Source | Filters |
|---|---------------|--------|---------|
| 10 | `retention_money` | `govt_receipts.retention_deduction` | Company-wide, date-filtered |
| 11 | `p2_receivables` | `p2_deals` pending amounts | Company-wide |
| 12 | `bg_amount` | `bg_master.bg_amount` WHERE status=ACTIVE | Company-wide |
| 13 | `interest_accrued` | `loan_schedule_v2.interest_due_final` | Company-wide, FY-filtered |

**Unknown field → rejected:**
```json
{"error": "Invalid drilldown field: 'XYZ'. Allowed: [sorted list]", "rows": [], "count": 0}
```

---

## Query Budget & Caps

### DB Queries: 12 (fixed, not proportional to site count)

| # | Query | Collection | Type | Cap |
|---|-------|-----------|------|-----|
| 1 | Sites list | `sites` | find | to_list(500) |
| 2 | Bills aggregate | `bills` | aggregate $group | to_list(500) |
| 3 | Payments aggregate | `payments` | aggregate $group | to_list(500) |
| 4 | DK aggregate | `expenses` | aggregate $group | to_list(500) |
| 5 | Salary payments | `salary_payments` | find | to_list(10000) |
| 6 | Staff allocations | `salary_staff` | find | to_list(500) |
| 7 | Roznamcha entries | `roznamcha_expenses` | find | to_list(50000) |
| 8 | P2 aggregate | `p2_deals` | aggregate $group | to_list(500) |
| 9 | BG aggregate | `bg_expenses` | aggregate $group | to_list(500) |
| 10 | Transfers | `site_transfers_v2` | find | to_list(5000) |
| 11 | Receipts aggregate | `govt_receipts` | aggregate $group | to_list(500) |
| 12 | Other income aggregate | `other_income` | aggregate $group | to_list(500) |

**Note:** Query 6 (staff allocations) is conditional — only executes if salary payments exist. Actual queries may be 11 if no salary data.

### to_list() Caps (Truncation Risk)

| Collection | Cap | Risk | Mitigation |
|-----------|-----|------|------------|
| `sites` | 500 | None — max sites per company is ~50 | Safe |
| `salary_payments` | 10,000 | Low — would require 10K salary payments in a single FY | Safe for typical ERP |
| `salary_staff` | 500 | Low — would require 500 staff per company | Safe for typical ERP |
| `roznamcha_expenses` | 50,000 | Medium — high-volume companies could exceed | Monitor; add pagination in future if needed |
| `site_transfers_v2` | 5,000 | Low — would require 5K transfers per FY | Safe |

**If any cap is exceeded:** Data will be silently truncated. For world-best, these caps should be monitored and raised if needed. Currently matches old Part-B behavior (which uses similar or identical caps).

---

## Rollback

| Flag | Default | Rollback action |
|------|---------|----------------|
| `FF_DASH_SUMMARY_V1` | DISABLED | Set → DISABLED (endpoint returns error, 0 DB queries) |
| `FF_DASH_WIDGET1_V2` | DISABLED | Set → DISABLED (endpoint returns error, 0 DB queries) |

Old endpoint (`/api/simple-reports/company/detailed-analysis`) is NEVER modified. Zero lines changed. Always available.
