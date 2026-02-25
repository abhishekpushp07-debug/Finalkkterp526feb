# COMPANY DASHBOARD — Complete Specification Document

## DOCUMENT PURPOSE
This document provides **complete specification** of the Company Dashboard for "SitePe" ERP. Use this as the **source of truth** for implementation. Every KPI, formula, API, and UI element is documented.

---

## 1. DASHBOARD OVERVIEW

### 1.1 Purpose
The Company Dashboard is the **home screen** for normal company users (NOT CEO). It provides:
- Company-level financial KPIs
- Transaction summaries (Challans, Bills, Payments, Expenses, Receipts)
- Analytics charts (trends, site spending, party distribution)
- Quick actions for common tasks
- Alerts for pending verifications

### 1.2 Access Control
- **Who can access**: All company users (owner, staff) with valid token
- **Who CANNOT access**: CEO user (phone=9971803250) — returns 403
- **URL**: `/dashboard` (frontend) → `/api/dashboard/*` (backend)

---

## 2. API ENDPOINTS

### 2.1 GET /api/dashboard/stats
**Purpose**: Main KPI tiles (Challans, Bills, Payments, Expenses, Receipts)

**Query Parameters:**
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `site_ids` | string | "" | Comma-separated site IDs to filter by |
| `from_date` | string | 1 year ago | Start date (YYYY-MM-DD) |
| `to_date` | string | today | End date (YYYY-MM-DD) |

**Response Structure:**
```json
{
  "challans": {
    "total": 150,           // COUNT of challans in period
    "unchecked": 12,        // COUNT where checked_status != "checked"
    "total_amount": 5000000 // SUM of grand_total
  },
  "bills": {
    "total": 200,           // COUNT of bills in period
    "unchecked": 25,        // COUNT where checked_status != "checked"  
    "total_amount": 7500000 // SUM of total_amount (or grand_total if available)
  },
  "payments": {
    "total": 180,           // COUNT of payments in period
    "unchecked": 8,         // COUNT where checked_status != "checked"
    "total_amount": 6000000 // SUM of amount
  },
  "expenses": {
    "total": 50,            // COUNT of expenses in period
    "unchecked": 5,         // COUNT where checked_status != "checked"
    "total_amount": 250000  // SUM of amount
  },
  "receipts": {
    "total_amount": 8000000 // SUM of net_amount from govt_receipts
  },
  "pending_users": 3,       // COUNT where status="pending"
  "total_unchecked": 50,    // Sum of all unchecked across modules
  "period": {
    "from": "2024-01-01",
    "to": "2025-02-26"
  }
}
```

**MongoDB Queries (Formulas):**
```python
# Challans
ch_q = {"company_id": cid, "challan_date": {"$gte": from_date, "$lte": to_date}}
if site_ids: ch_q["site_id"] = {"$in": site_ids}

challans_total = db.challans.count_documents(ch_q)
challans_unchecked = db.challans.count_documents({**ch_q, "checked_status": "unchecked"})
challans_amount = db.challans.aggregate([
    {"$match": ch_q},
    {"$group": {"_id": None, "total": {"$sum": "$grand_total"}}}
])

# Bills
bl_q = {"company_id": cid, "bill_date": {"$gte": from_date, "$lte": to_date}}
if site_ids: bl_q["site_id"] = {"$in": site_ids}

bills_total = db.bills.count_documents(bl_q)
bills_unchecked = db.bills.count_documents({**bl_q, "checked_status": "unchecked"})
bills_amount = db.bills.aggregate([
    {"$match": bl_q},
    {"$group": {"_id": None, "total": {"$sum": "$total_amount"}}}
])

# Payments
py_q = {"company_id": cid, "payment_date": {"$gte": from_date, "$lte": to_date}}
if site_ids: py_q["site_id"] = {"$in": site_ids}

payments_total = db.payments.count_documents(py_q)
payments_unchecked = db.payments.count_documents({**py_q, "checked_status": "unchecked"})
payments_amount = db.payments.aggregate([
    {"$match": py_q},
    {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
])

# Expenses (Daily Kharch)
ex_q = {"company_id": cid, "expense_date": {"$gte": from_date, "$lte": to_date}}
if site_ids: ex_q["site_id"] = {"$in": site_ids}

expenses_total = db.expenses.count_documents(ex_q)
expenses_unchecked = db.expenses.count_documents({**ex_q, "checked_status": "unchecked"})
expenses_amount = db.expenses.aggregate([
    {"$match": ex_q},
    {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
])

# Govt Receipts
rc_q = {"company_id": cid, "receipt_date": {"$gte": from_date, "$lte": to_date}}
if site_ids: rc_q["site_id"] = {"$in": site_ids}

receipts_amount = db.govt_receipts.aggregate([
    {"$match": rc_q},
    {"$group": {"_id": None, "total": {"$sum": "$net_amount"}}}
])

# Pending Users (no date filter - always all time)
pending_users = db.users.count_documents({"company_id": cid, "status": "pending"})

# Total Unchecked
total_unchecked = challans_unchecked + bills_unchecked + payments_unchecked + expenses_unchecked
```

---

### 2.2 GET /api/dashboard/recent-activity
**Purpose**: Latest transactions timeline

**Query Parameters:**
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `limit` | int | 10 | Max items to return |

**Response Structure:**
```json
{
  "activities": [
    {
      "type": "challan",
      "id": "uuid-xxx",
      "title": "Challan CH-001",
      "status": "pending",
      "amount": 50000,
      "created_at": "2025-02-26T10:30:00"
    },
    {
      "type": "bill",
      "id": "uuid-yyy",
      "title": "Bill BL-045",
      "amount": 125000,
      "created_at": "2025-02-26T09:15:00"
    },
    {
      "type": "payment",
      "id": "uuid-zzz",
      "title": "Payment PY-023",
      "amount": 75000,
      "created_at": "2025-02-25T16:45:00"
    }
  ]
}
```

**MongoDB Queries:**
```python
# Get latest 5 of each type, merge, sort by created_at
challans = db.challans.find({"company_id": cid}).sort("created_at", -1).limit(5)
bills = db.bills.find({"company_id": cid}).sort("created_at", -1).limit(5)
payments = db.payments.find({"company_id": cid}).sort("created_at", -1).limit(5)

# Merge all, sort by created_at DESC, take top `limit`
activities = sorted(all_items, key=lambda x: x["created_at"], reverse=True)[:limit]
```

---

### 2.3 GET /api/dashboard/analytics
**Purpose**: Charts data (monthly trend, site spending, party distribution, expense categories, top parties)

**Query Parameters:**
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `site_ids` | string | "" | Comma-separated site IDs |
| `from_date` | string | 1 year ago | Start date |
| `to_date` | string | today | End date |
| `party_types` | string | "" | Filter: supplier,subcontractor,labour_contractor |
| `bill_types` | string | "" | Filter by bill types |
| `checked_status` | string | "all" | Filter: all, checked, unchecked |

**Response Structure:**
```json
{
  "site_spending": [
    {"name": "Site A", "bills": 500000, "expenses": 50000, "payments": 400000},
    {"name": "Site B", "bills": 300000, "expenses": 30000, "payments": 250000}
  ],
  "monthly_trend": [
    {"month": "Mar 24", "bills": 600000, "payments": 550000, "receipts": 700000, "expenses": 45000},
    {"month": "Apr 24", "bills": 750000, "payments": 680000, "receipts": 800000, "expenses": 52000}
  ],
  "expense_categories": [
    {"name": "Transport", "value": 150000, "count": 25},
    {"name": "Petrol", "value": 80000, "count": 40},
    {"name": "Food", "value": 45000, "count": 30}
  ],
  "party_distribution": [
    {"name": "Supplier", "value": 4500000, "count": 120},
    {"name": "Subcontractor", "value": 2000000, "count": 45},
    {"name": "Labour Contractor", "value": 800000, "count": 35}
  ],
  "top_parties": [
    {"name": "ABC Suppliers", "amount": 1200000, "bills": 25},
    {"name": "XYZ Construction", "amount": 950000, "bills": 18}
  ],
  "period": {"from": "2024-01-01", "to": "2025-02-26"}
}
```

**MongoDB Queries (Formulas):**

**Site Spending:**
```python
site_spending = []
for site in db.sites.find({"company_id": cid, "status": "active"}):
    bq = {"company_id": cid, "site_id": site["id"], "bill_date": {"$gte": fd, "$lte": td}}
    bills_sum = db.bills.aggregate([{"$match": bq}, {"$group": {"_id": None, "total": {"$sum": "$total_amount"}}}])
    
    eq = {"company_id": cid, "site_id": site["id"], "expense_date": {"$gte": fd, "$lte": td}}
    exp_sum = db.expenses.aggregate([{"$match": eq}, {"$group": {"_id": None, "total": {"$sum": "$amount"}}}])
    
    pq = {"company_id": cid, "site_id": site["id"], "payment_date": {"$gte": fd, "$lte": td}}
    pay_sum = db.payments.aggregate([{"$match": pq}, {"$group": {"_id": None, "total": {"$sum": "$amount"}}}])
    
    site_spending.append({
        "name": site["name"][:20],
        "bills": bills_sum,
        "expenses": exp_sum,
        "payments": pay_sum
    })
# Sort by (bills + expenses) DESC
```

**Monthly Trend (12 months):**
```python
monthly_data = []
for i in range(11, -1, -1):  # Last 12 months
    month_start = calculate_month_start(i)
    month_end = calculate_month_end(i)
    ms, me = month_start.strftime("%Y-%m-%d"), month_end.strftime("%Y-%m-%d")
    
    bills_sum = db.bills.aggregate([
        {"$match": {"company_id": cid, "bill_date": {"$gte": ms, "$lt": me}}},
        {"$group": {"_id": None, "total": {"$sum": "$total_amount"}}}
    ])
    
    payments_sum = db.payments.aggregate([
        {"$match": {"company_id": cid, "payment_date": {"$gte": ms, "$lt": me}}},
        {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
    ])
    
    receipts_sum = db.govt_receipts.aggregate([
        {"$match": {"company_id": cid, "receipt_date": {"$gte": ms, "$lt": me}}},
        {"$group": {"_id": None, "total": {"$sum": "$net_amount"}}}
    ])
    
    expenses_sum = db.expenses.aggregate([
        {"$match": {"company_id": cid, "expense_date": {"$gte": ms, "$lt": me}}},
        {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
    ])
    
    monthly_data.append({
        "month": month_start.strftime("%b %y"),  # "Mar 24"
        "bills": bills_sum,
        "payments": payments_sum,
        "receipts": receipts_sum,
        "expenses": expenses_sum
    })
```

**Expense Categories:**
```python
expense_categories = db.expenses.aggregate([
    {"$match": {"company_id": cid, "expense_date": {"$gte": fd, "$lte": td}}},
    {"$group": {
        "_id": "$category",
        "total": {"$sum": "$amount"},
        "count": {"$sum": 1}
    }}
])
# Result: [{"name": category, "value": total, "count": count}]
```

**Party Distribution:**
```python
party_dist = db.bills.aggregate([
    {"$match": {"company_id": cid, "bill_date": {"$gte": fd, "$lte": td}}},
    {"$group": {
        "_id": "$party_type",
        "total": {"$sum": "$total_amount"},
        "count": {"$sum": 1}
    }}
])
# party_type values: "supplier", "subcontractor", "labour_contractor"
```

**Top Parties:**
```python
top_parties = db.bills.aggregate([
    {"$match": {"company_id": cid, "bill_date": {"$gte": fd, "$lte": td}}},
    {"$group": {
        "_id": "$party_id",
        "total": {"$sum": "$total_amount"},
        "count": {"$sum": 1}
    }},
    {"$sort": {"total": -1}},
    {"$limit": 8}
])
# Then join with parties collection to get party names
```

---

## 3. KPI CARDS (Frontend Tiles)

### 3.1 Card Layout
Dashboard shows **6 KPI cards** in a responsive grid:

| # | Card | Icon | Value | Label | Sub-label | Click Action |
|---|------|------|-------|-------|-----------|--------------|
| 1 | Challans | FileText | `stats.challans.total` | "Challans" | "{unchecked} unchecked" | → /challans |
| 2 | Bills | Receipt | `formatCurrency(stats.bills.total_amount)` | "Bills ({count})" | "{unchecked} unchecked" | → /bills |
| 3 | Payments | CreditCard | `formatCurrency(stats.payments.total_amount)` | "Payments ({count})" | - | → /payments |
| 4 | Daily Kharch | Wallet | `formatCurrency(stats.expenses.total_amount)` | "Daily Kharch ({count})" | - | → /other-expenses |
| 5 | Govt Receipts | Landmark | `formatCurrency(stats.receipts.total_amount)` | "Govt Receipts" | - | → /receipts |
| 6 | Company Report | BarChart3 | "40" | "Company Report" | "40-Point Analysis" | → /company-report |

### 3.2 Value Formatting
```javascript
// formatCurrency helper
const formatCurrency = (amount) => {
  if (amount >= 10000000) return `₹${(amount/10000000).toFixed(1)}Cr`;
  if (amount >= 100000) return `₹${(amount/100000).toFixed(1)}L`;
  if (amount >= 1000) return `₹${(amount/1000).toFixed(0)}K`;
  return `₹${amount}`;
};
```

---

## 4. ALERT BAR

### 4.1 When to Show
Show alert bar when: `stats.total_unchecked > 0 OR stats.pending_users > 0`

### 4.2 Alert Content
- **Unchecked entries**: "{total_unchecked} entries pending verification"
- **Pending users**: "{pending_users} users awaiting approval"
- **CTA Button**: "View" → navigates to `/checking`

---

## 5. ANALYTICS CHARTS

### 5.1 Monthly Trend (Area Chart)
- **X-axis**: Month labels ("Mar 24", "Apr 24", ...)
- **Y-axis**: Amount in ₹
- **Lines**: Bills (teal), Payments (violet), Receipts (amber), Expenses (rose)
- **Chart Library**: Recharts AreaChart

### 5.2 Site Spending (Bar Chart)
- **X-axis**: Site names (truncated to 20 chars)
- **Y-axis**: Amount in ₹
- **Bars**: Bills, Expenses, Payments (grouped)
- **Sort**: By (bills + expenses) DESC

### 5.3 Expense Categories (Pie Chart)
- **Data**: Category name + total amount
- **Colors**: Rotating palette
- **Legend**: Category names with amounts

### 5.4 Party Distribution (Horizontal Bar)
- **Categories**: Supplier, Subcontractor, Labour Contractor
- **Values**: Total bill amounts per type

### 5.5 Top Parties (Horizontal Bar)
- **Data**: Top 8 parties by bill amount
- **Display**: Party name (truncated) + amount

---

## 6. FILTERS

### 6.1 Available Filters
| Filter | Type | Options |
|--------|------|---------|
| Sites | Multi-select | All active sites for company |
| Date Range | Date pickers | from_date, to_date |
| Party Types | Multi-select | supplier, subcontractor, labour_contractor |
| Bill Types | Multi-select | supplier_bill, labour_bill, subcontractor_bill, etc. |
| Checked Status | Single-select | all, checked, unchecked |

### 6.2 Default Values
- **Sites**: All (empty array = no filter)
- **Date Range**: Last 365 days
- **Party Types**: All (empty = no filter)
- **Bill Types**: All (empty = no filter)
- **Checked Status**: "all"

---

## 7. WIDGET SETTINGS

### 7.1 Toggleable Widgets
Users can show/hide these widgets:
- `kpi_cards` - KPI Cards (default: visible)
- `monthly_trend` - Monthly Trend chart (default: visible)
- `site_spending` - Site Spending chart (default: visible)
- `party_distribution` - Party Distribution chart (default: visible)
- `expense_categories` - Expense Categories pie (default: visible)
- `top_parties` - Top Parties list (default: visible)
- `quick_actions` - Quick action buttons (default: visible)
- `recent_activity` - Recent activity timeline (default: visible)

### 7.2 Persistence API
```
GET /api/user/widget-settings
PUT /api/user/widget-settings
Body: { "visible_widgets": ["kpi_cards", "monthly_trend", ...] }
```

---

## 8. COMPANY REPORT (40-Point Analysis)

The "Company Report" card links to `/company-report` which provides a comprehensive 40-point analysis. This is covered in a separate document.

---

## 9. DATABASE COLLECTIONS USED

| Collection | Date Field | Amount Field | Notes |
|------------|------------|--------------|-------|
| challans | challan_date | grand_total | Has checked_status |
| bills | bill_date | total_amount (or grand_total) | Has checked_status, party_type, bill_type |
| payments | payment_date | amount | Has checked_status |
| expenses | expense_date | amount | Has checked_status, category |
| govt_receipts | receipt_date | net_amount | No checked_status |
| users | - | - | status field for pending |
| sites | - | - | name field |
| parties | - | - | name field for joining |

---

## 10. INDEXES REQUIRED

```javascript
// Challans
db.challans.createIndex({company_id: 1, challan_date: -1})
db.challans.createIndex({company_id: 1, site_id: 1, challan_date: -1})
db.challans.createIndex({company_id: 1, checked_status: 1})

// Bills
db.bills.createIndex({company_id: 1, bill_date: -1})
db.bills.createIndex({company_id: 1, site_id: 1, bill_date: -1})
db.bills.createIndex({company_id: 1, party_type: 1, bill_date: -1})
db.bills.createIndex({company_id: 1, party_id: 1})

// Payments
db.payments.createIndex({company_id: 1, payment_date: -1})
db.payments.createIndex({company_id: 1, site_id: 1, payment_date: -1})

// Expenses
db.expenses.createIndex({company_id: 1, expense_date: -1})
db.expenses.createIndex({company_id: 1, site_id: 1, expense_date: -1})
db.expenses.createIndex({company_id: 1, category: 1})

// Govt Receipts
db.govt_receipts.createIndex({company_id: 1, receipt_date: -1})
db.govt_receipts.createIndex({company_id: 1, site_id: 1, receipt_date: -1})
```

---

## 11. CACHING STRATEGY

- **Stats endpoint**: Cache for 60 seconds (key: `dash:stats:{company_id}:{site_ids}:{from_date}:{to_date}`)
- **Materialized mode**: Cache for 120 seconds (if feature flag enabled)
- **Invalidation**: No explicit invalidation; relies on TTL

---

## 12. FEATURE FLAGS

| Flag | Default | Description |
|------|---------|-------------|
| `FF_DASHBOARD_MATERIALIZED` | off | Use pre-computed daily_summary instead of live queries |
| `FF_DASHBOARD_DUAL_RUN_CHECK` | off | Run both materialized and live, log drift |
| `FF_THEME_DASHBOARD_V1` | off | Use CSS variable-driven theming |

---

## 13. ERROR HANDLING

- If any aggregation fails, return 0 for that metric
- Log errors but don't fail entire dashboard
- Frontend shows toast on load failure

---

## 14. MOBILE RESPONSIVENESS

- KPI cards: `grid-template-columns: repeat(auto-fill, minmax(160px, 1fr))`
- Charts: `minmax(420px, 1fr)` with scroll on small screens
- Filters panel: Collapsible on mobile

---

## END OF SPECIFICATION

**File**: `/app/memory/COMPANY_DASHBOARD_SPEC.md`
**Version**: 1.0
**Date**: February 2026
**Author**: SitePe Engineering
