# REPORT-GROUPS — Phase 70

Catalogue (snapshot ST7301 owner, guide 5.6.0): **105 main reports + 42 दिखाओ views = 147 screens**. Levels (drill pages) travel with their main report and are not counted separately. A view goes with its main report. Groups follow the catalogue's own sections; the mixed sections (Books, Registers, Full Reports, Quick Reports, Outstanding) are split by each report's own name.

Placement notes: Government money (TDS Register, Salary TDS, Tax Summary GST + TDS) and Wallet ledger / Roznamcha go to 73 (Govt, Wallet), as the phase split names them; the Dues reports (Total Party Dues, Dues & Advance Book, Outstanding Payables / Receivables) and Company Insights are money reports, so Finance 70; Checking, Owner Alerts, Audit Trail and the Full › Operations reports are about bills / payments entries, so 71; PC (officer cash) is Wallet / Kharch, so 73.

| Group | Phase | Main | Views | Screens |
|---|---|---|---|---|
| Finance | 70 | 24 | 6 | 30 |
| Bills / Payments / Parties | 71 | 23 | 15 | 38 |
| Sites / Projects / Stock | 72 | 26 | 5 | 31 |
| Labour / Salary / Wallet / Kharch / P2 / Govt | 73 | 32 | 16 | 48 |
| **Total** | | **105** | **42** | **147** |

## 70 · Finance

| # | Catalogue section | Report id | Name | Kind | Levels |
|---|---|---|---|---|---|
| 1 | Current Status | `current-status` | Current Status | main | 2 |
| 2 | Total Party Dues | `total-party-dues` | Total Party Dues | main | 1 |
| 3 | Company Insights | `company-insights` | Company Insights | main | 8 |
| 4 | Universal Report | `universal-report` | Universal Report (paanchon books) | main |  |
| 5 | Books | `dues-advance-book` | Dues & Advance Book | main | 1 |
| 6 | Books | `bank-book` | Bank Book | main |  |
| 7 | Books | `loan-interest` | Loan & Interest | main |  |
| 8 | Books | `register.loans` | Loans Register | view of `loan-interest` |  |
| 9 | Books | `cash-day-book` | Cash Day Book | main | 1 |
| 10 | Books | `audit-book` | Audit (CA) | main | 2 |
| 11 | Individual ledgers | `ledger` | Individual ledger (har type) | main |  |
| 12 | Individual ledgers | `lender-statements` | Lender Statements (monthly) | main | 1 |
| 13 | Registers | `register.fd-bg` | FD & BG Register | main |  |
| 14 | FD & BG Reports | `fdbg.fd-summary` | FD Summary | main |  |
| 15 | FD & BG Reports | `fdbg.fd-ledger` | FD Ledger (In/Out) | view of `fdbg.fd-summary` |  |
| 16 | FD & BG Reports | `fdbg.fd-bg-linked` | FD Linked to BG | view of `fdbg.fd-summary` |  |
| 17 | FD & BG Reports | `fdbg.fd-maturity` | FD Maturity Calendar | main |  |
| 18 | FD & BG Reports | `fdbg.bg-summary` | BG Summary | main |  |
| 19 | FD & BG Reports | `fdbg.bg-charges` | BG Charges Register | view of `fdbg.bg-summary` |  |
| 20 | Full Reports | `full.financial.profitability` | Profitability Analysis | main |  |
| 21 | Full Reports | `full.financial.bank-reconciliation` | Bank Reconciliation | main |  |
| 22 | Quick Reports | `quick.company.money-summary` | Company Money Summary | main |  |
| 23 | Quick Reports | `quick.company.gross-profit` | Simple Gross Profit | main |  |
| 24 | Quick Reports | `quick.company.net-profit` | Simple Net Profit | main |  |
| 25 | Quick Reports | `quick.company.where-money-went` | Where Money Went | main |  |
| 26 | Quick Reports | `quick.company.cashflow` | Cashflow Simple | main |  |
| 27 | Quick Reports | `full.financial.cash-flow` | Cash Flow Statement | view of `quick.company.cashflow` |  |
| 28 | Quick Reports | `quick.company.detailed-analysis` | Detailed Company Analysis | main |  |
| 29 | Outstanding, alerts & rates | `outstanding.payables` | Outstanding Payables | main |  |
| 30 | Outstanding, alerts & rates | `outstanding.receivables` | Outstanding Receivables | view of `outstanding.payables` |  |

## 71 · Bills / Payments / Parties

| # | Catalogue section | Report id | Name | Kind | Levels |
|---|---|---|---|---|---|
| 1 | Subcontract | `subcontract.report` | Subcontract Report | main | 1 |
| 2 | Subcontract | `subcontract.cards` | Subcontract cards | view of `subcontract.report` |  |
| 3 | Subcontract | `quick.people.labour-subcontract` | Labour / Subcontract Summary | view of `subcontract.report` |  |
| 4 | Checking dashboard | `checking` | Checking dashboard (sirf dekhna) | main |  |
| 5 | Registers | `register.bills` | Bills Register | main |  |
| 6 | Registers | `register.payments` | Payments Register | main |  |
| 7 | Registers | `register.challans` | Supplier Challan Register | main |  |
| 8 | Registers | `full.operations.mismatch-report` | Challan-Bill Mismatch | view of `register.challans` |  |
| 9 | Registers | `register.other-income` | Other Income Register | main |  |
| 10 | Full Reports | `full.financial.bills-analysis` | Bills Analysis | main |  |
| 11 | Full Reports | `full.financial.payments-analysis` | Payments Analysis | main |  |
| 12 | Full Reports | `quick.payments.summary` | Payment Summary | view of `full.financial.payments-analysis` |  |
| 13 | Full Reports | `quick.payments.by-bank` | Payments by Bank | view of `full.financial.payments-analysis` |  |
| 14 | Full Reports | `quick.payments.by-party-type` | Payments by Party Type | view of `full.financial.payments-analysis` |  |
| 15 | Full Reports | `quick.payments.due-vs-paid` | Due vs Paid | view of `full.financial.payments-analysis` |  |
| 16 | Full Reports | `quick.payments.recent` | Recent Payments | view of `full.financial.payments-analysis` |  |
| 17 | Full Reports | `full.parties.payment-history` | Payment History | view of `full.financial.payments-analysis` |  |
| 18 | Full Reports | `full.parties.supplier-analysis` | Supplier Analysis | main |  |
| 19 | Full Reports | `full.parties.subcontractor-analysis` | Subcontractor Analysis | main |  |
| 20 | Full Reports | `full.parties.labour-contractor-analysis` | Labour Contractor Analysis | main |  |
| 21 | Full Reports | `full.parties.credit-analysis` | Credit Analysis | main |  |
| 22 | Full Reports | `full.parties.rate-comparison` | Rate Comparison | main |  |
| 23 | Full Reports | `full.operations.checking-status` | Checking Status | main |  |
| 24 | Full Reports | `full.operations.approval-workflow` | Approval Workflow | main |  |
| 25 | Full Reports | `full.operations.document-aging` | Document Aging | view of `full.operations.approval-workflow` |  |
| 26 | Full Reports | `full.operations.exception-report` | Exception Report | view of `full.operations.approval-workflow` |  |
| 27 | Full Reports | `full.operations.user-activity` | User Activity | main |  |
| 28 | Quick Reports | `quick.suppliers.due-summary` | Supplier Due Summary | main |  |
| 29 | Quick Reports | `quick.suppliers.unchecked` | Supplier Unchecked List | view of `quick.suppliers.due-summary` |  |
| 30 | Quick Reports | `quick.suppliers.transactions` | Supplier Transactions | view of `quick.suppliers.due-summary` |  |
| 31 | Quick Reports | `quick.suppliers.item-spend` | Supplier Item Spend | main |  |
| 32 | Quick Reports | `quick.suppliers.rate-compare` | Supplier Rate Compare | main |  |
| 33 | Quick Reports | `quick.people.party-summary` | Party Summary | main |  |
| 34 | Quick Reports | `quick.people.transactions` | Party Transactions | main |  |
| 35 | Outstanding, alerts & rates | `owner-alerts` | Owner Alerts | main |  |
| 36 | Outstanding, alerts & rates | `full.operations.kpi-dashboard` | KPI Dashboard | view of `owner-alerts` |  |
| 37 | Outstanding, alerts & rates | `audit-trail` | Audit Trail | main |  |
| 38 | Outstanding, alerts & rates | `full.operations.audit-trail` | Audit Trail (Full Reports) | view of `audit-trail` |  |

## 72 · Sites / Projects / Stock

| # | Catalogue section | Report id | Name | Kind | Levels |
|---|---|---|---|---|---|
| 1 | Books | `site-cost` | Site Cost | main |  |
| 2 | Work Programme | `real-stock-status` | Real Stock Status | main |  |
| 3 | Work Programme | `inventory.valuation` | Stock Valuation | view of `real-stock-status` |  |
| 4 | Work Programme | `work-programme` | Work Programme | main |  |
| 5 | Registers | `register.site-transfers` | Site Transfer Register | main |  |
| 6 | Registers | `stock-ledger` | Stock Ledger | main |  |
| 7 | Registers | `register.inventory-transactions` | Inventory Transactions Register | main |  |
| 8 | Inventory Reports | `inventory.movement` | Stock Movement | main |  |
| 9 | Inventory Reports | `full.inventory.movement-summary` | Stock Movement (Full Reports) | view of `inventory.movement` |  |
| 10 | Inventory Reports | `inventory.low-stock` | Low Stock Alert | main |  |
| 11 | Inventory Reports | `inventory.by-site` | Site-wise Distribution | main |  |
| 12 | Inventory Reports | `inventory.rate-history` | Rate History | main |  |
| 13 | Inventory Reports | `inventory.consumption` | Consumption Analysis | main |  |
| 14 | Inventory Reports | `full.inventory.consumption-analysis` | Consumption Analysis (Full Reports) | view of `inventory.consumption` |  |
| 15 | Inventory Reports | `inventory.dead-stock` | Dead Stock | main |  |
| 16 | Inventory Reports | `full.inventory.dead-stock` | Dead Stock (Full Reports) | view of `inventory.dead-stock` |  |
| 17 | Site to Site Reports | `transfer.in-transit` | In Transit | main |  |
| 18 | Site to Site Reports | `transfer.delayed-receipts` | Delayed Receipts | main |  |
| 19 | Full Reports | `full.projects.site-performance` | Site Performance | main |  |
| 20 | Full Reports | `full.projects.overview` | Project Overview | view of `full.projects.site-performance` |  |
| 21 | Full Reports | `full.projects.cost-analysis` | Cost Analysis | main |  |
| 22 | Full Reports | `full.projects.progress-tracking` | Progress Tracking | main |  |
| 23 | Full Reports | `full.projects.material-consumption-vs-budget` | Material vs Budget | main |  |
| 24 | Full Reports | `full.projects.daily-progress` | Daily Progress | main |  |
| 25 | Quick Reports | `quick.sites.money-snapshot` | Site Money Snapshot | main |  |
| 26 | Quick Reports | `quick.sites.cost-split` | Site Cost Split | main |  |
| 27 | Quick Reports | `quick.sites.material-summary` | Site Material Summary | main |  |
| 28 | Quick Reports | `quick.sites.due-snapshot` | Site Due Snapshot | main |  |
| 29 | Quick Reports | `quick.sites.unchecked-control` | Site Unchecked Control | main |  |
| 30 | WP Reports | `wp.S2-upcoming-need` | Next 30/60/90 Day Need vs Stock | main |  |
| 31 | Outstanding, alerts & rates | `market-rates` | Rate Intelligence | main |  |

## 73 · Labour / Salary / Wallet / Kharch / P2 / Govt

| # | Catalogue section | Report id | Name | Kind | Levels |
|---|---|---|---|---|---|
| 1 | P2 reports | `p2.deal-summary` | P2 Deal Summary | main |  |
| 2 | P2 reports | `p2.pending` | P2 Pending (Outstanding) | main |  |
| 3 | P2 reports | `p2.receipts` | P2 Receipts Register | main |  |
| 4 | P2 reports | `p2.commission-cost` | P2 Commission Cost | main |  |
| 5 | P2 reports | `p2.party-statement` | P2 Party Statement | main |  |
| 6 | PC reports | `pc.register` | PC Register | main |  |
| 7 | PC reports | `pc.site-wise` | Site-wise PC | main | 1 |
| 8 | PC reports | `pc.officer-wise` | Officer-wise PC | view of `pc.site-wise` |  |
| 9 | PC reports | `pc.summary` | PC Summary | view of `pc.site-wise` |  |
| 10 | Government money | `tds-register` | TDS Register | main |  |
| 11 | Government money | `salary-tds-pending` | Salary TDS — Govt ko dena baaki | main |  |
| 12 | Government money | `tax-summary` | Tax Summary (GST + TDS) | main |  |
| 13 | Registers | `register.govt-receipts` | Govt Receipts (RA) Register | main |  |
| 14 | Registers | `register.daily-kharch` | Daily Kharch Register | main |  |
| 15 | Registers | `register.salary` | Salary Register | main |  |
| 16 | Registers | `register.labour` | Labour Register | main |  |
| 17 | Registers | `register.fee` | Fee Register | main |  |
| 18 | Registers | `register.kiraya` | Kiraya Register | main |  |
| 19 | Registers | `register.trip` | Trip Register | main |  |
| 20 | Registers | `register.other-expenses` | Other Expenses (Total Expense) | main |  |
| 21 | Registers | `register.roznamcha` | Roznamcha Register | main |  |
| 22 | Registers | `register.p2-deals` | P2 Deals Register | main |  |
| 23 | Expense Reports | `expense.summary` | Total Expense Summary | main |  |
| 24 | Expense Reports | `expense.by-site` | Site-wise Comparison | view of `expense.summary` |  |
| 25 | Expense Reports | `expense.by-category` | Category Breakdown | view of `expense.summary` |  |
| 26 | Expense Reports | `expense.monthly-trend` | Monthly Trend | view of `expense.summary` |  |
| 27 | Expense Reports | `expense.cash-vs-accrual` | Cash vs Accrual Split | view of `expense.summary` |  |
| 28 | Expense Reports | `expense.top-expenses` | Top Expenses | view of `expense.summary` |  |
| 29 | Expense Reports | `expense.by-party` | Party-wise Expense | view of `expense.summary` |  |
| 30 | Expense Reports | `expense.checking-status` | Verification Status | view of `expense.summary` |  |
| 31 | Expense Reports | `expense.daily` | Daily Report | view of `expense.summary` |  |
| 32 | Roznamcha Reports | `roznamcha.wallet-balances` | Wallet Balances | main |  |
| 33 | Roznamcha Reports | `roznamcha.transfers-summary` | Transfers Summary | view of `roznamcha.wallet-balances` |  |
| 34 | Roznamcha Reports | `roznamcha.site-expenses` | Site Cash Spent | main |  |
| 35 | Roznamcha Reports | `roznamcha.staff-expenses` | Staff Cash Spent | view of `roznamcha.site-expenses` |  |
| 36 | Roznamcha Reports | `roznamcha.pending-expenses` | Pending Unchecked | view of `roznamcha.site-expenses` |  |
| 37 | Full Reports | `full.financial.receipts-analysis` | Govt Receipts Analysis | main |  |
| 38 | Salary Reports | `salary.site-cost-summary` | Site-wise Salary Cost | main |  |
| 39 | Salary Reports | `salary.staff-ledger-summary` | Staff Salary Ledger | main |  |
| 40 | Salary Reports | `salary.payment-status` | Payment Status | main |  |
| 41 | Salary Reports | `register.salary-payments` | Salary Payments Register | view of `salary.payment-status` |  |
| 42 | Salary Reports | `salary.ctc-site-wise` | Site-wise CTC | main |  |
| 43 | Salary Reports | `salary.ctc-month-wise` | Month-wise CTC | view of `salary.ctc-site-wise` |  |
| 44 | Salary Reports | `salary.ctc-period-wise` | Period-wise CTC | view of `salary.ctc-site-wise` |  |
| 45 | Quick Reports | `quick.people.staff-advance` | Staff Salary & Advance | main |  |
| 46 | Outstanding, alerts & rates | `category-kharch` | Category Kharch Report | main |  |
| 47 | Outstanding, alerts & rates | `wallet-ledger` | Wallet ledger | main |  |
| 48 | Outstanding, alerts & rates | `staff-ledger` | Staff ledger | main |  |
