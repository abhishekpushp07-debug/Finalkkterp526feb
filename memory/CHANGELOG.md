# Changelog

## 2026-02-26 — Performance Optimization Stage 0+2+3

### Stage 0 — Baseline & Bottleneck Map
- Added PerfMiddleware to backend (per-request logging: req_id, method, path, total_ms, resp_bytes, status)
- Added Server-Timing and X-Request-Id headers on all /api responses
- Full baseline measurements for 10 pages + 20 endpoints
- Created comprehensive report: `/app/memory/PERF_STAGE0_BASELINE.md`
- Performance feature flags added: perf_v2_shell, perf_v2_virtualize_tables, perf_v2_api_pagination, perf_v2_cache_dashboard, perf_v2_cache_reports

### Stage 3 — API Pagination (R5 FIX) — Cursor-Based
- Switched from page-based to cursor-based pagination per Pagination Contract v1
- `/api/parties` + `/api/items`: cursor+limit+search+sort_by+sort_dir params
- Response: `{data, page{limit,next_cursor,has_more,total_count}, meta{request_id,server_time_ms,db_time_ms,query_count,resp_bytes}}`
- Opaque cursor: base64(json({sv, id, sb, sd, fh})) with filters_hash
- Limit clamp: max 200 (>200 auto-clamped)
- UI: Infinite scroll with debounced search (300ms), cancel in-flight
- Dropdown callers: r.data?.data || r.data?.parties fallback pattern
- Feature flag: perf_v2_api_pagination=ENABLED
- Created: /app/backend/pagination.py (cursor encode/decode utilities)

### Stage 2 — Table Virtualization
- Installed react-window v2 (2.2.7)
- ResponsiveTable: uses `List` from react-window for 30+ rows
- Fixed row height (44px), 10-row overscan, sticky header
- Desktop only (mobile card view unchanged)
- Feature flag: perf_v2_virtualize_tables=ENABLED

### Testing
- test_reports/iteration_50.json — 100% PASS (22/22 backend, all frontend pages)
- test_reports/iteration_51.json — 100% PASS (23/23 backend, all frontend pages)

## 2026-02-26 — Stage 6 Regression & Parity Testing

### Golden Dataset
- Created seed script: /app/backend/tests/seed_golden_dataset.py
- 521 parties (mixed types), 2101 items, 1502 bills, 601 payments
- Fixed seeded bills with missing fields (bill_no, bill_type, checked_status, attachments)

### Regression Tests (ALL PASS)
- A1: Items pagination — 43 pages, 2101 items, 0 duplicates, stable sort
- A1b: Parties pagination — 131 suppliers, 0 duplicates
- A2: Search reset behavior — PASS
- A3: Limit clamp (max 200) — PASS
- A4: Filters_hash cursor safety — PASS (no cross-filter data leak)
- B1: Party type filter parity — 521 total = sum of all types
- B2: Site filter — PASS, 0 cross-site overlap
- C1: Dashboard totals — cold vs warm match
- C3: Bills total consistency — 1502 counted, sum verified
- D1: Bills 100-row scroll — 60fps
- E1: No unbounded lists — max limit=200
- F1: Cold query spike — <200ms all 3 runs

### Page Size Optimization
- Bills, Payments, Challans, Expenses: limit increased from 20 to 100 per page
- Provides better UX with fewer page loads

### Virtualization Notes
- Standard table for ≤200 rows (pagination max) — 60fps proven
- react-window text-only mode for >200 rows (lucide-react icon crash in react-window v2)
- Summary: /app/memory/S6_Z_summary_table.md

## 2026-11-17 — Batch 10 Registers (elite design + minus reversal rows)
- Backend `register_reports.py`: one dated, scoped population per register; payments = signed rows (cancelled original stays + separate minus reversal; refunds minus). Loan-module reversals (`reverses_payment_id` = loan_payments_v2 id) now resolve their original via the payments cash mirror (`source_loan_payment_id`) → "Reverses PAY00058", original "Cancelled by PAY00059". D01/D02/D04 cards carry `cancelled`.
- Frontend: `ReportsPage.js` (/reports/old) Bill/Payment/Challan tabs → `SectionReportView` + `registerReportConfig.js`; Challan export added; party-type filter on bill/payment; filter testids; dead old register branches removed; pre-existing Expense Register / Bank Book / Checking Summary tabs mapped to real API shapes (`expenses/category_totals`, `banks.total_credit/debit`, `modules`). `SectionReportView`: auto-fill uniform tile grid, labels wrap, only one layout mounted (`useWide` matchMedia 768px; cards on phones, table on desktop), MobileCards guard for tables without a text column (fixed Challan Register / Bills Analysis crash), minus rows rose + red accent. `DetailedReportsPage` TxnCard: signed `register_amount`, reversal/refund rose card + kind chip + "Reverses …" link, cancelled / internal-not-in-total chips, "Reversed / Refund" pill.
- Evidence: `tests/batch10/register_tie.py` GET-only oracle **7416 checks / 0 failures** with the journey (8 windows × 4 scopes, cross-report equalities, per-bill paid/outstanding as of period end, part-billed challans, exports, viewers/read-only/cross-company, probes wrote nothing); UI `test_reports/iteration_213.json` (found crash + 3 issues, fixed) and `iteration_214.json` 100%.
- Cleanup (user: "Test ke baad hata do"): `tests/batch10/cleanup.py` used the journey's own business_command preimages: deleted 176 docs (5 bills, 8 payments, 3 challans, 5 stock txns, 2 inventory_stock, 3 parties, 2 items, 1 unit, 1 bank, 1 opening, 2 roznamcha entries, 2 verification_audit, 76 journey audit rows, 27 derived daily_summary, 38 commands), restored 5 number series + Factory Cash 625.80, rebuilt daily_summary 2026-11-02/11-11 from sources. 0 references left anywhere; FU1750 counts = `pre_journey_counts.json`; audit rows before journey 3147 unchanged (only later login rows added). Backup `/app/.cleanup-snapshots/batch10_pre_cleanup.json` (600). Post-cleanup tie **6993 / 0**; journey-specific pytest cases skip via `cleanup_applied.json` marker.


## 2026-11-17 — Batch 11 Govt receipts / tax / receivables / other income (elite design)
- Backend: `income_reports.py` (D08 Other Income Register: scoped, cash + bank parts, by source/site/mode/month, FD-interest auto marked). `routers/other_income.py` old 3 reports → same scoped D08 payload with own report_name. `liability_reports.py` F12 govt receipt rows carry `reference` (receipt no · RA bill) as name. by_mode label "Cash".
- Frontend: `incomeReportConfig.js` views (Government Receipt Positions, Tax Source Bridge, Native Outstanding Receivables, Other Income Register, Source-wise Income, All Source Income Summary, Other Income Ledger); `OtherIncomePage.js` reports → SectionReportView (prefix other-income, testids); DetailedReportsPage shell `wide` for elite payloads; ReportsCenter header stacks on mobile; SectionReportView mobile total label no "Total Total".
- Evidence: tie 4395/0 (journey) → 2986/0 (after cleanup); `iteration_215.json` 100%. Cleanup: 41 commands, deleted 9 govt_receipts, 6 events, 4 other_income (OI5 already hard-deleted by journey, kept in audit log until cleanup), 3 bills, 2 payments, 1 TDS remittance, 2 parties, 1 bank + opening, 4 verification_audit, 78 journey audit rows, 26 daily_summary; restored 4 number series; rebuilt daily_summary 2026-11-02/11-11; 0 references left. Backup `/app/.cleanup-snapshots/batch11_pre_cleanup.json`.

## 2026-11-17 — Batch 12 Bank book / reconciliation / loans / interest / FD-BG (13 reports: L07 R02 F10 Q15 D11 R01 D12 G01–G06)
- Backend: new `bank_book_report.py` (L07 `/api/reports/bank-book` + R02 `/api/source-reports/bank-book`): every posted bank-cash line from `bank_ledger.bank_specs` (same families as the balance engine), dated openings inside the period as own lines, running balance per bank, minus rows for reversals/refunds, by_bank / by_source; site viewers get site-allocated entries (no company opening). `loan_reports.py` rows carry loan name/lender/site + entry kind (payment/reversal/refund, drawdown/reversal), sorted by date. `instrument_reports.py` rows carry site/fd_no/bg_no, movement entry kind; closed FD → days_to_maturity null. D12 returns fd_positions/bg_positions/movements/charges sections. F10 site view has period + clear basis.
- Frontend: `financeReportConfig.js` (FINANCE_VIEWS: Bank Book [site view relabels running column "Net (your sites)"], Bank Reconciliation, Site Bank Movements, Loan Source Positions [leading table follows D11 view], Loan Interest, FD/BG views G01–G06/D12) via `registerView` → `SectionReportView` on /reports/old, /reports/bank-book, /reports/loan-interest, /reports/advanced, /reports, /reports/detailed, /reports/fd-bg. Old Bank Book cards / R01 rows / R02 family list removed (user: "Naye elite design se badal do").
- New **Finance section** on /reports (user: "Reports page par naya Finance section"): `components/reports/FinanceReportsSection.jsx` (3 groups, 13 links `finance-report-{code}`, permission-filtered by canVisitPage) + `hooks/useOpenParam.js` deep links `?open=` (consumed & cleared) in SimpleReports / ReportsCenter / DetailedReports / FDBGReports; /reports/old reads + clears `?open=`. Wide shell (max 1600px) for elite payloads; "Original FD/BG/P2" link labels; testids `loan-view-*`, `period-preset-*`, `period-custom-{from,to,apply}`.
- Evidence: journey `tests/batch12/finance_journey.py` (B12 TEST bank opening 2,00,000 → 2 loans, draws/reversal, interest, refund, FD release/reversal/closure with loss, BG lien change, charges, BG close; 10 rejected probes) → bank closing 2,73,696. GET-only oracle `tests/batch12/finance_tie.py` **3903 / 0** with journey (8 windows × 4 scopes) and **2485 / 0 after cleanup**. UI `test_reports/iteration_216.json` 100% (polish items fixed after & self-verified). `backend/tests/test_batch12_finance_reports.py` journey cases skip after cleanup.
- Cleanup (user: "Delete kar do"): `tests/batch12/cleanup.py` (journal preimages + journey ids): deleted 38 commands, 2 loans, 4 draws, 6 loan payments, 26 schedule rows, 3 FDs, 4 FD movements, 4 fd_income, 2 BGs, 3 charges, 3 bg_expenses, 1 lien event, 6 payment mirrors, 1 bank + opening, 1 lender, 116 journey audit rows, 12 daily_summary; restored 2 number series; 0 references left; FU1750 counts = journey pre_counts (only login audit rows added). Bank cache revision bumped + /api/cache/flush. Backup `/app/.cleanup-snapshots/batch12_pre_cleanup.json`.

## Batch 13 (2026-11-18) — Profit, Kharcha & Cash Flow + owner accounting rule
- Backend: `profit_rules.py` (govt_income/govt_cost/advance_rows), `insights_drilldowns.py`; oracle/dashboard/kpi/reports_simple unified on owner rule. `receipt_service.calculate_receipt` pending = deducted − settled per component (balances + refund_pending); any collection = income on its date; write-off no profit change. Receipt model treatments fixed to expense/deferred. `govt-receipts-summary` adds retention_held / retention_received.
- Frontend: `components/receipts/{receiptMath.js,ReceiptBreakdown,RetentionTracker,DeductionTracker,ReceiptEvents}.jsx`, rewritten `ReceiptAction.jsx` (min date = latest event, live "still pending"), `ReceiptDetailPage.jsx`, `ReceiptFormPage.js` (amounts as text, ₹ prefix fixed), `ReceiptsPage.js`. SectionReportView hides empty Total rows; surplus/deficit/break-even chip tones.
- Evidence: iteration_219 (A–J flows pass; site-filter interest tie fixed after), pytest `tests/batch13/test_t1_money_tie_post.py` + `test_t1_receipt_validation.py` 14/14. Cleanup `tests/batch13/cleanup.py apply`: 64 commands, B13 bank/loan/FD/BG/P2/salary/receipt docs + 5 receipt events removed, 13 number series/2 wallets restored, 3 daily_summary days rebuilt; Q21 FY net −1,04,048.10 tie 0 after cleanup.

## Batch 14 (2026-11-18) — Work Programme / material / progress reports
- 19 reports wired (WP S1–S5, T1–T2, M1–M3; Reports Center J28–J36); new Reports-page section; fark columns highlighted (red over target, amber under, amber row WP ≠ stock; progress gap green ahead / red behind).
- TEST journey on Site B through normal APIs (programme, 2 stages, plan/achieved %, 3 stage materials, 2 issues + 1 return, 1 manual executed) → check.py 76/76 → iteration_220 100% → cleanup.py apply (FU1750 back to snapshot).

## 2026-11-19 — Backups, Monthly Lender Statements, Site Card Trace (UI live)
- Frontend built for the three parked features (see PRD section of same date). Iteration 221 + self-verified fixes: lender preview mobile overflow (grid min-w-0), backup comparison as a responsive grid, sidebar backup item admin-only, styled access-denied, no_backup / first_run health states, site_live banner for site-scoped users, IST timestamps, "Sep" month label.

## 2026-11-20
- Category Jodo verified on Bill/Challan/GRN/Daily Kharch/Wallet; old-record red line + save block.
- Employee Tracking page, heartbeat hook, red alert banner (7h, not Sunday, 3-min idle rule).
- Budget: Provide Budget dialog, Date range report, Special Expense register; Special Expense separate column in monthly/range/Insights/Aggregate export.
- Drilldowns #30/#31/#36 now read the same sources as their cards.

## 2026-11-20 (b) — Universal Lists search + "Naya jodo" from every picker
- `components/masters/QuickAddMaster.jsx` (AddNewOption + QuickAdd Item/Party/Unit dialogs), wired into all Smart selectors; `masterSearch.js` + `MultiSelectDropdown onSearch` for report filters; selector display derived from value (supplier bug fix) + 403 message.
- WP BOQ / Stage BOQ / Material Estimation on master pickers; stage BOQ endpoint fix; BOQ money totals fixed; backend units-for-item `category_id`, WP material uom kept.
- iteration_228 pass; QA77 test data removed (backup `.cleanup-snapshots/search228_pre_cleanup.json`).

## 2026-11-20 (c) — Last-rate hint (show only) + order-free entry
- `EntryOrder.jsx` (useEntryCategories, EntryCategoryPicker, useLastRates, LastRateHint); Smart party/supplier `filterCategories`; backend `/smart/last-rates`, `category_ids` on smart suppliers/parties, last_purchase incl. GRN.
- Bill/Challan/GRN/Expense/Wallet expense order-free; rate autofill removed everywhere.
- Fixes: Select z-index in ReportModal, Escape closes pickers, mobile picker CSS. iteration_229; test data cleaned.
