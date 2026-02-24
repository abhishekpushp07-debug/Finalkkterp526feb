# Site Pe ERP — Complete App Building Document
# For AI Agent / Developer Building a New Frontend

---

## 1. PROJECT OVERVIEW

**Site Pe** is a Construction ERP (Enterprise Resource Planning) system for managing:
- Multiple construction sites under one company
- Financial tracking: Bills, Payments, Challans, Expenses, Receipts
- Inventory management across sites  
- Salary & HR management
- Loans, FD, BG (Bank Guarantees)
- Work Programme tracking
- Comprehensive reports and analytics

---

## 2. BACKEND

### Tech Stack
- **Framework**: FastAPI (Python)
- **Database**: MongoDB (async via Motor)
- **Auth**: JWT tokens
- **Port**: 8001 (all routes prefixed with `/api`)
- **Base URL**: Set in environment variable `REACT_APP_BACKEND_URL`

---

## 3. AUTHENTICATION FLOW

### Login
```
POST /api/auth/login
Body: { "company_code": "5524", "phone": "7004186276" }
Response: { 
  "token": "JWT_TOKEN",
  "user": { "id", "name", "phone", "role", "company_id", "permissions": [] },
  "company": { "id", "name", "code", "gstin" }
}
```

### Register Company (first-time)
```
POST /api/auth/signup/company
Body: { "company_name": "...", "owner_name": "...", "phone": "...", "code": "..." }
```

### Register Employee
```
POST /api/auth/signup/employee
Body: { "name": "...", "phone": "...", "company_code": "...", "designation_id": "..." }
```

### Get Current User
```
GET /api/auth/me
Headers: Authorization: Bearer TOKEN
```

### Token Refresh
```
POST /api/auth/refresh
Headers: Authorization: Bearer TOKEN
```

### All Authenticated Requests Need:
```
Headers: { "Authorization": "Bearer TOKEN" }
```

---

## 4. COMPANY & USERS

### Get All Sites
```
GET /api/sites
Response: { "sites": [{ "id", "name", "code", "is_office", "status", "project_name" }] }
```

### Get Users
```
GET /api/users
GET /api/users/pending  
POST /api/users/approve  Body: { "user_id": "..." }
POST /api/users/{user_id}/reject
PUT /api/users/{user_id}  Body: { "designation_id", "is_admin", "permissions" }
```

### Designations
```
GET /api/designations
POST /api/designations  Body: { "name", "permissions": [] }
PUT /api/designations/{id}
```

### Permissions List
```
GET /api/permissions
Response: [ "bill_view", "bill_create", "bill_edit", "payment_view", ... ]
```

### Projects & Sites
```
GET /api/projects-sites
POST /api/projects-sites
```

### Parties (Suppliers, Subcontractors, Labour, Staff, Lenders)
```
GET /api/parties?party_type=supplier&status=active
POST /api/parties
PUT /api/parties/{id}

# Smart search (for dropdowns)
GET /api/masters/smart/parties?party_type=supplier&search=abc&limit=50
Response: { "parties": [{ "id", "name", "party_type", "phone", "gstin" }] }
```

**party_type values**: `supplier`, `subcontractor`, `labour_contractor`, `staff`, `lender`, `transporter`, `other`

---

## 5. MASTER DATA

### Items (Materials & Services)
```
GET /api/items?category=Civil&search=cement
POST /api/items  Body: { "name", "unit", "category", "hsn_code", "code" }
PUT /api/items/{id}
```

### Units of Measurement
```
GET /api/units
POST /api/units  Body: { "name", "symbol", "unit_type": "weight|length|volume|piece|area|time" }
```

### Banks & Accounts
```
GET /api/banks
POST /api/banks  Body: { "bank_name", "account_name", "account_no", "ifsc", "site_id" }
```

### Item-Unit Mappings
```
GET /api/item-unit-mappings?item_id=...
POST /api/item-unit-mappings  Body: { "item_id", "unit_id", "is_primary", "conversion_factor" }
```

### Item-Supplier Mappings
```
GET /api/item-supplier-mappings?item_id=...&supplier_party_id=...
POST /api/item-supplier-mappings
```

### Expense Categories
```
GET /api/expense-categories
POST /api/expense-categories  Body: { "name" }
```

### Vehicles, Equipment, Labour Categories
```
GET /api/vehicles
POST /api/vehicles  Body: { "vehicle_no", "vehicle_type", "owner_type", "owner_id" }
GET /api/equipment
GET /api/labour-categories
```

---

## 6. FINANCIAL MODULES

### 6.1 CHALLANS (Delivery Notes)

**List with filters**:
```
GET /api/challans
Params:
  - site_id: string (comma-separated for multiple)
  - status: pending|submitted|approved|converted|rejected|office_edited
  - checked_status: checked|unchecked
  - party_id: string
  - from_date: YYYY-MM-DD
  - to_date: YYYY-MM-DD
  - page: int (default 1)
  - limit: int (default 20)
Response: { "challans": [...], "total": int, "pages": int }
```

**Single Challan**:
```
GET /api/challans/{id}
POST /api/challans
PUT /api/challans/{id}
POST /api/challans/{id}/approve
POST /api/challans/{id}/convert-to-bill  → creates a Bill
```

**Challan Schema**:
```json
{
  "site_id": "uuid",
  "party_id": "uuid",
  "challan_date": "YYYY-MM-DD",
  "challan_no": "CH-001",
  "line_items": [
    { "item_id": "uuid", "quantity": 10, "rate": 500, "unit": "MT", "wp_stage_id": "uuid" }
  ],
  "remarks": "",
  "discount_type": "percentage|fixed",
  "discount_value": 0,
  "status": "pending"
}
```

---

### 6.2 BILLS

**List with filters**:
```
GET /api/bills
Params:
  - site_id: string (comma-separated)
  - bill_type: supplier_bill|subcontractor_bill|labour_bill|staff_claim|office_expense|site_transfer_bill
  - checked_status: checked|unchecked
  - party_id: string
  - from_date: YYYY-MM-DD
  - to_date: YYYY-MM-DD
  - page: int
  - limit: int
Response: { "bills": [...], "total": int, "pages": int }
```

**Bill Schema**:
```json
{
  "site_id": "uuid",
  "party_id": "uuid", 
  "bill_type": "supplier_bill",
  "bill_date": "YYYY-MM-DD",
  "bill_no": "BILL-001",
  "line_items": [
    { "item_id": "uuid", "quantity": 10, "rate": 500, "unit": "MT", "wp_stage_id": "uuid", "description": "" }
  ],
  "discount_type": "percentage|fixed",
  "discount_value": 0,
  "remarks": ""
}
```

**Response fields**: `grand_total`, `total_amount`, `checked_status`, `party_name`, `site_name`

---

### 6.3 PAYMENTS

**List with filters**:
```
GET /api/payments
Params:
  - site_id: string (comma-separated)
  - payment_type: supplier_payment|subcontractor_payment|labour_payment|staff_salary|staff_advance|interest_payment|loan_repayment
  - checked_status: checked|unchecked
  - party_id: string
  - from_date: YYYY-MM-DD
  - to_date: YYYY-MM-DD
  - page: int
  - limit: int
```

**Payment Schema**:
```json
{
  "site_id": "uuid",
  "party_id": "uuid",
  "payment_type": "supplier_payment",
  "payment_date": "YYYY-MM-DD",
  "amount": 50000,
  "bank_account_id": "uuid",
  "is_cash": false,
  "payment_reference": "UTR123",
  "remarks": ""
}
```

---

### 6.4 EXPENSES (Daily Kharch)

```
GET /api/expenses
Params: site_id, category, checked_status, from_date, to_date, page, limit

POST /api/expenses
Body: { "site_id", "category", "amount", "expense_date", "description", "bank_account_id", "is_cash" }
```

---

### 6.5 GOVT RECEIPTS (RA Bill Receipts)

```
GET /api/govt-receipts
Params: site_id, checked_status, from_date, to_date, page, limit

POST /api/govt-receipts
Body: {
  "site_id": "uuid",
  "receipt_date": "YYYY-MM-DD",
  "receipt_no": "REC-001",
  "ra_bill_no": "RA-001",
  "gross_amount": 500000,
  "tds_deduction": 25000,
  "gst_deduction": 10000,
  "net_amount": 465000,
  "bank_account_id": "uuid"
}
```

---

### 6.6 OTHER INCOME

```
GET /api/other-income
Params: site_id, income_source, from_date, to_date, page, limit

POST /api/other-income
Body: { "site_id", "income_source", "amount", "entry_date", "description", "payment_mode", "bank_account_id" }
```

**income_source values**: `interest`, `rental`, `sale_of_scrap`, `refund`, `other`

---

### 6.7 CHECKING (Verification Module)

```
GET /api/checking/pending
Params: module (challans|bills|payments|expenses|receipts|other-income), site_id, from_date, to_date

POST /api/checking/{module}/{entry_id}/verify
Body: { "status": "checked|rejected", "remarks": "" }
```

---

## 7. LEDGERS

```
GET /api/ledgers/{party_id}
Params: site_ids (comma-sep), from_date, to_date
Response: {
  "party": {...},
  "entries": [{ "date", "type", "amount", "reference", "balance", "description" }],
  "summary": { "total_bills", "total_paid", "outstanding" }
}
```

---

## 8. OUTSTANDING PAYABLES & RECEIVABLES

### Payables
```
GET /api/outstanding/payables
Params: site_ids (comma-sep), party_types (comma-sep), date_from, date_to
Response: {
  "summary": { "total_parties": int, "total_pending": float },
  "by_type": [{ "type": "supplier", "count": int, "pending": float }],
  "parties": [{ "party_id", "party_name", "party_type", "total_bills", "total_paid", "pending", "age_days" }]
}
```

### Receivables
```
GET /api/outstanding/receivables
Params: site_ids (comma-sep), receivable_types (comma-sep), date_from, date_to

POST /api/outstanding/receivable-entries
Body: { "site_id", "type": "government|supplier|other", "source", "expected_amount", "due_date" }
```

---

## 9. INVENTORY

### Dashboard
```
GET /api/inventory/dashboard?site_id=uuid
Response: { "total_items", "low_stock_count", "stock_value", "recent_movements" }
```

### Current Stock
```
GET /api/inventory/stock?site_id=uuid&search=cement
Response: { "stock": [{ "item_id", "item_name", "site_name", "current_qty", "unit", "value" }] }
```

### Stock Ledger (Multi-site)
```
GET /api/inventory/stock-ledger-multi
Params: site_ids, item_id, from_date, to_date, txn_type (grn|consumption|transfer|adjustment)
```

### GRN (Goods Received Note)
```
POST /api/inventory/grn
Body: {
  "site_id": "uuid",
  "party_id": "uuid",
  "grn_date": "YYYY-MM-DD",
  "challan_ref": "CH-001",
  "line_items": [{ "item_id", "quantity", "rate", "unit" }]
}
```

### Consumption
```
POST /api/inventory/consumption
Body: { "site_id", "consumption_date", "line_items": [{ "item_id", "quantity", "unit", "purpose" }] }
```

### Site-to-Site Transfer
```
GET /api/site-transfers?status=pending&source_site_id=...&destination_site_id=...&date_from=...&date_to=...
POST /api/site-transfers
Body: { "source_site_id", "destination_site_id", "transfer_date", "line_items": [...] }
POST /api/site-transfers/{id}/approve
POST /api/site-transfers/{id}/dispatch
POST /api/site-transfers/{id}/receive
POST /api/site-transfers/{id}/close
```

### Inventory Adjustment
```
POST /api/inventory/adjustment
Body: { "site_id", "adjustment_date", "line_items": [{ "item_id", "quantity", "adjustment_type": "add|subtract", "reason" }] }
```

### Stock Count (Physical Count)
```
GET /api/stock-counts?site_id=...&status=pending|approved
POST /api/stock-counts  Body: { "site_id", "count_date", "items": [{ "item_id", "physical_qty" }] }
```

---

## 10. SALARY MODULE

### Staff Management
```
GET /api/salary/staff
POST /api/salary/staff  Body: { "party_id", "salary_type": "monthly|daily", "base_salary", "site_allocation": [{ "site_id", "percentage" }] }
GET /api/salary/staff/{id}
PUT /api/salary/staff/{id}
```

### Salary Templates
```
GET /api/salary/templates
POST /api/salary/templates
```

### Payroll Run
```
POST /api/salary/payroll/run
Body: { "month": "2026-01", "site_id": "uuid" }
Response: { "slips": [...], "total_gross", "total_deductions", "total_net" }
```

### Salary Slips
```
GET /api/salary/slips?month=2026-01&site_id=...
GET /api/salary/slips/{id}
PUT /api/salary/slips/{id}  (edit deductions/additions)
POST /api/salary/slips/{id}/lock
POST /api/salary/slips/{id}/unlock
```

### Salary Payments
```
POST /api/salary/payments
Body: { "slip_id", "amount", "payment_date", "payment_mode": "cash|bank", "bank_account_id" }
GET /api/salary/payments
```

### Salary Ledger
```
GET /api/salary/ledger/{staff_id}?month=2026-01
```

### Salary Entry (Quick individual payment)
```
POST /api/salary-entries
Body: { "staff_party_id", "amount", "salary_month", "payment_date", "payment_mode", "bank_account_id", "override_site_id" }
GET /api/salary-entries
```

---

## 11. LOANS & FINANCE

### Loans
```
GET /api/loans-v2?status=active
POST /api/loans-v2
Body: {
  "lender_party_id": "uuid",
  "lender_bank_id": "uuid",
  "loan_no": "LOAN-001",
  "principal_amount": 1000000,
  "interest_rate": 12,
  "start_date": "2026-01-01",
  "interest_frequency": "monthly|quarterly",
  "day_count_convention": "30/360|actual/365"
}
GET /api/loans-v2/{id}
PUT /api/loans-v2/{id}
GET /api/loans-v2/{id}/schedule
PATCH /api/loans-v2/{id}/schedule/{schedule_id}  Body: { "paid_amount", "paid_date" }
POST /api/loans-v2/{id}/disbursements  Body: { "amount", "date", "bank_account_id" }
```

### Staff Advances
```
GET /api/staff-advances?status=outstanding
POST /api/staff-advances
Body: { "staff_party_id", "amount", "advance_date", "purpose", "bank_account_id", "is_cash" }
POST /api/staff-advances/{id}/settle
Body: { "settlement_date", "amount", "remarks" }
```

### Fixed Deposits (FD)
```
GET /api/fd?site_id=...&status=ACTIVE
POST /api/fd  Body: { "site_id", "bank_account_id", "fd_number", "principal_amount", "interest_rate", "start_date", "maturity_date" }
POST /api/fd/{id}/close  Body: { "amount_received", "interest_earned", "close_date" }
```

### Bank Guarantees (BG)
```
GET /api/bg?site_id=...&status=ACTIVE
POST /api/bg  Body: { "site_id", "bank_account_id", "bg_number", "bg_amount", "beneficiary_name", "issue_date", "expiry_date", "linked_fd_id" }
POST /api/bg/{id}/close
POST /api/bg/{id}/charges  Body: { "charge_type", "amount", "gst_amount", "charge_date", "payment_reference" }
GET /api/bg/{id}/charges
```

---

## 12. DASHBOARD

### Main Stats
```
GET /api/dashboard/stats
Params: site_ids (comma-sep), from_date, to_date, party_types, checked_status
Response: {
  "total_bills": float,
  "total_payments": float,
  "outstanding_payables": float,
  "total_challans": float,
  "bill_count": int,
  "payment_count": int
}
```

### Analytics (Charts)
```
GET /api/dashboard/analytics
Params: same as stats
Response: {
  "monthly_bills": [{ "month", "amount" }],
  "monthly_payments": [{ "month", "amount" }],
  "top_suppliers": [...],
  "expense_by_category": [...]
}
```

### Recent Activity
```
GET /api/dashboard/recent-activity
```

---

## 13. REPORTS

### 13.1 Company KPI Report (40-Point Analysis)
```
GET /api/simple-reports/company/detailed-analysis
Params:
  - date_from: YYYY-MM-DD (default: FY start)
  - date_to: YYYY-MM-DD (default: today)
  - site_ids: comma-separated (optional)
  - party_types: comma-sep supplier|subcontractor|labour_contractor|staff (optional)
  - include_office: true|false

Response: {
  "period": { "from", "to" },
  "company_name": "...",
  "sites": [
    {
      "site_id": "...",
      "site_name": "...",
      "kpis": {
        "bill_value": float,
        "non_supplier_pmts": float,
        "other_expense": float,
        "transfer_net": float,
        "total_cost": float,
        "gross_received": float,
        "income_from_source": float,
        "cheque_received": float,
        "retention_money": float,
        "total_expense_all": float,
        "gross_profit_pct": float,
        "purchase_pct": float
      }
    }
  ],
  "grand_total": { ...same kpis... }
}
```

### 13.2 Simple Reports Catalog
```
GET /api/simple-reports/catalog
Response: {
  "sections": [
    {
      "id": "suppliers",
      "name": "Suppliers",
      "reports": [
        { "id": "due-summary", "name": "Supplier Due Summary", "endpoint": "/suppliers/due-summary" },
        { "id": "transactions", "name": "Supplier Transactions", "endpoint": "/suppliers/transactions" },
        { "id": "item-spend", "name": "Item-wise Spend", "endpoint": "/suppliers/item-spend" },
        { "id": "rate-compare", "name": "Rate Comparison", "endpoint": "/suppliers/rate-compare" },
        { "id": "unchecked", "name": "Unchecked Bills", "endpoint": "/suppliers/unchecked" }
      ]
    },
    { "id": "sites", "name": "Sites / Projects", "reports": [...] },
    { "id": "people", "name": "People / Individuals", "reports": [...] },
    { "id": "company", "name": "Company Profit", "reports": [...] },
    { "id": "payments", "name": "Payments", "reports": [...] }
  ]
}
```

### 13.3 Individual Simple Reports
```
GET /api/simple-reports/{section}/{report_id}
Examples:
  GET /api/simple-reports/suppliers/due-summary?site_ids=...&supplier_ids=...&from_date=...&to_date=...
  GET /api/simple-reports/sites/money-snapshot?site_ids=...&from_date=...
  GET /api/simple-reports/people/party-summary?party_type=supplier&from_date=...
  GET /api/simple-reports/company/money-summary?site_ids=...&from_date=...
  GET /api/simple-reports/payments/summary?site_ids=...&payment_types=...

Common params for ALL report endpoints:
  - site_ids: comma-separated site IDs
  - from_date, to_date: date range
  - checked: all|checked|unchecked
  - limit: number of results
  - party_ids, supplier_ids: comma-separated (section-specific)
  - party_type: supplier|subcontractor|labour_contractor (for people section)
  - payment_types: comma-separated (for payments section)
  - bank_ids: comma-separated (for payments section)
```

### 13.4 Detailed Reports
```
GET /api/detailed-reports/catalog
GET /api/detailed-reports/{report_id}
Params: site_ids, party_ids, from_date, to_date, payment_modes, datePreset
```

### 13.5 Expense Reports
```
GET /api/expense-reports/catalog
GET /api/expense-reports/{report_id}
Params: sites (comma-sep), categories (comma-sep), from_date, to_date
```

### 13.6 Inventory Reports
```
GET /api/inventory-reports/catalog
GET /api/inventory-reports/{report_id}
Params: sites, items, from_date, to_date
```

### 13.7 FD/BG Reports
```
GET /api/fd-bg-reports/catalog
GET /api/fd-bg-reports/{report_id}
Params: site_ids, from_date, to_date
```

### 13.8 Site Transfer Reports
```
GET /api/site-transfer-reports/catalog
GET /api/site-transfer-reports/{report_id}
Params: site_ids, from_date, to_date, checked_status
```

### 13.9 Roznamcha Reports
```
GET /api/roznamcha-reports/catalog
GET /api/roznamcha-reports/{report_id}
Params: site_ids, from_date, to_date
```

### 13.10 WP Reports
```
GET /api/wp-reports/catalog
GET /api/wp-reports/{report_id}?site_id=...
```

### 13.11 P2 Reports
```
GET /api/p2-reports/catalog
GET /api/p2-reports/{report_id}?party_ids=...&from_date=...&to_date=...
```

---

## 14. BUDGET

```
GET /api/budget/monthly?month=2026-02&site_id=...
PATCH /api/budget/monthly/{budget_id}  Body: { "allocated": float }
POST /api/budget/categories  Body: { "name", "parent_category" }
GET /api/budget/categories
POST /api/budget/recalculate  Body: { "month", "site_id" }
```

---

## 15. ROZNAMCHA (Petty Cash / Wallet)

```
GET /api/roznamcha/wallets
POST /api/roznamcha/wallets  Body: { "name", "wallet_type": "cash|bank|imprest", "owner_id", "site_id", "opening_balance" }
GET /api/roznamcha/wallets/{id}/ledger?from_date=...&to_date=...
POST /api/roznamcha/expenses  Body: { "wallet_id", "amount", "category", "site_id", "paid_to_name", "payment_date", "remarks" }
POST /api/roznamcha/transfers  Body: { "from_wallet_id", "to_wallet_id", "amount", "narration", "entry_date" }
GET /api/roznamcha/expense-review?site_id=...&category=...&from_date=...&to_date=...&checked_status=...
```

---

## 16. P2 MODULE (Commission Deals)

```
GET /api/p2/deals?party_id=...&from_date=...&to_date=...
POST /api/p2/deals  Body: { "party_id", "deal_date", "deal_amount", "commission_type": "fixed|percentage", "commission_value", "description" }
GET /api/p2/deals/{id}
POST /api/p2/deals/{id}/cancel
POST /api/p2/receipts  Body: { "deal_id", "amount_received", "receipt_date", "mode": "bank|upi|cash", "reference_no" }
GET /api/p2/dashboard
GET /api/p2/supplier-summary
```

---

## 17. WORK PROGRAMME (WP)

```
GET /api/wp/stages?site_id=...
POST /api/wp/stages  Body: { "site_id", "name", "description", "planned_start", "planned_end", "budget_amount" }
GET /api/wp/stages/{id}
PATCH /api/wp/stages/{id}
GET /api/wp/sites/{site_id}/progress-snapshot
GET /api/wp/sites/{site_id}/timeline-grid
GET /api/wp/stages/{id}/materials
POST /api/wp/stages/{id}/materials  Body: { "item_id", "planned_qty", "unit" }
GET /api/wp/reports/real-stock-status  (FROZEN - read only)
```

---

## 18. AUDIT TRAIL

```
GET /api/audit-logs
Params:
  - entity_type: challan|bill|payment|expense|project|site|party|staff_advance|receipt
  - user_id: string
  - from_date, to_date: date range
  - page, limit
Response: { "logs": [{ "action", "entity_type", "entity_id", "user_name", "user_phone", "created_at", "changes": {} }] }
```

---

## 19. SAVED FILTERS

```
GET /api/saved-filters?page=bills
POST /api/saved-filters  Body: { "page", "name", "filters": {} }
DELETE /api/saved-filters/{id}
```

---

## 20. EXPORTS

```
POST /api/export/report
Body: { "report_name", "data": {}, "format": "excel|pdf" }
Response: Binary file (xlsx or pdf)
```

---

## 21. FEATURE FLAG SYSTEM

The app uses feature flags (all stored in `/frontend/src/utils/featureFlags.js`):
- `FF_UI_THEME_V1`: Theme token system enabled
- `FF_MULTISELECT_V1`: Multi-select filters enabled
- Per-module flags for granular control

---

## 22. DATA MODELS REFERENCE

### Site Schema
```json
{
  "id": "uuid",
  "name": "Site Name",
  "code": "SITE-001",
  "is_office": false,
  "status": "active",
  "project_id": "uuid",
  "project_name": "Project Name"
}
```

### Party Schema
```json
{
  "id": "uuid",
  "party_type": "supplier|subcontractor|labour_contractor|staff|lender",
  "name": "Party Name",
  "phone": "9876543210",
  "gstin": "27XXXXX",
  "pan": "XXXXX",
  "bank_name": "SBI",
  "bank_account_no": "123456",
  "bank_ifsc": "SBIN0001234",
  "opening_balance": 0,
  "opening_balance_type": "cr|dr",
  "assigned_site_id": "uuid",
  "status": "active"
}
```

### Bill Schema (Full)
```json
{
  "id": "uuid",
  "bill_no": "BILL-001",
  "bill_date": "2026-01-15",
  "bill_type": "supplier_bill",
  "site_id": "uuid",
  "site_name": "Site Name",
  "party_id": "uuid",
  "party_name": "Supplier Name",
  "line_items": [
    {
      "item_id": "uuid",
      "item_name": "Cement",
      "quantity": 100,
      "rate": 350,
      "unit": "bags",
      "amount": 35000,
      "wp_stage_id": "uuid",
      "description": ""
    }
  ],
  "total_amount": 35000,
  "discount_type": "percentage",
  "discount_value": 0,
  "grand_total": 35000,
  "checked_status": "unchecked",
  "remarks": "",
  "created_at": "2026-01-15T10:00:00Z"
}
```

### Payment Schema (Full)
```json
{
  "id": "uuid",
  "payment_no": "PAY-001",
  "payment_date": "2026-01-15",
  "payment_type": "supplier_payment",
  "site_id": "uuid",
  "party_id": "uuid",
  "amount": 50000,
  "bank_account_id": "uuid",
  "bank_name": "SBI",
  "is_cash": false,
  "payment_reference": "UTR123456",
  "checked_status": "unchecked",
  "remarks": ""
}
```

---

## 23. FILTER PATTERNS (All List Pages)

All list endpoints support consistent filtering. Here are ALL filter params:

| Page | Site Filter | Party Filter | Type Filter | Date Filter | Status |
|---|---|---|---|---|---|
| Bills | `site_id` (comma-sep) | `party_id` | `bill_type` | `from_date`, `to_date` | `checked_status` |
| Payments | `site_id` | `party_id` | `payment_type` | same | `checked_status` |
| Challans | `site_id` | `party_id` | `status` | same | `checked_status` |
| Expenses | `site_id` | — | `category` | same | `checked_status` |
| Receipts | `site_id` | — | — | same | `checked_status` |
| Other Income | `site_id` | — | `income_source` | same | — |
| Site Transfers | `source_site_id`, `destination_site_id` | — | `status` | `date_from`, `date_to` | — |
| Inventory | `site_id` | — | — | — | — |
| Outstanding Payables | `site_ids` (comma-sep) | — | `party_types` (comma-sep) | `date_from`, `date_to` | — |
| Outstanding Receivables | `site_ids` | — | `receivable_types` | same | — |
| FD | `site_id` | — | `status` | — | — |
| BG | `site_id` | — | `status` | — | — |
| Salary Entries | `site_id` | — | — | `from_date`, `to_date` | `payment_status` |
| Loans | — | — | `status` | — | — |
| Staff Advances | — | — | `status` | — | — |
| Audit Trail | — | `user_id` | `entity_type` | `from_date`, `to_date` | — |

---

## 24. DESIGN SYSTEM / THEME

### CSS Variables (from theme-tokens.css)
```css
--sp-color-primary: #0d9488    /* teal */
--sp-color-success: #059669    /* green */
--sp-color-danger: #e11d48     /* rose */
--sp-color-warning: #ca8a04    /* yellow */
--sp-surface-bg: #f8fafc       /* page background */
--sp-surface-card: #ffffff     /* card background */
--sp-text-primary: #0f172a     /* main text */
--sp-text-muted: #94a3b8       /* muted text */
```

### Page Background Pattern
```css
background: linear-gradient(160deg, #f8fafc 0%, #f1f5f9 50%, #e2e8f0 100%)
```

### Card Component (FloatCard)
```jsx
<div style={{
  background: "linear-gradient(145deg, #ffffff, #f8fafc)",
  borderRadius: 16,
  borderTop: "1.5px solid rgba(255,255,255,0.9)",
  borderBottom: "3px solid rgba(ACCENT_RGB, 0.15)",
  boxShadow: "0 4px 8px rgba(ACCENT_RGB, 0.10), 0 16px 36px rgba(ACCENT_RGB, 0.14)"
}}>
```

### PALETTE Colors (per module)
```js
PALETTE[0] = { bg: 'linear-gradient(145deg,#f0fdfa,#ccfbf1)', accent: '#0d9488', shadow: '13,148,136' }  // teal
PALETTE[1] = { bg: '...#f5f3ff...#ede9fe', accent: '#7c3aed', shadow: '124,58,237' }  // violet
PALETTE[2] = { bg: '...#fff7ed...#fed7aa', accent: '#ea580c', shadow: '234,88,12' }  // orange
PALETTE[3] = { bg: '...#f0fdf4...#dcfce7', accent: '#059669', shadow: '5,150,105' }  // green
PALETTE[4] = { bg: '...#fff1f2...#ffe4e6', accent: '#e11d48', shadow: '225,29,72' }  // rose
PALETTE[5] = { bg: '...#fefce8...#fef9c3', accent: '#ca8a04', shadow: '202,138,4' }  // yellow
PALETTE[6] = { bg: '...#f0f9ff...#e0f2fe', accent: '#0891b2', shadow: '8,145,178' }  // cyan
```

### Module → Palette Mapping
- Dashboard: teal (PALETTE[0])
- Bills/Challans: rose (PALETTE[4])
- Payments: green (PALETTE[3])
- Expenses: orange/amber (PALETTE[2] / PALETTE[5])
- Govt Receipts: green (PALETTE[3])
- Ledgers/Ledger: violet (PALETTE[1])
- FD/BG: cyan (PALETTE[6])
- Salary: violet (PALETTE[1])
- P2: rose (PALETTE[4])
- WP: violet (PALETTE[1])
- Reports: varies per category
- Inventory: green (PALETTE[3])
- Site Transfers: teal (PALETTE[0])

---

## 25. COMPONENT LIBRARY

Pre-built shared components available:

### FilterComponents
```jsx
// Multi-select dropdown with search + portal (never gets hidden)
<MultiSelectDropdown
  options={[{ value: "id", label: "Name" }]}
  selected={[...ids]}
  onChange={v => setSelected(v)}
  placeholder="All Sites"
  allLabel="All Sites"
  data-testid="filter-site"
/>

// Standard report filter panel (site + party + date)
<ReportFilterPanel
  sites={sites}
  selectedSites={selectedSiteIds}
  onSitesChange={v => setSelectedSites(v)}
  showParty={true}
  selectedParty={partyId}
  onPartyChange={v => setPartyId(v)}
  showDate={true}
  dateFrom={dateFrom}
  dateTo={dateTo}
  onDateFromChange={v => setDateFrom(v)}
  onDateToChange={v => setDateTo(v)}
  onApply={fetchData}
  palette={PALETTE[0]}
  testId="my-filter-panel"
  extraFilters={<div>...extra filters...</div>}
/>
```

### ReportShell (standard report page wrapper)
```jsx
<ReportShell
  title="Expense Reports"
  subtitle="9 filterable expense reports"
  icon={Wallet}
  palette={PALETTE[2]}
  breadcrumbs={['Reports', 'Expense Reports']}
  onBack={() => navigate(-1)}
  actions={<Button>Export</Button>}
  testId="expense-reports"
>
  {children}
</ReportShell>

// For home view (report selection grid)
<ReportHomeGrid
  reports={catalog.reports}
  onSelect={handleSelect}
  testIdPrefix="expense-report"
/>
```

### ReportModal (standard modal)
```jsx
<ReportModal
  open={showModal}
  onClose={() => setShowModal(false)}
  title="Create Entry"
  subtitle="Fill in the details"
  palette={PALETTE[0]}
  size="md"  // sm|md|lg|xl
  testId="create-modal"
  footer={
    <ReportModalBtn label="Save" onClick={handleSave} palette={PALETTE[0]} />
  }
>
  {/* Form content */}
</ReportModal>
```

### Data Tables
```jsx
<ResponsiveTable
  columns={[
    { key: "bill_no", label: "Bill No", priority: 1, render: r => <span>{r.bill_no}</span> },
    { key: "amount", label: "Amount", priority: 1, align: "right", render: r => formatCurrency(r.amount) },
  ]}
  data={bills}
  testIdPrefix="bills"
  emptyMessage="No bills found"
  onRowClick={r => navigate(`/bills/${r.id}`)}
/>
```

---

## 26. PERMISSIONS SYSTEM

Every action is guarded by permission checks:

```js
const { hasPermission } = useAuth();
hasPermission('bill_view')    // can see bills list
hasPermission('bill_create')  // can create bills
hasPermission('bill_edit')    // can edit bills
```

### Permission Keys (full list)
```
bill_view, bill_create, bill_edit
payment_view, payment_create, payment_edit
challan_view, challan_create, challan_edit, challan_convert, challan_approve
expense_view, expense_create
receipt_view, receipt_create
inventory_view, inventory_create, inventory_approve
salary_view, salary_manage
loan_view, loan_manage
report_view, report_export
master_party, master_item, master_bank
admin_users, admin_designations
checking_view, checking_approve
```

---

## 27. UTILITY FUNCTIONS

```js
// Format currency (Indian format)
import { formatCurrency } from '../services/api';
formatCurrency(1234567.89) → "₹12,34,567.89"

// Format date
import { formatDate } from '../services/api';
formatDate("2026-01-15") → "15 Jan 2026"
```

---

## 28. ERROR HANDLING

All API errors return:
```json
{ "detail": "Error message here" }
```

HTTP codes:
- `200`: Success
- `401`: Unauthorized (wrong credentials or expired token)
- `403`: Forbidden (insufficient permissions)
- `404`: Not Found
- `422`: Validation Error (wrong input format)
- `429`: Rate Limit (too many login attempts)
- `503`: Database unavailable

---

## 29. COMPLETE ROUTES TABLE

| Route | Method | Auth | Description |
|---|---|---|---|
| `/api/auth/login` | POST | No | Login with company_code + phone |
| `/api/auth/signup/company` | POST | No | Register new company |
| `/api/auth/signup/employee` | POST | No | Register employee |
| `/api/auth/me` | GET | Yes | Get current user |
| `/api/sites` | GET | Yes | List all sites |
| `/api/parties` | GET/POST | Yes | Parties management |
| `/api/items` | GET/POST | Yes | Items catalogue |
| `/api/challans` | GET/POST | Yes | Challans CRUD |
| `/api/bills` | GET/POST | Yes | Bills CRUD |
| `/api/payments` | GET/POST | Yes | Payments CRUD |
| `/api/expenses` | GET/POST | Yes | Daily expenses |
| `/api/govt-receipts` | GET/POST | Yes | RA bill receipts |
| `/api/other-income` | GET/POST | Yes | Other income entries |
| `/api/checking/pending` | GET | Yes | Items pending verification |
| `/api/checking/{module}/{id}/verify` | POST | Yes | Approve/reject entry |
| `/api/ledgers/{party_id}` | GET | Yes | Party ledger |
| `/api/outstanding/payables` | GET | Yes | Outstanding payables |
| `/api/outstanding/receivables` | GET | Yes | Outstanding receivables |
| `/api/inventory/dashboard` | GET | Yes | Inventory overview |
| `/api/inventory/stock` | GET | Yes | Current stock levels |
| `/api/inventory/grn` | POST | Yes | Record material receipt |
| `/api/inventory/consumption` | POST | Yes | Record material use |
| `/api/site-transfers` | GET/POST | Yes | Site-to-site transfers |
| `/api/salary/staff` | GET/POST | Yes | Staff payroll setup |
| `/api/salary/payroll/run` | POST | Yes | Run payroll for month |
| `/api/salary/slips` | GET | Yes | Salary slips |
| `/api/loans-v2` | GET/POST | Yes | Loans management |
| `/api/staff-advances` | GET/POST | Yes | Staff advances |
| `/api/fd` | GET/POST | Yes | Fixed deposits |
| `/api/bg` | GET/POST | Yes | Bank guarantees |
| `/api/dashboard/stats` | GET | Yes | Dashboard KPIs |
| `/api/simple-reports/catalog` | GET | Yes | Report categories |
| `/api/simple-reports/company/detailed-analysis` | GET | Yes | Full company KPI report |
| `/api/expense-reports/catalog` | GET | Yes | Expense report list |
| `/api/budget/monthly` | GET | Yes | Monthly budget |
| `/api/roznamcha/wallets` | GET/POST | Yes | Petty cash wallets |
| `/api/p2/deals` | GET/POST | Yes | Commission deals |
| `/api/wp/stages` | GET/POST | Yes | Work programme stages |
| `/api/audit-logs` | GET | Yes | Audit trail |
| `/api/health` | GET | No | System health check |
| `/api/export/report` | POST | Yes | Export to Excel/PDF |

---

## 30. KNOWN EDGE CASES & BUSINESS RULES

1. **FY (Financial Year)**: April 1 to March 31. Default date range for reports.

2. **bill_type vs party_type mapping**:
   - `supplier_bill` ← bills from `supplier` parties
   - `subcontractor_bill` ← bills from `subcontractor` parties
   - `labour_bill` ← bills from `labour_contractor` parties
   - `staff_claim` ← bills from `staff` parties

3. **Challan → Bill conversion**: Approved challans can be converted to bills automatically.

4. **Site transfer affects stock**: Transfers move inventory between sites and affect stock levels.

5. **Salary allocation**: Staff can be allocated across multiple sites (percentage-based).

6. **Outstanding calculation**: `outstanding = total_bills - total_payments` per party.

7. **Checking module**: All entries (bills, payments, challans) start as `unchecked`. Owner/admin can verify them.

8. **Multi-site company**: One company can have multiple sites. Reports can be filtered by site or aggregate all.

9. **Office site**: Each company has one "office" site (`is_office: true`). This is the HQ/admin site.

10. **Rate limiting**: Login is rate-limited: max 5 attempts per minute per IP.

---

## 31. QUICK START FOR APP AGENT

1. **Authenticate**: POST `/api/auth/login` → get token
2. **Load sites**: GET `/api/sites` → populate site dropdown
3. **Load parties**: GET `/api/masters/smart/parties` → for dropdowns
4. **Build pages** using the filter patterns above
5. **Use MultiSelectDropdown** for all multi-value filters (portal-based, never gets hidden)
6. **Use ReportFilterPanel** for report pages
7. **Use FloatCard** for all content cards
8. **Use ReportModal** for all create/edit dialogs

---

*Document generated from Site Pe ERP v2.0 — Feb 2026*
