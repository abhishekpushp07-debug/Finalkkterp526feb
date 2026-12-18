# 03 — Global lists aur "Global list check"

> Yeh file `backend/tools/owner_app_guide.py` se banti hai. Haath se mat badlo. Pipeline `owner-app/v1` · guide 5.6.0 · 18 Dec 2026.

## Global lists

Pata: `GET /api/owner-app/v1/lists` (suchi) aur `GET /api/owner-app/v1/lists/{key}?search=&limit=50&after=`.

| key | naam | website ka apna address | extra filter |
|---|---|---|---|
| `sites` | Sites | `/api/sites` | — |
| `party-types` | Individual types | `/api/party-types` | — |
| `parties` | Individuals | `/api/parties` | `type` |
| `items` | Items | `/api/items` | `category_id` |
| `item-categories` | Item categories | `/api/masters/item-categories` | — |
| `budget-heads` | Budget heads | `/api/budget/categories` | — |
| `bank-accounts` | Bank accounts | `/api/bank-accounts` | — |
| `cash-wallets` | Cash wallets | `/api/roznamcha/wallets` | — |
| `salary-staff` | Salary staff | `/api/salary-v2/dropdown/staff` | `site` |
| `users` | Staff / users | `/api/access-control/users` | — |
| `bank-book-banks` | Bank accounts (Bank Book) | `/api/source-reports/bank-book/options` | — |
| `loan-interest-loans` | Loans (Loan & Interest) | `/api/source-reports/loan-interest/options` | — |
| `site-cost-sites` | Sites (Site Cost) | `/api/source-reports/site-cost/options` | — |
| `pc-officers` | Govt officers (PC) | `/api/pc/officers` | — |
| `income-sources` | Other income sources | `/api/detailed-reports/filter-options/income-sources` | — |
| `modules` | Modules (entry types) | `/api/checking/pending` | — |

Har jawab: `items` (id, name, ...), `total`, `next` (agla panna maangne ke liye `after` me bhejo; `null` = list khatm), `limit`, `search`.
Haq website jaise: jis list ka website par haq nahi, uska jawab 403. Site-limited user ko sirf apni sites.

## Global list check (har report × har filter)

| Report | Filter | Kaun si list | Website par poori | Pipeline me poori |
|---|---|---|---|---|
| Current Status | Site Filter | `sites` | haan | haan |
| Total Party Dues | Types | `party-types` | haan | haan |
| Total Party Dues | Sites | `sites` | haan | haan |
| Total Party Dues · one Individual type | Sites | `sites` | haan | haan |
| Total Party Dues · one Individual | Sites | `sites` | haan | haan |
| Company Insights · card popup (27 cards) | Sites | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Concurrent Supplier Report | Suppliers | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Concurrent Supplier Report | Sites | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Concurrent Party (Except Suppliers) | Party Types | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Concurrent Party (Except Suppliers) | Individuals | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Concurrent Party (Except Suppliers) | Sites | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Concurrent Site Report | Suppliers | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Concurrent Site Report | Sites | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Concurrent Party Report (Site-wise) | Sites | `sites` | haan | haan |
| Universal Report (paanchon books) | Sites | `sites` | haan — saari sites ek saath | haan |
| Universal Report (paanchon books) | Individual types | `party-types` | haan — saare types, ginti ke saath | haan |
| Universal Report (paanchon books) | Individuals | `parties` | haan — saare individuals ek saath | haan |
| Universal Report (paanchon books) | Item categories | `item-categories` | haan — saari categories | haan |
| Universal Report (paanchon books) | Items | `items` | haan — saare items | haan |
| Universal Report (paanchon books) | Chapters | report ki apni list | haan — saare 14 chapters | website jaisa (wahi naam) |
| Universal Report (paanchon books) | Chapter order | report ki apni list | haan — saare 14 chapters | website jaisa (wahi naam) |
| Universal Report (paanchon books) | Site cards (Current Status) | `sites` | haan — saari sites ek saath | haan |
| Dues & Advance Book | Individual type | report ki apni list | haan — is company ke saare types, ginti ke saath | website jaisa (wahi naam) |
| Dues & Advance Book | Individual | `parties` | haan — saare individuals ek saath (search ke saath) | haan |
| Dues & Advance Book | Sites | `sites` | haan | haan |
| Dues & Advance Book · one Individual type | Individual | `parties` | haan — saare individuals ek saath (search ke saath) | haan |
| Dues & Advance Book · one Individual type | Sites | `sites` | haan | haan |
| Dues & Advance Book · one Individual | Sites | `sites` | haan | haan |
| Bank Book | Bank account | `bank-book-banks` | nahi — ek baar me 25 naam; baaki naam ke pehle akshar likhne par (F5) | haan |
| Loan & Interest | Loan | `loan-interest-loans` | nahi — ek baar me 25 naam; baaki naam ke pehle akshar likhne par (F5) | haan |
| Site Cost | Site | `site-cost-sites` | nahi — ek baar me 25 naam; baaki naam ke pehle akshar likhne par (F5) | haan |
| Cash Day Book | Sites | `sites` | haan | haan |
| Cash Day Book · one site | Sites | `sites` | haan | haan |
| Audit (CA) | Sites | `sites` | haan | haan |
| Audit (CA) · one section | Sites | `sites` | haan | haan |
| CA Master Book | Sites | `sites` | haan | haan |
| Individual ledger (har type) | Party | `parties` | haan | haan |
| Individual ledger (har type) | Sites | `sites` | haan | haan |
| Lender Statements (monthly) | Month | report ki apni list | haan — pehle loan ke mahine se aaj tak, har mahina | website jaisa (wahi naam) |
| P2 Deal Summary | Supplier / Party | `parties` | nahi — sirf Supplier type ke naam, 80 tak, search ke saath (F8) | haan |
| P2 Pending (Outstanding) | Supplier / Party | `parties` | nahi — sirf Supplier type ke naam, 80 tak, search ke saath (F8) | haan |
| P2 Receipts Register | Supplier / Party | `parties` | nahi — sirf Supplier type ke naam, 80 tak, search ke saath (F8) | haan |
| P2 Commission Cost | Supplier / Party | `parties` | nahi — sirf Supplier type ke naam, 80 tak, search ke saath (F8) | haan |
| P2 Party Statement | Supplier / Party | `parties` | nahi — sirf Supplier type ke naam, 80 tak, search ke saath (F8) | haan |
| PC Register | Sites | `sites` | haan | haan |
| PC Register | Govt officer | `pc-officers` | haan — saare officers (band kiye hue bhi) | haan |
| Site-wise PC | Sites | `sites` | haan | haan |
| Site-wise PC | Govt officer | `pc-officers` | haan — saare officers (band kiye hue bhi) | haan |
| Officer-wise PC | Sites | `sites` | haan | haan |
| Officer-wise PC | Govt officer | `pc-officers` | haan — saare officers (band kiye hue bhi) | haan |
| PC Summary | Sites | `sites` | haan | haan |
| PC Summary | Govt officer | `pc-officers` | haan — saare officers (band kiye hue bhi) | haan |
| PC · one site / officer | Sites | `sites` | haan | haan |
| PC · one site / officer | Govt officer | `pc-officers` | haan — saare officers (band kiye hue bhi) | haan |
| Subcontract Report | Sites | `sites` | haan | haan |
| Subcontract Report | Subcontractors | report ki apni list | report ki apni list: jin ke subcontract hain | website jaisa (wahi naam) |
| Subcontract Report | Works | report ki apni list | report ki apni list: jin works par subcontract hain | website jaisa (wahi naam) |
| Subcontract Report · one subcontractor | Sites | `sites` | haan | haan |
| Subcontract Report · one subcontractor | Subcontractors | report ki apni list | report ki apni list: jin ke subcontract hain | website jaisa (wahi naam) |
| Subcontract Report · one subcontractor | Works | report ki apni list | report ki apni list: jin works par subcontract hain | website jaisa (wahi naam) |
| Subcontract cards | Site | `sites` | haan | haan |
| Real Stock Status | Sites | `sites` | haan | haan |
| Real Stock Status | Items | `items` | haan | haan |
| Work Programme | Site | `sites` | haan | haan |
| TDS Register | Sites | `sites` | haan | haan |
| Salary TDS — Govt ko dena baaki | Salary month | report ki apni list | sirf woh mahine jinka Salary TDS baaki hai | website jaisa (wahi naam) |
| Employee Tracking · Monday report | Hafta (Monday se Sunday) | report ki apni list | chalta hafta + pichhle 12 hafte | website jaisa (wahi naam) |
| Global history | Employee | `users` | haan | haan |
| Checking dashboard (sirf dekhna) | Module | `modules` | haan — har entry type, ginti ke saath | haan |
| Checking dashboard (sirf dekhna) | Sites | report ki apni list | aapki sites + jin sites ki entry waiting hai | website jaisa (wahi naam) |
| Bills Register | Sites | `sites` | haan | haan |
| Bills Register | Individuals | `parties` | haan | haan |
| Payments Register | Sites | `sites` | haan | haan |
| Payments Register | Individuals | `parties` | haan | haan |
| Payments Register | Individual types | `party-types` | haan | haan |
| Payments Register | Banks | `bank-accounts` | haan | haan |
| Supplier Challan Register | Sites | `sites` | haan | haan |
| Supplier Challan Register | Individuals | `parties` | haan | haan |
| Govt Receipts (RA) Register | Sites | `sites` | haan | haan |
| Other Income Register | Sites | `sites` | haan | haan |
| Other Income Register | Income source | `income-sources` | haan | haan |
| Daily Kharch Register | Sites | `sites` | haan | haan |
| Site Transfer Register | Any site (from ya to) | `sites` | haan | haan |
| Site Transfer Register | From sites | `sites` | haan | haan |
| Site Transfer Register | To sites | `sites` | haan | haan |
| Salary Register | Site | `sites` | haan | haan |
| Labour Register | Sites | `sites` | haan | haan |
| Labour Register | Individual | `parties` | haan | haan |
| Fee Register | Sites | `sites` | haan | haan |
| Fee Register | Individual | `parties` | haan | haan |
| Kiraya Register | Sites | `sites` | haan | haan |
| Kiraya Register | Individual | `parties` | haan | haan |
| Trip Register | Sites | `sites` | haan | haan |
| Trip Register | Individual | `parties` | haan | haan |
| Stock Ledger | Items | `items` | haan | haan |
| Stock Ledger | Sites | `sites` | haan | haan |
| Total Expense Summary | Sites | `sites` | haan | haan |
| Total Expense Summary | Categories | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Total Expense Summary | Party | `parties` | haan | haan |
| Site-wise Comparison | Sites | `sites` | haan | haan |
| Site-wise Comparison | Categories | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Site-wise Comparison | Party | `parties` | haan | haan |
| Category Breakdown | Sites | `sites` | haan | haan |
| Category Breakdown | Categories | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Category Breakdown | Party | `parties` | haan | haan |
| Monthly Trend | Sites | `sites` | haan | haan |
| Monthly Trend | Categories | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Monthly Trend | Party | `parties` | haan | haan |
| Cash vs Accrual Split | Sites | `sites` | haan | haan |
| Cash vs Accrual Split | Categories | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Cash vs Accrual Split | Party | `parties` | haan | haan |
| Top Expenses | Sites | `sites` | haan | haan |
| Top Expenses | Categories | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Top Expenses | Party | `parties` | haan | haan |
| Party-wise Expense | Sites | `sites` | haan | haan |
| Party-wise Expense | Categories | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Party-wise Expense | Party | `parties` | haan | haan |
| Verification Status | Sites | `sites` | haan | haan |
| Verification Status | Categories | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Verification Status | Party | `parties` | haan | haan |
| Daily Report | Sites | `sites` | haan | haan |
| Daily Report | Categories | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Daily Report | Party | `parties` | haan | haan |
| Stock Valuation | Sites | `sites` | haan | haan |
| Stock Valuation | Items | `items` | haan | haan |
| Stock Valuation | Suppliers | `parties` | haan | haan |
| Stock Movement | Sites | `sites` | haan | haan |
| Stock Movement | Items | `items` | haan | haan |
| Stock Movement | Suppliers | `parties` | haan | haan |
| Low Stock Alert | Sites | `sites` | haan | haan |
| Low Stock Alert | Items | `items` | haan | haan |
| Low Stock Alert | Suppliers | `parties` | haan | haan |
| Item-wise Summary | Sites | `sites` | haan | haan |
| Item-wise Summary | Items | `items` | haan | haan |
| Item-wise Summary | Suppliers | `parties` | haan | haan |
| Site-wise Distribution | Sites | `sites` | haan | haan |
| Site-wise Distribution | Items | `items` | haan | haan |
| Site-wise Distribution | Suppliers | `parties` | haan | haan |
| Rate History | Sites | `sites` | haan | haan |
| Rate History | Items | `items` | haan | haan |
| Rate History | Suppliers | `parties` | haan | haan |
| Supplier Purchase | Sites | `sites` | haan | haan |
| Supplier Purchase | Items | `items` | haan | haan |
| Supplier Purchase | Suppliers | `parties` | haan | haan |
| Consumption Analysis | Sites | `sites` | haan | haan |
| Consumption Analysis | Items | `items` | haan | haan |
| Consumption Analysis | Suppliers | `parties` | haan | haan |
| Dead Stock | Sites | `sites` | haan | haan |
| Dead Stock | Items | `items` | haan | haan |
| Dead Stock | Suppliers | `parties` | haan | haan |
| Transfer Summary | Sites | `sites` | haan | haan |
| Transfer Summary | Items | `items` | haan | haan |
| Transfer Summary | Suppliers | `parties` | haan | haan |
| Transfer Summary | Sites | `sites` | haan | haan |
| In Transit | Sites | `sites` | haan | haan |
| By Source Site | Sites | `sites` | haan | haan |
| By Destination Site | Sites | `sites` | haan | haan |
| Item-wise Transfers | Sites | `sites` | haan | haan |
| Transfer Register | Sites | `sites` | haan | haan |
| Value Impact | Sites | `sites` | haan | haan |
| Warehouse Movement | Sites | `sites` | haan | haan |
| Delayed Receipts | Sites | `sites` | haan | haan |
| Exceptions | Sites | `sites` | haan | haan |
| FD Summary | Sites | `sites` | haan | haan |
| FD Maturity Calendar | Sites | `sites` | haan | haan |
| FD Ledger (In/Out) | Sites | `sites` | haan | haan |
| BG Summary | Sites | `sites` | haan | haan |
| BG Summary | BG purpose | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| BG Charges Register | Sites | `sites` | haan | haan |
| BG Charges Register | BG purpose | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| FD Linked to BG | Sites | `sites` | haan | haan |
| FD Linked to BG | BG purpose | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Wallet Balances | Sites | `sites` | haan | haan |
| Transfers Summary | Sites | `sites` | haan | haan |
| Site Cash Spent | Sites | `sites` | haan | haan |
| Staff Cash Spent | Sites | `sites` | haan | haan |
| Staff Cash Spent | Staff | `parties` | haan | haan |
| Pending Unchecked | Sites | `sites` | haan | haan |
| Financial Summary Dashboard | Sites | `sites` | haan | haan |
| Bills Analysis | Sites | `sites` | haan | haan |
| Payments Analysis | Sites | `sites` | haan | haan |
| Govt Receipts Analysis | Sites | `sites` | haan | haan |
| Expenses Analysis | Sites | `sites` | haan | haan |
| Cash Flow Statement | Sites | `sites` | haan | haan |
| Profitability Analysis | Sites | `sites` | haan | haan |
| Tax Summary | Sites | `sites` | haan | haan |
| Bank Reconciliation | Sites | `sites` | haan | haan |
| Outstanding Payables | Sites | `sites` | haan | haan |
| Outstanding Receivables | Sites | `sites` | haan | haan |
| Stock Summary | Sites | `sites` | haan | haan |
| Stock Movement (Full Reports) | Sites | `sites` | haan | haan |
| GRN Register | Sites | `sites` | haan | haan |
| Consumption Analysis (Full Reports) | Sites | `sites` | haan | haan |
| Transfer Register | Sites | `sites` | haan | haan |
| Reorder Analysis | Sites | `sites` | haan | haan |
| ABC Analysis | Sites | `sites` | haan | haan |
| Dead Stock (Full Reports) | Sites | `sites` | haan | haan |
| Rate Variance | Sites | `sites` | haan | haan |
| Supplier-wise Purchase | Sites | `sites` | haan | haan |
| Site-wise Stock | Sites | `sites` | haan | haan |
| Expiry Tracking | Sites | `sites` | haan | haan |
| Project Overview | Sites | `sites` | haan | haan |
| Site Performance | Sites | `sites` | haan | haan |
| Cost Analysis | Sites | `sites` | haan | haan |
| Progress Tracking | Sites | `sites` | haan | haan |
| Resource Utilization | Sites | `sites` | haan | haan |
| Material vs Budget | Sites | `sites` | haan | haan |
| Labour Analysis | Sites | `sites` | haan | haan |
| Equipment Utilization | Sites | `sites` | haan | haan |
| Subcontractor Performance | Sites | `sites` | haan | haan |
| Daily Progress | Sites | `sites` | haan | haan |
| Weekly Summary | Sites | `sites` | haan | haan |
| Monthly Review | Sites | `sites` | haan | haan |
| Supplier Analysis | Sites | `sites` | haan | haan |
| Party Ledger | Sites | `sites` | haan | haan |
| Party Ledger | Party | `parties` | haan | haan |
| Subcontractor Analysis | Sites | `sites` | haan | haan |
| Labour Contractor Analysis | Sites | `sites` | haan | haan |
| Outstanding Summary | Sites | `sites` | haan | haan |
| Payment History | Sites | `sites` | haan | haan |
| Payment History | Party | `parties` | haan | haan |
| Credit Analysis | Sites | `sites` | haan | haan |
| New Parties | Sites | `sites` | haan | haan |
| Inactive Parties | Sites | `sites` | haan | haan |
| Rate Comparison | Sites | `sites` | haan | haan |
| Compliance Status | Sites | `sites` | haan | haan |
| Transaction Summary | Sites | `sites` | haan | haan |
| Transaction Summary | Party | `parties` | haan | haan |
| Challan Register | Sites | `sites` | haan | haan |
| Checking Status | Sites | `sites` | haan | haan |
| Approval Workflow | Sites | `sites` | haan | haan |
| Audit Trail (Full Reports) | Sites | `sites` | haan | haan |
| User Activity | Sites | `sites` | haan | haan |
| Data Quality | Sites | `sites` | haan | haan |
| Document Aging | Sites | `sites` | haan | haan |
| Exception Report | Sites | `sites` | haan | haan |
| Compliance Checklist | Sites | `sites` | haan | haan |
| KPI Dashboard | Sites | `sites` | haan | haan |
| Challan-Bill Mismatch | Sites | `sites` | haan | haan |
| Operations Summary | Sites | `sites` | haan | haan |
| Salary Register | Site | `sites` | haan | haan |
| Salary Register | Staff | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Site-wise Salary Cost | Site | `sites` | haan | haan |
| Site-wise Salary Cost | Staff | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Staff Salary Ledger | Site | `sites` | haan | haan |
| Staff Salary Ledger | Staff | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Payment Status | Site | `sites` | haan | haan |
| Payment Status | Staff | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Components Breakdown | Site | `sites` | haan | haan |
| Components Breakdown | Staff | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Designation Summary | Site | `sites` | haan | haan |
| Designation Summary | Staff | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Total Report | Sites | `sites` | haan | haan |
| Total Report | Staff | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Site-wise CTC | Site | `sites` | haan | haan |
| Site-wise CTC | Staff | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Month-wise CTC | Site | `sites` | haan | haan |
| Month-wise CTC | Staff | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Period-wise CTC | Site | `sites` | haan | haan |
| Period-wise CTC | Staff | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Supplier Due Summary | Sites | `sites` | haan | haan |
| Supplier Due Summary | Suppliers | `parties` | haan | haan |
| Supplier Due Summary | Items | `items` | haan | haan |
| Supplier Transactions | Sites | `sites` | haan | haan |
| Supplier Transactions | Suppliers | `parties` | haan | haan |
| Supplier Item Spend | Sites | `sites` | haan | haan |
| Supplier Item Spend | Suppliers | `parties` | haan | haan |
| Supplier Item Spend | Items | `items` | haan | haan |
| Supplier Rate Compare | Sites | `sites` | haan | haan |
| Supplier Rate Compare | Suppliers | `parties` | haan | haan |
| Supplier Rate Compare | Items | `items` | haan | haan |
| Supplier Unchecked List | Sites | `sites` | haan | haan |
| Supplier Unchecked List | Suppliers | `parties` | haan | haan |
| Site Money Snapshot | Sites | `sites` | haan | haan |
| Site Cost Split | Sites | `sites` | haan | haan |
| Site Cost Split | Items | `items` | haan | haan |
| Site Material Summary | Sites | `sites` | haan | haan |
| Site Material Summary | Items | `items` | haan | haan |
| Site Due Snapshot | Sites | `sites` | haan | haan |
| Site Due Snapshot | Items | `items` | haan | haan |
| Site Unchecked Control | Sites | `sites` | haan | haan |
| Site Unchecked Control | Items | `items` | haan | haan |
| Party Summary | Sites | `sites` | haan | haan |
| Party Summary | Party Type | `party-types` | haan | haan |
| Party Summary | Parties | `parties` | haan | haan |
| Party Transactions | Sites | `sites` | haan | haan |
| Party Transactions | Party Type | `party-types` | haan | haan |
| Party Transactions | Parties | `parties` | haan | haan |
| Staff Salary & Advance | Sites | `sites` | haan | haan |
| Staff Salary & Advance | Parties | `parties` | haan | haan |
| Labour / Subcontract Summary | Sites | `sites` | haan | haan |
| Labour / Subcontract Summary | Party Type | `party-types` | haan | haan |
| Labour / Subcontract Summary | Parties | `parties` | haan | haan |
| Lender & Interest | Sites | `sites` | haan | haan |
| Lender & Interest | Party Type | `party-types` | haan | haan |
| Lender & Interest | Parties | `parties` | haan | haan |
| Company Money Summary | Sites | `sites` | haan | haan |
| Simple Gross Profit | Sites | `sites` | haan | haan |
| Simple Net Profit | Sites | `sites` | haan | haan |
| Where Money Went | Sites | `sites` | haan | haan |
| Cashflow Simple | Sites | `sites` | haan | haan |
| Detailed Company Analysis | Sites | `sites` | haan | haan |
| Payment Summary | Sites | `sites` | haan | haan |
| Payment Summary | Payment Types | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Payment Summary | Party Type | `party-types` | haan | haan |
| Payment Summary | Parties | `parties` | haan | haan |
| Payment Summary | Banks | `bank-accounts` | haan | haan |
| Payments by Bank | Sites | `sites` | haan | haan |
| Payments by Bank | Payment Types | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Payments by Bank | Party Type | `party-types` | haan | haan |
| Payments by Bank | Parties | `parties` | haan | haan |
| Payments by Bank | Banks | `bank-accounts` | haan | haan |
| Payments by Party Type | Sites | `sites` | haan | haan |
| Payments by Party Type | Payment Types | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Payments by Party Type | Party Type | `party-types` | haan | haan |
| Payments by Party Type | Parties | `parties` | haan | haan |
| Payments by Party Type | Banks | `bank-accounts` | haan | haan |
| Due vs Paid | Sites | `sites` | haan | haan |
| Due vs Paid | Payment Types | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Due vs Paid | Party Type | `party-types` | haan | haan |
| Due vs Paid | Parties | `parties` | haan | haan |
| Due vs Paid | Banks | `bank-accounts` | haan | haan |
| Recent Payments | Sites | `sites` | haan | haan |
| Recent Payments | Payment Types | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Recent Payments | Party Type | `party-types` | haan | haan |
| Recent Payments | Parties | `parties` | haan | haan |
| Recent Payments | Banks | `bank-accounts` | haan | haan |
| Stock vs Planned Requirement | Sites | `sites` | haan | haan |
| Next 30/60/90 Day Need vs Stock | Sites | `sites` | haan | haan |
| Stage-wise Material Availability Risk | Sites | `sites` | haan | haan |
| Stock Movement vs Plan Variance (Monthly) | Sites | `sites` | haan | haan |
| Excess / Dead Stock vs Plan | Sites | `sites` | haan | haan |
| Planned% vs Achieved% (Stage-Month) | Sites | `sites` | haan | haan |
| Slippage & Critical Stages | Sites | `sites` | haan | haan |
| Stage-wise Target vs Executed | Sites | `sites` | haan | haan |
| Material-wise Consumption by Stage (Pivot) | Sites | `sites` | haan | haan |
| Monthly Consumption Trend vs Target | Sites | `sites` | haan | haan |
| Stage-wise Stock Summary | Sites | `sites` | haan | haan |
| Stage-wise Material Inflow | Sites | `sites` | haan | haan |
| Stage-wise Consumption vs WP Target | Sites | `sites` | haan | haan |
| Outstanding Payables | Sites | `sites` | haan | haan |
| Outstanding Payables | Party types | `party-types` | haan | haan |
| Outstanding Receivables | Sites | `sites` | haan | haan |
| Outstanding Receivables | Receivable types | `party-types` | haan | haan |
| Category Kharch Report | Sites | `sites` | haan | haan |
| Category Kharch Report | Wallets | `cash-wallets` | haan | haan |
| Category Kharch Report | Categories | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Audit Trail | User | `users` | haan | haan |
| Rate Intelligence | Site | `sites` | haan | haan |
| Wallet ledger | Wallet | `cash-wallets` | haan | haan |
| Staff ledger | Staff | `salary-staff` | haan | haan |
| Material Rates | Sites | `sites` | haan | haan |
| Low Stock Alert | Sites | `sites` | haan | haan |
| Low Stock Alert | Items | `items` | haan | haan |
| Low Stock Alert | Suppliers | `parties` | haan | haan |
| Stock Table | Sites | `sites` | haan | haan |
| Stock Table | Items | `items` | haan | haan |
| Stock Table | Suppliers | `parties` | haan | haan |
| Other Expenses (Total Expense) | Sites | `sites` | haan | haan |
| Roznamcha Register | Sites | `sites` | haan | haan |
| Roznamcha Register | Categories | `roznamcha-categories` | haan | haan |
| Salary Payments Register | Sites | `sites` | haan | haan |
| Salary Payments Register | Staff | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| P2 Deals Register | Sites | `sites` | haan | haan |
| P2 Deals Register | Individuals | `parties` | haan | haan |
| Loans Register | Sites | `sites` | haan | haan |
| FD & BG Register | Sites | `sites` | haan | haan |
| Inventory Transactions Register | Sites | `sites` | haan | haan |
| Inventory Transactions Register | Items | `items` | haan | haan |

Jahan website ki report me koi zaroori global list filter me nahi hai, woh `06-FINDINGS.md` me likha hai. Pipeline use chupchaap nahi jodta.

## Kis report ke filter me kaun si global list hai (website par)

`haan` = poori list filter me hai. `apni list` = sirf woh naam jo us report me aaye hain. `adhoori` = list hai par poori nahi (wajah saath me). `nahi` = website par yeh filter hai hi nahi.

| Report | Sites | Individual types | Individuals | Items | Item categories |
|---|---|---|---|---|---|
| Current Status | haan | nahi | nahi | nahi | nahi |
| Total Party Dues | haan | haan | nahi | nahi | nahi |
| Company Insights | nahi | nahi | nahi | nahi | nahi |
| Universal Report (paanchon books) | haan | haan | haan | haan | haan |
| Dues & Advance Book | haan | apni list | haan | nahi | nahi |
| Bank Book | nahi | nahi | nahi | nahi | nahi |
| Loan & Interest | nahi | nahi | nahi | nahi | nahi |
| Site Cost | adhoori: ek baar me 25 naam; baaki naam ke pehle akshar likhne par (F5) | nahi | nahi | nahi | nahi |
| Cash Day Book | haan | nahi | nahi | nahi | nahi |
| Audit (CA) | haan | nahi | nahi | nahi | nahi |
| Individual ledger (har type) | haan | nahi | haan | nahi | nahi |
| Lender Statements (monthly) | nahi | nahi | nahi | nahi | nahi |
| P2 Deal Summary | nahi | nahi | adhoori: sirf Supplier type ke naam, 80 tak, search ke saath (F8) | nahi | nahi |
| P2 Pending (Outstanding) | nahi | nahi | adhoori: sirf Supplier type ke naam, 80 tak, search ke saath (F8) | nahi | nahi |
| P2 Receipts Register | nahi | nahi | adhoori: sirf Supplier type ke naam, 80 tak, search ke saath (F8) | nahi | nahi |
| P2 Commission Cost | nahi | nahi | adhoori: sirf Supplier type ke naam, 80 tak, search ke saath (F8) | nahi | nahi |
| P2 Party Statement | nahi | nahi | adhoori: sirf Supplier type ke naam, 80 tak, search ke saath (F8) | nahi | nahi |
| PC Register | haan | nahi | nahi | nahi | nahi |
| Site-wise PC | haan | nahi | nahi | nahi | nahi |
| Officer-wise PC | haan | nahi | nahi | nahi | nahi |
| PC Summary | haan | nahi | nahi | nahi | nahi |
| Subcontract Report | haan | nahi | apni list | nahi | nahi |
| Subcontract cards | haan | nahi | nahi | nahi | nahi |
| Real Stock Status | haan | nahi | nahi | haan | nahi |
| Work Programme | haan | nahi | nahi | nahi | nahi |
| TDS Register | haan | nahi | nahi | nahi | nahi |
| Salary TDS — Govt ko dena baaki | nahi | nahi | nahi | nahi | nahi |
| Tax Summary (GST + TDS) | nahi | nahi | nahi | nahi | nahi |
| Employee Tracking · Roz ki report | nahi | nahi | nahi | nahi | nahi |
| Employee Tracking · Sab employees | nahi | nahi | nahi | nahi | nahi |
| Employee Tracking · Monday report | nahi | nahi | nahi | nahi | nahi |
| Employee Tracking · Mera samay | nahi | nahi | nahi | nahi | nahi |
| Employee Tracking · Mahine ka score | nahi | nahi | nahi | nahi | nahi |
| Global history | nahi | nahi | nahi | nahi | nahi |
| Checking dashboard (sirf dekhna) | apni list | nahi | nahi | nahi | nahi |
| Bills Register | haan | nahi | haan | nahi | nahi |
| Payments Register | haan | haan | haan | nahi | nahi |
| Supplier Challan Register | haan | nahi | haan | nahi | nahi |
| Govt Receipts (RA) Register | haan | nahi | nahi | nahi | nahi |
| Other Income Register | haan | nahi | nahi | nahi | nahi |
| Daily Kharch Register | haan | nahi | nahi | nahi | nahi |
| Site Transfer Register | haan | nahi | nahi | nahi | nahi |
| Salary Register | haan | nahi | nahi | nahi | nahi |
| Labour Register | haan | nahi | haan | nahi | nahi |
| Fee Register | haan | nahi | haan | nahi | nahi |
| Kiraya Register | haan | nahi | haan | nahi | nahi |
| Trip Register | haan | nahi | haan | nahi | nahi |
| Stock Ledger | haan | nahi | nahi | haan | nahi |
| Total Expense Summary | haan | nahi | haan | nahi | apni list |
| Site-wise Comparison | haan | nahi | haan | nahi | apni list |
| Category Breakdown | haan | nahi | haan | nahi | apni list |
| Monthly Trend | haan | nahi | haan | nahi | apni list |
| Cash vs Accrual Split | haan | nahi | haan | nahi | apni list |
| Top Expenses | haan | nahi | haan | nahi | apni list |
| Party-wise Expense | haan | nahi | haan | nahi | apni list |
| Verification Status | haan | nahi | haan | nahi | apni list |
| Daily Report | haan | nahi | haan | nahi | apni list |
| Stock Valuation | haan | nahi | haan | haan | nahi |
| Stock Movement | haan | nahi | haan | haan | nahi |
| Low Stock Alert | haan | nahi | haan | haan | nahi |
| Item-wise Summary | haan | nahi | haan | haan | nahi |
| Site-wise Distribution | haan | nahi | haan | haan | nahi |
| Rate History | haan | nahi | haan | haan | nahi |
| Supplier Purchase | haan | nahi | haan | haan | nahi |
| Consumption Analysis | haan | nahi | haan | haan | nahi |
| Dead Stock | haan | nahi | haan | haan | nahi |
| Transfer Summary | haan | nahi | haan | haan | nahi |
| Transfer Summary | haan | nahi | nahi | nahi | nahi |
| In Transit | haan | nahi | nahi | nahi | nahi |
| By Source Site | haan | nahi | nahi | nahi | nahi |
| By Destination Site | haan | nahi | nahi | nahi | nahi |
| Item-wise Transfers | haan | nahi | nahi | nahi | nahi |
| Transfer Register | haan | nahi | nahi | nahi | nahi |
| Value Impact | haan | nahi | nahi | nahi | nahi |
| Warehouse Movement | haan | nahi | nahi | nahi | nahi |
| Delayed Receipts | haan | nahi | nahi | nahi | nahi |
| Exceptions | haan | nahi | nahi | nahi | nahi |
| FD Summary | haan | nahi | nahi | nahi | nahi |
| FD Maturity Calendar | haan | nahi | nahi | nahi | nahi |
| FD Ledger (In/Out) | haan | nahi | nahi | nahi | nahi |
| BG Summary | haan | nahi | nahi | nahi | nahi |
| BG Charges Register | haan | nahi | nahi | nahi | nahi |
| FD Linked to BG | haan | nahi | nahi | nahi | nahi |
| Wallet Balances | haan | nahi | nahi | nahi | nahi |
| Transfers Summary | haan | nahi | nahi | nahi | nahi |
| Site Cash Spent | haan | nahi | nahi | nahi | nahi |
| Staff Cash Spent | haan | nahi | haan | nahi | nahi |
| Pending Unchecked | haan | nahi | nahi | nahi | nahi |
| Financial Summary Dashboard | haan | nahi | nahi | nahi | nahi |
| Bills Analysis | haan | nahi | nahi | nahi | nahi |
| Payments Analysis | haan | nahi | nahi | nahi | nahi |
| Govt Receipts Analysis | haan | nahi | nahi | nahi | nahi |
| Expenses Analysis | haan | nahi | nahi | nahi | nahi |
| Cash Flow Statement | haan | nahi | nahi | nahi | nahi |
| Profitability Analysis | haan | nahi | nahi | nahi | nahi |
| Tax Summary | haan | nahi | nahi | nahi | nahi |
| Bank Reconciliation | haan | nahi | nahi | nahi | nahi |
| Outstanding Payables | haan | nahi | nahi | nahi | nahi |
| Outstanding Receivables | haan | nahi | nahi | nahi | nahi |
| Stock Summary | haan | nahi | nahi | nahi | nahi |
| Stock Movement (Full Reports) | haan | nahi | nahi | nahi | nahi |
| GRN Register | haan | nahi | nahi | nahi | nahi |
| Consumption Analysis (Full Reports) | haan | nahi | nahi | nahi | nahi |
| Transfer Register | haan | nahi | nahi | nahi | nahi |
| Reorder Analysis | haan | nahi | nahi | nahi | nahi |
| ABC Analysis | haan | nahi | nahi | nahi | nahi |
| Dead Stock (Full Reports) | haan | nahi | nahi | nahi | nahi |
| Rate Variance | haan | nahi | nahi | nahi | nahi |
| Supplier-wise Purchase | haan | nahi | nahi | nahi | nahi |
| Site-wise Stock | haan | nahi | nahi | nahi | nahi |
| Expiry Tracking | haan | nahi | nahi | nahi | nahi |
| Project Overview | haan | nahi | nahi | nahi | nahi |
| Site Performance | haan | nahi | nahi | nahi | nahi |
| Cost Analysis | haan | nahi | nahi | nahi | nahi |
| Progress Tracking | haan | nahi | nahi | nahi | nahi |
| Resource Utilization | haan | nahi | nahi | nahi | nahi |
| Material vs Budget | haan | nahi | nahi | nahi | nahi |
| Labour Analysis | haan | nahi | nahi | nahi | nahi |
| Equipment Utilization | haan | nahi | nahi | nahi | nahi |
| Subcontractor Performance | haan | nahi | nahi | nahi | nahi |
| Daily Progress | haan | nahi | nahi | nahi | nahi |
| Weekly Summary | haan | nahi | nahi | nahi | nahi |
| Monthly Review | haan | nahi | nahi | nahi | nahi |
| Supplier Analysis | haan | nahi | nahi | nahi | nahi |
| Party Ledger | haan | nahi | haan | nahi | nahi |
| Subcontractor Analysis | haan | nahi | nahi | nahi | nahi |
| Labour Contractor Analysis | haan | nahi | nahi | nahi | nahi |
| Outstanding Summary | haan | nahi | nahi | nahi | nahi |
| Payment History | haan | nahi | haan | nahi | nahi |
| Credit Analysis | haan | nahi | nahi | nahi | nahi |
| New Parties | haan | nahi | nahi | nahi | nahi |
| Inactive Parties | haan | nahi | nahi | nahi | nahi |
| Rate Comparison | haan | nahi | nahi | nahi | nahi |
| Compliance Status | haan | nahi | nahi | nahi | nahi |
| Transaction Summary | haan | nahi | haan | nahi | nahi |
| Challan Register | haan | nahi | nahi | nahi | nahi |
| Checking Status | haan | nahi | nahi | nahi | nahi |
| Approval Workflow | haan | nahi | nahi | nahi | nahi |
| Audit Trail (Full Reports) | haan | nahi | nahi | nahi | nahi |
| User Activity | haan | nahi | nahi | nahi | nahi |
| Data Quality | haan | nahi | nahi | nahi | nahi |
| Document Aging | haan | nahi | nahi | nahi | nahi |
| Exception Report | haan | nahi | nahi | nahi | nahi |
| Compliance Checklist | haan | nahi | nahi | nahi | nahi |
| KPI Dashboard | haan | nahi | nahi | nahi | nahi |
| Challan-Bill Mismatch | haan | nahi | nahi | nahi | nahi |
| Operations Summary | haan | nahi | nahi | nahi | nahi |
| Salary Register | haan | nahi | nahi | nahi | nahi |
| Site-wise Salary Cost | haan | nahi | nahi | nahi | nahi |
| Staff Salary Ledger | haan | nahi | nahi | nahi | nahi |
| Payment Status | haan | nahi | nahi | nahi | nahi |
| Components Breakdown | haan | nahi | nahi | nahi | nahi |
| Designation Summary | haan | nahi | nahi | nahi | nahi |
| Total Report | haan | nahi | nahi | nahi | nahi |
| Site-wise CTC | haan | nahi | nahi | nahi | nahi |
| Month-wise CTC | haan | nahi | nahi | nahi | nahi |
| Period-wise CTC | haan | nahi | nahi | nahi | nahi |
| Supplier Due Summary | haan | nahi | haan | haan | nahi |
| Supplier Transactions | haan | nahi | haan | nahi | nahi |
| Supplier Item Spend | haan | nahi | haan | haan | nahi |
| Supplier Rate Compare | haan | nahi | haan | haan | nahi |
| Supplier Unchecked List | haan | nahi | haan | nahi | nahi |
| Site Money Snapshot | haan | nahi | nahi | nahi | nahi |
| Site Cost Split | haan | nahi | nahi | haan | nahi |
| Site Material Summary | haan | nahi | nahi | haan | nahi |
| Site Due Snapshot | haan | nahi | nahi | haan | nahi |
| Site Unchecked Control | haan | nahi | nahi | haan | nahi |
| Party Summary | haan | haan | haan | nahi | nahi |
| Party Transactions | haan | haan | haan | nahi | nahi |
| Staff Salary & Advance | haan | nahi | haan | nahi | nahi |
| Labour / Subcontract Summary | haan | haan | haan | nahi | nahi |
| Lender & Interest | haan | haan | haan | nahi | nahi |
| Company Money Summary | haan | nahi | nahi | nahi | nahi |
| Simple Gross Profit | haan | nahi | nahi | nahi | nahi |
| Simple Net Profit | haan | nahi | nahi | nahi | nahi |
| Where Money Went | haan | nahi | nahi | nahi | nahi |
| Cashflow Simple | haan | nahi | nahi | nahi | nahi |
| Detailed Company Analysis | haan | nahi | nahi | nahi | nahi |
| Payment Summary | haan | haan | haan | nahi | nahi |
| Payments by Bank | haan | haan | haan | nahi | nahi |
| Payments by Party Type | haan | haan | haan | nahi | nahi |
| Due vs Paid | haan | haan | haan | nahi | nahi |
| Recent Payments | haan | haan | haan | nahi | nahi |
| Stock vs Planned Requirement | haan | nahi | nahi | nahi | nahi |
| Next 30/60/90 Day Need vs Stock | haan | nahi | nahi | nahi | nahi |
| Stage-wise Material Availability Risk | haan | nahi | nahi | nahi | nahi |
| Stock Movement vs Plan Variance (Monthly) | haan | nahi | nahi | nahi | nahi |
| Excess / Dead Stock vs Plan | haan | nahi | nahi | nahi | nahi |
| Planned% vs Achieved% (Stage-Month) | haan | nahi | nahi | nahi | nahi |
| Slippage & Critical Stages | haan | nahi | nahi | nahi | nahi |
| Stage-wise Target vs Executed | haan | nahi | nahi | nahi | nahi |
| Material-wise Consumption by Stage (Pivot) | haan | nahi | nahi | nahi | nahi |
| Monthly Consumption Trend vs Target | haan | nahi | nahi | nahi | nahi |
| Stage-wise Stock Summary | haan | nahi | nahi | nahi | nahi |
| Stage-wise Material Inflow | haan | nahi | nahi | nahi | nahi |
| Stage-wise Consumption vs WP Target | haan | nahi | nahi | nahi | nahi |
| Outstanding Payables | haan | haan | nahi | nahi | nahi |
| Outstanding Receivables | haan | haan | nahi | nahi | nahi |
| Category Kharch Report | haan | nahi | nahi | nahi | apni list |
| Owner Alerts | nahi | nahi | nahi | nahi | nahi |
| Audit Trail | nahi | nahi | nahi | nahi | nahi |
| Rate Intelligence | haan | nahi | nahi | nahi | nahi |
| Wallet ledger | nahi | nahi | nahi | nahi | nahi |
| Staff ledger | nahi | nahi | nahi | nahi | nahi |
| Material Rates | haan | nahi | nahi | nahi | nahi |
| Low Stock Alert | haan | nahi | haan | haan | nahi |
| Stock Table | haan | nahi | haan | haan | nahi |
| Reports Hub | nahi | nahi | nahi | nahi | nahi |
| Other Expenses (Total Expense) | haan | nahi | nahi | nahi | nahi |
| Roznamcha Register | haan | nahi | nahi | nahi | nahi |
| Salary Payments Register | haan | nahi | nahi | nahi | nahi |
| P2 Deals Register | haan | nahi | haan | nahi | nahi |
| Loans Register | haan | nahi | nahi | nahi | nahi |
| FD & BG Register | haan | nahi | nahi | nahi | nahi |
| Inventory Transactions Register | haan | nahi | nahi | haan | nahi |

