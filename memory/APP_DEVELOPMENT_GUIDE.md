# CONSTRUCTION ERP — MOBILE APP DEVELOPMENT GUIDE
# Everything needed to build a mobile app connected to this backend
# Generated: 2026-02-16

## CONNECTION
```
BASE_URL: https://erp-spacex-hardened.preview.emergentagent.com
OpenAPI JSON: https://erp-spacex-hardened.preview.emergentagent.com/openapi.json
Swagger UI: https://erp-spacex-hardened.preview.emergentagent.com/docs
NOTE: /openapi.json is at ROOT, NOT /api/openapi.json
```

## AUTHENTICATION FLOW
```
Step 1: POST /api/auth/login
  Body: {"company_code":"3345","phone":"9876543210"}
  Response: {
    "token": "eyJhbGciOiJIUzI1NiJ9...",
    "user": {
      "id": "uuid",
      "name": "Rajesh Sharma",
      "phone": "9876543210",
      "is_owner": true,
      "is_admin": true,
      "permissions": ["bill_create","bill_view","payment_create",...54 total],
      "assigned_site_ids": []
    },
    "company": {
      "id": "uuid",
      "name": "Sharma Construction Pvt Ltd",
      "code": "3345"
    }
  }

Step 2: Store token. Add to ALL subsequent requests:
  Header: Authorization: Bearer <token>

Step 3: To check current user:
  GET /api/auth/me → same user+company object
```

## RESPONSE KEY MAPPING (critical — use exact keys)
```
GET /api/bills              → response.bills[]         + total, page, limit, pages
GET /api/challans           → response.challans[]       + total, page, limit, pages
GET /api/payments           → response.payments[]       + total, page, limit, pages
GET /api/expenses           → response.expenses[]       + total, page, limit, pages
GET /api/govt-receipts      → response.receipts[]       + total, page, limit, pages
GET /api/sites              → response.sites[]
GET /api/parties            → response.parties[]
GET /api/items              → response.items[]
GET /api/bank-accounts      → response.accounts[]       (NOT bank_accounts!)
GET /api/loans              → response.loans[]
GET /api/staff-advances     → response.advances[]
GET /api/users              → response.users[]
GET /api/designations       → response.designations[]
GET /api/permissions        → response.permissions[]
GET /api/payment-types      → response.payment_types[]
GET /api/projects           → response.projects[]
GET /api/salary/entries     → response.entries[]         + total, page, pages
GET /api/checking/pending   → response.entries[]         + total
GET /api/roznamcha/wallets  → response.wallets[]
GET /api/p2/deals           → response.deals[]           + total, page, pages
GET /api/fd-bg/fd           → response.fds[]             + total
GET /api/fd-bg/bg           → response.bgs[]             + total
GET /api/site-transfers     → response.transfers[]       + total, page, pages
GET /api/inventory/stock    → response.stocks[]          + total
GET /api/admin/backups      → response.logs[] + files[] + config{}
GET /api/saved-filters      → response.filters[]
GET /api/masters/units            → response.units[]
GET /api/masters/item-categories  → response.categories[]
GET /api/masters/expense-categories → response.categories[]
GET /api/masters/labour-categories  → response.categories[]
GET /api/masters/hsn-codes        → response.hsn_codes[]
GET /api/masters/departments      → response.departments[]
GET /api/masters/vehicles         → response.vehicles[]
GET /api/masters/equipment        → response.equipment[]
GET /api/masters/cost-centers     → response.cost_centers[]
GET /api/masters/rate-contracts   → response.contracts[]
GET /api/masters/item-unit-mappings     → response.mappings[]
GET /api/masters/item-supplier-mappings → response.mappings[]
GET /api/masters/site-party-mappings    → response.mappings[]

Smart Search (typeahead):
GET /api/masters/smart/parties?search=X&limit=20  → response.parties[]
GET /api/masters/smart/items?search=X&limit=20    → response.items[]
GET /api/masters/smart/suppliers?search=X&limit=20 → response.suppliers[]
GET /api/masters/smart/vehicles?search=X&limit=20  → response.vehicles[]

Detail:
GET /api/bills/{id}          → response.bill{}
GET /api/challans/{id}       → response.challan{}
GET /api/payments/{id}       → response.payment{}
GET /api/expenses/{id}       → response.expense{}

Create:
POST /api/bills              → response.message + response.bill{}
POST /api/payments           → response.message + response.payment{}
```

## DASHBOARD RESPONSE STRUCTURE
```
GET /api/dashboard/stats → {
  challans: {total: 0, unchecked: 0, total_amount: 0},
  bills: {total: 0, unchecked: 0, total_amount: 0},
  payments: {total: 0, unchecked: 0, total_amount: 0},
  expenses: {total: 0, unchecked: 0, total_amount: 0},
  receipts: {total: 0, total_gross: 0, total_net: 0},
  total_unchecked: 0,
  pending_users: 1
}

GET /api/dashboard/analytics → {
  site_spending: [{site_name, total}],
  monthly_trend: [{month, bills, payments, receipts}],
  expense_categories: [{category, amount}],
  party_distribution: [{party_type, count, total_amount}],
  top_parties: [{name, amount, bills}],
  period: {from, to}
}

GET /api/dashboard/recent-activity → {
  activities: [{type, description, amount, date, user_name}]
}
```

## FILTER PATTERNS (common across all endpoints)
```
Date range:     from_date=2025-01-01&to_date=2026-12-31
                (some use date_from/date_to instead)
Site filter:    site_id=<uuid>  (single)
                site_ids=<uuid1>,<uuid2>  (multi, comma-separated)
Party filter:   party_id=<uuid>  or  party_ids=<uuid1>,<uuid2>
Pagination:     page=1&limit=50  (default: page=1, limit=50)
Check status:   checked_status=unchecked|checked|rejected
Search:         search=<text>  (for smart dropdowns)
All filters are OPTIONAL. Omit = return all.
```

## ENUM VALUES
```
party_type:      supplier | subcontractor | labour_contractor | staff | lender
bill_type:       supplier_bill | subcontractor_bill | labour_bill | staff_claim | office_expense | site_transfer_bill
payment_type:    supplier_payment | subcontractor_payment | labour_payment | staff_salary | staff_advance | staff_reimbursement | interest_payment | loan_repayment
checked_status:  unchecked | checked | rejected
challan_status:  submitted | approved | converted | office_edited
fd_status:       ACTIVE | MATURED | BROKEN | CLOSED
bg_status:       ACTIVE | CLOSED | EXPIRED | CLAIMED
loan_status:     active | closed
advance_status:  outstanding | settled | partially_settled
wallet_type:     STAFF | SITE | HQ
unit_type:       weight | volume | count | length | area
owner_type:      own | hired
vehicle_type:    truck | tipper | tanker | jcb | crane | other
period:          fy | q1 | q2 | q3 | q4 | ytd | last30 | last90 | custom
commission_type: PERCENT | FLAT
adjustment_type: increase | decrease
roznamcha_entry: credit | debit
payment_mode:    cash | cheque | bank | neft | rtgs | upi
```

## BUSINESS WORKFLOW SEQUENCES

### Workflow 1: Supplier Purchase
```
1. Create Site:     POST /api/sites {project_id, name, code}
2. Create Supplier: POST /api/parties {party_type:"supplier", name, phone}
3. Create Item:     POST /api/items {name, unit:"kg"}
4. Create Challan:  POST /api/challans {challan_date, site_id, party_id, line_items:[{item_name,qty,rate}]}
5. Convert to Bill: POST /api/challans/{id}/convert-to-bill
   OR Create Bill:  POST /api/bills {bill_date, bill_type:"supplier_bill", site_id, party_id, party_type:"supplier", line_items, grand_total}
6. Make Payment:    POST /api/payments {payment_date, payment_type:"supplier_payment", site_id, party_id, party_type:"supplier", amount}
7. Check Ledger:    GET /api/ledgers/{party_id}
```

### Workflow 2: Government Receipt
```
1. Create Receipt:  POST /api/govt-receipts {receipt_date, site_id, gross_amount, tds_deduction, net_amount}
2. View Reports:    GET /api/simple-reports/sites/money-snapshot
```

### Workflow 3: Employee Onboarding
```
1. Employee signs up:   POST /api/auth/signup/employee {company_code:"3345", phone, name}
2. Admin sees pending:  GET /api/users/pending
3. Admin approves:      POST /api/users/approve {user_id, designation_id, assigned_site_ids:[]}
4. Employee can login:  POST /api/auth/login {company_code:"3345", phone}
```

### Workflow 4: Daily Expense (Roznamcha)
```
1. Create Wallet:   POST /api/roznamcha/wallets {wallet_type:"SITE", owner_id:<site_id>, name, opening_balance}
2. Transfer Money:  POST /api/roznamcha/transfer {from_wallet_id, to_wallet_id, amount, entry_date}
3. Record Expense:  POST /api/roznamcha/expense {wallet_id, amount, entry_date, site_id, paid_to_name, category, purpose}
4. View Ledger:     GET /api/roznamcha/ledger/{wallet_id}
```

### Workflow 5: Salary Payment
```
1. Create Staff:    POST /api/parties {party_type:"staff", name, phone}
2. Pay Salary:      POST /api/salary/entries {staff_party_id, amount, salary_month:"2026-02", payment_date, payment_mode}
```

### Workflow 6: P2 Commission Deal
```
1. Create Supplier: POST /api/parties {party_type:"supplier", name}
2. Create Deal:     POST /api/p2/deals {deal_date, counterparty_party_id, bill_amount, commission_type:"PERCENT", commission_rate_or_amount:3}
3. Record Receipt:  POST /api/p2/receipts {p2_deal_id, receipt_date, amount_received}
```

### Workflow 7: Fixed Deposit & Bank Guarantee
```
1. Create FD:       POST /api/fd-bg/fd {site_id, bank_account_id, fd_number, principal_amount, start_date, maturity_date}
2. Create BG:       POST /api/fd-bg/bg {site_id, bg_number, bank_account_id, bg_amount, issue_date, expiry_date, linked_fd_id}
3. Add BG Charge:   POST /api/fd-bg/bg/{bg_id}/charges {charge_date, charge_type, amount}
```

### Workflow 8: Site-to-Site Transfer
```
1. Create Transfer: POST /api/site-transfers {transfer_date, source_site_id, destination_site_id, line_items, vehicle_no}
2. Quick Complete:  POST /api/site-transfers/{id}/quick-complete
```

### Workflow 9: Inventory
```
1. GRN:             POST /api/inventory/grn {grn_date, site_id, party_id, items:[{item_id, quantity, rate}]}
2. Consumption:     POST /api/inventory/consumption {consumption_date, site_id, items:[{item_id, quantity}]}
3. Transfer:        POST /api/inventory/transfer {transfer_date, from_site_id, to_site_id, items:[{item_id, quantity}]}
4. Stock Check:     GET /api/inventory/stock?site_id=X
5. Stock Ledger:    GET /api/inventory/stock-ledger/{item_id}?site_id=X
```

### Workflow 10: Verification/Checking
```
1. View Pending:    GET /api/checking/pending?module=bills
2. Verify Entry:    POST /api/checking/bills/{bill_id}/verify {checked_status:"checked", comment:"verified"}
```

## REPORT CATALOG STRUCTURE
```
GET /api/simple-reports/catalog → {sections: [
  {id:"suppliers", name:"Suppliers", reports:[
    {id:"due-summary", name:"Supplier Due Summary", endpoint:"/suppliers/due-summary"},
    {id:"item-spend", name:"Supplier Item Spend", endpoint:"/suppliers/item-spend"},
    ...
  ]},
  {id:"sites", name:"Sites", reports:[...]},
  {id:"company", name:"Company Profit & Summary", reports:[
    ...
    {id:"detailed-analysis", name:"Company Detailed – 40 Point Analysis + Site Summary", endpoint:"/company/detailed-analysis"},
  ]},
  {id:"people", name:"People", reports:[...]},
  {id:"payments", name:"Payments", reports:[...]},
]}

GET /api/reports/catalog → {total_reports:60, sections: [
  {id:"financial", name:"Financial Reports", reports:[
    {id:"summary", name:"Financial Summary", endpoint:"/financial/summary"},
    ...
  ]},
  {id:"parties", name:"Party Reports", reports:[...]},
  {id:"projects", name:"Project Reports", reports:[...]},
  {id:"inventory", name:"Inventory Reports", reports:[...]},
  {id:"operations", name:"Operations Reports", reports:[...]},
]}

To fetch a report:
  Simple:       GET /api/simple-reports{endpoint}
  Comprehensive: GET /api/reports{endpoint}
  Expense:      GET /api/expense-reports{endpoint}
  Inventory:    GET /api/inventory-reports{endpoint}
  Detailed:     GET /api/detailed-reports{endpoint}
  Roznamcha:    GET /api/roznamcha-reports{endpoint}
  P2:           GET /api/p2-reports{endpoint}
  FD/BG:        GET /api/fd-bg-reports{endpoint}
  Site Transfer: GET /api/site-transfer-reports{endpoint} (if exists)
```

## LEDGER SYSTEM
```
GET /api/ledgers/{party_id}
  Optional: ?from_date=X&to_date=X&site_ids=id1,id2
  Response: {
    party: {id, name, party_type, opening_balance, opening_balance_type},
    entries: [{date, type:"bill"|"payment", ref_no, site_name, description, remarks, debit, credit, balance}],
    summary: {opening_balance, total_debit, total_credit, closing_balance},
    filters_applied: {from_date, to_date, site_ids:[]}
  }

Export:
  GET /api/ledgers/{party_id}/export/excel?from_date=X&to_date=X&site_ids=X → .xlsx file
  GET /api/ledgers/{party_id}/export/pdf?from_date=X&to_date=X&site_ids=X → .pdf file
```

## DATA MODEL RELATIONSHIPS
```
Company (1) ──has──► Sites (many)
Company (1) ──has──► Users (many)
Company (1) ──has──► Parties (many: suppliers, staff, subcontractors, lenders)
Company (1) ──has──► Items (many)
Company (1) ──has──► Bank Accounts (many)
Company (1) ──has──► Projects (many)

Project (1) ──has──► Sites (many)
Site (1) ──has──► Bills (many)
Site (1) ──has──► Challans (many)
Site (1) ──has──► Payments (many)
Site (1) ──has──► Expenses (many)
Site (1) ──has──► Govt Receipts (many)

Party (1) ──has──► Bills (many, as supplier)
Party (1) ──has──► Payments (many, as recipient)
Party (1) ──has──► Ledger Entries (derived from bills + payments)

Bill has: line_items[], charges (transport, labour, other, GST), grand_total
Challan can convert to Bill
Payment references Bills (bill_references[])

Roznamcha: Wallet → Ledger Entries (transfers, expenses, adjustments)
P2: Deal → Receipts
FD: Fixed Deposit → Linked BG
BG: Bank Guarantee → Charges
Loan: Loan → Interest Entries
Salary: Staff Party → Salary Entries
Inventory: Item + Site → Stock (GRN increases, Consumption decreases, Transfer moves)
```

## PERMISSIONS LIST (54 permissions)
```
The user object contains permissions[]. Check these before showing features:

bill_create, bill_view, bill_edit, bill_delete, bill_check
challan_create, challan_view, challan_edit, challan_delete, challan_check, challan_approve
payment_create, payment_view, payment_edit, payment_delete, payment_check
expense_create, expense_view, expense_edit, expense_delete, expense_check
receipt_create, receipt_view, receipt_edit, receipt_delete
master_party, master_item, master_site, master_bank
report_view, report_export
checking_verify
user_manage, user_approve
designation_manage
salary_create, salary_view
loan_manage
advance_manage
roznamcha_manage, roznamcha_view
p2_manage, p2_view
inventory_manage, inventory_view
fd_bg_manage, fd_bg_view
site_transfer_manage, site_transfer_view
profit_settings
backup_manage
```

## MOBILE APP SCREEN SUGGESTIONS
```
1. Login Screen (company_code + phone)
2. Dashboard (stats + charts from /api/dashboard/*)
3. Bills List + Create + Detail
4. Challans List + Create + Detail + Approve + Convert
5. Payments List + Create + Detail
6. Expenses (Daily Kharch) List + Create
7. Govt Receipts List + Create
8. Site Transfers List + Create + Quick Complete
9. Ledgers (select party → view transactions)
10. Reports Hub (catalogs → report views)
11. Checking/Verification (pending items → verify)
12. Salary Entry
13. Party Management (CRUD)
14. Site Management (CRUD)
15. Settings (Banks, Users, Designations, Backup)
16. Roznamcha (Wallets, Transfers, Expenses)
17. P2 Deals (if used)
18. FD/BG Management (if used)
19. Inventory (Stock, GRN, Consumption, Transfers)
```

## IMPORTANT NOTES FOR APP DEVELOPER
```
1. ALL dates are strings in "YYYY-MM-DD" format
2. ALL amounts are numbers (not strings)
3. ALL IDs are UUID strings
4. Pagination: page starts at 1, default limit=50
5. company_id is auto-injected from JWT — never send it in requests
6. site_id is REQUIRED for most transaction creates
7. party_type must match the party's actual type
8. line_items is an array of objects for bills/challans
9. The token expires — handle 401 by re-logging
10. Empty lists return [] not null
11. bank-accounts response key is "accounts" NOT "bank_accounts"
12. Multi-value filters use comma: site_ids=id1,id2,id3
```
