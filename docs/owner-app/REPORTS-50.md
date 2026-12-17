# REPORTS-50 — phone ki reports: pehli 50 + Naye 25 + Aur kaam 30 (aur baaki ka record)

> Yeh file `backend/tools/owner_app_guide.py` se banti hai (`backend/owner_app/first50.py` se). Haath se mat badlo. Pipeline `owner-app/v1` · guide 5.5.1 · 18 Dec 2026.

Owner 14 Dec 2026: "Phle 50 report ka pipeline bana lo, baaki ka record rakhna, baad me bhejenge." Har report ke doosre roop `dikhao` me
(ginti me nahi). Check everything abhi sirf pehli 50 aur unke roop.

## Pehli 50

| # | Report | id | Kahan | दिखाओ (doosre roop) |
|---:|---|---|---|---|
| 1 | Current Status | `current-status` | Home | — |
| 2 | Company Insights | `company-insights` | Home | — |
| 3 | Total Party Dues | `total-party-dues` | Home | — |
| 4 | Bills Register | `register.bills` | Home | — |
| 5 | Payments Register | `register.payments` | Home | — |
| 6 | Govt Receipts (RA) Register | `register.govt-receipts` | Home | — |
| 7 | Daily Kharch Register | `register.daily-kharch` | Home | — |
| 8 | Other Income Register | `register.other-income` | Home | — |
| 9 | Supplier Challan Register | `register.challans` | Home | `full.operations.mismatch-report` (Challan-Bill Mismatch) |
| 10 | Site Transfer Register | `register.site-transfers` | Home | — |
| 11 | Salary Register | `register.salary` | Home | — |
| 12 | Labour Register | `register.labour` | Home | — |
| 13 | Kiraya Register | `register.kiraya` | Home | — |
| 14 | Trip Register | `register.trip` | Home | — |
| 15 | Fee Register | `register.fee` | Home | — |
| 16 | TDS Register | `tds-register` | Home | — |
| 17 | PC Register | `pc.register` | Home | — |
| 18 | P2 Receipts Register | `p2.receipts` | Home | — |
| 19 | Real Stock Status | `real-stock-status` | Home | `inventory.valuation` (Stock Valuation) |
| 20 | Stock Ledger | `stock-ledger` | Home | — |
| 21 | Site Cost | `site-cost` | Home | — |
| 22 | Work Programme | `work-programme` | Home | — |
| 23 | Dues & Advance Book | `dues-advance-book` | Home | — |
| 24 | Bank Book | `bank-book` | Home | — |
| 25 | Cash Day Book | `cash-day-book` | Home | — |
| 26 | Individual ledger (har type) | `ledger` | Home | — |
| 27 | Universal Report (paanchon books) | `universal-report` | Home | — |
| 28 | Checking dashboard (sirf dekhna) | `checking` | Home | — |
| 29 | Company Money Summary | `quick.company.money-summary` | Aur reports | — |
| 30 | Site Money Snapshot | `quick.sites.money-snapshot` | Aur reports | — |
| 31 | Site Due Snapshot | `quick.sites.due-snapshot` | Aur reports | — |
| 32 | Outstanding Payables | `outstanding.payables` | Aur reports | `outstanding.receivables` (Outstanding Receivables) |
| 33 | Audit (CA) | `audit-book` | Aur reports | — |
| 34 | Wallet ledger | `wallet-ledger` | Aur reports | — |
| 35 | Staff ledger | `staff-ledger` | Aur reports | — |
| 36 | Payments Analysis | `full.financial.payments-analysis` | Aur reports | `quick.payments.summary` (Payment Summary), `quick.payments.by-bank` (Payments by Bank), `quick.payments.by-party-type` (Payments by Party Type), `quick.payments.due-vs-paid` (Due vs Paid), `quick.payments.recent` (Recent Payments), `full.parties.payment-history` (Payment History) |
| 37 | Bills Analysis | `full.financial.bills-analysis` | Aur reports | — |
| 38 | Supplier Due Summary | `quick.suppliers.due-summary` | Aur reports | `quick.suppliers.unchecked` (Supplier Unchecked List), `quick.suppliers.transactions` (Supplier Transactions) |
| 39 | P2 Deal Summary | `p2.deal-summary` | Aur reports | — |
| 40 | P2 Pending (Outstanding) | `p2.pending` | Aur reports | — |
| 41 | P2 Party Statement | `p2.party-statement` | Aur reports | — |
| 42 | P2 Commission Cost | `p2.commission-cost` | Aur reports | — |
| 43 | Wallet Balances | `roznamcha.wallet-balances` | Aur reports | `roznamcha.transfers-summary` (Transfers Summary) |
| 44 | Site Cash Spent | `roznamcha.site-expenses` | Aur reports | `roznamcha.staff-expenses` (Staff Cash Spent), `roznamcha.pending-expenses` (Pending Unchecked) |
| 45 | Subcontract Report | `subcontract.report` | Aur reports | `subcontract.cards` (Subcontract cards), `quick.people.labour-subcontract` (Labour / Subcontract Summary) |
| 46 | Cashflow Simple | `quick.company.cashflow` | Aur reports | `full.financial.cash-flow` (Cash Flow Statement) |
| 47 | Where Money Went | `quick.company.where-money-went` | Aur reports | — |
| 48 | Total Expense Summary | `expense.summary` | Aur reports | `expense.by-site` (Site-wise Comparison), `expense.by-category` (Category Breakdown), `expense.monthly-trend` (Monthly Trend), `expense.cash-vs-accrual` (Cash vs Accrual Split), `expense.top-expenses` (Top Expenses), `expense.by-party` (Party-wise Expense), `expense.checking-status` (Verification Status), `expense.daily` (Daily Report) |
| 49 | Approval Workflow | `full.operations.approval-workflow` | Aur reports | `full.operations.document-aging` (Document Aging), `full.operations.exception-report` (Exception Report) |
| 50 | Owner Alerts | `owner-alerts` | Aur reports | `full.operations.kpi-dashboard` (KPI Dashboard) |

## Naye reports (5.2, 25 reports)

Owner 16 Dec 2026: 25 nayi reports, Home ke apne khaane **"Naye reports"** me (`GET /catalog` ka `naye`); upar **Important** (8), jo app ki
2nd story bhi hai. Yeh `groups` (All reports) me bhi hain, `more` me nahi. Check everything me background check ke baad judengi.

| # | Report | id | Kahan | दिखाओ (doosre roop) |
|---:|---|---|---|---|
| 51 | Site Performance | `full.projects.site-performance` | Naye reports · Important | `full.projects.overview` (Project Overview) |
| 52 | Simple Gross Profit | `quick.company.gross-profit` | Naye reports · Important | — |
| 53 | Simple Net Profit | `quick.company.net-profit` | Naye reports · Important | — |
| 54 | Profitability Analysis | `full.financial.profitability` | Naye reports · Important | — |
| 55 | Loan & Interest | `loan-interest` | Naye reports · Important | `register.loans` (Loans Register) |
| 56 | Tax Summary (GST + TDS) | `tax-summary` | Naye reports · Important | — |
| 57 | FD Maturity Calendar | `fdbg.fd-maturity` | Naye reports · Important | — |
| 58 | Low Stock Alert | `inventory.low-stock` | Naye reports · Important | — |
| 59 | Govt Receipts Analysis | `full.financial.receipts-analysis` | Naye reports · Paisa / Profit | — |
| 60 | Detailed Company Analysis | `quick.company.detailed-analysis` | Naye reports · Paisa / Profit | — |
| 61 | Bank Reconciliation | `full.financial.bank-reconciliation` | Naye reports · Paisa / Profit | — |
| 62 | Cost Analysis | `full.projects.cost-analysis` | Naye reports · Site | — |
| 63 | Material vs Budget | `full.projects.material-consumption-vs-budget` | Naye reports · Site | — |
| 64 | Site Cost Split | `quick.sites.cost-split` | Naye reports · Site | — |
| 65 | Next 30/60/90 Day Need vs Stock | `wp.S2-upcoming-need` | Naye reports · Site | — |
| 66 | Lender Statements (monthly) | `lender-statements` | Naye reports · Loan, FD/BG, Tax | — |
| 67 | FD Summary | `fdbg.fd-summary` | Naye reports · Loan, FD/BG, Tax | `fdbg.fd-ledger` (FD Ledger (In/Out)), `fdbg.fd-bg-linked` (FD Linked to BG) |
| 68 | BG Summary | `fdbg.bg-summary` | Naye reports · Loan, FD/BG, Tax | `fdbg.bg-charges` (BG Charges Register) |
| 69 | Salary TDS — Govt ko dena baaki | `salary-tds-pending` | Naye reports · Loan, FD/BG, Tax | — |
| 70 | Party Summary | `quick.people.party-summary` | Naye reports · Party / Supplier | — |
| 71 | Supplier Analysis | `full.parties.supplier-analysis` | Naye reports · Party / Supplier | — |
| 72 | Supplier Rate Compare | `quick.suppliers.rate-compare` | Naye reports · Party / Supplier | — |
| 73 | In Transit | `transfer.in-transit` | Naye reports · Stock | — |
| 74 | Payment Status | `salary.payment-status` | Naye reports · Salary | `register.salary-payments` (Salary Payments Register) |
| 75 | Site-wise Salary Cost | `salary.site-cost-summary` | Naye reports · Salary | — |

## Aur kaam ki reports (5.5, 30 reports)

Owner 17 Dec 2026 (App Agent ki pasand, "Baad me" se): `naye` ke groups me, har group par `box: "Aur kaam ki reports"`; `groups` (All reports) me bhi.

| # | Report | id | Kahan | दिखाओ (doosre roop) |
|---:|---|---|---|---|
| 76 | Party Transactions | `quick.people.transactions` | Aur kaam ki reports · Party aur paisa | — |
| 77 | Roznamcha Register | `register.roznamcha` | Aur kaam ki reports · Party aur paisa | — |
| 78 | Category Kharch Report | `category-kharch` | Aur kaam ki reports · Party aur paisa | — |
| 79 | Other Expenses (Total Expense) | `register.other-expenses` | Aur kaam ki reports · Party aur paisa | — |
| 80 | P2 Deals Register | `register.p2-deals` | Aur kaam ki reports · Party aur paisa | — |
| 81 | FD & BG Register | `register.fd-bg` | Aur kaam ki reports · Party aur paisa | — |
| 82 | Staff Salary Ledger | `salary.staff-ledger-summary` | Aur kaam ki reports · Staff aur salary | — |
| 83 | Staff Salary & Advance | `quick.people.staff-advance` | Aur kaam ki reports · Staff aur salary | — |
| 84 | Site-wise CTC | `salary.ctc-site-wise` | Aur kaam ki reports · Staff aur salary | `salary.ctc-month-wise` (Month-wise CTC), `salary.ctc-period-wise` (Period-wise CTC) |
| 85 | Site-wise PC | `pc.site-wise` | Aur kaam ki reports · Staff aur salary | `pc.officer-wise` (Officer-wise PC), `pc.summary` (PC Summary) |
| 86 | Site Unchecked Control | `quick.sites.unchecked-control` | Aur kaam ki reports · Site aur Checking | — |
| 87 | Site Material Summary | `quick.sites.material-summary` | Aur kaam ki reports · Site aur Checking | — |
| 88 | Checking Status | `full.operations.checking-status` | Aur kaam ki reports · Site aur Checking | — |
| 89 | Audit Trail | `audit-trail` | Aur kaam ki reports · Site aur Checking | `full.operations.audit-trail` (Audit Trail (Full Reports)) |
| 90 | User Activity | `full.operations.user-activity` | Aur kaam ki reports · Site aur Checking | — |
| 91 | Supplier Item Spend | `quick.suppliers.item-spend` | Aur kaam ki reports · Supplier aur rate | — |
| 92 | Rate Comparison | `full.parties.rate-comparison` | Aur kaam ki reports · Supplier aur rate | — |
| 93 | Rate Intelligence | `market-rates` | Aur kaam ki reports · Supplier aur rate | — |
| 94 | Credit Analysis | `full.parties.credit-analysis` | Aur kaam ki reports · Supplier aur rate | — |
| 95 | Subcontractor Analysis | `full.parties.subcontractor-analysis` | Aur kaam ki reports · Supplier aur rate | — |
| 96 | Labour Contractor Analysis | `full.parties.labour-contractor-analysis` | Aur kaam ki reports · Supplier aur rate | — |
| 97 | Inventory Transactions Register | `register.inventory-transactions` | Aur kaam ki reports · Stock | — |
| 98 | Stock Movement | `inventory.movement` | Aur kaam ki reports · Stock | `full.inventory.movement-summary` (Stock Movement (Full Reports)) |
| 99 | Site-wise Distribution | `inventory.by-site` | Aur kaam ki reports · Stock | — |
| 100 | Rate History | `inventory.rate-history` | Aur kaam ki reports · Stock | — |
| 101 | Consumption Analysis | `inventory.consumption` | Aur kaam ki reports · Stock | `full.inventory.consumption-analysis` (Consumption Analysis (Full Reports)) |
| 102 | Dead Stock | `inventory.dead-stock` | Aur kaam ki reports · Stock | `full.inventory.dead-stock` (Dead Stock (Full Reports)) |
| 103 | Delayed Receipts | `transfer.delayed-receipts` | Aur kaam ki reports · Stock | — |
| 104 | Progress Tracking | `full.projects.progress-tracking` | Aur kaam ki reports · Kaam ki pragati | — |
| 105 | Daily Progress | `full.projects.daily-progress` | Aur kaam ki reports · Kaam ki pragati | — |

## Baad me (68 reports, pipeline bani hai, phone ko abhi nahi bheji)

In ka pata (`GET /reports/{id}`) chalta rahega, par catalog me nahi aati; app inhe na dikhaye. Owner ke kehne par yahin se agla batch.

| Report | id | group |
|---|---|---|
| Employee Tracking · Roz ki report | `employee-tracking` | employee-tracking |
| Employee Tracking · Sab employees | `employee-tracking.team` | employee-tracking |
| Employee Tracking · Monday report | `employee-tracking.weekly` | employee-tracking |
| Employee Tracking · Mera samay | `employee-tracking.me` | employee-tracking |
| Employee Tracking · Mahine ka score | `employee-tracking.score` | employee-tracking |
| Global history | `global-history` | global-history |
| Item-wise Summary | `inventory.by-item` | inventory-reports |
| Supplier Purchase | `inventory.supplier-purchase` | inventory-reports |
| Transfer Summary | `inventory.transfers` | inventory-reports |
| Transfer Summary | `transfer.summary` | site-transfer-reports |
| By Source Site | `transfer.by-source` | site-transfer-reports |
| By Destination Site | `transfer.by-destination` | site-transfer-reports |
| Item-wise Transfers | `transfer.by-item` | site-transfer-reports |
| Transfer Register | `transfer.register` | site-transfer-reports |
| Value Impact | `transfer.value-impact` | site-transfer-reports |
| Warehouse Movement | `transfer.warehouse-movement` | site-transfer-reports |
| Exceptions | `transfer.exceptions` | site-transfer-reports |
| Financial Summary Dashboard | `full.financial.summary` | full-reports |
| Expenses Analysis | `full.financial.expenses-analysis` | full-reports |
| Tax Summary | `full.financial.tax-summary` | full-reports |
| Outstanding Payables | `full.financial.outstanding-payables` | full-reports |
| Outstanding Receivables | `full.financial.outstanding-receivables` | full-reports |
| Stock Summary | `full.inventory.stock-summary` | full-reports |
| GRN Register | `full.inventory.grn-register` | full-reports |
| Transfer Register | `full.inventory.transfer-register` | full-reports |
| Reorder Analysis | `full.inventory.reorder-analysis` | full-reports |
| ABC Analysis | `full.inventory.abc-analysis` | full-reports |
| Rate Variance | `full.inventory.rate-variance` | full-reports |
| Supplier-wise Purchase | `full.inventory.supplier-wise-purchase` | full-reports |
| Site-wise Stock | `full.inventory.site-wise-stock` | full-reports |
| Expiry Tracking | `full.inventory.expiry-tracking` | full-reports |
| Resource Utilization | `full.projects.resource-utilization` | full-reports |
| Labour Analysis | `full.projects.labour-analysis` | full-reports |
| Equipment Utilization | `full.projects.equipment-utilization` | full-reports |
| Subcontractor Performance | `full.projects.subcontractor-performance` | full-reports |
| Weekly Summary | `full.projects.weekly-summary` | full-reports |
| Monthly Review | `full.projects.monthly-review` | full-reports |
| Party Ledger | `full.parties.ledger.party` | full-reports |
| Outstanding Summary | `full.parties.outstanding-summary` | full-reports |
| New Parties | `full.parties.new-parties` | full-reports |
| Inactive Parties | `full.parties.inactive-parties` | full-reports |
| Compliance Status | `full.parties.compliance-status` | full-reports |
| Transaction Summary | `full.parties.transaction-summary` | full-reports |
| Challan Register | `full.operations.challan-register` | full-reports |
| Data Quality | `full.operations.data-quality` | full-reports |
| Compliance Checklist | `full.operations.compliance-checklist` | full-reports |
| Operations Summary | `full.operations.summary-dashboard` | full-reports |
| Salary Register | `salary.salary-register` | salary-reports |
| Components Breakdown | `salary.components-breakdown` | salary-reports |
| Designation Summary | `salary.designation-summary` | salary-reports |
| Total Report | `salary.total-report` | salary-reports |
| Lender & Interest | `quick.people.lender-interest` | quick-reports |
| Stock vs Planned Requirement | `wp.S1-stock-vs-planned` | wp-reports |
| Stage-wise Material Availability Risk | `wp.S3-availability-risk` | wp-reports |
| Stock Movement vs Plan Variance (Monthly) | `wp.S4-movement-variance` | wp-reports |
| Excess / Dead Stock vs Plan | `wp.S5-excess-stock` | wp-reports |
| Planned% vs Achieved% (Stage-Month) | `wp.T1-planned-vs-achieved` | wp-reports |
| Slippage & Critical Stages | `wp.T2-slippage` | wp-reports |
| Stage-wise Target vs Executed | `wp.M1-target-vs-executed` | wp-reports |
| Material-wise Consumption by Stage (Pivot) | `wp.M2-material-by-stage` | wp-reports |
| Monthly Consumption Trend vs Target | `wp.M3-monthly-trend` | wp-reports |
| Stage-wise Stock Summary | `wp.R1-stage-stock-summary` | wp-reports |
| Stage-wise Material Inflow | `wp.R2-stage-material-inflow` | wp-reports |
| Stage-wise Consumption vs WP Target | `wp.R3-stage-consumption-vs-target` | wp-reports |
| Material Rates | `insights.material-rates` | outstanding |
| Low Stock Alert | `insights.low-stock` | outstanding |
| Stock Table | `insights.stock-table` | outstanding |
| Reports Hub | `reports-hub` | outstanding |
