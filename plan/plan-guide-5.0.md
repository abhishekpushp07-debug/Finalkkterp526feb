# "धर्म" Play Store App — Guide Book 5.0 aur Phone Pipeline
(Kept as it was approved. The new plan in `plan.md` adds to it; nothing here is replaced.)

The guide book is the complete, illustrated plan for the "धर्म" Android app. Phase by phase, the app becomes as powerful as the SitePe website: every report, book, master and module, with its place on the website, screenshots, definitions, examples, filters and rules.
A separate app agent builds the app only from this book. This project writes the book and builds the phone server pipeline behind it. The website stays frozen.

## Who it's for
- **Owner:** reads each phase's pages, then accepts or pushes back. A phase starts only after the owner accepts the previous one.
- **App agent:** builds only what the book says. Anything not in the book is not built.
- **Testing team:** passes or fails each phase with that phase's checklist. An error they find in the website is the only website change allowed.
- **App users:** company owners and the staff they allow, plus new companies and staff signing up from the Play Store (Phase 3).

## Core features and experience

### A. The same 8 parts on every page of the book
Every report, book, master and screen gets one page with these parts, in this order:
1. **Kahan hai:** its place on the website, as menu path and address, e.g. Settings → Parties, `/settings/parties`.
2. **Mission:** why a construction company needs it, in 2–3 lines.
3. **Intention:** what the user must be able to do and feel.
4. **Screenshots:** the website on phone and laptop: list, form, filters open, detail. Test company data only; account numbers show only their last 4 digits.
5. **Definitions:** every field, button, status and word, each in 1–2 lines, using the website's exact words.
6. **Example:** one worked test-company case with rupee figures, written from start to end.
7. **Rules:**
   - who can (the right's name)
   - what is refused, with the exact refusal text
   - Checking, Global History ("App se"), and Emergency Lock
   - links to other pages
8. **Checklist:** pass / fail lines for the testing team.

### B. Front pages (before Phase 0)
- **Start here:** the app's mission, how to read the book, and the phase gate rule (next phase only after acceptance).
- **Inventory:** every website screen and report in one table, each marked with its app phase or "website only". Nothing is left unlisted.
- **Shabdkosh (word list):** Party, Individual type, Site, Checking, Flag, Reject, Jaanch, Milaan, Darshan, Draft, Save key, "App se", In use, Lock / Open, and every other recurring word.
- **Rights chapter:** how each website right maps to what the app shows. No right means no button, and the server refuses anyway.
- **Universal Filter chapter:** each filter type defined once, with its choices, default, an example, and how it combines with others:
  - date range and presets
  - site, project, party, Individual type, item, category, bank, wallet, staff
  - status, Checking status, entry type
  - search, sort, page
- **What stays as today:** the 13 Create forms, photos, Checking, PIN, the 8-hour session, Link code, Lock / Open, Light / Dark look, and pipeline `owner-app/v1` (only grows).

### C. Book contents, phase by phase (what goes in, and where it is on the website)

**App Phase 0 — Gold: every report and every book (read, with the website's full filters)**
- **Home ke 35 lines** (owner's order), one page each:
  - **Company Report aur Current Insights:**
    1. Company Report (Current Status)
    2. Company Insights
    3. Profit (Gross aur Net)
    4. Total Party Dues
    5. Concurrent Supplier Report
    6. Concurrent Party (Except Suppliers)
    7. Concurrent Site Report
    8. Concurrent Party Report (Site-wise)
    9. Loan Aggregate Report
    10. Aggregate All Expense
  - **Saare Register:**
    11. Bills Register
    12. Payments Register
    13. Govt Receipts (RA) Register
    14. Daily Kharch Register
    15. Other Income Register
    16. Supplier Challan Register
    17. Site Transfer Register
    18. Salary Register
    19. Labour Register
    20. Kiraya Register
    21. Trip Register
    22. Fee Register
    23. TDS Register
    24. PC Register
    25. P2 Receipts Register
  - **Stock aur kaam:**
    26. Real Stock Status
    27. Stock Ledger
    28. Site Cost
    29. Work Programme
  - **Books aur hisaab:**
    30. Dues & Advance Book
    31. Bank Book
    32. Cash Day Book
    33. Individual Ledger
    34. Universal Report
    35. Checking
- **All Books:**
  - Universal Report: its five books, each chapter and page, PDF / Excel share (`/universal-report`)
  - Dues & Advance Book (`/dues-advance-book`), Bank Book (`/reports/bank-book`), Cash Day Book (`/reports/cash-day-book`), Individual Ledger (`/ledgers`)
  - Stock Ledger (`/inventory/ledger`), Wallet ledger (`/roznamcha/ledger`), Staff ledger (`/salary/ledger`), Audit (CA) Book (`/audit-book`)
- **Every other report ("Aur reports"):**
  - Outstanding Payables / Receivables (`/outstanding/...`)
  - Expense, Inventory, Detailed and Site-transfer reports (`/reports/...`)
  - Category Kharch (`/category-kharch-report`)
  - Material rates, Low stock and Stock table (`/insights/...`)
  - Loan interest (`/reports/loan-interest`) and Lender statements (`/loans/statements`)
  - P2 reports (`/reports/p2`), FD / BG reports (`/reports/fd-bg`), PC reports (`/pc/reports`)
  - Salary reports S01–CTC03 (`/salary/reports`)
  - Subcontract report (`/labour-register/subcontract-report`)
  - Work Programme reports (`/work-programme/reports`)
  - Employee tracking (`/employee-tracking`), Global History (`/admin/audit-logs`, read only), Owner alerts (`/owner-alerts`)
- **Per report:**
  - a filter parity table: website filter next to app filter, with the same name, choices, default and result
  - its drill levels
  - its "Report check" against the website
- **Rule:** any filter missing on the phone pipeline is added before this phase is done. The app adds no filter the website does not have.

**App Phase 1 — Masters (see, search, add, change, delete)**
- **Masters ka kram:** Units → Item Categories → Items → Parties. Each step is locked until the one before it exists.
- **Data Masters (`/settings/masters`), one page per tab:**
  - Units, Item Categories, Services (with service rate list), Kharch Categories
  - Vehicles, Labour categories, Equipment, HSN Codes, BG Purposes, Site Works
  - Client Companies (Owner only)
- **Items (`/settings/items`):** category, kind, units, HSN.
- **Parties (`/settings/parties`):** Individual types and their models, party categories, PAN / GST, party bank accounts, site links.
- **Projects and Sites (`/settings/projects`, `/settings/sites`, `/settings/inactive-sites`):** site–party links and rate contracts.
- **Bank Master (`/settings/banks`):** company bank accounts.
- **"Naya jodo":** the quick-add inside every picker (item, unit, party). A master added there lands in the same one list.
- **Master Map:** one picture, plus one line per link:
  - Unit → Item Category → Item → Party
  - Site ↔ Party
  - Party ↔ Bank accounts
  - Staff → Party
  - Bank Master → payments
  - Kharch Category → Daily Kharch
  - Vehicles / Equipment / Services → Trip and Kiraya
  - Labour category → Labour
  - HSN → Item and GST
  - BG Purpose → BG
  - Site Work → Work Programme
  - Client Company → billpe.com
- **"Masters kahan bante hain" table:** every screen and every "Naya jodo" where a master is born or changed.
- **Per master:**
  - one screenshot, plus 2–3 lines each on need, intention and how it works
  - connectors: which forms and reports pick it
  - links: which masters it needs, and which need it
  - "In use" and why delete is refused
  - retired category–unit links, and the master's own history
- **On the map now, built in their own phase:**
  - Market Rates (Phase 2)
  - Opening Balances (Phase 3)
  - Wallets (Phase 4)
  - P2 partners (Phase 5)
  - PC officers (Phase 6)
  - Contracts (Phase 7)
  - Salary Staff and Designations (Phase 8)
- **Phone rules:**
  - same rights, checks, refusal texts and company / site separation as the website
  - history "App se" with the phone's name
  - a change is refused if someone else changed that master after it was opened ("Kisi ne badal diya — dobara kholiye")
  - no offline master saving
  - Emergency Lock and Unlink stop everything at once

**App Phase 2 — Challan and Bill (suppliers and every Individual sub-type), with their stock**
- **Supplier Challan (`/challans`):** new, detail, edit, cancel, photos, vehicle and challan numbers.
- **Bills (`/bills`):**
  - from challans, and direct bill (only where it is switched on)
  - instalment bills, retention, TDS and GST on a bill
  - edit, cancel and reversal
- **Every Individual sub-type and its own register:** Trip (`/trip-register`), Kiraya (`/kiraya-register`), Fee (`/fee-register`), plus vehicle fuel (`/inventory/vehicle-fuel`).
- **Stock from challans (`/inventory`):** stock, GRN, consumption and return, stock transfer, adjustment, stock count, stock entry edit.
- **Site Transfers (`/site-transfers`)** and **Market Rates (`/market-rates`).**
- **The 13 Create forms of these types** gain edit and cancel here, through the website's own saves.

**App Phase 3 — Payment (account only)**
- **Payments (`/payments`):** party payment, against bills, advance, refund, TDS on payment, edit and cancel. Only bank / UPI / cheque, from Bank Master accounts.
- **Other Income (`/other-income`)** into an account.
- **Loans (`/loans`):** drawdown, repayment, rate change, lender statements.
- **Bank-side tax and TDS deposits** that are not salary or Government.
- **Opening Balances (`/settings/opening-balances`).**

**App Phase 4 — Wallet**
- **Wallets (`/roznamcha/wallets`):** setup, limits, access, factory cash, disable.
- **Wallet transfer (`/roznamcha/transfer`)** and **wallet ledger.**
- **Daily Kharch (`/expenses`):** with expense review (`/roznamcha/expenses`) and other expenses (`/other-expenses`).
- **Cash payments from a wallet.**

**App Phase 5 — P2**
- **P2 dashboard and deals (`/p2`):** new deal, deal detail.
- **P2 receipts and collections.**
- **Cancel, and correct-and-send-again.**

**App Phase 6 — Government**
- **Govt Demand (`/govt-demand`).**
- **Govt Receipts / RA (`/receipts`):** Security Deposit tick and GST prefill.
- **Tax Office (`/tax-office`).**
- **PC for govt officers (`/pc`, `/pc/officers`).**
- **FD (`/fd`) and BG (`/bg`):** minimum % warning, close / release.

**App Phase 7 — Contract (Labour contractor = Subcontractor = Contract)**
- **Labour Register (`/labour-register`).**
- **Contracts and their monthly dues,** and subcontract bills.
- **Work Programme (`/work-programme`):** overview, matrix, stages, BOQ, material planning, approvals, templates.

**App Phase 8 — Salary**
- **Staff (`/salary/staff`)** and **Designations (`/settings/designations`).**
- **Payroll Run** and **Slips:** edit, cancel, Make again, PDF.
- **Auto slips** and the "Missing slips" banner.
- **Haazri, Bank file, Slips bhejiye.**
- **Salary payments, Staff ledger, Salary reports, Staff advances (`/advances`), Salary TDS deposit.**

**Website only (not in the 9 phases, listed so nothing is forgotten)**
- **Admin:** Users and Rights (`/settings/users`, `/admin/access-control`), Company reset, Backups, Storage, Seed center, CI pipeline.
- **Settings:** Android app settings, Security, Client portal settings.
- **Other areas:** the CEO area, Budget (`/budget`), Drive (`/drive`), CA portal links.

## User flow
1. The owner opens Settings → Android app → "Download guide" and reads the front pages, then Phase 0 and Phase 1.
2. The owner accepts. The app agent builds App Phase 0, then App Phase 1, against the test company only.
3. The testing team runs the checklists:
   - every report and level "OK", and every filter in parity
   - every master add / change / delete giving the website's result and refusal text
   - history "App se", and no button for a user without the right
4. The owner accepts. The next phase's pages are written and its pipeline built, and the same loop repeats up to App Phase 8.
5. **App user, finished app:**
   1. Sign up a company, or join as staff, or link with the owner's Link code.
   2. Enter the PIN and land on Home (35 lines).
   3. Open any report or book with the website's filters.
   4. Manage masters.
   5. Then: entries, payments, wallet, P2, government, contracts, salary.

## UI/UX feel
- **Guide:** a premium illustrated book. Each page has a large screenshot beside short Hinglish statements, a coloured "Example" box with rupee figures, phase colour bands, and simple connection diagrams.
- **App:** keeps the approved "धर्म" look (Light / Dark, frosted glass, fast Home). It reads as a complete company app on the Play Store, not a cut-down tool.

## Implementation phases
**Phase 1 — MVP, built now: front pages, App Phase 0 (Gold) and App Phase 1 (Masters)**
1. Inventory of every website screen and report, with its app phase.
2. Front pages: Start here, Shabdkosh, Rights, Universal Filters, "What stays as today".
3. All Phase 0 pages and their filter parity tables. Missing filters are added to the phone pipeline.
4. All Phase 1 pages: Masters ka kram, Master Map, "Masters kahan bante hain", and one page per master.
5. Masters pipeline for the Phase 1 masters: see / search / add / change / delete with the website's rules, conflict refusal, and history "App se".
6. A one-page mission for each of App Phases 2–8, listing exactly the items above.
7. Guide 5.0 in the existing download: an illustrated PDF, plus the same pages and sample answers for the app agent. The download refuses if any page or screenshot is missing.

**Phase 2 — Entries and money (App Phases 2–5)**
- Full pages and website-equal phone power for:
  - Challan and Bill with every sub-type and their stock
  - Payment (account only)
  - Wallet
  - P2
- That power means add, edit, cancel and reversal through the website's own saves, Checking and history.

**Phase 3 — Remaining modules and the Play Store (App Phases 6–8)**
- Full pages and website-equal phone power for Government, Contract (one module) and Salary.
- **Company and staff sign-up in the app,** the same as the website's own (`/signup/company`, `/signup/employee`): company name, owner name, phone, 4 chosen digits, PIN, and the company code shown at once. Staff sign-up works as the website's staff sign-up.
- **Play Store pack:**
  - store listing text and screenshots, privacy policy, data safety answers
  - a test login for Google's review
  - account deletion in the app and on a web page, as Google requires. Money records the law requires are kept; the login and personal data are removed.

## Assumptions
- The phone becomes equally powerful as the website, phase by phase, with the same rights, rules, history and Checking. The phone never calculates money.
- **The rule "no edit / delete / cancel on the phone" ends:**
  - for masters in App Phase 1
  - for each kind of entry only in its own phase
- Phone delete of a master is allowed only where the website allows it.
- **The website is the only truth.** If a screen and the book differ, the book is corrected. Website faults found while writing go on the Findings list and are fixed only as bug fixes.
- **Placement of modules outside the 9 named phases** (you can move any of these):
  - Stock, Site Transfers, Trip, Kiraya, Fee, Vehicle fuel and Market Rates: Phase 2
  - Other Income, Loans and Opening Balances: Phase 3
  - Daily Kharch: Phase 4
  - PC, Tax Office and FD / BG: Phase 6
  - Work Programme: Phase 7
  - Staff advances and Designations: Phase 8
- Users, Rights, Settings, Security, Android-app settings, the CEO area, Budget, Drive and the admin tools stay website only.
- **Sign-up** in the app copies the website's existing company and staff sign-up exactly. It has no CEO approval step, no in-app payment and no SMS. It arrives with the Play Store pack in Phase 3, before publishing.
- Screenshots and examples use only the test companies ST7301 and WA2606, never real data.
- The guide is delivered through the existing "Download guide", with no new website screen.
- The app agent is a separate Emergent mobile app project. It gets the guide and the Live address, never PINs, codes or real logins.
- The earlier website Phase 2 plan is kept in `/app/plan/plan-website-phase2.md` and still stands: Live checks after 2 January and on 1 February 2027, plus your Live steps.
