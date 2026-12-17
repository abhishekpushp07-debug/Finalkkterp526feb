# 02 — Poori report list (har report ke 10 point)

> Yeh file `backend/tools/owner_app_guide.py` se banti hai, pipeline ki apni report list se. Haath se mat badlo. Pipeline `owner-app/v1` · guide 5.5.0 · 18 Dec 2026.

Kul 240 report / level: 240 ki pipeline bani hai, 0 abhi baaki.

## Suchi
## Home (app ka pehla report parda)

`GET /api/owner-app/v1/catalog` ka `home`: 34 report, 4 group, owner ke kram me. Baaki har bani report `more` ("Aur reports") me. Line par `query` = report kholte waqt pehle se laga filter; `also` = usi report ka doosra button.

| # | Group | Line | Report id | Pehla filter |
|---:|---|---|---|---|
| 1 | Company Report aur Current Insights | Company Report (Current Status) | `current-status` | — |
| 2 | Company Report aur Current Insights | Company Insights | `company-insights` | — |
| 3 | Company Report aur Current Insights | Profit (Gross aur Net) · aur: Gross Profit | `company-insights.drill` | `type=profit_net` |
| 4 | Company Report aur Current Insights | Total Party Dues | `total-party-dues` | — |
| 5 | Company Report aur Current Insights | Concurrent Supplier Report | `company-insights.suppliers` | — |
| 6 | Company Report aur Current Insights | Concurrent Party (Except Suppliers) | `company-insights.parties` | — |
| 7 | Company Report aur Current Insights | Concurrent Site Report | `company-insights.site-suppliers` | — |
| 8 | Company Report aur Current Insights | Concurrent Party Report (Site-wise) | `company-insights.site-parties` | — |
| 9 | Company Report aur Current Insights | Loan Aggregate Report | `company-insights.loans` | — |
| 10 | Company Report aur Current Insights | Aggregate All Expense | `company-insights.expenses` | — |
| 11 | Saare Register | Bills Register | `register.bills` | — |
| 12 | Saare Register | Payments Register | `register.payments` | — |
| 13 | Saare Register | Govt Receipts (RA) Register | `register.govt-receipts` | — |
| 14 | Saare Register | Daily Kharch Register | `register.daily-kharch` | — |
| 15 | Saare Register | Other Income Register | `register.other-income` | — |
| 16 | Saare Register | Supplier Challan Register | `register.challans` | — |
| 17 | Saare Register | Site Transfer Register | `register.site-transfers` | — |
| 18 | Saare Register | Salary Register | `register.salary` | — |
| 19 | Saare Register | Labour Register | `register.labour` | — |
| 20 | Saare Register | Kiraya Register | `register.kiraya` | — |
| 21 | Saare Register | Trip Register | `register.trip` | — |
| 22 | Saare Register | Fee Register | `register.fee` | — |
| 23 | Saare Register | TDS Register | `tds-register` | — |
| 24 | Saare Register | PC Register | `pc.register` | — |
| 25 | Saare Register | P2 Receipts Register | `p2.receipts` | — |
| 26 | Stock aur kaam | Real Stock Status | `real-stock-status` | — |
| 27 | Stock aur kaam | Stock Ledger | `stock-ledger` | — |
| 28 | Stock aur kaam | Site Cost | `site-cost` | — |
| 29 | Stock aur kaam | Work Programme | `work-programme` | — |
| 30 | Books aur hisaab | Dues & Advance Book | `dues-advance-book` | — |
| 31 | Books aur hisaab | Bank Book | `bank-book` | — |
| 32 | Books aur hisaab | Cash Day Book | `cash-day-book` | — |
| 33 | Books aur hisaab | Individual Ledger | `ledger` | — |
| 34 | Books aur hisaab | Universal Report | `universal-report` | — |
| 35 | Books aur hisaab | Checking | `None` | — |

5.2: `naye` = Home ka khaana "Naye reports" (25, upar Important = app ki 2nd story; `15-CHANGES-5.2.md`). Important: `full.projects.site-performance`, `quick.company.gross-profit`, `quick.company.net-profit`, `full.financial.profitability`, `loan-interest`, `tax-summary`, `fdbg.fd-maturity`, `inventory.low-stock`; Paisa / Profit: `full.financial.receipts-analysis`, `quick.company.detailed-analysis`, `full.financial.bank-reconciliation`; Site: `full.projects.cost-analysis`, `full.projects.material-consumption-vs-budget`, `quick.sites.cost-split`, `wp.S2-upcoming-need`; Loan, FD/BG, Tax: `lender-statements`, `fdbg.fd-summary`, `fdbg.bg-summary`, `salary-tds-pending`; Party / Supplier: `quick.people.party-summary`, `full.parties.supplier-analysis`, `quick.suppliers.rate-compare`; Stock: `transfer.in-transit`; Salary: `salary.payment-status`, `salary.site-cost-summary`.


| Group | Report | id | Phase | Pipeline | Phone (5.2: pehli 50 + Naye 25, `REPORTS-50.md`) |
|---|---|---|---|---|---|
| Current Status | Current Status | `current-status` | 1 | bani hai | pehli 50 (#1) |
| Current Status | Current Status · entries behind a tab | `current-status.entries` | 1 | bani hai | level |
| Current Status | Current Status · FD / BG (sirf jaankari) | `current-status.fdbg` | 1 | bani hai | level |
| Total Party Dues | Total Party Dues | `total-party-dues` | 1 | bani hai | pehli 50 (#3) |
| Total Party Dues | Total Party Dues · one Individual type | `total-party-dues.type` | 1 | bani hai | level |
| Total Party Dues | Total Party Dues · one Individual | `total-party-dues.party` | 1 | bani hai | level |
| Company Insights | Company Insights | `company-insights` | 2 | bani hai | pehli 50 (#2) |
| Company Insights | Company Insights · card detail | `company-insights.kpi` | 2 | bani hai | level |
| Company Insights | Company Insights · card popup (27 cards) | `company-insights.drill` | 2 | bani hai | level |
| Company Insights | Concurrent Supplier Report | `company-insights.suppliers` | 2 | bani hai | level |
| Company Insights | Concurrent Party (Except Suppliers) | `company-insights.parties` | 2 | bani hai | level |
| Company Insights | Concurrent Site Report | `company-insights.site-suppliers` | 2 | bani hai | level |
| Company Insights | Concurrent Party Report (Site-wise) | `company-insights.site-parties` | 2 | bani hai | level |
| Company Insights | Loan Aggregate Report | `company-insights.loans` | 2 | bani hai | level |
| Company Insights | Aggregate All Expense | `company-insights.expenses` | 2 | bani hai | level |
| Universal Report | Universal Report (paanchon books) | `universal-report` | 2 | bani hai | pehli 50 (#27) |
| Books | Dues & Advance Book | `dues-advance-book` | 2 | bani hai | pehli 50 (#23) |
| Books | Dues & Advance Book · one Individual type | `dues-advance-book.type` | 2 | bani hai | level |
| Books | Dues & Advance Book · one Individual | `dues-advance-book.party` | 2 | bani hai | level |
| Books | Bank Book | `bank-book` | 2 | bani hai | pehli 50 (#24) |
| Books | Loan & Interest | `loan-interest` | 2 | bani hai | Naye reports (#55, Important) |
| Books | Site Cost | `site-cost` | 2 | bani hai | pehli 50 (#21) |
| Books | Cash Day Book | `cash-day-book` | 2 | bani hai | pehli 50 (#25) |
| Books | Cash Day Book · one site | `cash-day-book.site` | 2 | bani hai | level |
| Books | Audit (CA) | `audit-book` | 2 | bani hai | pehli 50 (#33) |
| Books | Audit (CA) · one section | `audit-book.section` | 2 | bani hai | level |
| Books | CA Master Book | `audit-book.master` | 2 | bani hai | level |
| Individual ledgers | Individual ledger (har type) | `ledger` | 2 | bani hai | pehli 50 (#26) |
| Individual ledgers | Lender Statements (monthly) | `lender-statements` | 2 | bani hai | Naye reports (#66) |
| Individual ledgers | Lender Statement · one loan | `lender-statements.loan` | 2 | bani hai | level |
| P2 reports | P2 Deal Summary | `p2.deal-summary` | 2 | bani hai | pehli 50 (#39) |
| P2 reports | P2 Pending (Outstanding) | `p2.pending` | 2 | bani hai | pehli 50 (#40) |
| P2 reports | P2 Receipts Register | `p2.receipts` | 2 | bani hai | pehli 50 (#18) |
| P2 reports | P2 Commission Cost | `p2.commission-cost` | 2 | bani hai | pehli 50 (#42) |
| P2 reports | P2 Party Statement | `p2.party-statement` | 2 | bani hai | pehli 50 (#41) |
| PC reports | PC Register | `pc.register` | 2 | bani hai | pehli 50 (#17) |
| PC reports | Site-wise PC | `pc.site-wise` | 2 | bani hai | Aur kaam ki reports (#85) |
| PC reports | Officer-wise PC | `pc.officer-wise` | 2 | bani hai | दिखाओ: `pc.site-wise` |
| PC reports | PC Summary | `pc.summary` | 2 | bani hai | दिखाओ: `pc.site-wise` |
| PC reports | PC · one site / officer | `pc.group` | 2 | bani hai | level |
| Subcontract | Subcontract Report | `subcontract.report` | 2 | bani hai | pehli 50 (#45) |
| Subcontract | Subcontract Report · one subcontractor | `subcontract.contractor` | 2 | bani hai | level |
| Subcontract | Subcontract cards | `subcontract.cards` | 2 | bani hai | दिखाओ: `subcontract.report` |
| Work Programme | Real Stock Status | `real-stock-status` | 2 | bani hai | pehli 50 (#19) |
| Work Programme | Work Programme | `work-programme` | 2 | bani hai | pehli 50 (#22) |
| Government money | TDS Register | `tds-register` | 2 | bani hai | pehli 50 (#16) |
| Government money | Salary TDS — Govt ko dena baaki | `salary-tds-pending` | 2 | bani hai | Naye reports (#69) |
| Government money | Tax Summary (GST + TDS) | `tax-summary` | 2 | bani hai | Naye reports (#56, Important) |
| Employee tracking | Employee Tracking · Roz ki report | `employee-tracking` | 2 | bani hai | baad me |
| Employee tracking | Employee Tracking · one employee (Roz ki report) | `employee-tracking.person` | 2 | bani hai | baad me |
| Employee tracking | Employee Tracking · Sab employees | `employee-tracking.team` | 2 | bani hai | baad me |
| Employee tracking | Employee Tracking · one employee's days | `employee-tracking.days` | 2 | bani hai | baad me |
| Employee tracking | Employee Tracking · one day | `employee-tracking.day` | 2 | bani hai | baad me |
| Employee tracking | Employee Tracking · checking decisions of a day | `employee-tracking.checks` | 2 | bani hai | baad me |
| Employee tracking | Employee Tracking · edits and photos of a day | `employee-tracking.activity` | 2 | bani hai | baad me |
| Employee tracking | Employee Tracking · Monday report | `employee-tracking.weekly` | 2 | bani hai | baad me |
| Employee tracking | Employee Tracking · Mera samay | `employee-tracking.me` | 2 | bani hai | baad me |
| Employee tracking | Employee Tracking · Mahine ka score | `employee-tracking.score` | 2 | bani hai | baad me |
| Global history | Global history | `global-history` | 2 | bani hai | baad me |
| Checking dashboard | Checking dashboard (sirf dekhna) | `checking` | 2 | bani hai | pehli 50 (#28) |
| Registers | Bills Register | `register.bills` | 2 | bani hai | pehli 50 (#4) |
| Registers | Payments Register | `register.payments` | 2 | bani hai | pehli 50 (#5) |
| Registers | Supplier Challan Register | `register.challans` | 2 | bani hai | pehli 50 (#9) |
| Registers | Govt Receipts (RA) Register | `register.govt-receipts` | 2 | bani hai | pehli 50 (#6) |
| Registers | Other Income Register | `register.other-income` | 2 | bani hai | pehli 50 (#8) |
| Registers | Daily Kharch Register | `register.daily-kharch` | 2 | bani hai | pehli 50 (#7) |
| Registers | Site Transfer Register | `register.site-transfers` | 2 | bani hai | pehli 50 (#10) |
| Registers | Salary Register | `register.salary` | 2 | bani hai | pehli 50 (#11) |
| Registers | Labour Register | `register.labour` | 2 | bani hai | pehli 50 (#12) |
| Registers | Fee Register | `register.fee` | 2 | bani hai | pehli 50 (#15) |
| Registers | Kiraya Register | `register.kiraya` | 2 | bani hai | pehli 50 (#13) |
| Registers | Trip Register | `register.trip` | 2 | bani hai | pehli 50 (#14) |
| Registers | Stock Ledger | `stock-ledger` | 2 | bani hai | pehli 50 (#20) |
| Registers | Other Expenses (Total Expense) | `register.other-expenses` | 2 | bani hai | Aur kaam ki reports (#79) |
| Registers | Roznamcha Register | `register.roznamcha` | 2 | bani hai | Aur kaam ki reports (#77) |
| Registers | Salary Payments Register | `register.salary-payments` | 2 | bani hai | दिखाओ: `salary.payment-status` |
| Registers | P2 Deals Register | `register.p2-deals` | 2 | bani hai | Aur kaam ki reports (#80) |
| Registers | Loans Register | `register.loans` | 2 | bani hai | दिखाओ: `loan-interest` |
| Registers | FD & BG Register | `register.fd-bg` | 2 | bani hai | Aur kaam ki reports (#81) |
| Registers | Inventory Transactions Register | `register.inventory-transactions` | 2 | bani hai | Aur kaam ki reports (#97) |
| Expense Reports | Total Expense Summary | `expense.summary` | 2 | bani hai | pehli 50 (#48) |
| Expense Reports | Site-wise Comparison | `expense.by-site` | 2 | bani hai | दिखाओ: `expense.summary` |
| Expense Reports | Category Breakdown | `expense.by-category` | 2 | bani hai | दिखाओ: `expense.summary` |
| Expense Reports | Monthly Trend | `expense.monthly-trend` | 2 | bani hai | दिखाओ: `expense.summary` |
| Expense Reports | Cash vs Accrual Split | `expense.cash-vs-accrual` | 2 | bani hai | दिखाओ: `expense.summary` |
| Expense Reports | Top Expenses | `expense.top-expenses` | 2 | bani hai | दिखाओ: `expense.summary` |
| Expense Reports | Party-wise Expense | `expense.by-party` | 2 | bani hai | दिखाओ: `expense.summary` |
| Expense Reports | Verification Status | `expense.checking-status` | 2 | bani hai | दिखाओ: `expense.summary` |
| Expense Reports | Daily Report | `expense.daily` | 2 | bani hai | दिखाओ: `expense.summary` |
| Inventory Reports | Stock Valuation | `inventory.valuation` | 2 | bani hai | दिखाओ: `real-stock-status` |
| Inventory Reports | Stock Movement | `inventory.movement` | 2 | bani hai | Aur kaam ki reports (#98) |
| Inventory Reports | Low Stock Alert | `inventory.low-stock` | 2 | bani hai | Naye reports (#58, Important) |
| Inventory Reports | Item-wise Summary | `inventory.by-item` | 2 | bani hai | baad me |
| Inventory Reports | Site-wise Distribution | `inventory.by-site` | 2 | bani hai | Aur kaam ki reports (#99) |
| Inventory Reports | Rate History | `inventory.rate-history` | 2 | bani hai | Aur kaam ki reports (#100) |
| Inventory Reports | Supplier Purchase | `inventory.supplier-purchase` | 2 | bani hai | baad me |
| Inventory Reports | Consumption Analysis | `inventory.consumption` | 2 | bani hai | Aur kaam ki reports (#101) |
| Inventory Reports | Dead Stock | `inventory.dead-stock` | 2 | bani hai | Aur kaam ki reports (#102) |
| Inventory Reports | Transfer Summary | `inventory.transfers` | 2 | bani hai | baad me |
| Site to Site Reports | Transfer Summary | `transfer.summary` | 2 | bani hai | baad me |
| Site to Site Reports | In Transit | `transfer.in-transit` | 2 | bani hai | Naye reports (#73) |
| Site to Site Reports | By Source Site | `transfer.by-source` | 2 | bani hai | baad me |
| Site to Site Reports | By Destination Site | `transfer.by-destination` | 2 | bani hai | baad me |
| Site to Site Reports | Item-wise Transfers | `transfer.by-item` | 2 | bani hai | baad me |
| Site to Site Reports | Transfer Register | `transfer.register` | 2 | bani hai | baad me |
| Site to Site Reports | Value Impact | `transfer.value-impact` | 2 | bani hai | baad me |
| Site to Site Reports | Warehouse Movement | `transfer.warehouse-movement` | 2 | bani hai | baad me |
| Site to Site Reports | Delayed Receipts | `transfer.delayed-receipts` | 2 | bani hai | Aur kaam ki reports (#103) |
| Site to Site Reports | Exceptions | `transfer.exceptions` | 2 | bani hai | baad me |
| FD & BG Reports | FD Summary | `fdbg.fd-summary` | 2 | bani hai | Naye reports (#67) |
| FD & BG Reports | FD Maturity Calendar | `fdbg.fd-maturity` | 2 | bani hai | Naye reports (#57, Important) |
| FD & BG Reports | FD Ledger (In/Out) | `fdbg.fd-ledger` | 2 | bani hai | दिखाओ: `fdbg.fd-summary` |
| FD & BG Reports | BG Summary | `fdbg.bg-summary` | 2 | bani hai | Naye reports (#68) |
| FD & BG Reports | BG Charges Register | `fdbg.bg-charges` | 2 | bani hai | दिखाओ: `fdbg.bg-summary` |
| FD & BG Reports | FD Linked to BG | `fdbg.fd-bg-linked` | 2 | bani hai | दिखाओ: `fdbg.fd-summary` |
| Roznamcha Reports | Wallet Balances | `roznamcha.wallet-balances` | 2 | bani hai | pehli 50 (#43) |
| Roznamcha Reports | Transfers Summary | `roznamcha.transfers-summary` | 2 | bani hai | दिखाओ: `roznamcha.wallet-balances` |
| Roznamcha Reports | Site Cash Spent | `roznamcha.site-expenses` | 2 | bani hai | pehli 50 (#44) |
| Roznamcha Reports | Staff Cash Spent | `roznamcha.staff-expenses` | 2 | bani hai | दिखाओ: `roznamcha.site-expenses` |
| Roznamcha Reports | Pending Unchecked | `roznamcha.pending-expenses` | 2 | bani hai | दिखाओ: `roznamcha.site-expenses` |
| Full Reports | Financial Summary Dashboard | `full.financial.summary` | 2 | bani hai | baad me |
| Full Reports | Bills Analysis | `full.financial.bills-analysis` | 2 | bani hai | pehli 50 (#37) |
| Full Reports | Payments Analysis | `full.financial.payments-analysis` | 2 | bani hai | pehli 50 (#36) |
| Full Reports | Govt Receipts Analysis | `full.financial.receipts-analysis` | 2 | bani hai | Naye reports (#59) |
| Full Reports | Expenses Analysis | `full.financial.expenses-analysis` | 2 | bani hai | baad me |
| Full Reports | Cash Flow Statement | `full.financial.cash-flow` | 2 | bani hai | दिखाओ: `quick.company.cashflow` |
| Full Reports | Profitability Analysis | `full.financial.profitability` | 2 | bani hai | Naye reports (#54, Important) |
| Full Reports | Tax Summary | `full.financial.tax-summary` | 2 | bani hai | baad me |
| Full Reports | Bank Reconciliation | `full.financial.bank-reconciliation` | 2 | bani hai | Naye reports (#61) |
| Full Reports | Outstanding Payables | `full.financial.outstanding-payables` | 2 | bani hai | baad me |
| Full Reports | Outstanding Receivables | `full.financial.outstanding-receivables` | 2 | bani hai | baad me |
| Full Reports | Stock Summary | `full.inventory.stock-summary` | 2 | bani hai | baad me |
| Full Reports | Stock Movement | `full.inventory.movement-summary` | 2 | bani hai | दिखाओ: `inventory.movement` |
| Full Reports | GRN Register | `full.inventory.grn-register` | 2 | bani hai | baad me |
| Full Reports | Consumption Analysis | `full.inventory.consumption-analysis` | 2 | bani hai | दिखाओ: `inventory.consumption` |
| Full Reports | Transfer Register | `full.inventory.transfer-register` | 2 | bani hai | baad me |
| Full Reports | Reorder Analysis | `full.inventory.reorder-analysis` | 2 | bani hai | baad me |
| Full Reports | ABC Analysis | `full.inventory.abc-analysis` | 2 | bani hai | baad me |
| Full Reports | Dead Stock | `full.inventory.dead-stock` | 2 | bani hai | दिखाओ: `inventory.dead-stock` |
| Full Reports | Rate Variance | `full.inventory.rate-variance` | 2 | bani hai | baad me |
| Full Reports | Supplier-wise Purchase | `full.inventory.supplier-wise-purchase` | 2 | bani hai | baad me |
| Full Reports | Site-wise Stock | `full.inventory.site-wise-stock` | 2 | bani hai | baad me |
| Full Reports | Expiry Tracking | `full.inventory.expiry-tracking` | 2 | bani hai | baad me |
| Full Reports | Project Overview | `full.projects.overview` | 2 | bani hai | दिखाओ: `full.projects.site-performance` |
| Full Reports | Site Performance | `full.projects.site-performance` | 2 | bani hai | Naye reports (#51, Important) |
| Full Reports | Cost Analysis | `full.projects.cost-analysis` | 2 | bani hai | Naye reports (#62) |
| Full Reports | Progress Tracking | `full.projects.progress-tracking` | 2 | bani hai | Aur kaam ki reports (#104) |
| Full Reports | Resource Utilization | `full.projects.resource-utilization` | 2 | bani hai | baad me |
| Full Reports | Material vs Budget | `full.projects.material-consumption-vs-budget` | 2 | bani hai | Naye reports (#63) |
| Full Reports | Labour Analysis | `full.projects.labour-analysis` | 2 | bani hai | baad me |
| Full Reports | Equipment Utilization | `full.projects.equipment-utilization` | 2 | bani hai | baad me |
| Full Reports | Subcontractor Performance | `full.projects.subcontractor-performance` | 2 | bani hai | baad me |
| Full Reports | Daily Progress | `full.projects.daily-progress` | 2 | bani hai | Aur kaam ki reports (#105) |
| Full Reports | Weekly Summary | `full.projects.weekly-summary` | 2 | bani hai | baad me |
| Full Reports | Monthly Review | `full.projects.monthly-review` | 2 | bani hai | baad me |
| Full Reports | Supplier Analysis | `full.parties.supplier-analysis` | 2 | bani hai | Naye reports (#71) |
| Full Reports | Party Ledger | `full.parties.ledger.party` | 2 | bani hai | baad me |
| Full Reports | Subcontractor Analysis | `full.parties.subcontractor-analysis` | 2 | bani hai | Aur kaam ki reports (#95) |
| Full Reports | Labour Contractor Analysis | `full.parties.labour-contractor-analysis` | 2 | bani hai | Aur kaam ki reports (#96) |
| Full Reports | Outstanding Summary | `full.parties.outstanding-summary` | 2 | bani hai | baad me |
| Full Reports | Payment History | `full.parties.payment-history` | 2 | bani hai | दिखाओ: `full.financial.payments-analysis` |
| Full Reports | Credit Analysis | `full.parties.credit-analysis` | 2 | bani hai | Aur kaam ki reports (#94) |
| Full Reports | New Parties | `full.parties.new-parties` | 2 | bani hai | baad me |
| Full Reports | Inactive Parties | `full.parties.inactive-parties` | 2 | bani hai | baad me |
| Full Reports | Rate Comparison | `full.parties.rate-comparison` | 2 | bani hai | Aur kaam ki reports (#92) |
| Full Reports | Compliance Status | `full.parties.compliance-status` | 2 | bani hai | baad me |
| Full Reports | Transaction Summary | `full.parties.transaction-summary` | 2 | bani hai | baad me |
| Full Reports | Challan Register | `full.operations.challan-register` | 2 | bani hai | baad me |
| Full Reports | Checking Status | `full.operations.checking-status` | 2 | bani hai | Aur kaam ki reports (#88) |
| Full Reports | Approval Workflow | `full.operations.approval-workflow` | 2 | bani hai | pehli 50 (#49) |
| Full Reports | Audit Trail | `full.operations.audit-trail` | 2 | bani hai | दिखाओ: `audit-trail` |
| Full Reports | User Activity | `full.operations.user-activity` | 2 | bani hai | Aur kaam ki reports (#90) |
| Full Reports | Data Quality | `full.operations.data-quality` | 2 | bani hai | baad me |
| Full Reports | Document Aging | `full.operations.document-aging` | 2 | bani hai | दिखाओ: `full.operations.approval-workflow` |
| Full Reports | Exception Report | `full.operations.exception-report` | 2 | bani hai | दिखाओ: `full.operations.approval-workflow` |
| Full Reports | Compliance Checklist | `full.operations.compliance-checklist` | 2 | bani hai | baad me |
| Full Reports | KPI Dashboard | `full.operations.kpi-dashboard` | 2 | bani hai | दिखाओ: `owner-alerts` |
| Full Reports | Challan-Bill Mismatch | `full.operations.mismatch-report` | 2 | bani hai | दिखाओ: `register.challans` |
| Full Reports | Operations Summary | `full.operations.summary-dashboard` | 2 | bani hai | baad me |
| Salary Reports | Salary Register | `salary.salary-register` | 2 | bani hai | baad me |
| Salary Reports | Site-wise Salary Cost | `salary.site-cost-summary` | 2 | bani hai | Naye reports (#75) |
| Salary Reports | Staff Salary Ledger | `salary.staff-ledger-summary` | 2 | bani hai | Aur kaam ki reports (#82) |
| Salary Reports | Payment Status | `salary.payment-status` | 2 | bani hai | Naye reports (#74) |
| Salary Reports | Components Breakdown | `salary.components-breakdown` | 2 | bani hai | baad me |
| Salary Reports | Designation Summary | `salary.designation-summary` | 2 | bani hai | baad me |
| Salary Reports | Total Report | `salary.total-report` | 2 | bani hai | baad me |
| Salary Reports | Site-wise CTC | `salary.ctc-site-wise` | 2 | bani hai | Aur kaam ki reports (#84) |
| Salary Reports | Month-wise CTC | `salary.ctc-month-wise` | 2 | bani hai | दिखाओ: `salary.ctc-site-wise` |
| Salary Reports | Period-wise CTC | `salary.ctc-period-wise` | 2 | bani hai | दिखाओ: `salary.ctc-site-wise` |
| Quick Reports | Supplier Due Summary | `quick.suppliers.due-summary` | 2 | bani hai | pehli 50 (#38) |
| Quick Reports | Supplier Transactions | `quick.suppliers.transactions` | 2 | bani hai | दिखाओ: `quick.suppliers.due-summary` |
| Quick Reports | Supplier Item Spend | `quick.suppliers.item-spend` | 2 | bani hai | Aur kaam ki reports (#91) |
| Quick Reports | Supplier Rate Compare | `quick.suppliers.rate-compare` | 2 | bani hai | Naye reports (#72) |
| Quick Reports | Supplier Unchecked List | `quick.suppliers.unchecked` | 2 | bani hai | दिखाओ: `quick.suppliers.due-summary` |
| Quick Reports | Site Money Snapshot | `quick.sites.money-snapshot` | 2 | bani hai | pehli 50 (#30) |
| Quick Reports | Site Cost Split | `quick.sites.cost-split` | 2 | bani hai | Naye reports (#64) |
| Quick Reports | Site Material Summary | `quick.sites.material-summary` | 2 | bani hai | Aur kaam ki reports (#87) |
| Quick Reports | Site Due Snapshot | `quick.sites.due-snapshot` | 2 | bani hai | pehli 50 (#31) |
| Quick Reports | Site Unchecked Control | `quick.sites.unchecked-control` | 2 | bani hai | Aur kaam ki reports (#86) |
| Quick Reports | Party Summary | `quick.people.party-summary` | 2 | bani hai | Naye reports (#70) |
| Quick Reports | Party Transactions | `quick.people.transactions` | 2 | bani hai | Aur kaam ki reports (#76) |
| Quick Reports | Staff Salary & Advance | `quick.people.staff-advance` | 2 | bani hai | Aur kaam ki reports (#83) |
| Quick Reports | Labour / Subcontract Summary | `quick.people.labour-subcontract` | 2 | bani hai | दिखाओ: `subcontract.report` |
| Quick Reports | Lender & Interest | `quick.people.lender-interest` | 2 | bani hai | baad me |
| Quick Reports | Company Money Summary | `quick.company.money-summary` | 2 | bani hai | pehli 50 (#29) |
| Quick Reports | Simple Gross Profit | `quick.company.gross-profit` | 2 | bani hai | Naye reports (#52, Important) |
| Quick Reports | Simple Net Profit | `quick.company.net-profit` | 2 | bani hai | Naye reports (#53, Important) |
| Quick Reports | Where Money Went | `quick.company.where-money-went` | 2 | bani hai | pehli 50 (#47) |
| Quick Reports | Cashflow Simple | `quick.company.cashflow` | 2 | bani hai | pehli 50 (#46) |
| Quick Reports | Detailed Company Analysis | `quick.company.detailed-analysis` | 2 | bani hai | Naye reports (#60) |
| Quick Reports | Payment Summary | `quick.payments.summary` | 2 | bani hai | दिखाओ: `full.financial.payments-analysis` |
| Quick Reports | Payments by Bank | `quick.payments.by-bank` | 2 | bani hai | दिखाओ: `full.financial.payments-analysis` |
| Quick Reports | Payments by Party Type | `quick.payments.by-party-type` | 2 | bani hai | दिखाओ: `full.financial.payments-analysis` |
| Quick Reports | Due vs Paid | `quick.payments.due-vs-paid` | 2 | bani hai | दिखाओ: `full.financial.payments-analysis` |
| Quick Reports | Recent Payments | `quick.payments.recent` | 2 | bani hai | दिखाओ: `full.financial.payments-analysis` |
| WP Reports | Stock vs Planned Requirement | `wp.S1-stock-vs-planned` | 2 | bani hai | baad me |
| WP Reports | Next 30/60/90 Day Need vs Stock | `wp.S2-upcoming-need` | 2 | bani hai | Naye reports (#65) |
| WP Reports | Stage-wise Material Availability Risk | `wp.S3-availability-risk` | 2 | bani hai | baad me |
| WP Reports | Stock Movement vs Plan Variance (Monthly) | `wp.S4-movement-variance` | 2 | bani hai | baad me |
| WP Reports | Excess / Dead Stock vs Plan | `wp.S5-excess-stock` | 2 | bani hai | baad me |
| WP Reports | Planned% vs Achieved% (Stage-Month) | `wp.T1-planned-vs-achieved` | 2 | bani hai | baad me |
| WP Reports | Slippage & Critical Stages | `wp.T2-slippage` | 2 | bani hai | baad me |
| WP Reports | Stage-wise Target vs Executed | `wp.M1-target-vs-executed` | 2 | bani hai | baad me |
| WP Reports | Material-wise Consumption by Stage (Pivot) | `wp.M2-material-by-stage` | 2 | bani hai | baad me |
| WP Reports | Monthly Consumption Trend vs Target | `wp.M3-monthly-trend` | 2 | bani hai | baad me |
| WP Reports | Stage-wise Stock Summary | `wp.R1-stage-stock-summary` | 2 | bani hai | baad me |
| WP Reports | Stage-wise Material Inflow | `wp.R2-stage-material-inflow` | 2 | bani hai | baad me |
| WP Reports | Stage-wise Consumption vs WP Target | `wp.R3-stage-consumption-vs-target` | 2 | bani hai | baad me |
| Outstanding, alerts & rates | Outstanding Payables | `outstanding.payables` | 2 | bani hai | pehli 50 (#32) |
| Outstanding, alerts & rates | Outstanding Receivables | `outstanding.receivables` | 2 | bani hai | दिखाओ: `outstanding.payables` |
| Outstanding, alerts & rates | Category Kharch Report | `category-kharch` | 2 | bani hai | Aur kaam ki reports (#78) |
| Outstanding, alerts & rates | Owner Alerts | `owner-alerts` | 2 | bani hai | pehli 50 (#50) |
| Outstanding, alerts & rates | Audit Trail | `audit-trail` | 2 | bani hai | Aur kaam ki reports (#89) |
| Outstanding, alerts & rates | Rate Intelligence | `market-rates` | 2 | bani hai | Aur kaam ki reports (#93) |
| Outstanding, alerts & rates | Wallet ledger | `wallet-ledger` | 2 | bani hai | pehli 50 (#34) |
| Outstanding, alerts & rates | Staff ledger | `staff-ledger` | 2 | bani hai | pehli 50 (#35) |
| Outstanding, alerts & rates | Material Rates | `insights.material-rates` | 2 | bani hai | baad me |
| Outstanding, alerts & rates | Low Stock Alert | `insights.low-stock` | 2 | bani hai | baad me |
| Outstanding, alerts & rates | Stock Table | `insights.stock-table` | 2 | bani hai | baad me |
| Outstanding, alerts & rates | Reports Hub | `reports-hub` | 2 | bani hai | baad me |

## Current Status

### Current Status

`current-status` · group: Current Status · Phase 1 · phone: pehli 50 (#1)

1. **Naam:** Current Status
2. **Pata:** website par: /company-report. Pipeline: `GET /api/owner-app/v1/reports/current-status`. Website ka apna address (jahan se number aata hai): `/api/dashboard/company-report/current_status_v1`, `/api/fd-bg/card-blocks`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Company aur har site ka poora haal ek card me: kitna bill, kitna kharcha, kitna aaya, aur ant me Status (income − expense).
5. **Iraada:** Roz subah ek nazar me dekhna ki company aur har site fayde me hai ya ghaate me, aur paisa kis tab me ja raha hai.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Site Filter | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = All Sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ka 1 April. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |

7. **Kya samajhna hai:** Status = Recognised Govt Revenue + Other Income + Site transfer income − Total Expense. Total Expense = Bill Value + Total expense excl suppl + Site transfer kharcha. 'Supplier payment', 'Advance to Supplier' aur 'FD / BG' sirf jaankari hain, kisi jod me nahi. Har site card ka jod Company card se milta hai, sirf site transfer ko chhod kar (dikhayi gayi sites ke beech ka transfer company card par cancel hota hai). 'Recognised Income' = Recognised Govt Revenue + Income from Source (yeh jod website ki screen khud lagati hai; pipeline wahi jod deta hai).
8. **Global lists aur levels:** levels: Company → Site → Tab (entries) → Entry.
   - `sites` (Site Filter): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 9/9 check OK; Test company D, wallet + PC (Owner): 9/9 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Website ka address 200 na de to saaf line aati hai. 'Report check' me: company card ka Status = Active + Inactive segment; har site ke Bill Value / Gross Received ka jod = company card. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Current Status · entries behind a tab

`current-status.entries` · group: Current Status · Phase 1 · phone: level · level of `current-status`

1. **Naam:** Current Status · entries behind a tab
2. **Pata:** website par: /company-report (tab par click). Pipeline: `GET /api/owner-app/v1/reports/current-status.entries`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/company/partb-drilldown`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Card ke kisi ek tab (jaise Bill Value, Other cost) ke peeche ki har entry, uske formula aur total ke saath.
5. **Iraada:** Number par shak ho to turant dekhna ki woh kin entries se bana hai.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `field` | Tab | diye gaye me se ek | `bill_value`, `advance_to_supplier`, `non_supplier_cost`, `other_cost`, `pc_cost`, `total_cost`, `transfer_kharcha`, `total_expense`, `transfer_income`, `gross_received`, `income_from_source`, `cheque_received`, `retention_money`, `retention_outstanding`, `jama_outstanding`, `p2_receivables`, `bg_amount`, `interest_accrued`, `supplier_payment`, `transfer_net` | app khud bhejta hai (tap se) |  |
   | `site` | Site | ek chunna hai | global list `sites` | app khud bhejta hai (tap se) |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | app khud bhejta hai (tap se) | Khaali = is financial year ka 1 April. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | app khud bhejta hai (tap se) | Khaali = aaj. |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |
   | `q` | Search in rows | likha hua | — | owner chunta hai | The website's own search box for this table. |

7. **Kya samajhna hai:** Upar likha Total hi us tab ka number hai. Table ke rows us Total ko banate hain. 'Sirf jaankari' wale tab kisi jod me nahi jaate.
8. **Global lists aur levels:** levels: Entry.
   - Is report me chunne wali koi list nahi.
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 9/9 check OK; Test company D, wallet + PC (Owner): 9/9 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Galat tab ka naam aaye to saaf error. 'Report check' me: Total = card ka wahi tab. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Current Status · FD / BG (sirf jaankari)

`current-status.fdbg` · group: Current Status · Phase 1 · phone: level · level of `current-status`

1. **Naam:** Current Status · FD / BG (sirf jaankari)
2. **Pata:** website par: /company-report (FD / BG block par click). Pipeline: `GET /api/owner-app/v1/reports/current-status.fdbg`. Website ka apna address (jahan se number aata hai): `/api/fd-bg/card-blocks`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Card par dikhne wali chalu FD aur BG ki list, aaj ki sthiti me: rakam, roki / khuli, maturity / expiry, din baaki.
5. **Iraada:** Dekhna ki kaun si FD / BG jaldi poori ya khatm ho rahi hai.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `site` | Site | ek chunna hai | global list `sites` | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Yeh sirf jaankari hai: kisi total, Status ya profit me nahi judti. 'Jod' line card ke block ke number se milti hai.
8. **Global lists aur levels:** levels: FD / BG.
   - Is report me chunne wali koi list nahi.
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 9/9 check OK; Test company D, wallet + PC (Owner): 9/9 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** FD & BG dekhne ka haq na ho to yeh block app me dikhta hi nahi (website jaisa). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## Total Party Dues

### Total Party Dues

`total-party-dues` · group: Total Party Dues · Phase 1 · phone: pehli 50 (#3)

1. **Naam:** Total Party Dues
2. **Pata:** website par: Company Insights → card 'Total Dues (All Party Types)'. Pipeline: `GET /api/owner-app/v1/reports/total-party-dues`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/company/total-party-dues`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har party ka apna ledger, shuru se aaj tak: kis ko kitna dena baaki hai (Dues) aur kis ke paas hamara kitna advance pada hai (Advance).
5. **Iraada:** Roz dekhna ki bazaar me kul kitna dena hai, kis type me sabse zyada, aur lender ka principal aur interest kitna baaki hai.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `party_types` | Types | kai chun sakte hain | global list `party-types` | owner chunta hai | Koi type na chuno = All Party Types. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = All Sites. |
   | `q` | Search party | likha hua | — | owner chunta hai | Party ke naam me dhoondhta hai; total bhi usi ke hisaab se aata hai (website jaisa). |

7. **Kya samajhna hai:** Dues aur Advance do alag number hain, kabhi aapas me ghataye nahi jaate. Status = Paid − (Bill − TDS): minus = DUE, plus = ADVANCE. TDS (to Govt) party ko dena nahi hota, Govt ko jaata hai. Lender ka Due = Loan principal due + Loan interest due (+ Other). Yeh card hamesha 'shuru se aaj tak' hai; tareekh ka filter is par nahi lagta (website jaisa). Card = types ka jod = Individuals ka jod = Dues & Advance Book.
8. **Global lists aur levels:** levels: Company (card) → Individual type → Individual → Site.
   - `party_types` (Types): global list `party-types` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 8/8 check OK; Test company D, wallet + PC (Owner): 9/9 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Kisi party ka ledger na padha ja sake to uska naam 'Not counted' line me aata hai. 'Report check' me: card = types ka jod = Individuals ka jod. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Total Party Dues · one Individual type

`total-party-dues.type` · group: Total Party Dues · Phase 1 · phone: level · level of `total-party-dues`

1. **Naam:** Total Party Dues · one Individual type
2. **Pata:** website par: Company Insights → card 'Total Dues (All Party Types)'. Pipeline: `GET /api/owner-app/v1/reports/total-party-dues.type`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/company/total-party-dues`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek party type (jaise Supplier, Lender, Staff) ke saare Individuals: Bill, TDS (to Govt), Paid, Status aur Remark.
5. **Iraada:** Dekhna ki us type me kaun-kaun DUE me hai aur kaun ADVANCE me.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `type` | Party Type | ek chunna hai | global list `party-types` | app khud bhejta hai (tap se) |  |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = All Sites. |
   | `q` | Search party | likha hua | — | owner chunta hai | Party ke naam me dhoondhta hai; total bhi usi ke hisaab se aata hai (website jaisa). |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Har line us party ke apne ledger ka jod hai. Type ka Dues = sirf DUE walon ka jod; Advance = sirf ADVANCE walon ka jod. Lender me principal / interest alag.
8. **Global lists aur levels:** levels: Individual type → Individual.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 8/8 check OK; Test company D, wallet + PC (Owner): 9/9 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Type me koi na ho to 'No data found'. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Total Party Dues · one Individual

`total-party-dues.party` · group: Total Party Dues · Phase 1 · phone: level · level of `total-party-dues.type`

1. **Naam:** Total Party Dues · one Individual
2. **Pata:** website par: Company Insights → card 'Total Dues (All Party Types)'. Pipeline: `GET /api/owner-app/v1/reports/total-party-dues.party`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/company/total-party-dues`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek Individual ka poora haal: uski har site par Bill, TDS, Paid, Status; aur ledger ke bill side aur paid side ke tukde.
5. **Iraada:** Kisi ek party se baat karne se pehle uska poora hisaab ek jagah dekhna.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `type` | Party Type | ek chunna hai | global list `party-types` | app khud bhejta hai (tap se) |  |
   | `party` | Party | ek chunna hai | global list `parties` | app khud bhejta hai (tap se) |  |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = All Sites. |

7. **Kya samajhna hai:** Status = Paid − (Bill − TDS). Lender ke liye Due = Principal + Interest + Other. Site ke lines ka jod = upar ka total.
8. **Global lists aur levels:** levels: Individual → Site.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Party in filters me na mile to saaf line: 'this party is not in the list for these filters'. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## Company Insights

### Company Insights

`company-insights` · group: Company Insights · Phase 2 · phone: pehli 50 (#2)

1. **Naam:** Company Insights
2. **Pata:** website par: Home → Company Insights (/dashboard → Insights). Pipeline: `GET /api/owner-app/v1/reports/company-insights`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/company/detailed-analysis`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Company ke saare KPI card ek jagah, 3 tab me: Financials, Status, Ad-Hoc. Har card ek number hai; card par tap se uska popup khulta hai.
5. **Iraada:** Poori company ka revenue, kharcha, profit, dues, finance ek nazar me; aur kisi bhi number ke peeche jaana.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = page ka apna period (server tay karta hai: is financial year ka 1 April se aaj). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | From ke saath hi bharein: dono ya koi nahi. |

7. **Kya samajhna hai:** Har card ka number us period ka hai jo upar likha hai (khaali = is financial year ka 1 April se aaj). 'Dues' aur 'Total Dues' wale card hamesha shuru se aaj tak hain. Card ka formula us ke popup me likha hai. Bills + Suppliers + Parties + Expense wale card website par 'Current Reports' me saath dikhte hain.
8. **Global lists aur levels:** levels: Company (cards) → Card popup → Group (site / party) → Entry.
   - Is report me chunne wali koi list nahi.
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 9/9 check OK; Test company D, wallet + PC (Owner): 9/9 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Site-limited user ko yeh report suchi me nahi aati (website bhi mana karti hai: 'Company detailed analysis needs company-wide access'). Website ka address 200 na de to saaf line. 'Report check' me pipeline ka number = website ka number. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Company Insights · card detail

`company-insights.kpi` · group: Company Insights · Phase 2 · phone: level · level of `company-insights`

1. **Naam:** Company Insights · card detail
2. **Pata:** website par: Company Insights → card par click (jis card ka alag popup nahi). Pipeline: `GET /api/owner-app/v1/reports/company-insights.kpi`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/company/detailed-analysis`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek card ka matlab, formula, data source, formula ke tukde aur site-wise breakdown.
5. **Iraada:** Samajhna ki card ka number kaise bana aur kis site se kitna aaya.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `no` | Card number | number | — | app khud bhejta hai (tap se) |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | app khud bhejta hai (tap se) | Khaali = page ka apna period (server tay karta hai: is financial year ka 1 April se aaj). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | app khud bhejta hai (tap se) | From ke saath hi bharein: dono ya koi nahi. |

7. **Kya samajhna hai:** 'Share' har site ka hissa hai (popup ki apni patti). Extra sections me '=' wali line us hisse ka jod hai.
8. **Global lists aur levels:** levels: Card → Site.
   - Is report me chunne wali koi list nahi.
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 9/9 check OK; Test company D, wallet + PC (Owner): 9/9 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Card us period me na ho to saaf line. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Company Insights · card popup (27 cards)

`company-insights.drill` · group: Company Insights · Phase 2 · phone: level · level of `company-insights`

1. **Naam:** Company Insights · card popup (27 cards)
2. **Pata:** website par: Company Insights → card par click. Pipeline: `GET /api/owner-app/v1/reports/company-insights.drill`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/kpi-drilldown`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Card ke peeche ka popup: upar total, phir groups (site / party / staff / item ke hisaab se), aur group kholne par us ki entries.
5. **Iraada:** Card ke number ko site, party aur entry tak todna.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `type` | Card kind | diye gaye me se ek | `revenue_gross`, `revenue_retention`, `revenue_net`, `revenue_gst`, `revenue_tds`, `revenue_other_ded`, `cost_dk`, `cost_wallet`, `cost_salary`, `cost_p2`, `cost_other`, `cost_total_expense`, `profit_gross`, `profit_gross_pct`, `profit_net`, `profit_net_pct`, `payment_by_type`, `payment_all`, `dues_by_type`, `finance_fd`, `finance_bg`, `finance_interest`, `analysis_bill_pct`, `income_total`, `income_by_source`, `material_rates`, `salary_all` | app khud bhejta hai (tap se) |  |
   | `party_type` | Party type of the card | likha hua | — | app khud bhejta hai (tap se) |  |
   | `source_key` | Income source of the card | likha hua | — | app khud bhejta hai (tap se) |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = page ka apna period (server tay karta hai: is financial year ka 1 April se aaj). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | From ke saath hi bharein: dono ya koi nahi. |
   | `sites` | Sites | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Popup ki apni site list (jawab ke 'choices' me aati hai). |
   | `q` | Search | likha hua | — | owner chunta hai | Popup ka apna search box. |
   | `group` | Opened line | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar ke tiles popup ke apne total hain (search se nahi badalte). Har group ka subtotal us ki line me hai. 27 tarah ke card isi ek pate se khulte hain: Revenue (6), Cost (6), Profit (4), Payments (2), Dues by type, Salary, Finance (FD, BG, Interest), Analysis, Income (2), Material rates.
8. **Global lists aur levels:** levels: Popup totals → Group (site / party / item) → Entry.
   - `sites` (Sites): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 9/9 check OK; Test company D, wallet + PC (Owner): 9/9 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Galat card kind par saaf error. Loan ka schedule bahut lamba ho to website khud 409 deti hai: wahi line aati hai. Website ka address 200 na de to saaf line. 'Report check' me pipeline ka number = website ka number. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Concurrent Supplier Report

`company-insights.suppliers` · group: Company Insights · Phase 2 · phone: level · level of `company-insights`

1. **Naam:** Concurrent Supplier Report
2. **Pata:** website par: Company Insights → 'Concurrent Supplier Report' / 'Total Supplier Bills' card. Pipeline: `GET /api/owner-app/v1/reports/company-insights.suppliers`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/company/supplier-aggregate`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har supplier ka period ka hisaab: Bill Value, Paid, Period Status, aur ant tak ka Balance; supplier kholne par site-wise.
5. **Iraada:** Dekhna ki kis supplier ka kitna maal aaya, kitna diya, aur ant me kis par kitna baaki / advance hai.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = page ka apna period (server tay karta hai: is financial year ka 1 April se aaj). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | From ke saath hi bharein: dono ya koi nahi. |
   | `suppliers` | Suppliers | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Report ke apne suppliers (jawab ke 'choices' me). |
   | `sites` | Sites | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Report ki apni sites (jawab ke 'choices' me). |
   | `q` | Search | likha hua | — | owner chunta hai | Popup ka apna search box. |
   | `open` | Opened line | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Period Status = Paid − Bill (sirf is period ka). Balance till end = pehle ka balance + Period Status = party ledger ka closing. Grand Total dikhaye gaye suppliers ka jod hai (website ki screen khud jodti hai; pipeline wahi jod deta hai).
8. **Global lists aur levels:** levels: Company (grand total) → Supplier → Site.
   - `suppliers` (Suppliers): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
   - `sites` (Sites): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 9/9 check OK; Test company D, wallet + PC (Owner): 9/9 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Jis party ka ledger na ban sake uska naam 'not included in totals' line me. Website ka address 200 na de to saaf line. 'Report check' me pipeline ka number = website ka number. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Concurrent Party (Except Suppliers)

`company-insights.parties` · group: Company Insights · Phase 2 · phone: level · level of `company-insights`

1. **Naam:** Concurrent Party (Except Suppliers)
2. **Pata:** website par: Company Insights → 'Concurrent Party (Except Suppliers)' card. Pipeline: `GET /api/owner-app/v1/reports/company-insights.parties`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/company/party-individual-aggregate`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Supplier ke alawa har party (staff, lender, contractor ...) ka period ka hisaab, type ke hisaab se.
5. **Iraada:** Dekhna ki staff, lender, contractor me kis ka kitna bana, kitna diya gaya aur kitna baaki hai.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = page ka apna period (server tay karta hai: is financial year ka 1 April se aaj). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | From ke saath hi bharein: dono ya koi nahi. |
   | `party_types` | Party Types | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Report ke apne types (supplier ko chhod kar). |
   | `individuals` | Individuals | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Chune hue types ke Individuals. |
   | `sites` | Sites | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Report ki apni sites. |
   | `q` | Search | likha hua | — | owner chunta hai | Popup ka apna search box. |
   | `open` | Opened line | likha hua | — | app khud bhejta hai (tap se) |  |
   | `types_out` | Types left out | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | app khud bhejta hai (tap se) | Yeh party types report me nahi aate (client portal: lender / bank / government); total dikhayi gayi parties ka jod. |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Lender: loan principal + interest vs repayments. Staff: salary earned vs salary paid + advance. Type ka total us ke Individuals ka jod; Grand Total types ka jod (website ki screen khud jodti hai).
8. **Global lists aur levels:** levels: Company (grand total) → Individual type → Individual → Site.
   - `party_types` (Party Types): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
   - `individuals` (Individuals): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
   - `sites` (Sites): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 9/9 check OK; Test company D, wallet + PC (Owner): 9/9 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Ledger error wale Individual ke naam ke saath 'Ledger error' likha aata hai. Website ka address 200 na de to saaf line. 'Report check' me pipeline ka number = website ka number. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Concurrent Site Report

`company-insights.site-suppliers` · group: Company Insights · Phase 2 · phone: level · level of `company-insights`

1. **Naam:** Concurrent Site Report
2. **Pata:** website par: Company Insights → 'Concurrent Site Report (Site-wise)' card. Pipeline: `GET /api/owner-app/v1/reports/company-insights.site-suppliers`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/company/concurrent-suppliers`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har site par kaam kar rahe suppliers ka hisaab: site ka total aur us ke andar har supplier.
5. **Iraada:** Site ke hisaab se dekhna ki kis supplier par kitna baaki hai.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = page ka apna period (server tay karta hai: is financial year ka 1 April se aaj). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | From ke saath hi bharein: dono ya koi nahi. |
   | `suppliers` | Suppliers | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Report ke apne suppliers. |
   | `sites` | Sites | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Report ki apni sites. |
   | `q` | Search | likha hua | — | owner chunta hai | Popup ka apna search box. |
   | `open` | Opened line | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Site ka total us site ke suppliers ka jod; Grand Total sites ka jod (website ki screen khud jodti hai). Transfer bill isme nahi.
8. **Global lists aur levels:** levels: Company (grand total) → Site → Supplier.
   - `suppliers` (Suppliers): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
   - `sites` (Sites): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 9/9 check OK; Test company D, wallet + PC (Owner): 9/9 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Website ka address 200 na de to saaf line. 'Report check' me pipeline ka number = website ka number. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Concurrent Party Report (Site-wise)

`company-insights.site-parties` · group: Company Insights · Phase 2 · phone: level · level of `company-insights`

1. **Naam:** Concurrent Party Report (Site-wise)
2. **Pata:** website par: Company Insights → 'Concurrent Party Report (Site-wise)' card. Pipeline: `GET /api/owner-app/v1/reports/company-insights.site-parties`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/company/concurrent-parties`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har party (har type) ka period ka hisaab, aur us ke andar site-wise.
5. **Iraada:** Ek hi list me saari parties: kis par kitna baaki, kis ke paas advance.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = page ka apna period (server tay karta hai: is financial year ka 1 April se aaj). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | From ke saath hi bharein: dono ya koi nahi. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Site filter server lagata hai. |
   | `q` | Search | likha hua | — | owner chunta hai | Popup ka apna search box. |
   | `open` | Opened line | likha hua | — | app khud bhejta hai (tap se) |  |
   | `types_out` | Types left out | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | app khud bhejta hai (tap se) | Yeh party types report me nahi aate (client portal: lender / bank / government); total dikhayi gayi parties ka jod. |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Grand Total server ka apna number hai; search karne par dikhayi gayi parties ka jod (website jaisa).
8. **Global lists aur levels:** levels: Company (grand total) → Individual → Site.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 9/9 check OK; Test company D, wallet + PC (Owner): 9/9 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Website ka address 200 na de to saaf line. 'Report check' me pipeline ka number = website ka number. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Loan Aggregate Report

`company-insights.loans` · group: Company Insights · Phase 2 · phone: level · level of `company-insights`

1. **Naam:** Loan Aggregate Report
2. **Pata:** website par: Company Insights → 'Loan Aggregate Report' / 'Active Loans' card. Pipeline: `GET /api/owner-app/v1/reports/company-insights.loans`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/company/detailed-analysis`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har chalu loan ki aaj ki sthiti: principal, outstanding, interest bana / dena baaki / diya, agli due date.
5. **Iraada:** Dekhna ki kul kitna loan baaki hai aur kis loan ka interest dena hai.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `no` | Card number | number | — | app khud bhejta hai (tap se) |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | app khud bhejta hai (tap se) | Khaali = page ka apna period (server tay karta hai: is financial year ka 1 April se aaj). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | app khud bhejta hai (tap se) | From ke saath hi bharein: dono ya koi nahi. |
   | `q` | Search loan or lender | likha hua | — | owner chunta hai |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Yeh aaj ki sthiti hai, period ki nahi. Upar ke 3 tile popup ke apne jod hain. List wahi hai jo tap kiye gaye card ke saath aati hai.
8. **Global lists aur levels:** levels: Company (totals) → Loan.
   - Is report me chunne wali koi list nahi.
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 9/9 check OK; Test company D, wallet + PC (Owner): 9/9 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Website ka address 200 na de to saaf line. 'Report check' me pipeline ka number = website ka number. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Aggregate All Expense

`company-insights.expenses` · group: Company Insights · Phase 2 · phone: level · level of `company-insights`

1. **Naam:** Aggregate All Expense
2. **Pata:** website par: Company Insights → 'Aggregate All Expense Report' card. Pipeline: `GET /api/owner-app/v1/reports/company-insights.expenses`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/company/detailed-analysis`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Period ka har kharche ka head (Bills, payments, P2, interest, Daily Kharch, wallet, salary, Govt) jo jud kar Total Expense banta hai.
5. **Iraada:** Dekhna ki paisa kis head me kitna gaya, aur total ka milaan.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `no` | Card number | number | — | app khud bhejta hai (tap se) |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = page ka apna period (server tay karta hai: is financial year ka 1 April se aaj). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | From ke saath hi bharein: dono ya koi nahi. |

7. **Kya samajhna hai:** 1 = 2 se 9 ka jod. 'Reconciliation Check' me MATCHES TOTAL aana chahiye. Special Expense alag hai, total me nahi. Supplier Payments sirf jaankari.
8. **Global lists aur levels:** levels: Company (heads).
   - Is report me chunne wali koi list nahi.
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 9/9 check OK; Test company D, wallet + PC (Owner): 9/9 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Period ka data na aaye to saaf line. Website ka address 200 na de to saaf line. 'Report check' me pipeline ka number = website ka number. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## Universal Report

### Universal Report (paanchon books)

`universal-report` · group: Universal Report · Phase 2 · phone: pehli 50 (#27)

1. **Naam:** Universal Report (paanchon books)
2. **Pata:** website par: /universal-report. Pipeline: `GET /api/owner-app/v1/reports/universal-report` (pehla panna) aur book ke liye `/api/owner-app/v1/universal/...` (dekho `01-PIPELINE.md`). Website ka apna address (jahan se number aata hai): `/api/universal-report/options`, `/api/universal-report/estimate`, `/api/universal-report/jobs`, `/api/universal-report/jobs/{id}`, `/api/universal-report/jobs/{id}/outline`, `/api/universal-report/jobs/{id}/sections/{key}`, `/api/universal-report/jobs/{id}/sections/{key}/page`, `/api/universal-report/jobs/{id}/files/{pdf|xlsx}`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek hi book me poori company: 14 chapters, 5 tarah ki book (Whole-company, Finance, Site, Stock, Party). Website ka apna book-maker; pipeline use bina chhue paas karta hai.
5. **Iraada:** Mahine ya kisi bhi period ki poori report ek jagah padhna aur PDF / Excel bhejna.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `site_ids` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai |  |
   | `party_types` | Individual types | kai chun sakte hain | global list `party-types` | owner chunta hai |  |
   | `party_ids` | Individuals | kai chun sakte hain | global list `parties` | owner chunta hai |  |
   | `category_ids` | Item categories | kai chun sakte hain | global list `item-categories` | owner chunta hai |  |
   | `item_ids` | Items | kai chun sakte hain | global list `items` | owner chunta hai |  |
   | `positions` | Due / Advance / Settled | kai chun sakte hain | `DUE`, `ADVANCE`, `SETTLED` | owner chunta hai |  |
   | `due_above` | Due above (₹) | number | — | owner chunta hai |  |
   | `unpaid_days` | Not paid for N days | number | — | owner chunta hai |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `include_idle` | Include sites with no activity | haan / nahi (1 / 0) | — | owner chunta hai |  |
   | `compare` | Comparison | diye gaye me se ek | `none`, `month`, `quarter`, `year`, `custom` | owner chunta hai |  |
   | `compare_from` | Comparison From | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `compare_to` | Comparison To | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `unit` | Amount unit | diye gaye me se ek | `exact` | owner chunta hai |  |
   | `sections` | Chapters | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Book ke chapters (`/universal/options` ke `books[].sections` / `chapters[].key`). Khaali = saare 14. |
   | `order` | Chapter order | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Chapters ka apna kram. Khaali = company ka usual order. |
   | `card_site_ids` | Site cards (Current Status) | kai chun sakte hain | global list `sites` | owner chunta hai | Current Status chapter me kin sites ke card chhapen. Khaali = har site. |

7. **Kya samajhna hai:** Yeh report `/reports/...` se nahi, `/universal/...` darwaze se chalti hai (`door: universal`): pehle book banti hai (POST), phir `status: done` hone par outline, chapter aur page padhe jaate hain. Filters query me nahi, book ke `state` (JSON body) me jaate hain; `empty_state` se shuru karo. Har chapter / page pehle se pipeline ke block shabdon me hai. Website par bane saved views `views[].state` ke saath aate hain: wahi state bhej kar book banao. App se view save / delete nahi hota. Ek user ki 3 books rakhi jaati hain; chauthi banane par sabse purani hat jaati hai (website par bani book bhi). Ek company me ek samay par 2 books ban sakti hain.
8. **Global lists aur levels:** levels: Book → Chapter → Page (site / party / item / head / card).
   - `site_ids` (Sites): global list `sites` — website par poori: **haan — saari sites ek saath**; pipeline me poori: **haan** (50-50, search ke saath).
   - `party_types` (Individual types): global list `party-types` — website par poori: **haan — saare types, ginti ke saath**; pipeline me poori: **haan** (50-50, search ke saath).
   - `party_ids` (Individuals): global list `parties` — website par poori: **haan — saare individuals ek saath**; pipeline me poori: **haan** (50-50, search ke saath).
   - `category_ids` (Item categories): global list `item-categories` — website par poori: **haan — saari categories**; pipeline me poori: **haan** (50-50, search ke saath).
   - `item_ids` (Items): global list `items` — website par poori: **haan — saare items**; pipeline me poori: **haan** (50-50, search ke saath).
   - `sections` (Chapters): report ki apni list — website par: **haan — saare 14 chapters**; pipeline me: **wahi naam** (`applied.choices`).
   - `order` (Chapter order): report ki apni list — website par: **haan — saare 14 chapters**; pipeline me: **wahi naam** (`applied.choices`).
   - `card_site_ids` (Site cards (Current Status)): global list `sites` — website par poori: **haan — saari sites ek saath**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 5/5 check OK; Test company B (Owner): 5/5 check OK; Test company C, badi (Owner): 5/5 check OK; Test company D, wallet + PC (Owner): 5/5 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Book taiyaar nahi: 409 'The book is not ready yet'. Book hat chuki: 404 'This book is no longer kept. Prepare it again.' Do books pehle se ban rahi hain: 429. Galat filter: 400 website ke apne shabdon me. `job.status = failed` ho to `job.error` dikhao. Report check: books, chapters, saved views aur monthly books ki ginti = website. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## Books

### Dues & Advance Book

`dues-advance-book` · group: Books · Phase 2 · phone: pehli 50 (#23)

1. **Naam:** Dues & Advance Book
2. **Pata:** website par: /dues-advance-book. Pipeline: `GET /api/owner-app/v1/reports/dues-advance-book`. Website ka apna address (jahan se number aata hai): `/api/dues-advance-book`, `/api/dues-advance-book/options`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har individual ka hisaab, site-wise: kis ko dena hai (DUES), kis ke paas hamara advance hai (ADVANCE), kis ka hisaab barabar (SETTLED).
5. **Iraada:** Ek click me dekhna ki kisko dena hai aur kisse lena hai; bill ya payment ki list nahi, sirf yeh ki hisaab kahan khada hai.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `party_types` | Individual type | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Book ki apni list (sirf woh types jinme individuals hain); koi na chuno = sab types. |
   | `parties` | Individual | kai chun sakte hain | global list `parties` | owner chunta hai | Koi na chuno = sab individuals. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = sab sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `show` | Dikhana | diye gaye me se ek | `all`, `dues`, `advance` | owner chunta hai |  |
   | `hide_settled` | Settled chhupao | haan / nahi (1 / 0) | — | owner chunta hai |  |
   | `sort` | Kram | diye gaye me se ek | `amount`, `name` | owner chunta hai |  |

7. **Kya samajhna hai:** Dues aur Advance do alag number hain, kabhi netted nahi. Tareekh chuno to 'Pehle ka baaki' ka column aata hai (us tareekh se pehle ka hisaab). Baaki = us individual ki ledger ka balance. Saar = types ka jod = individuals ka jod. Shuru se aaj tak ka Kul Dues = Total Party Dues card.
8. **Global lists aur levels:** levels: Company (Saar) → Individual type → Individual → Site.
   - `party_types` (Individual type): report ki apni list — website par: **haan — is company ke saare types, ginti ke saath**; pipeline me: **wahi naam** (`applied.choices`).
   - `parties` (Individual): global list `parties` — website par poori: **haan — saare individuals ek saath (search ke saath)**; pipeline me poori: **haan** (50-50, search ke saath).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 7/7 check OK; Test company B (Owner): 7/7 check OK; Test company C, badi (Owner): 7/7 check OK; Test company D, wallet + PC (Owner): 7/7 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Jis individual ki ledger na padhi ja sake uska naam upar ki line me aata hai aur woh book me nahi hota. Report check: Saar = types ka jod = individuals ka jod = website. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Dues & Advance Book · one Individual type

`dues-advance-book.type` · group: Books · Phase 2 · phone: level · level of `dues-advance-book`

1. **Naam:** Dues & Advance Book · one Individual type
2. **Pata:** website par: /dues-advance-book. Pipeline: `GET /api/owner-app/v1/reports/dues-advance-book.type`. Website ka apna address (jahan se number aata hai): `/api/dues-advance-book`, `/api/dues-advance-book/options`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek type ka chapter: us type ke har individual ki line (Bill bana, Payment hua, Baaki, Status) aur type ka jod.
5. **Iraada:** Ek type me kaun DUES me hai aur kaun ADVANCE me.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `type` | Individual type | ek chunna hai | report ki apni list (jawab ke `applied.choices` me) | app khud bhejta hai (tap se) |  |
   | `parties` | Individual | kai chun sakte hain | global list `parties` | owner chunta hai | Koi na chuno = sab individuals. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = sab sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `show` | Dikhana | diye gaye me se ek | `all`, `dues`, `advance` | owner chunta hai |  |
   | `hide_settled` | Settled chhupao | haan / nahi (1 / 0) | — | owner chunta hai |  |
   | `sort` | Kram | diye gaye me se ek | `amount`, `name` | owner chunta hai |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Type ka Dues = sirf DUES walon ka jod; Advance = sirf ADVANCE walon ka jod.
8. **Global lists aur levels:** levels: Individual type → Individual.
   - `parties` (Individual): global list `parties` — website par poori: **haan — saare individuals ek saath (search ke saath)**; pipeline me poori: **haan** (50-50, search ke saath).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 7/7 check OK; Test company B (Owner): 7/7 check OK; Test company C, badi (Owner): 7/7 check OK; Test company D, wallet + PC (Owner): 7/7 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Type me koi na ho to 'In filters me koi individual nahi mila.' Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Dues & Advance Book · one Individual

`dues-advance-book.party` · group: Books · Phase 2 · phone: level · level of `dues-advance-book.type`

1. **Naam:** Dues & Advance Book · one Individual
2. **Pata:** website par: /dues-advance-book. Pipeline: `GET /api/owner-app/v1/reports/dues-advance-book.party`. Website ka apna address (jahan se number aata hai): `/api/dues-advance-book`, `/api/dues-advance-book/options`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek individual ki line aur uski har site ki line.
5. **Iraada:** Ek party ka hisaab site-wise; site par tap se us site ki ledger.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `party` | Individual | ek chunna hai | global list `parties` | app khud bhejta hai (tap se) |  |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = sab sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |

7. **Kya samajhna hai:** Sites ka jod = individual ki line. Site ki line se ledger usi tareekh aur usi site par khulti hai (jis user ko Ledgers ka haq hai).
8. **Global lists aur levels:** levels: Individual → Site → Ledger.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Individual in filters me na mile to saaf line. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Bank Book

`bank-book` · group: Books · Phase 2 · phone: pehli 50 (#24)

1. **Naam:** Bank Book
2. **Pata:** website par: /reports/bank-book. Pipeline: `GET /api/owner-app/v1/reports/bank-book`. Website ka apna address (jahan se number aata hai): `/api/source-reports/bank-book`, `/api/source-reports/bank-book/options`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek bank account ki kitaab: opening, har aana (Money in), har jaana (Money out), chalta balance, closing; bank-wise aur entry-type-wise jod.
5. **Iraada:** Bank ka balance aur us tak pahunchne wali har entry dekhna.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `bank` | Bank account | ek chunna hai | global list `bank-book-banks` | owner chunta hai | Zaroori. Website ki apni list: 25 naam, naam ke pehle akshar se search. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is saal ki 1 January (website jaisa). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Opening + Money in − Money out = Closing. Minus wali line = reversal / refund. Cash ki entries is book me nahi hain. Site-limited user ko sirf apni sites ki entries dikhti hain; tab 'Closing balance' ki jagah 'Net (your sites)' likha aata hai (bank ka balance nahi).
8. **Global lists aur levels:** levels: Bank account → Entry.
   - `bank` (Bank account): global list `bank-book-banks` — website par poori: **nahi — ek baar me 25 naam; baaki naam ke pehle akshar likhne par (F5)**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 7/7 check OK; Test company B (Owner): 7/7 check OK; Test company C, badi (Owner): 7/7 check OK; Test company D, wallet + PC (Owner): 7/7 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Bank na chuna ho to 'Select bank account'. Report check: opening + in − out = closing; tiles = website. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Loan & Interest

`loan-interest` · group: Books · Phase 2 · phone: Naye reports (#55, Important)

1. **Naam:** Loan & Interest
2. **Pata:** website par: /reports/loan-interest. Pipeline: `GET /api/owner-app/v1/reports/loan-interest`. Website ka apna address (jahan se number aata hai): `/api/source-reports/loan-interest`, `/api/source-reports/loan-interest/options`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/loan-interest/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har loan ka opening aur closing principal, is period me bana byaaj (cost), diya gaya byaaj (cash), prepaid, accrued unpaid aur abhi due.
5. **Iraada:** Loan ka byaaj kitna bana aur kitna diya gaya.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `loan` | Loan | ek chunna hai | global list `loan-interest-loans` | owner chunta hai | Khaali = saare loans, 25-25 karke. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is saal ki 1 January (website jaisa). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `after` | Next page | likha hua | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar ke tiles sirf is panne (25 loans) ka jod hain — website par bhi aisa hi ('totals on this page only'). Agla panna: table ke `page.after` ko `after` me bhejo. 'Legacy loans not included' = purane loans jo is report me nahi ginte.
8. **Global lists aur levels:** levels: Loans (25 per page).
   - `loan` (Loan): global list `loan-interest-loans` — website par poori: **nahi — ek baar me 25 naam; baaki naam ke pehle akshar likhne par (F5)**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 6/6 check OK; Test company B (Owner): 6/6 check OK; Test company C, badi (Owner): 6/6 check OK; Test company D, wallet + PC (Owner): 6/6 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Purana (legacy) loan chunne par website saaf mana karti hai; wahi line dikhti hai. Report check: tiles = website; panne ke har loan ka jod = tile. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Site Cost

`site-cost` · group: Books · Phase 2 · phone: pehli 50 (#21)

1. **Naam:** Site Cost
2. **Pata:** website par: /reports/site-cost. Pipeline: `GET /api/owner-app/v1/reports/site-cost`. Website ka apna address (jahan se number aata hai): `/api/source-reports/site-cost`, `/api/source-reports/site-cost/options`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek site ki kharid ka kharcha (bahar ke bills), closing stock ki keemat, fuel allocation aur net fuel litre.
5. **Iraada:** Site par maal ka kharcha aur bacha stock.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `site` | Site | ek chunna hai | global list `site-cost-sites` | owner chunta hai | Zaroori. Website ki apni list: 25 naam, naam ke pehle akshar se search. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is saal ki 1 January (website jaisa). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |

7. **Kya samajhna hai:** Fuel allocation pehle se purchase cost me shaamil hai; dobara nahi judta.
8. **Global lists aur levels:** levels: Site.
   - `site` (Site): global list `site-cost-sites` — website par poori: **nahi — ek baar me 25 naam; baaki naam ke pehle akshar likhne par (F5)**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 4/4 check OK; Test company B (Owner): 4/4 check OK; Test company C, badi (Owner): 4/4 check OK; Test company D, wallet + PC (Owner): 4/4 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Site na chuni ho to 'Select site'. Report check: chaaron tiles = website. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Cash Day Book

`cash-day-book` · group: Books · Phase 2 · phone: pehli 50 (#25)

1. **Naam:** Cash Day Book
2. **Pata:** website par: /reports/cash-day-book. Pipeline: `GET /api/owner-app/v1/reports/cash-day-book`. Website ka apna address (jahan se number aata hai): `/api/reports/cash-day-book`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Din bhar ka saara cash: kis wallet se, kisko, kis kaam ke liye — site-wise. Wallet se wallet transfer alag (kharch nahi). Wallet ka opening aur closing.
5. **Iraada:** Roz ke cash par nazar.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. 'All Time' ke liye 0001-01-01 bhejo (website jaisa). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = sab sites. |

7. **Kya samajhna hai:** Net cash = Cash aaya − Cash gaya. Transfers kisi total me kharch nahi. Opening / Closing (wallets) me disabled wallets nahi judte. Site filter sirf entries par lagta hai; wallet ka balance poore wallet ka hota hai.
8. **Global lists aur levels:** levels: Company → Site → Entry.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 6/6 check OK; Test company B (Owner): 6/6 check OK; Test company C, badi (Owner): 6/6 check OK; Test company D, wallet + PC (Owner): 6/6 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Entries na hon to 'Is samay mein koi cash entry nahi hai.' Report check: sites ka jod = upar ke tiles = website. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Cash Day Book · one site

`cash-day-book.site` · group: Books · Phase 2 · phone: level · level of `cash-day-book`

1. **Naam:** Cash Day Book · one site
2. **Pata:** website par: /reports/cash-day-book. Pipeline: `GET /api/owner-app/v1/reports/cash-day-book.site`. Website ka apna address (jahan se number aata hai): `/api/reports/cash-day-book`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek site ki cash entries: Date, Wallet / Bank, Kya, Kisko / Kisse, Kis kaam ke liye, Aaya, Gaya, Ref.
5. **Iraada:** Us site ka har cash len-den.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `segment` | Site | likha hua | — | app khud bhejta hai (tap se) |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = sab sites. |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |
   | `q` | Search in rows | likha hua | — | owner chunta hai | The website's own search box for this table. |

7. **Kya samajhna hai:** Aaya − Gaya = Net.
8. **Global lists aur levels:** levels: Site → Entry.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 6/6 check OK; Test company B (Owner): 6/6 check OK; Test company C, badi (Owner): 6/6 check OK; Test company D, wallet + PC (Owner): 6/6 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Entries na hon to saaf line. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Audit (CA)

`audit-book` · group: Books · Phase 2 · phone: pehli 50 (#33)

1. **Naam:** Audit (CA)
2. **Pata:** website par: /audit-book. Pipeline: `GET /api/owner-app/v1/reports/audit-book`. Website ka apna address (jahan se number aata hai): `/api/audit-book`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Sirf wahi jo sarkar ko dikhaya jaata hai: GST wale bills, bank se diya paisa, aaya paisa — section-wise; aur Bank Book se milaan.
5. **Iraada:** CA ko dene se pehle khud dekhna ki Audit me kya hai aur kya chhoota (Left out — sirf Owner / Super Admin).
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ki 1 April ('Is saal'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = sab sites. |

7. **Kya samajhna hai:** 'Bank Book check' batata hai ki Audit ka bank ka jod Bank Book se milta hai ya nahi. 'Left out' ki list sirf Owner aur Super Admin ko dikhti hai. Tally export aur 'Share with CA' kaam ke button hain, report nahi — app me nahi hain.
8. **Global lists aur levels:** levels: Company → Section → Entry.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 5/5 check OK; Test company B (Owner): 3/3 check OK; Test company C, badi (Owner): 5/5 check OK; Test company D, wallet + PC (Owner): 5/5 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Haq na ho to 403. Report check: tiles = website; sections ke jod = section ke andar ka jod. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Audit (CA) · one section

`audit-book.section` · group: Books · Phase 2 · phone: level · level of `audit-book`

1. **Naam:** Audit (CA) · one section
2. **Pata:** website par: /audit-book. Pipeline: `GET /api/owner-app/v1/reports/audit-book.section`. Website ka apna address (jahan se number aata hai): `/api/audit-book/sections/{key}`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek section ki entries, website ke apne columns ke saath.
5. **Iraada:** Us section ki har entry dekhna.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `section` | Section | likha hua | — | app khud bhejta hai (tap se) |  |
   | `part` | In Audit / Left out | diye gaye me se ek | `in`, `out` | app khud bhejta hai (tap se) |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ki 1 April ('Is saal'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = sab sites. |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |
   | `q` | Search in rows | likha hua | — | owner chunta hai | The website's own search box for this table. |

7. **Kya samajhna hai:** Total = entries ka jod.
8. **Global lists aur levels:** levels: Section → Entry.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 5/5 check OK; Test company B (Owner): 3/3 check OK; Test company C, badi (Owner): 5/5 check OK; Test company D, wallet + PC (Owner): 5/5 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** 'Left out' sirf Owner / Super Admin ko; baaki ko 403. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### CA Master Book

`audit-book.master` · group: Books · Phase 2 · phone: level · level of `audit-book`

1. **Naam:** CA Master Book
2. **Pata:** website par: /audit-book. Pipeline: `GET /api/owner-app/v1/reports/audit-book.master`. Website ka apna address (jahan se number aata hai): `/api/ca-book/reports`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** CA ke liye poori kitaab, 10 chapters: Summary, GST Purchase Register, GST with Govt, TDS with Govt, Party-wise payments, Expenses, Salary, Govt receipts, Bank summary, Loans / BG / FD.
5. **Iraada:** CA ko jo kitaab jaati hai wahi phone par padhna.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ki 1 April ('Is saal'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = sab sites. |
   | `chapter` | Chapter | likha hua | — | app khud bhejta hai (tap se) |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Chapter website ke apne block words me aata hai; lambi table 100-100 (`table` + `offset`).
8. **Global lists aur levels:** levels: Book → Chapter.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 5/5 check OK; Test company B (Owner): 3/3 check OK; Test company C, badi (Owner): 5/5 check OK; Test company D, wallet + PC (Owner): 5/5 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Chapter na mile to 404. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## Individual ledgers

### Individual ledger (har type)

`ledger` · group: Individual ledgers · Phase 2 · phone: pehli 50 (#26)

1. **Naam:** Individual ledger (har type)
2. **Pata:** website par: /ledgers. Pipeline: `GET /api/owner-app/v1/reports/ledger`. Website ka apna address (jahan se number aata hai): `/api/ledgers/{party_id}`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek Individual (Supplier, Subcontractor, Labour, Lender, Staff ya koi bhi type) ka poora khaata: opening, har Debit / Credit entry, chalta balance, closing.
5. **Iraada:** Kisi ek party ka poora len-den aur aaj ka baaki dekhna.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `party` | Party | ek chunna hai | global list `parties` | owner chunta hai | Zaroori. Kisi bhi type ka Individual: Supplier, Contractor, Labour, Lender, Staff ya koi bhi. List ko `type` se chhota kar sakte ho (website par 'Party type'). |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = All Sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ki 1 April ('This FY'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `all_time` | All Time | haan / nahi (1 / 0) | — | owner chunta hai | 1 = shuru se; `date_from` nahi lagta. |
   | `newest` | Newest first | haan / nahi (1 / 0) | — | owner chunta hai | Guide 5.0 parity: website ka 'Newest first' — 1 = sabse nayi entry upar. |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Opening Balance + Debits − Credits = Closing Balance (proof ki line me likha aata hai). Plus (Dr) = hum par dena; minus (Cr) = unke paas hamara advance. Staff ke liye Salary payable / Advance outstanding ke card; Lender ke liye Principal outstanding / Interest unpaid / Prepaid interest ke card aur har loan ka milaan. Supplier ke liye Net cash paid / Held retention / Tax payable (Individual TDS; yeh Govt ko jaata hai).
8. **Global lists aur levels:** levels: Individual → Entry (100 per page).
   - `party` (Party): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 6/6 check OK; Test company B (Owner): 6/6 check OK; Test company C, badi (Owner): 6/6 check OK; Test company D, wallet + PC (Owner): 6/6 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Party na chuni ho to 'Select a party'. Adhoora itihaas ho to website ki chetavni ki line. Report check: opening + debit − credit = closing; cards = website. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Lender Statements (monthly)

`lender-statements` · group: Individual ledgers · Phase 2 · phone: Naye reports (#66)

1. **Naam:** Lender Statements (monthly)
2. **Pata:** website par: /loans/statements. Pipeline: `GET /api/owner-app/v1/reports/lender-statements`. Website ka apna address (jahan se number aata hai): `/api/lender-statements/months`, `/api/lender-statements/{month}`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/lender-statements/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har mahine ka lender statement: har loan ka opening owed, mila paisa, lautaya principal, mahine ka byaaj, diya byaaj, closing owed.
5. **Iraada:** Lender ko dene wala mahine ka hisaab; aur yeh ki har loan paise-paise mil raha hai.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `month` | Month | ek chunna hai | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Statement ki apni list (jis mahine se pehla loan hai). Khaali = pichhla poora mahina. |

7. **Kya samajhna hai:** Owed = principal + unpaid interest − prepaid interest credit. Minus = chukaya gaya. 'Ties' = us loan ka hisaab paise tak milta hai. Chalta mahina 'still running' dikhata hai.
8. **Global lists aur levels:** levels: Month → Loan.
   - `month` (Month): report ki apni list — website par: **haan — pehle loan ke mahine se aaj tak, har mahina**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** Test company A (Owner): 4/4 check OK; Test company B (Owner): 4/4 check OK; Test company C, badi (Owner): 4/4 check OK; Test company D, wallet + PC (Owner): 4/4 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Loan na ho to 'No loans yet'. Jo loan certify nahi ho saka uski wajah line me aati hai. Report check: loans ka jod = totals. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Lender Statement · one loan

`lender-statements.loan` · group: Individual ledgers · Phase 2 · phone: level · level of `lender-statements`

1. **Naam:** Lender Statement · one loan
2. **Pata:** website par: /loans/statements. Pipeline: `GET /api/owner-app/v1/reports/lender-statements.loan`. Website ka apna address (jahan se number aata hai): `/api/lender-statements/{month}`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek loan ka mahine ka statement: opening → closing, tareekh-wise paisa, din-wise byaaj ka hisaab.
5. **Iraada:** Byaaj kaise bana, yeh din-din dekhna.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `month` | Month | likha hua | — | app khud bhejta hai (tap se) |  |
   | `loan` | Loan | likha hua | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Interest = Principal × Rate × Days ÷ 365 (ya 360). Opening owed + Received − Principal repaid + Interest − Interest paid = Closing owed.
8. **Global lists aur levels:** levels: Loan.
   - Is report me chunne wali koi list nahi.
9. **Number ka milaan:** Test company A (Owner): 4/4 check OK; Test company B (Owner): 4/4 check OK; Test company C, badi (Owner): 4/4 check OK; Test company D, wallet + PC (Owner): 4/4 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Loan us mahine me na ho to saaf line. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## P2 reports

### P2 Deal Summary

`p2.deal-summary` · group: P2 reports · Phase 2 · phone: pehli 50 (#39)

1. **Naam:** P2 Deal Summary
2. **Pata:** website par: /reports/p2 → P2 Deal Summary. Pipeline: `GET /api/owner-app/v1/reports/p2.deal-summary`. Website ka apna address (jahan se number aata hai): `/api/p2-reports/deal-summary`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har P2 deal: bill, commission, net receivable, kitna mila, kitna baaki.
5. **Iraada:** P2 ke saare deals ek nazar me.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `party` | Supplier / Party | ek chunna hai | global list `parties` | owner chunta hai | Website is filter me sirf Supplier type ke naam dikhati hai: list `parties` ko `type=supplier` ke saath maango. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = shuru se. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar ke tiles poori filter ki hui report ka jod hain (panne ka nahi). '—' / 'Unavailable' = us line ka source adhoora hai; website tab jod ko 'known subtotal' kehti hai. Party chunne par sirf us party ke deals.
8. **Global lists aur levels:** levels: Company → Deal / receipt (100 per page).
   - `party` (Supplier / Party): global list `parties` — website par poori: **nahi — sirf Supplier type ke naam, 80 tak, search ke saath (F8)**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 10/10 check OK; Test company B (Owner): 10/10 check OK; Test company C, badi (Owner): 10/10 check OK; Test company D, wallet + PC (Owner): 10/10 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Kuch na mile to 'No matching activity or positions.' Adhoora source ho to chetavni ki line. Report check: tiles = website; lines ka jod = tile. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### P2 Pending (Outstanding)

`p2.pending` · group: P2 reports · Phase 2 · phone: pehli 50 (#40)

1. **Naam:** P2 Pending (Outstanding)
2. **Pata:** website par: /reports/p2 → P2 Pending (Outstanding). Pipeline: `GET /api/owner-app/v1/reports/p2.pending`. Website ka apna address (jahan se number aata hai): `/api/p2-reports/pending`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Jin deals ka paisa aana baaki hai: baaki rakam, kitne din purana; aur period ka bridge (opening → closing).
5. **Iraada:** Kis se kitna lena baaki hai, sabse purana kaun.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `party` | Supplier / Party | ek chunna hai | global list `parties` | owner chunta hai | Website is filter me sirf Supplier type ke naam dikhati hai: list `parties` ko `type=supplier` ke saath maango. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = shuru se. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar ke tiles poori filter ki hui report ka jod hain (panne ka nahi). '—' / 'Unavailable' = us line ka source adhoora hai; website tab jod ko 'known subtotal' kehti hai. Party chunne par sirf us party ke deals.
8. **Global lists aur levels:** levels: Company → Deal / receipt (100 per page).
   - `party` (Supplier / Party): global list `parties` — website par poori: **nahi — sirf Supplier type ke naam, 80 tak, search ke saath (F8)**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 6/6 check OK; Test company B (Owner): 6/6 check OK; Test company C, badi (Owner): 6/6 check OK; Test company D, wallet + PC (Owner): 6/6 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Kuch na mile to 'No matching activity or positions.' Adhoora source ho to chetavni ki line. Report check: tiles = website; lines ka jod = tile. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### P2 Receipts Register

`p2.receipts` · group: P2 reports · Phase 2 · phone: pehli 50 (#18)

1. **Naam:** P2 Receipts Register
2. **Pata:** website par: /reports/p2 → P2 Receipts Register. Pipeline: `GET /api/owner-app/v1/reports/p2.receipts`. Website ka apna address (jahan se number aata hai): `/api/p2-reports/receipts`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** P2 me aaya har paisa: tareekh, receipt no., party, deal, rakam, mode, bank / cash custody, reference.
5. **Iraada:** P2 ka paisa kab, kaise, kahan aaya.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `party` | Supplier / Party | ek chunna hai | global list `parties` | owner chunta hai | Website is filter me sirf Supplier type ke naam dikhati hai: list `parties` ko `type=supplier` ke saath maango. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = shuru se. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar ke tiles poori filter ki hui report ka jod hain (panne ka nahi). '—' / 'Unavailable' = us line ka source adhoora hai; website tab jod ko 'known subtotal' kehti hai. Party chunne par sirf us party ke deals.
8. **Global lists aur levels:** levels: Company → Deal / receipt (100 per page).
   - `party` (Supplier / Party): global list `parties` — website par poori: **nahi — sirf Supplier type ke naam, 80 tak, search ke saath (F8)**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 8/8 check OK; Test company B (Owner): 8/8 check OK; Test company C, badi (Owner): 8/8 check OK; Test company D, wallet + PC (Owner): 8/8 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Kuch na mile to 'No matching activity or positions.' Adhoora source ho to chetavni ki line. Report check: tiles = website; lines ka jod = tile. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### P2 Commission Cost

`p2.commission-cost` · group: P2 reports · Phase 2 · phone: pehli 50 (#42)

1. **Naam:** P2 Commission Cost
2. **Pata:** website par: /reports/p2 → P2 Commission Cost. Pipeline: `GET /api/owner-app/v1/reports/p2.commission-cost`. Website ka apna address (jahan se number aata hai): `/api/p2-reports/commission-cost`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Commission ka kharcha: period me, is financial year me, aur har deal ki commission entry.
5. **Iraada:** P2 par commission kitna laga.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `party` | Supplier / Party | ek chunna hai | global list `parties` | owner chunta hai | Website is filter me sirf Supplier type ke naam dikhati hai: list `parties` ko `type=supplier` ke saath maango. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = shuru se. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar ke tiles poori filter ki hui report ka jod hain (panne ka nahi). '—' / 'Unavailable' = us line ka source adhoora hai; website tab jod ko 'known subtotal' kehti hai. Party chunne par sirf us party ke deals.
8. **Global lists aur levels:** levels: Company → Deal / receipt (100 per page).
   - `party` (Supplier / Party): global list `parties` — website par poori: **nahi — sirf Supplier type ke naam, 80 tak, search ke saath (F8)**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 4/4 check OK; Test company B (Owner): 4/4 check OK; Test company C, badi (Owner): 4/4 check OK; Test company D, wallet + PC (Owner): 3/3 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Kuch na mile to 'No matching activity or positions.' Adhoora source ho to chetavni ki line. Report check: tiles = website; lines ka jod = tile. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### P2 Party Statement

`p2.party-statement` · group: P2 reports · Phase 2 · phone: pehli 50 (#41)

1. **Naam:** P2 Party Statement
2. **Pata:** website par: /reports/p2 → P2 Party Statement. Pipeline: `GET /api/owner-app/v1/reports/p2.party-statement`. Website ka apna address (jahan se number aata hai): `/api/p2-reports/party-statement`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek party ka P2 statement: opening aur tareekh-wise har movement.
5. **Iraada:** Ek P2 party ka poora hisaab.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `party` | Supplier / Party | ek chunna hai | global list `parties` | owner chunta hai | Website is filter me sirf Supplier type ke naam dikhati hai: list `parties` ko `type=supplier` ke saath maango. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = shuru se. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar ke tiles poori filter ki hui report ka jod hain (panne ka nahi). '—' / 'Unavailable' = us line ka source adhoora hai; website tab jod ko 'known subtotal' kehti hai. Party chunne par sirf us party ke deals.
8. **Global lists aur levels:** levels: Company → Deal / receipt (100 per page).
   - `party` (Supplier / Party): global list `parties` — website par poori: **nahi — sirf Supplier type ke naam, 80 tak, search ke saath (F8)**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 1/1 check OK; Test company B (Owner): 1/1 check OK; Test company C, badi (Owner): 1/1 check OK; Test company D, wallet + PC (Owner): 1/1 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Kuch na mile to 'No matching activity or positions.' Adhoora source ho to chetavni ki line. Report check: tiles = website; lines ka jod = tile. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## PC reports

### PC Register

`pc.register` · group: PC reports · Phase 2 · phone: pehli 50 (#17)

1. **Naam:** PC Register
2. **Pata:** website par: /pc/reports. Pipeline: `GET /api/owner-app/v1/reports/pc.register`. Website ka apna address (jahan se number aata hai): `/api/pc/reports/register`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har PC entry poori detail ke saath: Date, PC No, Site, Officer, Amount, Cash, Given by, Remarks, Checking, Kisne bhari.
5. **Iraada:** PC ki har entry dekhna.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ki 1 April ('Is saal'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = sab sites. |
   | `officer` | Govt officer | ek chunna hai | global list `pc-officers` | owner chunta hai | Khaali = sab officers. |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |
   | `q` | Search in rows | likha hua | — | owner chunta hai | The website's own search box for this table. |

7. **Kya samajhna hai:** PC total = Cash + Cash nahi. Reject hui entry total me nahi judti (alag ginti dikhti hai). PC ka haq website par naam se diya jaata hai; jis user ko nahi mila use yeh reports nahi dikhtin (Current Status me woh sirf PC ka total dekhta hai, taale ke saath).
8. **Global lists aur levels:** levels: Company → Entry.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `officer` (Govt officer): global list `pc-officers` — website par poori: **haan — saare officers (band kiye hue bhi)**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 5/5 check OK; Test company B (Owner): 5/5 check OK; Test company C, badi (Owner): 5/5 check OK; Test company D, wallet + PC (Owner): 5/5 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Entry na ho to 'Is period me koi PC entry nahi.' Report check: PC total = Cash + Cash nahi; register ki lines ka jod = PC total; site-wise ka jod = officer-wise ka jod = PC total. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Site-wise PC

`pc.site-wise` · group: PC reports · Phase 2 · phone: Aur kaam ki reports (#85)

1. **Naam:** Site-wise PC
2. **Pata:** website par: /pc/reports. Pipeline: `GET /api/owner-app/v1/reports/pc.site-wise`. Website ka apna address (jahan se number aata hai): `/api/pc/reports/site-wise`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/pc.site-wise/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Site ke hisaab se PC: har site ka total, cash, cash nahi; phir us site ke officers.
5. **Iraada:** Kis site par kitna PC gaya.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ki 1 April ('Is saal'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = sab sites. |
   | `officer` | Govt officer | ek chunna hai | global list `pc-officers` | owner chunta hai | Khaali = sab officers. |

7. **Kya samajhna hai:** PC total = Cash + Cash nahi. Reject hui entry total me nahi judti (alag ginti dikhti hai). PC ka haq website par naam se diya jaata hai; jis user ko nahi mila use yeh reports nahi dikhtin (Current Status me woh sirf PC ka total dekhta hai, taale ke saath).
8. **Global lists aur levels:** levels: Company → Site → Officer → Entry.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `officer` (Govt officer): global list `pc-officers` — website par poori: **haan — saare officers (band kiye hue bhi)**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 5/5 check OK; Test company B (Owner): 5/5 check OK; Test company C, badi (Owner): 5/5 check OK; Test company D, wallet + PC (Owner): 5/5 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Entry na ho to 'Is period me koi PC entry nahi.' Report check: PC total = Cash + Cash nahi; register ki lines ka jod = PC total; site-wise ka jod = officer-wise ka jod = PC total. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Officer-wise PC

`pc.officer-wise` · group: PC reports · Phase 2 · phone: दिखाओ: `pc.site-wise`

1. **Naam:** Officer-wise PC
2. **Pata:** website par: /pc/reports. Pipeline: `GET /api/owner-app/v1/reports/pc.officer-wise`. Website ka apna address (jahan se number aata hai): `/api/pc/reports/officer-wise`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/pc.officer-wise/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Officer ke hisaab se PC: har officer ka total; phir site-wise bantwara.
5. **Iraada:** Kis officer ko kitna PC gaya.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ki 1 April ('Is saal'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = sab sites. |
   | `officer` | Govt officer | ek chunna hai | global list `pc-officers` | owner chunta hai | Khaali = sab officers. |

7. **Kya samajhna hai:** PC total = Cash + Cash nahi. Reject hui entry total me nahi judti (alag ginti dikhti hai). PC ka haq website par naam se diya jaata hai; jis user ko nahi mila use yeh reports nahi dikhtin (Current Status me woh sirf PC ka total dekhta hai, taale ke saath).
8. **Global lists aur levels:** levels: Company → Officer → Site → Entry.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `officer` (Govt officer): global list `pc-officers` — website par poori: **haan — saare officers (band kiye hue bhi)**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 5/5 check OK; Test company B (Owner): 5/5 check OK; Test company C, badi (Owner): 5/5 check OK; Test company D, wallet + PC (Owner): 5/5 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Entry na ho to 'Is period me koi PC entry nahi.' Report check: PC total = Cash + Cash nahi; register ki lines ka jod = PC total; site-wise ka jod = officer-wise ka jod = PC total. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### PC Summary

`pc.summary` · group: PC reports · Phase 2 · phone: दिखाओ: `pc.site-wise`

1. **Naam:** PC Summary
2. **Pata:** website par: /pc/reports. Pipeline: `GET /api/owner-app/v1/reports/pc.summary`. Website ka apna address (jahan se number aata hai): `/api/pc/reports/summary`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/pc.summary/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Site × mahina ki table, sabse zyada rakam wale officers, Cash vs Cash nahi, Given by, Checked vs Unchecked.
5. **Iraada:** PC ka poora saar ek panne par.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ki 1 April ('Is saal'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = sab sites. |
   | `officer` | Govt officer | ek chunna hai | global list `pc-officers` | owner chunta hai | Khaali = sab officers. |

7. **Kya samajhna hai:** PC total = Cash + Cash nahi. Reject hui entry total me nahi judti (alag ginti dikhti hai). PC ka haq website par naam se diya jaata hai; jis user ko nahi mila use yeh reports nahi dikhtin (Current Status me woh sirf PC ka total dekhta hai, taale ke saath).
8. **Global lists aur levels:** levels: Company.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `officer` (Govt officer): global list `pc-officers` — website par poori: **haan — saare officers (band kiye hue bhi)**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 5/5 check OK; Test company B (Owner): 5/5 check OK; Test company C, badi (Owner): 5/5 check OK; Test company D, wallet + PC (Owner): 5/5 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Entry na ho to 'Is period me koi PC entry nahi.' Report check: PC total = Cash + Cash nahi; register ki lines ka jod = PC total; site-wise ka jod = officer-wise ka jod = PC total. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### PC · one site / officer

`pc.group` · group: PC reports · Phase 2 · phone: level · level of `pc.site-wise`

1. **Naam:** PC · one site / officer
2. **Pata:** website par: /pc/reports. Pipeline: `GET /api/owner-app/v1/reports/pc.group`. Website ka apna address (jahan se number aata hai): `/api/pc/reports/site-wise`, `/api/pc/reports/officer-wise`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek site (ya ek officer) ka PC: andar ke officers (ya sites), phir entries.
5. **Iraada:** Neeche tak utarna.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `kind` | Report | diye gaye me se ek | `site-wise`, `officer-wise` | app khud bhejta hai (tap se) |  |
   | `group` | Site / Officer | likha hua | — | app khud bhejta hai (tap se) |  |
   | `inner` | Officer / Site | likha hua | — | app khud bhejta hai (tap se) |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ki 1 April ('Is saal'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = sab sites. |
   | `officer` | Govt officer | ek chunna hai | global list `pc-officers` | owner chunta hai | Khaali = sab officers. |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |
   | `q` | Search in rows | likha hua | — | owner chunta hai | The website's own search box for this table. |

7. **Kya samajhna hai:** Andar ke jod = upar ka total.
8. **Global lists aur levels:** levels: Site / Officer → Officer / Site → Entry.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `officer` (Govt officer): global list `pc-officers` — website par poori: **haan — saare officers (band kiye hue bhi)**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 5/5 check OK; Test company B (Owner): 5/5 check OK; Test company C, badi (Owner): 5/5 check OK; Test company D, wallet + PC (Owner): 5/5 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Na mile to saaf line. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## Subcontract

### Subcontract Report

`subcontract.report` · group: Subcontract · Phase 2 · phone: pehli 50 (#45)

1. **Naam:** Subcontract Report
2. **Pata:** website par: /labour-register/subcontract-report. Pipeline: `GET /api/owner-app/v1/reports/subcontract.report`. Website ka apna address (jahan se number aata hai): `/api/labour-register/subcontracts/report`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har subcontractor: ledger (bills, paid, retention roka, payable now, advance, balance) aur uske subcontracts ki kimat, bill, katauti, baaki.
5. **Iraada:** Kis subcontractor ka kitna bana, kitna diya, kitna baaki.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = shuru se. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = sab sites. |
   | `parties` | Subcontractors | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Naam report khud deti hai (applied.choices). Khaali = sab. |
   | `works` | Works | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Naam report khud deti hai (applied.choices). Khaali = sab. |
   | `status` | Status | diye gaye me se ek | `all`, `active`, `closed` | owner chunta hai |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |
   | `q` | Search in rows | likha hua | — | owner chunta hai | The website's own search box for this table. |

7. **Kya samajhna hai:** Bill / katauti / GST / kaam / haazri: chuni tareekhon ke beech. Retention roka, baaki, bina-bill entries aur ledger: 'To' tareekh par. Paid sirf subcontractor ka (payment subcontractor ko hota hai, subcontract ko nahi). Kimat = Fixed + plan matra × aaj ka rate.
8. **Global lists aur levels:** levels: Company → Subcontractor → Subcontract.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `parties` (Subcontractors): report ki apni list — website par: **report ki apni list: jin ke subcontract hain**; pipeline me: **wahi naam** (`applied.choices`).
   - `works` (Works): report ki apni list — website par: **report ki apni list: jin works par subcontract hain**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Subcontract na ho to 'In filters me koi subcontract nahi mila.' Report check: tiles = website; har subcontract ka Bill (net) jod = total; har subcontractor ka balance jod = total. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Subcontract Report · one subcontractor

`subcontract.contractor` · group: Subcontract · Phase 2 · phone: level · level of `subcontract.report`

1. **Naam:** Subcontract Report · one subcontractor
2. **Pata:** website par: /labour-register/subcontract-report. Pipeline: `GET /api/owner-app/v1/reports/subcontract.contractor`. Website ka apna address (jahan se number aata hai): `/api/labour-register/subcontracts/report`, `/api/labour-register/subcontracts/statement/{party_id}`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek subcontractor: ledger, subcontracts ke total, Subcontractor Statement PDF (block `file`), phir har subcontract ka card (kaam, haazri, bills).
5. **Iraada:** Ek subcontractor ka poora hisaab aur statement.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `party` | Subcontractor | likha hua | — | app khud bhejta hai (tap se) |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = shuru se. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = sab sites. |
   | `parties` | Subcontractors | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Naam report khud deti hai (applied.choices). Khaali = sab. |
   | `works` | Works | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Naam report khud deti hai (applied.choices). Khaali = sab. |
   | `status` | Status | diye gaye me se ek | `all`, `active`, `closed` | owner chunta hai |  |

7. **Kya samajhna hai:** Bill / katauti / GST / kaam / haazri: chuni tareekhon ke beech. Retention roka, baaki, bina-bill entries aur ledger: 'To' tareekh par. Paid sirf subcontractor ka (payment subcontractor ko hota hai, subcontract ko nahi). Kimat = Fixed + plan matra × aaj ka rate.
8. **Global lists aur levels:** levels: Subcontractor → Subcontract.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `parties` (Subcontractors): report ki apni list — website par: **report ki apni list: jin ke subcontract hain**; pipeline me: **wahi naam** (`applied.choices`).
   - `works` (Works): report ki apni list — website par: **report ki apni list: jin works par subcontract hain**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Na mile to saaf line. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Subcontract cards

`subcontract.cards` · group: Subcontract · Phase 2 · phone: दिखाओ: `subcontract.report`

1. **Naam:** Subcontract cards
2. **Pata:** website par: /labour-register?tab=subcontract. Pipeline: `GET /api/owner-app/v1/reports/subcontract.cards`. Website ka apna address (jahan se number aata hai): `/api/labour-register/subcontracts/site/{site_id}`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/subcontract.cards/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek site ke Works aur har subcontract ka card: subcontractor, rates (aaj ka rate, kab se), ab tak kaam / haazri, plan %; rakam dekhne walon ko Fixed, kimat aur bills bhi.
5. **Iraada:** Kis Work par kaun kis rate par kaam kar raha hai.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Zaroori. Website par bhi pehle site chunte hain. |

7. **Kya samajhna hai:** Rakam ka haq website jaisa: Owner, Super Admin, bill banane wale.
8. **Global lists aur levels:** levels: Site → Subcontract.
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Site na chuni ho to 'Select site'. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## Work Programme

### Real Stock Status

`real-stock-status` · group: Work Programme · Phase 2 · phone: pehli 50 (#19)

1. **Naam:** Real Stock Status
2. **Pata:** website par: /work-programme/reports/real-stock-status. Pipeline: `GET /api/owner-app/v1/reports/real-stock-status`. Website ka apna address (jahan se number aata hai): `/api/wp-reports/real-stock-status`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Site par abhi kitna maal hai (quantity aur keemat), kitna kharida, kitna aaya-gaya, aur ek site chunne par site transfer.
5. **Iraada:** Site ke stock par nazar.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = aapki saari sites. |
   | `date_from` | Movement from | tareekh (YYYY-MM-DD) | — | owner chunta hai | Aaya-gaya maal is din se (stock aaj tak ka). |
   | `date_to` | Movement to | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `items` | Items | kai chun sakte hain | global list `items` | owner chunta hai | Guide 5.0 parity: website ki Items chhanni (khaali = saare items). |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Stock value = abhi pada maal × uska rate. Aaya / Gaya = chune samay ki movement. Site transfer sirf ek site chunne par.
8. **Global lists aur levels:** levels: Sites.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `items` (Items): global list `items` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Report check: Stock value aur Items in stock = website. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Work Programme

`work-programme` · group: Work Programme · Phase 2 · phone: pehli 50 (#22)

1. **Naam:** Work Programme
2. **Pata:** website par: /work-programme. Pipeline: `GET /api/owner-app/v1/reports/work-programme`. Website ka apna address (jahan se number aata hai): `/api/work-programme/site-config`, `/api/work-programme/sites/{site_id}/timeline-grid`, `/api/work-programme/sites/{site_id}/progress-snapshot`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek site ke har kaam (stage) ki plan ki tarikhen, ab tak ka plan aur kaam, gap aur status.
5. **Iraada:** Kaam samay par chal raha hai ya nahi.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Zaroori: ek site. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Plan start / end = plan ke pehle aur aakhri mahine (WP start date se). Plan till now / Achieved = is mahine tak. Gap = Achieved − Plan.
8. **Global lists aur levels:** levels: Site → Stage.
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Site na chuni ho to 'Site chuniye'. WP na bana ho to saaf likha aata hai. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## Government money

### TDS Register

`tds-register` · group: Government money · Phase 2 · phone: pehli 50 (#16)

1. **Naam:** TDS Register
2. **Pata:** website par: /reports/tds-register. Pipeline: `GET /api/owner-app/v1/reports/tds-register`. Website ka apna address (jahan se number aata hai): `/api/reports/tds-register`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Quarter-wise, individual-wise TDS: Individual TDS (jo hum party ke paise se kaatte hain — bill par, payment par, salary slip par), kitna jama hua, kitna Govt ko dena baaki; aur Govt TDS (jo Govt hamari receipts se kaatta hai, 26AS ke liye).
5. **Iraada:** 26Q / 24Q bharne se pehle aur roz dekhna ki kiska kitna TDS kata aur Govt ko kitna dena baaki hai.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `fy` | Financial year | likha hua | — | owner chunta hai | Jaise 2026-27. Khaali = chalu financial year. Chunne ke liye `applied.choices.fy` (chalu saal + pichhle 5). |
   | `quarter` | Quarter | diye gaye me se ek | `Q1`, `Q2`, `Q3`, `Q4`, `FY` | owner chunta hai | Khaali = aaj ka quarter (website jaisa). FY = poora saal. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = sab sites. |
   | `tab` | Tab | diye gaye me se ek | `individuals`, `bills`, `payments`, `salary`, `govt` | owner chunta hai | Website ke paanch tab. |
   | `q` | Search in table | likha hua | — | owner chunta hai | Website ki table ka apna search box; footer sirf mili hui lines ka jod hota hai (website jaisa). |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** To deposit = Before this period + cut − deposited. Individual TDS cut = From bills + From payments + From salary. Upar ke tiles 'All individuals' ki lines ka jod hain. Payment par kata Individual TDS usi din jama hota hai, isliye woh kabhi baaki nahi rehta. Govt TDS hamara lena hai (26AS), dena nahi. Site chunne par sirf us site ki lines.
8. **Global lists aur levels:** levels: Company (tiles) → Tab → Individual / bill / payment / slip / receipt.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 11/11 check OK; Test company B (Owner): 11/11 check OK; Test company C, badi (Owner): 11/11 check OK; Test company D, wallet + PC (Owner): 11/11 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Kisi tab me kuch na ho to us tab ki apni saaf line. Galat saal par 'Financial year: likho jaise 2026-27'. Report check: tiles = website; All individuals ka jod = tiles; cut = bills + payments + salary; to deposit = before + cut − deposited. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Salary TDS — Govt ko dena baaki

`salary-tds-pending` · group: Government money · Phase 2 · phone: Naye reports (#69)

1. **Naam:** Salary TDS — Govt ko dena baaki
2. **Pata:** website par: /reports/tds-register → Salary TDS → Deposit Salary TDS (list). Pipeline: `GET /api/owner-app/v1/reports/salary-tds-pending`. Website ka apna address (jahan se number aata hai): `/api/salary-tds/pending`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/salary-tds-pending/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har salary slip jiska Salary TDS aaj tak Govt ko jama nahi hua: staff, mahina, site, rakam, aur jama kyun nahi ho sakta (agar ruka hai).
5. **Iraada:** Salary TDS jama karne se pehle dekhna ki kitna aur kis-kis ka baaki hai.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `month` | Salary month | ek chunna hai | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Khaali = sab mahine. Chunne ke liye `applied.choices.month` (sirf woh mahine jinka TDS baaki hai). |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |
   | `q` | Search in rows | likha hua | — | owner chunta hai | The website's own search box for this table. |

7. **Kya samajhna hai:** Total = lines ka jod. Yeh aaj tak ka haal hai (koi period nahi). Jama karna (challan, bank) website se hota hai; app se nahi.
8. **Global lists aur levels:** levels: Company → Slip.
   - `month` (Salary month): report ki apni list — website par: **sirf woh mahine jinka Salary TDS baaki hai**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** Test company A (Owner): 3/3 check OK; Test company B (Owner): 3/3 check OK; Test company C, badi (Owner): 3/3 check OK; Test company D, wallet + PC (Owner): 3/3 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Kuch baaki na ho to 'Is mahine ka koi Salary TDS jama karna baaki nahi.' Report check: total = website; lines ka jod = total. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Tax Summary (GST + TDS)

`tax-summary` · group: Government money · Phase 2 · phone: Naye reports (#56, Important)

1. **Naam:** Tax Summary (GST + TDS)
2. **Pata:** website par: /reports/advanced → Financial → Tax Summary. Pipeline: `GET /api/owner-app/v1/reports/tax-summary`. Website ka apna address (jahan se number aata hai): `/api/reports/financial/tax-summary`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/tax-summary/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Kharid par GST (bill-wise), party ke bill par kata / jama / baaki Individual TDS, Salary TDS (kata / jama / baaki), aur Govt receipt par kate TDS / GST / other jo wapas lene hain.
5. **Iraada:** GST aur TDS ka poora haal ek panne par.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | Tareekh likhne par period nahi lagta (website jaisa). |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali + To bhara = shuru se. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali + From bhara = aaj tak. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Teen cheezein alag hain aur kabhi netted nahi: (1) kharid ka GST — document ka tax, (2) Individual / Salary TDS — hamari Govt ko dendaari, (3) Govt receipt ki katauti — hamara lena. 'Needs review' = jin sources ki history adhoori hai; unka jod andaze se nahi lagta. Yeh GST return ya filing ka certificate nahi hai (website ki apni line).
8. **Global lists aur levels:** levels: Company (tiles) → Purchase bill / tax event / Govt receipt event.
   - Is report me chunne wali koi list nahi.
9. **Number ka milaan:** Test company A (Owner): 21/21 check OK; Test company B (Owner): 21/21 check OK; Test company C, badi (Owner): 21/21 check OK; Test company D, wallet + PC (Owner): 21/21 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Khaali period me tiles 0 aur tables khaali. Report check: tiles = website; GST on purchases = bills ka jod; har table ki ginti = website. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## Employee tracking

### Employee Tracking · Roz ki report

`employee-tracking` · group: Employee tracking · Phase 2 · phone: baad me

1. **Naam:** Employee Tracking · Roz ki report
2. **Pata:** website par: /employee-tracking. Pipeline: `GET /api/owner-app/v1/reports/employee-tracking`. Website ka apna address (jahan se number aata hai): `/api/employee-tracking/daily`, `/api/employee-tracking/summary`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har employee ka din: kitna samay kaam kiya, kitni entries banayi, checking me kitni galtiyan pakdi gayi, kitni baar inactive raha aur kitne break liye. Sirf kaam ka samay ginta hai: 3 minute tak koi click, typing ya scroll nahi to ghadi ruk jaati hai aur woh gap 'inactive' me darj hota hai; 5 minute se zyada inactive = break. Din mein 7 ghante se kam = laal alert (Sunday chhutti).
5. **Iraada:** Roz subah dekhna ki kal team ne kitna aur kaisa kaam kiya; kaun 7 ghante se kam raha.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `mode` | Din / Hafta / Mahina | diye gaye me se ek | `day`, `week`, `month` | owner chunta hai | Hafta = us din tak ke 7 din; Mahina = us din tak ke 30 din (website jaisa). |
   | `day` | Din | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = pichhla kaam ka din (kal; kal Sunday ho to Saturday). Aaj ka din 'live' hota hai. |
   | `q` | Employee dhoondhiye | likha hua | — | owner chunta hai | Naam, designation ya phone se. |
   | `sort` | Kram | diye gaye me se ek | `default`, `time`, `break`, `idle`, `errors`, `entries`, `name` | owner chunta hai |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar ke tiles sab employees ka jod hain (search se nahi badalte). Laal = 7 ghante se kam. Beete din ki report raat ko ban kar rakhi jaati hai; aaj ka din live hai. Sirf ginti dikhti hai, entry ki detail nahi.
8. **Global lists aur levels:** levels: Team → Employee.
   - Is report me chunne wali koi list nahi.
9. **Number ka milaan:** Test company A (Owner): 5/5 check OK; Test company B (Owner): 5/5 check OK; Test company C, badi (Owner): 5/5 check OK; Test company D, wallet + PC (Owner): 5/5 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Us din koi report na ho to 'Is din ke liye koi employee report nahi'. Aane wale din par 'Aane wale din ki report nahi hoti'. Report check: tiles = website ke rows ka jod; employees ki ginti = website. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Employee Tracking · one employee (Roz ki report)

`employee-tracking.person` · group: Employee tracking · Phase 2 · phone: baad me · level of `employee-tracking`

1. **Naam:** Employee Tracking · one employee (Roz ki report)
2. **Pata:** website par: /employee-tracking. Pipeline: `GET /api/owner-app/v1/reports/employee-tracking.person`. Website ka apna address (jahan se number aata hai): `/api/employee-tracking/daily`, `/api/employee-tracking/summary`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek employee ka card: Samay (pehli / aakhri baar, kul kaam, pehli / aakhri entry), kis section aur screen par kitna samay, entries ki ginti (type-wise, site-wise), checking me galtiyan, aur har inactive gap / break ka samay.
5. **Iraada:** Ek employee ka poora din ek jagah.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `user` | Employee | ek chunna hai | global list `users` | app khud bhejta hai (tap se) |  |
   | `mode` | Din / Hafta / Mahina | diye gaye me se ek | `day`, `week`, `month` | owner chunta hai | Hafta = us din tak ke 7 din; Mahina = us din tak ke 30 din (website jaisa). |
   | `day` | Din | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = pichhla kaam ka din (kal; kal Sunday ho to Saturday). Aaj ka din 'live' hota hai. |

7. **Kya samajhna hai:** Break = 5 minute se zyada inactive. '7 ghante me se' = kul kaam ÷ 7 ghante (100% se zyada nahi).
8. **Global lists aur levels:** levels: Employee.
   - Is report me chunne wali koi list nahi.
9. **Number ka milaan:** Test company A (Owner): 5/5 check OK; Test company B (Owner): 5/5 check OK; Test company C, badi (Owner): 5/5 check OK; Test company D, wallet + PC (Owner): 5/5 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Employee us din ki report me na ho to saaf line. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Employee Tracking · Sab employees

`employee-tracking.team` · group: Employee tracking · Phase 2 · phone: baad me

1. **Naam:** Employee Tracking · Sab employees
2. **Pata:** website par: /employee-tracking. Pipeline: `GET /api/owner-app/v1/reports/employee-tracking.team`. Website ka apna address (jahan se number aata hai): `/api/employee-tracking/summary`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Chune hue period me har employee: kul samay, average / din, aaj, laal din (kam + absent), checks, edits, photos.
5. **Iraada:** Poore hafte / mahine me team ka haal; kaun baar-baar kam raha.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `preset` | Period | diye gaye me se ek | `today`, `yesterday`, `week`, `last7`, `month`, `lastMonth`, `quarter`, `half`, `year` | owner chunta hai | Website ke period button. Tareekh likhne par yeh nahi lagta. Khaali = Pichhle 7 din. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `group` | Din-wise / Hafta-wise / Mahina-wise | diye gaye me se ek | `day`, `week`, `month` | owner chunta hai | Khaali = Din-wise (quarter / chhamahi / saal ke button par Mahina-wise). |
   | `q` | Employee dhoondhiye | likha hua | — | owner chunta hai | Naam, designation ya phone se. |
   | `only_alerts` | Sirf laal wale | haan / nahi (1 / 0) | — | owner chunta hai |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Laal din = 7 ghante se kam din + absent din (Sunday aur chalta hua din nahi ginte). Tiles server ka jod hain (search se nahi badalte).
8. **Global lists aur levels:** levels: Team → Employee → Day.
   - Is report me chunne wali koi list nahi.
9. **Number ka milaan:** Test company A (Owner): 5/5 check OK; Test company B (Owner): 5/5 check OK; Test company C, badi (Owner): 5/5 check OK; Test company D, wallet + PC (Owner): 5/5 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** From > To par saaf error. Tracking shuru na hui ho to uski line. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Employee Tracking · one employee's days

`employee-tracking.days` · group: Employee tracking · Phase 2 · phone: baad me · level of `employee-tracking.team`

1. **Naam:** Employee Tracking · one employee's days
2. **Pata:** website par: /employee-tracking. Pipeline: `GET /api/owner-app/v1/reports/employee-tracking.days`. Website ka apna address (jahan se number aata hai): `/api/employee-tracking/summary`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek employee ke din (ya hafte / mahine): haal, samay, pehli–aakhri baar, checks, edits, photos, break.
5. **Iraada:** Kis din kam kaam hua.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `user` | Employee | ek chunna hai | global list `users` | app khud bhejta hai (tap se) |  |
   | `preset` | Period | diye gaye me se ek | `today`, `yesterday`, `week`, `last7`, `month`, `lastMonth`, `quarter`, `half`, `year` | owner chunta hai | Website ke period button. Tareekh likhne par yeh nahi lagta. Khaali = Pichhle 7 din. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `group` | Din-wise / Hafta-wise / Mahina-wise | diye gaye me se ek | `day`, `week`, `month` | owner chunta hai | Khaali = Din-wise (quarter / chhamahi / saal ke button par Mahina-wise). |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Hafta / mahina ka jod = us ke dinon ka jod; average sirf kaam ke dinon ka.
8. **Global lists aur levels:** levels: Employee → Week / Month → Day.
   - Is report me chunne wali koi list nahi.
9. **Number ka milaan:** Test company A (Owner): 5/5 check OK; Test company B (Owner): 5/5 check OK; Test company C, badi (Owner): 5/5 check OK; Test company D, wallet + PC (Owner): 5/5 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Koi din na ho to saaf line. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Employee Tracking · one day

`employee-tracking.day` · group: Employee tracking · Phase 2 · phone: baad me · level of `employee-tracking.days`

1. **Naam:** Employee Tracking · one day
2. **Pata:** website par: /employee-tracking. Pipeline: `GET /api/owner-app/v1/reports/employee-tracking.day`. Website ka apna address (jahan se number aata hai): `/api/employee-tracking/summary`, `/api/employee-tracking/me`, `/api/employee-tracking/timeline`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek din: kis screen par kitna samay, kya check kiya (module-wise), har inactive gap aur break, kya edit kiya aur kaunsi photo lagayi.
5. **Iraada:** Ek din ki poori kahani.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `user` | Employee | ek chunna hai | global list `users` | app khud bhejta hai (tap se) |  |
   | `day` | Din | tareekh (YYYY-MM-DD) | — | app khud bhejta hai (tap se) |  |
   | `own` | Apna din | haan / nahi (1 / 0) | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Team dekhne ka haq na ho to sirf apna din khulta hai (website jaisa).
8. **Global lists aur levels:** levels: Day → Checks / edits.
   - Is report me chunne wali koi list nahi.
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Doosre ka din bina haq ke: 'Sirf apna samay dekh sakte hain'. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Employee Tracking · checking decisions of a day

`employee-tracking.checks` · group: Employee tracking · Phase 2 · phone: baad me · level of `employee-tracking.day`

1. **Naam:** Employee Tracking · checking decisions of a day
2. **Pata:** website par: /employee-tracking. Pipeline: `GET /api/owner-app/v1/reports/employee-tracking.checks`. Website ka apna address (jahan se number aata hai): `/api/employee-tracking/checks`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek employee ne ek din me jo-jo check kiya: samay, module, kya kiya, comment, kitni der dekha.
5. **Iraada:** Checker ne dhyan se dekha ya nahi.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `user` | Employee | ek chunna hai | global list `users` | app khud bhejta hai (tap se) |  |
   | `day` | Din | tareekh (YYYY-MM-DD) | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |
   | `q` | Search in rows | likha hua | — | owner chunta hai | The website's own search box for this table. |

7. **Kya samajhna hai:** 'roka gaya' = 30 second se pehle ya tick ke bina check karne ki koshish.
8. **Global lists aur levels:** levels: Checking decision.
   - Is report me chunne wali koi list nahi.
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na ho to 'Is din koi checking nahi.' Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Employee Tracking · edits and photos of a day

`employee-tracking.activity` · group: Employee tracking · Phase 2 · phone: baad me · level of `employee-tracking.day`

1. **Naam:** Employee Tracking · edits and photos of a day
2. **Pata:** website par: /employee-tracking. Pipeline: `GET /api/owner-app/v1/reports/employee-tracking.activity`. Website ka apna address (jahan se number aata hai): `/api/employee-tracking/activity`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek employee ne ek din me kya banaya / badla / hataya (purana → naya) aur kaunsi photo ya PDF lagayi / hatayi.
5. **Iraada:** Kisne kya badla.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `user` | Employee | ek chunna hai | global list `users` | app khud bhejta hai (tap se) |  |
   | `day` | Din | tareekh (YYYY-MM-DD) | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Ek save = ek line; 'Saath mein' = us save se jo doosre record bhi badle.
8. **Global lists aur levels:** levels: Edit / photo.
   - Is report me chunne wali koi list nahi.
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Doosre ka kaam bina haq ke: 'Sirf apna kaam dekh sakte hain'. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Employee Tracking · Monday report

`employee-tracking.weekly` · group: Employee tracking · Phase 2 · phone: baad me

1. **Naam:** Employee Tracking · Monday report
2. **Pata:** website par: /employee-tracking. Pipeline: `GET /api/owner-app/v1/reports/employee-tracking.weekly`. Website ka apna address (jahan se number aata hai): `/api/employee-tracking/weekly-report`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Wahi report jo har Monday mail me jaati hai: har employee ki haziri, kul samay, average, laal din, entries, galti (mili / sudhari), checked entry badli, score.
5. **Iraada:** Hafte bhar ka team ka kaam ek table me.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `week` | Hafta (Monday se Sunday) | ek chunna hai | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Us hafte ka Monday (YYYY-MM-DD). Khaali = pichhla poora hafta. Chunne ke liye `applied.choices.week` (pichhle 12 hafte). |

7. **Kya samajhna hai:** Jinhe dhyan chahiye (kam score) woh sabse upar. Upar ki line batati hai ki us hafte ki mail gayi ya nahi.
8. **Global lists aur levels:** levels: Team.
   - `week` (Hafta (Monday se Sunday)): report ki apni list — website par: **chalta hafta + pichhle 12 hafte**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** Test company A (Owner): 4/4 check OK; Test company B (Owner): 4/4 check OK; Test company C, badi (Owner): 4/4 check OK; Test company D, wallet + PC (Owner): 4/4 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Galat hafta: 'Hafta Monday se shuru hota hai aur aane wala nahi ho sakta'. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Employee Tracking · Mera samay

`employee-tracking.me` · group: Employee tracking · Phase 2 · phone: baad me

1. **Naam:** Employee Tracking · Mera samay
2. **Pata:** website par: /employee-tracking. Pipeline: `GET /api/owner-app/v1/reports/employee-tracking.me`. Website ka apna address (jahan se number aata hai): `/api/employee-tracking/me`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Sign-in kiye hue vyakti ka apna samay, din-wise. Kisi aur ka nahi.
5. **Iraada:** Employee khud dekhe ki usne kitna kaam kiya.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `preset` | Period | diye gaye me se ek | `today`, `yesterday`, `week`, `last7`, `month`, `lastMonth`, `quarter`, `half`, `year` | owner chunta hai | Website ke period button. Tareekh likhne par yeh nahi lagta. Khaali = Pichhle 7 din. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `group` | Din-wise / Hafta-wise / Mahina-wise | diye gaye me se ek | `day`, `week`, `month` | owner chunta hai | Khaali = Din-wise (quarter / chhamahi / saal ke button par Mahina-wise). |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Owner ka samay track nahi hota; owner ko yahan wahi line dikhti hai.
8. **Global lists aur levels:** levels: Me → Week / Month → Day.
   - Is report me chunne wali koi list nahi.
9. **Number ka milaan:** Test company A (Owner): 1/1 check OK; Test company B (Owner): 1/1 check OK; Test company C, badi (Owner): 1/1 check OK; Test company D, wallet + PC (Owner): 1/1 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Owner ke liye: 'Owner ka samay track nahi hota.' Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Employee Tracking · Mahine ka score

`employee-tracking.score` · group: Employee tracking · Phase 2 · phone: baad me

1. **Naam:** Employee Tracking · Mahine ka score
2. **Pata:** website par: /employee-tracking. Pipeline: `GET /api/owner-app/v1/reports/employee-tracking.score`. Website ka apna address (jahan se number aata hai): `/api/employee-tracking/score`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har employee ka ek number, 100 me se: Samay 40 + Haziri 20 + Sahi kaam 30 + Galti sudhaar 10 − checked entry badalne ki katauti.
5. **Iraada:** Mahine bhar ka kaam ek number me.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `month` | Mahina | likha hua | — | owner chunta hai | YYYY-MM. Khaali = chalta mahina. |

7. **Kya samajhna hai:** Sabko sabka score dikhta hai (owner ka niyam). Har employee ke hisse us ke panne (`entities`) me hain; table ki line ka `entity` us panne ki key hai.
8. **Global lists aur levels:** levels: Team → Employee (score ke hisse).
   - Is report me chunne wali koi list nahi.
9. **Number ka milaan:** Test company A (Owner): 2/2 check OK; Test company B (Owner): 2/2 check OK; Test company C, badi (Owner): 2/2 check OK; Test company D, wallet + PC (Owner): 2/2 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Aane wale mahine par 'Aane wale mahine ka score nahi hota'. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## Global history

### Global history

`global-history` · group: Global history · Phase 2 · phone: baad me

1. **Naam:** Global history
2. **Pata:** website par: /admin/audit-logs. Pipeline: `GET /api/owner-app/v1/reports/global-history`. Website ka apna address (jahan se number aata hai): `/api/global-audit`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Company me hua har badlaav, naya sabse upar: kisne, kab, kya kiya (created / updated / deleted), kis module ke kis record par, kis IP se, aur har badle field ka purana aur naya maan.
5. **Iraada:** Kisne kya badla, yeh pakadna; kisi ek record ki poori kahani dekhna.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `actor` | Employee | ek chunna hai | global list `users` | owner chunta hai | Khaali = sab employees. |
   | `module` | Module | likha hua | — | owner chunta hai | Website par yeh likhne wala box hai (list nahi): record ki kism ka andar ka naam, jaise bills, payments, users. Khaali = sab. |
   | `record_id` | Record ID | likha hua | — | owner chunta hai | Ek hi record ki history. Khaali = sab. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `before_time` | Earlier changes (cursor) | likha hua | — | app khud bhejta hai (tap se) |  |
   | `before_id` | Earlier changes (cursor) | likha hua | — | app khud bhejta hai (tap se) |  |
   | `limit` | Changes per page (25, max 100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Sirf Owner aur Super Admin ke liye (website jaisa). 25-25 karke aata hai: agle panne ke liye table ke `page.after` ke dono maan (`before_time`, `before_id`) wapas bhejo. Har line ka `entity` us badlaav ke panne (`entities`) ki key hai, jisme badle hue fields hain. Password / PIN / token jaise fields ka maan kabhi nahi aata ('[hidden]' ya '[REDACTED]').
8. **Global lists aur levels:** levels: Company → Change (changed fields).
   - `actor` (Employee): global list `users` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 4/4 check OK; Test company B (Owner): 4/4 check OK; Test company C, badi (Owner): 4/4 check OK; Test company D, wallet + PC (Owner): 4/4 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Kuch na mile to 'No tracked changes match these filters.' Galat tareekh par 'Invalid date range'. Report check: pehle panne ke badlaav = website ke badlaav, usi kram me. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## Checking dashboard

### Checking dashboard (sirf dekhna)

`checking` · group: Checking dashboard · Phase 2 · phone: pehli 50 (#28)

1. **Naam:** Checking dashboard (sirf dekhna)
2. **Pata:** website par: /checking. Pipeline: `GET /api/owner-app/v1/reports/checking`. Website ka apna address (jahan se number aata hai): `/api/checking/pending`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Kitni entries check hona baaki hain: kul ginti, 'All Pending' (unchecked) aur '2nd Opinion' (flagged) alag, type-wise ginti, aur list — sabse purani pehle.
5. **Iraada:** Checking ka bojh dekhna: kya atka hai, kab se, kis site aur kis type ka.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `view` | All Pending / 2nd Opinion | diye gaye me se ek | `all`, `flagged` | owner chunta hai |  |
   | `module` | Module | ek chunna hai | global list `modules` | owner chunta hai | Khaali = All Modules. Jawab ke `applied.choices.module` me har type ke saath uski ginti bhi hai. |
   | `sites` | Sites | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Khaali = All Sites. Chunne ke liye `applied.choices.sites`: aapki sites + waiting entries ki sites. |
   | `q` | Search ref no, party... | likha hua | — | owner chunta hai | Ref no, challan / vehicle no, party, site, remarks, 2nd Opinion reason. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `legacy` | Purani: check nahi hui | haan / nahi (1 / 0) | — | owner chunta hai | Purani entries jo checking ka niyam aane se pehle ki hain. |
   | `late` | Sirf late | haan / nahi (1 / 0) | — | owner chunta hai | Sirf wo entries jo apne din ke baad likhi gayi (har line par 'X din baad likhi'). All Pending / 2nd Opinion ginti bhi isi filter ki. |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (50) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** 'All Pending' me sirf unchecked; pehla Reject ya Flag hui entries sirf '2nd Opinion' me (doosra checker faisla karta hai). Site / search / tareekh / late filter lagao to All Pending aur 2nd Opinion ki ginti bhi usi filter ki (website jaisi); Date = entry ka apna din. Ek type ki 500 se zyada entries waiting hon to sabse purani 500 hi aati hain aur upar line batati hai kitni aur baaki hain. List 50-50 karke (website jaisa). App se koi entry kholi, pass ya flag nahi hoti — woh sirf website par.
8. **Global lists aur levels:** levels: Company (ginti) → Module → Entry (list).
   - `module` (Module): global list `modules` — website par poori: **haan — har entry type, ginti ke saath**; pipeline me poori: **haan** (50-50, search ke saath).
   - `sites` (Sites): report ki apni list — website par: **aapki sites + jin sites ki entry waiting hai**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** Test company A (Owner): 5/5 check OK; Test company B (Owner): 5/5 check OK; Test company C, badi (Owner): 5/5 check OK; Test company D, wallet + PC (Owner): 5/5 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Kuch na ho to 'No unchecked entries pending verification.' / 'No entries need 2nd opinion right now.' Report check: Unchecked ki ginti, All Pending, 2nd Opinion aur type-wise ginti = website. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## Registers

### Bills Register

`register.bills` · group: Registers · Phase 2 · phone: pehli 50 (#4)

1. **Naam:** Bills Register
2. **Pata:** website par: /reports/detailed → Bills. Pipeline: `GET /api/owner-app/v1/reports/register.bills`. Website ka apna address (jahan se number aata hai): `/api/detailed-reports/bills`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/register.bills/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har bill: party, site, type, rakam, checking. Upar Detailed Reports ke figures aur Bill Register ke tiles.
5. **Iraada:** Har bill: party, site, type, rakam, checking. Upar Detailed Reports ke figures aur Bill Register ke tiles.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = aapki sab sites (website jaisa). |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ki 1 April (website ka 'This FY'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `checked` | Checking | diye gaye me se ek | `checked`, `unchecked` | owner chunta hai | Khaali = sab (website ka 'all'). |
   | `bill_types` | Bill types | kai chun sakte hain | `supplier_bill`, `subcontractor_bill`, `labour_bill`, `staff_claim`, `office_expense`, `site_transfer_bill` | owner chunta hai | Khaali = sab. |
   | `parties` | Individuals | kai chun sakte hain | global list `parties` | owner chunta hai | Khaali = sab. |
   | `keyword` | Search | likha hua | — | owner chunta hai | Website ka apna search box (number, party, remarks). |
   | `amount_min` | Amount from | number | — | owner chunta hai |  |
   | `amount_max` | Amount up to | number | — | owner chunta hai |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100, sabse zyada 200) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Total Amount = Invoice value. Site Transfer Bill list me grey hai, total me nahi (website jaisa). Kram: nayi tareekh upar.
8. **Global lists aur levels:** levels: Company (tiles) → Bill.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `parties` (Individuals): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company S (Owner): 16/16 check OK; Test company W, wallet (Owner): 16/16 check OK (11 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Kuch na ho to 'Is period aur filter me koi entry nahi.' Report check: Count aur Total Amount = website; har entry ka jod = Total Amount; Register ke tiles = website. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Payments Register

`register.payments` · group: Registers · Phase 2 · phone: pehli 50 (#5)

1. **Naam:** Payments Register
2. **Pata:** website par: /reports/detailed → Payments. Pipeline: `GET /api/owner-app/v1/reports/register.payments`. Website ka apna address (jahan se number aata hai): `/api/detailed-reports/payments`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/register.payments/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har payment, cancel hua payment aur uski minus (reversal) line ke saath; bank-wise jod.
5. **Iraada:** Har payment, cancel hua payment aur uski minus (reversal) line ke saath; bank-wise jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = aapki sab sites (website jaisa). |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ki 1 April (website ka 'This FY'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `checked` | Checking | diye gaye me se ek | `checked`, `unchecked` | owner chunta hai | Khaali = sab (website ka 'all'). |
   | `parties` | Individuals | kai chun sakte hain | global list `parties` | owner chunta hai | Khaali = sab. |
   | `party_types` | Individual types | kai chun sakte hain | global list `party-types` | owner chunta hai | Khaali = sab. |
   | `modes` | Payment mode | kai chun sakte hain | `cash`, `bank`, `upi`, `cheque`, `neft`, `rtgs` | owner chunta hai | Khaali = sab. |
   | `banks` | Banks | kai chun sakte hain | global list `bank-accounts` | owner chunta hai | Khaali = sab bank. |
   | `keyword` | Search | likha hua | — | owner chunta hai | Website ka apna search box (number, party, remarks). |
   | `amount_min` | Amount from | number | — | owner chunta hai |  |
   | `amount_max` | Amount up to | number | — | owner chunta hai |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100, sabse zyada 200) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Total Amount = Net paid = Paid − Reversed − Refund. Minus line = reversal / refund.
8. **Global lists aur levels:** levels: Company (tiles) → Payment → Bank-wise.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `parties` (Individuals): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `party_types` (Individual types): global list `party-types` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `banks` (Banks): global list `bank-accounts` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company S (Owner): 17/17 check OK; Test company W, wallet (Owner): 17/17 check OK (11 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Kuch na ho to 'Is period aur filter me koi entry nahi.' Report check: Count aur Total Amount = website; har entry ka jod = Total Amount; Register ke tiles = website. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Supplier Challan Register

`register.challans` · group: Registers · Phase 2 · phone: pehli 50 (#9)

1. **Naam:** Supplier Challan Register
2. **Pata:** website par: /reports/detailed → Challans. Pipeline: `GET /api/owner-app/v1/reports/register.challans`. Website ka apna address (jahan se number aata hai): `/api/detailed-reports/challans`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/register.challans/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Supplier ka har challan: kitne ka bill bana, kitna bill banna baaki.
5. **Iraada:** Supplier ka har challan: kitne ka bill bana, kitna bill banna baaki.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = aapki sab sites (website jaisa). |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ki 1 April (website ka 'This FY'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `checked` | Checking | diye gaye me se ek | `checked`, `unchecked` | owner chunta hai | Khaali = sab (website ka 'all'). |
   | `parties` | Individuals | kai chun sakte hain | global list `parties` | owner chunta hai | Khaali = sab. |
   | `challan_status` | Challan status | kai chun sakte hain | `pending`, `approved`, `converted` | owner chunta hai | Khaali = sab. |
   | `keyword` | Search | likha hua | — | owner chunta hai | Website ka apna search box (number, party, remarks). |
   | `amount_min` | Amount from | number | — | owner chunta hai |  |
   | `amount_max` | Amount up to | number | — | owner chunta hai |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100, sabse zyada 200) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Total Amount = Challan value. Internal transfer challan list me hai, total me nahi.
8. **Global lists aur levels:** levels: Company (tiles) → Challan.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `parties` (Individuals): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company S (Owner): 13/13 check OK; Test company W, wallet (Owner): 13/13 check OK (11 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Kuch na ho to 'Is period aur filter me koi entry nahi.' Report check: Count aur Total Amount = website; har entry ka jod = Total Amount; Register ke tiles = website. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Govt Receipts (RA) Register

`register.govt-receipts` · group: Registers · Phase 2 · phone: pehli 50 (#6)

1. **Naam:** Govt Receipts (RA) Register
2. **Pata:** website par: /reports/detailed → Govt Receipts. Pipeline: `GET /api/owner-app/v1/reports/register.govt-receipts`. Website ka apna address (jahan se number aata hai): `/api/detailed-reports/receipts`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/register.govt-receipts/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har Govt receipt (RA bill): gross, katauti, net cheque, aur Govt se wapas lena (TDS / GST / other / retention).
5. **Iraada:** Har Govt receipt (RA bill): gross, katauti, net cheque, aur Govt se wapas lena (TDS / GST / other / retention).
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = aapki sab sites (website jaisa). |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ki 1 April (website ka 'This FY'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `checked` | Checking | diye gaye me se ek | `checked`, `unchecked` | owner chunta hai | Khaali = sab (website ka 'all'). |
   | `keyword` | Search | likha hua | — | owner chunta hai | Website ka apna search box (number, party, remarks). |
   | `amount_min` | Amount from | number | — | owner chunta hai |  |
   | `amount_max` | Amount up to | number | — | owner chunta hai |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Positions = end date tak ka haal; movements = period ki har ghatna (minus = reversal).
8. **Global lists aur levels:** levels: Company (tiles) → Receipt position → Period movement.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company S (Owner): 30/30 check OK; Test company W, wallet (Owner): 30/30 check OK (11 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Khaali period me tiles 0 aur tables khaali. Report check: har tile = website; har table ki lines = website; footer = lines ka jod (paisa-paisa). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Other Income Register

`register.other-income` · group: Registers · Phase 2 · phone: pehli 50 (#8)

1. **Naam:** Other Income Register
2. **Pata:** website par: /reports/detailed → Other Income. Pipeline: `GET /api/owner-app/v1/reports/register.other-income`. Website ka apna address (jahan se number aata hai): `/api/detailed-reports/other-income`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/register.other-income/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Company ki apni aamdani: har entry, source-wise, site-wise, cash / bank, mahine-wise.
5. **Iraada:** Company ki apni aamdani: har entry, source-wise, site-wise, cash / bank, mahine-wise.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = aapki sab sites (website jaisa). |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ki 1 April (website ka 'This FY'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `income_sources` | Income source | kai chun sakte hain | global list `income-sources` | owner chunta hai | Khaali = sab. Website ke apne source naam. |
   | `keyword` | Search | likha hua | — | owner chunta hai | Website ka apna search box (number, party, remarks). |
   | `amount_min` | Amount from | number | — | owner chunta hai |  |
   | `amount_max` | Amount up to | number | — | owner chunta hai |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Other income = Cash + Bank. Site wale ko sirf apni site ki entries (website jaisa).
8. **Global lists aur levels:** levels: Company (tiles) → Entry → Source / site / mode / month.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `income_sources` (Income source): global list `income-sources` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company S (Owner): 28/28 check OK; Test company W, wallet (Owner): 17/17 check OK (11 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Khaali period me tiles 0 aur tables khaali. Report check: har tile = website; har table ki lines = website; footer = lines ka jod (paisa-paisa). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Daily Kharch Register

`register.daily-kharch` · group: Registers · Phase 2 · phone: pehli 50 (#7)

1. **Naam:** Daily Kharch Register
2. **Pata:** website par: /reports/detailed → Other Expenses → Daily kharch. Pipeline: `GET /api/owner-app/v1/reports/register.daily-kharch`. Website ka apna address (jahan se number aata hai): `/api/detailed-reports/total-expense?expense_types=daily_kharch`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/register.daily-kharch/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Wallet se har Daily Kharch: tareekh, category, party, site, rakam, checking; site-wise jod.
5. **Iraada:** Wallet se har Daily Kharch: tareekh, category, party, site, rakam, checking; site-wise jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = aapki sab sites (website jaisa). |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ki 1 April (website ka 'This FY'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `checked` | Checking | diye gaye me se ek | `checked`, `unchecked` | owner chunta hai | Khaali = sab (website ka 'all'). |
   | `keyword` | Search | likha hua | — | owner chunta hai | Website ka apna search box (number, party, remarks). |
   | `amount_min` | Amount from | number | — | owner chunta hai |  |
   | `amount_max` | Amount up to | number | — | owner chunta hai |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Reject hui entry jod me nahi (website jaisa). Minus line = reverse hui entry.
8. **Global lists aur levels:** levels: Company (tiles) → Entry → Site.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company S (Owner): 10/10 check OK; Test company W, wallet (Owner): 12/12 check OK (11 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Khaali period me tiles 0 aur tables khaali. Report check: har tile = website; har table ki lines = website; footer = lines ka jod (paisa-paisa). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Site Transfer Register

`register.site-transfers` · group: Registers · Phase 2 · phone: pehli 50 (#10)

1. **Naam:** Site Transfer Register
2. **Pata:** website par: /reports/detailed → Site Transfers. Pipeline: `GET /api/owner-app/v1/reports/register.site-transfers`. Website ka apna address (jahan se number aata hai): `/api/detailed-reports/site-transfers`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/register.site-transfers/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek site se doosri site gaya maal: bheja, mila, wapas aaya, abhi raaste me.
5. **Iraada:** Ek site se doosri site gaya maal: bheja, mila, wapas aaya, abhi raaste me.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Any site (from ya to) | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = sab. |
   | `from_sites` | From sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = sab. |
   | `to_sites` | To sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = sab. |
   | `statuses` | Status | kai chun sakte hain | `pending`, `in_transit`, `completed`, `cancelled` | owner chunta hai | Khaali = sab. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ki 1 April (website ka 'This FY'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `keyword` | Search | likha hua | — | owner chunta hai | Website ka apna search box (number, party, remarks). |
   | `amount_min` | Amount from | number | — | owner chunta hai |  |
   | `amount_max` | Amount up to | number | — | owner chunta hai |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Company profit par asar 0: maal company ke andar hi ghooma (website jaisa).
8. **Global lists aur levels:** levels: Company (tiles) → Transfer → Item.
   - `sites` (Any site (from ya to)): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `from_sites` (From sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `to_sites` (To sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company S (Owner): 18/18 check OK; Test company W, wallet (Owner): 13/13 check OK (11 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Khaali period me tiles 0 aur tables khaali. Report check: har tile = website; har table ki lines = website; footer = lines ka jod (paisa-paisa). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Salary Register

`register.salary` · group: Registers · Phase 2 · phone: pehli 50 (#11)

1. **Naam:** Salary Register
2. **Pata:** website par: /salary → Reports → S01 Salary Register (+ /reports/detailed → Salary Payments). Pipeline: `GET /api/owner-app/v1/reports/register.salary`. Website ka apna address (jahan se number aata hai): `/api/salary-v2/reports/salary-register`, `/api/detailed-reports/salary-payments`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/register.salary/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har payslip: kamaai, katauti, Salary TDS, net payable, paid, due; aur har salary payment (payout / reversal).
5. **Iraada:** Har payslip: kamaai, katauti, Salary TDS, net payable, paid, due; aur har salary payment (payout / reversal).
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `month` | Salary month | likha hua | — | owner chunta hai | YYYY-MM. Khaali = sab mahine. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = shuru se (website jaisa). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = aapki sab sites. |
   | `designation` | Designation | likha hua | — | owner chunta hai |  |
   | `payment_status` | Payment status | diye gaye me se ek | `paid`, `partial`, `unpaid` | owner chunta hai |  |
   | `search` | Search | likha hua | — | owner chunta hai | Website ka search box (staff ka naam). |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Net payable − Paid = Due. Employer PF / ESI CTC me judte hain, staff ko milne wale me nahi. Payment list Detailed Reports ke haq se.
8. **Global lists aur levels:** levels: Company (tiles) → Payslip → Payout.
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company S (Owner): 22/22 check OK; Test company W, wallet (Owner): 22/22 check OK (11 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Report check: tiles = website; slips = website; footer = website ka jod; Net payable − Paid = Due; payouts ka jod = website. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Labour Register

`register.labour` · group: Registers · Phase 2 · phone: pehli 50 (#12)

1. **Naam:** Labour Register
2. **Pata:** website par: /labour-register → Entries. Pipeline: `GET /api/owner-app/v1/reports/register.labour`. Website ka apna address (jahan se number aata hai): `/api/labour-register/entries`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/register.labour/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Thekedar ki har entry: haazri, kaam, rakam, bill bana ya baaki, checking.
5. **Iraada:** Thekedar ki har entry: haazri, kaam, rakam, bill bana ya baaki, checking.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = aapki sab sites (website jaisa). |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is mahine ki 1 taarikh (website ka 'Is mahine'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `party` | Individual | ek chunna hai | global list `parties` | owner chunta hai | Khaali = sab. |
   | `billed` | Bill | diye gaye me se ek | `false`, `true` | owner chunta hai | Khaali = sab. Tiles hamesha poore period ke (website jaisa). |
   | `checked` | Checking | diye gaye me se ek | `unchecked`, `checked`, `flagged`, `rejected` | owner chunta hai |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |
   | `q` | Search in rows | likha hua | — | owner chunta hai | The website's own search box for this table. |

7. **Kya samajhna hai:** Kharcha payment par hota hai, entry par nahi (website jaisa).
8. **Global lists aur levels:** levels: Company (tiles) → Entry.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `party` (Individual): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company S (Owner): 9/9 check OK; Test company W, wallet (Owner): 8/8 check OK (11 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Kuch na ho to 'Is period me koi entry nahi.' Report check: tiles = website; Rakam = live entries ka jod; Bill bana + Bill baaki = Rakam; lines = website. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Fee Register

`register.fee` · group: Registers · Phase 2 · phone: pehli 50 (#15)

1. **Naam:** Fee Register
2. **Pata:** website par: /fee-register → Entries. Pipeline: `GET /api/owner-app/v1/reports/register.fee`. Website ka apna address (jahan se number aata hai): `/api/fee-register/entries`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/register.fee/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Consultant / architect ka har fee bill: fees, GST, kul, TDS katega.
5. **Iraada:** Consultant / architect ka har fee bill: fees, GST, kul, TDS katega.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = aapki sab sites (website jaisa). |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is mahine ki 1 taarikh (website ka 'Is mahine'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `party` | Individual | ek chunna hai | global list `parties` | owner chunta hai | Khaali = sab. |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |
   | `q` | Search in rows | likha hua | — | owner chunta hai | The website's own search box for this table. |

7. **Kya samajhna hai:** Rejected bill jod me nahi (website jaisa).
8. **Global lists aur levels:** levels: Company (tiles) → Fee bill.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `party` (Individual): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company S (Owner): 9/9 check OK; Test company W, wallet (Owner): 8/8 check OK (11 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Report check: tiles = website; Kul aur Fees = bills ka jod; lines = website. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Kiraya Register

`register.kiraya` · group: Registers · Phase 2 · phone: pehli 50 (#13)

1. **Naam:** Kiraya Register
2. **Pata:** website par: /kiraya-register → Istemal. Pipeline: `GET /api/owner-app/v1/reports/register.kiraya`. Website ka apna address (jahan se number aata hai): `/api/kiraya-register/entries`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/register.kiraya/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har kiraya istemal: machine / gaadi, meter, katauti, rakam, bill bana ya baaki.
5. **Iraada:** Har kiraya istemal: machine / gaadi, meter, katauti, rakam, bill bana ya baaki.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = aapki sab sites (website jaisa). |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is mahine ki 1 taarikh (website ka 'Is mahine'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `party` | Individual | ek chunna hai | global list `parties` | owner chunta hai | Khaali = sab. |
   | `billed` | Bill | diye gaye me se ek | `false`, `true` | owner chunta hai | Khaali = sab. |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |
   | `q` | Search in rows | likha hua | — | owner chunta hai | The website's own search box for this table. |

7. **Kya samajhna hai:** Rakam = istemal − katauti.
8. **Global lists aur levels:** levels: Company (tiles) → Istemal.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `party` (Individual): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company S (Owner): 10/10 check OK; Test company W, wallet (Owner): 9/9 check OK (11 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Kuch na ho to 'Is period me koi entry nahi.' Report check: tiles = website; Rakam = live entries ka jod; Bill bana + Bill baaki = Rakam; lines = website. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Trip Register

`register.trip` · group: Registers · Phase 2 · phone: pehli 50 (#14)

1. **Naam:** Trip Register
2. **Pata:** website par: /trip-register → Trips. Pipeline: `GET /api/owner-app/v1/reports/register.trip`. Website ka apna address (jahan se number aata hai): `/api/trip-register/entries`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/register.trip/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har trip: gaadi, kahan se kahan, bhaada, katauti, rakam, bill bana ya baaki.
5. **Iraada:** Har trip: gaadi, kahan se kahan, bhaada, katauti, rakam, bill bana ya baaki.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = aapki sab sites (website jaisa). |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is mahine ki 1 taarikh (website ka 'Is mahine'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `party` | Individual | ek chunna hai | global list `parties` | owner chunta hai | Khaali = sab. |
   | `billed` | Bill | diye gaye me se ek | `false`, `true` | owner chunta hai | Khaali = sab. |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |
   | `q` | Search in rows | likha hua | — | owner chunta hai | The website's own search box for this table. |

7. **Kya samajhna hai:** Rakam = bhaada − katauti.
8. **Global lists aur levels:** levels: Company (tiles) → Trip.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `party` (Individual): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company S (Owner): 10/10 check OK; Test company W, wallet (Owner): 9/9 check OK (11 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Kuch na ho to 'Is period me koi entry nahi.' Report check: tiles = website; Rakam = live entries ka jod; Bill bana + Bill baaki = Rakam; lines = website. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Stock Ledger

`stock-ledger` · group: Registers · Phase 2 · phone: pehli 50 (#20)

1. **Naam:** Stock Ledger
2. **Pata:** website par: /inventory/stock-ledger. Pipeline: `GET /api/owner-app/v1/reports/stock-ledger`. Website ka apna address (jahan se number aata hai): `/api/inventory/stock-ledger-multi`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/stock-ledger/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har item ka aana (GRN, transfer in), jaana (consumed, transfer out) aur bacha: item-wise aur line-wise.
5. **Iraada:** Har item ka aana (GRN, transfer in), jaana (consumed, transfer out) aur bacha: item-wise aur line-wise.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `items` | Items | kai chun sakte hain | global list `items` | owner chunta hai | Khaali = sab items. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = aapki sab sites (website jaisa). |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = shuru se. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `type` | Type | diye gaye me se ek | `grn_receive`, `bill_receive`, `consumption`, `issue`, `transfer_in`, `transfer_out`, `adjustment_plus`, `adjustment_minus`, `opening_stock` | owner chunta hai | Khaali = sab. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Opening + In − Out = Closing (har item). Balance = us item ka chalta bacha (website jaisa).
8. **Global lists aur levels:** levels: Company (tiles) → Item → Ledger line.
   - `items` (Items): global list `items` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company S (Owner): 5/5 check OK; Test company W, wallet (Owner): 5/5 check OK (11 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Kuch na ho to 'Is filter me koi stock entry nahi.' Report check: entries = website; har item opening + in − out = closing. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Other Expenses (Total Expense)

`register.other-expenses` · group: Registers · Phase 2 · phone: Aur kaam ki reports (#79)

1. **Naam:** Other Expenses (Total Expense)
2. **Pata:** website par: /reports/detailed → Other Expenses. Pipeline: `GET /api/owner-app/v1/reports/register.other-expenses`. Website ka apna address (jahan se number aata hai): `/api/detailed-reports/total-expense`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/register.other-expenses/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Website ki Detailed Reports → Other Expenses: wahi entries, wahi jod.
5. **Iraada:** Website ki Detailed Reports → Other Expenses: wahi entries, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = aapki sab sites (website jaisa). |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ki 1 April (website ka 'This FY'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `checked` | Checking | diye gaye me se ek | `checked`, `unchecked` | owner chunta hai | Khaali = sab (website ka 'all'). |
   | `expense_types` | Expense types | kai chun sakte hain | `supplier_bills`, `payments`, `daily_kharch`, `salary`, `wallet`, `commission`, `bg_charges`, `government`, `fd_loss`, `interest` | owner chunta hai | Khaali = sab. |
   | `keyword` | Search | likha hua | — | owner chunta hai | Website ka apna search box (number, party, remarks). |
   | `amount_min` | Amount from | number | — | owner chunta hai |  |
   | `amount_max` | Amount up to | number | — | owner chunta hai |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Card wale tab: har entry ek line (nayi upar). Report-screen wale tab (Loans, FD / BG, Other Expenses): website ke tiles aur tables.
8. **Global lists aur levels:** levels: Company (tiles) → Entry.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to 'Is filter me kuch nahi.' Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Roznamcha Register

`register.roznamcha` · group: Registers · Phase 2 · phone: Aur kaam ki reports (#77)

1. **Naam:** Roznamcha Register
2. **Pata:** website par: /reports/detailed → Roznamcha. Pipeline: `GET /api/owner-app/v1/reports/register.roznamcha`. Website ka apna address (jahan se number aata hai): `/api/detailed-reports/roznamcha`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/register.roznamcha/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Website ki Detailed Reports → Roznamcha: wahi entries, wahi jod.
5. **Iraada:** Website ki Detailed Reports → Roznamcha: wahi entries, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = aapki sab sites (website jaisa). |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ki 1 April (website ka 'This FY'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `categories` | Categories | kai chun sakte hain | global list `roznamcha-categories` | owner chunta hai | Khaali = sab. |
   | `keyword` | Search | likha hua | — | owner chunta hai | Website ka apna search box (number, party, remarks). |
   | `amount_min` | Amount from | number | — | owner chunta hai |  |
   | `amount_max` | Amount up to | number | — | owner chunta hai |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Card wale tab: har entry ek line (nayi upar). Report-screen wale tab (Loans, FD / BG, Other Expenses): website ke tiles aur tables.
8. **Global lists aur levels:** levels: Company (tiles) → Entry.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `categories` (Categories): global list `roznamcha-categories` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to 'Is filter me kuch nahi.' Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Salary Payments Register

`register.salary-payments` · group: Registers · Phase 2 · phone: दिखाओ: `salary.payment-status`

1. **Naam:** Salary Payments Register
2. **Pata:** website par: /reports/detailed → Salary Payments. Pipeline: `GET /api/owner-app/v1/reports/register.salary-payments`. Website ka apna address (jahan se number aata hai): `/api/detailed-reports/salary-payments`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/register.salary-payments/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Website ki Detailed Reports → Salary Payments: wahi entries, wahi jod.
5. **Iraada:** Website ki Detailed Reports → Salary Payments: wahi entries, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = aapki sab sites (website jaisa). |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ki 1 April (website ka 'This FY'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `staff` | Staff | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Website ki staff list (`/api/detailed-reports/filter-options/staff`). |
   | `month` | Salary month | likha hua | — | owner chunta hai | YYYY-MM. |
   | `modes` | Payment mode | kai chun sakte hain | `cash`, `bank`, `upi`, `cheque`, `neft`, `rtgs` | owner chunta hai | Khaali = sab. |
   | `keyword` | Search | likha hua | — | owner chunta hai | Website ka apna search box (number, party, remarks). |
   | `amount_min` | Amount from | number | — | owner chunta hai |  |
   | `amount_max` | Amount up to | number | — | owner chunta hai |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Card wale tab: har entry ek line (nayi upar). Report-screen wale tab (Loans, FD / BG, Other Expenses): website ke tiles aur tables.
8. **Global lists aur levels:** levels: Company (tiles) → Entry.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `staff` (Staff): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to 'Is filter me kuch nahi.' Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### P2 Deals Register

`register.p2-deals` · group: Registers · Phase 2 · phone: Aur kaam ki reports (#80)

1. **Naam:** P2 Deals Register
2. **Pata:** website par: /reports/detailed → P2 Deals. Pipeline: `GET /api/owner-app/v1/reports/register.p2-deals`. Website ka apna address (jahan se number aata hai): `/api/detailed-reports/p2-deals`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/register.p2-deals/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Website ki Detailed Reports → P2 Deals: wahi entries, wahi jod.
5. **Iraada:** Website ki Detailed Reports → P2 Deals: wahi entries, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = aapki sab sites (website jaisa). |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ki 1 April (website ka 'This FY'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `view` | Show | diye gaye me se ek | `deals`, `receipts`, `expenses` | owner chunta hai | Khaali = Deals. |
   | `parties` | Individuals | kai chun sakte hain | global list `parties` | owner chunta hai | Khaali = sab. |
   | `statuses` | Status | kai chun sakte hain | `OPEN`, `CLOSED`, `CANCELLED` | owner chunta hai | Khaali = sab. |
   | `keyword` | Search | likha hua | — | owner chunta hai | Website ka apna search box (number, party, remarks). |
   | `amount_min` | Amount from | number | — | owner chunta hai |  |
   | `amount_max` | Amount up to | number | — | owner chunta hai |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Card wale tab: har entry ek line (nayi upar). Report-screen wale tab (Loans, FD / BG, Other Expenses): website ke tiles aur tables.
8. **Global lists aur levels:** levels: Company (tiles) → Entry.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `parties` (Individuals): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to 'Is filter me kuch nahi.' Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Loans Register

`register.loans` · group: Registers · Phase 2 · phone: दिखाओ: `loan-interest`

1. **Naam:** Loans Register
2. **Pata:** website par: /reports/detailed → Loans. Pipeline: `GET /api/owner-app/v1/reports/register.loans`. Website ka apna address (jahan se number aata hai): `/api/detailed-reports/loans`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/register.loans/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Website ki Detailed Reports → Loans: wahi entries, wahi jod.
5. **Iraada:** Website ki Detailed Reports → Loans: wahi entries, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = aapki sab sites (website jaisa). |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ki 1 April (website ka 'This FY'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `view` | Show | diye gaye me se ek | `loans`, `disbursements`, `payments`, `schedule` | owner chunta hai | Khaali = Loan Master. |
   | `statuses` | Status | kai chun sakte hain | `active`, `closed` | owner chunta hai | Khaali = sab. |
   | `keyword` | Search | likha hua | — | owner chunta hai | Website ka apna search box (number, party, remarks). |
   | `amount_min` | Amount from | number | — | owner chunta hai |  |
   | `amount_max` | Amount up to | number | — | owner chunta hai |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Card wale tab: har entry ek line (nayi upar). Report-screen wale tab (Loans, FD / BG, Other Expenses): website ke tiles aur tables.
8. **Global lists aur levels:** levels: Company (tiles) → Entry.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to 'Is filter me kuch nahi.' Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### FD & BG Register

`register.fd-bg` · group: Registers · Phase 2 · phone: Aur kaam ki reports (#81)

1. **Naam:** FD & BG Register
2. **Pata:** website par: /reports/detailed → FD / BG. Pipeline: `GET /api/owner-app/v1/reports/register.fd-bg`. Website ka apna address (jahan se number aata hai): `/api/detailed-reports/fd-bg`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/register.fd-bg/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Website ki Detailed Reports → FD / BG: wahi entries, wahi jod.
5. **Iraada:** Website ki Detailed Reports → FD / BG: wahi entries, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = aapki sab sites (website jaisa). |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ki 1 April (website ka 'This FY'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `instrument` | Type | diye gaye me se ek | `all`, `fd`, `bg` | owner chunta hai | Khaali = FD + BG (All). |
   | `statuses` | Status | kai chun sakte hain | `ACTIVE`, `MATURED`, `CLOSED`, `EXPIRED`, `ENCASHED` | owner chunta hai | Khaali = sab. |
   | `keyword` | Search | likha hua | — | owner chunta hai | Website ka apna search box (number, party, remarks). |
   | `amount_min` | Amount from | number | — | owner chunta hai |  |
   | `amount_max` | Amount up to | number | — | owner chunta hai |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Card wale tab: har entry ek line (nayi upar). Report-screen wale tab (Loans, FD / BG, Other Expenses): website ke tiles aur tables.
8. **Global lists aur levels:** levels: Company (tiles) → Entry.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to 'Is filter me kuch nahi.' Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Inventory Transactions Register

`register.inventory-transactions` · group: Registers · Phase 2 · phone: Aur kaam ki reports (#97)

1. **Naam:** Inventory Transactions Register
2. **Pata:** website par: /reports/detailed → Inventory Transactions. Pipeline: `GET /api/owner-app/v1/reports/register.inventory-transactions`. Website ka apna address (jahan se number aata hai): `/api/detailed-reports/inventory-transactions`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/register.inventory-transactions/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Website ki Detailed Reports → Inventory Transactions: wahi entries, wahi jod.
5. **Iraada:** Website ki Detailed Reports → Inventory Transactions: wahi entries, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = aapki sab sites (website jaisa). |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ki 1 April (website ka 'This FY'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `items` | Items | kai chun sakte hain | global list `items` | owner chunta hai | Khaali = sab. |
   | `txn_types` | Transaction types | kai chun sakte hain | `GRN`, `Consumption`, `Transfer`, `Adjustment` | owner chunta hai | Khaali = sab. |
   | `keyword` | Search | likha hua | — | owner chunta hai | Website ka apna search box (number, party, remarks). |
   | `amount_min` | Amount from | number | — | owner chunta hai |  |
   | `amount_max` | Amount up to | number | — | owner chunta hai |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Card wale tab: har entry ek line (nayi upar). Report-screen wale tab (Loans, FD / BG, Other Expenses): website ke tiles aur tables.
8. **Global lists aur levels:** levels: Company (tiles) → Entry.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `items` (Items): global list `items` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to 'Is filter me kuch nahi.' Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## Expense Reports

### Total Expense Summary

`expense.summary` · group: Expense Reports · Phase 2 · phone: pehli 50 (#48)

1. **Naam:** Total Expense Summary
2. **Pata:** website par: /reports/expenses → Total Expense Summary. Pipeline: `GET /api/owner-app/v1/reports/expense.summary`. Website ka apna address (jahan se number aata hai): `/api/expense-reports/summary`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Dated source cost · cash movements separate — website ki 'Expense Reports' report, wahi figures.
5. **Iraada:** Website ki Total Expense Summary phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `categories` | Categories | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Website ki Categories (naam), catalog se. |
   | `party` | Party | ek chunna hai | global list `parties` | owner chunta hai |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `checked_status` | Check Status | diye gaye me se ek | `checked`, `unchecked` | owner chunta hai |  |
   | `amount_min` | Amount Min | number | — | owner chunta hai |  |
   | `amount_max` | Amount Max | number | — | owner chunta hai |  |
   | `keyword` | Keyword | likha hua | — | owner chunta hai | Website ka Keyword dabba (server par dhoondhta hai). |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `categories` (Categories): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
   - `party` (Party): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Site-wise Comparison

`expense.by-site` · group: Expense Reports · Phase 2 · phone: दिखाओ: `expense.summary`

1. **Naam:** Site-wise Comparison
2. **Pata:** website par: /reports/expenses → Site-wise Comparison. Pipeline: `GET /api/owner-app/v1/reports/expense.by-site`. Website ka apna address (jahan se number aata hai): `/api/expense-reports/by-site`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/expense.by-site/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Dated source cost · cash movements separate — website ki 'Expense Reports' report, wahi figures.
5. **Iraada:** Website ki Site-wise Comparison phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `categories` | Categories | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Website ki Categories (naam), catalog se. |
   | `party` | Party | ek chunna hai | global list `parties` | owner chunta hai |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `checked_status` | Check Status | diye gaye me se ek | `checked`, `unchecked` | owner chunta hai |  |
   | `amount_min` | Amount Min | number | — | owner chunta hai |  |
   | `amount_max` | Amount Max | number | — | owner chunta hai |  |
   | `keyword` | Keyword | likha hua | — | owner chunta hai | Website ka Keyword dabba (server par dhoondhta hai). |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `categories` (Categories): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
   - `party` (Party): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Category Breakdown

`expense.by-category` · group: Expense Reports · Phase 2 · phone: दिखाओ: `expense.summary`

1. **Naam:** Category Breakdown
2. **Pata:** website par: /reports/expenses → Category Breakdown. Pipeline: `GET /api/owner-app/v1/reports/expense.by-category`. Website ka apna address (jahan se number aata hai): `/api/expense-reports/by-category`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/expense.by-category/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Dated source cost · cash movements separate — website ki 'Expense Reports' report, wahi figures.
5. **Iraada:** Website ki Category Breakdown phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `categories` | Categories | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Website ki Categories (naam), catalog se. |
   | `party` | Party | ek chunna hai | global list `parties` | owner chunta hai |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `checked_status` | Check Status | diye gaye me se ek | `checked`, `unchecked` | owner chunta hai |  |
   | `amount_min` | Amount Min | number | — | owner chunta hai |  |
   | `amount_max` | Amount Max | number | — | owner chunta hai |  |
   | `keyword` | Keyword | likha hua | — | owner chunta hai | Website ka Keyword dabba (server par dhoondhta hai). |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `categories` (Categories): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
   - `party` (Party): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Monthly Trend

`expense.monthly-trend` · group: Expense Reports · Phase 2 · phone: दिखाओ: `expense.summary`

1. **Naam:** Monthly Trend
2. **Pata:** website par: /reports/expenses → Monthly Trend. Pipeline: `GET /api/owner-app/v1/reports/expense.monthly-trend`. Website ka apna address (jahan se number aata hai): `/api/expense-reports/monthly-trend`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/expense.monthly-trend/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Dated source cost · cash movements separate — website ki 'Expense Reports' report, wahi figures.
5. **Iraada:** Website ki Monthly Trend phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `categories` | Categories | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Website ki Categories (naam), catalog se. |
   | `party` | Party | ek chunna hai | global list `parties` | owner chunta hai |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `checked_status` | Check Status | diye gaye me se ek | `checked`, `unchecked` | owner chunta hai |  |
   | `amount_min` | Amount Min | number | — | owner chunta hai |  |
   | `amount_max` | Amount Max | number | — | owner chunta hai |  |
   | `keyword` | Keyword | likha hua | — | owner chunta hai | Website ka Keyword dabba (server par dhoondhta hai). |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `categories` (Categories): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
   - `party` (Party): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Cash vs Accrual Split

`expense.cash-vs-accrual` · group: Expense Reports · Phase 2 · phone: दिखाओ: `expense.summary`

1. **Naam:** Cash vs Accrual Split
2. **Pata:** website par: /reports/expenses → Cash vs Accrual Split. Pipeline: `GET /api/owner-app/v1/reports/expense.cash-vs-accrual`. Website ka apna address (jahan se number aata hai): `/api/expense-reports/cash-vs-accrual`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/expense.cash-vs-accrual/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Dated source cost · cash movements separate — website ki 'Expense Reports' report, wahi figures.
5. **Iraada:** Website ki Cash vs Accrual Split phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `categories` | Categories | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Website ki Categories (naam), catalog se. |
   | `party` | Party | ek chunna hai | global list `parties` | owner chunta hai |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `checked_status` | Check Status | diye gaye me se ek | `checked`, `unchecked` | owner chunta hai |  |
   | `amount_min` | Amount Min | number | — | owner chunta hai |  |
   | `amount_max` | Amount Max | number | — | owner chunta hai |  |
   | `keyword` | Keyword | likha hua | — | owner chunta hai | Website ka Keyword dabba (server par dhoondhta hai). |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `categories` (Categories): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
   - `party` (Party): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Top Expenses

`expense.top-expenses` · group: Expense Reports · Phase 2 · phone: दिखाओ: `expense.summary`

1. **Naam:** Top Expenses
2. **Pata:** website par: /reports/expenses → Top Expenses. Pipeline: `GET /api/owner-app/v1/reports/expense.top-expenses`. Website ka apna address (jahan se number aata hai): `/api/expense-reports/top-expenses`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/expense.top-expenses/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Dated source cost · cash movements separate — website ki 'Expense Reports' report, wahi figures.
5. **Iraada:** Website ki Top Expenses phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `categories` | Categories | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Website ki Categories (naam), catalog se. |
   | `party` | Party | ek chunna hai | global list `parties` | owner chunta hai |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `checked_status` | Check Status | diye gaye me se ek | `checked`, `unchecked` | owner chunta hai |  |
   | `amount_min` | Amount Min | number | — | owner chunta hai |  |
   | `amount_max` | Amount Max | number | — | owner chunta hai |  |
   | `keyword` | Keyword | likha hua | — | owner chunta hai | Website ka Keyword dabba (server par dhoondhta hai). |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `categories` (Categories): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
   - `party` (Party): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Party-wise Expense

`expense.by-party` · group: Expense Reports · Phase 2 · phone: दिखाओ: `expense.summary`

1. **Naam:** Party-wise Expense
2. **Pata:** website par: /reports/expenses → Party-wise Expense. Pipeline: `GET /api/owner-app/v1/reports/expense.by-party`. Website ka apna address (jahan se number aata hai): `/api/expense-reports/by-party`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/expense.by-party/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Dated source cost · cash movements separate — website ki 'Expense Reports' report, wahi figures.
5. **Iraada:** Website ki Party-wise Expense phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `categories` | Categories | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Website ki Categories (naam), catalog se. |
   | `party` | Party | ek chunna hai | global list `parties` | owner chunta hai |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `checked_status` | Check Status | diye gaye me se ek | `checked`, `unchecked` | owner chunta hai |  |
   | `amount_min` | Amount Min | number | — | owner chunta hai |  |
   | `amount_max` | Amount Max | number | — | owner chunta hai |  |
   | `keyword` | Keyword | likha hua | — | owner chunta hai | Website ka Keyword dabba (server par dhoondhta hai). |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `categories` (Categories): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
   - `party` (Party): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Verification Status

`expense.checking-status` · group: Expense Reports · Phase 2 · phone: दिखाओ: `expense.summary`

1. **Naam:** Verification Status
2. **Pata:** website par: /reports/expenses → Verification Status. Pipeline: `GET /api/owner-app/v1/reports/expense.checking-status`. Website ka apna address (jahan se number aata hai): `/api/expense-reports/checking-status`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/expense.checking-status/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Dated source cost · cash movements separate — website ki 'Expense Reports' report, wahi figures.
5. **Iraada:** Website ki Verification Status phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `categories` | Categories | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Website ki Categories (naam), catalog se. |
   | `party` | Party | ek chunna hai | global list `parties` | owner chunta hai |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `checked_status` | Check Status | diye gaye me se ek | `checked`, `unchecked` | owner chunta hai |  |
   | `amount_min` | Amount Min | number | — | owner chunta hai |  |
   | `amount_max` | Amount Max | number | — | owner chunta hai |  |
   | `keyword` | Keyword | likha hua | — | owner chunta hai | Website ka Keyword dabba (server par dhoondhta hai). |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `categories` (Categories): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
   - `party` (Party): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Daily Report

`expense.daily` · group: Expense Reports · Phase 2 · phone: दिखाओ: `expense.summary`

1. **Naam:** Daily Report
2. **Pata:** website par: /reports/expenses → Daily Report. Pipeline: `GET /api/owner-app/v1/reports/expense.daily`. Website ka apna address (jahan se number aata hai): `/api/expense-reports/daily`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/expense.daily/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Dated source cost · cash movements separate — website ki 'Expense Reports' report, wahi figures.
5. **Iraada:** Website ki Daily Report phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `categories` | Categories | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Website ki Categories (naam), catalog se. |
   | `party` | Party | ek chunna hai | global list `parties` | owner chunta hai |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `checked_status` | Check Status | diye gaye me se ek | `checked`, `unchecked` | owner chunta hai |  |
   | `amount_min` | Amount Min | number | — | owner chunta hai |  |
   | `amount_max` | Amount Max | number | — | owner chunta hai |  |
   | `keyword` | Keyword | likha hua | — | owner chunta hai | Website ka Keyword dabba (server par dhoondhta hai). |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `categories` (Categories): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
   - `party` (Party): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## Inventory Reports

### Stock Valuation

`inventory.valuation` · group: Inventory Reports · Phase 2 · phone: दिखाओ: `real-stock-status`

1. **Naam:** Stock Valuation
2. **Pata:** website par: /reports/inventory → Stock Valuation. Pipeline: `GET /api/owner-app/v1/reports/inventory.valuation`. Website ka apna address (jahan se number aata hai): `/api/inventory-reports/valuation`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/inventory.valuation/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Quantity and carrying value of every site/item position as of the end date — website ki 'Inventory Reports' report, wahi figures.
5. **Iraada:** Website ki Stock Valuation phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `items` | Items | kai chun sakte hain | global list `items` | owner chunta hai |  |
   | `parties` | Suppliers | kai chun sakte hain | global list `parties` | owner chunta hai |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `amount_min` | Closing Value Min | number | — | owner chunta hai |  |
   | `amount_max` | Closing Value Max | number | — | owner chunta hai |  |
   | `keyword` | Item / Keyword | likha hua | — | owner chunta hai | Website ka 'Search item...' dabba. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `items` (Items): global list `items` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `parties` (Suppliers): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Stock Movement

`inventory.movement` · group: Inventory Reports · Phase 2 · phone: Aur kaam ki reports (#98)

1. **Naam:** Stock Movement
2. **Pata:** website par: /reports/inventory → Stock Movement. Pipeline: `GET /api/owner-app/v1/reports/inventory.movement`. Website ka apna address (jahan se number aata hai): `/api/inventory-reports/movement`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/inventory.movement/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Every dated stock document in the period: receipts, issues, transfers, adjustments — website ki 'Inventory Reports' report, wahi figures.
5. **Iraada:** Website ki Stock Movement phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `items` | Items | kai chun sakte hain | global list `items` | owner chunta hai |  |
   | `parties` | Suppliers | kai chun sakte hain | global list `parties` | owner chunta hai |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `amount_min` | Closing Value Min | number | — | owner chunta hai |  |
   | `amount_max` | Closing Value Max | number | — | owner chunta hai |  |
   | `keyword` | Item / Keyword | likha hua | — | owner chunta hai | Website ka 'Search item...' dabba. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `items` (Items): global list `items` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `parties` (Suppliers): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Low Stock Alert

`inventory.low-stock` · group: Inventory Reports · Phase 2 · phone: Naye reports (#58, Important)

1. **Naam:** Low Stock Alert
2. **Pata:** website par: /reports/inventory → Low Stock Alert. Pipeline: `GET /api/owner-app/v1/reports/inventory.low-stock`. Website ka apna address (jahan se number aata hai): `/api/inventory-reports/low-stock`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/inventory.low-stock/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Positions at zero, below reorder level, or negative — website ki 'Inventory Reports' report, wahi figures.
5. **Iraada:** Website ki Low Stock Alert phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `items` | Items | kai chun sakte hain | global list `items` | owner chunta hai |  |
   | `parties` | Suppliers | kai chun sakte hain | global list `parties` | owner chunta hai |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `amount_min` | Closing Value Min | number | — | owner chunta hai |  |
   | `amount_max` | Closing Value Max | number | — | owner chunta hai |  |
   | `keyword` | Item / Keyword | likha hua | — | owner chunta hai | Website ka 'Search item...' dabba. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `items` (Items): global list `items` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `parties` (Suppliers): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Item-wise Summary

`inventory.by-item` · group: Inventory Reports · Phase 2 · phone: baad me

1. **Naam:** Item-wise Summary
2. **Pata:** website par: /reports/inventory → Item-wise Summary. Pipeline: `GET /api/owner-app/v1/reports/inventory.by-item`. Website ka apna address (jahan se number aata hai): `/api/inventory-reports/by-item`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Each item across sites, with stock in transit — website ki 'Inventory Reports' report, wahi figures.
5. **Iraada:** Website ki Item-wise Summary phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `items` | Items | kai chun sakte hain | global list `items` | owner chunta hai |  |
   | `parties` | Suppliers | kai chun sakte hain | global list `parties` | owner chunta hai |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `amount_min` | Closing Value Min | number | — | owner chunta hai |  |
   | `amount_max` | Closing Value Max | number | — | owner chunta hai |  |
   | `keyword` | Item / Keyword | likha hua | — | owner chunta hai | Website ka 'Search item...' dabba. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `items` (Items): global list `items` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `parties` (Suppliers): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Site-wise Distribution

`inventory.by-site` · group: Inventory Reports · Phase 2 · phone: Aur kaam ki reports (#99)

1. **Naam:** Site-wise Distribution
2. **Pata:** website par: /reports/inventory → Site-wise Distribution. Pipeline: `GET /api/owner-app/v1/reports/inventory.by-site`. Website ka apna address (jahan se number aata hai): `/api/inventory-reports/by-site`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/inventory.by-site/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Stock value held at each site, with transit in/out — website ki 'Inventory Reports' report, wahi figures.
5. **Iraada:** Website ki Site-wise Distribution phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `items` | Items | kai chun sakte hain | global list `items` | owner chunta hai |  |
   | `parties` | Suppliers | kai chun sakte hain | global list `parties` | owner chunta hai |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `amount_min` | Closing Value Min | number | — | owner chunta hai |  |
   | `amount_max` | Closing Value Max | number | — | owner chunta hai |  |
   | `keyword` | Item / Keyword | likha hua | — | owner chunta hai | Website ka 'Search item...' dabba. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `items` (Items): global list `items` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `parties` (Suppliers): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Rate History

`inventory.rate-history` · group: Inventory Reports · Phase 2 · phone: Aur kaam ki reports (#100)

1. **Naam:** Rate History
2. **Pata:** website par: /reports/inventory → Rate History. Pipeline: `GET /api/owner-app/v1/reports/inventory.rate-history`. Website ka apna address (jahan se number aata hai): `/api/inventory-reports/rate-history`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/inventory.rate-history/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Supplier receipt rates per item: lowest, highest, weighted and latest — website ki 'Inventory Reports' report, wahi figures.
5. **Iraada:** Website ki Rate History phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `items` | Items | kai chun sakte hain | global list `items` | owner chunta hai |  |
   | `parties` | Suppliers | kai chun sakte hain | global list `parties` | owner chunta hai |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `amount_min` | Closing Value Min | number | — | owner chunta hai |  |
   | `amount_max` | Closing Value Max | number | — | owner chunta hai |  |
   | `keyword` | Item / Keyword | likha hua | — | owner chunta hai | Website ka 'Search item...' dabba. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `items` (Items): global list `items` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `parties` (Suppliers): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Supplier Purchase

`inventory.supplier-purchase` · group: Inventory Reports · Phase 2 · phone: baad me

1. **Naam:** Supplier Purchase
2. **Pata:** website par: /reports/inventory → Supplier Purchase. Pipeline: `GET /api/owner-app/v1/reports/inventory.supplier-purchase`. Website ka apna address (jahan se number aata hai): `/api/inventory-reports/supplier-purchase`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Stock value received from each supplier — website ki 'Inventory Reports' report, wahi figures.
5. **Iraada:** Website ki Supplier Purchase phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `items` | Items | kai chun sakte hain | global list `items` | owner chunta hai |  |
   | `parties` | Suppliers | kai chun sakte hain | global list `parties` | owner chunta hai |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `amount_min` | Closing Value Min | number | — | owner chunta hai |  |
   | `amount_max` | Closing Value Max | number | — | owner chunta hai |  |
   | `keyword` | Item / Keyword | likha hua | — | owner chunta hai | Website ka 'Search item...' dabba. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `items` (Items): global list `items` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `parties` (Suppliers): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Consumption Analysis

`inventory.consumption` · group: Inventory Reports · Phase 2 · phone: Aur kaam ki reports (#101)

1. **Naam:** Consumption Analysis
2. **Pata:** website par: /reports/inventory → Consumption Analysis. Pipeline: `GET /api/owner-app/v1/reports/inventory.consumption`. Website ka apna address (jahan se number aata hai): `/api/inventory-reports/consumption`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/inventory.consumption/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Material issued, returned unused and net used per site/item — website ki 'Inventory Reports' report, wahi figures.
5. **Iraada:** Website ki Consumption Analysis phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `items` | Items | kai chun sakte hain | global list `items` | owner chunta hai |  |
   | `parties` | Suppliers | kai chun sakte hain | global list `parties` | owner chunta hai |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `amount_min` | Closing Value Min | number | — | owner chunta hai |  |
   | `amount_max` | Closing Value Max | number | — | owner chunta hai |  |
   | `keyword` | Item / Keyword | likha hua | — | owner chunta hai | Website ka 'Search item...' dabba. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `items` (Items): global list `items` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `parties` (Suppliers): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Dead Stock

`inventory.dead-stock` · group: Inventory Reports · Phase 2 · phone: Aur kaam ki reports (#102)

1. **Naam:** Dead Stock
2. **Pata:** website par: /reports/inventory → Dead Stock. Pipeline: `GET /api/owner-app/v1/reports/inventory.dead-stock`. Website ka apna address (jahan se number aata hai): `/api/inventory-reports/dead-stock`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/inventory.dead-stock/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Stock in hand with no movement for the chosen days — website ki 'Inventory Reports' report, wahi figures.
5. **Iraada:** Website ki Dead Stock phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `items` | Items | kai chun sakte hain | global list `items` | owner chunta hai |  |
   | `parties` | Suppliers | kai chun sakte hain | global list `parties` | owner chunta hai |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `amount_min` | Closing Value Min | number | — | owner chunta hai |  |
   | `amount_max` | Closing Value Max | number | — | owner chunta hai |  |
   | `keyword` | Item / Keyword | likha hua | — | owner chunta hai | Website ka 'Search item...' dabba. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `items` (Items): global list `items` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `parties` (Suppliers): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Transfer Summary

`inventory.transfers` · group: Inventory Reports · Phase 2 · phone: baad me

1. **Naam:** Transfer Summary
2. **Pata:** website par: /reports/inventory → Transfer Summary. Pipeline: `GET /api/owner-app/v1/reports/inventory.transfers`. Website ka apna address (jahan se number aata hai): `/api/inventory-reports/transfers`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Site-to-site material transfers with transit — website ki 'Inventory Reports' report, wahi figures.
5. **Iraada:** Website ki Transfer Summary phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `items` | Items | kai chun sakte hain | global list `items` | owner chunta hai |  |
   | `parties` | Suppliers | kai chun sakte hain | global list `parties` | owner chunta hai |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `amount_min` | Closing Value Min | number | — | owner chunta hai |  |
   | `amount_max` | Closing Value Max | number | — | owner chunta hai |  |
   | `keyword` | Item / Keyword | likha hua | — | owner chunta hai | Website ka 'Search item...' dabba. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `items` (Items): global list `items` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `parties` (Suppliers): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## Site to Site Reports

### Transfer Summary

`transfer.summary` · group: Site to Site Reports · Phase 2 · phone: baad me

1. **Naam:** Transfer Summary
2. **Pata:** website par: /reports/site-transfers → Transfer Summary. Pipeline: `GET /api/owner-app/v1/reports/transfer.summary`. Website ka apna address (jahan se number aata hai): `/api/site-transfer-reports/summary`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Sent, received, returned and still on the road — website ki 'Site to Site Reports' report, wahi figures.
5. **Iraada:** Website ki Transfer Summary phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `checked_status` | Status | diye gaye me se ek | `pending`, `in_transit`, `received`, `cancelled` | owner chunta hai |  |
   | `keyword` | Keyword | likha hua | — | owner chunta hai | Transfer no ya site. |
   | `source_sites` | From sites | kai chun sakte hain | global list `sites` | app khud bhejta hai (tap se) |  |
   | `dest_sites` | To sites | kai chun sakte hain | global list `sites` | app khud bhejta hai (tap se) |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### In Transit

`transfer.in-transit` · group: Site to Site Reports · Phase 2 · phone: Naye reports (#73)

1. **Naam:** In Transit
2. **Pata:** website par: /reports/site-transfers → In Transit. Pipeline: `GET /api/owner-app/v1/reports/transfer.in-transit`. Website ka apna address (jahan se number aata hai): `/api/site-transfer-reports/in-transit`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/transfer.in-transit/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Goods dispatched but not yet received — website ki 'Site to Site Reports' report, wahi figures.
5. **Iraada:** Website ki In Transit phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `checked_status` | Status | diye gaye me se ek | `pending`, `in_transit`, `received`, `cancelled` | owner chunta hai |  |
   | `keyword` | Keyword | likha hua | — | owner chunta hai | Transfer no ya site. |
   | `source_sites` | From sites | kai chun sakte hain | global list `sites` | app khud bhejta hai (tap se) |  |
   | `dest_sites` | To sites | kai chun sakte hain | global list `sites` | app khud bhejta hai (tap se) |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### By Source Site

`transfer.by-source` · group: Site to Site Reports · Phase 2 · phone: baad me

1. **Naam:** By Source Site
2. **Pata:** website par: /reports/site-transfers → By Source Site. Pipeline: `GET /api/owner-app/v1/reports/transfer.by-source`. Website ka apna address (jahan se number aata hai): `/api/site-transfer-reports/by-source`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** What each site sent out — website ki 'Site to Site Reports' report, wahi figures.
5. **Iraada:** Website ki By Source Site phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `checked_status` | Status | diye gaye me se ek | `pending`, `in_transit`, `received`, `cancelled` | owner chunta hai |  |
   | `keyword` | Keyword | likha hua | — | owner chunta hai | Transfer no ya site. |
   | `source_sites` | From sites | kai chun sakte hain | global list `sites` | app khud bhejta hai (tap se) |  |
   | `dest_sites` | To sites | kai chun sakte hain | global list `sites` | app khud bhejta hai (tap se) |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### By Destination Site

`transfer.by-destination` · group: Site to Site Reports · Phase 2 · phone: baad me

1. **Naam:** By Destination Site
2. **Pata:** website par: /reports/site-transfers → By Destination Site. Pipeline: `GET /api/owner-app/v1/reports/transfer.by-destination`. Website ka apna address (jahan se number aata hai): `/api/site-transfer-reports/by-destination`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** What each site received — website ki 'Site to Site Reports' report, wahi figures.
5. **Iraada:** Website ki By Destination Site phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `checked_status` | Status | diye gaye me se ek | `pending`, `in_transit`, `received`, `cancelled` | owner chunta hai |  |
   | `keyword` | Keyword | likha hua | — | owner chunta hai | Transfer no ya site. |
   | `source_sites` | From sites | kai chun sakte hain | global list `sites` | app khud bhejta hai (tap se) |  |
   | `dest_sites` | To sites | kai chun sakte hain | global list `sites` | app khud bhejta hai (tap se) |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Item-wise Transfers

`transfer.by-item` · group: Site to Site Reports · Phase 2 · phone: baad me

1. **Naam:** Item-wise Transfers
2. **Pata:** website par: /reports/site-transfers → Item-wise Transfers. Pipeline: `GET /api/owner-app/v1/reports/transfer.by-item`. Website ka apna address (jahan se number aata hai): `/api/site-transfer-reports/by-item`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Quantity and value per item and unit — website ki 'Site to Site Reports' report, wahi figures.
5. **Iraada:** Website ki Item-wise Transfers phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `checked_status` | Status | diye gaye me se ek | `pending`, `in_transit`, `received`, `cancelled` | owner chunta hai |  |
   | `keyword` | Keyword | likha hua | — | owner chunta hai | Transfer no ya site. |
   | `source_sites` | From sites | kai chun sakte hain | global list `sites` | app khud bhejta hai (tap se) |  |
   | `dest_sites` | To sites | kai chun sakte hain | global list `sites` | app khud bhejta hai (tap se) |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Transfer Register

`transfer.register` · group: Site to Site Reports · Phase 2 · phone: baad me

1. **Naam:** Transfer Register
2. **Pata:** website par: /reports/site-transfers → Transfer Register. Pipeline: `GET /api/owner-app/v1/reports/transfer.register`. Website ka apna address (jahan se number aata hai): `/api/site-transfer-reports/register`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Every transfer with its dated movements — website ki 'Site to Site Reports' report, wahi figures.
5. **Iraada:** Website ki Transfer Register phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `checked_status` | Status | diye gaye me se ek | `pending`, `in_transit`, `received`, `cancelled` | owner chunta hai |  |
   | `keyword` | Keyword | likha hua | — | owner chunta hai | Transfer no ya site. |
   | `source_sites` | From sites | kai chun sakte hain | global list `sites` | app khud bhejta hai (tap se) |  |
   | `dest_sites` | To sites | kai chun sakte hain | global list `sites` | app khud bhejta hai (tap se) |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Value Impact

`transfer.value-impact` · group: Site to Site Reports · Phase 2 · phone: baad me

1. **Naam:** Value Impact
2. **Pata:** website par: /reports/site-transfers → Value Impact. Pipeline: `GET /api/owner-app/v1/reports/transfer.value-impact`. Website ka apna address (jahan se number aata hai): `/api/site-transfer-reports/value-impact`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Stock value each site gained or lost; company total stays zero — website ki 'Site to Site Reports' report, wahi figures.
5. **Iraada:** Website ki Value Impact phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `checked_status` | Status | diye gaye me se ek | `pending`, `in_transit`, `received`, `cancelled` | owner chunta hai |  |
   | `keyword` | Keyword | likha hua | — | owner chunta hai | Transfer no ya site. |
   | `source_sites` | From sites | kai chun sakte hain | global list `sites` | app khud bhejta hai (tap se) |  |
   | `dest_sites` | To sites | kai chun sakte hain | global list `sites` | app khud bhejta hai (tap se) |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Warehouse Movement

`transfer.warehouse-movement` · group: Site to Site Reports · Phase 2 · phone: baad me

1. **Naam:** Warehouse Movement
2. **Pata:** website par: /reports/site-transfers → Warehouse Movement. Pipeline: `GET /api/owner-app/v1/reports/transfer.warehouse-movement`. Website ka apna address (jahan se number aata hai): `/api/site-transfer-reports/warehouse-movement`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Totals per From → To route — website ki 'Site to Site Reports' report, wahi figures.
5. **Iraada:** Website ki Warehouse Movement phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `checked_status` | Status | diye gaye me se ek | `pending`, `in_transit`, `received`, `cancelled` | owner chunta hai |  |
   | `keyword` | Keyword | likha hua | — | owner chunta hai | Transfer no ya site. |
   | `source_sites` | From sites | kai chun sakte hain | global list `sites` | app khud bhejta hai (tap se) |  |
   | `dest_sites` | To sites | kai chun sakte hain | global list `sites` | app khud bhejta hai (tap se) |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Delayed Receipts

`transfer.delayed-receipts` · group: Site to Site Reports · Phase 2 · phone: Aur kaam ki reports (#103)

1. **Naam:** Delayed Receipts
2. **Pata:** website par: /reports/site-transfers → Delayed Receipts. Pipeline: `GET /api/owner-app/v1/reports/transfer.delayed-receipts`. Website ka apna address (jahan se number aata hai): `/api/site-transfer-reports/delayed-receipts`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/transfer.delayed-receipts/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** On the road for 3 days or more — website ki 'Site to Site Reports' report, wahi figures.
5. **Iraada:** Website ki Delayed Receipts phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `checked_status` | Status | diye gaye me se ek | `pending`, `in_transit`, `received`, `cancelled` | owner chunta hai |  |
   | `keyword` | Keyword | likha hua | — | owner chunta hai | Transfer no ya site. |
   | `source_sites` | From sites | kai chun sakte hain | global list `sites` | app khud bhejta hai (tap se) |  |
   | `dest_sites` | To sites | kai chun sakte hain | global list `sites` | app khud bhejta hai (tap se) |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Exceptions

`transfer.exceptions` · group: Site to Site Reports · Phase 2 · phone: baad me

1. **Naam:** Exceptions
2. **Pata:** website par: /reports/site-transfers → Exceptions. Pipeline: `GET /api/owner-app/v1/reports/transfer.exceptions`. Website ka apna address (jahan se number aata hai): `/api/site-transfer-reports/exceptions`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Over-receipts and transfers with missing history — website ki 'Site to Site Reports' report, wahi figures.
5. **Iraada:** Website ki Exceptions phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `checked_status` | Status | diye gaye me se ek | `pending`, `in_transit`, `received`, `cancelled` | owner chunta hai |  |
   | `keyword` | Keyword | likha hua | — | owner chunta hai | Transfer no ya site. |
   | `source_sites` | From sites | kai chun sakte hain | global list `sites` | app khud bhejta hai (tap se) |  |
   | `dest_sites` | To sites | kai chun sakte hain | global list `sites` | app khud bhejta hai (tap se) |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## FD & BG Reports

### FD Summary

`fdbg.fd-summary` · group: FD & BG Reports · Phase 2 · phone: Naye reports (#67)

1. **Naam:** FD Summary
2. **Pata:** website par: /reports/fd-bg → FD Summary. Pipeline: `GET /api/owner-app/v1/reports/fdbg.fd-summary`. Website ka apna address (jahan se number aata hai): `/api/fd-bg-reports/fd-summary`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/fdbg.fd-summary/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Funded principal and dated collateral — website ki 'FD & BG Reports' report, wahi figures.
5. **Iraada:** Website ki FD Summary phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `amount_min` | Amount Min | number | — | owner chunta hai |  |
   | `amount_max` | Amount Max | number | — | owner chunta hai |  |
   | `keyword` | Keyword | likha hua | — | owner chunta hai | Website ka Keyword dabba (server par dhoondhta hai). |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### FD Maturity Calendar

`fdbg.fd-maturity` · group: FD & BG Reports · Phase 2 · phone: Naye reports (#57, Important)

1. **Naam:** FD Maturity Calendar
2. **Pata:** website par: /reports/fd-bg → FD Maturity Calendar. Pipeline: `GET /api/owner-app/v1/reports/fdbg.fd-maturity`. Website ka apna address (jahan se number aata hai): `/api/fd-bg-reports/fd-maturity`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/fdbg.fd-maturity/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Maturity at selected cutoff — website ki 'FD & BG Reports' report, wahi figures.
5. **Iraada:** Website ki FD Maturity Calendar phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `amount_min` | Amount Min | number | — | owner chunta hai |  |
   | `amount_max` | Amount Max | number | — | owner chunta hai |  |
   | `keyword` | Keyword | likha hua | — | owner chunta hai | Website ka Keyword dabba (server par dhoondhta hai). |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### FD Ledger (In/Out)

`fdbg.fd-ledger` · group: FD & BG Reports · Phase 2 · phone: दिखाओ: `fdbg.fd-summary`

1. **Naam:** FD Ledger (In/Out)
2. **Pata:** website par: /reports/fd-bg → FD Ledger (In/Out). Pipeline: `GET /api/owner-app/v1/reports/fdbg.fd-ledger`. Website ka apna address (jahan se number aata hai): `/api/fd-bg-reports/fd-ledger`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/fdbg.fd-ledger/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Principal, actual cash, interest and loss — website ki 'FD & BG Reports' report, wahi figures.
5. **Iraada:** Website ki FD Ledger (In/Out) phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `amount_min` | Amount Min | number | — | owner chunta hai |  |
   | `amount_max` | Amount Max | number | — | owner chunta hai |  |
   | `keyword` | Keyword | likha hua | — | owner chunta hai | Website ka Keyword dabba (server par dhoondhta hai). |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### BG Summary

`fdbg.bg-summary` · group: FD & BG Reports · Phase 2 · phone: Naye reports (#68)

1. **Naam:** BG Summary
2. **Pata:** website par: /reports/fd-bg → BG Summary. Pipeline: `GET /api/owner-app/v1/reports/fdbg.bg-summary`. Website ka apna address (jahan se number aata hai): `/api/fd-bg-reports/bg-summary`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/fdbg.bg-summary/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Dated guarantee exposure — website ki 'FD & BG Reports' report, wahi figures.
5. **Iraada:** Website ki BG Summary phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `amount_min` | Amount Min | number | — | owner chunta hai |  |
   | `amount_max` | Amount Max | number | — | owner chunta hai |  |
   | `keyword` | Keyword | likha hua | — | owner chunta hai | Website ka Keyword dabba (server par dhoondhta hai). |
   | `purposes` | BG purpose | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Website ki BG purpose list (`/api/fd-bg/purposes`) + 'No purpose (old BG)' = `none`. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `purposes` (BG purpose): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### BG Charges Register

`fdbg.bg-charges` · group: FD & BG Reports · Phase 2 · phone: दिखाओ: `fdbg.bg-summary`

1. **Naam:** BG Charges Register
2. **Pata:** website par: /reports/fd-bg → BG Charges Register. Pipeline: `GET /api/owner-app/v1/reports/fdbg.bg-charges`. Website ka apna address (jahan se number aata hai): `/api/fd-bg-reports/bg-charges`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/fdbg.bg-charges/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Commission, GST and other charges once — website ki 'FD & BG Reports' report, wahi figures.
5. **Iraada:** Website ki BG Charges Register phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `amount_min` | Amount Min | number | — | owner chunta hai |  |
   | `amount_max` | Amount Max | number | — | owner chunta hai |  |
   | `keyword` | Keyword | likha hua | — | owner chunta hai | Website ka Keyword dabba (server par dhoondhta hai). |
   | `purposes` | BG purpose | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Website ki BG purpose list (`/api/fd-bg/purposes`) + 'No purpose (old BG)' = `none`. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `purposes` (BG purpose): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### FD Linked to BG

`fdbg.fd-bg-linked` · group: FD & BG Reports · Phase 2 · phone: दिखाओ: `fdbg.fd-summary`

1. **Naam:** FD Linked to BG
2. **Pata:** website par: /reports/fd-bg → FD Linked to BG. Pipeline: `GET /api/owner-app/v1/reports/fdbg.fd-bg-linked`. Website ka apna address (jahan se number aata hai): `/api/fd-bg-reports/fd-bg-linked`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/fdbg.fd-bg-linked/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Unique funded collateral and source coverage — website ki 'FD & BG Reports' report, wahi figures.
5. **Iraada:** Website ki FD Linked to BG phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `amount_min` | Amount Min | number | — | owner chunta hai |  |
   | `amount_max` | Amount Max | number | — | owner chunta hai |  |
   | `keyword` | Keyword | likha hua | — | owner chunta hai | Website ka Keyword dabba (server par dhoondhta hai). |
   | `purposes` | BG purpose | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Website ki BG purpose list (`/api/fd-bg/purposes`) + 'No purpose (old BG)' = `none`. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `purposes` (BG purpose): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## Roznamcha Reports

### Wallet Balances

`roznamcha.wallet-balances` · group: Roznamcha Reports · Phase 2 · phone: pehli 50 (#43)

1. **Naam:** Wallet Balances
2. **Pata:** website par: /reports/roznamcha → Wallet Balances. Pipeline: `GET /api/owner-app/v1/reports/roznamcha.wallet-balances`. Website ka apna address (jahan se number aata hai): `/api/roznamcha-reports/wallet-balances`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Dated opening, cash in, cash out and closing of every wallet — website ki 'Roznamcha Reports' report, wahi figures.
5. **Iraada:** Website ki Wallet Balances phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `amount_min` | Amount Min | number | — | owner chunta hai |  |
   | `amount_max` | Amount Max | number | — | owner chunta hai |  |
   | `keyword` | Keyword | likha hua | — | owner chunta hai | Website ka Keyword dabba (server par dhoondhta hai). |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Transfers Summary

`roznamcha.transfers-summary` · group: Roznamcha Reports · Phase 2 · phone: दिखाओ: `roznamcha.wallet-balances`

1. **Naam:** Transfers Summary
2. **Pata:** website par: /reports/roznamcha → Transfers Summary. Pipeline: `GET /api/owner-app/v1/reports/roznamcha.transfers-summary`. Website ka apna address (jahan se number aata hai): `/api/roznamcha-reports/transfers-summary`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/roznamcha.transfers-summary/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Cash moved between wallets — custody only, never an expense — website ki 'Roznamcha Reports' report, wahi figures.
5. **Iraada:** Website ki Transfers Summary phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `amount_min` | Amount Min | number | — | owner chunta hai |  |
   | `amount_max` | Amount Max | number | — | owner chunta hai |  |
   | `keyword` | Keyword | likha hua | — | owner chunta hai | Website ka Keyword dabba (server par dhoondhta hai). |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Site Cash Spent

`roznamcha.site-expenses` · group: Roznamcha Reports · Phase 2 · phone: pehli 50 (#44)

1. **Naam:** Site Cash Spent
2. **Pata:** website par: /reports/roznamcha → Site Cash Spent. Pipeline: `GET /api/owner-app/v1/reports/roznamcha.site-expenses`. Website ka apna address (jahan se number aata hai): `/api/roznamcha-reports/site-expenses`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Wallet cash spent on each site, with reversals and checking status — website ki 'Roznamcha Reports' report, wahi figures.
5. **Iraada:** Website ki Site Cash Spent phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `amount_min` | Amount Min | number | — | owner chunta hai |  |
   | `amount_max` | Amount Max | number | — | owner chunta hai |  |
   | `keyword` | Keyword | likha hua | — | owner chunta hai | Website ka Keyword dabba (server par dhoondhta hai). |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Staff Cash Spent

`roznamcha.staff-expenses` · group: Roznamcha Reports · Phase 2 · phone: दिखाओ: `roznamcha.site-expenses`

1. **Naam:** Staff Cash Spent
2. **Pata:** website par: /reports/roznamcha → Staff Cash Spent. Pipeline: `GET /api/owner-app/v1/reports/roznamcha.staff-expenses`. Website ka apna address (jahan se number aata hai): `/api/roznamcha-reports/staff-expenses`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/roznamcha.staff-expenses/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Cash each staff member spent from their own wallet — website ki 'Roznamcha Reports' report, wahi figures.
5. **Iraada:** Website ki Staff Cash Spent phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `staff` | Staff | ek chunna hai | global list `parties` | owner chunta hai | Website is filter me sirf Staff type ke naam dikhati hai: list `parties` ko `type=staff` ke saath maango. |
   | `amount_min` | Amount Min | number | — | owner chunta hai |  |
   | `amount_max` | Amount Max | number | — | owner chunta hai |  |
   | `keyword` | Keyword | likha hua | — | owner chunta hai | Website ka Keyword dabba (server par dhoondhta hai). |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `staff` (Staff): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Pending Unchecked

`roznamcha.pending-expenses` · group: Roznamcha Reports · Phase 2 · phone: दिखाओ: `roznamcha.site-expenses`

1. **Naam:** Pending Unchecked
2. **Pata:** website par: /reports/roznamcha → Pending Unchecked. Pipeline: `GET /api/owner-app/v1/reports/roznamcha.pending-expenses`. Website ka apna address (jahan se number aata hai): `/api/roznamcha-reports/pending-expenses`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/roznamcha.pending-expenses/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Wallet expenses still waiting to be checked — website ki 'Roznamcha Reports' report, wahi figures.
5. **Iraada:** Website ki Pending Unchecked phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `amount_min` | Amount Min | number | — | owner chunta hai |  |
   | `amount_max` | Amount Max | number | — | owner chunta hai |  |
   | `keyword` | Keyword | likha hua | — | owner chunta hai | Website ka Keyword dabba (server par dhoondhta hai). |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## Full Reports

### Financial Summary Dashboard

`full.financial.summary` · group: Full Reports · Phase 2 · phone: baad me

1. **Naam:** Financial Summary Dashboard
2. **Pata:** website par: /reports/advanced → Financial Reports → Financial Summary Dashboard. Pipeline: `GET /api/owner-app/v1/reports/full.financial.summary`. Website ka apna address (jahan se number aata hai): `/api/reports/financial/summary`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Complete financial overview with P&L, cash flow, and key ratios — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Financial Summary Dashboard phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Bills Analysis

`full.financial.bills-analysis` · group: Full Reports · Phase 2 · phone: pehli 50 (#37)

1. **Naam:** Bills Analysis
2. **Pata:** website par: /reports/advanced → Financial Reports → Bills Analysis. Pipeline: `GET /api/owner-app/v1/reports/full.financial.bills-analysis`. Website ka apna address (jahan se number aata hai): `/api/reports/financial/bills-analysis`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Detailed analysis of all bills by type, party, and payment status — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Bills Analysis phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Payments Analysis

`full.financial.payments-analysis` · group: Full Reports · Phase 2 · phone: pehli 50 (#36)

1. **Naam:** Payments Analysis
2. **Pata:** website par: /reports/advanced → Financial Reports → Payments Analysis. Pipeline: `GET /api/owner-app/v1/reports/full.financial.payments-analysis`. Website ka apna address (jahan se number aata hai): `/api/reports/financial/payments-analysis`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Payment trends, modes, and party-wise breakdown — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Payments Analysis phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Govt Receipts Analysis

`full.financial.receipts-analysis` · group: Full Reports · Phase 2 · phone: Naye reports (#59)

1. **Naam:** Govt Receipts Analysis
2. **Pata:** website par: /reports/advanced → Financial Reports → Govt Receipts Analysis. Pipeline: `GET /api/owner-app/v1/reports/full.financial.receipts-analysis`. Website ka apna address (jahan se number aata hai): `/api/reports/financial/receipts-analysis`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/full.financial.receipts-analysis/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Receipt tracking with TDS, GST TDS, and retention analysis — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Govt Receipts Analysis phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Expenses Analysis

`full.financial.expenses-analysis` · group: Full Reports · Phase 2 · phone: baad me

1. **Naam:** Expenses Analysis
2. **Pata:** website par: /reports/advanced → Financial Reports → Expenses Analysis. Pipeline: `GET /api/owner-app/v1/reports/full.financial.expenses-analysis`. Website ka apna address (jahan se number aata hai): `/api/reports/financial/expenses-analysis`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Category-wise expense breakdown and trends — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Expenses Analysis phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Cash Flow Statement

`full.financial.cash-flow` · group: Full Reports · Phase 2 · phone: दिखाओ: `quick.company.cashflow`

1. **Naam:** Cash Flow Statement
2. **Pata:** website par: /reports/advanced → Financial Reports → Cash Flow Statement. Pipeline: `GET /api/owner-app/v1/reports/full.financial.cash-flow`. Website ka apna address (jahan se number aata hai): `/api/reports/financial/cash-flow`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/full.financial.cash-flow/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Inflows, outflows, and net cash position — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Cash Flow Statement phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Profitability Analysis

`full.financial.profitability` · group: Full Reports · Phase 2 · phone: Naye reports (#54, Important)

1. **Naam:** Profitability Analysis
2. **Pata:** website par: /reports/advanced → Financial Reports → Profitability Analysis. Pipeline: `GET /api/owner-app/v1/reports/full.financial.profitability`. Website ka apna address (jahan se number aata hai): `/api/reports/financial/profitability`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/full.financial.profitability/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Profit margins by site, project, and period — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Profitability Analysis phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Tax Summary

`full.financial.tax-summary` · group: Full Reports · Phase 2 · phone: baad me

1. **Naam:** Tax Summary
2. **Pata:** website par: /reports/advanced → Financial Reports → Tax Summary. Pipeline: `GET /api/owner-app/v1/reports/full.financial.tax-summary`. Website ka apna address (jahan se number aata hai): `/api/reports/financial/tax-summary`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** GST and TDS summary — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Tax Summary phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Bank Reconciliation

`full.financial.bank-reconciliation` · group: Full Reports · Phase 2 · phone: Naye reports (#61)

1. **Naam:** Bank Reconciliation
2. **Pata:** website par: /reports/advanced → Financial Reports → Bank Reconciliation. Pipeline: `GET /api/owner-app/v1/reports/full.financial.bank-reconciliation`. Website ka apna address (jahan se number aata hai): `/api/reports/financial/bank-reconciliation`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/full.financial.bank-reconciliation/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Bank-wise transaction reconciliation — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Bank Reconciliation phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Outstanding Payables

`full.financial.outstanding-payables` · group: Full Reports · Phase 2 · phone: baad me

1. **Naam:** Outstanding Payables
2. **Pata:** website par: /reports/advanced → Financial Reports → Outstanding Payables. Pipeline: `GET /api/owner-app/v1/reports/full.financial.outstanding-payables`. Website ka apna address (jahan se number aata hai): `/api/reports/financial/outstanding-payables`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Pending payments with aging analysis — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Outstanding Payables phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Outstanding Receivables

`full.financial.outstanding-receivables` · group: Full Reports · Phase 2 · phone: baad me

1. **Naam:** Outstanding Receivables
2. **Pata:** website par: /reports/advanced → Financial Reports → Outstanding Receivables. Pipeline: `GET /api/owner-app/v1/reports/full.financial.outstanding-receivables`. Website ka apna address (jahan se number aata hai): `/api/reports/financial/outstanding-receivables`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Pending receipts and retention money — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Outstanding Receivables phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Stock Summary

`full.inventory.stock-summary` · group: Full Reports · Phase 2 · phone: baad me

1. **Naam:** Stock Summary
2. **Pata:** website par: /reports/advanced → Inventory Reports → Stock Summary. Pipeline: `GET /api/owner-app/v1/reports/full.inventory.stock-summary`. Website ka apna address (jahan se number aata hai): `/api/reports/inventory/stock-summary`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Current stock levels and values — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Stock Summary phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Stock Movement

`full.inventory.movement-summary` · group: Full Reports · Phase 2 · phone: दिखाओ: `inventory.movement`

1. **Naam:** Stock Movement
2. **Pata:** website par: /reports/advanced → Inventory Reports → Stock Movement. Pipeline: `GET /api/owner-app/v1/reports/full.inventory.movement-summary`. Website ka apna address (jahan se number aata hai): `/api/reports/inventory/movement-summary`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/full.inventory.movement-summary/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Inward and outward movement analysis — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Stock Movement phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### GRN Register

`full.inventory.grn-register` · group: Full Reports · Phase 2 · phone: baad me

1. **Naam:** GRN Register
2. **Pata:** website par: /reports/advanced → Inventory Reports → GRN Register. Pipeline: `GET /api/owner-app/v1/reports/full.inventory.grn-register`. Website ka apna address (jahan se number aata hai): `/api/reports/inventory/grn-register`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Goods received notes register — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki GRN Register phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Consumption Analysis

`full.inventory.consumption-analysis` · group: Full Reports · Phase 2 · phone: दिखाओ: `inventory.consumption`

1. **Naam:** Consumption Analysis
2. **Pata:** website par: /reports/advanced → Inventory Reports → Consumption Analysis. Pipeline: `GET /api/owner-app/v1/reports/full.inventory.consumption-analysis`. Website ka apna address (jahan se number aata hai): `/api/reports/inventory/consumption-analysis`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/full.inventory.consumption-analysis/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Material consumption patterns — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Consumption Analysis phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Transfer Register

`full.inventory.transfer-register` · group: Full Reports · Phase 2 · phone: baad me

1. **Naam:** Transfer Register
2. **Pata:** website par: /reports/advanced → Inventory Reports → Transfer Register. Pipeline: `GET /api/owner-app/v1/reports/full.inventory.transfer-register`. Website ka apna address (jahan se number aata hai): `/api/reports/inventory/transfer-register`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Inter-site transfer tracking — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Transfer Register phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Reorder Analysis

`full.inventory.reorder-analysis` · group: Full Reports · Phase 2 · phone: baad me

1. **Naam:** Reorder Analysis
2. **Pata:** website par: /reports/advanced → Inventory Reports → Reorder Analysis. Pipeline: `GET /api/owner-app/v1/reports/full.inventory.reorder-analysis`. Website ka apna address (jahan se number aata hai): `/api/reports/inventory/reorder-analysis`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Items requiring reorder — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Reorder Analysis phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### ABC Analysis

`full.inventory.abc-analysis` · group: Full Reports · Phase 2 · phone: baad me

1. **Naam:** ABC Analysis
2. **Pata:** website par: /reports/advanced → Inventory Reports → ABC Analysis. Pipeline: `GET /api/owner-app/v1/reports/full.inventory.abc-analysis`. Website ka apna address (jahan se number aata hai): `/api/reports/inventory/abc-analysis`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Inventory categorization by value — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki ABC Analysis phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Dead Stock

`full.inventory.dead-stock` · group: Full Reports · Phase 2 · phone: दिखाओ: `inventory.dead-stock`

1. **Naam:** Dead Stock
2. **Pata:** website par: /reports/advanced → Inventory Reports → Dead Stock. Pipeline: `GET /api/owner-app/v1/reports/full.inventory.dead-stock`. Website ka apna address (jahan se number aata hai): `/api/reports/inventory/dead-stock`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/full.inventory.dead-stock/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Non-moving inventory identification — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Dead Stock phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Rate Variance

`full.inventory.rate-variance` · group: Full Reports · Phase 2 · phone: baad me

1. **Naam:** Rate Variance
2. **Pata:** website par: /reports/advanced → Inventory Reports → Rate Variance. Pipeline: `GET /api/owner-app/v1/reports/full.inventory.rate-variance`. Website ka apna address (jahan se number aata hai): `/api/reports/inventory/rate-variance`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Purchase rate fluctuations — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Rate Variance phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Supplier-wise Purchase

`full.inventory.supplier-wise-purchase` · group: Full Reports · Phase 2 · phone: baad me

1. **Naam:** Supplier-wise Purchase
2. **Pata:** website par: /reports/advanced → Inventory Reports → Supplier-wise Purchase. Pipeline: `GET /api/owner-app/v1/reports/full.inventory.supplier-wise-purchase`. Website ka apna address (jahan se number aata hai): `/api/reports/inventory/supplier-wise-purchase`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Purchase breakdown by supplier — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Supplier-wise Purchase phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Site-wise Stock

`full.inventory.site-wise-stock` · group: Full Reports · Phase 2 · phone: baad me

1. **Naam:** Site-wise Stock
2. **Pata:** website par: /reports/advanced → Inventory Reports → Site-wise Stock. Pipeline: `GET /api/owner-app/v1/reports/full.inventory.site-wise-stock`. Website ka apna address (jahan se number aata hai): `/api/reports/inventory/site-wise-stock`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Stock distribution across sites — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Site-wise Stock phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Expiry Tracking

`full.inventory.expiry-tracking` · group: Full Reports · Phase 2 · phone: baad me

1. **Naam:** Expiry Tracking
2. **Pata:** website par: /reports/advanced → Inventory Reports → Expiry Tracking. Pipeline: `GET /api/owner-app/v1/reports/full.inventory.expiry-tracking`. Website ka apna address (jahan se number aata hai): `/api/reports/inventory/expiry-tracking`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Expiring material alerts — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Expiry Tracking phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Project Overview

`full.projects.overview` · group: Full Reports · Phase 2 · phone: दिखाओ: `full.projects.site-performance`

1. **Naam:** Project Overview
2. **Pata:** website par: /reports/advanced → Project & Site Reports → Project Overview. Pipeline: `GET /api/owner-app/v1/reports/full.projects.overview`. Website ka apna address (jahan se number aata hai): `/api/reports/projects/overview`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/full.projects.overview/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** All projects with budgets and status — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Project Overview phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Site Performance

`full.projects.site-performance` · group: Full Reports · Phase 2 · phone: Naye reports (#51, Important)

1. **Naam:** Site Performance
2. **Pata:** website par: /reports/advanced → Project & Site Reports → Site Performance. Pipeline: `GET /api/owner-app/v1/reports/full.projects.site-performance`. Website ka apna address (jahan se number aata hai): `/api/reports/projects/site-performance`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/full.projects.site-performance/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Site-wise KPIs and metrics — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Site Performance phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Cost Analysis

`full.projects.cost-analysis` · group: Full Reports · Phase 2 · phone: Naye reports (#62)

1. **Naam:** Cost Analysis
2. **Pata:** website par: /reports/advanced → Project & Site Reports → Cost Analysis. Pipeline: `GET /api/owner-app/v1/reports/full.projects.cost-analysis`. Website ka apna address (jahan se number aata hai): `/api/reports/projects/cost-analysis`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/full.projects.cost-analysis/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Cost breakdown by project — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Cost Analysis phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Progress Tracking

`full.projects.progress-tracking` · group: Full Reports · Phase 2 · phone: Aur kaam ki reports (#104)

1. **Naam:** Progress Tracking
2. **Pata:** website par: /reports/advanced → Project & Site Reports → Progress Tracking. Pipeline: `GET /api/owner-app/v1/reports/full.projects.progress-tracking`. Website ka apna address (jahan se number aata hai): `/api/reports/projects/progress-tracking`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/full.projects.progress-tracking/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Work done (WP) beside govt billing % — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Progress Tracking phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Resource Utilization

`full.projects.resource-utilization` · group: Full Reports · Phase 2 · phone: baad me

1. **Naam:** Resource Utilization
2. **Pata:** website par: /reports/advanced → Project & Site Reports → Resource Utilization. Pipeline: `GET /api/owner-app/v1/reports/full.projects.resource-utilization`. Website ka apna address (jahan se number aata hai): `/api/reports/projects/resource-utilization`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Kharcha, paid and due by resource type — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Resource Utilization phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Material vs Budget

`full.projects.material-consumption-vs-budget` · group: Full Reports · Phase 2 · phone: Naye reports (#63)

1. **Naam:** Material vs Budget
2. **Pata:** website par: /reports/advanced → Project & Site Reports → Material vs Budget. Pipeline: `GET /api/owner-app/v1/reports/full.projects.material-consumption-vs-budget`. Website ka apna address (jahan se number aata hai): `/api/reports/projects/material-consumption-vs-budget`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/full.projects.material-consumption-vs-budget/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** WP target vs WP executed vs stock used — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Material vs Budget phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Labour Analysis

`full.projects.labour-analysis` · group: Full Reports · Phase 2 · phone: baad me

1. **Naam:** Labour Analysis
2. **Pata:** website par: /reports/advanced → Project & Site Reports → Labour Analysis. Pipeline: `GET /api/owner-app/v1/reports/full.projects.labour-analysis`. Website ka apna address (jahan se number aata hai): `/api/reports/projects/labour-analysis`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Labour contractors: billed, paid, due — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Labour Analysis phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Equipment Utilization

`full.projects.equipment-utilization` · group: Full Reports · Phase 2 · phone: baad me

1. **Naam:** Equipment Utilization
2. **Pata:** website par: /reports/advanced → Project & Site Reports → Equipment Utilization. Pipeline: `GET /api/owner-app/v1/reports/full.projects.equipment-utilization`. Website ka apna address (jahan se number aata hai): `/api/reports/projects/equipment-utilization`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Equipment charges and assignment history — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Equipment Utilization phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Subcontractor Performance

`full.projects.subcontractor-performance` · group: Full Reports · Phase 2 · phone: baad me

1. **Naam:** Subcontractor Performance
2. **Pata:** website par: /reports/advanced → Project & Site Reports → Subcontractor Performance. Pipeline: `GET /api/owner-app/v1/reports/full.projects.subcontractor-performance`. Website ka apna address (jahan se number aata hai): `/api/reports/projects/subcontractor-performance`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Subcontractors: billed, paid, retention, due — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Subcontractor Performance phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Daily Progress

`full.projects.daily-progress` · group: Full Reports · Phase 2 · phone: Aur kaam ki reports (#105)

1. **Naam:** Daily Progress
2. **Pata:** website par: /reports/advanced → Project & Site Reports → Daily Progress. Pipeline: `GET /api/owner-app/v1/reports/full.projects.daily-progress`. Website ka apna address (jahan se number aata hai): `/api/reports/projects/daily-progress`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/full.projects.daily-progress/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** One day (end date): kharcha, income, cash, material — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Daily Progress phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Weekly Summary

`full.projects.weekly-summary` · group: Full Reports · Phase 2 · phone: baad me

1. **Naam:** Weekly Summary
2. **Pata:** website par: /reports/advanced → Project & Site Reports → Weekly Summary. Pipeline: `GET /api/owner-app/v1/reports/full.projects.weekly-summary`. Website ka apna address (jahan se number aata hai): `/api/reports/projects/weekly-summary`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Seven days ending on the end date — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Weekly Summary phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Monthly Review

`full.projects.monthly-review` · group: Full Reports · Phase 2 · phone: baad me

1. **Naam:** Monthly Review
2. **Pata:** website par: /reports/advanced → Project & Site Reports → Monthly Review. Pipeline: `GET /api/owner-app/v1/reports/full.projects.monthly-review`. Website ka apna address (jahan se number aata hai): `/api/reports/projects/monthly-review`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Month of the end date vs previous month — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Monthly Review phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Supplier Analysis

`full.parties.supplier-analysis` · group: Full Reports · Phase 2 · phone: Naye reports (#71)

1. **Naam:** Supplier Analysis
2. **Pata:** website par: /reports/advanced → Party & Vendor Reports → Supplier Analysis. Pipeline: `GET /api/owner-app/v1/reports/full.parties.supplier-analysis`. Website ka apna address (jahan se number aata hai): `/api/reports/parties/supplier-analysis`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/full.parties.supplier-analysis/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Supplier performance and purchase analysis — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Supplier Analysis phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Party Ledger

`full.parties.ledger.party` · group: Full Reports · Phase 2 · phone: baad me

1. **Naam:** Party Ledger
2. **Pata:** website par: /reports/advanced → Party & Vendor Reports → Party Ledger. Pipeline: `GET /api/owner-app/v1/reports/full.parties.ledger.party`. Website ka apna address (jahan se number aata hai): `/api/reports/parties/ledger/{party_id}`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Party-wise transaction history — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Party Ledger phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `party` | Party | ek chunna hai | global list `parties` | owner chunta hai |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `party` (Party): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Subcontractor Analysis

`full.parties.subcontractor-analysis` · group: Full Reports · Phase 2 · phone: Aur kaam ki reports (#95)

1. **Naam:** Subcontractor Analysis
2. **Pata:** website par: /reports/advanced → Party & Vendor Reports → Subcontractor Analysis. Pipeline: `GET /api/owner-app/v1/reports/full.parties.subcontractor-analysis`. Website ka apna address (jahan se number aata hai): `/api/reports/parties/subcontractor-analysis`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/full.parties.subcontractor-analysis/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Subcontractor work and payments — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Subcontractor Analysis phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Labour Contractor Analysis

`full.parties.labour-contractor-analysis` · group: Full Reports · Phase 2 · phone: Aur kaam ki reports (#96)

1. **Naam:** Labour Contractor Analysis
2. **Pata:** website par: /reports/advanced → Party & Vendor Reports → Labour Contractor Analysis. Pipeline: `GET /api/owner-app/v1/reports/full.parties.labour-contractor-analysis`. Website ka apna address (jahan se number aata hai): `/api/reports/parties/labour-contractor-analysis`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/full.parties.labour-contractor-analysis/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Labour contractor performance — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Labour Contractor Analysis phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Outstanding Summary

`full.parties.outstanding-summary` · group: Full Reports · Phase 2 · phone: baad me

1. **Naam:** Outstanding Summary
2. **Pata:** website par: /reports/advanced → Party & Vendor Reports → Outstanding Summary. Pipeline: `GET /api/owner-app/v1/reports/full.parties.outstanding-summary`. Website ka apna address (jahan se number aata hai): `/api/reports/parties/outstanding-summary`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** All outstanding balances — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Outstanding Summary phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Payment History

`full.parties.payment-history` · group: Full Reports · Phase 2 · phone: दिखाओ: `full.financial.payments-analysis`

1. **Naam:** Payment History
2. **Pata:** website par: /reports/advanced → Party & Vendor Reports → Payment History. Pipeline: `GET /api/owner-app/v1/reports/full.parties.payment-history`. Website ka apna address (jahan se number aata hai): `/api/reports/parties/payment-history`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/full.parties.payment-history/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Every payment by month, bank, party and site — pick a party or see all — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Payment History phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `party` | Party | ek chunna hai | global list `parties` | owner chunta hai |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `party` (Party): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Credit Analysis

`full.parties.credit-analysis` · group: Full Reports · Phase 2 · phone: Aur kaam ki reports (#94)

1. **Naam:** Credit Analysis
2. **Pata:** website par: /reports/advanced → Party & Vendor Reports → Credit Analysis. Pipeline: `GET /api/owner-app/v1/reports/full.parties.credit-analysis`. Website ka apna address (jahan se number aata hai): `/api/reports/parties/credit-analysis`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/full.parties.credit-analysis/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** What we owe each party and what they owe us, with idle-party risk (on the To date) — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Credit Analysis phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### New Parties

`full.parties.new-parties` · group: Full Reports · Phase 2 · phone: baad me

1. **Naam:** New Parties
2. **Pata:** website par: /reports/advanced → Party & Vendor Reports → New Parties. Pipeline: `GET /api/owner-app/v1/reports/full.parties.new-parties`. Website ka apna address (jahan se number aata hai): `/api/reports/parties/new-parties`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Parties added in the period: in use yet, GSTIN / PAN, billed and paid — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki New Parties phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Inactive Parties

`full.parties.inactive-parties` · group: Full Reports · Phase 2 · phone: baad me

1. **Naam:** Inactive Parties
2. **Pata:** website par: /reports/advanced → Party & Vendor Reports → Inactive Parties. Pipeline: `GET /api/owner-app/v1/reports/full.parties.inactive-parties`. Website ka apna address (jahan se number aata hai): `/api/reports/parties/inactive-parties`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** No entry for 1800+ days or never used, with money still open — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Inactive Parties phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Rate Comparison

`full.parties.rate-comparison` · group: Full Reports · Phase 2 · phone: Aur kaam ki reports (#92)

1. **Naam:** Rate Comparison
2. **Pata:** website par: /reports/advanced → Party & Vendor Reports → Rate Comparison. Pipeline: `GET /api/owner-app/v1/reports/full.parties.rate-comparison`. Website ka apna address (jahan se number aata hai): `/api/reports/parties/rate-comparison`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/full.parties.rate-comparison/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Compare rates across suppliers — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Rate Comparison phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Compliance Status

`full.parties.compliance-status` · group: Full Reports · Phase 2 · phone: baad me

1. **Naam:** Compliance Status
2. **Pata:** website par: /reports/advanced → Party & Vendor Reports → Compliance Status. Pipeline: `GET /api/owner-app/v1/reports/full.parties.compliance-status`. Website ka apna address (jahan se number aata hai): `/api/reports/parties/compliance-status`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** GSTIN / PAN format and match, phone, bank, GST charged without GSTIN — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Compliance Status phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Transaction Summary

`full.parties.transaction-summary` · group: Full Reports · Phase 2 · phone: baad me

1. **Naam:** Transaction Summary
2. **Pata:** website par: /reports/advanced → Party & Vendor Reports → Transaction Summary. Pipeline: `GET /api/owner-app/v1/reports/full.parties.transaction-summary`. Website ka apna address (jahan se number aata hai): `/api/reports/parties/transaction-summary`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Party transaction overview — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Transaction Summary phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `party` | Party | ek chunna hai | global list `parties` | owner chunta hai |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `party` (Party): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Challan Register

`full.operations.challan-register` · group: Full Reports · Phase 2 · phone: baad me

1. **Naam:** Challan Register
2. **Pata:** website par: /reports/advanced → Operations & Compliance → Challan Register. Pipeline: `GET /api/owner-app/v1/reports/full.operations.challan-register`. Website ka apna address (jahan se number aata hai): `/api/reports/operations/challan-register`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Complete challan register — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Challan Register phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Checking Status

`full.operations.checking-status` · group: Full Reports · Phase 2 · phone: Aur kaam ki reports (#88)

1. **Naam:** Checking Status
2. **Pata:** website par: /reports/advanced → Operations & Compliance → Checking Status. Pipeline: `GET /api/owner-app/v1/reports/full.operations.checking-status`. Website ka apna address (jahan se number aata hai): `/api/reports/operations/checking-status`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/full.operations.checking-status/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Checked, unchecked, 2nd opinion and rejected by module, site, checker and month — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Checking Status phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Approval Workflow

`full.operations.approval-workflow` · group: Full Reports · Phase 2 · phone: pehli 50 (#49)

1. **Naam:** Approval Workflow
2. **Pata:** website par: /reports/advanced → Operations & Compliance → Approval Workflow. Pipeline: `GET /api/owner-app/v1/reports/full.operations.approval-workflow`. Website ka apna address (jahan se number aata hai): `/api/reports/operations/approval-workflow`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Everything waiting for a decision, oldest first (on the To date) — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Approval Workflow phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Audit Trail

`full.operations.audit-trail` · group: Full Reports · Phase 2 · phone: दिखाओ: `audit-trail`

1. **Naam:** Audit Trail
2. **Pata:** website par: /reports/advanced → Operations & Compliance → Audit Trail. Pipeline: `GET /api/owner-app/v1/reports/full.operations.audit-trail`. Website ka apna address (jahan se number aata hai): `/api/reports/operations/audit-trail`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/full.operations.audit-trail/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Who changed what and when: every saved change — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Audit Trail phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### User Activity

`full.operations.user-activity` · group: Full Reports · Phase 2 · phone: Aur kaam ki reports (#90)

1. **Naam:** User Activity
2. **Pata:** website par: /reports/advanced → Operations & Compliance → User Activity. Pipeline: `GET /api/owner-app/v1/reports/full.operations.user-activity`. Website ka apna address (jahan se number aata hai): `/api/reports/operations/user-activity`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/full.operations.user-activity/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Logins, entries and checking decisions per user — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki User Activity phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Data Quality

`full.operations.data-quality` · group: Full Reports · Phase 2 · phone: baad me

1. **Naam:** Data Quality
2. **Pata:** website par: /reports/advanced → Operations & Compliance → Data Quality. Pipeline: `GET /api/owner-app/v1/reports/full.operations.data-quality`. Website ka apna address (jahan se number aata hai): `/api/reports/operations/data-quality`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Missing or wrong details in parties, items and entries — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Data Quality phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Document Aging

`full.operations.document-aging` · group: Full Reports · Phase 2 · phone: दिखाओ: `full.operations.approval-workflow`

1. **Naam:** Document Aging
2. **Pata:** website par: /reports/advanced → Operations & Compliance → Document Aging. Pipeline: `GET /api/owner-app/v1/reports/full.operations.document-aging`. Website ka apna address (jahan se number aata hai): `/api/reports/operations/document-aging`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/full.operations.document-aging/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Entries waiting for checking, by days waiting (on the To date) — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Document Aging phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Exception Report

`full.operations.exception-report` · group: Full Reports · Phase 2 · phone: दिखाओ: `full.operations.approval-workflow`

1. **Naam:** Exception Report
2. **Pata:** website par: /reports/advanced → Operations & Compliance → Exception Report. Pipeline: `GET /api/owner-app/v1/reports/full.operations.exception-report`. Website ka apna address (jahan se number aata hai): `/api/reports/operations/exception-report`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/full.operations.exception-report/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Late, duplicate, biggest 5%, rejected, reversed and deleted entries — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Exception Report phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Compliance Checklist

`full.operations.compliance-checklist` · group: Full Reports · Phase 2 · phone: baad me

1. **Naam:** Compliance Checklist
2. **Pata:** website par: /reports/advanced → Operations & Compliance → Compliance Checklist. Pipeline: `GET /api/owner-app/v1/reports/full.operations.compliance-checklist`. Website ka apna address (jahan se number aata hai): `/api/reports/operations/compliance-checklist`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** GST / TDS duties and internal controls needing action — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Compliance Checklist phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### KPI Dashboard

`full.operations.kpi-dashboard` · group: Full Reports · Phase 2 · phone: दिखाओ: `owner-alerts`

1. **Naam:** KPI Dashboard
2. **Pata:** website par: /reports/advanced → Operations & Compliance → KPI Dashboard. Pipeline: `GET /api/owner-app/v1/reports/full.operations.kpi-dashboard`. Website ka apna address (jahan se number aata hai): `/api/reports/operations/kpi-dashboard`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/full.operations.kpi-dashboard/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Profit, cash and checking KPIs by month and site — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki KPI Dashboard phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Challan-Bill Mismatch

`full.operations.mismatch-report` · group: Full Reports · Phase 2 · phone: दिखाओ: `register.challans`

1. **Naam:** Challan-Bill Mismatch
2. **Pata:** website par: /reports/advanced → Operations & Compliance → Challan-Bill Mismatch. Pipeline: `GET /api/owner-app/v1/reports/full.operations.mismatch-report`. Website ka apna address (jahan se number aata hai): `/api/reports/operations/mismatch-report`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/full.operations.mismatch-report/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Discrepancy identification — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Challan-Bill Mismatch phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Operations Summary

`full.operations.summary-dashboard` · group: Full Reports · Phase 2 · phone: baad me

1. **Naam:** Operations Summary
2. **Pata:** website par: /reports/advanced → Operations & Compliance → Operations Summary. Pipeline: `GET /api/owner-app/v1/reports/full.operations.summary-dashboard`. Website ka apna address (jahan se number aata hai): `/api/reports/operations/summary-dashboard`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Module-wise entries, approvals, exceptions and alerts — website ki 'Full Reports' report, wahi figures.
5. **Iraada:** Website ki Operations Summary phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## Salary Reports

### Salary Register

`salary.salary-register` · group: Salary Reports · Phase 2 · phone: baad me

1. **Naam:** Salary Register
2. **Pata:** website par: /salary/reports → Salary Register. Pipeline: `GET /api/owner-app/v1/reports/salary.salary-register`. Website ka apna address (jahan se number aata hai): `/api/salary-v2/reports/salary-register`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Every payslip: earned, deductions, recovery, net payable, cash paid and due — website ki 'Salary Reports' report, wahi figures.
5. **Iraada:** Website ki Salary Register phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `month` | Earning month | likha hua | — | owner chunta hai | YYYY-MM (website ka month box). |
   | `date_from` | Earned from | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | Up to (cash too) | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All Sites. |
   | `staff` | Staff | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Website ki staff list (`/api/salary-v2/dropdown/staff`). |
   | `designation` | Designation | likha hua | — | owner chunta hai |  |
   | `payment_status` | Payment Status | diye gaye me se ek | `paid`, `partial`, `unpaid` | owner chunta hai |  |
   | `search` | Search | likha hua | — | owner chunta hai | Website ka search dabba (server par). |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `staff` (Staff): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Site-wise Salary Cost

`salary.site-cost-summary` · group: Salary Reports · Phase 2 · phone: Naye reports (#75)

1. **Naam:** Site-wise Salary Cost
2. **Pata:** website par: /salary/reports → Site-wise Salary Cost. Pipeline: `GET /api/owner-app/v1/reports/salary.site-cost-summary`. Website ka apna address (jahan se number aata hai): `/api/salary-v2/reports/site-cost-summary`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/salary.site-cost-summary/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Salary cost, CTC, paid and due per site from each slip's own split — website ki 'Salary Reports' report, wahi figures.
5. **Iraada:** Website ki Site-wise Salary Cost phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `month` | Earning month | likha hua | — | owner chunta hai | YYYY-MM (website ka month box). |
   | `date_from` | Earned from | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | Up to (cash too) | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All Sites. |
   | `staff` | Staff | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Website ki staff list (`/api/salary-v2/dropdown/staff`). |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `staff` (Staff): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Staff Salary Ledger

`salary.staff-ledger-summary` · group: Salary Reports · Phase 2 · phone: Aur kaam ki reports (#82)

1. **Naam:** Staff Salary Ledger
2. **Pata:** website par: /salary/reports → Staff Salary Ledger. Pipeline: `GET /api/owner-app/v1/reports/salary.staff-ledger-summary`. Website ka apna address (jahan se number aata hai): `/api/salary-v2/reports/staff-ledger-summary`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/salary.staff-ledger-summary/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Opening, earned, paid and closing due with advance per staff — website ki 'Salary Reports' report, wahi figures.
5. **Iraada:** Website ki Staff Salary Ledger phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `month` | Position at end of month | likha hua | — | owner chunta hai | YYYY-MM (website ka month box). |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | Position as at | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All Sites. |
   | `staff` | Staff | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Website ki staff list (`/api/salary-v2/dropdown/staff`). |
   | `designation` | Designation | likha hua | — | owner chunta hai |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `staff` (Staff): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Payment Status

`salary.payment-status` · group: Salary Reports · Phase 2 · phone: Naye reports (#74)

1. **Naam:** Payment Status
2. **Pata:** website par: /salary/reports → Payment Status. Pipeline: `GET /api/owner-app/v1/reports/salary.payment-status`. Website ka apna address (jahan se number aata hai): `/api/salary-v2/reports/payment-status`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/salary.payment-status/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Paid/partial/unpaid as at the end of the month — website ki 'Salary Reports' report, wahi figures.
5. **Iraada:** Website ki Payment Status phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `month` | Status at end of month | likha hua | — | owner chunta hai | YYYY-MM (website ka month box). |
   | `date_to` | Status as at | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All Sites. |
   | `staff` | Staff | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Website ki staff list (`/api/salary-v2/dropdown/staff`). |
   | `payment_status` | Payment Status | diye gaye me se ek | `paid`, `partial`, `unpaid` | owner chunta hai |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `staff` (Staff): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Components Breakdown

`salary.components-breakdown` · group: Salary Reports · Phase 2 · phone: baad me

1. **Naam:** Components Breakdown
2. **Pata:** website par: /salary/reports → Components Breakdown. Pipeline: `GET /api/owner-app/v1/reports/salary.components-breakdown`. Website ka apna address (jahan se number aata hai): `/api/salary-v2/reports/components-breakdown`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Earnings, employee deductions, recovery and employer contributions — website ki 'Salary Reports' report, wahi figures.
5. **Iraada:** Website ki Components Breakdown phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `month` | Earning month | likha hua | — | owner chunta hai | YYYY-MM (website ka month box). |
   | `date_from` | Earned from | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | Up to (cash too) | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All Sites. |
   | `staff` | Staff | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Website ki staff list (`/api/salary-v2/dropdown/staff`). |
   | `designation` | Designation | likha hua | — | owner chunta hai |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `staff` (Staff): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Designation Summary

`salary.designation-summary` · group: Salary Reports · Phase 2 · phone: baad me

1. **Naam:** Designation Summary
2. **Pata:** website par: /salary/reports → Designation Summary. Pipeline: `GET /api/owner-app/v1/reports/salary.designation-summary`. Website ka apna address (jahan se number aata hai): `/api/salary-v2/reports/designation-summary`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Salary grouped by the designation on each slip — website ki 'Salary Reports' report, wahi figures.
5. **Iraada:** Website ki Designation Summary phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `month` | Earning month | likha hua | — | owner chunta hai | YYYY-MM (website ka month box). |
   | `date_from` | Earned from | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | Up to (cash too) | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All Sites. |
   | `staff` | Staff | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Website ki staff list (`/api/salary-v2/dropdown/staff`). |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `staff` (Staff): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Total Report

`salary.total-report` · group: Salary Reports · Phase 2 · phone: baad me

1. **Naam:** Total Report
2. **Pata:** website par: /salary/reports → Total Report. Pipeline: `GET /api/owner-app/v1/reports/salary.total-report`. Website ka apna address (jahan se number aata hai): `/api/salary-v2/reports/total-report`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Staff-wise salary due, payments, advance, combined balance and CTC — website ki 'Salary Reports' report, wahi figures.
5. **Iraada:** Website ki Total Report phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai |  |
   | `staff` | Staff | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Website ki staff list (`/api/salary-v2/dropdown/staff`), sites ke hisaab se. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `staff` (Staff): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Site-wise CTC

`salary.ctc-site-wise` · group: Salary Reports · Phase 2 · phone: Aur kaam ki reports (#84)

1. **Naam:** Site-wise CTC
2. **Pata:** website par: /salary/reports → Site-wise CTC. Pipeline: `GET /api/owner-app/v1/reports/salary.ctc-site-wise`. Website ka apna address (jahan se number aata hai): `/api/salary-v2/ctc-reports/site-wise`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/salary.ctc-site-wise/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Gross + employer PF/ESI per site from each slip's own split — website ki 'Salary Reports' report, wahi figures.
5. **Iraada:** Website ki Site-wise CTC phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `month` | Earning month | likha hua | — | owner chunta hai | YYYY-MM (website ka month box). |
   | `date_from` | Earned from | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | Earned up to | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All Sites. |
   | `staff` | Staff | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Website ki staff list (`/api/salary-v2/dropdown/staff`). |
   | `designation` | Designation | likha hua | — | owner chunta hai |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `staff` (Staff): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Month-wise CTC

`salary.ctc-month-wise` · group: Salary Reports · Phase 2 · phone: दिखाओ: `salary.ctc-site-wise`

1. **Naam:** Month-wise CTC
2. **Pata:** website par: /salary/reports → Month-wise CTC. Pipeline: `GET /api/owner-app/v1/reports/salary.ctc-month-wise`. Website ka apna address (jahan se number aata hai): `/api/salary-v2/ctc-reports/month-wise`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/salary.ctc-month-wise/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Employer cost by earning month (not payout month) — website ki 'Salary Reports' report, wahi figures.
5. **Iraada:** Website ki Month-wise CTC phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `month` | Earning month | likha hua | — | owner chunta hai | YYYY-MM (website ka month box). |
   | `date_from` | Earned from | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | Earned up to | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All Sites. |
   | `staff` | Staff | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Website ki staff list (`/api/salary-v2/dropdown/staff`). |
   | `designation` | Designation | likha hua | — | owner chunta hai |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `staff` (Staff): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Period-wise CTC

`salary.ctc-period-wise` · group: Salary Reports · Phase 2 · phone: दिखाओ: `salary.ctc-site-wise`

1. **Naam:** Period-wise CTC
2. **Pata:** website par: /salary/reports → Period-wise CTC. Pipeline: `GET /api/owner-app/v1/reports/salary.ctc-period-wise`. Website ka apna address (jahan se number aata hai): `/api/salary-v2/ctc-reports/period-wise`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/salary.ctc-period-wise/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Employer cost per staff for the chosen period — website ki 'Salary Reports' report, wahi figures.
5. **Iraada:** Website ki Period-wise CTC phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `month` | Earning month | likha hua | — | owner chunta hai | YYYY-MM (website ka month box). |
   | `date_from` | Earned from | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | Earned up to | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All Sites. |
   | `staff` | Staff | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Website ki staff list (`/api/salary-v2/dropdown/staff`). |
   | `designation` | Designation | likha hua | — | owner chunta hai |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `staff` (Staff): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## Quick Reports

### Supplier Due Summary

`quick.suppliers.due-summary` · group: Quick Reports · Phase 2 · phone: pehli 50 (#38)

1. **Naam:** Supplier Due Summary
2. **Pata:** website par: /reports → Suppliers → Supplier Due Summary. Pipeline: `GET /api/owner-app/v1/reports/quick.suppliers.due-summary`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/suppliers/due-summary`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Supplier Due Summary — website ki 'Quick Reports' report, wahi figures.
5. **Iraada:** Website ki Supplier Due Summary phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `suppliers` | Suppliers | kai chun sakte hain | global list `parties` | owner chunta hai | Website is list me sirf Supplier / Subcontractor / Labour contractor dikhati hai. |
   | `items` | Items | kai chun sakte hain | global list `items` | owner chunta hai |  |
   | `checked` | Status | diye gaye me se ek | `checked`, `unchecked` | owner chunta hai | Khaali = All. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `suppliers` (Suppliers): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `items` (Items): global list `items` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Supplier Transactions

`quick.suppliers.transactions` · group: Quick Reports · Phase 2 · phone: दिखाओ: `quick.suppliers.due-summary`

1. **Naam:** Supplier Transactions
2. **Pata:** website par: /reports → Suppliers → Supplier Transactions. Pipeline: `GET /api/owner-app/v1/reports/quick.suppliers.transactions`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/suppliers/transactions`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/quick.suppliers.transactions/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Supplier Transactions — website ki 'Quick Reports' report, wahi figures.
5. **Iraada:** Website ki Supplier Transactions phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `suppliers` | Suppliers | kai chun sakte hain | global list `parties` | owner chunta hai | Website is list me sirf Supplier / Subcontractor / Labour contractor dikhati hai. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `suppliers` (Suppliers): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Supplier Item Spend

`quick.suppliers.item-spend` · group: Quick Reports · Phase 2 · phone: Aur kaam ki reports (#91)

1. **Naam:** Supplier Item Spend
2. **Pata:** website par: /reports → Suppliers → Supplier Item Spend. Pipeline: `GET /api/owner-app/v1/reports/quick.suppliers.item-spend`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/suppliers/item-spend`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/quick.suppliers.item-spend/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Supplier Item Spend — website ki 'Quick Reports' report, wahi figures.
5. **Iraada:** Website ki Supplier Item Spend phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `suppliers` | Suppliers | kai chun sakte hain | global list `parties` | owner chunta hai | Website is list me sirf Supplier / Subcontractor / Labour contractor dikhati hai. |
   | `items` | Items | kai chun sakte hain | global list `items` | owner chunta hai |  |
   | `checked` | Status | diye gaye me se ek | `checked`, `unchecked` | owner chunta hai | Khaali = All. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `suppliers` (Suppliers): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `items` (Items): global list `items` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Supplier Rate Compare

`quick.suppliers.rate-compare` · group: Quick Reports · Phase 2 · phone: Naye reports (#72)

1. **Naam:** Supplier Rate Compare
2. **Pata:** website par: /reports → Suppliers → Supplier Rate Compare. Pipeline: `GET /api/owner-app/v1/reports/quick.suppliers.rate-compare`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/suppliers/rate-compare`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/quick.suppliers.rate-compare/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Supplier Rate Compare — website ki 'Quick Reports' report, wahi figures.
5. **Iraada:** Website ki Supplier Rate Compare phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `suppliers` | Suppliers | kai chun sakte hain | global list `parties` | owner chunta hai | Website is list me sirf Supplier / Subcontractor / Labour contractor dikhati hai. |
   | `items` | Items | kai chun sakte hain | global list `items` | owner chunta hai |  |
   | `checked` | Status | diye gaye me se ek | `checked`, `unchecked` | owner chunta hai | Khaali = All. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `suppliers` (Suppliers): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `items` (Items): global list `items` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Supplier Unchecked List

`quick.suppliers.unchecked` · group: Quick Reports · Phase 2 · phone: दिखाओ: `quick.suppliers.due-summary`

1. **Naam:** Supplier Unchecked List
2. **Pata:** website par: /reports → Suppliers → Supplier Unchecked List. Pipeline: `GET /api/owner-app/v1/reports/quick.suppliers.unchecked`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/suppliers/unchecked`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/quick.suppliers.unchecked/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Challans, bills and payments the checker has not passed yet — website ki 'Quick Reports' report, wahi figures.
5. **Iraada:** Website ki Supplier Unchecked List phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `suppliers` | Suppliers | kai chun sakte hain | global list `parties` | owner chunta hai | Website is list me sirf Supplier / Subcontractor / Labour contractor dikhati hai. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `suppliers` (Suppliers): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Site Money Snapshot

`quick.sites.money-snapshot` · group: Quick Reports · Phase 2 · phone: pehli 50 (#30)

1. **Naam:** Site Money Snapshot
2. **Pata:** website par: /reports → Sites / Projects → Site Money Snapshot. Pipeline: `GET /api/owner-app/v1/reports/quick.sites.money-snapshot`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/sites/money-snapshot`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Site Money Snapshot — website ki 'Quick Reports' report, wahi figures.
5. **Iraada:** Website ki Site Money Snapshot phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Site Cost Split

`quick.sites.cost-split` · group: Quick Reports · Phase 2 · phone: Naye reports (#64)

1. **Naam:** Site Cost Split
2. **Pata:** website par: /reports → Sites / Projects → Site Cost Split. Pipeline: `GET /api/owner-app/v1/reports/quick.sites.cost-split`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/sites/cost-split`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/quick.sites.cost-split/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Site Cost Split — website ki 'Quick Reports' report, wahi figures.
5. **Iraada:** Website ki Site Cost Split phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `items` | Items | kai chun sakte hain | global list `items` | owner chunta hai |  |
   | `checked` | Status | diye gaye me se ek | `checked`, `unchecked` | owner chunta hai | Khaali = All. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `items` (Items): global list `items` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Site Material Summary

`quick.sites.material-summary` · group: Quick Reports · Phase 2 · phone: Aur kaam ki reports (#87)

1. **Naam:** Site Material Summary
2. **Pata:** website par: /reports → Sites / Projects → Site Material Summary. Pipeline: `GET /api/owner-app/v1/reports/quick.sites.material-summary`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/sites/material-summary`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/quick.sites.material-summary/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Site Material Summary — website ki 'Quick Reports' report, wahi figures.
5. **Iraada:** Website ki Site Material Summary phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `items` | Items | kai chun sakte hain | global list `items` | owner chunta hai |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `items` (Items): global list `items` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Site Due Snapshot

`quick.sites.due-snapshot` · group: Quick Reports · Phase 2 · phone: pehli 50 (#31)

1. **Naam:** Site Due Snapshot
2. **Pata:** website par: /reports → Sites / Projects → Site Due Snapshot. Pipeline: `GET /api/owner-app/v1/reports/quick.sites.due-snapshot`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/sites/due-snapshot`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Site Due Snapshot — website ki 'Quick Reports' report, wahi figures.
5. **Iraada:** Website ki Site Due Snapshot phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `items` | Items | kai chun sakte hain | global list `items` | owner chunta hai |  |
   | `checked` | Status | diye gaye me se ek | `checked`, `unchecked` | owner chunta hai | Khaali = All. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `items` (Items): global list `items` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Site Unchecked Control

`quick.sites.unchecked-control` · group: Quick Reports · Phase 2 · phone: Aur kaam ki reports (#86)

1. **Naam:** Site Unchecked Control
2. **Pata:** website par: /reports → Sites / Projects → Site Unchecked Control. Pipeline: `GET /api/owner-app/v1/reports/quick.sites.unchecked-control`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/sites/unchecked-control`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/quick.sites.unchecked-control/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Site Unchecked Control — website ki 'Quick Reports' report, wahi figures.
5. **Iraada:** Website ki Site Unchecked Control phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `items` | Items | kai chun sakte hain | global list `items` | owner chunta hai |  |
   | `checked` | Status | diye gaye me se ek | `checked`, `unchecked` | owner chunta hai | Khaali = All. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `items` (Items): global list `items` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Party Summary

`quick.people.party-summary` · group: Quick Reports · Phase 2 · phone: Naye reports (#70)

1. **Naam:** Party Summary
2. **Pata:** website par: /reports → People / Individuals → Party Summary. Pipeline: `GET /api/owner-app/v1/reports/quick.people.party-summary`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/people/party-summary`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/quick.people.party-summary/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Party Summary — website ki 'Quick Reports' report, wahi figures.
5. **Iraada:** Website ki Party Summary phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `party_types` | Party Type | kai chun sakte hain | global list `party-types` | owner chunta hai |  |
   | `parties` | Parties | kai chun sakte hain | global list `parties` | owner chunta hai |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `party_types` (Party Type): global list `party-types` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `parties` (Parties): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Party Transactions

`quick.people.transactions` · group: Quick Reports · Phase 2 · phone: Aur kaam ki reports (#76)

1. **Naam:** Party Transactions
2. **Pata:** website par: /reports → People / Individuals → Party Transactions. Pipeline: `GET /api/owner-app/v1/reports/quick.people.transactions`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/people/transactions`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/quick.people.transactions/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Party Transactions — website ki 'Quick Reports' report, wahi figures.
5. **Iraada:** Website ki Party Transactions phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `party_types` | Party Type | kai chun sakte hain | global list `party-types` | owner chunta hai |  |
   | `parties` | Parties | kai chun sakte hain | global list `parties` | owner chunta hai |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `party_types` (Party Type): global list `party-types` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `parties` (Parties): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Staff Salary & Advance

`quick.people.staff-advance` · group: Quick Reports · Phase 2 · phone: Aur kaam ki reports (#83)

1. **Naam:** Staff Salary & Advance
2. **Pata:** website par: /reports → People / Individuals → Staff Salary & Advance. Pipeline: `GET /api/owner-app/v1/reports/quick.people.staff-advance`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/people/staff-advance`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/quick.people.staff-advance/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Staff Salary & Advance — website ki 'Quick Reports' report, wahi figures.
5. **Iraada:** Website ki Staff Salary & Advance phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `parties` | Parties | kai chun sakte hain | global list `parties` | owner chunta hai |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `parties` (Parties): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Labour / Subcontract Summary

`quick.people.labour-subcontract` · group: Quick Reports · Phase 2 · phone: दिखाओ: `subcontract.report`

1. **Naam:** Labour / Subcontract Summary
2. **Pata:** website par: /reports → People / Individuals → Labour / Subcontract Summary. Pipeline: `GET /api/owner-app/v1/reports/quick.people.labour-subcontract`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/people/labour-subcontract`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/quick.people.labour-subcontract/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Labour / Subcontract Summary — website ki 'Quick Reports' report, wahi figures.
5. **Iraada:** Website ki Labour / Subcontract Summary phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `party_types` | Party Type | kai chun sakte hain | global list `party-types` | owner chunta hai |  |
   | `parties` | Parties | kai chun sakte hain | global list `parties` | owner chunta hai |  |
   | `checked` | Status | diye gaye me se ek | `checked`, `unchecked` | owner chunta hai | Khaali = All. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `party_types` (Party Type): global list `party-types` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `parties` (Parties): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Lender & Interest

`quick.people.lender-interest` · group: Quick Reports · Phase 2 · phone: baad me

1. **Naam:** Lender & Interest
2. **Pata:** website par: /reports → People / Individuals → Lender & Interest. Pipeline: `GET /api/owner-app/v1/reports/quick.people.lender-interest`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/people/lender-interest`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Lender & Interest — website ki 'Quick Reports' report, wahi figures.
5. **Iraada:** Website ki Lender & Interest phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `party_types` | Party Type | kai chun sakte hain | global list `party-types` | owner chunta hai |  |
   | `parties` | Parties | kai chun sakte hain | global list `parties` | owner chunta hai |  |
   | `checked` | Status | diye gaye me se ek | `checked`, `unchecked` | owner chunta hai | Khaali = All. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `party_types` (Party Type): global list `party-types` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `parties` (Parties): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Company Money Summary

`quick.company.money-summary` · group: Quick Reports · Phase 2 · phone: pehli 50 (#29)

1. **Naam:** Company Money Summary
2. **Pata:** website par: /reports → Company Profit & Summary → Company Money Summary. Pipeline: `GET /api/owner-app/v1/reports/quick.company.money-summary`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/company/money-summary`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Company Money Summary — website ki 'Quick Reports' report, wahi figures.
5. **Iraada:** Website ki Company Money Summary phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Simple Gross Profit

`quick.company.gross-profit` · group: Quick Reports · Phase 2 · phone: Naye reports (#52, Important)

1. **Naam:** Simple Gross Profit
2. **Pata:** website par: /reports → Company Profit & Summary → Simple Gross Profit. Pipeline: `GET /api/owner-app/v1/reports/quick.company.gross-profit`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/company/gross-profit`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/quick.company.gross-profit/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Simple Gross Profit — website ki 'Quick Reports' report, wahi figures.
5. **Iraada:** Website ki Simple Gross Profit phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Simple Net Profit

`quick.company.net-profit` · group: Quick Reports · Phase 2 · phone: Naye reports (#53, Important)

1. **Naam:** Simple Net Profit
2. **Pata:** website par: /reports → Company Profit & Summary → Simple Net Profit. Pipeline: `GET /api/owner-app/v1/reports/quick.company.net-profit`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/company/net-profit`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/quick.company.net-profit/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Simple Net Profit — website ki 'Quick Reports' report, wahi figures.
5. **Iraada:** Website ki Simple Net Profit phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Where Money Went

`quick.company.where-money-went` · group: Quick Reports · Phase 2 · phone: pehli 50 (#47)

1. **Naam:** Where Money Went
2. **Pata:** website par: /reports → Company Profit & Summary → Where Money Went. Pipeline: `GET /api/owner-app/v1/reports/quick.company.where-money-went`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/company/where-money-went`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Where Money Went — website ki 'Quick Reports' report, wahi figures.
5. **Iraada:** Website ki Where Money Went phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Cashflow Simple

`quick.company.cashflow` · group: Quick Reports · Phase 2 · phone: pehli 50 (#46)

1. **Naam:** Cashflow Simple
2. **Pata:** website par: /reports → Company Profit & Summary → Cashflow Simple. Pipeline: `GET /api/owner-app/v1/reports/quick.company.cashflow`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/company/cashflow`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Cashflow Simple — website ki 'Quick Reports' report, wahi figures.
5. **Iraada:** Website ki Cashflow Simple phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Detailed Company Analysis

`quick.company.detailed-analysis` · group: Quick Reports · Phase 2 · phone: Naye reports (#60)

1. **Naam:** Detailed Company Analysis
2. **Pata:** website par: /reports → Company Profit & Summary → Detailed Company Analysis. Pipeline: `GET /api/owner-app/v1/reports/quick.company.detailed-analysis`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/company/detailed-analysis`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/quick.company.detailed-analysis/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Detailed Company Analysis — website ki 'Quick Reports' report, wahi figures.
5. **Iraada:** Website ki Detailed Company Analysis phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Payment Summary

`quick.payments.summary` · group: Quick Reports · Phase 2 · phone: दिखाओ: `full.financial.payments-analysis`

1. **Naam:** Payment Summary
2. **Pata:** website par: /reports → Payments → Payment Summary. Pipeline: `GET /api/owner-app/v1/reports/quick.payments.summary`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/payments/summary`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/quick.payments.summary/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Payment Summary — website ki 'Quick Reports' report, wahi figures.
5. **Iraada:** Website ki Payment Summary phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `payment_types` | Payment Types | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Website ki Payment Types list (`/api/payment-types`, code). |
   | `party_types` | Party Type | kai chun sakte hain | global list `party-types` | owner chunta hai |  |
   | `parties` | Parties | kai chun sakte hain | global list `parties` | owner chunta hai |  |
   | `banks` | Banks | kai chun sakte hain | global list `bank-accounts` | owner chunta hai |  |
   | `checked` | Status | diye gaye me se ek | `checked`, `unchecked` | owner chunta hai | Khaali = All. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `payment_types` (Payment Types): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
   - `party_types` (Party Type): global list `party-types` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `parties` (Parties): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `banks` (Banks): global list `bank-accounts` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Payments by Bank

`quick.payments.by-bank` · group: Quick Reports · Phase 2 · phone: दिखाओ: `full.financial.payments-analysis`

1. **Naam:** Payments by Bank
2. **Pata:** website par: /reports → Payments → Payments by Bank. Pipeline: `GET /api/owner-app/v1/reports/quick.payments.by-bank`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/payments/by-bank`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/quick.payments.by-bank/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Payments by Bank — website ki 'Quick Reports' report, wahi figures.
5. **Iraada:** Website ki Payments by Bank phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `payment_types` | Payment Types | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Website ki Payment Types list (`/api/payment-types`, code). |
   | `party_types` | Party Type | kai chun sakte hain | global list `party-types` | owner chunta hai |  |
   | `parties` | Parties | kai chun sakte hain | global list `parties` | owner chunta hai |  |
   | `banks` | Banks | kai chun sakte hain | global list `bank-accounts` | owner chunta hai |  |
   | `checked` | Status | diye gaye me se ek | `checked`, `unchecked` | owner chunta hai | Khaali = All. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `payment_types` (Payment Types): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
   - `party_types` (Party Type): global list `party-types` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `parties` (Parties): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `banks` (Banks): global list `bank-accounts` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Payments by Party Type

`quick.payments.by-party-type` · group: Quick Reports · Phase 2 · phone: दिखाओ: `full.financial.payments-analysis`

1. **Naam:** Payments by Party Type
2. **Pata:** website par: /reports → Payments → Payments by Party Type. Pipeline: `GET /api/owner-app/v1/reports/quick.payments.by-party-type`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/payments/by-party-type`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/quick.payments.by-party-type/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Payments by Party Type — website ki 'Quick Reports' report, wahi figures.
5. **Iraada:** Website ki Payments by Party Type phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `payment_types` | Payment Types | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Website ki Payment Types list (`/api/payment-types`, code). |
   | `party_types` | Party Type | kai chun sakte hain | global list `party-types` | owner chunta hai |  |
   | `parties` | Parties | kai chun sakte hain | global list `parties` | owner chunta hai |  |
   | `banks` | Banks | kai chun sakte hain | global list `bank-accounts` | owner chunta hai |  |
   | `checked` | Status | diye gaye me se ek | `checked`, `unchecked` | owner chunta hai | Khaali = All. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `payment_types` (Payment Types): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
   - `party_types` (Party Type): global list `party-types` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `parties` (Parties): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `banks` (Banks): global list `bank-accounts` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Due vs Paid

`quick.payments.due-vs-paid` · group: Quick Reports · Phase 2 · phone: दिखाओ: `full.financial.payments-analysis`

1. **Naam:** Due vs Paid
2. **Pata:** website par: /reports → Payments → Due vs Paid. Pipeline: `GET /api/owner-app/v1/reports/quick.payments.due-vs-paid`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/payments/due-vs-paid`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/quick.payments.due-vs-paid/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Due vs Paid — website ki 'Quick Reports' report, wahi figures.
5. **Iraada:** Website ki Due vs Paid phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `payment_types` | Payment Types | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Website ki Payment Types list (`/api/payment-types`, code). |
   | `party_types` | Party Type | kai chun sakte hain | global list `party-types` | owner chunta hai |  |
   | `parties` | Parties | kai chun sakte hain | global list `parties` | owner chunta hai |  |
   | `banks` | Banks | kai chun sakte hain | global list `bank-accounts` | owner chunta hai |  |
   | `checked` | Status | diye gaye me se ek | `checked`, `unchecked` | owner chunta hai | Khaali = All. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `payment_types` (Payment Types): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
   - `party_types` (Party Type): global list `party-types` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `parties` (Parties): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `banks` (Banks): global list `bank-accounts` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Recent Payments

`quick.payments.recent` · group: Quick Reports · Phase 2 · phone: दिखाओ: `full.financial.payments-analysis`

1. **Naam:** Recent Payments
2. **Pata:** website par: /reports → Payments → Recent Payments. Pipeline: `GET /api/owner-app/v1/reports/quick.payments.recent`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/payments/recent`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/quick.payments.recent/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Recent Payments — website ki 'Quick Reports' report, wahi figures.
5. **Iraada:** Website ki Recent Payments phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `payment_types` | Payment Types | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Website ki Payment Types list (`/api/payment-types`, code). |
   | `party_types` | Party Type | kai chun sakte hain | global list `party-types` | owner chunta hai |  |
   | `parties` | Parties | kai chun sakte hain | global list `parties` | owner chunta hai |  |
   | `banks` | Banks | kai chun sakte hain | global list `bank-accounts` | owner chunta hai |  |
   | `show` | Show | diye gaye me se ek | `100`, `200`, `500` | owner chunta hai | Khaali = 50. |
   | `checked` | Status | diye gaye me se ek | `checked`, `unchecked` | owner chunta hai | Khaali = All. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `payment_types` (Payment Types): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
   - `party_types` (Party Type): global list `party-types` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `parties` (Parties): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `banks` (Banks): global list `bank-accounts` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## WP Reports

### Stock vs Planned Requirement

`wp.S1-stock-vs-planned` · group: WP Reports · Phase 2 · phone: baad me

1. **Naam:** Stock vs Planned Requirement
2. **Pata:** website par: /work-programme/reports → Stock vs Work Programme → Stock vs Planned Requirement. Pipeline: `GET /api/owner-app/v1/reports/wp.S1-stock-vs-planned`. Website ka apna address (jahan se number aata hai): `/api/wp-reports/S1-stock-vs-planned`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Stock vs Planned Requirement — website ki 'WP Reports' report, wahi figures.
5. **Iraada:** Website ki Stock vs Planned Requirement phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = aapki saari sites jinka programme hai. |
   | `as_of` | As of | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj (website jaisa). |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Next 30/60/90 Day Need vs Stock

`wp.S2-upcoming-need` · group: WP Reports · Phase 2 · phone: Naye reports (#65)

1. **Naam:** Next 30/60/90 Day Need vs Stock
2. **Pata:** website par: /work-programme/reports → Stock vs Work Programme → Next 30/60/90 Day Need vs Stock. Pipeline: `GET /api/owner-app/v1/reports/wp.S2-upcoming-need`. Website ka apna address (jahan se number aata hai): `/api/wp-reports/S2-upcoming-need`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/wp.S2-upcoming-need/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Next 30/60/90 Day Need vs Stock — website ki 'WP Reports' report, wahi figures.
5. **Iraada:** Website ki Next 30/60/90 Day Need vs Stock phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = aapki saari sites jinka programme hai. |
   | `start` | Need from | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj (website jaisa). |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Stage-wise Material Availability Risk

`wp.S3-availability-risk` · group: WP Reports · Phase 2 · phone: baad me

1. **Naam:** Stage-wise Material Availability Risk
2. **Pata:** website par: /work-programme/reports → Stock vs Work Programme → Stage-wise Material Availability Risk. Pipeline: `GET /api/owner-app/v1/reports/wp.S3-availability-risk`. Website ka apna address (jahan se number aata hai): `/api/wp-reports/S3-availability-risk`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Stage-wise Material Availability Risk — website ki 'WP Reports' report, wahi figures.
5. **Iraada:** Website ki Stage-wise Material Availability Risk phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = aapki saari sites jinka programme hai. |
   | `as_of` | As of | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj (website jaisa). |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Stock Movement vs Plan Variance (Monthly)

`wp.S4-movement-variance` · group: WP Reports · Phase 2 · phone: baad me

1. **Naam:** Stock Movement vs Plan Variance (Monthly)
2. **Pata:** website par: /work-programme/reports → Stock vs Work Programme → Stock Movement vs Plan Variance (Monthly). Pipeline: `GET /api/owner-app/v1/reports/wp.S4-movement-variance`. Website ka apna address (jahan se number aata hai): `/api/wp-reports/S4-movement-variance`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Stock Movement vs Plan Variance (Monthly) — website ki 'WP Reports' report, wahi figures.
5. **Iraada:** Website ki Stock Movement vs Plan Variance (Monthly) phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = aapki saari sites jinka programme hai. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Excess / Dead Stock vs Plan

`wp.S5-excess-stock` · group: WP Reports · Phase 2 · phone: baad me

1. **Naam:** Excess / Dead Stock vs Plan
2. **Pata:** website par: /work-programme/reports → Stock vs Work Programme → Excess / Dead Stock vs Plan. Pipeline: `GET /api/owner-app/v1/reports/wp.S5-excess-stock`. Website ka apna address (jahan se number aata hai): `/api/wp-reports/S5-excess-stock`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Excess / Dead Stock vs Plan — website ki 'WP Reports' report, wahi figures.
5. **Iraada:** Website ki Excess / Dead Stock vs Plan phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = aapki saari sites jinka programme hai. |
   | `as_of` | As of | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj (website jaisa). |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Planned% vs Achieved% (Stage-Month)

`wp.T1-planned-vs-achieved` · group: WP Reports · Phase 2 · phone: baad me

1. **Naam:** Planned% vs Achieved% (Stage-Month)
2. **Pata:** website par: /work-programme/reports → Timely Execution → Planned% vs Achieved% (Stage-Month). Pipeline: `GET /api/owner-app/v1/reports/wp.T1-planned-vs-achieved`. Website ka apna address (jahan se number aata hai): `/api/wp-reports/T1-planned-vs-achieved`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Planned% vs Achieved% (Stage-Month) — website ki 'WP Reports' report, wahi figures.
5. **Iraada:** Website ki Planned% vs Achieved% (Stage-Month) phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = aapki saari sites jinka programme hai. |
   | `as_of` | As of | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj (website jaisa). |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Slippage & Critical Stages

`wp.T2-slippage` · group: WP Reports · Phase 2 · phone: baad me

1. **Naam:** Slippage & Critical Stages
2. **Pata:** website par: /work-programme/reports → Timely Execution → Slippage & Critical Stages. Pipeline: `GET /api/owner-app/v1/reports/wp.T2-slippage`. Website ka apna address (jahan se number aata hai): `/api/wp-reports/T2-slippage`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Slippage & Critical Stages — website ki 'WP Reports' report, wahi figures.
5. **Iraada:** Website ki Slippage & Critical Stages phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = aapki saari sites jinka programme hai. |
   | `as_of` | As of | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj (website jaisa). |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Stage-wise Target vs Executed

`wp.M1-target-vs-executed` · group: WP Reports · Phase 2 · phone: baad me

1. **Naam:** Stage-wise Target vs Executed
2. **Pata:** website par: /work-programme/reports → Material Consumption → Stage-wise Target vs Executed. Pipeline: `GET /api/owner-app/v1/reports/wp.M1-target-vs-executed`. Website ka apna address (jahan se number aata hai): `/api/wp-reports/M1-target-vs-executed`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Stage-wise Target vs Executed — website ki 'WP Reports' report, wahi figures.
5. **Iraada:** Website ki Stage-wise Target vs Executed phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = aapki saari sites jinka programme hai. |
   | `as_of` | As of | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj (website jaisa). |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Material-wise Consumption by Stage (Pivot)

`wp.M2-material-by-stage` · group: WP Reports · Phase 2 · phone: baad me

1. **Naam:** Material-wise Consumption by Stage (Pivot)
2. **Pata:** website par: /work-programme/reports → Material Consumption → Material-wise Consumption by Stage (Pivot). Pipeline: `GET /api/owner-app/v1/reports/wp.M2-material-by-stage`. Website ka apna address (jahan se number aata hai): `/api/wp-reports/M2-material-by-stage`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Material-wise Consumption by Stage (Pivot) — website ki 'WP Reports' report, wahi figures.
5. **Iraada:** Website ki Material-wise Consumption by Stage (Pivot) phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = aapki saari sites jinka programme hai. |
   | `as_of` | As of | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj (website jaisa). |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Monthly Consumption Trend vs Target

`wp.M3-monthly-trend` · group: WP Reports · Phase 2 · phone: baad me

1. **Naam:** Monthly Consumption Trend vs Target
2. **Pata:** website par: /work-programme/reports → Material Consumption → Monthly Consumption Trend vs Target. Pipeline: `GET /api/owner-app/v1/reports/wp.M3-monthly-trend`. Website ka apna address (jahan se number aata hai): `/api/wp-reports/M3-monthly-trend`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Monthly Consumption Trend vs Target — website ki 'WP Reports' report, wahi figures.
5. **Iraada:** Website ki Monthly Consumption Trend vs Target phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = aapki saari sites jinka programme hai. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Stage-wise Stock Summary

`wp.R1-stage-stock-summary` · group: WP Reports · Phase 2 · phone: baad me

1. **Naam:** Stage-wise Stock Summary
2. **Pata:** website par: /work-programme/reports → Stage-wise Inventory → Stage-wise Stock Summary. Pipeline: `GET /api/owner-app/v1/reports/wp.R1-stage-stock-summary`. Website ka apna address (jahan se number aata hai): `/api/wp-reports/R1-stage-stock-summary`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Stage-wise Stock Summary — website ki 'WP Reports' report, wahi figures.
5. **Iraada:** Website ki Stage-wise Stock Summary phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Zaroori: kam se kam ek site (website: 'Select at least one site'); har site alag padhi jaati hai. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Stage-wise Material Inflow

`wp.R2-stage-material-inflow` · group: WP Reports · Phase 2 · phone: baad me

1. **Naam:** Stage-wise Material Inflow
2. **Pata:** website par: /work-programme/reports → Stage-wise Inventory → Stage-wise Material Inflow. Pipeline: `GET /api/owner-app/v1/reports/wp.R2-stage-material-inflow`. Website ka apna address (jahan se number aata hai): `/api/wp-reports/R2-stage-material-inflow`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Stage-wise Material Inflow — website ki 'WP Reports' report, wahi figures.
5. **Iraada:** Website ki Stage-wise Material Inflow phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Zaroori: kam se kam ek site (website: 'Select at least one site'); har site alag padhi jaati hai. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Stage-wise Consumption vs WP Target

`wp.R3-stage-consumption-vs-target` · group: WP Reports · Phase 2 · phone: baad me

1. **Naam:** Stage-wise Consumption vs WP Target
2. **Pata:** website par: /work-programme/reports → Stage-wise Inventory → Stage-wise Consumption vs WP Target. Pipeline: `GET /api/owner-app/v1/reports/wp.R3-stage-consumption-vs-target`. Website ka apna address (jahan se number aata hai): `/api/wp-reports/R3-stage-consumption-vs-target`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Stage-wise Consumption vs WP Target — website ki 'WP Reports' report, wahi figures.
5. **Iraada:** Website ki Stage-wise Consumption vs WP Target phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Zaroori: kam se kam ek site (website: 'Select at least one site'); har site alag padhi jaati hai. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## Outstanding, alerts & rates

### Outstanding Payables

`outstanding.payables` · group: Outstanding, alerts & rates · Phase 2 · phone: pehli 50 (#32)

1. **Naam:** Outstanding Payables
2. **Pata:** website par: /outstanding/payables. Pipeline: `GET /api/owner-app/v1/reports/outstanding.payables`. Website ka apna address (jahan se number aata hai): `/api/outstanding/payables`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har party ko kitna dena baaki: billed, paid, pending, kitne din se.
5. **Iraada:** Har party ko kitna dena baaki: billed, paid, pending, kitne din se.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `party_types` | Party types | kai chun sakte hain | global list `party-types` | owner chunta hai | Khaali = sab. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Pending = Billed − Paid (website ka hi). Line dabao = party ka ledger.
8. **Global lists aur levels:** levels: Company (tiles) → Type → Party.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `party_types` (Party types): global list `party-types` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to 'Is filter me kuch nahi.' Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Outstanding Receivables

`outstanding.receivables` · group: Outstanding, alerts & rates · Phase 2 · phone: दिखाओ: `outstanding.payables`

1. **Naam:** Outstanding Receivables
2. **Pata:** website par: /outstanding/receivables. Pipeline: `GET /api/owner-app/v1/reports/outstanding.receivables`. Website ka apna address (jahan se number aata hai): `/api/outstanding/receivables`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/outstanding.receivables/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Kis se kitna aana baaki: P2, party receivables, Govt RA bills.
5. **Iraada:** Kis se kitna aana baaki: P2, party receivables, Govt RA bills.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `receivable_types` | Receivable types | kai chun sakte hain | global list `party-types` | owner chunta hai | Khaali = sab. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Pending = Expected − Received. Govt ke TDS / GST / other cut kharcha hain, pending nahi.
8. **Global lists aur levels:** levels: Company (tiles) → Type → Entry → Govt bill.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `receivable_types` (Receivable types): global list `party-types` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to 'Is filter me kuch nahi.' Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Category Kharch Report

`category-kharch` · group: Outstanding, alerts & rates · Phase 2 · phone: Aur kaam ki reports (#78)

1. **Naam:** Category Kharch Report
2. **Pata:** website par: /category-kharch-report. Pipeline: `GET /api/owner-app/v1/reports/category-kharch`. Website ka apna address (jahan se number aata hai): `/api/daily-kharch/report`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/category-kharch/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Daily Kharch + Wallet Spend category-wise, har entry ke saath.
5. **Iraada:** Daily Kharch + Wallet Spend category-wise, har entry ke saath.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is mahine ki 1 taarikh (website jaisa). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `wallets` | Wallets | kai chun sakte hain | global list `cash-wallets` | owner chunta hai | Khaali = sab. |
   | `categories` | Categories | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Report ke jawab ki category list. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Kharch total = Daily Kharch + Wallet Spend. Wallet se individual ko payment alag dikhta hai, total me nahi.
8. **Global lists aur levels:** levels: Company (tiles) → Category → Entry.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `wallets` (Wallets): global list `cash-wallets` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `categories` (Categories): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to 'Is filter me kuch nahi.' Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Owner Alerts

`owner-alerts` · group: Outstanding, alerts & rates · Phase 2 · phone: pehli 50 (#50)

1. **Naam:** Owner Alerts
2. **Pata:** website par: /owner-alerts. Pipeline: `GET /api/owner-app/v1/reports/owner-alerts`. Website ka apna address (jahan se number aata hai): `/api/owner-alerts`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Check ho chuki entry badli ya hati to red alert: kisne, kab, pehle aur ab ki rakam.
5. **Iraada:** Check ho chuki entry badli ya hati to red alert: kisne, kab, pehle aur ab ki rakam.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `status` | Dikhao | diye gaye me se ek | `open`, `all` | owner chunta hai | Khaali = Naye. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Sirf padhna. 'Dekh liya' website par (App Phase 0 me badlav nahi).
8. **Global lists aur levels:** levels: Alerts → Alert.
   - Is report me chunne wali koi list nahi.
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to 'Is filter me kuch nahi.' Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Audit Trail

`audit-trail` · group: Outstanding, alerts & rates · Phase 2 · phone: Aur kaam ki reports (#89)

1. **Naam:** Audit Trail
2. **Pata:** website par: /audit-trail. Pipeline: `GET /api/owner-app/v1/reports/audit-trail`. Website ka apna address (jahan se number aata hai): `/api/audit-logs`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/audit-trail/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har badlav ki line: kisne, kab, kya, kis module me; phone se hua to 'App se'.
5. **Iraada:** Har badlav ki line: kisne, kab, kya, kis module me; phone se hua to 'App se'.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `entity_type` | Module | likha hua | — | owner chunta hai | Module ka key; app ko list report ke jawab se milti hai (entity_types). |
   | `user` | User | ek chunna hai | global list `users` | owner chunta hai |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `oldest` | Purani pehle | diye gaye me se ek | `yes` | owner chunta hai |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Website ke panne (sabse nayi upar). 'Kahan se' = App se / Website.
8. **Global lists aur levels:** levels: Line.
   - `user` (User): global list `users` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to 'Is filter me kuch nahi.' Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Rate Intelligence

`market-rates` · group: Outstanding, alerts & rates · Phase 2 · phone: Aur kaam ki reports (#93)

1. **Naam:** Rate Intelligence
2. **Pata:** website par: /market-rates. Pipeline: `GET /api/owner-app/v1/reports/market-rates`. Website ka apna address (jahan se number aata hai): `/api/market/item-rates`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/market-rates/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har item ka aakhri rate, pichhla rate aur trend.
5. **Iraada:** Har item ka aakhri rate, pichhla rate aur trend.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `search` | Item search | likha hua | — | owner chunta hai |  |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = sab. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sort` | Sort | diye gaye me se ek | `name`, `latest_rate_desc`, `latest_rate_asc` | owner chunta hai | Khaali = naam se. |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Rate bill line ka hi; trend website ka (UP / DOWN / SAME / NEW).
8. **Global lists aur levels:** levels: Item.
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to 'Is filter me kuch nahi.' Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Wallet ledger

`wallet-ledger` · group: Outstanding, alerts & rates · Phase 2 · phone: pehli 50 (#34)

1. **Naam:** Wallet ledger
2. **Pata:** website par: /roznamcha/ledger/:walletId. Pipeline: `GET /api/owner-app/v1/reports/wallet-ledger`. Website ka apna address (jahan se number aata hai): `/api/roznamcha/ledger/{wallet_id}`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek wallet ka har aaya-gaya aur running balance.
5. **Iraada:** Ek wallet ka har aaya-gaya aur running balance.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `wallet` | Wallet | ek chunna hai | global list `cash-wallets` | owner chunta hai | Zaroori: ek wallet (website: Roznamcha → Wallets → wallet kholo). |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `newest` | Nayi pehle | diye gaye me se ek | `yes` | owner chunta hai |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Balance website ka hi (running_balance). Website par balance chhupa ho to phone par bhi nahi.
8. **Global lists aur levels:** levels: Entry.
   - `wallet` (Wallet): global list `cash-wallets` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to 'Is filter me kuch nahi.' Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Staff ledger

`staff-ledger` · group: Outstanding, alerts & rates · Phase 2 · phone: pehli 50 (#35)

1. **Naam:** Staff ledger
2. **Pata:** website par: /salary → Staff Ledger. Pipeline: `GET /api/owner-app/v1/reports/staff-ledger`. Website ka apna address (jahan se number aata hai): `/api/salary-v2/ledger/{staff_id}`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek staff ka salary haq, payment, advance aur baaki.
5. **Iraada:** Ek staff ka salary haq, payment, advance aur baaki.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `staff` | Staff | ek chunna hai | global list `salary-staff` | owner chunta hai | Zaroori. Website ki salary staff list (Staff Ledger ka picker). |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Closing balance = haq − paid (website ka). Status website ka (DUE / SETTLED / ADVANCE).
8. **Global lists aur levels:** levels: Entry.
   - `staff` (Staff): global list `salary-staff` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to 'Is filter me kuch nahi.' Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Material Rates

`insights.material-rates` · group: Outstanding, alerts & rates · Phase 2 · phone: baad me

1. **Naam:** Material Rates
2. **Pata:** website par: /insights/material-rates. Pipeline: `GET /api/owner-app/v1/reports/insights.material-rates`. Website ka apna address (jahan se number aata hai): `/api/reports/parties/rate-comparison`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Material Rates: Website ka Insight page isi report ka jawab dikhata hai; supplier ke hisaab se rate ki tulna.
5. **Iraada:** Website ki Rate Comparison phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | From / To bharne par Period nahi bheja jata (website jaisa). |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = All sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Low Stock Alert

`insights.low-stock` · group: Outstanding, alerts & rates · Phase 2 · phone: baad me

1. **Naam:** Low Stock Alert
2. **Pata:** website par: /insights/low-stock. Pipeline: `GET /api/owner-app/v1/reports/insights.low-stock`. Website ka apna address (jahan se number aata hai): `/api/inventory-reports/low-stock`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Low Stock Alert: Website ka Insight page isi report ka jawab dikhata hai. Uska 'Est. order cost' browser me banta hai: phone par nahi (phone khud paisa nahi ginta).
5. **Iraada:** Website ki Low Stock Alert phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `items` | Items | kai chun sakte hain | global list `items` | owner chunta hai |  |
   | `parties` | Suppliers | kai chun sakte hain | global list `parties` | owner chunta hai |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `amount_min` | Closing Value Min | number | — | owner chunta hai |  |
   | `amount_max` | Closing Value Max | number | — | owner chunta hai |  |
   | `keyword` | Item / Keyword | likha hua | — | owner chunta hai | Website ka 'Search item...' dabba. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `items` (Items): global list `items` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `parties` (Suppliers): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Stock Table

`insights.stock-table` · group: Outstanding, alerts & rates · Phase 2 · phone: baad me

1. **Naam:** Stock Table
2. **Pata:** website par: /insights/stock-table. Pipeline: `GET /api/owner-app/v1/reports/insights.stock-table`. Website ka apna address (jahan se number aata hai): `/api/inventory-reports/valuation`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Stock Table: Website ka Insight page isi report (stock valuation) ka jawab dikhata hai.
5. **Iraada:** Website ki Stock Valuation phone par: wahi tiles, wahi tables, wahi jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = har site. |
   | `items` | Items | kai chun sakte hain | global list `items` | owner chunta hai |  |
   | `parties` | Suppliers | kai chun sakte hain | global list `parties` | owner chunta hai |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = website ka apna shuru. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `amount_min` | Closing Value Min | number | — | owner chunta hai |  |
   | `amount_max` | Closing Value Max | number | — | owner chunta hai |  |
   | `keyword` | Item / Keyword | likha hua | — | owner chunta hai | Website ka 'Search item...' dabba. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
8. **Global lists aur levels:** levels: Report → Tables (100 rows per page).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `items` (Items): global list `items` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `parties` (Suppliers): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Reports Hub

`reports-hub` · group: Outstanding, alerts & rates · Phase 2 · phone: baad me

1. **Naam:** Reports Hub
2. **Pata:** website par: /reports/hub. Pipeline: `GET /api/owner-app/v1/reports/reports-hub`. Website ka apna address (jahan se number aata hai): `/api/reports/catalog`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Website ki saari report families; line dabao = wahi report.
5. **Iraada:** Website ki saari report families; line dabao = wahi report.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Ginti pipeline ki apni list se (website catalogs ka snapshot).
8. **Global lists aur levels:** levels: Family → Report.
   - Is report me chunne wali koi list nahi.
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na mile to 'Is filter me kuch nahi.' Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

