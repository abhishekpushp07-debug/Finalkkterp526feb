# S10A — KPI Formula Book + API Reference
## Company Report v1 — Every KPI's Exact Formula, Source Fields, Pipeline & API

---

## GLOBAL FILTER (Applied to every query)

```python
# Base match (ALWAYS applied)
base = {"company_id": user.company_id}  # from JWT, never from query

# Optional filters
if site_id:    base["site_id"] = site_id
if party_type: base["party_type"] = party_type  # SEE CANONICAL RULE BELOW

# Date filter per collection:
bills:    {"bill_date":    {"$gte": from, "$lte": to}}
payments: {"payment_date": {"$gte": from, "$lte": to}}
expenses: {"expense_date": {"$gte": from, "$lte": to}}
challans: {"challan_date": {"$gte": from, "$lte": to}}
```

---

## CANONICAL RULE: party_type Filter Semantics (FROZEN)

**Status:** STRONG — This is a canonical rule. Any deviation requires a new version + proof.

### Data Reality (verified Feb 2026)
| Collection | `party_type` stored on doc? | `party_id` stored? |
|---|---|---|
| bills | YES | YES |
| payments | YES | YES |
| challans | YES | YES |
| expenses | NO | YES (often null) |

### Rule: Uniform Filter via allowed_party_ids
`party_type` filter MUST be applied uniformly across **bills + payments + challans + expenses**.
Even though bills/payments/challans store `party_type` directly, canonical implementation
MUST use **allowed_party_ids** from `parties` collection to avoid drift between collections.

```python
# CANONICAL party_type filter implementation
if party_type:
    allowed_ids = await db.parties.distinct(
        "id",
        {"company_id": cid, "party_type": party_type}
    )
    # Apply to ALL collections uniformly:
    bills_match["party_id"]    = {"$in": allowed_ids}
    payments_match["party_id"] = {"$in": allowed_ids}
    expenses_match["party_id"] = {"$in": allowed_ids}
    challans_match["party_id"] = {"$in": allowed_ids}
```

### Edge Cases
- Adds **+1 DB query** (`parties.distinct`) only when party_type filter is active.
- If `expenses.party_id` is null for a record, that record is **excluded** when party_type filter is active. This is explicit, not a bug.
- If a party's `party_type` changes in `parties` collection, the filter reflects the CURRENT type, not the type at time of bill/payment creation.

### Scope Boundaries (SUPER IMPORTANT)
| Module | party_type filter behavior |
|---|---|
| **S10A v1 (Company Report)** | party_type filter **APPLIES** — these are report endpoints |
| **Part-B / Current Status** | party_type filter **IGNORED** — documented, by design (line 626 dashboard_widgets.py) |
| **CS8 Insights** | If KPI wraps Part-B → party_type also ignored. If KPI uses own query → must follow this canonical rule. Each KPI must declare which source it follows. |

---

## CANONICAL RULE: site_id Filter Semantics (P0 LOCK — FROZEN)

### SITE_ID FILTER SEMANTICS (P0 LOCK)
All transactional collections are site-scoped. If `site_id` is provided, it MUST be applied uniformly:
`bills.site_id`, `payments.site_id`, `challans.site_id`, `expenses.site_id`.
No special allocation/ignore rules required.

```python
# CANONICAL site_id filter implementation
if site_id:
    bills_match["site_id"]    = site_id
    payments_match["site_id"] = site_id
    expenses_match["site_id"] = site_id
    challans_match["site_id"] = site_id
```

### OFFICE AS A SITE (P0 LOCK)
Each company has exactly one site with `is_office=true` (HQ/Office).
Office-level transactions use `site_id = OFFICE_SITE_UUID` (never null).
Therefore, selecting a construction site automatically excludes office transactions unless OFFICE is selected.

### Data Reality (verified Feb 2026)
| Collection | `site_id` field? | Coverage | Null records |
|---|---|---|---|
| bills | YES | 100% | 0 |
| payments | YES | 100% | 0 |
| challans | YES | 100% | 0 |
| expenses | YES | 100% (field in schema) | 0 |

### Site Schema
| Field | Value |
|---|---|
| `is_office` | boolean — exactly 1 per company is `true` |
| `site_id` type | UUID string — MUST always be non-null |
| Null migration | Any legacy null `site_id` records (if ever found) must be migrated to OFFICE site |

### Scope Boundaries (site_id)
| Module | site_id filter behavior |
|---|---|
| **S10A v1 (Company Report)** | site_id filter **APPLIES** — uniform across all 4 collections |
| **Part-B / Current Status** | site_id filter **APPLIES** (Part-B accepts site_ids param) |
| **CS8 Insights** | Currently no site_id filter. When added, must follow this canonical rule. |
| **is_office** | Site classification only. Filtering is purely by `site_id`, never by `is_office` boolean. |

---

## CANONICAL RULE: Document Status / Exclusion Rules (P0 LOCK — FROZEN)

### Per-Collection Inclusion/Exclusion (verified Feb 2026)

#### Bills
| Rule | Value | Notes |
|---|---|---|
| **Include** | ALL bills regardless of `checked_status` | checked_status = flagged, unchecked, checked — all count in totals |
| **Exclude** | `bill_type = "site_transfer_bill"` | Internal transfers are NOT real expenditure. Excluded in Part-B canonical (dashboard_widgets.py line 79). S10A reports MUST also exclude. |
| **No draft/cancelled/void** | `status` field not in use on bills collection | If future statuses (draft/cancelled/void) are introduced, they must be excluded by default + new flag + proof. |

#### Payments
| Rule | Value | Notes |
|---|---|---|
| **Include** | ALL payments regardless of `checked_status` | unchecked payments still represent real cash flow |
| **Reverse/Refund** | Not currently in data model | If reverse/refund `payment_type` is introduced in future, it must be SUBTRACTED (negative amount) not excluded. New flag + proof required. |

#### Expenses
| Rule | Value | Notes |
|---|---|---|
| **Include** | ALL expenses regardless of `checked_status` | Daily kharch entries — all count |
| **No party_type field** | Cannot filter by party_type directly | See party_type canonical rule above |

#### Challans
| Rule | Value | Notes |
|---|---|---|
| **Include (KPI #7 challans_total)** | `status != "converted"` — **only unbilled challans** | Converted challans already appear as bills. Including both = double-count. |
| **Statuses** | `submitted` = active unbilled, `office_edited` = modified unbilled, `converted` = now a bill | |
| **KPI #8 challans_count** | Same filter: exclude `converted` | Count of unbilled delivery notes only |

### Challan ↔ Bill Conversion Semantics (P0 LOCK)
**Rule chosen: Option A (Recommended)**
- `challans_total` and `challans_count` = **only unbilled challans** (status != "converted")
- Rationale: Converted challans become bills. Their grand_total is already counted in `bills_total`. Including both would double-count.
- UI implication: No overlap disclaimer needed since data is clean.
- Pipeline filter: `{"status": {"$ne": "converted"}}`

### site_transfer_bill Exclusion Scope
| Module | Excludes site_transfer_bill? |
|---|---|
| **Part-B / Current Status** | YES — `{"bill_type": {"$ne": "site_transfer_bill"}}` (line 79) |
| **S10A v1 reports** | YES — MUST exclude in all bill pipelines |
| **CS8 Insights** | YES for Part-B-wrapped KPIs (automatic). Own-query KPIs MUST also exclude. |

---

## CANONICAL RULE: Party Summary Ranking (P0 LOCK — FROZEN)

### Top 50 Rule
- **Sort key:** `party_billed DESC` (highest billed first)
- **Tie-breaker:** `party_id ASC` (stable ordering — same result on every call)
- **Limit:** 50 rows max
- **Include:** All party types unless `party_type` filter is active

### party_type Filter in Party Summary
- Bills and payments both store `party_type` directly on document.
- Party summary queries ONLY bills + payments (not expenses/challans).
- Therefore: **direct `$match: {"party_type": X}`** on both bills + payments pipelines is acceptable here.
- This is an exception to the general `allowed_party_ids` rule because party_summary doesn't touch expenses.
- If party_summary ever includes expenses → must switch to `allowed_party_ids` method.

---

## CANONICAL RULE: Site Comparison Sort + OFFICE Inclusion (P0 LOCK — FROZEN)

### Sort Rule
- **Sort key:** `(site_billed + site_expenses) DESC`
- **Tie-breaker:** `site_id ASC` (stable ordering)

### OFFICE Site Inclusion
- Default (no site_id filter): OFFICE site **included** in results if it has data
- With site_id filter: only selected site(s) returned
- OFFICE is a normal site row — no special UI treatment in site_comparison

---

## CANONICAL RULE: Monthly Trend Zero-Fill (P0 LOCK — FROZEN)

### Backend Responsibility
- Returns ONLY months that have data (no zero-fill)
- Month key format: `"YYYY-MM"` (first 7 chars of date field)
- Sorted ASC by month key

### Frontend Responsibility
- Must zero-fill missing months between FY start and current month for chart continuity
- IST FY months list: Apr (04) → Mar (03) of next year
- Missing month = `{billed: 0, paid: 0, expenses: 0, bill_count: 0}`
- This ensures no gaps in area/bar charts

### site_id Filter in Monthly Trend
- If `site_id` passed → ALL collection pipelines (bills, payments, expenses, challans) must include `{"site_id": site_id}` in `$match`
- Consistent with site_id canonical rule above

### Query Params
| Param | Type | Required | Default |
|-------|------|----------|---------|
| `from` | YYYY-MM-DD | No | FY start (Apr 1) |
| `to` | YYYY-MM-DD | No | Today IST |
| `site_id` | UUID | No | null (all sites) |
| `party_type` | enum | No | null (all) |
| `q` | string | No | null |

### KPIs Returned (9)

---

#### KPI 1: `bills_total` — Total Billed Amount
```
Formula: SUM(bills.grand_total) WHERE company_id AND bill_date IN [from, to]

MongoDB Pipeline:
db.bills.aggregate([
  {"$match": {"company_id": CID, "bill_date": {"$gte": FROM, "$lte": TO}}},
  {"$group": {"_id": null, "t": {"$sum": "$grand_total"}, "c": {"$sum": 1}}}
])

Source Field: bills.grand_total (float)
  grand_total = total_amount + labour_charge + transport_charge + other_charge
                + gst_amount - discount_amount

Rounding: round(result, 2)
Unit: ₹ (INR)
```

#### KPI 2: `bills_count` — Number of Bills
```
Formula: COUNT(bills) WHERE company_id AND bill_date IN [from, to]

Extracted from: same pipeline as bills_total → "c" field
Rounding: int (no decimals)
Unit: #
```

#### KPI 3: `payments_total` — Total Payments Made
```
Formula: SUM(payments.amount) WHERE company_id AND payment_date IN [from, to]

MongoDB Pipeline:
db.payments.aggregate([
  {"$match": {"company_id": CID, "payment_date": {"$gte": FROM, "$lte": TO}}},
  {"$group": {"_id": null, "t": {"$sum": "$amount"}, "c": {"$sum": 1}}}
])

Source Field: payments.amount (float)
Rounding: round(result, 2)
Unit: ₹
```

#### KPI 4: `payments_count` — Number of Payments
```
Formula: COUNT(payments) WHERE company_id AND payment_date IN [from, to]
Rounding: int
Unit: #
```

#### KPI 5: `expenses_total` — Total Expenses
```
Formula: SUM(expenses.amount) WHERE company_id AND expense_date IN [from, to]

MongoDB Pipeline:
db.expenses.aggregate([
  {"$match": {"company_id": CID, "expense_date": {"$gte": FROM, "$lte": TO}}},
  {"$group": {"_id": null, "t": {"$sum": "$amount"}, "c": {"$sum": 1}}}
])

Source Field: expenses.amount (int/float)
Rounding: round(result, 2)
Unit: ₹
```

#### KPI 6: `expenses_count` — Number of Expenses
```
Formula: COUNT(expenses) WHERE company_id AND expense_date IN [from, to]
Rounding: int
Unit: #
```

#### KPI 7: `challans_total` — Total Challan Value
```
Formula: SUM(challans.grand_total) WHERE company_id AND challan_date IN [from, to]

MongoDB Pipeline:
db.challans.aggregate([
  {"$match": {"company_id": CID, "challan_date": {"$gte": FROM, "$lte": TO}}},
  {"$group": {"_id": null, "t": {"$sum": "$grand_total"}, "c": {"$sum": 1}}}
])

Source Field: challans.grand_total (float)
  grand_total = total_amount + labour_charge + transport_charge + other_charge
                + gst_amount - discount_amount

Rounding: round(result, 2)
Unit: ₹
```

#### KPI 8: `challans_count` — Number of Challans
```
Formula: COUNT(challans) WHERE company_id AND challan_date IN [from, to]
Rounding: int
Unit: #
```

#### KPI 9: `net_outstanding` — Net Outstanding (Derived)
```
Formula: bills_total − payments_total

Python:
  net_outstanding = round(bills_total - payments_total, 2)

Note: Positive = receivable (billed > paid), Negative = overpaid
Rounding: round(result, 2)
Unit: ₹
```

---

## API: `GET /api/report/company/v1/section/cost_breakup`

### KPIs Returned (8)

#### KPI 10: `material_total` — Material/Base Cost
```
Formula: SUM(bills.total_amount) WHERE company_id AND bill_date IN [from, to]

MongoDB Pipeline:
db.bills.aggregate([
  {"$match": {"company_id": CID, "bill_date": {"$gte": FROM, "$lte": TO}}},
  {"$group": {
    "_id": null,
    "material_total":  {"$sum": "$total_amount"},
    "labour_total":    {"$sum": "$labour_charge"},
    "transport_total": {"$sum": "$transport_charge"},
    "other_total":     {"$sum": "$other_charge"},
    "gst_total":       {"$sum": "$gst_amount"},
    "discount_total":  {"$sum": "$discount_amount"},
    "grand_total":     {"$sum": "$grand_total"},
    "count":           {"$sum": 1}
  }}
])

Source Field: bills.total_amount (float)
  total_amount = SUM(line_items[i].quantity × line_items[i].rate) for all line items
  This is the base material/item cost BEFORE charges

Rounding: round(result, 2)
Unit: ₹
```

#### KPI 11: `labour_total` — Labour Charges
```
Formula: SUM(bills.labour_charge)
Source Field: bills.labour_charge (float)
  Manually entered per bill — labour cost for the job
Rounding: round(result, 2), Unit: ₹
```

#### KPI 12: `transport_total` — Transport Charges
```
Formula: SUM(bills.transport_charge)
Source Field: bills.transport_charge (float)
  Manually entered per bill — freight/transport cost
Rounding: round(result, 2), Unit: ₹
```

#### KPI 13: `other_total` — Other Charges
```
Formula: SUM(bills.other_charge)
Source Field: bills.other_charge (float)
  Manually entered — any miscellaneous charges
Rounding: round(result, 2), Unit: ₹
```

#### KPI 14: `gst_total` — GST Amount
```
Formula: SUM(bills.gst_amount)
Source Field: bills.gst_amount (float)
  Calculated: (total_amount + labour + transport + other) × (gst_percent / 100)
Rounding: round(result, 2), Unit: ₹
```

#### KPI 15: `discount_total` — Total Discount Given
```
Formula: SUM(bills.discount_amount)
Source Field: bills.discount_amount (float)
  If discount_type = "percentage": subtotal × discount_value / 100
  If discount_type = "flat": discount_value directly
Rounding: round(result, 2), Unit: ₹
```

#### KPI 16: `grand_total` — Grand Total (final bill value)
```
Formula: SUM(bills.grand_total)
Source Field: bills.grand_total (float)
  grand_total = total_amount + labour_charge + transport_charge + other_charge
                + gst_amount - discount_amount
  This is what the party actually owes/is owed
Rounding: round(result, 2), Unit: ₹
```

#### KPI 17: `count` — Bill Count in Cost Breakup
```
Formula: COUNT(bills) WHERE filters
Rounding: int, Unit: #
```

---

## API: `GET /api/report/company/v1/section/party_summary`

### Returns: Array of up to 50 party rows, sorted by `billed` DESC

### KPIs Per Party Row (7)

#### KPI 18: `name` — Party Name
```
Source: parties.name (string)
Lookup: JOIN bills.party_id → parties.id
```

#### KPI 19: `party_type` — Party Type
```
Source: parties.party_type (enum: supplier|customer|contractor|sub_contractor)
```

#### KPI 20: `billed` — Total Billed to/by Party
```
Formula: SUM(bills.grand_total) WHERE party_id = X AND bill_date IN [from, to]

MongoDB Pipeline:
db.bills.aggregate([
  {"$match": {"company_id": CID, "bill_date": {"$gte": FROM, "$lte": TO}}},
  {"$group": {"_id": "$party_id", "billed": {"$sum": "$grand_total"}, "bill_count": {"$sum": 1}}},
  {"$sort": {"billed": -1}},
  {"$limit": 50}
])

Rounding: round(result, 2), Unit: ₹
```

#### KPI 21: `paid` — Total Paid to/by Party
```
Formula: SUM(payments.amount) WHERE party_id = X AND payment_date IN [from, to]

MongoDB Pipeline:
db.payments.aggregate([
  {"$match": {"company_id": CID, "payment_date": {"$gte": FROM, "$lte": TO}}},
  {"$group": {"_id": "$party_id", "paid": {"$sum": "$amount"}, "pay_count": {"$sum": 1}}}
])

Rounding: round(result, 2), Unit: ₹
```

#### KPI 22: `outstanding` — Party Outstanding (Derived)
```
Formula: billed − paid (per party)
Python: round(billed - paid, 2)
Positive = owed to us or we owe, Negative = overpaid
Unit: ₹
```

#### KPI 23: `bill_count` — Bills Count for Party
```
Formula: COUNT(bills) WHERE party_id = X
From: Same pipeline as billed, "bill_count" field
Unit: #
```

#### KPI 24: `pay_count` — Payments Count for Party
```
Formula: COUNT(payments) WHERE party_id = X
From: Same pipeline as paid, "pay_count" field
Unit: #
```

---

## API: `GET /api/report/company/v1/section/site_comparison`

### Returns: Array of site rows, sorted by `billed` DESC

### KPIs Per Site Row (5)

#### KPI 25: `billed` — Site Total Billed
```
Formula: SUM(bills.grand_total) GROUP BY site_id

MongoDB Pipeline:
db.bills.aggregate([
  {"$match": {"company_id": CID, "bill_date": {"$gte": FROM, "$lte": TO}}},
  {"$group": {"_id": "$site_id", "billed": {"$sum": "$grand_total"}, "cnt": {"$sum": 1}}}
])

Rounding: round(result, 2), Unit: ₹
```

#### KPI 26: `paid` — Site Total Paid
```
Formula: SUM(payments.amount) GROUP BY site_id

db.payments.aggregate([
  {"$match": {"company_id": CID, "payment_date": {"$gte": FROM, "$lte": TO}}},
  {"$group": {"_id": "$site_id", "paid": {"$sum": "$amount"}, "cnt": {"$sum": 1}}}
])

Rounding: round(result, 2), Unit: ₹
```

#### KPI 27: `expenses` — Site Total Expenses
```
Formula: SUM(expenses.amount) GROUP BY site_id

db.expenses.aggregate([
  {"$match": {"company_id": CID, "expense_date": {"$gte": FROM, "$lte": TO}}},
  {"$group": {"_id": "$site_id", "spent": {"$sum": "$amount"}, "cnt": {"$sum": 1}}}
])

Rounding: round(result, 2), Unit: ₹
```

#### KPI 28: `bill_count` — Site Bill Count
```
From: bills pipeline "cnt" field
Unit: #
```

#### KPI 29: `site_name` — Site Display Name
```
Source: sites.name
Lookup: sites.id → site_id
```

---

## API: `GET /api/report/company/v1/section/monthly_trend`

### Returns: Array of month rows, sorted by `month` ASC

### KPIs Per Month Row (4)

#### KPI 30: `billed` — Monthly Billed Total
```
Formula: SUM(bills.grand_total) GROUP BY SUBSTR(bill_date, 0, 7)

MongoDB Pipeline:
db.bills.aggregate([
  {"$match": {"company_id": CID, "bill_date": {"$gte": FROM, "$lte": TO}}},
  {"$group": {
    "_id": {"$substr": ["$bill_date", 0, 7]},
    "total": {"$sum": "$grand_total"},
    "count": {"$sum": 1}
  }},
  {"$sort": {"_id": 1}}
])

Group Key: First 7 chars of bill_date → "2026-01", "2026-02", etc.
Rounding: round(result, 2), Unit: ₹
```

#### KPI 31: `paid` — Monthly Paid Total
```
Formula: SUM(payments.amount) GROUP BY SUBSTR(payment_date, 0, 7)
Same structure as billed, different collection + date field
Rounding: round(result, 2), Unit: ₹
```

#### KPI 32: `expenses` — Monthly Expense Total
```
Formula: SUM(expenses.amount) GROUP BY SUBSTR(expense_date, 0, 7)
Rounding: round(result, 2), Unit: ₹
```

#### KPI 33: `bill_count` — Monthly Bill Count
```
From: bills pipeline "count" field
Unit: #
```

---

## API: `GET /api/report/company/v1/section/outstanding`

### Returns: Object with keys = party_type (supplier, customer, contractor, sub_contractor)
### Cumulative amounts (UP TO to_date, not just within range)

### KPIs Per Party Type (4)

#### KPI 34: `billed` — Cumulative Billed by Party Type
```
Formula: SUM(bills.grand_total) WHERE party_type = X AND bill_date <= to_date

MongoDB Pipeline:
db.bills.aggregate([
  {"$match": {"company_id": CID, "bill_date": {"$lte": TO}}},
  {"$group": {
    "_id": "$party_type",
    "total": {"$sum": "$grand_total"},
    "count": {"$sum": 1}
  }}
])

IMPORTANT: This is CUMULATIVE (all time up to to_date), NOT just within [from, to]
Rounding: round(result, 2), Unit: ₹
```

#### KPI 35: `paid` — Cumulative Paid by Party Type
```
Formula: SUM(payments.amount) WHERE party_type = X AND payment_date <= to_date

db.payments.aggregate([
  {"$match": {"company_id": CID, "payment_date": {"$lte": TO}}},
  {"$group": {"_id": "$party_type", "total": {"$sum": "$amount"}, "count": {"$sum": 1}}}
])

CUMULATIVE: All time up to to_date
Rounding: round(result, 2), Unit: ₹
```

#### KPI 36: `outstanding` — Outstanding per Party Type (Derived)
```
Formula: billed − paid (per party_type)
Python: round(billed - paid, 2)
Positive for supplier = we owe them
Positive for customer = they owe us
Unit: ₹
```

#### KPI 37: `bill_count` — Bill Count per Party Type
```
From: bills pipeline "count" field
Unit: #
```

---

## API: `GET /api/report/company/v1/section/expense_analysis`

### Returns: Array of category rows, sorted by `total` DESC

### KPIs Per Category Row (3) + Grand Total

#### KPI 38: `category` — Expense Category Name
```
Source: expenses.category (string)
Values: "Diesel/Fuel", "Safety Equipment", "Office Supplies", "Miscellaneous", etc.
NULL/empty → "Uncategorized"
```

#### KPI 39: `total` — Category Total Amount
```
Formula: SUM(expenses.amount) GROUP BY category

MongoDB Pipeline:
db.expenses.aggregate([
  {"$match": {"company_id": CID, "expense_date": {"$gte": FROM, "$lte": TO}}},
  {"$group": {"_id": "$category", "total": {"$sum": "$amount"}, "count": {"$sum": 1}}},
  {"$sort": {"total": -1}}
])

Rounding: round(result, 2), Unit: ₹
```

#### KPI 40: `count` — Number of Expenses in Category
```
From: pipeline "count" field
Unit: #
```

#### KPI 41: `grand_total` — Sum of All Categories (Derived)
```
Formula: SUM(categories[i].total) for all i
Python: round(sum(c["total"] for c in categories), 2)
Unit: ₹
```

---

## API: `GET /api/report/company/v1/section/stock_overview`

### Returns: Array of item rows, sorted by qty DESC (max 50)
### Source priority: stock_status collection → challan-derived fallback

### KPIs Per Item Row (4)

#### KPI 42: `item_name` — Item Name
```
Source A (stock_status): stock_status.item_name
Source B (challan-derived): challans.line_items[].item_name
```

#### KPI 43: `total_qty` / `current_qty` — Item Quantity
```
Source A (stock_status):
  Formula: stock_status.current_qty (pre-computed current stock)

Source B (challan-derived fallback):
  Formula: SUM(challans.line_items[].quantity) WHERE item_id = X

  MongoDB Pipeline:
  db.challans.aggregate([
    {"$match": {"company_id": CID, "challan_date": {"$gte": FROM, "$lte": TO}}},
    {"$unwind": "$line_items"},
    {"$group": {
      "_id": "$line_items.item_id",
      "item_name": {"$first": "$line_items.item_name"},
      "total_qty": {"$sum": "$line_items.quantity"},
      "unit": {"$first": "$line_items.unit"}
    }},
    {"$sort": {"total_qty": -1}},
    {"$limit": 50}
  ])

Rounding: round(result, 2), Unit: (per item — MT, nos, bags, etc.)
```

#### KPI 44: `unit` — Measurement Unit
```
Source: items.unit or line_items.unit
Values: "MT", "nos", "bags", "trips", "sqft", "rft", etc.
```

#### KPI 45: `source` — Data Source Indicator
```
Values:
  "stock_status" — if stock_status collection has data
  "challans_derived" — if computed from challan line items
```

---

## API: `POST /api/report/company/v1/export`

### Request Body
```json
{
  "from_date": "2026-01-01",
  "to_date": "2026-03-01",
  "site_id": null,
  "party_type": null,
  "q": null
}
```

### Returns: Job creation result
```json
{
  "filters_hash": "e20b779c9f259400",
  "dedup": false,
  "job": {
    "job_id": "8fe2f3f0-91c",
    "type": "company_report_export",
    "params_hash": "2fd742621ea16530",
    "status": "pending",
    "progress": 0
  }
}
```

### Dedup Logic
```python
params_hash = sha256(json.dumps({"type": job_type, **params}, sort_keys=True)).hexdigest()[:16]
# If same params_hash exists within 5 min TTL and status in [pending, running, done]:
#   → Return existing job (dedup=true)
# Else:
#   → Create new job (dedup=false)
```

---

## API: `GET /api/report/company/v1/export/{job_id}`

### Returns: Job status
```json
{
  "job_id": "8fe2f3f0-91c",
  "status": "done",         // pending|running|done|failed
  "progress": 100,          // 0-100
  "result_path": "/app/backend/exports/job_xxx.json",
  "error": null,
  "meta": {...}
}
```

---

## BILL grand_total FORMULA (Reference)
```
per line item:
  line_total = quantity × rate

total_amount = SUM(line_totals)
subtotal = total_amount + labour_charge + transport_charge + other_charge
gst_amount = subtotal × (gst_percent / 100)
discount_amount = (subtotal + gst_amount) × (discount_value / 100)   [if percentage]
                  OR discount_value                                   [if flat]
grand_total = subtotal + gst_amount − discount_amount
```

## CHALLAN grand_total FORMULA (Reference)
```
Same structure as bill:
grand_total = total_amount + labour_charge + transport_charge + other_charge
              + gst_amount − discount_amount
```
