# धर्म — App Guide Book 5.6.0

"धर्म" ek company app hai: construction company ka Owner aur uske chune hue log phone par wahi dekhein aur wahi karein jo SitePe website par karte hain — har report, har book, har master, aur phase-dar-phase har entry. Phone kabhi paisa khud nahi ginta: har number aur har save website ka apna hai.

## 20 parameters (target 95)
| # | Parameter | Aaj | Saboot |
|---|---|---|---|
| 1 | Screen coverage | 100 | 148 / 148 screens placed |
| 2 | Report coverage | 100 | 83 pages built, 0 website reports pending; 222 pipeline reports behind them, each with its Report check |
| 3 | Filter parity | 95 | every pipeline filter mapped 1:1 to its website label; website-API cross-check run; 3 gaps closed (Real Stock Items, Ledger Newest first, Real Stock exact item: never a same-name item) |
| 4 | Number parity | 100 | 72 OK, 0 failed; 10 had no test data |
| 5 | Drill depth | 95 | every level opens via `open` links |
| 6 | Masters coverage | 95 | 17 masters, tested end-to-end |
| 7 | Rights parity | 95 | `can` from the website's route rights; server refuses too |
| 8 | Refusal words | 95 | website's own lines passed through |
| 9 | Company / site separation | 95 | inner call as the person; earlier sweeps 0 leaks |
| 10 | Retry safety | 95 | save key tested (masters + 13 forms) |
| 11 | Conflict safety | 95 | stamp tested (409) |
| 12 | History 'App se' | 95 | via app tested |
| 13 | Checking flow | 95 | 13 forms → Unchecked; maker cannot check |
| 14 | Emergency Lock / Unlink | 95 | 451 (blank) on every call while locked; 401 after Unlink |
| 15 | Session & PIN | 95 | 8 h, PIN, Darshan |
| 16 | Speed | 80 | report answers on the server: median 0.05 s, slowest 0.51 s; slow-4G phone first open not measured yet (app not built) |
| 17 | Privacy | 95 | no PIN / code / real data; account ••••last4 |
| 18 | Clarity | 100 | 100 / 100 pages with website phone + laptop screenshots and an app-look picture |
| 19 | Testability | 95 | a checklist on every page |
| 20 | Store readiness | 20 | Play Store pack comes in the last build phase |

## Pages
- [Company Report (Current Status)](pages/001-current-status.md) — App Phase 0 · Gold (reports & books) · OK
- [Company Insights](pages/002-company-insights.md) — App Phase 0 · Gold (reports & books) · OK
- [Profit (Gross aur Net)](pages/003-company-insights.drill.profit_net.md) — App Phase 0 · Gold (reports & books) · Test company me data nahi (nothing_to_compare)
- [Total Party Dues](pages/004-total-party-dues.md) — App Phase 0 · Gold (reports & books) · OK
- [Concurrent Supplier Report](pages/005-company-insights.suppliers.md) — App Phase 0 · Gold (reports & books) · OK
- [Concurrent Party (Except Suppliers)](pages/006-company-insights.parties.md) — App Phase 0 · Gold (reports & books) · OK
- [Concurrent Site Report](pages/007-company-insights.site-suppliers.md) — App Phase 0 · Gold (reports & books) · OK
- [Concurrent Party Report (Site-wise)](pages/008-company-insights.site-parties.md) — App Phase 0 · Gold (reports & books) · OK
- [Loan Aggregate Report](pages/009-company-insights.loans.md) — App Phase 0 · Gold (reports & books) · Test company me data nahi (nothing_to_compare)
- [Aggregate All Expense](pages/010-company-insights.expenses.md) — App Phase 0 · Gold (reports & books) · Test company me data nahi (nothing_to_compare)
- [Bills Register](pages/011-register.bills.md) — App Phase 0 · Gold (reports & books) · OK
- [Payments Register](pages/012-register.payments.md) — App Phase 0 · Gold (reports & books) · OK
- [Govt Receipts (RA) Register](pages/013-register.govt-receipts.md) — App Phase 0 · Gold (reports & books) · OK
- [Daily Kharch Register](pages/014-register.daily-kharch.md) — App Phase 0 · Gold (reports & books) · Test company me data nahi (nothing_to_compare)
- [Other Income Register](pages/015-register.other-income.md) — App Phase 0 · Gold (reports & books) · OK
- [Supplier Challan Register](pages/016-register.challans.md) — App Phase 0 · Gold (reports & books) · OK
- [Site Transfer Register](pages/017-register.site-transfers.md) — App Phase 0 · Gold (reports & books) · OK
- [Salary Register](pages/018-register.salary.md) — App Phase 0 · Gold (reports & books) · OK
- [Labour Register](pages/019-register.labour.md) — App Phase 0 · Gold (reports & books) · OK
- [Kiraya Register](pages/020-register.kiraya.md) — App Phase 0 · Gold (reports & books) · OK
- [Trip Register](pages/021-register.trip.md) — App Phase 0 · Gold (reports & books) · OK
- [Fee Register](pages/022-register.fee.md) — App Phase 0 · Gold (reports & books) · OK
- [TDS Register](pages/023-tds-register.md) — App Phase 0 · Gold (reports & books) · OK
- [PC Register](pages/024-pc.register.md) — App Phase 0 · Gold (reports & books) · Test company me data nahi (nothing_to_compare)
- [P2 Receipts Register](pages/025-p2.receipts.md) — App Phase 0 · Gold (reports & books) · OK
- [Real Stock Status](pages/026-real-stock-status.md) — App Phase 0 · Gold (reports & books) · OK
- [Stock Ledger](pages/027-stock-ledger.md) — App Phase 0 · Gold (reports & books) · OK
- [Site Cost](pages/028-site-cost.md) — App Phase 0 · Gold (reports & books) · OK
- [Work Programme](pages/029-work-programme.md) — App Phase 0 · Gold (reports & books) · OK
- [Dues & Advance Book](pages/030-dues-advance-book.md) — App Phase 0 · Gold (reports & books) · OK
- [Bank Book](pages/031-bank-book.md) — App Phase 0 · Gold (reports & books) · OK
- [Cash Day Book](pages/032-cash-day-book.md) — App Phase 0 · Gold (reports & books) · OK
- [Individual Ledger](pages/033-ledger.md) — App Phase 0 · Gold (reports & books) · OK
- [Universal Report](pages/034-universal-report.md) — App Phase 0 · Gold (reports & books) · OK
- [Checking](pages/035-checking-flow.md) — App Phase 0 · Gold (reports & books) · —
- [Loan & Interest](pages/036-loan-interest.md) — App Phase 0 · Gold (reports & books) · OK
- [Audit (CA)](pages/037-audit-book.md) — App Phase 0 · Gold (reports & books) · OK
- [Lender Statements (monthly)](pages/038-lender-statements.md) — App Phase 0 · Gold (reports & books) · Test company me data nahi (nothing_to_compare)
- [P2 Deal Summary](pages/039-p2.deal-summary.md) — App Phase 0 · Gold (reports & books) · OK
- [P2 Pending (Outstanding)](pages/040-p2.pending.md) — App Phase 0 · Gold (reports & books) · OK
- [P2 Commission Cost](pages/041-p2.commission-cost.md) — App Phase 0 · Gold (reports & books) · OK
- [P2 Party Statement](pages/042-p2.party-statement.md) — App Phase 0 · Gold (reports & books) · Test company me data nahi (nothing_to_compare)
- [Site-wise PC](pages/043-pc.site-wise.md) — App Phase 0 · Gold (reports & books) · Test company me data nahi (nothing_to_compare)
- [Officer-wise PC](pages/044-pc.officer-wise.md) — App Phase 0 · Gold (reports & books) · Test company me data nahi (nothing_to_compare)
- [PC Summary](pages/045-pc.summary.md) — App Phase 0 · Gold (reports & books) · Test company me data nahi (nothing_to_compare)
- [Subcontract Report](pages/046-subcontract.report.md) — App Phase 0 · Gold (reports & books) · OK
- [Subcontract cards](pages/047-subcontract.cards.md) — App Phase 0 · Gold (reports & books) · OK
- [Salary TDS — Govt ko dena baaki](pages/048-salary-tds-pending.md) — App Phase 0 · Gold (reports & books) · OK
- [Tax Summary (GST + TDS)](pages/049-tax-summary.md) — App Phase 0 · Gold (reports & books) · OK
- [Employee Tracking · Roz ki report](pages/050-employee-tracking.md) — App Phase 0 · Gold (reports & books) · OK
- [Employee Tracking · Sab employees](pages/051-employee-tracking.team.md) — App Phase 0 · Gold (reports & books) · OK
- [Employee Tracking · Monday report](pages/052-employee-tracking.weekly.md) — App Phase 0 · Gold (reports & books) · OK
- [Employee Tracking · Mera samay](pages/053-employee-tracking.me.md) — App Phase 0 · Gold (reports & books) · OK
- [Employee Tracking · Mahine ka score](pages/054-employee-tracking.score.md) — App Phase 0 · Gold (reports & books) · OK
- [Global history](pages/055-global-history.md) — App Phase 0 · Gold (reports & books) · OK
- [Outstanding Payables](pages/056-outstanding.payables.md) — App Phase 0 · Gold (reports & books) · OK
- [Outstanding Receivables](pages/057-outstanding.receivables.md) — App Phase 0 · Gold (reports & books) · OK
- [Category Kharch Report](pages/058-category-kharch.md) — App Phase 0 · Gold (reports & books) · OK
- [Owner Alerts](pages/059-owner-alerts.md) — App Phase 0 · Gold (reports & books) · OK
- [Audit Trail](pages/060-audit-trail.md) — App Phase 0 · Gold (reports & books) · OK
- [Rate Intelligence](pages/061-market-rates.md) — App Phase 0 · Gold (reports & books) · OK
- [Wallet ledger](pages/062-wallet-ledger.md) — App Phase 0 · Gold (reports & books) · OK
- [Staff ledger](pages/063-staff-ledger.md) — App Phase 0 · Gold (reports & books) · OK
- [Material Rates](pages/064-insights.material-rates.md) — App Phase 0 · Gold (reports & books) · OK
- [Low Stock Alert](pages/065-insights.low-stock.md) — App Phase 0 · Gold (reports & books) · OK
- [Stock Table](pages/066-insights.stock-table.md) — App Phase 0 · Gold (reports & books) · OK
- [Reports Hub](pages/067-reports-hub.md) — App Phase 0 · Gold (reports & books) · OK
- [Other Expenses (Total Expense)](pages/068-register.other-expenses.md) — App Phase 0 · Gold (reports & books) · OK
- [Roznamcha Register](pages/069-register.roznamcha.md) — App Phase 0 · Gold (reports & books) · OK
- [Salary Payments Register](pages/070-register.salary-payments.md) — App Phase 0 · Gold (reports & books) · OK
- [P2 Deals Register](pages/071-register.p2-deals.md) — App Phase 0 · Gold (reports & books) · OK
- [Loans Register](pages/072-register.loans.md) — App Phase 0 · Gold (reports & books) · OK
- [FD & BG Register](pages/073-register.fd-bg.md) — App Phase 0 · Gold (reports & books) · OK
- [Inventory Transactions Register](pages/074-register.inventory-transactions.md) — App Phase 0 · Gold (reports & books) · OK
- [Expense Reports (9)](pages/075-family-expense.md) — App Phase 0 · Gold (reports & books) · OK
- [Inventory Reports (10)](pages/076-family-inventory.md) — App Phase 0 · Gold (reports & books) · OK
- [Site to Site Reports (10)](pages/077-family-transfer.md) — App Phase 0 · Gold (reports & books) · OK
- [FD & BG Reports (6)](pages/078-family-fdbg.md) — App Phase 0 · Gold (reports & books) · OK
- [Roznamcha Reports (5)](pages/079-family-roznamcha.md) — App Phase 0 · Gold (reports & books) · OK
- [Full Reports (59)](pages/080-family-full.md) — App Phase 0 · Gold (reports & books) · OK
- [Salary Reports (10)](pages/081-family-salary.md) — App Phase 0 · Gold (reports & books) · OK
- [Quick Reports (26)](pages/082-family-quick.md) — App Phase 0 · Gold (reports & books) · OK
- [WP Reports (13)](pages/083-family-wp.md) — App Phase 0 · Gold (reports & books) · OK
- [Units](pages/084-master-unit.md) — App Phase 1 · Masters · Tested (check_g5_masters.py)
- [Item Categories](pages/085-master-item-category.md) — App Phase 1 · Masters · Tested (check_g5_masters.py)
- [Services](pages/086-master-service.md) — App Phase 1 · Masters · Tested (check_g5_masters.py)
- [Items](pages/087-master-item.md) — App Phase 1 · Masters · Tested (check_g5_masters.py)
- [Parties](pages/088-master-party.md) — App Phase 1 · Masters · Tested (check_g5_masters.py)
- [Kharch Categories](pages/089-master-kharch-category.md) — App Phase 1 · Masters · Tested (check_g5_masters.py)
- [Vehicles](pages/090-master-vehicle.md) — App Phase 1 · Masters · Tested (check_g5_masters.py)
- [Labour Categories](pages/091-master-labour-category.md) — App Phase 1 · Masters · Tested (check_g5_masters.py)
- [Equipment](pages/092-master-equipment.md) — App Phase 1 · Masters · Tested (check_g5_masters.py)
- [HSN Codes](pages/093-master-hsn-code.md) — App Phase 1 · Masters · Tested (check_g5_masters.py)
- [BG Purposes](pages/094-master-bg-purpose.md) — App Phase 1 · Masters · Tested (check_g5_masters.py)
- [Site Works](pages/095-master-site-work.md) — App Phase 1 · Masters · Tested (check_g5_masters.py)
- [Client Companies](pages/096-master-client-company.md) — App Phase 1 · Masters · Tested (check_g5_masters.py)
- [Projects](pages/097-master-project.md) — App Phase 1 · Masters · Tested (check_g5_masters.py)
- [Sites](pages/098-master-site.md) — App Phase 1 · Masters · Tested (check_g5_masters.py)
- [Bank Master (company accounts)](pages/099-master-bank-account.md) — App Phase 1 · Masters · Tested (check_g5_masters.py)
- [Site ↔ Party links](pages/100-master-site-party.md) — App Phase 1 · Masters · Tested (check_g5_masters.py)

## Phase missions
### Phase 0 — Gold — har report aur har book
- Mission: Owner phone par poori company ka sach dekhe: Home ki 35 lines, har book aur har report, website ke poore filters ke saath.
- Intention: Subah ek nazar me fayda / ghata, dues, bank, cash, stock; kisi bhi number par tap karke entry tak pahunchna.
- Results: 35 Home lines + 'Aur reports' khulti hain, rights ke hisaab se.; Har filter website jaisa (parity table 100%).; Har report ka 'Report check' OK; har drill level khulta hai.; PDF / Excel jahan website deti hai.
### Phase 1 — Masters — dekhna, khojna, jodna, badalna, delete
- Mission: Form bharne se pehle ki saari lists (Unit → Item Category → Item → Party, Sites, Bank…) phone se bhi sambhali ja sakein.
- Intention: Site par khade-khade naya item / party jodna, galti theek karna, aur dekhna ki kaunsa master kahan laga hai.
- Results: Har master: list + search + add + change + band/chalu + delete (sirf jahan website deti hai).; Website ki line ke saath refusal (In use, right nahi).; Kisi ne beech me badla to 'Kisi ne badal diya — dobara kholiye'.; History me 'App se'. Lock / Unlink par turant band.
### Phase 2 — Challan aur Bill (har Individual sub-type) + stock
- Mission: Supplier ka maal (Challan → Bill) aur Trip / Kiraya / Fee ke bill phone se poore sambhalein, stock ke saath.
- Intention: Site par maal aate hi challan, photo, aur baad me bill; galti ho to edit / cancel website ke niyam se.
- Results: Challan, Bill (challan se / direct jahan on), instalment, retention, TDS, GST.; Trip, Kiraya, Fee registers, vehicle fuel.; Stock: GRN, consumption, return, transfer, adjustment, stock count.; Site Transfers, Market Rates.
### Phase 3 — Payment (sirf account se)
- Mission: Bank / UPI / cheque se har party payment, advance, refund aur TDS phone se — Bank Master ke account se.
- Intention: Bill ke saamne payment, advance aur wapas aaya paisa sahi jagah jaye; website jaisa hisaab.
- Results: Payments (bill ke saamne, advance, refund, TDS).; Other Income, Loans (drawdown, repayment, rate), Opening Balances.
### Phase 4 — Wallet (cash)
- Mission: Site ka cash (Roznamcha wallet) aur Daily Kharch phone se.
- Intention: Har rupaye ka hisaab, limit aur review ke saath.
- Results: Wallets: setup, limit, access, transfer, ledger.; Daily Kharch + expense review + other expenses.; Wallet se cash payment.
### Phase 5 — P2
- Mission: P2 deals aur unki receipts / collections phone se.
- Intention: Deal se collection tak har kadam, cancel aur sudhar ke saath.
- Results: P2 dashboard, deal, receipts, collections, cancel, correct-and-send-again.
### Phase 6 — Government
- Mission: Govt Demand, RA receipts, Tax Office, PC, FD / BG phone se.
- Intention: Sarkari paisa aur zamanat ka poora hisaab, website ki chetavniyon ke saath.
- Results: Govt Demand, Govt Receipts (SD tick, GST prefill).; Tax Office, PC + officers.; FD, BG: minimum % chetavni, close / release.
### Phase 7 — Contract (Labour contractor = Subcontractor)
- Mission: Labour Register, contracts aur Work Programme phone se.
- Intention: Thekedar ka kaam, uske bill aur site ka work programme ek jagah.
- Results: Labour Register, contracts + monthly dues, subcontract bills.; Work Programme: overview, matrix, stages, BOQ, material, approvals, templates.
### Phase 8 — Salary
- Mission: Staff, payroll, slips, haazri, bank file aur WhatsApp slips phone se.
- Intention: Mahine ki salary bina galti ke, Checking aur history ke saath.
- Results: Staff, Designations, Payroll Run, slips (edit, cancel, Make again, PDF).; Auto slips + Missing banner, Haazri, Bank file, Slips bhejiye.; Salary payments, Staff ledger, Salary reports, Staff advances, Salary TDS deposit.

## Phone ki reports (5.2, 5.5)
- Pehli 50 + Naye 25 + Aur kaam 30 = 105; Naye reports khaana, Important = app ki 2nd story; 5.5 ke 30 usi `naye.groups` me `box: "Aur kaam ki reports"` ke saath. Suchi: `REPORTS-50.md`. 5.6: kai site, Pinned, reverse `original`.
- Important: Site Performance, Simple Gross Profit, Simple Net Profit, Profitability Analysis, Loan & Interest, Tax Summary (GST + TDS), FD Maturity Calendar, Low Stock Alert
- Paisa / Profit: Govt Receipts Analysis, Detailed Company Analysis, Bank Reconciliation
- Site: Cost Analysis, Material vs Budget, Site Cost Split, Next 30/60/90 Day Need vs Stock
- Loan, FD/BG, Tax: Lender Statements (monthly), FD Summary, BG Summary, Salary TDS — Govt ko dena baaki
- Party / Supplier: Party Summary, Supplier Analysis, Supplier Rate Compare
- Stock: In Transit
- Salary: Payment Status, Site-wise Salary Cost
- Party aur paisa: Party Transactions, Roznamcha Register, Category Kharch Report, Other Expenses (Total Expense), P2 Deals Register, FD & BG Register
- Staff aur salary: Staff Salary Ledger, Staff Salary & Advance, Site-wise CTC, Site-wise PC
- Site aur Checking: Site Unchecked Control, Site Material Summary, Checking Status, Audit Trail, User Activity
- Supplier aur rate: Supplier Item Spend, Rate Comparison, Rate Intelligence, Credit Analysis, Subcontractor Analysis, Labour Contractor Analysis
- Stock: Inventory Transactions Register, Stock Movement, Site-wise Distribution, Rate History, Consumption Analysis, Dead Stock, Delayed Receipts
- Kaam ki pragati: Progress Tracking, Daily Progress

## Tareekh, Wallet naam, Checking tag (5.3)
- Create: entry-din box par `days` (aaj + pichhle 3 din; Owner / Super Admin koi bhi din), chips Aaj, Kal, Parson, 3 din pehle.
- Wallet ledger: `name` column par `above: narration` = ek khaane me naam upar, narration neeche.
- Checking card: `late` = {days, text, written_at} ("2 din baad likhi"). Poora: `16-CHANGES-5.3.md`.

## Background kaam, Excel / PDF, saaf jawab (5.4)
- `POST /jobs/check`, `POST /jobs/files/{report}/{fmt}`, `GET /jobs/{id}`, `GET /jobs/{id}/file` (har 3 second haal).
- Naye 25 + har दिखाओ roop: `files`. Report `either` = do me se ek pick pehle. Catalog `empty` = koi report nahi, kyun.
- Company Insights ke 3 card ab apni report se milte hain. Account: `/sign-out`, `/account/close` (staff: Owner manzoori; Owner: 30 din), `/version` me `company`.
- Poora: `17-CHANGES-5.4.md`.

## Sample answers (5.4.2, 5.5)
- Naye 25 reports ka ek-ek asli jawab: `samples/naye/<report>.json`; Aur kaam 30: `samples/aur/<report>.json` (pages wali table `limit=3`, `page` sahi; saare tiles aur har table ka poora Total).

## Website only
- Users aur Rights (/settings/users, /admin/access-control)
- Company reset, Backups, Storage, Seed center, CI pipeline
- Android app settings, Security, Client portal settings
- CEO area, Budget (/budget), Drive (/drive), CA portal links

Company sign-up aur staff sign-up app me website jaise hi (/signup/company, /signup/employee): company ka naam, owner ka naam, phone, 4 chune hue ank, PIN — company code turant. Koi CEO approval, in-app payment ya SMS nahi. Yeh Play Store pack ke saath aakhri build phase me.
