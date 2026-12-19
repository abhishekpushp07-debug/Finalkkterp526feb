# CROSS-REPORT — one figure, every report that shows it

Test-side only (`scripts/p74/cross74.py` + `write74.py`), read-only, ST7301 owner, the live recording of 19 Dec 2026 (a line says when its answer is older). The app shows every figure as the website sends it and computes nothing.
Match: each report is compared with the first report in the row that has the same end date (same start too, for a period figure); "base" = that first report, "other period" = no other report with the same dates.

Part A: 54 shared figures, 11 differ. Part A2: 31 per-name pairs, 8 differ. Part B: 149 labels in 2+ reports, all listed (100 %).

## A. Shared figures (the Phase 70–73 cross checks)

### Bank balance · S4T19358 Bank — same
Compared as of the end date.
- `bank-book?bank=655a7ef4-1c96-4f8e-9ea6-37d462d5d757` › Closing balance: **−78,97,335.68** (2026-01-01 → 2026-12-19) — base
- `full.financial.bank-reconciliation` › Bank-wise: **−78,97,335.68** (2026-04-01 → 2026-12-19) — yes
- `quick.company.money-summary` › Every bank: **−78,97,335.68** (All recorded history → 2026-12-19) — yes
- `current-status` — not sent

### All banks · closing balance — same
Compared as of the end date.
- `full.financial.bank-reconciliation` › Closing balance (all banks): **−80,56,005.68** (2026-04-01 → 2026-12-19) — base
- `quick.company.money-summary` › Bank: **−80,56,005.68** (All recorded history → 2026-12-19) — yes

### Bank + cash · closing — same
Compared as of the end date.
- `quick.company.money-summary` › Bank + cash: **−80,41,204.68** (All recorded history → 2026-12-19) — base
- `quick.company.cashflow` › Closing (bank + cash): **−80,41,204.68** (All recorded history → 2026-12-19) — yes
- `full.financial.cash-flow` › Closing (bank + cash): **−80,41,204.68** (2026-04-01 → 2026-12-19) — yes

### Cash in wallets · closing — same
Compared as of the end date.
- `quick.company.money-summary` › Cash in wallets: **14,801.00** (All recorded history → 2026-12-19) — base
- `cash-day-book` › Closing (wallets): **14,801.00** (2026-12-19 → 2026-12-19) — yes
- `roznamcha.wallet-balances` › total balance: **14,801.00** (All recorded history → 2026-12-19) — yes

### Party dues (all parties) — differs → NC-4
Compared as of the end date.
- `total-party-dues` › Total Dues: **1,85,26,054.02** (to 2026-12-19) — base
- `dues-advance-book` › Kul Dues: **1,85,26,054.02** (to 2026-12-19) — yes
- `quick.people.party-summary` › verified gross payables: **2,35,02,248.57** (All recorded history → 2026-12-19) — no
- `quick.company.money-summary` › You owe: **2,35,02,248.57** (All recorded history → 2026-12-19) — no

### Advance with parties — same
Compared as of the end date.
- `total-party-dues` › Advance with them: **9,86,365.00** (to 2026-12-19) — base
- `dues-advance-book` › Kul Advance: **9,86,365.00** (to 2026-12-19) — yes

### Supplier dues — same → explained (advance kept apart)
Compared as of the end date.
- `total-party-dues` › Party types: **29,50,746.09** (to 2026-12-19) — base
- `company-insights` › Dues — Supplier: **29,50,746.09** (2026-04-01 → 2026-12-19) — yes

### Owed to you — same
Compared as of the end date.
- `quick.company.money-summary` › Owed to you: **60,54,646.14** (All recorded history → 2026-12-19) — base
- `quick.people.party-summary` › verified gross receivables: **60,54,646.14** (All recorded history → 2026-12-19) — yes

### Loan principal outstanding — differs → NC-5
Compared as of the end date.
- `register.loans` › Principal outstanding: **9,200.00** (2026-04-01 → 2026-12-19) — base
- `total-party-dues` › Loan principal due: **9,200.00** (to 2026-12-19) — yes
- `loan-interest` › Closing principal: **8,000.00** (2026-01-01 → 2026-12-19) — no
- `company-insights.loans` › Outstanding: **33,600.00** (to 2026-12-17 · recorded 2026-12-17) — other period

### FD principal (active FDs) — differs → NC-6
Compared as of the end date.
- `register.fd-bg` › FD principal (funded): **13,20,150.00** (2026-04-01 → 2026-12-19) — base
- `fdbg.fd-summary` › FD principal (funded): **13,20,150.00** (All recorded history → 2026-12-19) — yes
- `quick.company.money-summary` › FD principal: **13,20,150.00** (All recorded history → 2026-12-19) — yes
- `current-status` › Chalu FD: **13,20,150.00** (2026-04-01 → 2026-12-19) — yes
- `company-insights` › Active Fixed Deposits: **14,78,050.00** (2026-04-01 → 2026-12-19) — no

### BG exposure (active BGs) — same
Compared as of the end date.
- `register.fd-bg` › Active BG exposure: **2,06,910.00** (2026-04-01 → 2026-12-19) — base
- `fdbg.bg-summary` › Active BG exposure: **2,06,910.00** (All recorded history → 2026-12-19) — yes
- `current-status` › Chalu BG: **2,06,910.00** (2026-04-01 → 2026-12-19) — yes
- `company-insights` › Active Bank Guarantees: **2,06,910.00** (2026-04-01 → 2026-12-19) — yes

### Net profit — same where the dates match
Compared for the period.
- `full.financial.profitability` › Net profit: **−96,14,563.32** (2026-04-01 → 2026-12-19) — base
- `quick.company.net-profit` › Net profit: **−96,14,563.32** (All recorded history → 2026-12-19) — other period
- `company-insights` › Net Profit (All Income: **−96,14,563.32** (2026-04-01 → 2026-12-19) — yes
- `quick.company.detailed-analysis` › Insights net profit: **−96,14,563.32** (2026-04-01 → 2026-12-19) — yes

### Gross profit — dates differ (not compared)
Compared for the period.
- `full.financial.profitability` › Gross profit: **−96,49,492.27** (2026-04-01 → 2026-12-19) — other period
- `quick.company.gross-profit` › Gross profit: **−96,49,492.27** (All recorded history → 2026-12-19) — other period

### Total expense — same where the dates match
Compared for the period.
- `current-status` › Total Expense: **98,98,410.27** (2026-04-01 → 2026-12-19) — base
- `company-insights` › Total Expense (Bills: **98,98,410.27** (2026-04-01 → 2026-12-19) — yes
- `full.financial.profitability` › Total cost: **98,98,410.27** (2026-04-01 → 2026-12-19) — yes
- `expense.summary` › Total cost: **98,98,410.27** (All recorded history → 2026-12-19) — other period
- `company-insights.expenses` › 1. Total Expense: **98,98,407.27** (2026-04-01 → 2026-12-17 · recorded 2026-12-17) — other period

### Loan interest paid — same where the dates match → info (periods differ)
Compared for the period.
- `register.loans` › Interest paid (byaaj: **928.00** (2026-04-01 → 2026-12-19) — base
- `company-insights` › Interest Expense (Byaaj: **928.00** (2026-04-01 → 2026-12-19) — yes
- `loan-interest` › Interest cash paid: **878.00** (2026-01-01 → 2026-12-19) — other period

### Net paid (all payments) — same
Compared for the period.
- `register.payments` › Net paid: **70,80,025.58** (2026-04-01 → 2026-12-19) — base
- `full.financial.payments-analysis` › Net paid: **70,80,025.58** (2026-04-01 → 2026-12-19) — yes
- `quick.payments.summary` › Net paid: **70,80,025.58** (All recorded history → 2026-12-19) — base
- `quick.payments.by-bank` › Net paid: **70,80,025.58** (All recorded history → 2026-12-19) — yes
- `quick.payments.by-party-type` › Net paid: **70,80,025.58** (All recorded history → 2026-12-19) — yes
- `full.parties.payment-history` › Net paid: **70,80,025.58** (2026-04-01 → 2026-12-19) — yes
- `full.operations.kpi-dashboard` › Paid out: **70,80,025.58** (2026-04-01 → 2026-12-19) — yes
- `register.payments` › Total Amount: **70,80,025.58** (2026-04-01 → 2026-12-19) — yes

### Paid from bank — same
Compared for the period.
- `register.payments` › Bank: **70,78,639.58** (2026-04-01 → 2026-12-19) — base
- `full.financial.payments-analysis` › Bank: **70,78,639.58** (2026-04-01 → 2026-12-19) — yes
- `quick.payments.summary` › Bank: **70,78,639.58** (All recorded history → 2026-12-19) — base
- `quick.payments.by-bank` › Bank: **70,78,639.58** (All recorded history → 2026-12-19) — yes
- `quick.payments.by-party-type` › Bank: **70,78,639.58** (All recorded history → 2026-12-19) — yes
- `full.parties.payment-history` › Bank: **70,78,639.58** (2026-04-01 → 2026-12-19) — yes

### Bills · invoice value — same where the dates match
Compared for the period.
- `register.bills` › Invoice value: **1,10,97,445.93** (2026-04-01 → 2026-12-19) — base
- `full.financial.bills-analysis` › Invoice value: **1,10,97,445.93** (2026-04-01 → 2026-12-19) — yes
- `register.bills` › Total Amount: **1,10,97,445.93** (2026-04-01 → 2026-12-19) — yes
- `full.parties.supplier-analysis` › period invoice face: **1,10,97,445.93** (2026-04-01 → 2026-12-19) — yes
- `quick.suppliers.due-summary` › period invoice face: **1,10,97,445.93** (All recorded history → 2026-12-19) — other period

### Bills · outstanding — same
Compared for the period.
- `register.bills` › Outstanding: **1,10,94,844.93** (2026-04-01 → 2026-12-19) — base
- `full.financial.bills-analysis` › Outstanding: **1,10,94,844.93** (2026-04-01 → 2026-12-19) — yes

### Challans · still to bill — differs → NC-23
Compared as of the end date.
- `register.challans` › To bill: **35,490.82** (2026-04-01 → 2026-12-19) — base
- `full.operations.mismatch-report` › Still to bill: **35,490.82** (2026-04-01 → 2026-12-19) — yes
- `full.operations.approval-workflow` › Value to bill: **34,447.62** (All recorded history → 2026-12-19) — no

### Gross payables (we owe) — same
Compared as of the end date.
- `quick.people.party-summary` › verified gross payables: **2,35,02,248.57** (All recorded history → 2026-12-19) — base
- `full.parties.credit-analysis` › We owe: **2,35,02,248.57** (All recorded history → 2026-12-19) — yes
- `quick.company.money-summary` › You owe: **2,35,02,248.57** (All recorded history → 2026-12-19) — yes

### Gross receivables (they owe us) — same
Compared as of the end date.
- `quick.people.party-summary` › verified gross receivables: **60,54,646.14** (All recorded history → 2026-12-19) — base
- `full.parties.credit-analysis` › They owe us: **60,54,646.14** (All recorded history → 2026-12-19) — yes
- `quick.company.money-summary` › Owed to you: **60,54,646.14** (All recorded history → 2026-12-19) — yes

### Supplier dues — same where the dates match → explained (advance kept apart)
Compared as of the end date.
- `total-party-dues` › Party types: **29,50,746.09** (to 2026-12-19) — base
- `total-party-dues.type?type=supplier` › Dues · 71 parties: **29,50,746.09** (to 2026-12-19) — yes
- `quick.people.transactions?party_types=supplier` › closing balance: **27,60,293.09** (All recorded history → Latest recorded) — other period

### Retention held — differs → NC-9
Compared as of the end date.
- `register.bills` › Retention held: **6,438.86** (2026-04-01 → 2026-12-19) — base
- `subcontract.report` › Retention roka: **6,438.86** (to 2026-12-19) — yes
- `full.parties.credit-analysis` › Per party: **7,388.86** (All recorded history → 2026-12-19) — no
- `quick.suppliers.transactions` › closing held retention: **7,388.86** (All recorded history → 2026-12-19) — no

### Individual TDS held — differs → NC-9
Compared as of the end date.
- `register.bills` › Individual TDS: **2,601.00** (2026-04-01 → 2026-12-19) — base
- `full.parties.credit-analysis` › Per party: **1,173.00** (All recorded history → 2026-12-19) — no
- `quick.suppliers.transactions` › closing tax due: **1,173.00** (All recorded history → 2026-12-19) — no

### Stock value (closing) — differs → NC-12
Compared as of the end date.
- `real-stock-status` › Stock value: **78,25,528.33** (to None) — base
- `inventory.valuation` › total value: **78,25,528.33** (All recorded history → 2026-12-19) — base
- `inventory.movement` › total value: **78,25,528.33** (All recorded history → 2026-12-19) — yes
- `inventory.low-stock` › total value: **78,25,528.33** (All recorded history → 2026-12-19) — yes
- `inventory.by-site` › total value: **78,25,528.33** (All recorded history → 2026-12-19) — yes
- `inventory.rate-history` › total value: **78,25,528.33** (All recorded history → 2026-12-19) — yes
- `inventory.consumption` › total value: **78,25,528.33** (All recorded history → 2026-12-19) — yes
- `inventory.dead-stock` › total value: **78,25,528.33** (All recorded history → 2026-12-19) — yes
- `quick.sites.material-summary` › closing site value: **78,25,528.33** (All recorded history → 2026-12-19) — yes
- `full.inventory.movement-summary` › closing value: **78,25,528.33** (2026-04-01 → 2026-12-19) — yes
- `stock-ledger` › Value: **78,76,773.19** (to None) — no
- `register.inventory-transactions` › Total Amount: **78,76,773.19** (2026-04-01 → 2026-12-19) — no

### Stock in (inward value) — dates differ (not compared)
Compared for the period.
- `real-stock-status` › Aaya maal (value): **78,51,150.76** (to None) — other period
- `full.inventory.movement-summary` › inward value: **78,51,150.76** (2026-04-01 → 2026-12-19) — other period

### Stock out (outward value) — dates differ (not compared)
Compared for the period.
- `real-stock-status` › Gaya maal (value): **25,622.43** (to None) — other period
- `full.inventory.movement-summary` › outward value: **25,622.43** (2026-04-01 → 2026-12-19) — other period

### Material purchased value — same
Compared as of the end date.
- `quick.sites.material-summary` › purchased value: **77,88,259.42** (All recorded history → 2026-12-19) — base
- `inventory.rate-history` › received stock value: **77,88,259.42** (All recorded history → 2026-12-19) — yes

### Material consumed value — same where the dates match
Compared for the period.
- `quick.sites.material-summary` › consumed value: **986.09** (All recorded history → 2026-12-19) — base
- `inventory.consumption` › issued value: **986.09** (All recorded history → 2026-12-19) — yes
- `full.inventory.consumption-analysis` › net consumed value: **986.09** (2026-04-01 → 2026-12-19) — other period

### Total cost — same where the dates match
Compared for the period.
- `full.projects.cost-analysis` › total cost: **98,98,410.27** (2026-04-01 → 2026-12-19) — base
- `quick.sites.money-snapshot` › total cost: **98,98,410.27** (All recorded history → 2026-12-19) — base
- `quick.sites.cost-split` › total: **98,98,410.27** (All recorded history → 2026-12-19) — yes
- `full.projects.overview` › total spent: **98,98,410.27** (to None) — other period
- `current-status` › Total Expense: **98,98,410.27** (2026-04-01 → 2026-12-19) — yes
- `company-insights` › Total Expense (Bills: **98,98,410.27** (2026-04-01 → 2026-12-19) — yes

### Salary cost — same where the dates match
Compared for the period.
- `full.projects.cost-analysis` › salary: **12,14,646.08** (2026-04-01 → 2026-12-19) — other period
- `quick.sites.money-snapshot` › salary cost: **12,14,646.08** (All recorded history → 2026-12-19) — base
- `quick.sites.cost-split` › salary: **12,14,646.08** (All recorded history → 2026-12-19) — yes

### Interest cost — same where the dates match
Compared for the period.
- `full.projects.cost-analysis` › interest: **928.00** (2026-04-01 → 2026-12-19) — other period
- `quick.sites.money-snapshot` › interest cost: **928.00** (All recorded history → 2026-12-19) — base
- `quick.sites.cost-split` › interest: **928.00** (All recorded history → 2026-12-19) — yes

### Other cost — differs → NC-13
Compared for the period.
- `full.projects.cost-analysis` › other cost: **1,46,631.60** (2026-04-01 → 2026-12-19) — other period
- `quick.sites.cost-split` › other: **1,46,631.60** (All recorded history → 2026-12-19) — base
- `quick.sites.money-snapshot` › other cost: **8,92,820.10** (All recorded history → 2026-12-19) — no

### Bill cost — dates differ (not compared)
Compared for the period.
- `full.projects.cost-analysis` › total bills: **85,36,204.59** (2026-04-01 → 2026-12-19) — other period
- `quick.sites.money-snapshot` › bill cost: **77,90,016.09** (All recorded history → 2026-12-19) — other period

### Closing salary due — differs → NC-22
Compared as of the end date.
- `salary.staff-ledger-summary` › Closing due: **1,22,65,814.41** (All recorded history → 2026-12-19) — base
- `quick.people.staff-advance` › total salary due: **1,22,65,814.41** (to 2026-12-19) — yes
- `salary.site-cost-summary` › Due: **1,22,64,114.41** (All recorded history → 2026-12-19) — no
- `salary.payment-status` › Salary Slips: **1,22,64,114.41** (All recorded history → 2026-12-19) — no

### Salary paid — differs → NC-16
Compared as of the end date.
- `register.salary-payments` › Total Amount: **11,87,916.08** (2026-04-01 → 2026-12-19) — base
- `salary.staff-ledger-summary` › Salary paid: **11,87,916.08** (All recorded history → 2026-12-19) — yes
- `quick.people.staff-advance` › total salary: **11,87,916.08** (to 2026-12-19) — yes
- `salary.site-cost-summary` › Paid: **11,87,516.08** (All recorded history → 2026-12-19) — no
- `salary.payment-status` › Salary Slips: **11,87,516.08** (All recorded history → 2026-12-19) — no

### Gross salary — same
Compared as of the end date.
- `register.salary` › Gross: **1,37,44,957.58** (All recorded history → 2026-12-19) — base
- `salary.site-cost-summary` › Gross cost: **1,37,44,957.58** (All recorded history → 2026-12-19) — yes
- `salary.ctc-site-wise` › Gross salary: **1,37,44,957.58** (All recorded history → 2026-12-19) — yes
- `salary.staff-ledger-summary` › Gross cost (period): **1,37,44,957.58** (All recorded history → 2026-12-19) — yes
- `quick.people.staff-advance` › total salary earned: **1,37,44,957.58** (to 2026-12-19) — yes

### CTC — same
Compared as of the end date.
- `salary.site-cost-summary` › CTC: **1,38,54,621.71** (All recorded history → 2026-12-19) — base
- `salary.ctc-site-wise` › Total CTC: **1,38,54,621.71** (All recorded history → 2026-12-19) — yes
- `salary.ctc-month-wise` › Total CTC: **1,38,54,621.71** (All recorded history → 2026-12-19) — yes
- `salary.ctc-period-wise` › Total CTC: **1,38,54,621.71** (All recorded history → 2026-12-19) — yes
- `salary.staff-ledger-summary` › CTC (period): **1,38,54,621.71** (All recorded history → 2026-12-19) — yes

### Net payable (salary) — same
Compared as of the end date.
- `register.salary` › Net payable: **1,34,51,630.49** (All recorded history → 2026-12-19) — base
- `salary.payment-status` › Salary Slips: **1,34,51,630.49** (All recorded history → 2026-12-19) — yes

### Advance outstanding (staff) — differs → NC-17
Compared as of the end date.
- `salary.staff-ledger-summary` › Advance outstanding: **39,896.64** (All recorded history → 2026-12-19) — base
- `quick.people.staff-advance` › total advance pending: **41,096.64** (to 2026-12-19) — no

### Salary TDS to deposit — same
Compared as of the end date.
- `register.salary` › Salary TDS to deposit: **1,26,921.23** (All recorded history → 2026-12-19) — base
- `salary-tds-pending` › Salary TDS to deposit: **1,26,921.23** (to 2026-12-19) — yes

### Salary TDS cut — dates differ (not compared)
Compared as of the end date.
- `register.salary` › Salary TDS cut: **1,53,651.23** (All recorded history → 2026-12-19) — other period
- `tds-register` › All: **1,41,651.23** (2026-10-01 → 2026-12-31) — other period

### Individual TDS (bills) — dates differ (not compared) → info (periods differ)
Compared for the period.
- `tax-summary` › Individual TDS withheld on bills: **3,521.00** (2026-04-01 → 2026-12-19) — other period
- `tds-register` › All: **2,601.00** (2026-10-01 → 2026-12-31) — other period

### Total cost (kharcha) — same where the dates match
Compared for the period.
- `expense.summary` › Total cost: **98,98,410.27** (All recorded history → 2026-12-19) — base
- `expense.by-site` › Total cost: **98,98,410.27** (All recorded history → 2026-12-19) — yes
- `expense.by-category` › Total cost: **98,98,410.27** (All recorded history → 2026-12-19) — yes
- `expense.monthly-trend` › Total cost: **98,98,410.27** (All recorded history → 2026-12-19) — yes
- `expense.top-expenses` › Total cost: **98,98,410.27** (All recorded history → 2026-12-19) — yes
- `expense.by-party` › Total cost: **98,98,410.27** (All recorded history → 2026-12-19) — yes
- `expense.checking-status` › Total cost: **98,98,410.27** (All recorded history → 2026-12-19) — yes
- `expense.daily` › Total cost: **98,98,410.27** (All recorded history → 2026-12-19) — yes
- `register.other-expenses` › Total cost: **98,98,410.27** (2026-04-01 → 2026-12-19) — other period

### Salary kharcha (earned) — dates differ (not compared)
Compared for the period.
- `expense.summary` › Salary (earned): **12,14,646.08** (All recorded history → 2026-12-19) — other period
- `register.other-expenses` › Salary (earned): **12,14,646.08** (2026-04-01 → 2026-12-19) — other period

### P2 commission — same where the dates match
Compared for the period.
- `p2.deal-summary` › Total Commission: **7,290.00** (to 2026-12-19) — base
- `p2.commission-cost` › Commission Period: **7,290.00** (to 2026-12-19) — yes
- `register.p2-deals` › Commission: **7,290.00** (2026-04-01 → 2026-12-19) — other period
- `expense.summary` › P2 commission: **7,290.00** (All recorded history → 2026-12-19) — other period

### P2 pending — same
Compared as of the end date.
- `p2.deal-summary` › Pending: **1,90,190.00** (to 2026-12-19) — base
- `p2.pending` › Total Pending: **1,90,190.00** (to 2026-12-19) — yes
- `register.p2-deals` › Pending: **1,90,190.00** (2026-04-01 → 2026-12-19) — yes

### P2 bill value — dates differ (not compared) → info (periods differ)
Compared for the period.
- `p2.deal-summary` › Total Bill: **5,07,150.00** (to 2026-12-19) — other period
- `register.p2-deals` › Total Amount: **5,09,150.00** (2026-04-01 → 2026-12-19) — other period

### P2 received — same
Compared for the period.
- `p2.deal-summary` › Received: **91,320.00** (to 2026-12-19) — base
- `p2.receipts` › Total Received: **91,320.00** (to 2026-12-19) — yes

### Govt cash received — same
Compared for the period.
- `register.govt-receipts` › Cash received (period): **2,39,860.00** (2026-04-01 → 2026-12-19) — base
- `full.financial.receipts-analysis` › Cash received (period): **2,39,860.00** (2026-04-01 → 2026-12-19) — yes

### Govt deductions expensed — same where the dates match
Compared for the period.
- `register.govt-receipts` › Deductions expensed: **8,130.00** (2026-04-01 → 2026-12-19) — base
- `full.financial.receipts-analysis` › Deductions expensed: **8,130.00** (2026-04-01 → 2026-12-19) — yes
- `expense.summary` › Govt deductions: **8,130.00** (All recorded history → 2026-12-19) — other period

### Wallet balances (all) — same
Compared as of the end date.
- `roznamcha.wallet-balances` › total balance: **14,801.00** (All recorded history → 2026-12-19) — base
- `roznamcha.transfers-summary` › total balance: **14,801.00** (All recorded history → 2026-12-19) — yes

### Wallet spend (roznamcha) — dates differ (not compared)
Compared for the period.
- `roznamcha.site-expenses` › net spent: **281.00** (All recorded history → 2026-12-19) — other period
- `register.roznamcha` › Total Amount: **281.00** (2026-04-01 → 2026-12-19) — other period
- `category-kharch` › Payment (wallet se individual ko; total me nahi): **281.00** (2026-12-01 → 2026-12-19) — other period

## A2. Per-name lists (same name, same figure)

| Figure | Report A | Report B | Match | Lines | NC |
|---|---|---|---|---|---|
| Net paid per bank | `register.payments` | `quick.payments.by-bank` | yes | 14 matched |  |
| Net paid per bank | `register.payments` | `full.parties.payment-history` | yes | 14 matched |  |
| Net paid per bank | `quick.payments.by-bank` | `full.parties.payment-history` | yes | 14 matched |  |
| Net paid per party | `full.financial.payments-analysis` | `full.parties.payment-history` | yes | 263 matched |  |
| Party due, net of advance | `total-party-dues.type (supplier)` | `quick.people.transactions (supplier)` | yes | 87 matched |  |
| Party due, net of advance | `total-party-dues.type (supplier)` | `full.parties.credit-analysis (−net)` | no | 11 of 86 matched; S1 Supplier: 33,299.62 vs 4,672.80; S1 Supplier 230741: 4,384.00 vs 3,420.00; TEST P10 TDS Supplier: 169,457.47 vs 164,014 | NC-10 |
| Party due, net of advance | `quick.people.transactions (supplier)` | `full.parties.credit-analysis (−net)` | no | 11 of 86 matched; S1 Supplier: 33,299.62 vs 4,672.80; S1 Supplier 230741: 4,384.00 vs 3,420.00; TEST P10 TDS Supplier: 169,457.47 vs 164,014 | NC-10 |
| Party due, net of advance | `ledger` | `full.parties.credit-analysis (−net)` | yes | 3 matched |  |
| Party payable, gross | `quick.people.party-summary` | `quick.company.money-summary` | yes | 87 matched (one side has only its recorded lines) |  |
| Party payable, gross | `quick.people.party-summary` | `full.parties.credit-analysis (we owe)` | info | 10 of 87 matched (one side has only its recorded lines); TEST Architect p2595290: 557,280.00 vs 560,820.00; TEST P10 TDS Supplier: 163,814.4 |  |
| Party payable, gross | `quick.company.money-summary` | `full.parties.credit-analysis (we owe)` | info | 10 of 87 matched (one side has only its recorded lines); TEST Architect p2595290: 557,280.00 vs 560,820.00; TEST P10 TDS Supplier: 163,814.4 |  |
| Site total expense | `full.projects.site-performance` | `full.projects.cost-analysis` | yes | 7 matched |  |
| Site total expense | `full.projects.site-performance` | `quick.sites.cost-split` | yes | 7 matched |  |
| Site total expense | `full.projects.site-performance` | `quick.sites.money-snapshot` | yes | 7 matched |  |
| Site total expense | `full.projects.site-performance` | `current-status` | no | 2 of 7 matched; Lock Test Site: 5,900.00 vs 6,015.42; S1 Site: 9,841,628.83 vs 9,841,788.73 | NC-11 |
| Site total expense | `full.projects.cost-analysis` | `quick.sites.cost-split` | yes | 7 matched |  |
| Site total expense | `full.projects.cost-analysis` | `quick.sites.money-snapshot` | yes | 7 matched |  |
| Site total expense | `full.projects.cost-analysis` | `current-status` | no | 2 of 7 matched; Lock Test Site: 5,900.00 vs 6,015.42; S1 Site: 9,841,628.83 vs 9,841,788.73 | NC-11 |
| Site total expense | `quick.sites.cost-split` | `quick.sites.money-snapshot` | yes | 7 matched |  |
| Site total expense | `quick.sites.cost-split` | `current-status` | no | 2 of 7 matched; Lock Test Site: 5,900.00 vs 6,015.42; S1 Site: 9,841,628.83 vs 9,841,788.73 | NC-11 |
| Site total expense | `quick.sites.money-snapshot` | `current-status` | no | 2 of 7 matched; Lock Test Site: 5,900.00 vs 6,015.42; S1 Site: 9,841,628.83 vs 9,841,788.73 | NC-11 |
| Site closing stock value | `quick.sites.material-summary` | `real-stock-status` | yes | 6 matched |  |
| Site closing stock value | `quick.sites.material-summary` | `inventory.by-site` | yes | 6 matched |  |
| Site closing stock value | `real-stock-status` | `inventory.by-site` | yes | 6 matched |  |
| Staff salary due | `staff-ledger` | `salary.staff-ledger-summary` | yes | 1 matched |  |
| Staff salary due | `staff-ledger` | `quick.people.staff-advance` | yes | 1 matched |  |
| Staff salary due | `staff-ledger` | `salary.payment-status` | yes | 1 matched |  |
| Staff salary due | `salary.staff-ledger-summary` | `quick.people.staff-advance` | no | 1 of 459 matched; TEST SS Phone d957b: 18,000.00 vs 54,000.00 | NC-19 |
| Staff salary due | `salary.staff-ledger-summary` | `salary.payment-status` | yes | 461 matched |  |
| Staff salary due | `quick.people.staff-advance` | `salary.payment-status` | no | 1 of 459 matched; TEST SS Phone d957b: 54,000.00 vs 18,000.00 | NC-19 |
| Wallet closing | `wallet-ledger` | `roznamcha.wallet-balances` | yes | 1 matched |  |

## B. Every money tile label shown in 2+ reports (Q-1141 meter)

Same label = not always the same thing ("Cash", "Paid", "Opening" mean different things in different reports). "differs" here is only a pointer; the findings are the NC items in WEBSITE-FINAL.md. Compared as of the end date.

- **Active BG exposure** (4 reports) — same · in part A: `register.fd-bg` › Active BG exposure: **2,06,910.00** (2026-04-01 → 2026-12-19) — base; `fdbg.fd-bg-linked` › Active BG exposure: **2,06,910.00** (All recorded history → 2026-12-19) — yes; `fdbg.bg-summary` › Active BG exposure: **2,06,910.00** (All recorded history → 2026-12-19) — yes; `fdbg.bg-charges` › Active BG exposure: **2,06,910.00** (All recorded history → 2026-12-19) — yes
- **Advance / on account** (6 reports) — same: `register.payments` › Advance / on account: **1,32,22,818.58** (2026-04-01 → 2026-12-19) — base; `full.financial.payments-analysis` › Advance / on account: **1,32,22,818.58** (2026-04-01 → 2026-12-19) — yes; `quick.payments.summary` › Advance / on account: **1,32,22,818.58** (All recorded history → 2026-12-19) — yes; `quick.payments.by-bank` › Advance / on account: **1,32,22,818.58** (All recorded history → 2026-12-19) — yes; `quick.payments.by-party-type` › Advance / on account: **1,32,22,818.58** (All recorded history → 2026-12-19) — yes; `full.parties.payment-history` › Advance / on account: **1,32,22,818.58** (2026-04-01 → 2026-12-19) — yes
- **Advance outstanding** (2 reports) — dates differ (not compared) · in part A: `salary.staff-ledger-summary` › Advance outstanding: **39,896.64** (All recorded history → 2026-12-19) — other period; `staff-ledger` › Advance outstanding: **0.00** (to None) — other period
- **Against bills** (6 reports) — same: `register.payments` › Against bills: **15,100.00** (2026-04-01 → 2026-12-19) — base; `full.financial.payments-analysis` › Against bills: **15,100.00** (2026-04-01 → 2026-12-19) — yes; `quick.payments.summary` › Against bills: **15,100.00** (All recorded history → 2026-12-19) — yes; `quick.payments.by-bank` › Against bills: **15,100.00** (All recorded history → 2026-12-19) — yes; `quick.payments.by-party-type` › Against bills: **15,100.00** (All recorded history → 2026-12-19) — yes; `full.parties.payment-history` › Against bills: **15,100.00** (2026-04-01 → 2026-12-19) — yes
- **Bank** (9 reports) — differs · in part A: `register.payments` › Bank: **70,78,639.58** (2026-04-01 → 2026-12-19) — base; `register.other-income` › Bank: **14,894.70** (2026-04-01 → 2026-12-19) — no; `full.financial.payments-analysis` › Bank: **70,78,639.58** (2026-04-01 → 2026-12-19) — yes; `quick.payments.summary` › Bank: **70,78,639.58** (All recorded history → 2026-12-19) — yes; `quick.payments.by-bank` › Bank: **70,78,639.58** (All recorded history → 2026-12-19) — yes; `quick.payments.by-party-type` › Bank: **70,78,639.58** (All recorded history → 2026-12-19) — yes; `quick.payments.recent` › Bank: **59,325.00** (2026-12-12 → 2026-12-19) — no; `full.parties.payment-history` › Bank: **70,78,639.58** (2026-04-01 → 2026-12-19) — yes; `quick.company.money-summary` › Bank: **−80,56,005.68** (All recorded history → 2026-12-19) — no
- **Bank Received** (2 reports) — differs: `p2.receipts` › Bank Received: **62,950.00** (to 2026-12-19) — base; `quick.sites.money-snapshot` › bank received: **3,43,750.50** (All recorded history → 2026-12-19) — no
- **BG charges** (8 reports) — same: `register.other-expenses` › BG charges: **14,488.60** (2026-04-01 → 2026-12-19) — base; `register.fd-bg` › BG charges: **14,488.60** (2026-04-01 → 2026-12-19) — yes; `expense.summary` › BG charges: **14,488.60** (All recorded history → 2026-12-19) — yes; `expense.by-site` › BG charges: **14,488.60** (All recorded history → 2026-12-19) — yes; `expense.by-category` › BG charges: **14,488.60** (All recorded history → 2026-12-19) — yes; `expense.monthly-trend` › BG charges: **14,488.60** (All recorded history → 2026-12-19) — yes; `expense.by-party` › BG charges: **14,488.60** (All recorded history → 2026-12-19) — yes; `expense.daily` › BG charges: **14,488.60** (All recorded history → 2026-12-19) — yes
- **Bill baaki** (3 reports) — differs: `register.labour` › Bill baaki: **21,600.00** (2026-12-01 → 2026-12-19) — base; `register.kiraya` › Bill baaki: **60,448.50** (2026-12-01 → 2026-12-19) — no; `register.trip` › Bill baaki: **68,798.00** (2026-12-01 → 2026-12-19) — no
- **Bill bana** (3 reports) — differs: `register.labour` › Bill bana: **85,542.00** (2026-12-01 → 2026-12-19) — base; `register.kiraya` › Bill bana: **1,82,200.00** (2026-12-01 → 2026-12-19) — no; `register.trip` › Bill bana: **1,70,500.00** (2026-12-01 → 2026-12-19) — no
- **Bills** (7 reports) — same: `register.other-expenses` › Bills: **77,90,016.09** (2026-04-01 → 2026-12-19) — base; `expense.summary` › Bills: **77,90,016.09** (All recorded history → 2026-12-19) — yes; `expense.by-site` › Bills: **77,90,016.09** (All recorded history → 2026-12-19) — yes; `expense.by-category` › Bills: **77,90,016.09** (All recorded history → 2026-12-19) — yes; `expense.monthly-trend` › Bills: **77,90,016.09** (All recorded history → 2026-12-19) — yes; `expense.by-party` › Bills: **77,90,016.09** (All recorded history → 2026-12-19) — yes; `expense.daily` › Bills: **77,90,016.09** (All recorded history → 2026-12-19) — yes
- **Cash** (12 reports) — differs: `pc.register` › Cash: **0.00** (2026-04-01 → 2026-12-19) — base; `pc.site-wise` › Cash: **0.00** (2026-04-01 → 2026-12-19) — yes; `pc.officer-wise` › Cash: **0.00** (2026-04-01 → 2026-12-19) — yes; `pc.summary` › Cash: **0.00** (2026-04-01 → 2026-12-19) — yes; `register.payments` › Cash: **1,386.00** (2026-04-01 → 2026-12-19) — no; `register.other-income` › Cash: **28,806.45** (2026-04-01 → 2026-12-19) — no; `full.financial.payments-analysis` › Cash: **1,386.00** (2026-04-01 → 2026-12-19) — no; `quick.payments.summary` › Cash: **1,386.00** (All recorded history → 2026-12-19) — no; `quick.payments.by-bank` › Cash: **1,386.00** (All recorded history → 2026-12-19) — no; `quick.payments.by-party-type` › Cash: **1,386.00** (All recorded history → 2026-12-19) — no; `quick.payments.recent` › Cash: **65.00** (2026-12-12 → 2026-12-19) — no; `full.parties.payment-history` › Cash: **1,386.00** (2026-04-01 → 2026-12-19) — no
- **Cash nahi** (4 reports) — same: `pc.register` › Cash nahi: **0.00** (2026-04-01 → 2026-12-19) — base; `pc.site-wise` › Cash nahi: **0.00** (2026-04-01 → 2026-12-19) — yes; `pc.officer-wise` › Cash nahi: **0.00** (2026-04-01 → 2026-12-19) — yes; `pc.summary` › Cash nahi: **0.00** (2026-04-01 → 2026-12-19) — yes
- **Cash Received** (4 reports) — differs: `p2.receipts` › Cash Received: **1,370.00** (to 2026-12-19) — base; `fdbg.fd-summary` › Cash received: **4,662.00** (All recorded history → 2026-12-19) — no; `fdbg.fd-ledger` › Cash received: **4,662.00** (All recorded history → 2026-12-19) — no; `fdbg.fd-maturity` › Cash received: **4,662.00** (All recorded history → 2026-12-19) — no
- **Cash received (period)** (2 reports) — same · in part A: `register.govt-receipts` › Cash received (period): **2,39,860.00** (2026-04-01 → 2026-12-19) — base; `full.financial.receipts-analysis` › Cash received (period): **2,39,860.00** (2026-04-01 → 2026-12-19) — yes
- **Charges (with GST)** (3 reports) — same: `fdbg.fd-bg-linked` › Charges (with GST): **14,488.60** (All recorded history → 2026-12-19) — base; `fdbg.bg-summary` › Charges (with GST): **14,488.60** (All recorded history → 2026-12-19) — yes; `fdbg.bg-charges` › Charges (with GST): **14,488.60** (All recorded history → 2026-12-19) — yes
- **Checked** (2 reports) — dates differ (not compared): `register.daily-kharch` › Checked: **0.00** (2026-04-01 → 2026-12-17 · recorded 2026-12-17) — other period; `expense.checking-status` › Checked: **2,05,313.00** (All recorded history → 2026-12-19) — other period
- **checked amount** (3 reports) — same: `roznamcha.site-expenses` › checked amount: **0.00** (All recorded history → 2026-12-19) — base; `roznamcha.staff-expenses` › checked amount: **0.00** (All recorded history → 2026-12-19) — yes; `roznamcha.pending-expenses` › checked amount: **0.00** (All recorded history → 2026-12-19) — yes
- **Closing (bank + cash)** (2 reports) — same · in part A: `quick.company.cashflow` › Closing (bank + cash): **−80,41,204.68** (All recorded history → 2026-12-19) — base; `full.financial.cash-flow` › Closing (bank + cash): **−80,41,204.68** (2026-04-01 → 2026-12-19) — yes
- **Closing balance** (4 reports) — differs · in part A: `bank-book` › Closing balance: **−78,97,335.68** (2026-01-01 → 2026-12-19) — other period; `wallet-ledger` › Closing balance: **981.00** (to None) — base; `staff-ledger` › Closing balance: **74,999.00** (to None) — no; `quick.people.transactions` › closing balance: **27,60,293.09** (All recorded history → Latest recorded) — other period
- **Commission** (4 reports) — differs · in part A: `register.p2-deals` › Commission: **7,290.00** (2026-04-01 → 2026-12-19) — base; `fdbg.fd-bg-linked` › Commission: **12,270.00** (All recorded history → 2026-12-19) — no; `fdbg.bg-summary` › Commission: **12,270.00** (All recorded history → 2026-12-19) — no; `fdbg.bg-charges` › Commission: **12,270.00** (All recorded history → 2026-12-19) — no
- **Company profit impact** (3 reports) — same: `register.site-transfers` › Company profit impact: **0.00** (2026-04-01 → 2026-12-19) — base; `transfer.in-transit` › company profit impact: **0.00** (All recorded history → 2026-12-19) — yes; `transfer.delayed-receipts` › company profit impact: **0.00** (All recorded history → 2026-12-19) — yes
- **consumed value** (2 reports) — same · in part A: `inventory.consumption` › consumed value: **986.09** (All recorded history → 2026-12-19) — base; `quick.sites.material-summary` › consumed value: **986.09** (All recorded history → 2026-12-19) — yes
- **Cost (excl. interest)** (3 reports) — same: `full.financial.profitability` › Cost (excl. interest): **98,97,482.27** (2026-04-01 → 2026-12-19) — base; `quick.company.gross-profit` › Cost (excl. interest): **98,97,482.27** (All recorded history → 2026-12-19) — yes; `quick.company.net-profit` › Cost (excl. interest): **98,97,482.27** (All recorded history → 2026-12-19) — yes
- **CTC** (2 reports) — same · in part A: `register.salary` › CTC: **1,38,54,621.71** (All recorded history → 2026-12-19) — base; `salary.site-cost-summary` › CTC: **1,38,54,621.71** (All recorded history → 2026-12-19) — yes
- **Daily kharch** (9 reports) — same where the dates match: `register.daily-kharch` › Daily kharch: **0.00** (2026-04-01 → 2026-12-17 · recorded 2026-12-17) — other period; `register.other-expenses` › Daily kharch: **3.00** (2026-04-01 → 2026-12-19) — base; `expense.summary` › Daily kharch: **3.00** (All recorded history → 2026-12-19) — yes; `expense.by-site` › Daily kharch: **3.00** (All recorded history → 2026-12-19) — yes; `expense.by-category` › Daily kharch: **3.00** (All recorded history → 2026-12-19) — yes; `expense.monthly-trend` › Daily kharch: **3.00** (All recorded history → 2026-12-19) — yes; `expense.by-party` › Daily kharch: **3.00** (All recorded history → 2026-12-19) — yes; `expense.daily` › Daily kharch: **3.00** (All recorded history → 2026-12-19) — yes; `category-kharch` › Daily Kharch: **3.00** (2026-12-01 → 2026-12-19) — yes
- **Deductions expensed** (2 reports) — same · in part A: `register.govt-receipts` › Deductions expensed: **8,130.00** (2026-04-01 → 2026-12-19) — base; `full.financial.receipts-analysis` › Deductions expensed: **8,130.00** (2026-04-01 → 2026-12-19) — yes
- **Difference** (2 reports) — same: `full.operations.mismatch-report` › Difference: **0.00** (2026-04-01 → 2026-12-19) — base; `full.inventory.movement-summary` › difference: **0.00** (2026-04-01 → 2026-12-19) — yes
- **Due** (2 reports) — same · in part A: `register.salary` › Due: **1,22,64,114.41** (All recorded history → 2026-12-19) — base; `salary.site-cost-summary` › Due: **1,22,64,114.41** (All recorded history → 2026-12-19) — yes
- **Employer ESI** (3 reports) — same: `salary.ctc-site-wise` › Employer ESI: **10,584.13** (All recorded history → 2026-12-19) — base; `salary.ctc-month-wise` › Employer ESI: **10,584.13** (All recorded history → 2026-12-19) — yes; `salary.ctc-period-wise` › Employer ESI: **10,584.13** (All recorded history → 2026-12-19) — yes
- **Employer PF** (3 reports) — same: `salary.ctc-site-wise` › Employer PF: **99,080.00** (All recorded history → 2026-12-19) — base; `salary.ctc-month-wise` › Employer PF: **99,080.00** (All recorded history → 2026-12-19) — yes; `salary.ctc-period-wise` › Employer PF: **99,080.00** (All recorded history → 2026-12-19) — yes
- **FD free** (2 reports) — same: `register.fd-bg` › FD free: **11,09,750.00** (2026-04-01 → 2026-12-19) — base; `quick.company.money-summary` › FD free: **11,09,750.00** (All recorded history → 2026-12-19) — yes
- **FD principal (funded)** (4 reports) — same · in part A: `register.fd-bg` › FD principal (funded): **13,20,150.00** (2026-04-01 → 2026-12-19) — base; `fdbg.fd-summary` › FD principal (funded): **13,20,150.00** (All recorded history → 2026-12-19) — yes; `fdbg.fd-ledger` › FD principal (funded): **13,20,150.00** (All recorded history → 2026-12-19) — yes; `fdbg.fd-maturity` › FD principal (funded): **13,20,150.00** (All recorded history → 2026-12-19) — yes
- **FD under lien** (2 reports) — same: `register.fd-bg` › FD under lien: **2,10,700.00** (2026-04-01 → 2026-12-19) — base; `quick.company.money-summary` › FD under lien: **2,10,700.00** (All recorded history → 2026-12-19) — yes
- **Free to withdraw** (3 reports) — same: `fdbg.fd-summary` › Free to withdraw: **11,09,750.00** (All recorded history → 2026-12-19) — base; `fdbg.fd-ledger` › Free to withdraw: **11,09,750.00** (All recorded history → 2026-12-19) — yes; `fdbg.fd-maturity` › Free to withdraw: **11,09,750.00** (All recorded history → 2026-12-19) — yes
- **Funded in period** (3 reports) — same: `fdbg.fd-summary` › Funded in period: **13,23,550.00** (All recorded history → 2026-12-19) — base; `fdbg.fd-ledger` › Funded in period: **13,23,550.00** (All recorded history → 2026-12-19) — yes; `fdbg.fd-maturity` › Funded in period: **13,23,550.00** (All recorded history → 2026-12-19) — yes
- **Govt deductions** (7 reports) — same · in part A: `register.other-expenses` › Govt deductions: **8,130.00** (2026-04-01 → 2026-12-19) — base; `expense.summary` › Govt deductions: **8,130.00** (All recorded history → 2026-12-19) — yes; `expense.by-site` › Govt deductions: **8,130.00** (All recorded history → 2026-12-19) — yes; `expense.by-category` › Govt deductions: **8,130.00** (All recorded history → 2026-12-19) — yes; `expense.monthly-trend` › Govt deductions: **8,130.00** (All recorded history → 2026-12-19) — yes; `expense.by-party` › Govt deductions: **8,130.00** (All recorded history → 2026-12-19) — yes; `expense.daily` › Govt deductions: **8,130.00** (All recorded history → 2026-12-19) — yes
- **Govt recoverable incl. opening b/f** (2 reports) — same: `register.govt-receipts` › Govt recoverable incl. opening b/f: **100.00** (2026-04-01 → 2026-12-19) — base; `full.financial.receipts-analysis` › Govt recoverable incl. opening b/f: **100.00** (2026-04-01 → 2026-12-19) — yes
- **Gross certified (net of reversals)** (2 reports) — same: `register.govt-receipts` › Gross certified (net of reversals): **2,51,450.00** (2026-04-01 → 2026-12-19) — base; `full.financial.receipts-analysis` › Gross certified (net of reversals): **2,51,450.00** (2026-04-01 → 2026-12-19) — yes
- **Gross profit** (4 reports) — same · in part A: `full.financial.profitability` › Gross profit: **−96,49,492.27** (2026-04-01 → 2026-12-19) — base; `quick.company.gross-profit` › Gross profit: **−96,49,492.27** (All recorded history → 2026-12-19) — yes; `quick.company.net-profit` › Gross profit: **−96,49,492.27** (All recorded history → 2026-12-19) — yes; `full.operations.kpi-dashboard` › Gross profit: **−96,49,492.27** (2026-04-01 → 2026-12-19) — yes
- **Gross salary** (3 reports) — same · in part A: `salary.ctc-site-wise` › Gross salary: **1,37,44,957.58** (All recorded history → 2026-12-19) — base; `salary.ctc-month-wise` › Gross salary: **1,37,44,957.58** (All recorded history → 2026-12-19) — yes; `salary.ctc-period-wise` › Gross salary: **1,37,44,957.58** (All recorded history → 2026-12-19) — yes
- **gross spent** (3 reports) — differs: `roznamcha.site-expenses` › gross spent: **991.00** (All recorded history → 2026-12-19) — base; `roznamcha.staff-expenses` › gross spent: **0.00** (All recorded history → 2026-12-19) — no; `roznamcha.pending-expenses` › gross spent: **991.00** (All recorded history → 2026-12-19) — yes
- **GST** (3 reports) — differs: `register.bills` › GST: **3,88,968.07** (2026-04-01 → 2026-12-19) — base; `register.fee` › GST: **46,260.00** (2026-12-01 → 2026-12-19) — no; `full.financial.bills-analysis` › GST: **3,88,968.07** (2026-04-01 → 2026-12-19) — yes
- **GST on charges** (3 reports) — same: `fdbg.fd-bg-linked` › GST on charges: **2,208.60** (All recorded history → 2026-12-19) — base; `fdbg.bg-summary` › GST on charges: **2,208.60** (All recorded history → 2026-12-19) — yes; `fdbg.bg-charges` › GST on charges: **2,208.60** (All recorded history → 2026-12-19) — yes
- **GST to recover** (2 reports) — same: `register.govt-receipts` › GST to recover: **0.00** (2026-04-01 → 2026-12-19) — base; `full.financial.receipts-analysis` › GST to recover: **0.00** (2026-04-01 → 2026-12-19) — yes
- **held retention** (6 reports) — differs: `quick.people.labour-subcontract` › held retention: **6,438.86** (All recorded history → 2026-12-19) — base; `quick.payments.due-vs-paid` › held retention: **7,388.86** (All recorded history → 2026-12-19) — no; `full.parties.supplier-analysis` › held retention: **7,388.86** (2026-04-01 → 2026-12-19) — no; `full.parties.subcontractor-analysis` › held retention: **0.00** (2026-04-01 → 2026-12-19) — no; `full.parties.labour-contractor-analysis` › held retention: **6,438.86** (2026-04-01 → 2026-12-19) — yes; `quick.suppliers.due-summary` › held retention: **7,388.86** (All recorded history → 2026-12-19) — no
- **in transit value** (4 reports) — same: `inventory.by-site` › in transit value: **0.00** (All recorded history → 2026-12-19) — base; `transfer.in-transit` › in transit value: **0.00** (All recorded history → 2026-12-19) — yes; `transfer.delayed-receipts` › in transit value: **0.00** (All recorded history → 2026-12-19) — yes; `quick.sites.material-summary` › in transit value: **0.00** (All recorded history → 2026-12-19) — yes
- **Income** (2 reports) — differs: `full.projects.daily-progress` › Income: **0.00** (2026-12-19 → 2026-12-19) — base; `full.operations.kpi-dashboard` › Income: **2,83,846.95** (2026-04-01 → 2026-12-19) — no
- **Independent payments** (7 reports) — same: `register.other-expenses` › Independent payments: **7,97,508.50** (2026-04-01 → 2026-12-19) — base; `expense.summary` › Independent payments: **7,97,508.50** (All recorded history → 2026-12-19) — yes; `expense.by-site` › Independent payments: **7,97,508.50** (All recorded history → 2026-12-19) — yes; `expense.by-category` › Independent payments: **7,97,508.50** (All recorded history → 2026-12-19) — yes; `expense.monthly-trend` › Independent payments: **7,97,508.50** (All recorded history → 2026-12-19) — yes; `expense.by-party` › Independent payments: **7,97,508.50** (All recorded history → 2026-12-19) — yes; `expense.daily` › Independent payments: **7,97,508.50** (All recorded history → 2026-12-19) — yes
- **Individual TDS** (2 reports) — same · in part A: `register.bills` › Individual TDS: **2,601.00** (2026-04-01 → 2026-12-19) — base; `full.financial.bills-analysis` › Individual TDS: **2,601.00** (2026-04-01 → 2026-12-19) — yes
- **Individual TDS deposited** (2 reports) — dates differ (not compared): `tds-register` › Individual TDS deposited: **90,303.00** (2026-10-01 → 2026-12-31) — other period; `tax-summary` › Individual TDS deposited: **2,348.00** (2026-04-01 → 2026-12-19) — other period
- **interest** (2 reports) — same · in part A: `full.projects.cost-analysis` › interest: **928.00** (2026-04-01 → 2026-12-19) — base; `quick.sites.cost-split` › interest: **928.00** (All recorded history → 2026-12-19) — yes
- **Interest received** (3 reports) — same: `fdbg.fd-summary` › Interest received: **62.00** (All recorded history → 2026-12-19) — base; `fdbg.fd-ledger` › Interest received: **62.00** (All recorded history → 2026-12-19) — yes; `fdbg.fd-maturity` › Interest received: **62.00** (All recorded history → 2026-12-19) — yes
- **Invoice value** (2 reports) — same · in part A: `register.bills` › Invoice value: **1,10,97,445.93** (2026-04-01 → 2026-12-19) — base; `full.financial.bills-analysis` › Invoice value: **1,10,97,445.93** (2026-04-01 → 2026-12-19) — yes
- **issued value** (2 reports) — same · in part A: `inventory.consumption` › issued value: **986.09** (All recorded history → 2026-12-19) — base; `full.inventory.consumption-analysis` › issued value: **986.09** (2026-04-01 → 2026-12-19) — yes
- **Jama (wapas lena hai)** (2 reports) — same: `current-status` › Jama (wapas lena hai): **18,010.50** (2026-04-01 → 2026-12-19) — base; `company-insights` › Jama (wapas lena hai): **18,010.50** (2026-04-01 → 2026-12-19) — yes
- **Katauti** (3 reports) — differs: `subcontract.report` › Katauti: **8,413.96** (to 2026-12-19) — base; `register.kiraya` › Katauti: **33,101.50** (2026-12-01 → 2026-12-19) — no; `register.trip` › Katauti: **32,802.00** (2026-12-01 → 2026-12-19) — no
- **Kharcha** (3 reports) — differs: `full.projects.daily-progress` › Kharcha: **0.00** (2026-12-19 → 2026-12-19) — base; `full.operations.kpi-dashboard` › Kharcha: **98,98,410.27** (2026-04-01 → 2026-12-19) — no; `wallet-ledger` › Kharcha: **281.00** (to None) — other period
- **known dead value** (2 reports) — same: `inventory.dead-stock` › known dead value: **100.00** (All recorded history → 2026-12-19) — base; `full.inventory.dead-stock` › known dead value: **100.00** (2026-04-01 → 2026-12-19) — yes
- **Known dispatched value** (3 reports) — differs: `register.site-transfers` › Known dispatched value: **24,236.34** (2026-04-01 → 2026-12-19) — base; `transfer.in-transit` › known dispatched value: **0.00** (All recorded history → 2026-12-19) — no; `transfer.delayed-receipts` › known dispatched value: **0.00** (All recorded history → 2026-12-19) — no
- **known in transit value** (2 reports) — same: `transfer.in-transit` › known in transit value: **0.00** (All recorded history → 2026-12-19) — base; `transfer.delayed-receipts` › known in transit value: **0.00** (All recorded history → 2026-12-19) — yes
- **known recorded balance** (2 reports) — same: `roznamcha.wallet-balances` › known recorded balance: **14,801.00** (All recorded history → 2026-12-19) — base; `roznamcha.transfers-summary` › known recorded balance: **14,801.00** (All recorded history → 2026-12-19) — yes
- **known value** (7 reports) — same: `inventory.valuation` › known value: **78,25,528.33** (All recorded history → 2026-12-19) — base; `inventory.movement` › known value: **78,25,528.33** (All recorded history → 2026-12-19) — yes; `inventory.low-stock` › known value: **78,25,528.33** (All recorded history → 2026-12-19) — yes; `inventory.by-site` › known value: **78,25,528.33** (All recorded history → 2026-12-19) — yes; `inventory.rate-history` › known value: **78,25,528.33** (All recorded history → 2026-12-19) — yes; `inventory.consumption` › known value: **78,25,528.33** (All recorded history → 2026-12-19) — yes; `inventory.dead-stock` › known value: **78,25,528.33** (All recorded history → 2026-12-19) — yes
- **legacy retained invoice count** (6 reports) — same: `quick.people.labour-subcontract` › legacy retained invoice count: **0.00** (All recorded history → 2026-12-19) — base; `quick.payments.due-vs-paid` › legacy retained invoice count: **0.00** (All recorded history → 2026-12-19) — yes; `full.parties.supplier-analysis` › legacy retained invoice count: **0.00** (2026-04-01 → 2026-12-19) — yes; `full.parties.subcontractor-analysis` › legacy retained invoice count: **0.00** (2026-04-01 → 2026-12-19) — yes; `full.parties.labour-contractor-analysis` › legacy retained invoice count: **0.00** (2026-04-01 → 2026-12-19) — yes; `quick.suppliers.due-summary` › legacy retained invoice count: **0.00** (All recorded history → 2026-12-19) — yes
- **legacy unclassified cash** (6 reports) — same: `quick.people.labour-subcontract` › legacy unclassified cash: **0.00** (All recorded history → 2026-12-19) — base; `quick.payments.due-vs-paid` › legacy unclassified cash: **0.00** (All recorded history → 2026-12-19) — yes; `full.parties.supplier-analysis` › legacy unclassified cash: **0.00** (2026-04-01 → 2026-12-19) — yes; `full.parties.subcontractor-analysis` › legacy unclassified cash: **0.00** (2026-04-01 → 2026-12-19) — yes; `full.parties.labour-contractor-analysis` › legacy unclassified cash: **0.00** (2026-04-01 → 2026-12-19) — yes; `quick.suppliers.due-summary` › legacy unclassified cash: **0.00** (All recorded history → 2026-12-19) — yes
- **Loan interest** (7 reports) — same: `register.other-expenses` › Loan interest: **928.00** (2026-04-01 → 2026-12-19) — base; `expense.summary` › Loan interest: **928.00** (All recorded history → 2026-12-19) — yes; `expense.by-site` › Loan interest: **928.00** (All recorded history → 2026-12-19) — yes; `expense.by-category` › Loan interest: **928.00** (All recorded history → 2026-12-19) — yes; `expense.monthly-trend` › Loan interest: **928.00** (All recorded history → 2026-12-19) — yes; `expense.by-party` › Loan interest: **928.00** (All recorded history → 2026-12-19) — yes; `expense.daily` › Loan interest: **928.00** (All recorded history → 2026-12-19) — yes
- **Loan interest (earned)** (2 reports) — same: `full.financial.profitability` › Loan interest (earned): **928.00** (2026-04-01 → 2026-12-19) — base; `quick.company.net-profit` › Loan interest (earned): **928.00** (All recorded history → 2026-12-19) — yes
- **Minus rows (corrections)** (8 reports) — same where the dates match: `register.daily-kharch` › Minus rows (corrections): **0.00** (2026-04-01 → 2026-12-17 · recorded 2026-12-17) — other period; `register.other-expenses` › Minus rows (corrections): **−79,72,280.27** (2026-04-01 → 2026-12-19) — base; `expense.summary` › Minus rows (corrections): **−79,72,280.27** (All recorded history → 2026-12-19) — yes; `expense.by-site` › Minus rows (corrections): **−79,72,280.27** (All recorded history → 2026-12-19) — yes; `expense.by-category` › Minus rows (corrections): **−79,72,280.27** (All recorded history → 2026-12-19) — yes; `expense.monthly-trend` › Minus rows (corrections): **−79,72,280.27** (All recorded history → 2026-12-19) — yes; `expense.by-party` › Minus rows (corrections): **−79,72,280.27** (All recorded history → 2026-12-19) — yes; `expense.daily` › Minus rows (corrections): **−79,72,280.27** (All recorded history → 2026-12-19) — yes
- **missing payable due date count** (6 reports) — differs: `quick.people.labour-subcontract` › missing payable due date count: **0.00** (All recorded history → 2026-12-19) — base; `quick.payments.due-vs-paid` › missing payable due date count: **3.00** (All recorded history → 2026-12-19) — no; `full.parties.supplier-analysis` › missing payable due date count: **3.00** (2026-04-01 → 2026-12-19) — no; `full.parties.subcontractor-analysis` › missing payable due date count: **0.00** (2026-04-01 → 2026-12-19) — yes; `full.parties.labour-contractor-analysis` › missing payable due date count: **0.00** (2026-04-01 → 2026-12-19) — yes; `quick.suppliers.due-summary` › missing payable due date count: **3.00** (All recorded history → 2026-12-19) — no
- **Money in** (4 reports) — differs: `bank-book` › Money in: **71,78,324.50** (2026-01-01 → 2026-12-19) — base; `full.financial.bank-reconciliation` › Money in: **71,79,074.50** (2026-04-01 → 2026-12-19) — no; `quick.company.cashflow` › Money in: **3,55,930.50** (All recorded history → 2026-12-19) — no; `full.financial.cash-flow` › Money in: **3,55,930.50** (2026-04-01 → 2026-12-19) — no
- **Money out** (5 reports) — differs: `bank-book` › Money out: **1,50,75,660.18** (2026-01-01 → 2026-12-19) — base; `full.financial.bank-reconciliation` › Money out: **1,52,81,380.18** (2026-04-01 → 2026-12-19) — no; `quick.company.where-money-went` › Money out: **84,47,635.18** (All recorded history → 2026-12-19) — no; `quick.company.cashflow` › Money out: **84,47,635.18** (All recorded history → 2026-12-19) — no; `full.financial.cash-flow` › Money out: **84,47,635.18** (2026-04-01 → 2026-12-19) — no
- **Money received** (2 reports) — dates differ (not compared): `lender-statements` › Money received: **0.00** (2026-11-01 → 2026-11-30) — other period; `quick.sites.money-snapshot` › money received: **3,73,626.95** (All recorded history → 2026-12-19) — other period
- **Net paid** (7 reports) — differs · in part A: `register.payments` › Net paid: **70,80,025.58** (2026-04-01 → 2026-12-19) — base; `full.financial.payments-analysis` › Net paid: **70,80,025.58** (2026-04-01 → 2026-12-19) — yes; `quick.payments.summary` › Net paid: **70,80,025.58** (All recorded history → 2026-12-19) — yes; `quick.payments.by-bank` › Net paid: **70,80,025.58** (All recorded history → 2026-12-19) — yes; `quick.payments.by-party-type` › Net paid: **70,80,025.58** (All recorded history → 2026-12-19) — yes; `quick.payments.recent` › Net paid: **59,390.00** (2026-12-12 → 2026-12-19) — no; `full.parties.payment-history` › Net paid: **70,80,025.58** (2026-04-01 → 2026-12-19) — yes
- **net position** (6 reports) — differs: `quick.people.labour-subcontract` › net position: **−3,22,347.84** (All recorded history → 2026-12-19) — base; `quick.payments.due-vs-paid` › net position: **52,75,498.43** (All recorded history → 2026-12-19) — no; `full.parties.supplier-analysis` › net position: **52,75,498.43** (2026-04-01 → 2026-12-19) — no; `full.parties.subcontractor-analysis` › net position: **3,600.50** (2026-04-01 → 2026-12-19) — no; `full.parties.labour-contractor-analysis` › net position: **−3,25,948.34** (2026-04-01 → 2026-12-19) — no; `quick.suppliers.due-summary` › net position: **52,75,498.43** (All recorded history → 2026-12-19) — no
- **Net profit** (3 reports) — same · in part A: `full.financial.profitability` › Net profit: **−96,14,563.32** (2026-04-01 → 2026-12-19) — base; `quick.company.net-profit` › Net profit: **−96,14,563.32** (All recorded history → 2026-12-19) — yes; `full.operations.kpi-dashboard` › Net profit: **−96,14,563.32** (2026-04-01 → 2026-12-19) — yes
- **net spent** (3 reports) — differs · in part A: `roznamcha.site-expenses` › net spent: **281.00** (All recorded history → 2026-12-19) — base; `roznamcha.staff-expenses` › net spent: **0.00** (All recorded history → 2026-12-19) — no; `roznamcha.pending-expenses` › net spent: **281.00** (All recorded history → 2026-12-19) — yes
- **Not yet checked** (9 reports) — same where the dates match: `register.daily-kharch` › Not yet checked: **0.00** (2026-04-01 → 2026-12-17 · recorded 2026-12-17) — other period; `register.other-expenses` › Not yet checked: **96,93,097.27** (2026-04-01 → 2026-12-19) — base; `expense.summary` › Not yet checked: **96,93,097.27** (All recorded history → 2026-12-19) — yes; `expense.by-site` › Not yet checked: **96,93,097.27** (All recorded history → 2026-12-19) — yes; `expense.by-category` › Not yet checked: **96,93,097.27** (All recorded history → 2026-12-19) — yes; `expense.monthly-trend` › Not yet checked: **96,93,097.27** (All recorded history → 2026-12-19) — yes; `expense.by-party` › Not yet checked: **96,93,097.27** (All recorded history → 2026-12-19) — yes; `expense.checking-status` › Not yet checked: **96,93,097.27** (All recorded history → 2026-12-19) — yes; `expense.daily` › Not yet checked: **96,93,097.27** (All recorded history → 2026-12-19) — yes
- **opening** (8 reports) — differs: `full.inventory.movement-summary` › opening: **0.00** (2026-04-01 → 2026-12-19) — base; `fdbg.fd-summary` › Opening: **0.00** (All recorded history → 2026-12-19) — yes; `fdbg.fd-ledger` › Opening: **0.00** (All recorded history → 2026-12-19) — yes; `fdbg.fd-maturity` › Opening: **0.00** (All recorded history → 2026-12-19) — yes; `full.financial.bank-reconciliation` › Opening: **0.00** (2026-04-01 → 2026-12-19) — yes; `quick.company.cashflow` › Opening: **46,300.00** (All recorded history → 2026-12-19) — no; `full.financial.cash-flow` › Opening: **0.00** (2026-04-01 → 2026-12-19) — yes; `wallet-ledger` › Opening: **0.00** (to None) — other period
- **Opening added** (3 reports) — differs: `full.financial.bank-reconciliation` › Opening added: **46,300.00** (2026-04-01 → 2026-12-19) — base; `quick.company.cashflow` › Opening added: **4,200.00** (All recorded history → 2026-12-19) — no; `full.financial.cash-flow` › Opening added: **50,500.00** (2026-04-01 → 2026-12-19) — no
- **opening advance** (6 reports) — same: `quick.people.labour-subcontract` › opening advance: **0.00** (All recorded history → 2026-12-19) — base; `quick.payments.due-vs-paid` › opening advance: **0.00** (All recorded history → 2026-12-19) — yes; `full.parties.supplier-analysis` › opening advance: **0.00** (2026-04-01 → 2026-12-19) — yes; `full.parties.subcontractor-analysis` › opening advance: **0.00** (2026-04-01 → 2026-12-19) — yes; `full.parties.labour-contractor-analysis` › opening advance: **0.00** (2026-04-01 → 2026-12-19) — yes; `quick.suppliers.due-summary` › opening advance: **0.00** (All recorded history → 2026-12-19) — yes
- **Opening balance** (2 reports) — dates differ (not compared): `bank-book` › Opening balance: **0.00** (2026-01-01 → 2026-12-19) — other period; `quick.people.transactions` › opening balance: **0.00** (All recorded history → Latest recorded) — other period
- **opening held retention** (7 reports) — same: `quick.people.labour-subcontract` › opening held retention: **0.00** (All recorded history → 2026-12-19) — base; `quick.payments.due-vs-paid` › opening held retention: **0.00** (All recorded history → 2026-12-19) — yes; `full.parties.supplier-analysis` › opening held retention: **0.00** (2026-04-01 → 2026-12-19) — yes; `full.parties.subcontractor-analysis` › opening held retention: **0.00** (2026-04-01 → 2026-12-19) — yes; `full.parties.labour-contractor-analysis` › opening held retention: **0.00** (2026-04-01 → 2026-12-19) — yes; `quick.suppliers.due-summary` › opening held retention: **0.00** (All recorded history → 2026-12-19) — yes; `quick.suppliers.transactions` › opening held retention: **0.00** (All recorded history → 2026-12-19) — yes
- **opening net position** (6 reports) — same: `quick.people.labour-subcontract` › opening net position: **0.00** (All recorded history → 2026-12-19) — base; `quick.payments.due-vs-paid` › opening net position: **0.00** (All recorded history → 2026-12-19) — yes; `full.parties.supplier-analysis` › opening net position: **0.00** (2026-04-01 → 2026-12-19) — yes; `full.parties.subcontractor-analysis` › opening net position: **0.00** (2026-04-01 → 2026-12-19) — yes; `full.parties.labour-contractor-analysis` › opening net position: **0.00** (2026-04-01 → 2026-12-19) — yes; `quick.suppliers.due-summary` › opening net position: **0.00** (All recorded history → 2026-12-19) — yes
- **opening supplier liability** (7 reports) — same: `quick.people.labour-subcontract` › opening supplier liability: **0.00** (All recorded history → 2026-12-19) — base; `quick.payments.due-vs-paid` › opening supplier liability: **0.00** (All recorded history → 2026-12-19) — yes; `full.parties.supplier-analysis` › opening supplier liability: **0.00** (2026-04-01 → 2026-12-19) — yes; `full.parties.subcontractor-analysis` › opening supplier liability: **0.00** (2026-04-01 → 2026-12-19) — yes; `full.parties.labour-contractor-analysis` › opening supplier liability: **0.00** (2026-04-01 → 2026-12-19) — yes; `quick.suppliers.due-summary` › opening supplier liability: **0.00** (All recorded history → 2026-12-19) — yes; `quick.suppliers.transactions` › opening supplier liability: **0.00** (All recorded history → 2026-12-19) — yes
- **opening tax due** (7 reports) — same: `quick.people.labour-subcontract` › opening tax due: **0.00** (All recorded history → 2026-12-19) — base; `quick.payments.due-vs-paid` › opening tax due: **0.00** (All recorded history → 2026-12-19) — yes; `full.parties.supplier-analysis` › opening tax due: **0.00** (2026-04-01 → 2026-12-19) — yes; `full.parties.subcontractor-analysis` › opening tax due: **0.00** (2026-04-01 → 2026-12-19) — yes; `full.parties.labour-contractor-analysis` › opening tax due: **0.00** (2026-04-01 → 2026-12-19) — yes; `quick.suppliers.due-summary` › opening tax due: **0.00** (All recorded history → 2026-12-19) — yes; `quick.suppliers.transactions` › opening tax due: **0.00** (All recorded history → 2026-12-19) — yes
- **opening value** (2 reports) — same: `full.inventory.movement-summary` › opening value: **0.00** (2026-04-01 → 2026-12-19) — base; `quick.sites.material-summary` › opening value: **0.00** (All recorded history → 2026-12-19) — yes
- **Other charges** (3 reports) — same: `fdbg.fd-bg-linked` › Other charges: **10.00** (All recorded history → 2026-12-19) — base; `fdbg.bg-summary` › Other charges: **10.00** (All recorded history → 2026-12-19) — yes; `fdbg.bg-charges` › Other charges: **10.00** (All recorded history → 2026-12-19) — yes
- **Other cost** (3 reports) — differs · in part A: `current-status` › Other cost: **12,45,485.68** (2026-04-01 → 2026-12-19) — base; `full.projects.cost-analysis` › other cost: **1,46,631.60** (2026-04-01 → 2026-12-19) — no; `quick.sites.money-snapshot` › other cost: **8,92,820.10** (All recorded history → 2026-12-19) — no
- **Other income + FD interest** (2 reports) — same: `full.financial.profitability` › Other income + FD interest: **35,856.95** (2026-04-01 → 2026-12-19) — base; `quick.company.net-profit` › Other income + FD interest: **35,856.95** (All recorded history → 2026-12-19) — yes
- **Other to recover** (2 reports) — same: `register.govt-receipts` › Other to recover: **0.00** (2026-04-01 → 2026-12-19) — base; `full.financial.receipts-analysis` › Other to recover: **0.00** (2026-04-01 → 2026-12-19) — yes
- **Outstanding** (2 reports) — same · in part A: `register.bills` › Outstanding: **1,10,94,844.93** (2026-04-01 → 2026-12-19) — base; `full.financial.bills-analysis` › Outstanding: **1,10,94,844.93** (2026-04-01 → 2026-12-19) — yes
- **P2 commission** (7 reports) — same · in part A: `register.other-expenses` › P2 commission: **7,290.00** (2026-04-01 → 2026-12-19) — base; `expense.summary` › P2 commission: **7,290.00** (All recorded history → 2026-12-19) — yes; `expense.by-site` › P2 commission: **7,290.00** (All recorded history → 2026-12-19) — yes; `expense.by-category` › P2 commission: **7,290.00** (All recorded history → 2026-12-19) — yes; `expense.monthly-trend` › P2 commission: **7,290.00** (All recorded history → 2026-12-19) — yes; `expense.by-party` › P2 commission: **7,290.00** (All recorded history → 2026-12-19) — yes; `expense.daily` › P2 commission: **7,290.00** (All recorded history → 2026-12-19) — yes
- **Paid** (11 reports) — differs · in part A: `register.bills` › Paid: **0.00** (2026-04-01 → 2026-12-19) — base; `register.payments` › Paid: **1,32,37,918.58** (2026-04-01 → 2026-12-19) — no; `register.salary` › Paid: **11,87,516.08** (All recorded history → 2026-12-19) — no; `full.financial.bills-analysis` › Paid: **0.00** (2026-04-01 → 2026-12-19) — yes; `full.financial.payments-analysis` › Paid: **1,32,37,918.58** (2026-04-01 → 2026-12-19) — no; `quick.payments.summary` › Paid: **1,32,37,918.58** (All recorded history → 2026-12-19) — no; `quick.payments.by-bank` › Paid: **1,32,37,918.58** (All recorded history → 2026-12-19) — no; `quick.payments.by-party-type` › Paid: **1,32,37,918.58** (All recorded history → 2026-12-19) — no; `quick.payments.recent` › Paid: **6,67,216.00** (2026-12-12 → 2026-12-19) — no; `full.parties.payment-history` › Paid: **1,32,37,918.58** (2026-04-01 → 2026-12-19) — no; `salary.site-cost-summary` › Paid: **11,87,516.08** (All recorded history → 2026-12-19) — no
- **Paid out** (2 reports) — differs · in part A: `full.projects.daily-progress` › Paid out: **0.00** (2026-12-19 → 2026-12-19) — base; `full.operations.kpi-dashboard` › Paid out: **70,80,025.58** (2026-04-01 → 2026-12-19) — no
- **Payable now** (9 reports) — differs: `subcontract.report` › Payable now: **1,03,285.80** (to 2026-12-19) — base; `register.bills` › Payable now: **1,10,88,406.07** (2026-04-01 → 2026-12-19) — no; `full.financial.bills-analysis` › Payable now: **1,10,88,406.07** (2026-04-01 → 2026-12-19) — no; `quick.people.labour-subcontract` › payable now: **4,17,401.80** (All recorded history → 2026-12-19) — no; `quick.payments.due-vs-paid` › payable now: **1,10,90,451.07** (All recorded history → 2026-12-19) — no; `full.parties.supplier-analysis` › payable now: **1,10,90,451.07** (2026-04-01 → 2026-12-19) — no; `full.parties.subcontractor-analysis` › payable now: **4,012.00** (2026-04-01 → 2026-12-19) — no; `full.parties.labour-contractor-analysis` › payable now: **4,13,389.80** (2026-04-01 → 2026-12-19) — no; `quick.suppliers.due-summary` › payable now: **1,10,90,451.07** (All recorded history → 2026-12-19) — no
- **Payouts** (2 reports) — same: `register.salary` › Payouts: **12,58,743.58** (All recorded history → 2026-12-19) — base; `register.salary-payments` › Payouts: **12,58,743.58** (2026-04-01 → 2026-12-19) — yes
- **PC total** (4 reports) — same: `pc.register` › PC total: **0.00** (2026-04-01 → 2026-12-19) — base; `pc.site-wise` › PC total: **0.00** (2026-04-01 → 2026-12-19) — yes; `pc.officer-wise` › PC total: **0.00** (2026-04-01 → 2026-12-19) — yes; `pc.summary` › PC total: **0.00** (2026-04-01 → 2026-12-19) — yes
- **Pending** (2 reports) — same · in part A: `p2.deal-summary` › Pending: **1,90,190.00** (to 2026-12-19) — base; `register.p2-deals` › Pending: **1,90,190.00** (2026-04-01 → 2026-12-19) — yes
- **Pending check** (6 reports) — same: `register.payments` › Pending check: **70,68,025.58** (2026-04-01 → 2026-12-19) — base; `full.financial.payments-analysis` › Pending check: **70,68,025.58** (2026-04-01 → 2026-12-19) — yes; `quick.payments.summary` › Pending check: **70,68,025.58** (All recorded history → 2026-12-19) — yes; `quick.payments.by-bank` › Pending check: **70,68,025.58** (All recorded history → 2026-12-19) — yes; `quick.payments.by-party-type` › Pending check: **70,68,025.58** (All recorded history → 2026-12-19) — yes; `full.parties.payment-history` › Pending check: **70,68,025.58** (2026-04-01 → 2026-12-19) — yes
- **period allocations net** (6 reports) — same: `quick.people.labour-subcontract` › period allocations net: **0.00** (All recorded history → 2026-12-19) — base; `quick.payments.due-vs-paid` › period allocations net: **0.00** (All recorded history → 2026-12-19) — yes; `full.parties.supplier-analysis` › period allocations net: **0.00** (2026-04-01 → 2026-12-19) — yes; `full.parties.subcontractor-analysis` › period allocations net: **0.00** (2026-04-01 → 2026-12-19) — yes; `full.parties.labour-contractor-analysis` › period allocations net: **0.00** (2026-04-01 → 2026-12-19) — yes; `quick.suppliers.due-summary` › period allocations net: **0.00** (All recorded history → 2026-12-19) — yes
- **period cash paid** (6 reports) — differs: `quick.people.labour-subcontract` › period cash paid: **7,46,188.50** (All recorded history → 2026-12-19) — base; `quick.payments.due-vs-paid` › period cash paid: **58,19,091.50** (All recorded history → 2026-12-19) — no; `full.parties.supplier-analysis` › period cash paid: **58,19,091.50** (2026-04-01 → 2026-12-19) — no; `full.parties.subcontractor-analysis` › period cash paid: **411.50** (2026-04-01 → 2026-12-19) — no; `full.parties.labour-contractor-analysis` › period cash paid: **7,45,777.00** (2026-04-01 → 2026-12-19) — no; `quick.suppliers.due-summary` › period cash paid: **58,19,091.50** (All recorded history → 2026-12-19) — no
- **period dispatched value** (2 reports) — same: `transfer.in-transit` › period dispatched value: **0.00** (All recorded history → 2026-12-19) — base; `transfer.delayed-receipts` › period dispatched value: **0.00** (All recorded history → 2026-12-19) — yes
- **period invoice face** (6 reports) — differs · in part A: `quick.people.labour-subcontract` › period invoice face: **4,23,856.66** (All recorded history → 2026-12-19) — base; `quick.payments.due-vs-paid` › period invoice face: **1,10,97,445.93** (All recorded history → 2026-12-19) — no; `full.parties.supplier-analysis` › period invoice face: **1,10,97,445.93** (2026-04-01 → 2026-12-19) — no; `full.parties.subcontractor-analysis` › period invoice face: **4,012.00** (2026-04-01 → 2026-12-19) — no; `full.parties.labour-contractor-analysis` › period invoice face: **4,19,844.66** (2026-04-01 → 2026-12-19) — no; `quick.suppliers.due-summary` › period invoice face: **1,10,97,445.93** (All recorded history → 2026-12-19) — no
- **period opening liability** (6 reports) — differs: `quick.people.labour-subcontract` › period opening liability: **0.00** (All recorded history → 2026-12-19) — base; `quick.payments.due-vs-paid` › period opening liability: **1,100.00** (All recorded history → 2026-12-19) — no; `full.parties.supplier-analysis` › period opening liability: **1,100.00** (2026-04-01 → 2026-12-19) — no; `full.parties.subcontractor-analysis` › period opening liability: **0.00** (2026-04-01 → 2026-12-19) — yes; `full.parties.labour-contractor-analysis` › period opening liability: **0.00** (2026-04-01 → 2026-12-19) — yes; `quick.suppliers.due-summary` › period opening liability: **1,100.00** (All recorded history → 2026-12-19) — no
- **period opening withholding** (6 reports) — differs: `quick.people.labour-subcontract` › period opening withholding: **0.00** (All recorded history → 2026-12-19) — base; `quick.payments.due-vs-paid` › period opening withholding: **920.00** (All recorded history → 2026-12-19) — no; `full.parties.supplier-analysis` › period opening withholding: **920.00** (2026-04-01 → 2026-12-19) — no; `full.parties.subcontractor-analysis` › period opening withholding: **0.00** (2026-04-01 → 2026-12-19) — yes; `full.parties.labour-contractor-analysis` › period opening withholding: **0.00** (2026-04-01 → 2026-12-19) — yes; `quick.suppliers.due-summary` › period opening withholding: **920.00** (All recorded history → 2026-12-19) — no
- **period party opening** (6 reports) — differs: `quick.people.labour-subcontract` › period party opening: **0.00** (All recorded history → 2026-12-19) — base; `quick.payments.due-vs-paid` › period party opening: **−1,355.00** (All recorded history → 2026-12-19) — no; `full.parties.supplier-analysis` › period party opening: **−1,355.00** (2026-04-01 → 2026-12-19) — no; `full.parties.subcontractor-analysis` › period party opening: **0.00** (2026-04-01 → 2026-12-19) — yes; `full.parties.labour-contractor-analysis` › period party opening: **0.00** (2026-04-01 → 2026-12-19) — yes; `quick.suppliers.due-summary` › period party opening: **−1,355.00** (All recorded history → 2026-12-19) — no
- **period received value** (2 reports) — same: `transfer.in-transit` › period received value: **0.00** (All recorded history → 2026-12-19) — base; `transfer.delayed-receipts` › period received value: **0.00** (All recorded history → 2026-12-19) — yes
- **period retention released net** (6 reports) — differs: `quick.people.labour-subcontract` › period retention released net: **145.00** (All recorded history → 2026-12-19) — base; `quick.payments.due-vs-paid` › period retention released net: **295.00** (All recorded history → 2026-12-19) — no; `full.parties.supplier-analysis` › period retention released net: **295.00** (2026-04-01 → 2026-12-19) — no; `full.parties.subcontractor-analysis` › period retention released net: **0.00** (2026-04-01 → 2026-12-19) — no; `full.parties.labour-contractor-analysis` › period retention released net: **145.00** (2026-04-01 → 2026-12-19) — yes; `quick.suppliers.due-summary` › period retention released net: **295.00** (All recorded history → 2026-12-19) — no
- **period returned value** (2 reports) — same: `transfer.in-transit` › period returned value: **0.00** (All recorded history → 2026-12-19) — base; `transfer.delayed-receipts` › period returned value: **0.00** (All recorded history → 2026-12-19) — yes
- **period tax remitted** (7 reports) — differs: `quick.people.labour-subcontract` › period tax remitted: **0.00** (All recorded history → 2026-12-19) — base; `quick.payments.due-vs-paid` › period tax remitted: **2,348.00** (All recorded history → 2026-12-19) — no; `full.parties.supplier-analysis` › period tax remitted: **2,348.00** (2026-04-01 → 2026-12-19) — no; `full.parties.subcontractor-analysis` › period tax remitted: **0.00** (2026-04-01 → 2026-12-19) — yes; `full.parties.labour-contractor-analysis` › period tax remitted: **0.00** (2026-04-01 → 2026-12-19) — yes; `quick.suppliers.due-summary` › period tax remitted: **2,348.00** (All recorded history → 2026-12-19) — no; `quick.suppliers.transactions` › period tax remitted: **2,348.00** (All recorded history → 2026-12-19) — no
- **period withholding** (6 reports) — differs: `quick.people.labour-subcontract` › period withholding: **16.00** (All recorded history → 2026-12-19) — base; `quick.payments.due-vs-paid` › period withholding: **3,521.00** (All recorded history → 2026-12-19) — no; `full.parties.supplier-analysis` › period withholding: **3,521.00** (2026-04-01 → 2026-12-19) — no; `full.parties.subcontractor-analysis` › period withholding: **0.00** (2026-04-01 → 2026-12-19) — no; `full.parties.labour-contractor-analysis` › period withholding: **16.00** (2026-04-01 → 2026-12-19) — yes; `quick.suppliers.due-summary` › period withholding: **3,521.00** (All recorded history → 2026-12-19) — no
- **Principal loss** (3 reports) — same: `fdbg.fd-summary` › Principal loss: **0.00** (All recorded history → 2026-12-19) — base; `fdbg.fd-ledger` › Principal loss: **0.00** (All recorded history → 2026-12-19) — yes; `fdbg.fd-maturity` › Principal loss: **0.00** (All recorded history → 2026-12-19) — yes
- **Principal released** (3 reports) — same: `fdbg.fd-summary` › Principal released: **4,600.00** (All recorded history → 2026-12-19) — base; `fdbg.fd-ledger` › Principal released: **4,600.00** (All recorded history → 2026-12-19) — yes; `fdbg.fd-maturity` › Principal released: **4,600.00** (All recorded history → 2026-12-19) — yes
- **Principal repaid** (2 reports) — dates differ (not compared): `register.loans` › Principal repaid: **1,390.00** (2026-04-01 → 2026-12-19) — other period; `lender-statements` › Principal repaid: **0.00** (2026-11-01 → 2026-11-30) — other period
- **Rakam** (2 reports) — differs: `register.kiraya` › Rakam: **2,42,648.50** (2026-12-01 → 2026-12-19) — base; `register.trip` › Rakam: **2,39,298.00** (2026-12-01 → 2026-12-19) — no
- **Recognised revenue** (3 reports) — same: `full.financial.profitability` › Recognised revenue: **2,47,990.00** (2026-04-01 → 2026-12-19) — base; `quick.company.gross-profit` › Recognised revenue: **2,47,990.00** (All recorded history → 2026-12-19) — yes; `quick.company.net-profit` › Recognised revenue: **2,47,990.00** (All recorded history → 2026-12-19) — yes
- **Recoverable now (= Retention due)** (2 reports) — same: `register.govt-receipts` › Recoverable now (= Retention due): **0.00** (2026-04-01 → 2026-12-19) — base; `full.financial.receipts-analysis` › Recoverable now (= Retention due): **0.00** (2026-04-01 → 2026-12-19) — yes
- **Refunds** (7 reports) — differs: `register.payments` › Refunds: **−12,885.50** (2026-04-01 → 2026-12-19) — base; `full.financial.payments-analysis` › Refunds: **−12,885.50** (2026-04-01 → 2026-12-19) — yes; `quick.payments.summary` › Refunds: **−12,885.50** (All recorded history → 2026-12-19) — yes; `quick.payments.by-bank` › Refunds: **−12,885.50** (All recorded history → 2026-12-19) — yes; `quick.payments.by-party-type` › Refunds: **−12,885.50** (All recorded history → 2026-12-19) — yes; `quick.payments.recent` › Refunds: **0.00** (2026-12-12 → 2026-12-19) — no; `full.parties.payment-history` › Refunds: **−12,885.50** (2026-04-01 → 2026-12-19) — yes
- **rejected amount** (3 reports) — same: `roznamcha.site-expenses` › rejected amount: **0.00** (All recorded history → 2026-12-19) — base; `roznamcha.staff-expenses` › rejected amount: **0.00** (All recorded history → 2026-12-19) — yes; `roznamcha.pending-expenses` › rejected amount: **0.00** (All recorded history → 2026-12-19) — yes
- **Retention deferred** (3 reports) — same where the dates match: `register.govt-receipts` › Retention deferred: **4,010.00** (2026-04-01 → 2026-12-19) — base; `full.financial.receipts-analysis` › Retention deferred: **4,010.00** (2026-04-01 → 2026-12-19) — yes; `outstanding.receivables` › Retention deferred: **4,010.00** (to None) — other period
- **Retention due** (3 reports) — same where the dates match: `register.govt-receipts` › Retention due: **0.00** (2026-04-01 → 2026-12-19) — base; `full.financial.receipts-analysis` › Retention due: **0.00** (2026-04-01 → 2026-12-19) — yes; `outstanding.receivables` › Retention due: **0.00** (to None) — other period
- **Retention held** (2 reports) — same · in part A: `register.bills` › Retention held: **6,438.86** (2026-04-01 → 2026-12-19) — base; `full.financial.bills-analysis` › Retention held: **6,438.86** (2026-04-01 → 2026-12-19) — yes
- **returned value** (2 reports) — same: `inventory.consumption` › returned value: **0.00** (All recorded history → 2026-12-19) — base; `full.inventory.consumption-analysis` › returned value: **0.00** (2026-04-01 → 2026-12-19) — yes
- **Revenue recognised** (2 reports) — same: `register.govt-receipts` › Revenue recognised: **2,47,990.00** (2026-04-01 → 2026-12-19) — base; `full.financial.receipts-analysis` › Revenue recognised: **2,47,990.00** (2026-04-01 → 2026-12-19) — yes
- **Reversals** (2 reports) — same: `register.salary` › Reversals: **−70,827.50** (All recorded history → 2026-12-19) — base; `register.salary-payments` › Reversals: **−70,827.50** (2026-04-01 → 2026-12-19) — yes
- **Reversed** (10 reports) — differs: `register.payments` › Reversed: **−61,45,007.50** (2026-04-01 → 2026-12-19) — base; `full.financial.payments-analysis` › Reversed: **−61,45,007.50** (2026-04-01 → 2026-12-19) — yes; `quick.payments.summary` › Reversed: **−61,45,007.50** (All recorded history → 2026-12-19) — yes; `quick.payments.by-bank` › Reversed: **−61,45,007.50** (All recorded history → 2026-12-19) — yes; `quick.payments.by-party-type` › Reversed: **−61,45,007.50** (All recorded history → 2026-12-19) — yes; `quick.payments.recent` › Reversed: **−6,07,826.00** (2026-12-12 → 2026-12-19) — no; `full.parties.payment-history` › Reversed: **−61,45,007.50** (2026-04-01 → 2026-12-19) — yes; `roznamcha.site-expenses` › reversed: **−710.00** (All recorded history → 2026-12-19) — no; `roznamcha.staff-expenses` › reversed: **0.00** (All recorded history → 2026-12-19) — no; `roznamcha.pending-expenses` › reversed: **−710.00** (All recorded history → 2026-12-19) — no
- **salary** (2 reports) — same · in part A: `full.projects.cost-analysis` › salary: **12,14,646.08** (2026-04-01 → 2026-12-19) — base; `quick.sites.cost-split` › salary: **12,14,646.08** (All recorded history → 2026-12-19) — yes
- **Salary (earned)** (7 reports) — same · in part A: `register.other-expenses` › Salary (earned): **12,14,646.08** (2026-04-01 → 2026-12-19) — base; `expense.summary` › Salary (earned): **12,14,646.08** (All recorded history → 2026-12-19) — yes; `expense.by-site` › Salary (earned): **12,14,646.08** (All recorded history → 2026-12-19) — yes; `expense.by-category` › Salary (earned): **12,14,646.08** (All recorded history → 2026-12-19) — yes; `expense.monthly-trend` › Salary (earned): **12,14,646.08** (All recorded history → 2026-12-19) — yes; `expense.by-party` › Salary (earned): **12,14,646.08** (All recorded history → 2026-12-19) — yes; `expense.daily` › Salary (earned): **12,14,646.08** (All recorded history → 2026-12-19) — yes
- **Salary paid** (2 reports) — same · in part A: `current-status` › Salary paid: **11,87,916.08** (2026-04-01 → 2026-12-19) — base; `salary.staff-ledger-summary` › Salary paid: **11,87,916.08** (All recorded history → 2026-12-19) — yes
- **Salary TDS deposited** (2 reports) — same: `tax-summary` › Salary TDS deposited: **26,730.00** (2026-04-01 → 2026-12-19) — base; `register.salary` › Salary TDS deposited: **26,730.00** (All recorded history → 2026-12-19) — yes
- **Salary TDS to deposit** (2 reports) — same · in part A: `salary-tds-pending` › Salary TDS to deposit: **1,26,921.23** (to 2026-12-19) — base; `register.salary` › Salary TDS to deposit: **1,26,921.23** (All recorded history → 2026-12-19) — yes
- **supplier liability** (6 reports) — differs: `quick.people.labour-subcontract` › supplier liability: **4,23,840.66** (All recorded history → 2026-12-19) — base; `quick.payments.due-vs-paid` › supplier liability: **1,10,97,839.93** (All recorded history → 2026-12-19) — no; `full.parties.supplier-analysis` › supplier liability: **1,10,97,839.93** (2026-04-01 → 2026-12-19) — no; `full.parties.subcontractor-analysis` › supplier liability: **4,012.00** (2026-04-01 → 2026-12-19) — no; `full.parties.labour-contractor-analysis` › supplier liability: **4,19,828.66** (2026-04-01 → 2026-12-19) — no; `quick.suppliers.due-summary` › supplier liability: **1,10,97,839.93** (All recorded history → 2026-12-19) — no
- **tax due** (6 reports) — differs: `quick.people.labour-subcontract` › tax due: **16.00** (All recorded history → 2026-12-19) — base; `quick.payments.due-vs-paid` › tax due: **1,173.00** (All recorded history → 2026-12-19) — no; `full.parties.supplier-analysis` › tax due: **1,173.00** (2026-04-01 → 2026-12-19) — no; `full.parties.subcontractor-analysis` › tax due: **0.00** (2026-04-01 → 2026-12-19) — no; `full.parties.labour-contractor-analysis` › tax due: **16.00** (2026-04-01 → 2026-12-19) — yes; `quick.suppliers.due-summary` › tax due: **1,173.00** (All recorded history → 2026-12-19) — no
- **TDS to recover** (2 reports) — same: `register.govt-receipts` › TDS to recover: **100.00** (2026-04-01 → 2026-12-19) — base; `full.financial.receipts-analysis` › TDS to recover: **100.00** (2026-04-01 → 2026-12-19) — yes
- **Total Amount** (8 reports) — differs · in part A: `register.bills` › Total Amount: **1,10,97,445.93** (2026-04-01 → 2026-12-19) — base; `register.payments` › Total Amount: **70,80,025.58** (2026-04-01 → 2026-12-19) — no; `register.challans` › Total Amount: **77,88,416.09** (2026-04-01 → 2026-12-19) — no; `register.salary` › Total Amount: **11,87,916.08** (All recorded history → 2026-12-19) — no; `register.roznamcha` › Total Amount: **281.00** (2026-04-01 → 2026-12-19) — no; `register.p2-deals` › Total Amount: **5,09,150.00** (2026-04-01 → 2026-12-19) — no; `register.inventory-transactions` › Total Amount: **78,76,773.19** (2026-04-01 → 2026-12-19) — no; `register.salary-payments` › Total Amount: **11,87,916.08** (2026-04-01 → 2026-12-19) — no
- **total balance** (2 reports) — same · in part A: `roznamcha.wallet-balances` › total balance: **14,801.00** (All recorded history → 2026-12-19) — base; `roznamcha.transfers-summary` › total balance: **14,801.00** (All recorded history → 2026-12-19) — yes
- **Total cost** (13 reports) — same · in part A: `register.other-expenses` › Total cost: **98,98,410.27** (2026-04-01 → 2026-12-19) — base; `expense.summary` › Total cost: **98,98,410.27** (All recorded history → 2026-12-19) — yes; `expense.by-site` › Total cost: **98,98,410.27** (All recorded history → 2026-12-19) — yes; `expense.by-category` › Total cost: **98,98,410.27** (All recorded history → 2026-12-19) — yes; `expense.monthly-trend` › Total cost: **98,98,410.27** (All recorded history → 2026-12-19) — yes; `expense.top-expenses` › Total cost: **98,98,410.27** (All recorded history → 2026-12-19) — yes; `expense.by-party` › Total cost: **98,98,410.27** (All recorded history → 2026-12-19) — yes; `expense.checking-status` › Total cost: **98,98,410.27** (All recorded history → 2026-12-19) — yes; `expense.daily` › Total cost: **98,98,410.27** (All recorded history → 2026-12-19) — yes; `full.financial.profitability` › Total cost: **98,98,410.27** (2026-04-01 → 2026-12-19) — yes; `quick.company.net-profit` › Total cost: **98,98,410.27** (All recorded history → 2026-12-19) — yes; `full.projects.cost-analysis` › total cost: **98,98,410.27** (2026-04-01 → 2026-12-19) — yes; `quick.sites.money-snapshot` › total cost: **98,98,410.27** (All recorded history → 2026-12-19) — yes
- **Total CTC** (3 reports) — same · in part A: `salary.ctc-site-wise` › Total CTC: **1,38,54,621.71** (All recorded history → 2026-12-19) — base; `salary.ctc-month-wise` › Total CTC: **1,38,54,621.71** (All recorded history → 2026-12-19) — yes; `salary.ctc-period-wise` › Total CTC: **1,38,54,621.71** (All recorded history → 2026-12-19) — yes
- **total expenses** (4 reports) — differs: `roznamcha.site-expenses` › total expenses: **66.00** (All recorded history → 2026-12-19) — base; `roznamcha.staff-expenses` › total expenses: **0.00** (All recorded history → 2026-12-19) — no; `roznamcha.pending-expenses` › total expenses: **66.00** (All recorded history → 2026-12-19) — yes; `full.projects.cost-analysis` › total expenses: **13,62,205.68** (2026-04-01 → 2026-12-19) — no
- **Total income** (2 reports) — same: `full.financial.profitability` › Total income: **2,83,846.95** (2026-04-01 → 2026-12-19) — base; `quick.company.net-profit` › Total income: **2,83,846.95** (All recorded history → 2026-12-19) — yes
- **Total Pending** (3 reports) — differs · in part A: `p2.pending` › Total Pending: **1,90,190.00** (to 2026-12-19) — other period; `outstanding.payables` › Total pending: **62,65,929.03** (to None) — base; `outstanding.receivables` › Total pending: **1,96,200.00** (to None) — no
- **Total Received** (2 reports) — dates differ (not compared) · in part A: `p2.receipts` › Total Received: **91,320.00** (to 2026-12-19) — other period; `full.projects.overview` › total received: **2,39,860.00** (to None) — other period
- **total spent** (4 reports) — differs · in part A: `roznamcha.site-expenses` › total spent: **281.00** (All recorded history → 2026-12-19) — base; `roznamcha.staff-expenses` › total spent: **0.00** (All recorded history → 2026-12-19) — no; `roznamcha.pending-expenses` › total spent: **281.00** (All recorded history → 2026-12-19) — yes; `full.projects.overview` › total spent: **98,98,410.27** (to None) — other period
- **total value** (7 reports) — same · in part A: `inventory.valuation` › total value: **78,25,528.33** (All recorded history → 2026-12-19) — base; `inventory.movement` › total value: **78,25,528.33** (All recorded history → 2026-12-19) — yes; `inventory.low-stock` › total value: **78,25,528.33** (All recorded history → 2026-12-19) — yes; `inventory.by-site` › total value: **78,25,528.33** (All recorded history → 2026-12-19) — yes; `inventory.rate-history` › total value: **78,25,528.33** (All recorded history → 2026-12-19) — yes; `inventory.consumption` › total value: **78,25,528.33** (All recorded history → 2026-12-19) — yes; `inventory.dead-stock` › total value: **78,25,528.33** (All recorded history → 2026-12-19) — yes
- **unapplied advance** (6 reports) — differs: `quick.people.labour-subcontract` › unapplied advance: **7,46,188.50** (All recorded history → 2026-12-19) — base; `quick.payments.due-vs-paid` › unapplied advance: **58,22,341.50** (All recorded history → 2026-12-19) — no; `full.parties.supplier-analysis` › unapplied advance: **58,22,341.50** (2026-04-01 → 2026-12-19) — no; `full.parties.subcontractor-analysis` › unapplied advance: **411.50** (2026-04-01 → 2026-12-19) — no; `full.parties.labour-contractor-analysis` › unapplied advance: **7,45,777.00** (2026-04-01 → 2026-12-19) — no; `quick.suppliers.due-summary` › unapplied advance: **58,22,341.50** (All recorded history → 2026-12-19) — no
- **unchecked amount** (3 reports) — differs: `roznamcha.site-expenses` › unchecked amount: **281.00** (All recorded history → 2026-12-19) — base; `roznamcha.staff-expenses` › unchecked amount: **0.00** (All recorded history → 2026-12-19) — no; `roznamcha.pending-expenses` › unchecked amount: **281.00** (All recorded history → 2026-12-19) — yes
- **unchecked invoice face** (6 reports) — differs: `quick.people.labour-subcontract` › unchecked invoice face: **4,22,256.66** (All recorded history → 2026-12-19) — base; `quick.payments.due-vs-paid` › unchecked invoice face: **1,09,71,965.93** (All recorded history → 2026-12-19) — no; `full.parties.supplier-analysis` › unchecked invoice face: **1,09,71,965.93** (2026-04-01 → 2026-12-19) — no; `full.parties.subcontractor-analysis` › unchecked invoice face: **4,012.00** (2026-04-01 → 2026-12-19) — no; `full.parties.labour-contractor-analysis` › unchecked invoice face: **4,18,244.66** (2026-04-01 → 2026-12-19) — no; `quick.suppliers.due-summary` › unchecked invoice face: **1,09,71,965.93** (All recorded history → 2026-12-19) — no
- **Under BG lien** (3 reports) — same: `fdbg.fd-summary` › Under BG lien: **2,10,700.00** (All recorded history → 2026-12-19) — base; `fdbg.fd-ledger` › Under BG lien: **2,10,700.00** (All recorded history → 2026-12-19) — yes; `fdbg.fd-maturity` › Under BG lien: **2,10,700.00** (All recorded history → 2026-12-19) — yes
- **verified selected line value** (2 reports) — same: `quick.suppliers.item-spend` › verified selected line value: **1,07,63,671.82** (All recorded history → 2026-12-19) — base; `quick.suppliers.rate-compare` › verified selected line value: **1,07,63,671.82** (All recorded history → 2026-12-19) — yes
- **Waiting value** (2 reports) — dates differ (not compared): `full.operations.checking-status` › Waiting value: **3,28,92,025.89** (2026-04-01 → 2026-12-18 · recorded 2026-12-17) — other period; `full.operations.document-aging` › Waiting value: **3,28,92,620.22** (All recorded history → 2026-12-19) — other period
