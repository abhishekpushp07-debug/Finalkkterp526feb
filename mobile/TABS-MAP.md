# TABS-MAP — where every report sits (Phase 77, live catalogue ST7301 Owner, 2026-12-19T20:45)

Each tab / section in screen order, each report with the field that places it. `catalog.*` = the website's catalogue decides; `app F-n` = the owner's decided app layout (product overview F-7 stories, F-8 grid, F-9 other books, F-22 Bill, F-23 Payment); the catalogue has no tab field, so for those the check is: every report is in the catalogue and open to this person.

**Result: 0 placement differences, 0 duplicates.**

Fixed in the app this phase (before: the same checks found 2):
- Payment tab lost **Outstanding Receivables** (F-23): it is now a दिखाओ view of Outstanding Payables and the hub only knew catalogue reports → `src/Hub.tsx` uses `specIndex` (a view is shown alone, as Naye already does).
- Ledgers story lost **Loans Register** (`register.loans`, now a view of Loan & Interest, which is not in that story) → `src/content.ts storyReports`: a story id that is a view is its own card when its report is not in the story; a view whose report is in the story stays behind that report's दिखाओ chooser (Labour, Salary, PC — no duplicate).

## Home tab

| # | Section | Report | Placed by |
|---|---|---|---|
| 1 | Stories row | Wallet (`Wallet`) | app F-7 (src/content.ts STORIES) + catalog.naye.story |
| 2 | Stories row | Important (`Important`) | app F-7 (src/content.ts STORIES) + catalog.naye.story |
| 3 | Stories row | P2 (`P2`) | app F-7 (src/content.ts STORIES) + catalog.naye.story |
| 4 | Stories row | Labour Contractor (`Labour Contractor`) | app F-7 (src/content.ts STORIES) + catalog.naye.story |
| 5 | Stories row | Salary (`Salary`) | app F-7 (src/content.ts STORIES) + catalog.naye.story |
| 6 | Stories row | Work Programme (`Work Programme`) | app F-7 (src/content.ts STORIES) + catalog.naye.story |
| 7 | Stories row | PC (`PC`) | app F-7 (src/content.ts STORIES) + catalog.naye.story |
| 8 | Stories row | Government (`Government`) | app F-7 (src/content.ts STORIES) + catalog.naye.story |
| 9 | Stories row | Stock (`Stock`) | app F-7 (src/content.ts STORIES) + catalog.naye.story |
| 10 | Stories row | Expenses (`Expenses`) | app F-7 (src/content.ts STORIES) + catalog.naye.story |
| 11 | Stories row | Ledgers (`Ledgers`) | app F-7 (src/content.ts STORIES) + catalog.naye.story |
| 12 | Stories row | History (`History`) | app F-7 (src/content.ts STORIES) + catalog.naye.story |
| 13 | Stories row | Quick & Full (`Quick & Full`) | app F-7 (src/content.ts STORIES) + catalog.naye.story |
| 14 | Checking strip | Checking dashboard (sirf dekhna) (`checking`) | catalog.groups[checking] |
| 15 | Grid | Current Status (`current-status`) | app F-8 grid (src/content.ts GRID) |
| 16 | Grid | Company Insights (`company-insights`) | app F-8 grid (src/content.ts GRID) |
| 17 | Grid | Audit (CA) (`audit-book`) | app F-8 grid (src/content.ts GRID) |
| 18 | Grid | Real Stock Status (`real-stock-status`) | app F-8 grid (src/content.ts GRID) |
| 19 | Grid | Payments Register (`register.payments`) | app F-8 grid (src/content.ts GRID) |
| 20 | Grid | Loan & Interest (`loan-interest`) | app F-8 grid (src/content.ts GRID) |
| 21 | Books · Universal | Universal Report (paanchon books) (`universal-report`) | catalog.home[books] + /universal/options |
| 22 | Books · Other books | Dues & Advance Book (`dues-advance-book`) | app F-9 (src/content.ts OTHER_BOOKS) |
| 23 | Books · Other books | Bank Book (`bank-book`) | app F-9 (src/content.ts OTHER_BOOKS) |
| 24 | Books · Other books | Cash Day Book (`cash-day-book`) | app F-9 (src/content.ts OTHER_BOOKS) |
| 25 | Books · Other books | Individual ledger (har type) (`ledger`) | app F-9 (src/content.ts OTHER_BOOKS) |
| 26 | Books · Other books | Loan & Interest (`loan-interest`) | app F-9 (src/content.ts OTHER_BOOKS) |
| 27 | Books · Other books | Audit (CA) (`audit-book`) | app F-9 (src/content.ts OTHER_BOOKS) |
| 28 | Naye · Important | Site Performance (`full.projects.site-performance`) | catalog.naye.groups[important] |
| 29 | Naye · Important | Simple Gross Profit (`quick.company.gross-profit`) | catalog.naye.groups[important] |
| 30 | Naye · Important | Simple Net Profit (`quick.company.net-profit`) | catalog.naye.groups[important] |
| 31 | Naye · Important | Profitability Analysis (`full.financial.profitability`) | catalog.naye.groups[important] |
| 32 | Naye · Important | Loan & Interest (`loan-interest`) | catalog.naye.groups[important] |
| 33 | Naye · Important | Tax Summary (GST + TDS) (`tax-summary`) | catalog.naye.groups[important] |
| 34 | Naye · Important | FD Maturity Calendar (`fdbg.fd-maturity`) | catalog.naye.groups[important] |
| 35 | Naye · Important | Low Stock Alert (`inventory.low-stock`) | catalog.naye.groups[important] |
| 36 | Naye · Paisa / Profit | Govt Receipts Analysis (`full.financial.receipts-analysis`) | catalog.naye.groups[paisa] |
| 37 | Naye · Paisa / Profit | Detailed Company Analysis (`quick.company.detailed-analysis`) | catalog.naye.groups[paisa] |
| 38 | Naye · Paisa / Profit | Bank Reconciliation (`full.financial.bank-reconciliation`) | catalog.naye.groups[paisa] |
| 39 | Naye · Site | Cost Analysis (`full.projects.cost-analysis`) | catalog.naye.groups[site] |
| 40 | Naye · Site | Material vs Budget (`full.projects.material-consumption-vs-budget`) | catalog.naye.groups[site] |
| 41 | Naye · Site | Site Cost Split (`quick.sites.cost-split`) | catalog.naye.groups[site] |
| 42 | Naye · Site | Next 30/60/90 Day Need vs Stock (`wp.S2-upcoming-need`) | catalog.naye.groups[site] |
| 43 | Naye · Loan, FD/BG, Tax | Lender Statements (monthly) (`lender-statements`) | catalog.naye.groups[loan-fd-tax] |
| 44 | Naye · Loan, FD/BG, Tax | FD Summary (`fdbg.fd-summary`) | catalog.naye.groups[loan-fd-tax] |
| 45 | Naye · Loan, FD/BG, Tax | BG Summary (`fdbg.bg-summary`) | catalog.naye.groups[loan-fd-tax] |
| 46 | Naye · Loan, FD/BG, Tax | Salary TDS — Govt ko dena baaki (`salary-tds-pending`) | catalog.naye.groups[loan-fd-tax] |
| 47 | Naye · Party / Supplier | Party Summary (`quick.people.party-summary`) | catalog.naye.groups[party] |
| 48 | Naye · Party / Supplier | Supplier Analysis (`full.parties.supplier-analysis`) | catalog.naye.groups[party] |
| 49 | Naye · Party / Supplier | Supplier Rate Compare (`quick.suppliers.rate-compare`) | catalog.naye.groups[party] |
| 50 | Naye · Stock | In Transit (`transfer.in-transit`) | catalog.naye.groups[stock] |
| 51 | Naye · Salary | Payment Status (`salary.payment-status`) | catalog.naye.groups[salary] |
| 52 | Naye · Salary | Site-wise Salary Cost (`salary.site-cost-summary`) | catalog.naye.groups[salary] |
| 53 | Naye · Party aur paisa | Party Transactions (`quick.people.transactions`) | catalog.naye.groups[aur-paisa] |
| 54 | Naye · Party aur paisa | Roznamcha Register (`register.roznamcha`) | catalog.naye.groups[aur-paisa] |
| 55 | Naye · Party aur paisa | Category Kharch Report (`category-kharch`) | catalog.naye.groups[aur-paisa] |
| 56 | Naye · Party aur paisa | Other Expenses (Total Expense) (`register.other-expenses`) | catalog.naye.groups[aur-paisa] |
| 57 | Naye · Party aur paisa | P2 Deals Register (`register.p2-deals`) | catalog.naye.groups[aur-paisa] |
| 58 | Naye · Party aur paisa | FD & BG Register (`register.fd-bg`) | catalog.naye.groups[aur-paisa] |
| 59 | Naye · Staff aur salary | Staff Salary Ledger (`salary.staff-ledger-summary`) | catalog.naye.groups[aur-staff] |
| 60 | Naye · Staff aur salary | Staff Salary & Advance (`quick.people.staff-advance`) | catalog.naye.groups[aur-staff] |
| 61 | Naye · Staff aur salary | Site-wise CTC (`salary.ctc-site-wise`) | catalog.naye.groups[aur-staff] |
| 62 | Naye · Staff aur salary | Site-wise PC (`pc.site-wise`) | catalog.naye.groups[aur-staff] |
| 63 | Naye · Site aur Checking | Site Unchecked Control (`quick.sites.unchecked-control`) | catalog.naye.groups[aur-site] |
| 64 | Naye · Site aur Checking | Site Material Summary (`quick.sites.material-summary`) | catalog.naye.groups[aur-site] |
| 65 | Naye · Site aur Checking | Checking Status (`full.operations.checking-status`) | catalog.naye.groups[aur-site] |
| 66 | Naye · Site aur Checking | Audit Trail (`audit-trail`) | catalog.naye.groups[aur-site] |
| 67 | Naye · Site aur Checking | User Activity (`full.operations.user-activity`) | catalog.naye.groups[aur-site] |
| 68 | Naye · Supplier aur rate | Supplier Item Spend (`quick.suppliers.item-spend`) | catalog.naye.groups[aur-supplier] |
| 69 | Naye · Supplier aur rate | Rate Comparison (`full.parties.rate-comparison`) | catalog.naye.groups[aur-supplier] |
| 70 | Naye · Supplier aur rate | Rate Intelligence (`market-rates`) | catalog.naye.groups[aur-supplier] |
| 71 | Naye · Supplier aur rate | Credit Analysis (`full.parties.credit-analysis`) | catalog.naye.groups[aur-supplier] |
| 72 | Naye · Supplier aur rate | Subcontractor Analysis (`full.parties.subcontractor-analysis`) | catalog.naye.groups[aur-supplier] |
| 73 | Naye · Supplier aur rate | Labour Contractor Analysis (`full.parties.labour-contractor-analysis`) | catalog.naye.groups[aur-supplier] |
| 74 | Naye · Stock | Inventory Transactions Register (`register.inventory-transactions`) | catalog.naye.groups[aur-stock] |
| 75 | Naye · Stock | Stock Movement (`inventory.movement`) | catalog.naye.groups[aur-stock] |
| 76 | Naye · Stock | Site-wise Distribution (`inventory.by-site`) | catalog.naye.groups[aur-stock] |
| 77 | Naye · Stock | Rate History (`inventory.rate-history`) | catalog.naye.groups[aur-stock] |
| 78 | Naye · Stock | Consumption Analysis (`inventory.consumption`) | catalog.naye.groups[aur-stock] |
| 79 | Naye · Stock | Dead Stock (`inventory.dead-stock`) | catalog.naye.groups[aur-stock] |
| 80 | Naye · Stock | Delayed Receipts (`transfer.delayed-receipts`) | catalog.naye.groups[aur-stock] |
| 81 | Naye · Kaam ki pragati | Progress Tracking (`full.projects.progress-tracking`) | catalog.naye.groups[aur-kaam] |
| 82 | Naye · Kaam ki pragati | Daily Progress (`full.projects.daily-progress`) | catalog.naye.groups[aur-kaam] |

## Bill tab

| # | Section | Report | Placed by |
|---|---|---|---|
| 1 | Bills | Bills Register (`register.bills`) | app F-22 (src/content.ts BILL_TABS); catalog group `registers` |
| 2 | Supplier Challans | Supplier Challan Register (`register.challans`) | app F-22 (src/content.ts BILL_TABS); catalog group `registers` |
| 3 | Kiraya | Kiraya Register (`register.kiraya`) | app F-22 (src/content.ts BILL_TABS); catalog group `registers` |
| 4 | Trip | Trip Register (`register.trip`) | app F-22 (src/content.ts BILL_TABS); catalog group `registers` |
| 5 | Fee | Fee Register (`register.fee`) | app F-22 (src/content.ts BILL_TABS); catalog group `registers` |
| 6 | Outstanding Payables | Outstanding Payables (`outstanding.payables`) | app F-22 (src/content.ts BILL_TABS); catalog group `outstanding` |

## Payment tab

| # | Section | Report | Placed by |
|---|---|---|---|
| 1 | Payments | Payments Register (`register.payments`) | app F-23 (src/content.ts PAYMENT_TABS); catalog group `registers` |
| 2 | Bank Book | Bank Book (`bank-book`) | app F-23 (src/content.ts PAYMENT_TABS); catalog group `books` |
| 3 | Govt Receipts | Govt Receipts (RA) Register (`register.govt-receipts`) | app F-23 (src/content.ts PAYMENT_TABS); catalog group `registers` |
| 4 | Other Income | Other Income Register (`register.other-income`) | app F-23 (src/content.ts PAYMENT_TABS); catalog group `registers` |
| 5 | Outstanding Receivables | Outstanding Receivables (`outstanding.receivables`) | app F-23 (src/content.ts PAYMENT_TABS); catalog group `?` |

## Checking tab

| # | Section | Report | Placed by |
|---|---|---|---|
| 1 | Checking dashboard (types, entries, decisions) | Checking (`checking`) | catalog.groups[checking]; data from GET /checking |

## All Reports

| # | Section | Report | Placed by |
|---|---|---|---|
| 1 | home · Company Report aur Current Insights | Current Status (`current-status`) | catalog.home[company] n=1 |
| 2 | home · Company Report aur Current Insights | Company Insights (`company-insights`) | catalog.home[company] n=2 |
| 3 | home · Company Report aur Current Insights | Company Insights · card popup (27 cards) (`company-insights.drill`) | catalog.home[company] n=3 |
| 4 | home · Company Report aur Current Insights | Company Insights · card popup (27 cards) (`company-insights.drill`) | catalog.home[company] n=3 also |
| 5 | home · Company Report aur Current Insights | Total Party Dues (`total-party-dues`) | catalog.home[company] n=4 |
| 6 | home · Company Report aur Current Insights | Concurrent Supplier Report (`company-insights.suppliers`) | catalog.home[company] n=5 |
| 7 | home · Company Report aur Current Insights | Concurrent Party (Except Suppliers) (`company-insights.parties`) | catalog.home[company] n=6 |
| 8 | home · Company Report aur Current Insights | Concurrent Site Report (`company-insights.site-suppliers`) | catalog.home[company] n=7 |
| 9 | home · Company Report aur Current Insights | Concurrent Party Report (Site-wise) (`company-insights.site-parties`) | catalog.home[company] n=8 |
| 10 | home · Company Report aur Current Insights | Loan Aggregate Report (`company-insights.loans`) | catalog.home[company] n=9 |
| 11 | home · Company Report aur Current Insights | Aggregate All Expense (`company-insights.expenses`) | catalog.home[company] n=10 |
| 12 | home · Saare Register | Bills Register (`register.bills`) | catalog.home[registers] n=11 |
| 13 | home · Saare Register | Payments Register (`register.payments`) | catalog.home[registers] n=12 |
| 14 | home · Saare Register | Govt Receipts (RA) Register (`register.govt-receipts`) | catalog.home[registers] n=13 |
| 15 | home · Saare Register | Daily Kharch Register (`register.daily-kharch`) | catalog.home[registers] n=14 |
| 16 | home · Saare Register | Other Income Register (`register.other-income`) | catalog.home[registers] n=15 |
| 17 | home · Saare Register | Supplier Challan Register (`register.challans`) | catalog.home[registers] n=16 |
| 18 | home · Saare Register | Site Transfer Register (`register.site-transfers`) | catalog.home[registers] n=17 |
| 19 | home · Saare Register | Salary Register (`register.salary`) | catalog.home[registers] n=18 |
| 20 | home · Saare Register | Labour Register (`register.labour`) | catalog.home[registers] n=19 |
| 21 | home · Saare Register | Kiraya Register (`register.kiraya`) | catalog.home[registers] n=20 |
| 22 | home · Saare Register | Trip Register (`register.trip`) | catalog.home[registers] n=21 |
| 23 | home · Saare Register | Fee Register (`register.fee`) | catalog.home[registers] n=22 |
| 24 | home · Saare Register | TDS Register (`tds-register`) | catalog.home[registers] n=23 |
| 25 | home · Saare Register | PC Register (`pc.register`) | catalog.home[registers] n=24 |
| 26 | home · Saare Register | P2 Receipts Register (`p2.receipts`) | catalog.home[registers] n=25 |
| 27 | home · Stock aur kaam | Real Stock Status (`real-stock-status`) | catalog.home[stock] n=26 |
| 28 | home · Stock aur kaam | Stock Ledger (`stock-ledger`) | catalog.home[stock] n=27 |
| 29 | home · Stock aur kaam | Site Cost (`site-cost`) | catalog.home[stock] n=28 |
| 30 | home · Stock aur kaam | Work Programme (`work-programme`) | catalog.home[stock] n=29 |
| 31 | home · Books aur hisaab | Dues & Advance Book (`dues-advance-book`) | catalog.home[books] n=30 |
| 32 | home · Books aur hisaab | Bank Book (`bank-book`) | catalog.home[books] n=31 |
| 33 | home · Books aur hisaab | Cash Day Book (`cash-day-book`) | catalog.home[books] n=32 |
| 34 | home · Books aur hisaab | Individual ledger (har type) (`ledger`) | catalog.home[books] n=33 |
| 35 | home · Books aur hisaab | Universal Report (paanchon books) (`universal-report`) | catalog.home[books] n=34 |
| 36 | home · Books aur hisaab | Checking (`(checking flow)`) | catalog.home[books] n=35 |
| 37 | more · Books | Audit (CA) (`audit-book`) | catalog.more[books] |
| 38 | more · P2 reports | P2 Deal Summary (`p2.deal-summary`) | catalog.more[p2] |
| 39 | more · P2 reports | P2 Pending (Outstanding) (`p2.pending`) | catalog.more[p2] |
| 40 | more · P2 reports | P2 Commission Cost (`p2.commission-cost`) | catalog.more[p2] |
| 41 | more · P2 reports | P2 Party Statement (`p2.party-statement`) | catalog.more[p2] |
| 42 | more · Subcontract | Subcontract Report (`subcontract.report`) | catalog.more[subcontract] |
| 43 | more · Checking dashboard | Checking dashboard (sirf dekhna) (`checking`) | catalog.more[checking] |
| 44 | more · Expense Reports | Total Expense Summary (`expense.summary`) | catalog.more[expense-reports] |
| 45 | more · Roznamcha Reports | Wallet Balances (`roznamcha.wallet-balances`) | catalog.more[roznamcha-reports] |
| 46 | more · Roznamcha Reports | Site Cash Spent (`roznamcha.site-expenses`) | catalog.more[roznamcha-reports] |
| 47 | more · Full Reports | Bills Analysis (`full.financial.bills-analysis`) | catalog.more[full-reports] |
| 48 | more · Full Reports | Payments Analysis (`full.financial.payments-analysis`) | catalog.more[full-reports] |
| 49 | more · Full Reports | Approval Workflow (`full.operations.approval-workflow`) | catalog.more[full-reports] |
| 50 | more · Quick Reports | Supplier Due Summary (`quick.suppliers.due-summary`) | catalog.more[quick-reports] |
| 51 | more · Quick Reports | Site Money Snapshot (`quick.sites.money-snapshot`) | catalog.more[quick-reports] |
| 52 | more · Quick Reports | Site Due Snapshot (`quick.sites.due-snapshot`) | catalog.more[quick-reports] |
| 53 | more · Quick Reports | Company Money Summary (`quick.company.money-summary`) | catalog.more[quick-reports] |
| 54 | more · Quick Reports | Where Money Went (`quick.company.where-money-went`) | catalog.more[quick-reports] |
| 55 | more · Quick Reports | Cashflow Simple (`quick.company.cashflow`) | catalog.more[quick-reports] |
| 56 | more · Outstanding, alerts & rates | Outstanding Payables (`outstanding.payables`) | catalog.more[outstanding] |
| 57 | more · Outstanding, alerts & rates | Owner Alerts (`owner-alerts`) | catalog.more[outstanding] |
| 58 | more · Outstanding, alerts & rates | Wallet ledger (`wallet-ledger`) | catalog.more[outstanding] |
| 59 | more · Outstanding, alerts & rates | Staff ledger (`staff-ledger`) | catalog.more[outstanding] |
| 60 | naye · Important | Site Performance (`full.projects.site-performance`) | catalog.naye.groups[important] |
| 61 | naye · Important | Simple Gross Profit (`quick.company.gross-profit`) | catalog.naye.groups[important] |
| 62 | naye · Important | Simple Net Profit (`quick.company.net-profit`) | catalog.naye.groups[important] |
| 63 | naye · Important | Profitability Analysis (`full.financial.profitability`) | catalog.naye.groups[important] |
| 64 | naye · Important | Loan & Interest (`loan-interest`) | catalog.naye.groups[important] |
| 65 | naye · Important | Tax Summary (GST + TDS) (`tax-summary`) | catalog.naye.groups[important] |
| 66 | naye · Important | FD Maturity Calendar (`fdbg.fd-maturity`) | catalog.naye.groups[important] |
| 67 | naye · Important | Low Stock Alert (`inventory.low-stock`) | catalog.naye.groups[important] |
| 68 | naye · Paisa / Profit | Govt Receipts Analysis (`full.financial.receipts-analysis`) | catalog.naye.groups[paisa] |
| 69 | naye · Paisa / Profit | Detailed Company Analysis (`quick.company.detailed-analysis`) | catalog.naye.groups[paisa] |
| 70 | naye · Paisa / Profit | Bank Reconciliation (`full.financial.bank-reconciliation`) | catalog.naye.groups[paisa] |
| 71 | naye · Site | Cost Analysis (`full.projects.cost-analysis`) | catalog.naye.groups[site] |
| 72 | naye · Site | Material vs Budget (`full.projects.material-consumption-vs-budget`) | catalog.naye.groups[site] |
| 73 | naye · Site | Site Cost Split (`quick.sites.cost-split`) | catalog.naye.groups[site] |
| 74 | naye · Site | Next 30/60/90 Day Need vs Stock (`wp.S2-upcoming-need`) | catalog.naye.groups[site] |
| 75 | naye · Loan, FD/BG, Tax | Lender Statements (monthly) (`lender-statements`) | catalog.naye.groups[loan-fd-tax] |
| 76 | naye · Loan, FD/BG, Tax | FD Summary (`fdbg.fd-summary`) | catalog.naye.groups[loan-fd-tax] |
| 77 | naye · Loan, FD/BG, Tax | BG Summary (`fdbg.bg-summary`) | catalog.naye.groups[loan-fd-tax] |
| 78 | naye · Loan, FD/BG, Tax | Salary TDS — Govt ko dena baaki (`salary-tds-pending`) | catalog.naye.groups[loan-fd-tax] |
| 79 | naye · Party / Supplier | Party Summary (`quick.people.party-summary`) | catalog.naye.groups[party] |
| 80 | naye · Party / Supplier | Supplier Analysis (`full.parties.supplier-analysis`) | catalog.naye.groups[party] |
| 81 | naye · Party / Supplier | Supplier Rate Compare (`quick.suppliers.rate-compare`) | catalog.naye.groups[party] |
| 82 | naye · Stock | In Transit (`transfer.in-transit`) | catalog.naye.groups[stock] |
| 83 | naye · Salary | Payment Status (`salary.payment-status`) | catalog.naye.groups[salary] |
| 84 | naye · Salary | Site-wise Salary Cost (`salary.site-cost-summary`) | catalog.naye.groups[salary] |
| 85 | naye · Party aur paisa | Party Transactions (`quick.people.transactions`) | catalog.naye.groups[aur-paisa] |
| 86 | naye · Party aur paisa | Roznamcha Register (`register.roznamcha`) | catalog.naye.groups[aur-paisa] |
| 87 | naye · Party aur paisa | Category Kharch Report (`category-kharch`) | catalog.naye.groups[aur-paisa] |
| 88 | naye · Party aur paisa | Other Expenses (Total Expense) (`register.other-expenses`) | catalog.naye.groups[aur-paisa] |
| 89 | naye · Party aur paisa | P2 Deals Register (`register.p2-deals`) | catalog.naye.groups[aur-paisa] |
| 90 | naye · Party aur paisa | FD & BG Register (`register.fd-bg`) | catalog.naye.groups[aur-paisa] |
| 91 | naye · Staff aur salary | Staff Salary Ledger (`salary.staff-ledger-summary`) | catalog.naye.groups[aur-staff] |
| 92 | naye · Staff aur salary | Staff Salary & Advance (`quick.people.staff-advance`) | catalog.naye.groups[aur-staff] |
| 93 | naye · Staff aur salary | Site-wise CTC (`salary.ctc-site-wise`) | catalog.naye.groups[aur-staff] |
| 94 | naye · Staff aur salary | Site-wise PC (`pc.site-wise`) | catalog.naye.groups[aur-staff] |
| 95 | naye · Site aur Checking | Site Unchecked Control (`quick.sites.unchecked-control`) | catalog.naye.groups[aur-site] |
| 96 | naye · Site aur Checking | Site Material Summary (`quick.sites.material-summary`) | catalog.naye.groups[aur-site] |
| 97 | naye · Site aur Checking | Checking Status (`full.operations.checking-status`) | catalog.naye.groups[aur-site] |
| 98 | naye · Site aur Checking | Audit Trail (`audit-trail`) | catalog.naye.groups[aur-site] |
| 99 | naye · Site aur Checking | User Activity (`full.operations.user-activity`) | catalog.naye.groups[aur-site] |
| 100 | naye · Supplier aur rate | Supplier Item Spend (`quick.suppliers.item-spend`) | catalog.naye.groups[aur-supplier] |
| 101 | naye · Supplier aur rate | Rate Comparison (`full.parties.rate-comparison`) | catalog.naye.groups[aur-supplier] |
| 102 | naye · Supplier aur rate | Rate Intelligence (`market-rates`) | catalog.naye.groups[aur-supplier] |
| 103 | naye · Supplier aur rate | Credit Analysis (`full.parties.credit-analysis`) | catalog.naye.groups[aur-supplier] |
| 104 | naye · Supplier aur rate | Subcontractor Analysis (`full.parties.subcontractor-analysis`) | catalog.naye.groups[aur-supplier] |
| 105 | naye · Supplier aur rate | Labour Contractor Analysis (`full.parties.labour-contractor-analysis`) | catalog.naye.groups[aur-supplier] |
| 106 | naye · Stock | Inventory Transactions Register (`register.inventory-transactions`) | catalog.naye.groups[aur-stock] |
| 107 | naye · Stock | Stock Movement (`inventory.movement`) | catalog.naye.groups[aur-stock] |
| 108 | naye · Stock | Site-wise Distribution (`inventory.by-site`) | catalog.naye.groups[aur-stock] |
| 109 | naye · Stock | Rate History (`inventory.rate-history`) | catalog.naye.groups[aur-stock] |
| 110 | naye · Stock | Consumption Analysis (`inventory.consumption`) | catalog.naye.groups[aur-stock] |
| 111 | naye · Stock | Dead Stock (`inventory.dead-stock`) | catalog.naye.groups[aur-stock] |
| 112 | naye · Stock | Delayed Receipts (`transfer.delayed-receipts`) | catalog.naye.groups[aur-stock] |
| 113 | naye · Kaam ki pragati | Progress Tracking (`full.projects.progress-tracking`) | catalog.naye.groups[aur-kaam] |
| 114 | naye · Kaam ki pragati | Daily Progress (`full.projects.daily-progress`) | catalog.naye.groups[aur-kaam] |
| 115 | group · Books | Loans Register (`register.loans`) | catalog.groups[books] dikhao of loan-interest |
| 116 | group · PC reports | Officer-wise PC (`pc.officer-wise`) | catalog.groups[pc] dikhao of pc.site-wise |
| 117 | group · PC reports | PC Summary (`pc.summary`) | catalog.groups[pc] dikhao of pc.site-wise |
| 118 | group · Subcontract | Subcontract cards (`subcontract.cards`) | catalog.groups[subcontract] dikhao of subcontract.report |
| 119 | group · Subcontract | Labour / Subcontract Summary (`quick.people.labour-subcontract`) | catalog.groups[subcontract] dikhao of subcontract.report |
| 120 | group · Work Programme | Stock Valuation (`inventory.valuation`) | catalog.groups[work-programme] dikhao of real-stock-status |
| 121 | group · Registers | Challan-Bill Mismatch (`full.operations.mismatch-report`) | catalog.groups[registers] dikhao of register.challans |
| 122 | group · Expense Reports | Site-wise Comparison (`expense.by-site`) | catalog.groups[expense-reports] dikhao of expense.summary |
| 123 | group · Expense Reports | Category Breakdown (`expense.by-category`) | catalog.groups[expense-reports] dikhao of expense.summary |
| 124 | group · Expense Reports | Monthly Trend (`expense.monthly-trend`) | catalog.groups[expense-reports] dikhao of expense.summary |
| 125 | group · Expense Reports | Cash vs Accrual Split (`expense.cash-vs-accrual`) | catalog.groups[expense-reports] dikhao of expense.summary |
| 126 | group · Expense Reports | Top Expenses (`expense.top-expenses`) | catalog.groups[expense-reports] dikhao of expense.summary |
| 127 | group · Expense Reports | Party-wise Expense (`expense.by-party`) | catalog.groups[expense-reports] dikhao of expense.summary |
| 128 | group · Expense Reports | Verification Status (`expense.checking-status`) | catalog.groups[expense-reports] dikhao of expense.summary |
| 129 | group · Expense Reports | Daily Report (`expense.daily`) | catalog.groups[expense-reports] dikhao of expense.summary |
| 130 | group · Inventory Reports | Stock Movement (Full Reports) (`full.inventory.movement-summary`) | catalog.groups[inventory-reports] dikhao of inventory.movement |
| 131 | group · Inventory Reports | Consumption Analysis (Full Reports) (`full.inventory.consumption-analysis`) | catalog.groups[inventory-reports] dikhao of inventory.consumption |
| 132 | group · Inventory Reports | Dead Stock (Full Reports) (`full.inventory.dead-stock`) | catalog.groups[inventory-reports] dikhao of inventory.dead-stock |
| 133 | group · FD & BG Reports | FD Ledger (In/Out) (`fdbg.fd-ledger`) | catalog.groups[fd-bg-reports] dikhao of fdbg.fd-summary |
| 134 | group · FD & BG Reports | FD Linked to BG (`fdbg.fd-bg-linked`) | catalog.groups[fd-bg-reports] dikhao of fdbg.fd-summary |
| 135 | group · FD & BG Reports | BG Charges Register (`fdbg.bg-charges`) | catalog.groups[fd-bg-reports] dikhao of fdbg.bg-summary |
| 136 | group · Roznamcha Reports | Transfers Summary (`roznamcha.transfers-summary`) | catalog.groups[roznamcha-reports] dikhao of roznamcha.wallet-balances |
| 137 | group · Roznamcha Reports | Staff Cash Spent (`roznamcha.staff-expenses`) | catalog.groups[roznamcha-reports] dikhao of roznamcha.site-expenses |
| 138 | group · Roznamcha Reports | Pending Unchecked (`roznamcha.pending-expenses`) | catalog.groups[roznamcha-reports] dikhao of roznamcha.site-expenses |
| 139 | group · Full Reports | Payment Summary (`quick.payments.summary`) | catalog.groups[full-reports] dikhao of full.financial.payments-analysis |
| 140 | group · Full Reports | Payments by Bank (`quick.payments.by-bank`) | catalog.groups[full-reports] dikhao of full.financial.payments-analysis |
| 141 | group · Full Reports | Payments by Party Type (`quick.payments.by-party-type`) | catalog.groups[full-reports] dikhao of full.financial.payments-analysis |
| 142 | group · Full Reports | Due vs Paid (`quick.payments.due-vs-paid`) | catalog.groups[full-reports] dikhao of full.financial.payments-analysis |
| 143 | group · Full Reports | Recent Payments (`quick.payments.recent`) | catalog.groups[full-reports] dikhao of full.financial.payments-analysis |
| 144 | group · Full Reports | Payment History (`full.parties.payment-history`) | catalog.groups[full-reports] dikhao of full.financial.payments-analysis |
| 145 | group · Full Reports | Project Overview (`full.projects.overview`) | catalog.groups[full-reports] dikhao of full.projects.site-performance |
| 146 | group · Full Reports | Document Aging (`full.operations.document-aging`) | catalog.groups[full-reports] dikhao of full.operations.approval-workflow |
| 147 | group · Full Reports | Exception Report (`full.operations.exception-report`) | catalog.groups[full-reports] dikhao of full.operations.approval-workflow |
| 148 | group · Salary Reports | Salary Payments Register (`register.salary-payments`) | catalog.groups[salary-reports] dikhao of salary.payment-status |
| 149 | group · Salary Reports | Month-wise CTC (`salary.ctc-month-wise`) | catalog.groups[salary-reports] dikhao of salary.ctc-site-wise |
| 150 | group · Salary Reports | Period-wise CTC (`salary.ctc-period-wise`) | catalog.groups[salary-reports] dikhao of salary.ctc-site-wise |
| 151 | group · Quick Reports | Supplier Unchecked List (`quick.suppliers.unchecked`) | catalog.groups[quick-reports] dikhao of quick.suppliers.due-summary |
| 152 | group · Quick Reports | Supplier Transactions (`quick.suppliers.transactions`) | catalog.groups[quick-reports] dikhao of quick.suppliers.due-summary |
| 153 | group · Quick Reports | Cash Flow Statement (`full.financial.cash-flow`) | catalog.groups[quick-reports] dikhao of quick.company.cashflow |
| 154 | group · Outstanding, alerts & rates | Outstanding Receivables (`outstanding.receivables`) | catalog.groups[outstanding] dikhao of outstanding.payables |
| 155 | group · Outstanding, alerts & rates | KPI Dashboard (`full.operations.kpi-dashboard`) | catalog.groups[outstanding] dikhao of owner-alerts |
| 156 | group · Outstanding, alerts & rates | Audit Trail (Full Reports) (`full.operations.audit-trail`) | catalog.groups[outstanding] dikhao of audit-trail |

## Stories (row order, then each story's cards in order)

1. **Wallet** — placed by app F-7 STORIES[wallet] ids + catalog groups ['roznamcha-reports']: Wallet ledger (`wallet-ledger`), Cash Day Book (`cash-day-book`), Roznamcha Register (`register.roznamcha`), Daily Kharch Register (`register.daily-kharch`), Wallet Balances (`roznamcha.wallet-balances`), Site Cash Spent (`roznamcha.site-expenses`)
2. **Important** — placed by catalog.naye.story: Site Performance (`full.projects.site-performance`), Simple Gross Profit (`quick.company.gross-profit`), Simple Net Profit (`quick.company.net-profit`), Profitability Analysis (`full.financial.profitability`), Loan & Interest (`loan-interest`), Tax Summary (GST + TDS) (`tax-summary`), FD Maturity Calendar (`fdbg.fd-maturity`), Low Stock Alert (`inventory.low-stock`)
3. **P2** — placed by app F-7 STORIES[p2] ids + catalog groups []: P2 Deal Summary (`p2.deal-summary`), P2 Pending (Outstanding) (`p2.pending`), P2 Commission Cost (`p2.commission-cost`), P2 Party Statement (`p2.party-statement`), P2 Receipts Register (`p2.receipts`), P2 Deals Register (`register.p2-deals`)
4. **Labour Contractor** — placed by app F-7 STORIES[labour] ids + catalog groups []: Subcontract Report (`subcontract.report`), Labour Register (`register.labour`)
5. **Salary** — placed by app F-7 STORIES[salary] ids + catalog groups ['salary-reports']: Salary Register (`register.salary`), Staff ledger (`staff-ledger`), Salary TDS — Govt ko dena baaki (`salary-tds-pending`), Site-wise Salary Cost (`salary.site-cost-summary`), Staff Salary Ledger (`salary.staff-ledger-summary`), Payment Status (`salary.payment-status`), Site-wise CTC (`salary.ctc-site-wise`)
6. **Work Programme** — placed by app F-7 STORIES[wp] ids + catalog groups ['wp-reports']: Work Programme (`work-programme`), Next 30/60/90 Day Need vs Stock (`wp.S2-upcoming-need`)
7. **PC** — placed by app F-7 STORIES[pc] ids + catalog groups []: PC Register (`pc.register`), Site-wise PC (`pc.site-wise`)
8. **Government** — placed by app F-7 STORIES[govt] ids + catalog groups ['fd-bg-reports']: TDS Register (`tds-register`), Tax Summary (GST + TDS) (`tax-summary`), FD & BG Register (`register.fd-bg`), FD Summary (`fdbg.fd-summary`), FD Maturity Calendar (`fdbg.fd-maturity`), BG Summary (`fdbg.bg-summary`)
9. **Stock** — placed by app F-7 STORIES[stock] ids + catalog groups ['inventory-reports', 'site-transfer-reports']: Real Stock Status (`real-stock-status`), Stock Ledger (`stock-ledger`), Inventory Transactions Register (`register.inventory-transactions`), Rate Intelligence (`market-rates`), Site Transfer Register (`register.site-transfers`), Stock Movement (`inventory.movement`), Low Stock Alert (`inventory.low-stock`), Site-wise Distribution (`inventory.by-site`), Rate History (`inventory.rate-history`), Consumption Analysis (`inventory.consumption`), Dead Stock (`inventory.dead-stock`), In Transit (`transfer.in-transit`), Delayed Receipts (`transfer.delayed-receipts`)
10. **Expenses** — placed by app F-7 STORIES[expenses] ids + catalog groups ['expense-reports']: Other Expenses (Total Expense) (`register.other-expenses`), Category Kharch Report (`category-kharch`), Aggregate All Expense (`company-insights.expenses`), Site Cost (`site-cost`), Total Expense Summary (`expense.summary`)
11. **Ledgers** — placed by app F-7 STORIES[ledgers] ids + catalog groups []: Individual ledger (har type) (`ledger`), Total Party Dues (`total-party-dues`), Dues & Advance Book (`dues-advance-book`), Lender Statements (monthly) (`lender-statements`), Loans Register (`register.loans`), Loan Aggregate Report (`company-insights.loans`), Concurrent Supplier Report (`company-insights.suppliers`), Concurrent Party (Except Suppliers) (`company-insights.parties`), Concurrent Site Report (`company-insights.site-suppliers`), Concurrent Party Report (Site-wise) (`company-insights.site-parties`)
12. **History** — placed by app F-7 STORIES[history] ids + catalog groups []: Owner Alerts (`owner-alerts`), Audit Trail (`audit-trail`)
13. **Quick & Full** — placed by app F-7 STORIES[quick] ids + catalog groups ['quick-reports', 'full-reports']: Bills Analysis (`full.financial.bills-analysis`), Payments Analysis (`full.financial.payments-analysis`), Govt Receipts Analysis (`full.financial.receipts-analysis`), Profitability Analysis (`full.financial.profitability`), Bank Reconciliation (`full.financial.bank-reconciliation`), Site Performance (`full.projects.site-performance`), Cost Analysis (`full.projects.cost-analysis`), Progress Tracking (`full.projects.progress-tracking`), Material vs Budget (`full.projects.material-consumption-vs-budget`), Daily Progress (`full.projects.daily-progress`), Supplier Analysis (`full.parties.supplier-analysis`), Subcontractor Analysis (`full.parties.subcontractor-analysis`), Labour Contractor Analysis (`full.parties.labour-contractor-analysis`), Credit Analysis (`full.parties.credit-analysis`), Rate Comparison (`full.parties.rate-comparison`), Checking Status (`full.operations.checking-status`), Approval Workflow (`full.operations.approval-workflow`), User Activity (`full.operations.user-activity`), Supplier Due Summary (`quick.suppliers.due-summary`), Supplier Item Spend (`quick.suppliers.item-spend`), Supplier Rate Compare (`quick.suppliers.rate-compare`), Site Money Snapshot (`quick.sites.money-snapshot`), Site Cost Split (`quick.sites.cost-split`), Site Material Summary (`quick.sites.material-summary`), Site Due Snapshot (`quick.sites.due-snapshot`), Site Unchecked Control (`quick.sites.unchecked-control`), Party Summary (`quick.people.party-summary`), Party Transactions (`quick.people.transactions`), Staff Salary & Advance (`quick.people.staff-advance`), Company Money Summary (`quick.company.money-summary`), Simple Gross Profit (`quick.company.gross-profit`), Simple Net Profit (`quick.company.net-profit`), Where Money Went (`quick.company.where-money-went`), Cashflow Simple (`quick.company.cashflow`), Detailed Company Analysis (`quick.company.detailed-analysis`)

Story ids in src/content.ts not drawn (the website decides): Labour Contractor: `subcontract.cards` (दिखाओ view of `subcontract.report`, in this story); Salary: `register.salary-payments` (दिखाओ view of `salary.payment-status`, in this story); PC: `pc.officer-wise` (दिखाओ view of `pc.site-wise`, in this story), `pc.summary` (दिखाओ view of `pc.site-wise`, in this story); Stock: `insights.material-rates` (not in this catalogue), `insights.low-stock` (not in this catalogue), `insights.stock-table` (not in this catalogue); Employees: `employee-tracking` (not in this catalogue), `employee-tracking.team` (not in this catalogue), `employee-tracking.weekly` (not in this catalogue), `employee-tracking.me` (not in this catalogue), `employee-tracking.score` (not in this catalogue); History: `global-history` (not in this catalogue); Quick & Full: `reports-hub` (not in this catalogue)
