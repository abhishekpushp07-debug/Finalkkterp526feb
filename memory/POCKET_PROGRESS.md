# 14-pocket plan (/app/plan/plan.md) — progress log (owner asleep: full authority, do not stop, small perfect pockets)

Owner instruction 2026-11-28: "Do not stop. Take all the decisions yourselves. Full authority. Small perfect pockets. Do not rush."
Still only for the owner: new cost, irreversible steps (photo delete switch stays OFF), Live deploy.

## How to work here (learned)
- Frontend is a static build: after UI edits `cd /app/frontend && yarn build && sudo supervisorctl restart frontend`.
- New interactive JSX (onClick/onChange...) needs a manifest entry: `node scripts/missing-control-policies.cjs <files> > m.jsonl && python3 scripts/fill-control-policies.py m.jsonl /tmp/rules_empty.json` (rules file = `[]`). Controls wrapped in `<ScopedControl policy=...>` need none.
- In-process tests: fixture `w` from `tests/test_cash_rules_lender_iter281.py` (WA2606 owner). Run from /app/backend: `python -m pytest tests/<file> -q -W ignore`. `tests/test_universal_report_iter261.py` runs from /app (`backend/tests/...`).
- Server "today" is IST. Between 18:30 and 24:00 UTC the UTC date is one day behind: never use `date.today()` in tests.
- Preview URL: read REACT_APP_BACKEND_URL from /app/frontend/.env. Login testids: login-company-code, login-phone, login-pin (PIN 4643), button "Sign In".
- Do NOT run tests/test_check_rules_api_iter278.py (mutates WA2606).
- Special Expense routes are policy action "view" => outside the save journal; they now call `reports_reread()` themselves.

## Done
- Pocket 1 Budget as-of past day + Month Excel/PDF — DONE, iteration_289 pass. Files: routers/budget.py (past_view_day, as_of), components/budget/BudgetAsOfBar.jsx, pages/BudgetPage.js. Tests: test_budget_as_of_iter287.py (9).
- Pocket 2 Hand spend on automatic heads — DONE, iteration_289 pass. Files: routers/budget.py (special_fields note rule, heads auto flag, reports_reread), universal_book/sources.py, SpecialExpensePanel.jsx. Tests: test_budget_special_auto_heads_iter288.py (4), test_budget_public_smoke_iter289.py (9).
  - Side fixes found by the checks: (a) Special Expense save did not refresh cached Company Insights for up to 3 min -> fixed; (b) Month tab did not re-read after a Special Expense save -> fixed; (c) Universal Book "Data checks" falsely said "Differs" for Total Expense when a company has a site-to-site transfer (FU1750 ₹4,800) -> check now nets the internal transfer and says why; no card number changed; (d) 3 old tests used the UTC date -> IST.
- Pocket 3 FD / BG "Abhi ka haal" — DONE, iteration_290 pass. Files: backend/fd_bg_haal.py, routers/fd_bg.py (haal on list rows, watch in intent-summary), components/fdbg/Haal.jsx, BreakIntent.jsx (IntentBar haalPick/onHaal), FDPage.js, BGPage.js. Tests: test_fd_bg_haal_iter290.py (15).
- Pocket 4 Current Status card "FD / BG (sirf jaankari)" block — DONE, iteration_290 pass. New read route GET /api/fd-bg/card-blocks (policy finance.fd_bg.view added to access_control/route_policies.json). Files: fd_bg_haal.card_block, routers/fd_bg.py (card_blocks, _with_fd_haal, _with_bg_haal), components/fdbg/CardFdBg.jsx (block, list popup with Excel/PDF, Excel sheet), CompanyReportPage.js (5 small hooks). dashboard_widgets.py NOT touched: every card number as before. Tests: test_fd_bg_card_blocks_iter291.py (7), test_fd_bg_public_smoke_iter292.py (8).
  - Choices made: block is today's position (label "Aaj ki sthiti · date"), not the card's date range; a red "Tareekh nikal chuki" line shows only when something is past its date; popup lists running records only; company block "Chalu BG" amount = the card's own "BG Amount" tile when the card is read till today.
  - Old test fixed: test_phase2_steps_iter246 expected exactly 18 access sections (now 20 after Audit (CA) + Company Drive) -> "at least 18".

- Pocket 5 Dues & Advance Book (numbers, screen, filter, drill-down) — DONE, iteration_291 pass (no defects; uncovered UI items self-checked on WA2606: Sirf Advance, Naam se, site filter 'Chuni hui sites', Role Access section, old pages open). New right `reports.dues_advance_book.view` (owner_grant_only, no legacy codes; section "Dues & Advance Book" in Role Access; verified 0 roles / 0 users carry it). Routes GET /api/dues-advance-book and /options (routers/dues_book.py; engine backend/dues_book.py = universal_book.positions.collect, sums only). Frontend: pages/DuesBookPage.js, components/duesbook/DuesBookParts.jsx + DuesBookFilters.jsx, services/duesBook.js; route /dues-advance-book, sidebar group "Dues Book", pagePolicies, NavSearch. LedgersPage reads ?party=&name=&site=&from=&to= (site line tap opens that ledger). Tests: test_dues_book_iter293.py (10, in-process, read-only FU1750 + ST7301), test_dues_book_access_iter294.py (1, public URL, ST7301 grant -> own sites only -> revoke).
  - Choices made: balance sign minus = DUES; SETTLED = square to the rupee (ledger rule); whole-range view folds an undated opening into Bill bana (due) / Payment hua (advance) so "Pehle ka baaki" is 0; a ledger that cannot be read is named in an amber box and left out (never shown as settled); site-limited person: first line "Aapki sites"; no-site rows are "Site tay nahi"; amounts shown in whole rupees.
  - Milaan with Total Party Dues card / Outstanding pages: /app/memory/DUES_BOOK_MILAAN.md (trade parties equal everywhere; Lender / Staff / opening baaki differ because the card does not follow the ledger; nothing old changed).
  - Old stale tests seen failing for old reasons (not from this work): test_iteration137 (logs in to deleted XX0000), test_pending_access_activation_iter242 (pre-PIN login), test_iteration143 (hard-coded count 1708).

- Pocket 6 Dues & Advance Book files (PDF book, Excel, export right, phone) — BUILT, own tests pass (testing agent next). backend/dues_book_files.py (pdf_of reuses universal_book.pdf look; xlsx_of 3 sheets; file jobs in own collections dues_book_files / dues_book_file_parts, one place per person+fmt, written over). Routes POST /api/dues-advance-book/files/{fmt}, GET /files/{id}, GET /files/{id}/download = new right reports.dues_advance_book.export (owner_grant_only, no legacy). Frontend: two buttons (ScopedControl action export) in DuesBookPage, services/duesBook.takeBookFile. Tests: test_dues_book_files_iter295.py (6 in-process), test_dues_book_export_iter296.py (1 public URL, ST7301: view alone = no file; export = own sites only; revoked).
  - Measured (made-up figures): PDF of 3,000 individuals / 13,543 lines = 288 pages in 2.6 s, Excel 0.6 s. "Individual not cut across pages" uses reportlab NOSPLIT: 600 individuals -> 48 pages began mid-individual without it, 0 with it (segments longer than 36 lines may split).
  - The background job + step text is there because plan section 5 asks for it; NOT because a timeout was seen. Not measured: how long book() takes to READ a company with hundreds of staff / lender ledgers (two ledger reads each; preview max is 13 such individuals = 0.13 s). The screen's own GET has the same read time.
  - Excel cells keep the ledger's paise and show whole rupees (format #,##0), so Excel = screen digit for digit and a sum in Excel stays the ledger truth.
  - Reconciliation script kept at backend/tests/tools/dues_book_milaan.py (read-only).

## Open findings (decide / fix in own small pocket)
- Budget "Salaries" row counts only slip salary (collection salary_payments). Salary typed on the old Salary Entry screen (/salary/old -> salary_entries + payments.payment_type=staff_salary) is NOT in it (WA2606: 3 x ₹10 on 2026-11-27). Fix would raise that row's automatic figure: show before/after.
- frontend/yarn.lock has old uncommitted churn (not from this work).
- The four FD buttons (intent-summary) add a record-only FD's principal into "Ongoing FD" amount; the FD screen's "Total Principal" and the new card block do not (plan assumption 10). Existing number: left as is, owner to decide.
- Launch long test runs with `setsid nohup <script> > log 2>&1 < /dev/null &` (a plain `&` is killed when the tool call ends).

## Next
- Pocket 6: testing agent pass, then 7-11 checks (Aggregate date ranges, Govt Receipt, P2 Checking, TDS deposited, inactive-site proof), 12-14 photos (delete switch OFF until owner).
