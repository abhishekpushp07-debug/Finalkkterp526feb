# Report-by-report verification — pocket list (Phases 11–20)

Source: preview `/catalog` for ST7301 Owner on 2026-12-13 (240 ids = 215 top-level + 25 drill levels). One pocket = one report. Each phase = 24 report pockets + pocket 25 (phase wrap-up). If the live catalog differs when a phase starts, the phase uses the live list and notes the change.

## Phase 11
| Pocket | Report id | Name | Group | Level of |
|---|---|---|---|---|
| 1 | `current-status` | Current Status | current-status | — |
| 2 | `current-status.entries` | Current Status · entries behind a tab | current-status | current-status |
| 3 | `current-status.fdbg` | Current Status · FD / BG (sirf jaankari) | current-status | current-status |
| 4 | `total-party-dues` | Total Party Dues | total-party-dues | — |
| 5 | `total-party-dues.type` | Total Party Dues · one Individual type | total-party-dues | total-party-dues |
| 6 | `total-party-dues.party` | Total Party Dues · one Individual | total-party-dues | total-party-dues.type |
| 7 | `company-insights` | Company Insights | company-insights | — |
| 8 | `company-insights.kpi` | Company Insights · card detail | company-insights | company-insights |
| 9 | `company-insights.drill` | Company Insights · card popup (27 cards) | company-insights | company-insights |
| 10 | `company-insights.suppliers` | Concurrent Supplier Report | company-insights | company-insights |
| 11 | `company-insights.parties` | Concurrent Party (Except Suppliers) | company-insights | company-insights |
| 12 | `company-insights.site-suppliers` | Concurrent Site Report | company-insights | company-insights |
| 13 | `company-insights.site-parties` | Concurrent Party Report (Site-wise) | company-insights | company-insights |
| 14 | `company-insights.loans` | Loan Aggregate Report | company-insights | company-insights |
| 15 | `company-insights.expenses` | Aggregate All Expense | company-insights | company-insights |
| 16 | `universal-report` | Universal Report (paanchon books) | universal-report | — |
| 17 | `dues-advance-book` | Dues & Advance Book | books | — |
| 18 | `bank-book` | Bank Book | books | — |
| 19 | `loan-interest` | Loan & Interest | books | — |
| 20 | `site-cost` | Site Cost | books | — |
| 21 | `cash-day-book` | Cash Day Book | books | — |
| 22 | `audit-book` | Audit (CA) | books | — |
| 23 | `dues-advance-book.type` | Dues & Advance Book · one Individual type | books | dues-advance-book |
| 24 | `dues-advance-book.party` | Dues & Advance Book · one Individual | books | dues-advance-book.type |
| 25 | — | Phase 11 wrap-up: REPORTS-CHECK.md rows, screenshots index, fixes list, website findings | — | — |

## Phase 12
| Pocket | Report id | Name | Group | Level of |
|---|---|---|---|---|
| 1 | `cash-day-book.site` | Cash Day Book · one site | books | cash-day-book |
| 2 | `audit-book.section` | Audit (CA) · one section | books | audit-book |
| 3 | `audit-book.master` | CA Master Book | books | audit-book |
| 4 | `ledger` | Individual ledger (har type) | ledgers | — |
| 5 | `lender-statements` | Lender Statements (monthly) | ledgers | — |
| 6 | `lender-statements.loan` | Lender Statement · one loan | ledgers | lender-statements |
| 7 | `p2.deal-summary` | P2 Deal Summary | p2 | — |
| 8 | `p2.pending` | P2 Pending (Outstanding) | p2 | — |
| 9 | `p2.receipts` | P2 Receipts Register | p2 | — |
| 10 | `p2.commission-cost` | P2 Commission Cost | p2 | — |
| 11 | `p2.party-statement` | P2 Party Statement | p2 | — |
| 12 | `pc.register` | PC Register | pc | — |
| 13 | `pc.site-wise` | Site-wise PC | pc | — |
| 14 | `pc.officer-wise` | Officer-wise PC | pc | — |
| 15 | `pc.summary` | PC Summary | pc | — |
| 16 | `pc.group` | PC · one site / officer | pc | pc.site-wise |
| 17 | `subcontract.report` | Subcontract Report | subcontract | — |
| 18 | `subcontract.cards` | Subcontract cards | subcontract | — |
| 19 | `subcontract.contractor` | Subcontract Report · one subcontractor | subcontract | subcontract.report |
| 20 | `real-stock-status` | Real Stock Status | work-programme | — |
| 21 | `work-programme` | Work Programme | work-programme | — |
| 22 | `tds-register` | TDS Register | govt-money | — |
| 23 | `salary-tds-pending` | Salary TDS — Govt ko dena baaki | govt-money | — |
| 24 | `tax-summary` | Tax Summary (GST + TDS) | govt-money | — |
| 25 | — | Phase 12 wrap-up: REPORTS-CHECK.md rows, screenshots index, fixes list, website findings | — | — |

## Phase 13
| Pocket | Report id | Name | Group | Level of |
|---|---|---|---|---|
| 1 | `employee-tracking` | Employee Tracking · Roz ki report | employee-tracking | — |
| 2 | `employee-tracking.team` | Employee Tracking · Sab employees | employee-tracking | — |
| 3 | `employee-tracking.weekly` | Employee Tracking · Monday report | employee-tracking | — |
| 4 | `employee-tracking.me` | Employee Tracking · Mera samay | employee-tracking | — |
| 5 | `employee-tracking.score` | Employee Tracking · Mahine ka score | employee-tracking | — |
| 6 | `employee-tracking.person` | Employee Tracking · one employee (Roz ki report) | employee-tracking | employee-tracking |
| 7 | `employee-tracking.days` | Employee Tracking · one employee's days | employee-tracking | employee-tracking.team |
| 8 | `employee-tracking.day` | Employee Tracking · one day | employee-tracking | employee-tracking.days |
| 9 | `employee-tracking.checks` | Employee Tracking · checking decisions of a day | employee-tracking | employee-tracking.day |
| 10 | `employee-tracking.activity` | Employee Tracking · edits and photos of a day | employee-tracking | employee-tracking.day |
| 11 | `global-history` | Global history | global-history | — |
| 12 | `checking` | Checking dashboard (sirf dekhna) | checking | — |
| 13 | `register.bills` | Bills Register | registers | — |
| 14 | `register.payments` | Payments Register | registers | — |
| 15 | `register.challans` | Supplier Challan Register | registers | — |
| 16 | `register.govt-receipts` | Govt Receipts (RA) Register | registers | — |
| 17 | `register.other-income` | Other Income Register | registers | — |
| 18 | `register.daily-kharch` | Daily Kharch Register | registers | — |
| 19 | `register.site-transfers` | Site Transfer Register | registers | — |
| 20 | `register.salary` | Salary Register | registers | — |
| 21 | `register.labour` | Labour Register | registers | — |
| 22 | `register.fee` | Fee Register | registers | — |
| 23 | `register.kiraya` | Kiraya Register | registers | — |
| 24 | `register.trip` | Trip Register | registers | — |
| 25 | — | Phase 13 wrap-up: REPORTS-CHECK.md rows, screenshots index, fixes list, website findings | — | — |

## Phase 14
| Pocket | Report id | Name | Group | Level of |
|---|---|---|---|---|
| 1 | `stock-ledger` | Stock Ledger | registers | — |
| 2 | `register.other-expenses` | Other Expenses (Total Expense) | registers | — |
| 3 | `register.roznamcha` | Roznamcha Register | registers | — |
| 4 | `register.salary-payments` | Salary Payments Register | registers | — |
| 5 | `register.p2-deals` | P2 Deals Register | registers | — |
| 6 | `register.loans` | Loans Register | registers | — |
| 7 | `register.fd-bg` | FD & BG Register | registers | — |
| 8 | `register.inventory-transactions` | Inventory Transactions Register | registers | — |
| 9 | `expense.summary` | Total Expense Summary | expense-reports | — |
| 10 | `expense.by-site` | Site-wise Comparison | expense-reports | — |
| 11 | `expense.by-category` | Category Breakdown | expense-reports | — |
| 12 | `expense.monthly-trend` | Monthly Trend | expense-reports | — |
| 13 | `expense.cash-vs-accrual` | Cash vs Accrual Split | expense-reports | — |
| 14 | `expense.top-expenses` | Top Expenses | expense-reports | — |
| 15 | `expense.by-party` | Party-wise Expense | expense-reports | — |
| 16 | `expense.checking-status` | Verification Status | expense-reports | — |
| 17 | `expense.daily` | Daily Report | expense-reports | — |
| 18 | `inventory.valuation` | Stock Valuation | inventory-reports | — |
| 19 | `inventory.movement` | Stock Movement | inventory-reports | — |
| 20 | `inventory.low-stock` | Low Stock Alert | inventory-reports | — |
| 21 | `inventory.by-item` | Item-wise Summary | inventory-reports | — |
| 22 | `inventory.by-site` | Site-wise Distribution | inventory-reports | — |
| 23 | `inventory.rate-history` | Rate History | inventory-reports | — |
| 24 | `inventory.supplier-purchase` | Supplier Purchase | inventory-reports | — |
| 25 | — | Phase 14 wrap-up: REPORTS-CHECK.md rows, screenshots index, fixes list, website findings | — | — |

## Phase 15
| Pocket | Report id | Name | Group | Level of |
|---|---|---|---|---|
| 1 | `inventory.consumption` | Consumption Analysis | inventory-reports | — |
| 2 | `inventory.dead-stock` | Dead Stock | inventory-reports | — |
| 3 | `inventory.transfers` | Transfer Summary | inventory-reports | — |
| 4 | `transfer.summary` | Transfer Summary | site-transfer-reports | — |
| 5 | `transfer.in-transit` | In Transit | site-transfer-reports | — |
| 6 | `transfer.by-source` | By Source Site | site-transfer-reports | — |
| 7 | `transfer.by-destination` | By Destination Site | site-transfer-reports | — |
| 8 | `transfer.by-item` | Item-wise Transfers | site-transfer-reports | — |
| 9 | `transfer.register` | Transfer Register | site-transfer-reports | — |
| 10 | `transfer.value-impact` | Value Impact | site-transfer-reports | — |
| 11 | `transfer.warehouse-movement` | Warehouse Movement | site-transfer-reports | — |
| 12 | `transfer.delayed-receipts` | Delayed Receipts | site-transfer-reports | — |
| 13 | `transfer.exceptions` | Exceptions | site-transfer-reports | — |
| 14 | `fdbg.fd-summary` | FD Summary | fd-bg-reports | — |
| 15 | `fdbg.fd-maturity` | FD Maturity Calendar | fd-bg-reports | — |
| 16 | `fdbg.fd-ledger` | FD Ledger (In/Out) | fd-bg-reports | — |
| 17 | `fdbg.bg-summary` | BG Summary | fd-bg-reports | — |
| 18 | `fdbg.bg-charges` | BG Charges Register | fd-bg-reports | — |
| 19 | `fdbg.fd-bg-linked` | FD Linked to BG | fd-bg-reports | — |
| 20 | `roznamcha.wallet-balances` | Wallet Balances | roznamcha-reports | — |
| 21 | `roznamcha.transfers-summary` | Transfers Summary | roznamcha-reports | — |
| 22 | `roznamcha.site-expenses` | Site Cash Spent | roznamcha-reports | — |
| 23 | `roznamcha.staff-expenses` | Staff Cash Spent | roznamcha-reports | — |
| 24 | `roznamcha.pending-expenses` | Pending Unchecked | roznamcha-reports | — |
| 25 | — | Phase 15 wrap-up: REPORTS-CHECK.md rows, screenshots index, fixes list, website findings | — | — |

## Phase 16
| Pocket | Report id | Name | Group | Level of |
|---|---|---|---|---|
| 1 | `full.financial.summary` | Financial Summary Dashboard | full-reports | — |
| 2 | `full.financial.bills-analysis` | Bills Analysis | full-reports | — |
| 3 | `full.financial.payments-analysis` | Payments Analysis | full-reports | — |
| 4 | `full.financial.receipts-analysis` | Govt Receipts Analysis | full-reports | — |
| 5 | `full.financial.expenses-analysis` | Expenses Analysis | full-reports | — |
| 6 | `full.financial.cash-flow` | Cash Flow Statement | full-reports | — |
| 7 | `full.financial.profitability` | Profitability Analysis | full-reports | — |
| 8 | `full.financial.tax-summary` | Tax Summary | full-reports | — |
| 9 | `full.financial.bank-reconciliation` | Bank Reconciliation | full-reports | — |
| 10 | `full.financial.outstanding-payables` | Outstanding Payables | full-reports | — |
| 11 | `full.financial.outstanding-receivables` | Outstanding Receivables | full-reports | — |
| 12 | `full.inventory.stock-summary` | Stock Summary | full-reports | — |
| 13 | `full.inventory.movement-summary` | Stock Movement | full-reports | — |
| 14 | `full.inventory.grn-register` | GRN Register | full-reports | — |
| 15 | `full.inventory.consumption-analysis` | Consumption Analysis | full-reports | — |
| 16 | `full.inventory.transfer-register` | Transfer Register | full-reports | — |
| 17 | `full.inventory.reorder-analysis` | Reorder Analysis | full-reports | — |
| 18 | `full.inventory.abc-analysis` | ABC Analysis | full-reports | — |
| 19 | `full.inventory.dead-stock` | Dead Stock | full-reports | — |
| 20 | `full.inventory.rate-variance` | Rate Variance | full-reports | — |
| 21 | `full.inventory.supplier-wise-purchase` | Supplier-wise Purchase | full-reports | — |
| 22 | `full.inventory.site-wise-stock` | Site-wise Stock | full-reports | — |
| 23 | `full.inventory.expiry-tracking` | Expiry Tracking | full-reports | — |
| 24 | `full.projects.overview` | Project Overview | full-reports | — |
| 25 | — | Phase 16 wrap-up: REPORTS-CHECK.md rows, screenshots index, fixes list, website findings | — | — |

## Phase 17
| Pocket | Report id | Name | Group | Level of |
|---|---|---|---|---|
| 1 | `full.projects.site-performance` | Site Performance | full-reports | — |
| 2 | `full.projects.cost-analysis` | Cost Analysis | full-reports | — |
| 3 | `full.projects.progress-tracking` | Progress Tracking | full-reports | — |
| 4 | `full.projects.resource-utilization` | Resource Utilization | full-reports | — |
| 5 | `full.projects.material-consumption-vs-budget` | Material vs Budget | full-reports | — |
| 6 | `full.projects.labour-analysis` | Labour Analysis | full-reports | — |
| 7 | `full.projects.equipment-utilization` | Equipment Utilization | full-reports | — |
| 8 | `full.projects.subcontractor-performance` | Subcontractor Performance | full-reports | — |
| 9 | `full.projects.daily-progress` | Daily Progress | full-reports | — |
| 10 | `full.projects.weekly-summary` | Weekly Summary | full-reports | — |
| 11 | `full.projects.monthly-review` | Monthly Review | full-reports | — |
| 12 | `full.parties.supplier-analysis` | Supplier Analysis | full-reports | — |
| 13 | `full.parties.ledger.party` | Party Ledger | full-reports | — |
| 14 | `full.parties.subcontractor-analysis` | Subcontractor Analysis | full-reports | — |
| 15 | `full.parties.labour-contractor-analysis` | Labour Contractor Analysis | full-reports | — |
| 16 | `full.parties.outstanding-summary` | Outstanding Summary | full-reports | — |
| 17 | `full.parties.payment-history` | Payment History | full-reports | — |
| 18 | `full.parties.credit-analysis` | Credit Analysis | full-reports | — |
| 19 | `full.parties.new-parties` | New Parties | full-reports | — |
| 20 | `full.parties.inactive-parties` | Inactive Parties | full-reports | — |
| 21 | `full.parties.rate-comparison` | Rate Comparison | full-reports | — |
| 22 | `full.parties.compliance-status` | Compliance Status | full-reports | — |
| 23 | `full.parties.transaction-summary` | Transaction Summary | full-reports | — |
| 24 | `full.operations.challan-register` | Challan Register | full-reports | — |
| 25 | — | Phase 17 wrap-up: REPORTS-CHECK.md rows, screenshots index, fixes list, website findings | — | — |

## Phase 18
| Pocket | Report id | Name | Group | Level of |
|---|---|---|---|---|
| 1 | `full.operations.checking-status` | Checking Status | full-reports | — |
| 2 | `full.operations.approval-workflow` | Approval Workflow | full-reports | — |
| 3 | `full.operations.audit-trail` | Audit Trail | full-reports | — |
| 4 | `full.operations.user-activity` | User Activity | full-reports | — |
| 5 | `full.operations.data-quality` | Data Quality | full-reports | — |
| 6 | `full.operations.document-aging` | Document Aging | full-reports | — |
| 7 | `full.operations.exception-report` | Exception Report | full-reports | — |
| 8 | `full.operations.compliance-checklist` | Compliance Checklist | full-reports | — |
| 9 | `full.operations.kpi-dashboard` | KPI Dashboard | full-reports | — |
| 10 | `full.operations.mismatch-report` | Challan-Bill Mismatch | full-reports | — |
| 11 | `full.operations.summary-dashboard` | Operations Summary | full-reports | — |
| 12 | `salary.salary-register` | Salary Register | salary-reports | — |
| 13 | `salary.site-cost-summary` | Site-wise Salary Cost | salary-reports | — |
| 14 | `salary.staff-ledger-summary` | Staff Salary Ledger | salary-reports | — |
| 15 | `salary.payment-status` | Payment Status | salary-reports | — |
| 16 | `salary.components-breakdown` | Components Breakdown | salary-reports | — |
| 17 | `salary.designation-summary` | Designation Summary | salary-reports | — |
| 18 | `salary.total-report` | Total Report | salary-reports | — |
| 19 | `salary.ctc-site-wise` | Site-wise CTC | salary-reports | — |
| 20 | `salary.ctc-month-wise` | Month-wise CTC | salary-reports | — |
| 21 | `salary.ctc-period-wise` | Period-wise CTC | salary-reports | — |
| 22 | `quick.suppliers.due-summary` | Supplier Due Summary | quick-reports | — |
| 23 | `quick.suppliers.transactions` | Supplier Transactions | quick-reports | — |
| 24 | `quick.suppliers.item-spend` | Supplier Item Spend | quick-reports | — |
| 25 | — | Phase 18 wrap-up: REPORTS-CHECK.md rows, screenshots index, fixes list, website findings | — | — |

## Phase 19
| Pocket | Report id | Name | Group | Level of |
|---|---|---|---|---|
| 1 | `quick.suppliers.rate-compare` | Supplier Rate Compare | quick-reports | — |
| 2 | `quick.suppliers.unchecked` | Supplier Unchecked List | quick-reports | — |
| 3 | `quick.sites.money-snapshot` | Site Money Snapshot | quick-reports | — |
| 4 | `quick.sites.cost-split` | Site Cost Split | quick-reports | — |
| 5 | `quick.sites.material-summary` | Site Material Summary | quick-reports | — |
| 6 | `quick.sites.due-snapshot` | Site Due Snapshot | quick-reports | — |
| 7 | `quick.sites.unchecked-control` | Site Unchecked Control | quick-reports | — |
| 8 | `quick.people.party-summary` | Party Summary | quick-reports | — |
| 9 | `quick.people.transactions` | Party Transactions | quick-reports | — |
| 10 | `quick.people.staff-advance` | Staff Salary & Advance | quick-reports | — |
| 11 | `quick.people.labour-subcontract` | Labour / Subcontract Summary | quick-reports | — |
| 12 | `quick.people.lender-interest` | Lender & Interest | quick-reports | — |
| 13 | `quick.company.money-summary` | Company Money Summary | quick-reports | — |
| 14 | `quick.company.gross-profit` | Simple Gross Profit | quick-reports | — |
| 15 | `quick.company.net-profit` | Simple Net Profit | quick-reports | — |
| 16 | `quick.company.where-money-went` | Where Money Went | quick-reports | — |
| 17 | `quick.company.cashflow` | Cashflow Simple | quick-reports | — |
| 18 | `quick.company.detailed-analysis` | Detailed Company Analysis | quick-reports | — |
| 19 | `quick.payments.summary` | Payment Summary | quick-reports | — |
| 20 | `quick.payments.by-bank` | Payments by Bank | quick-reports | — |
| 21 | `quick.payments.by-party-type` | Payments by Party Type | quick-reports | — |
| 22 | `quick.payments.due-vs-paid` | Due vs Paid | quick-reports | — |
| 23 | `quick.payments.recent` | Recent Payments | quick-reports | — |
| 24 | `wp.S1-stock-vs-planned` | Stock vs Planned Requirement | wp-reports | — |
| 25 | — | Phase 19 wrap-up: REPORTS-CHECK.md rows, screenshots index, fixes list, website findings | — | — |

## Phase 20
| Pocket | Report id | Name | Group | Level of |
|---|---|---|---|---|
| 1 | `wp.S2-upcoming-need` | Next 30/60/90 Day Need vs Stock | wp-reports | — |
| 2 | `wp.S3-availability-risk` | Stage-wise Material Availability Risk | wp-reports | — |
| 3 | `wp.S4-movement-variance` | Stock Movement vs Plan Variance (Monthly) | wp-reports | — |
| 4 | `wp.S5-excess-stock` | Excess / Dead Stock vs Plan | wp-reports | — |
| 5 | `wp.T1-planned-vs-achieved` | Planned% vs Achieved% (Stage-Month) | wp-reports | — |
| 6 | `wp.T2-slippage` | Slippage & Critical Stages | wp-reports | — |
| 7 | `wp.M1-target-vs-executed` | Stage-wise Target vs Executed | wp-reports | — |
| 8 | `wp.M2-material-by-stage` | Material-wise Consumption by Stage (Pivot) | wp-reports | — |
| 9 | `wp.M3-monthly-trend` | Monthly Consumption Trend vs Target | wp-reports | — |
| 10 | `wp.R1-stage-stock-summary` | Stage-wise Stock Summary | wp-reports | — |
| 11 | `wp.R2-stage-material-inflow` | Stage-wise Material Inflow | wp-reports | — |
| 12 | `wp.R3-stage-consumption-vs-target` | Stage-wise Consumption vs WP Target | wp-reports | — |
| 13 | `outstanding.payables` | Outstanding Payables | outstanding | — |
| 14 | `outstanding.receivables` | Outstanding Receivables | outstanding | — |
| 15 | `category-kharch` | Category Kharch Report | outstanding | — |
| 16 | `owner-alerts` | Owner Alerts | outstanding | — |
| 17 | `audit-trail` | Audit Trail | outstanding | — |
| 18 | `market-rates` | Rate Intelligence | outstanding | — |
| 19 | `wallet-ledger` | Wallet ledger | outstanding | — |
| 20 | `staff-ledger` | Staff ledger | outstanding | — |
| 21 | `insights.material-rates` | Material Rates | outstanding | — |
| 22 | `insights.low-stock` | Low Stock Alert | outstanding | — |
| 23 | `insights.stock-table` | Stock Table | outstanding | — |
| 24 | `reports-hub` | Reports Hub | outstanding | — |
| 25 | — | Phase 20 wrap-up: REPORTS-CHECK.md rows, screenshots index, fixes list, website findings | — | — |
