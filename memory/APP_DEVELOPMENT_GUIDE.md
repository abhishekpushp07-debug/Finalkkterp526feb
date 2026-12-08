# CONSTRUCTION ERP — COMPLETE FEATURE-BY-FEATURE BLUEPRINT
# Every screen, every field, every validation, every API call, every dropdown
# Use this to build a pixel-perfect mobile app

===============================================================================
BASE URL: https://kkt-construction-erp--0j3lwram.preview.emergentagent.com
AUTH: POST /api/auth/login {"company_code":"3345","phone":"9876543210"}
ALL CALLS NEED: Authorization: Bearer <token>
OpenAPI: GET /api/openapi-spec (returns JSON with all 359 endpoints)
===============================================================================

################################################################################
FEATURE 1: LOGIN
################################################################################
Screen: Login
API: POST /api/auth/login
Fields:
  - company_code: text, 4 digits, REQUIRED
  - phone: text, phone number, REQUIRED
Request:  {"company_code":"3345","phone":"9876543210"}
Response: {"token":"eyJ...","user":{id,name,phone,is_owner,is_admin,permissions:[54 items],assigned_site_ids:[]},"company":{id,name,code}}
After login: Store token, store user object, navigate to Dashboard
Links: "Create Company" → Signup, "Join Company" → Employee Signup

################################################################################
FEATURE 2: COMPANY SIGNUP (Admin creates company)
################################################################################
Screen: Create Company
API: POST /api/auth/signup/company
Fields:
  - company_name: text, REQUIRED (e.g. "Sharma Construction Pvt Ltd")
  - owner_name: text, REQUIRED (e.g. "Rajesh Sharma")
  - company_code: text, exactly 4 digits, REQUIRED, user CHOOSES this (e.g. "3345")
  - phone: text, phone number, REQUIRED
Validation: company_code must be unique (server returns error if taken)
Request:  {"company_name":"...","owner_name":"...","phone":"...","company_code":"3345"}
Response: {"message":"Company created","token":"...","company_code":"3345","user":{...}}
After signup: Show company code prominently, tell user to share with employees

################################################################################
FEATURE 3: EMPLOYEE SIGNUP (Employee joins company)
################################################################################
Screen: Join Company
API: POST /api/auth/signup/employee
Fields:
  - company_code: text, 4 digits, REQUIRED (given by admin)
  - phone: text, REQUIRED
  - name: text, REQUIRED
Request:  {"company_code":"3345","phone":"8888888888","name":"Suresh Kumar"}
Response: {"message":"Registration successful. Waiting for admin approval."}
After signup: Show "Pending Approval" message. User CANNOT login until approved.

################################################################################
FEATURE 4: DASHBOARD
################################################################################
Screen: Dashboard (main home screen after login)
APIs:
  GET /api/dashboard/stats → {challans:{total,unchecked,total_amount}, bills:{...}, payments:{...}, expenses:{...}, receipts:{total,total_gross,total_net}, total_unchecked, pending_users}
  GET /api/dashboard/analytics?site_ids=&from_date=&to_date= → {site_spending:[{site_name,total}], monthly_trend:[{month,bills,payments,receipts}], expense_categories:[], party_distribution:[], top_parties:[]}
  GET /api/dashboard/recent-activity?limit=10 → {activities:[{type,description,amount,date,user_name}]}
Sections:
  1. KPI Cards: Challans count, Bills total ₹, Payments total ₹, Expenses total ₹, Govt Receipts total ₹
  2. Alert: "X entries pending verification" + "X users awaiting approval"
  3. Charts: Monthly trend (line chart: bills vs payments vs receipts), Site spending (bar chart), Expense categories (pie)
  4. Quick Actions: New Bill, New Payment, New Challan, New Expense
  5. Recent Activity: list of recent transactions
Filters: date range (from_date, to_date), site selector (site_ids comma-separated)

################################################################################
FEATURE 5: BILLS (List + Create + Detail + Edit)
################################################################################
--- 5a: Bills List ---
API: GET /api/bills?site_id=&party_id=&bill_type=&checked_status=&from_date=&to_date=&page=1&limit=50
Response: {bills:[{id,bill_no,bill_date,bill_type,site_id,site_name,party_id,party_name,party_type,grand_total,checked_status,remarks,created_at}], total, page, limit, pages}
Filters: site (dropdown), bill_type (dropdown: supplier_bill|subcontractor_bill|labour_bill), checked_status (unchecked|checked|rejected), date range
Each row shows: bill_no, date, party name, site name, amount, status badge
Actions per row: View detail, Edit

--- 5b: Create Bill ---
API: POST /api/bills
PREREQUISITE: Must have at least 1 site and 1 party(supplier) created first
Fields:
  - bill_date: date, REQUIRED, default today
  - bill_type: dropdown REQUIRED (supplier_bill, subcontractor_bill, labour_bill, staff_claim, office_expense)
  - site_id: dropdown of sites, REQUIRED (GET /api/sites → sites[])
  - party_id: searchable dropdown, REQUIRED (GET /api/masters/smart/parties?party_type=supplier&search=X → parties[])
  - party_type: auto-set based on bill_type (supplier_bill→supplier, subcontractor_bill→subcontractor, labour_bill→labour_contractor)
  - line_items: array of rows, each row:
      item_name: text or searchable dropdown (GET /api/masters/smart/items?search=X → items[])
      quantity: number
      rate: number
      unit: text (nos, kg, mt, etc.)
      amount: auto-calculated = quantity × rate
  - subtotal: auto-sum of line_items amounts
  - discount_type: flat or percent
  - discount_value: number
  - discount_amount: auto-calculated
  - transport_charge: number, default 0
  - labour_charge: number, default 0
  - other_charge: number, default 0
  - gst_percent: number, default 0
  - gst_amount: auto-calculated
  - grand_total: auto-calculated = subtotal - discount + charges + gst
  - due_date: date, optional
  - remarks: textarea, optional
Request body: {"bill_date":"2026-02-16","bill_type":"supplier_bill","site_id":"uuid","party_id":"uuid","party_type":"supplier","line_items":[{"item_name":"Cement","quantity":100,"rate":350,"unit":"bag","amount":35000}],"subtotal":35000,"grand_total":35000}
Response: {"message":"Bill created","bill":{...}}

--- 5c: Bill Detail ---
API: GET /api/bills/{bill_id}
Response: {bill:{id,bill_no,bill_date,bill_type,site_id,site_name,party_id,party_name,line_items:[],subtotal,discount_amount,transport_charge,labour_charge,other_charge,gst_amount,grand_total,checked_status,remarks,created_by,created_at}}
Shows: Full bill with line items table, charges breakdown, total, status, remarks

--- 5d: Edit Bill ---
API: PUT /api/bills/{bill_id}
Same fields as create. Send full object.

################################################################################
FEATURE 6: CHALLANS (List + Create + Detail + Approve + Convert to Bill)
################################################################################
--- 6a: Challans List ---
API: GET /api/challans?site_id=&party_id=&status=&checked_status=&from_date=&to_date=&page=1&limit=50
Response: {challans:[{id,challan_no,challan_date,site_id,site_name,party_id,party_name,status,checked_status,grand_total}], total, page, limit, pages}
Status values: submitted, approved, converted, office_edited

--- 6b: Create Challan ---
API: POST /api/challans
Fields:
  - challan_date: date, REQUIRED
  - site_id: dropdown, REQUIRED
  - party_id: searchable dropdown (suppliers)
  - party_type: default "supplier"
  - vehicle_no: text or searchable (GET /api/masters/smart/vehicles?search=X)
  - line_items: [{item_name, quantity, rate, unit, amount, remarks}]
  - charges: discount, transport, labour, other, gst (same as bill)
  - grand_total: calculated
  - remarks: optional

--- 6c: Approve Challan ---
API: POST /api/challans/{challan_id}/approve
No body needed. Changes status to "approved".

--- 6d: Convert Challan to Bill ---
API: POST /api/challans/{challan_id}/convert-to-bill
Creates a new bill from the challan data. Returns the new bill.

################################################################################
FEATURE 7: PAYMENTS (List + Create + Detail)
################################################################################
--- 7a: Payments List ---
API: GET /api/payments?site_id=&party_id=&payment_type=&bank_account_id=&checked_status=&from_date=&to_date=&page=1&limit=50
Response: {payments:[{id,payment_no,payment_date,payment_type,site_id,site_name,party_id,party_name,amount,is_cash,bank_name,reference_no,checked_status}], total, page, limit, pages}

--- 7b: Create Payment ---
API: POST /api/payments
PREREQUISITE: Must have site + party + bank account
Fields:
  - payment_date: date, REQUIRED
  - payment_type: dropdown, REQUIRED
    Values: supplier_payment, subcontractor_payment, labour_payment, staff_salary, staff_advance, staff_reimbursement
    NOTE: Dropdown data from GET /api/payment-types → payment_types[]
  - site_id: dropdown, REQUIRED
  - party_id: searchable dropdown, REQUIRED
    NOTE: party_type changes based on payment_type:
      supplier_payment → party_type="supplier"
      subcontractor_payment → party_type="subcontractor"
      labour_payment → party_type="labour_contractor"
      staff_salary/advance → party_type="staff"
  - party_type: auto-set from payment_type
  - amount: number, REQUIRED
  - is_cash: toggle/switch, default false
  - bank_account_id: dropdown (GET /api/bank-accounts → accounts[]), REQUIRED if not cash
  - reference_no: text, optional (cheque/NEFT ref)
  - bill_references: array of bill IDs this payment is against (optional)
  - remarks: textarea, optional
Request: {"payment_date":"2026-02-16","payment_type":"supplier_payment","site_id":"uuid","party_id":"uuid","party_type":"supplier","amount":50000,"is_cash":false,"bank_account_id":"uuid","reference_no":"NEFT123"}

################################################################################
FEATURE 8: DAILY EXPENSES (Kharch) (List + Create)
################################################################################
--- 8a: Expenses List ---
API: GET /api/expenses?site_id=&category=&checked_status=&from_date=&to_date=&page=1&limit=50
Response: {expenses:[{id,expense_no,expense_date,site_id,site_name,category,description,amount,is_cash,checked_status}], total, page, limit, pages}

--- 8b: Create Expense ---
API: POST /api/expenses
Fields:
  - expense_date: date, REQUIRED
  - site_id: dropdown, REQUIRED
  - category: dropdown, REQUIRED
    Hardcoded values: fuel, food, travel, material, labour, maintenance, office, miscellaneous, transport, utilities, repair
  - description: text, REQUIRED
  - amount: number, REQUIRED
  - is_cash: toggle, default true
  - party_id: optional (link to a party)
  - bank_account_id: dropdown if not cash
  - remarks: optional

################################################################################
FEATURE 9: GOVERNMENT RECEIPTS (List + Create)
################################################################################
--- 9a: Receipts List ---
API: GET /api/govt-receipts?site_id=&checked_status=&from_date=&to_date=&page=1&limit=50
Response: {receipts:[{id,receipt_no,receipt_date,site_id,site_name,ra_bill_no,gross_amount,tds_deduction,gst_deduction,retention_deduction,other_deduction,net_amount,payment_mode,cheque_no}], total, page, limit, pages}

--- 9b: Create Receipt ---
API: POST /api/govt-receipts
Fields:
  - receipt_date: date, REQUIRED
  - site_id: dropdown, REQUIRED
  - ra_bill_no: text (RA bill reference)
  - gross_amount: number, REQUIRED (full amount from govt)
  - tds_deduction: number, default 0
  - gst_deduction: number, default 0
  - retention_deduction: number, default 0
  - other_deduction: number, default 0
  - net_amount: number, REQUIRED = gross - all deductions (auto-calculate)
  - payment_mode: dropdown (cheque, neft, rtgs, upi), default "cheque"
  - cheque_no: text, optional
  - bank_account_id: dropdown
  - remarks: optional

################################################################################
FEATURE 10: PARTIES / SUPPLIERS (List + Create + Edit)
################################################################################
API List: GET /api/parties?party_type=supplier&status=active
API Create: POST /api/parties
API Detail: GET /api/parties/{id}
API Edit: PUT /api/parties/{id}
Fields:
  - party_type: dropdown, REQUIRED (supplier, subcontractor, labour_contractor, staff, lender)
  - name: text, REQUIRED
  - code: text, optional (auto-generated like SUP001)
  - phone: text
  - email: text
  - address: textarea
  - gstin: text (GST number)
  - pan: text
  - bank_name: text
  - bank_account_no: text
  - bank_ifsc: text
  - opening_balance: number, default 0
  - opening_balance_type: dropdown (cr, dr), default "cr"
  - assigned_site_id: dropdown (assign to a site)
Tabs on list: Suppliers | Subcontractors | Labour | Staff | Lenders (filter by party_type)

################################################################################
FEATURE 11: SITES (List + Create)
################################################################################
API List: GET /api/sites → {sites:[{id,name,code,address,is_office,project_id,project_name}]}
API Create: POST /api/sites
PREREQUISITE: Must have at least 1 project
Fields:
  - project_id: dropdown, REQUIRED (GET /api/projects → projects[])
  - name: text, REQUIRED
  - code: text, REQUIRED
  - address: text
  - is_office: toggle, default false
NOTE: One OFFICE site is auto-created per company. Additional sites are execution sites.

################################################################################
FEATURE 12: PROJECTS (List + Create)
################################################################################
API List: GET /api/projects → {projects:[{id,name,code,description,client_name,work_order_no,work_order_value}]}
API Create: POST /api/projects
Fields:
  - name: text, REQUIRED
  - code: text, REQUIRED
  - description: text
  - client_name: text
  - work_order_no: text
  - work_order_value: number

################################################################################
FEATURE 13: ITEMS (List + Create + Edit)
################################################################################
API List: GET /api/items?category= → {items:[{id,name,code,unit,hsn_code,category}]}
API Create: POST /api/items
API Edit: PUT /api/items/{id}
Fields:
  - name: text, REQUIRED
  - code: text
  - unit: text, REQUIRED (nos, kg, mt, ltr, sqm, sqft, bag, etc.)
  - hsn_code: text
  - category: text
  - description: text

################################################################################
FEATURE 14: BANK ACCOUNTS (List + Create + Edit)
################################################################################
API List: GET /api/bank-accounts → {accounts:[{id,bank_name,account_name,account_no,ifsc_code,branch,opening_balance}]}
  NOTE: Response key is "accounts" NOT "bank_accounts"
API Create: POST /api/bank-accounts
API Edit: PUT /api/bank-accounts/{id}
Fields:
  - bank_name: text, REQUIRED (e.g. "State Bank of India")
  - account_name: text, REQUIRED (e.g. "Sharma Construction")
  - account_no: text, REQUIRED
  - ifsc_code: text, REQUIRED
  - branch: text
  - opening_balance: number, default 0

################################################################################
FEATURE 15: LEDGERS (View + Filter + Export)
################################################################################
API: GET /api/ledgers/{party_id}?from_date=&to_date=&site_ids=id1,id2
Response: {
  party: {id,name,party_type,opening_balance,opening_balance_type},
  entries: [{date,type:"bill"|"payment",ref_no,site_name,description,remarks,debit,credit,balance}],
  summary: {opening_balance,total_debit,total_credit,closing_balance},
  filters_applied: {from_date,to_date,site_ids:[]}
}
Export Excel: GET /api/ledgers/{party_id}/export/excel?from_date=&to_date=&site_ids=
Export PDF: GET /api/ledgers/{party_id}/export/pdf?from_date=&to_date=&site_ids=
UI: Left panel = party list (select party_type, then pick party), Right panel = ledger table
Filters: party type selector, date range, site multi-select ("All Sites" first)
Table columns: Date | Type (Bill/Payment badge) | Ref No | Site | Description | Debit | Credit | Balance
Summary cards: Opening Balance, Total Bills, Total Paid, Closing Balance

################################################################################
FEATURE 16: CHECKING / VERIFICATION
################################################################################
API List: GET /api/checking/pending?module=bills → {entries:[], total}
API Verify: POST /api/checking/{module}/{entry_id}/verify
  Body: {"checked_status":"checked","comment":"Verified OK"}
  module = "bills" | "challans" | "payments" | "expenses"
UI: Tabs for each module → list of unchecked items → click to verify/reject

################################################################################
FEATURE 17: SALARY ENTRY
################################################################################
API List: GET /api/salary/entries?salary_month=2026-02&staff_party_id=&site_id=&page=1&limit=50
API Create: POST /api/salary/entries
Fields:
  - staff_party_id: searchable dropdown (GET /api/masters/smart/parties?party_type=staff), REQUIRED
  - amount: number, REQUIRED
  - salary_month: month picker "YYYY-MM", REQUIRED
  - payment_date: date, REQUIRED
  - payment_mode: dropdown (bank, cash), default "bank"
  - bank_account_id: dropdown if bank mode
  - is_cash: toggle
  - remarks: text
  - override_site_id: dropdown (optional, override auto-resolved site)

################################################################################
FEATURE 18: LOANS
################################################################################
API List: GET /api/loans?status= → {loans:[{id,lender_name,principal_amount,interest_rate,start_date,status}]}
API Create: POST /api/loans
Fields:
  - lender_party_id: searchable dropdown (party_type=lender), REQUIRED
  - principal_amount: number, REQUIRED
  - interest_rate: number %, REQUIRED
  - start_date: date, REQUIRED
  - end_date: date
  - repayment_terms: text
  - bank_account_id: dropdown
  - remarks: text
Interest entries: GET /api/loans/{id}/interest-entries, POST /api/loans/{id}/interest-entries

################################################################################
FEATURE 19: STAFF ADVANCES
################################################################################
API List: GET /api/staff-advances → {advances:[{id,staff_name,amount,advance_date,status}]}
API Create: POST /api/staff-advances
Fields:
  - advance_date: date, REQUIRED
  - staff_party_id: searchable dropdown (party_type=staff), REQUIRED
  - amount: number, REQUIRED
  - bank_account_id: dropdown
  - is_cash: toggle, default true
  - purpose: text
  - remarks: text

################################################################################
FEATURE 20: ROZNAMCHA (Daily Cash Book)
################################################################################
--- 20a: Wallets ---
API: GET /api/roznamcha/wallets → {wallets:[{id,name,wallet_type,balance,is_active}]}
API Create: POST /api/roznamcha/wallets {wallet_type:"STAFF"|"SITE"|"HQ", owner_id, name, opening_balance}

--- 20b: Wallet Ledger ---
API: GET /api/roznamcha/ledger/{wallet_id}?date_from=&date_to=&page=1&limit=50
Response: {entries:[], balance, total, page, pages}

--- 20c: Transfer Between Wallets ---
API: POST /api/roznamcha/transfer
Fields: from_wallet_id, to_wallet_id, amount, entry_date, narration

--- 20d: Record Expense from Wallet ---
API: POST /api/roznamcha/expense
Fields: wallet_id, amount, entry_date, site_id, paid_to_name, category, purpose, payment_mode

--- 20e: Expense Review ---
API: GET /api/roznamcha/expenses?site_id=&wallet_id=&category=&checked_status=&date_from=&date_to=&page=1&limit=50
API Check: POST /api/roznamcha/expenses/{id}/check?status=checked

################################################################################
FEATURE 21: P2 COMMISSION DEALS
################################################################################
--- 21a: Dashboard ---
API: GET /api/p2/dashboard?date_from=&date_to=&party_id=
API: GET /api/p2/supplier-summary

--- 21b: Create Deal ---
API: POST /api/p2/deals
Fields:
  - deal_date: date, REQUIRED
  - counterparty_party_id: searchable (suppliers only), REQUIRED
  - bill_amount: number, REQUIRED
  - commission_type: PERCENT or FLAT, default PERCENT
  - commission_rate_or_amount: number, default 3
  - notes: text

--- 21c: Record Receipt ---
API: POST /api/p2/receipts
Fields: p2_deal_id, receipt_date, amount_received, mode (bank/cash), bank_account_id, reference_no

--- 21d: Cancel Deal ---
API: POST /api/p2/deals/{id}/cancel

################################################################################
FEATURE 22: FIXED DEPOSITS (FD)
################################################################################
API List: GET /api/fd-bg/fd?site_id=&status=&bank_account_id= → {fds:[], total}
API Create: POST /api/fd-bg/fd
Fields: site_id, bank_account_id, fd_number, principal_amount, start_date, maturity_date, interest_rate, maturity_amount, notes
API Close: POST /api/fd-bg/fd/{id}/close {amount_received, interest_earned, close_date}

################################################################################
FEATURE 23: BANK GUARANTEES (BG)
################################################################################
API List: GET /api/fd-bg/bg?site_id=&status=&bank_account_id= → {bgs:[], total}
API Create: POST /api/fd-bg/bg
Fields: site_id, bg_number, bank_account_id, beneficiary_name, bg_amount, issue_date, expiry_date, linked_fd_id, notes
API Add Charge: POST /api/fd-bg/bg/{id}/charges {charge_date, charge_type, amount, gst_amount, remarks}
API Close: POST /api/fd-bg/bg/{id}/close

################################################################################
FEATURE 24: SITE TRANSFERS
################################################################################
API List: GET /api/site-transfers?status=&source_site_id=&destination_site_id= → {transfers:[], total, page, pages}
API Create: POST /api/site-transfers
Fields: transfer_date, source_site_id, destination_site_id, line_items:[{item_name,unit,quantity,rate,amount}], remarks, vehicle_no
API Quick Complete: POST /api/site-transfers/{id}/quick-complete

################################################################################
FEATURE 25: INVENTORY
################################################################################
--- 25a: Dashboard ---
API: GET /api/inventory/dashboard?site_id=

--- 25b: Stock ---
API: GET /api/inventory/stock?site_id=&item_id=&category=&low_stock_only=false → {stocks:[], total}

--- 25c: GRN (Goods Receipt) ---
API: POST /api/inventory/grn
Fields: grn_date, site_id, party_id, source_challan_id, items:[{item_id,item_name,quantity,rate,unit}], vehicle_no, remarks

--- 25d: Consumption ---
API: POST /api/inventory/consumption
Fields: consumption_date, site_id, items:[{item_id,quantity}], issued_to, work_description

--- 25e: Transfer ---
API: POST /api/inventory/transfer
Fields: transfer_date, from_site_id, to_site_id, items:[{item_id,quantity}]

--- 25f: Stock Ledger ---
API: GET /api/inventory/stock-ledger/{item_id}?site_id=&from_date=&to_date=

################################################################################
FEATURE 26: OUTSTANDING PAYABLES & RECEIVABLES
################################################################################
Payables: GET /api/outstanding/payables?site_ids=&party_types=&date_from=&date_to=
Response: {report_name, summary:{total_billed,total_paid,total_outstanding}, by_type:[{type,billed,paid,outstanding}], data:[{party_name,party_type,billed,paid,outstanding}]}

Receivables: GET /api/outstanding/receivables?site_ids=&receivable_types=&date_from=&date_to=
Receivable Entries: GET /api/outstanding/receivable-entries?site_id=
Create Entry: POST /api/outstanding/receivable-entries {party_id,site_id,expected_amount,due_date,category,description}

################################################################################
FEATURE 27: USERS & APPROVALS (Admin only)
################################################################################
Users List: GET /api/users → {users:[{id,name,phone,status,designation_name,is_owner,is_admin,assigned_site_ids}]}
Pending: GET /api/users/pending → {users:[...]}
Approve: POST /api/users/approve {user_id, designation_id, assigned_site_ids:[]}
Reject: POST /api/users/reject {user_id, reason}
Designations: GET /api/designations, POST /api/designations {name, permissions:[], is_admin}
Permissions: GET /api/permissions → {permissions:[{id,label,category}]}

################################################################################
FEATURE 28: REPORTS (160+ reports across 9 catalogs)
################################################################################
Each catalog: GET /api/{catalog}/catalog → {sections:[{id,name,reports:[{id,name,endpoint}]}]}

Catalogs:
  /api/simple-reports/catalog     → 26 reports (use: GET /api/simple-reports{endpoint})
  /api/reports/catalog            → 60 reports (use: GET /api/reports{endpoint})
  /api/detailed-reports/catalog   → reports   (use: GET /api/detailed-reports{endpoint})
  /api/expense-reports/catalog    → reports   (use: GET /api/expense-reports{endpoint})
  /api/inventory-reports/catalog  → reports   (use: GET /api/inventory-reports{endpoint})
  /api/roznamcha-reports/catalog  → reports   (use: GET /api/roznamcha-reports{endpoint})
  /api/p2-reports/catalog         → reports   (use: GET /api/p2-reports{endpoint})
  /api/fd-bg-reports/catalog      → reports   (use: GET /api/fd-bg-reports{endpoint})
  /api/site-transfer-reports/catalog (if exists)

Report response: Usually {tiles:{kpi1:val,...}, table:[{row data}]} or {report_name, data:[]}
Export: POST /api/export/report {report_name, data, format:"excel"|"pdf"} → file download

Special: Company 40-Point Analysis:
  GET /api/simple-reports/company/detailed-analysis?date_from=&date_to=&site_ids=&include_office=true
  Returns: {kpis:[40 items], site_table:[{sl_no,site_name,total_bill_value,non_supplier_cost,total_cost,gross_received,cheque_received,difference,status_value,status}], grand_totals:{}}

################################################################################
FEATURE 29: BACKUP & RESTORE (Admin only)
################################################################################
List: GET /api/admin/backups → {logs:[],files:[],config:{}}
Run Now: POST /api/admin/backups/run {"confirm":true}
Restore: POST /api/admin/backups/restore {"backup_name":"...","confirmation_text":"RESTORE ERP TO 2026-02-16"}
Cleanup: POST /api/admin/backups/cleanup
Wipe: POST /api/admin/backups/wipe {"confirmation_text":"WIPE ALL DATA","dry_run":true|false}

################################################################################
FEATURE 30: MASTERS (Units, Categories, Vehicles, Equipment, etc.)
################################################################################
Units: GET/POST /api/masters/units, PUT /api/masters/units/{id}
  Fields: name, symbol, unit_type (weight|volume|count|length|area), conversion_factor
Item Categories: GET/POST /api/masters/item-categories, PUT /api/masters/item-categories/{id}
  Fields: name, code, parent_id, description
Expense Categories: GET/POST /api/masters/expense-categories
  Fields: name, code, is_reimbursable, requires_approval
Labour Categories: GET/POST /api/masters/labour-categories
  Fields: name, code, daily_rate, overtime_rate
HSN Codes: GET/POST /api/masters/hsn-codes
  Fields: code, description, gst_rate (default 18)
Departments: GET/POST /api/masters/departments
  Fields: name, code
Vehicles: GET/POST /api/masters/vehicles, PUT /api/masters/vehicles/{id}
  Fields: vehicle_no, vehicle_type (truck|tipper|tanker|jcb|crane|other), owner_type (own|hired), owner_party_id, capacity
Equipment: GET/POST /api/masters/equipment
  Fields: name, code, equipment_type, owner_type, hourly_rate, daily_rate, current_site_id
Cost Centers: GET/POST /api/masters/cost-centers
  Fields: name, code, site_id, budget
Rate Contracts: GET/POST /api/masters/rate-contracts
  Fields: supplier_party_id, item_id, unit_id, rate, valid_from, valid_to
Mappings:
  Item-Unit: GET/POST /api/masters/item-unit-mappings {item_id, unit_id, is_primary, conversion_factor}
  Item-Supplier: GET/POST /api/masters/item-supplier-mappings {item_id, supplier_party_id, last_rate, is_preferred}
  Site-Party: GET/POST /api/masters/site-party-mappings {site_id, party_id, relationship}

################################################################################
SETUP ORDER (what must be created first)
################################################################################
1. Company signup (creates company + admin + OFFICE site + default project)
2. Create Bank Account (needed for payments, salary)
3. Create additional Sites (needs project — default project exists)
4. Create Parties (suppliers, staff, subcontractors, lenders)
5. Create Items (for bills, challans, inventory)
6. NOW you can: create challans, bills, payments, expenses, receipts, salary, etc.
################################################################################

################################################################################
FEATURE 31: STOCK & INVENTORY FLOW (How everything connects)
################################################################################

STOCK INCREASES when:
  1. Direct Bill created (supplier_bill without source_challan) → auto +stock
  2. Challan created → auto +stock (material received at site)
  3. GRN (Goods Receipt Note) created → auto +stock
  4. Site-to-Site Transfer RECEIVED at destination → auto +stock
  5. Inventory Adjustment (increase) → manual +stock

STOCK DECREASES when:
  1. Consumption recorded → auto -stock
  2. Site-to-Site Transfer DISPATCHED from source → auto -stock
  3. Inventory Adjustment (decrease) → manual -stock
  4. Bill edited (old stock reversed, new applied)
  5. Challan edited (old stock reversed, new applied)

DOES NOT AFFECT STOCK:
  - Bill created FROM challan conversion (challan already added stock)
  - Payments (financial only)
  - Expenses (financial only)
  - Govt Receipts (financial only)

SITE-TO-SITE TRANSFER FLOW:
  Step 1: Check available stock → GET /api/site-transfers/available-stock/{source_site_id}
    Response: {site_name, items:[{item_id, item_name, unit, available_quantity, avg_rate, value}]}
  Step 2: Create transfer (validated against stock)
    POST /api/site-transfers {source_site_id, destination_site_id, line_items:[{item_name, item_id, unit, quantity, rate, amount}]}
    VALIDATION: quantity must be ≤ available_quantity at source site
    Rate comes from source site's avg_rate (editable by user)
    Amount = quantity × rate
  Step 3: Dispatch → POST /api/site-transfers/{id}/dispatch
    Effect: source site stock DECREASES by quantity
    Creates: stock_transaction (transfer_out) + internal challan
  Step 4: Receive → POST /api/site-transfers/{id}/receive
    Effect: destination site stock INCREASES by quantity
    Creates: stock_transaction (transfer_in) + internal bill (expense for destination, income for source)

STOCK CHECK APIs:
  GET /api/inventory/stock?site_id=X           → all stock at a site
  GET /api/inventory/stock-ledger/{item_id}?site_id=X → movement history for one item
  GET /api/inventory/dashboard?site_id=X       → summary with site breakdown
  GET /api/site-transfers/available-stock/{site_id} → items available for transfer

################################################################################
FEATURE 32: WORK PROGRAMME MODULE (Complete)
################################################################################

OVERVIEW:
  Route: /work-programme
  Site selector → KPI cards → Quick actions (Matrix, BOQ, Materials)
  → Stage list with progress bars

STAGE MATRIX (Core Screen):
  Route: /work-programme/matrix/{site_id}
  Interactive grid: Rows=stages, Columns=months
  Each cell: editable planned % + read-only actual % (color-coded)
  Green=on track, Yellow=slight delay, Red=behind, Grey=no work
  Toolbar: Add Stage, Save Grid, Start Month selector
  Validation: SUM per stage must = 100% (red if not)

STAGE DETAIL:
  Route: /work-programme/stage/{stage_id}
  4 tabs: Info | Prerequisites | BOQ | Schedule
  Prerequisites: checkboxes, types (document/approval/stage_completion/custom)
  BOQ: item table (name, unit, qty, rate, total), add/delete

BOQ MANAGEMENT:
  Route: /work-programme/boq/{site_id}
  Expandable accordion per stage, site total, add/delete items

MATERIAL PLANNING:
  Route: /work-programme/materials/{site_id}
  Select stage + month → 8-column table:
  Item | Unit | BOQ Total | Expected | Target | Achieved | Var(Exp) | Var(Tgt)
  Auto-calculate: Expected = BOQ Qty × (planned% / 100)

RECONCILIATION:
  Route: /work-programme/reconciliation/{site_id}
  KPI cards: Total, Reconciled, Unreconciled, % Done
  Unreconciled items table → click to reconcile with reason

REPORTS (15):
  Route: /work-programme/reports
  5 categories: Progress(3), Materials(3), Financial/EVM(3), Inventory(3), Executive(3)
  EVM: SPI, CPI, EV, PV, AC, BAC, EAC

APPROVALS:
  Route: /work-programme/approvals
  Pending queue → Approve/Reject with remarks

TEMPLATES:
  Route: /work-programme/templates
  Save site plan as template → Apply to another site

WORKFLOW:
  1. Select site → Open Matrix → Add Stages
  2. Set prerequisites per stage
  3. Fill monthly % grid (must sum to 100%)
  4. Add BOQ items per stage
  5. Auto-calculate Expected materials
  6. Set Target materials (efficiency goals)
  7. Record Achieved materials (from inventory)
  8. Reconcile variances
  9. View EVM reports (SPI, CPI)
  10. Save as template for reuse
