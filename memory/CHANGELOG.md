# Changelog

## 2026-12-03 — Client Portal: pack summary card, role-wise reports, client Universal Book (Preview)
- See PRD 2026-12-03 (f). January Live plan: Krishna Kant Thakur (company) → KKT Constructions Pvt Ltd (client).

## 2026-12-03 — Client Portal Phase 3 (Preview)
- Client logo on the portal header and pack cover; Real Stock Status + Work Programme (Android group `work-programme`, guide 3.3.0) for portal and app; 4 site-wise / party-wise Company Insights for the client (`sites_ok`, `types_out`); Monthly Client Pack (PDF in portal + mail link, nights 1–5). Guard: site-wallet owner names not masked. See PRD 2026-12-03 (e). iteration_361.

## 2026-11-21 — Phase 2 close: 500-user speed, backups (30 days, Excel + data file, upload), photos on more forms
- See PRD checkpoint 2026-11-21 and `/app/memory/audit/STEP18..21_*.md`.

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


## Archived from PRD.md on 2026-11-21 (historical checkpoints, unchanged)

## Current execution priority — implementation authorised
- **Latest user request (2026-10-27):** continue remaining175-report reconciliation/custom reference balances and provide one central Opening Balances master wherever logical. Explicit decision: **“Har opening ki apni tareekh.”** Do not re-ask. Latest implemented/verified batch and remaining boundaries are recorded in the2026-10-27 checkpoint at the end of this file; this supersedes older execution priorities, not historical evidence.
- Latest user: **“All the best start implementing as per strategy and world best.”** Selected **Earned cost + labelled cash comparison**; **“Bhai sawal hi nahi smjhe tum world best logic lagao na”**. Proceed without more product questions. This supersedes the earlier planning-only boundary. Preserve custom formulas, source history, settings and tenant/site access; no deletion, balancing entries, guessed evidence or blanket report rewrite.
- Connected implementation165–166 VERIFIED after162–164: listed remaining supplier/legacy/tax/outstanding, receipt, loan and FD/BG financial entrypoints implemented and tested; original source navigation added. User: execute without stopping/rushing; verified amounts plus missing-history status; retain completed test journeys. No financial-source writes/deletion/new business fixtures or auth/permission changes in this batch. Broader175/custom-reference reconciliation still pending, not blanket-complete. Continue without re-asking approved logic.
- Historical cleanup160 was separately completed forXX0000 as recorded below. Preserve existing journeys/history/configuration; do not rerun cleanup or write-based verification as part of this planning task.
- Phase 1 materials-to-settlement scoped E2E acceptance is now **verified** (iterations112/113, historical regressions reconfirmed115); this is not whole-ERP/capacity certification. Preserve JO2026 historical sources/expected figures; no global reset, production mutation, load-test bypass, or new auth provisioning authorized for routine verification.
- Save safety actual files: `backend/business_commands/{context,journal,service}.py`, `backend/deps.py`, command middleware/router. Handoff reference `backend/db.py` does not exist. Standalone Mongo uses durable preimages + serialized company writes + compensation/fail-closed recovery locks, **not native multi-document ACID** or high-throughput certification.
- Current material journey services: `supplier_settlement.py`, `stock_receipts.py`, `material_movements.py`, `transfer_service.py`, `consumption_service.py`, `stock_periods.py`; routers and frontend expose connected allocation/transfer/return flows. Evidence and scoped numbers below supersede the fork's unverified handoff claims.
- Backups/private attachments remain **BLOCKED/INACTIVE** pending secure runtime configuration; do not re-request skipped/uneditable keys. Capacity remains blocked on an authorized external test path/resources; do not repeat gateway-challenged ramps.

### Latest implemented/verified checkpoint — 2026-11-19, Batch 15 control & audit reports (FINAL batch of the 15-batch plan)
- **User choices (do not re-ask):** one separate 'Control & Audit' section; Approval/Exception rows open the ORIGINAL entry; control desk = big number cards + red/amber alerts. Earlier: checking = Checking-screen entries + Roznamcha; inactive party = 180 days; Audit Trail/User Activity for owner + report-permission users (site users see own sites). Image cleanup of inactive sites stays in `/app/memory/LAST_PHASE.md` (tags already stored on uploads).
- **16 reports wired:** Q05 Supplier Unchecked (`/reports?open=suppliers/unchecked`), L08 Checking Summary (`/reports/old?open=checking-summary`, now site filter + export), O50–O58, O60 and V43/V44/V45/V47 (`/reports/advanced?open=operations|parties/<id>`). Config `frontend/src/components/reports/controlReportConfig.js` (CONTROL_VIEWS by report_name, looked up in registerView). Home section `ControlReportsSection.jsx` (first on /reports) + `ControlDesk.jsx` (O60 cards + alerts, each linking to its report).
- **SectionReportView additions:** Batch15 chip colours, tiles with 'bad'/'warn' tone go red/amber only when > 0, `over` day highlight, severity row tint (not when result ok), view.mobilePage (50 cards + "Show more", totals still all rows). Severity chips show 'act now / look today / for info' (O60) and 'high / medium / good to have' (O54).
- **Roznamcha deep link:** control rows carry `source_entry_id` (+ `source_date` on O54/O57 items, hidden in exports); `/roznamcha/ledger/<wallet>?entry=<expense>&date=<day>` filters that day and highlights/scrolls the entry. Audit Trail by_user now includes export/restore rows (sum = action_count).
- **Verification:** `/app/test_reports/iteration_223.json` — all 16 views DOM-vs-API exact for owner (16) and Site A (11), click-to-open new tab verified for bill/payment/challan/transfer/receipt/etc., exports, mobile 390 no overflow. Fixes after report self-verified (audit 666=666, ledger focus row, pill/subtitle polish, mobile paging 50 of 666). Regression `backend/tests/test_batch15_control_reports.py` 9 pass 1 skip. Read-only test; no business data changed. Frontend served from build (run `yarn build` after UI edits).
- **Next:** Last Phase site deactivation + safe image cleanup by tags (LAST_PHASE.md). 2000-user capacity still unverified.


### Latest implemented/verified checkpoint — 2026-10-27, financial execution165–166
- **Scope:** Q02,Q15,V38,V41,F04,F09,F11,F12,L01,L06,D03,D10(all4views),D11,G01–G06. Full implementation/evidence/limitations: `/app/plan/IMPLEMENTATION_165_166.md`. These19primary entrypoints extend164's five supplier reports, not an all175 certification.
- **Native source models:** `financial_report_common.py`, `supplier_ledger_report.py`, `party_report_sources.py`, `receipt_reports.py`, `loan_reports.py`, `instrument_reports.py`, `staff_report_positions.py`, `liability_reports.py`. Preserve cutoff/period distinction and original site allocations; no invented expense/cash/receivable, no unrelated-family netting.
- **Contract safeguards:** L01 exactly Q01 (tiles/table regression), L06/F11/F12/V41 gross native source families; deferred government retention separate from earned recoverable; loan principal/prepaid not cost; FD gross principal release separate from cash/interest/loss; unique scoped FD collateral; actual maturity days and BG fee components once.
- **Unknowns:** explicit missing-history/verified-only amounts; no post-closure loan accrual inferred when closure date missing. FD missing-close status retains supported principal/cash. Conflicting GST/tax aliases flagged, not added; equal aliases counted once. UppercaseCOMMISSION normalized.
- **Access/navigation:** parent tenant/site/explicit-ID intersections, scoped native FD/BG linked-source details; hidden collateral cannot disclose held/free amounts. Permission-aware original bill/payment/receipt/P2/loan/FD/BG links; native source views open in new tabs so report filters remain. No new login, credentials or grants.
- **UI/export:** shared `SourcePositionReport.jsx`, detailed source exports, exact displayed-payload export rather than unapplied filter state, complete source sections and paise/null values. All formats retain full rows/columns. Simple/detailed/FD-BG wrappers responsive; L01 uses shared supplier renderer.
- **Final tests:** `/app/test_reports/iteration166_main_final.json`; `/app/test_reports/pytest/iteration166_final_connected.xml`:61passed,0skipped,0failures,0errors,49.871s. Includes real nonzero PHAUD130 receipt(June2029), PHAUD155 FD/loan(March2026), PHAUD120 supplier(2028), retained CurrentStatus/P2/F10 and8safe native-loan edge cases. Formula tests now call production helpers, not duplicate test math; rare fixtures only in memory.
- **Browser/build:** final served `main.11d4889c.js`; `/app/test_reports/financial166_final_build.log`. Exact loan/bill/payment/receipt source popups verified by actual source reference numbers; FD/BG popups verified by agent166. Desktop1920×800/mobile390×844 no overflow. Final L01 evidence `/root/.emergent/automation_output/20261027_173704_1d2de3155ad4/console_20261027_173704.log`. All source data/retained journeys unchanged; no new test clutter, no fresh cleanup claimed.
- **P0:** no reported unresolved blocker in the tested financial batch. Do not turn unknown legacy history into new financial entries.
- **P1/P2:** remaining175-wide/custom-reference reconciliation and aggregate-to-source navigation outside this batch; other custom WorkProgramme/management equations remain authoritative. Capacity2000users unverified; private backup/storage activation inactive/unverified. No production action or integration added.

### Historical implemented/verified checkpoint — 2026-10-27, supplier report batch164
- **Scope:** Q01 Supplier Due Summary, Q14 Labour/Subcontract Summary, V37 Supplier Analysis, V39 Subcontractor Analysis, V40 Labour Contractor Analysis. Modular `supplier_report_sources.py`, `supplier_report_math.py`, `supplier_reports.py` reuse native invoice positions. Details and deeper next-family findings: `/app/plan/IMPLEMENTATION_164.md`. NOT all supplier/tax reports or all175 complete.
- **Financial basis:** cutoff current payable/held retention/total supplier liability/tax due/unapplied advance/net are separate; opening and period cash/allocation/release/remittance bridges explicit. Correct credit/debit opening sign, no site duplication, no current-period-only fake due, no automatic advance-to-invoice settlement or duplicate cost. Inactive balances retained; legacy unclassified contractor cash not invented as an advance; invoice-only filters return unavailable cash/net rather than zero. Past overwritten allocation terms remain an explicit coverage limitation.
- **Connected fixes:** ordinary supplier payments with nullable salary source IDs no longer disappear from scoped reads; real linked salary parents still scoped. Allocation joins verify invoice company/site/party. Native supplier-position summary respects reversal effective date; scoped opening header sanitized. Scoped-report cachev164.
- **UI/export:** shared `SupplierReportResult.jsx`, paise, dated bridge, paginated invoice/cash/retention/tax source details and coverage. Full CSV/XLSX/PDF rather than generic PDF50row/10column preview; PDF column groups preserve row identity. Simple and legacy report wrapper mobile overflow fixed without weakening permissions.
- **Evidence:** existing PHAUD120 only: Jan liability780/current680/held100/tax20; Feb liability100/current0/held100/tax20; Mar held/liability60; Apr all0. Original grosscost1000, suppliercash980 + taxcash20; no new business records or financial edits. Fixture site is shared: compare exact party, not whole-site totals.
- **Final verification:** `/app/test_reports/iteration164_main_final.json`, XML `iteration164_final_connected.xml`:27passed,0skipped,0failures (18supplier +9retained CurrentStatus/P2/F10 tests). Agent164 initially17pass with mobile findings; main fixed wrappers and strengthened report/role/export assertions. Actual XLSX scoped summary and PDF/CSV/XLSX contents verified. Business APIs REAL; synthetic math/export payloads only in memory, no mocked integration or new auth/permission writes.
- **Browser/build:** served hash matches `main.43362ca7.js`. Actual Feb2028 report and expanded details verified desktop1920×800/mobile390×844, bothOVERFLOW[]; legacy `/reports/old` mobileOVERFLOW[]. Evidence `/root/.emergent/automation_output/20261027_154733_9747e13821db/console_20261027_154733.log`.
- **P0/P1 next:** close remaining linked-source tenant/site boundaries (FD/BG/loan) and historical-allocation coverage; Q02/L01/V38 supplier ledger chronology/openings, F09 tax and native F11/F12 gross positions; then government receipt settlement/recognition, loan accrual/prepaid, FD/BG dated positions/lien/charge reports. Exact code-backed gaps in IMPLEMENTATION_164; these are NOT implemented by this batch. Broader custom fields/175 reconciliation remainP1/P2;2000-user capacity unverified and private off-server backup/storage inactive.
- **Enhancement:** extend the new amount/source breakdown into permission-aware one-click original-source navigation across remaining reports.

### Historical implemented/verified checkpoint — 2026-10-27, connected batch162–163
- **This time actual application code/build was delivered.** Scope/evidence/remaining work `/app/plan/IMPLEMENTATION_162_163.md`; summary `/app/test_reports/iteration163_final.json`. Architecture still React/FastAPI/Mongo. No new integration, external payment processing, auth credentials, permission grants, production changes or existing-source cleanup.
- **P2 cash/UPI:** explicit receiving cash wallet or active company bank; snapshot mode/account/custody/reference separately, exactlyone linked walletCREDIT for cash in same journalled command, never expense/grossup. Reject missing/mixed/crosscompany/inactive source and overcollection includingowner; normal source-evidence-pending deals remain usable. Frontend final-mode changes clear incompatible sources; sameintent replay remains idempotent. Helpers `p2_collection_sources.py`, updatedp2router/detail, `P2CashField.jsx`; effectshistory includes cash custody.
- **P01–P05 / P2dashboards:** `p2_reporting.py`, `p2_dashboard_view.py` and `routers/p2_reports.py` derive origincohort versus cutoffpositions versus receipt/commissionperiods from actualdatedsources, not mutabledealbalance. Parent site scopes, company isolation, openingbridges, separatecash/bank/UPI, independentparties byID, chronologicalevents, missinghistoricalcustody/cancellation coverage, complete-list limit, paginatedUI/fullfilteredexport. Originalproof not certified by financialclosure. Cashrefunding/cancelaftercollection service NOT added.
- **F10:** existing `/api/reports/financial/bank-reconciliation` uses native `bank_book` sourceownership/openings, matching R02 `/api/source-reports/bank-book`; includesP2/FD/loan sources once, excludescash. Internal source-to-book reconciliation only, not external-bankstatement certification. Earlier testingbrief's alternateURLs were mistakes, not missing app routes; no unnecessary aliases added.
- **CurrentStatus:** `status_salary.py`, `status_commission.py`, `status_drilldown.py`, `dashboard_widgets.py` implement approved earnedV2 salary + explicitlegacycashfallback, originalslip/payment allocation and separatepaid/basisdifference/cash-status. DatedOfficeP2cost, source-classifiedgovtdeduction/recognition, actualFDinterest and independentnon-supplier exclusions. Preserve nonbillTotalCost/transfer signs/Office treatment; don't insert loaninterest or FDprincipal loss into fixedPartB. Cost/income drilldowns use samecomponents, withoutcurrentstaff reassignment. SharedPartB facts flowto consumingInsights; NOT a41indicator universal certification.
- **CurrentStatus access/UI/export:** active selectedsites actually filteredserver-side inclmultipleIDs; directcurrent_status_v1 alias returns implementedsourcecost rather than disabledscaffold, without rewritingflagsettings. Money keepspaise; primarylabel CurrentStatus, notstatutoryNetProfit. Earned/paidbridge, source-basisCSV(allselectedrows), printrecognisedincome/totalexpense/transferbridge. Modalclose returns toreport rather than dashboard; date/site controls have deterministicIDs. Explicitexportpermission via existingScopedControl; plugin avoidsdoublewrapping that self-enforcingcontrol (rawunreviewedactions still failclosed). Missing supplementalP2/BG/interestreferencefields aren't forcedtozero; fullreferencewidgetimplementation remainslater.
- **Real previewtest journey:** `/app/test_reports/phase162_source_manifest.json`; Jan31/2026deal20000−15000=net5000, cash2000Jan31 andUPI3000Feb1 savedfromUI. Cashwallet100→2100, BankA1000unchanged, BankB2000→5000.2receipts,1cashcredit, Janpending3000/Febopening3000/closing0, exactretry no duplicates. One clearlylabelledpreviewjourney, no externalmoney moved. Supportingcommercialevidence stillpending.
- **Retained salary proof:** actualPHAUD151sites “PHAUD151 Site A/B”, dates Jan/Feb2028, fixture `/app/test_reports/phaud151_payroll_manifest.json` keys `site_a_id`/`site_b_id` (not site_a). Jan earned100.01, paid40, difference60.01; Febearned0,paid60.01,difference−60.01; originalsitesA50/B50.01. Allsame-source detailtotals match. No preexisting payroll/source changes.
- **Final testing:** `/app/test_reports/pytest/iteration163_final_backend.xml`:33PASS,2intentionalSKIP (noinactivebankfixture; removedlegacyITER108conversiondiagnostic).162realAPI/UIjourney plus163read-onlysalary/status/F10/source/isolation checks and retained159/108regression. Reports `iteration_162.json`,`iteration_163.json` are historicalintermediate observations; blockedalias/printbasis/exportaccess/UIoverflows resolved thereafter. Earlier“Applynoeffect” wasn't reproduced: correctmodalApply sendsnewGET; finalUIselectedtworeal151sites+Jan2028 andvalidatedreturned100.01/40/60.01.
- **Final frontend proof:** buildsuccess andservedmainhashmatch. `/root/.emergent/automation_output/20261027_145846_612db1241325/console_20261027_145846.log`: actualCSVdownloadall2sites+total, date/basis/paise/status match; printrecognisedincome0/totalexpense100.01 andcashcomparison match; desktop1920x800/mobile390x844 modalANDpageoverflowempty. P2desktop/mobile receipts/export/sourcecontrols passedearlier. No mockedbusinessAPIs; skipinactivebanklivebranch rather thanclaimtested.
- **Next/P1:** retainedsupplierinvoice/payable/heldretention/tax/advance reportfamily; governmentearned/deferred/recoverablededuction reports; loanaccrual/prepaid/fundedFD/BG reports andotherindividuallyscoped175contracts. Broader41Insights/45CompanyReport/customreferencewidgets/WP/Budget stillrequiretheir ownimplementationverification. P2future: remainingcontrollednegative/liveinactiveaccountcases andappend-onlyrefund/correction support onlywithseparateacceptedsource scope. Capacity/privateobjectstorage/offserverbackups remainexcluded/unverified/inactive. Enhancement: persist source/component/basis coverage perreport so futureoperator review distinguishes explained differences from missingfacts.

### Historical completed deliverable — 2026-10-27, calculation planning161 (NO runtime verification in that phase)
- Governing approved plan `/app/plan/plan.md`; binding documents `deep_logic_contracts.md`, `deep_report_sheets.md`, `deep_custom_decisions.md`, `collection_logic.md`, `custom_report_logic.md`; completion record `/app/plan/phase1_completion.md`. Stack/runtime unchanged: existing React/FastAPI/Mongo, no app/config/auth/integration edits, no API/DB/browser calls or financial changes in this task.
- Completed175 unique calculation sheets with exact175-row date/population/recommendation index. Families Quick26/Comprehensive59/Detailed13/Expense9/Inventory10/P2-5/FDBG6/Roznamcha5/Transfer10/WP10/Salary7/CTC3/Legacy9/Source3. Found draft174vsclaimed175: added omitted existingF07Profitability Analysis after static catalogue-name confirmation; retiredF08 not revived and no newreport built.
- Completed180 custom decisionIDs:CS16/IN41/CR45/CA41/BU13/EM24, plus41resolvedInsights recommendations. Original management formulas/Office/transfer signs and cash-vs-earned salary meanings protected. Source-cost CurrentStatus is an explicit proposed interpretation, NOT an implemented or blanket-approved change. Known zeros, unavailable sources, restricted data, actual inconsistency, financial closure and supporting proof remain separate.
- Detailed planning refinements: source-access-before-allocation; supplier held/current/tax/advance; govt earned/deferred/recoverable/permanent variants; payroll withholding/advance/payments; loan per-event accrual/refund balances; FDgrossprincipalrelease40+interest2−loss1=cash41/remaining60; sourcestock/consumption and transit; WPnoBOQ/baseline−280/remaininggap−180; Budgetsource110/planning130/override20. Wholecompany cash738 vs cashsalaryStatus632 vs earnedStatus572 vs sourcenet563 and fieldgross532 vs sourcegross519 all itemised, not plug adjustments.
- Cash/UPI expected account/custody statements and January/February opening/closing, retrycount, savedchannel, paise and independent attribution/transfer/amount/refund branches specified. Documentation review's minor cancellation ambiguity resolved with explicit precedence: unsupportedrequest changesnoamount; valid commercial entitlementreduction may create separate refundliability; actualrefund changescash. This is interpretation of supported sources, not permission to build newrefund service or manufacture missing events. Existing Bank-only savedjourney does NOT certify Cash/UPI.
- Verification is **offline documentation only**: independent `/app/test_reports/iteration_161.json` verified counts/arithmetic/links, identified one minor ambiguity; main resolved it and rechecked175/175 index alignment,180custom/41Insights IDs, relative links/anchor and5-step cancellation balance equations. No application flow/API tested; no integrations MOCKED, examples are explanatory math only. Credentials unchanged; no source/capacity/evidence certification.
- P0 current phase complete. P1: separately scoped report-wise source reconciliation by stableID, no source mutation implied. P2: individually accepted report/Cash-UPI corrections, with explicit metric-basis changes. Capacity/private storage/offserver backups remain outside this proposal and unverified/inactive. Optional next review candidate:F10Bank Reconciliation +P03Receipts Register, independent decisions, to catch wrong grossflows/accounts despite matchingnetclosing.

### Historical verified checkpoint — 2026-10-27, preview test-data cleanup160
- **Scope/result:** XX0000 only; original634 exact records removed =480 source/dependent/master records +154 derived daily-summary caches. No broad company delete.952 source/dependency records retained;16507 preexisting target records unchanged at maintenance commit, including all existing history/config/auth records except explicitly removed duplicate151 party/staff pair. Shared stock components retained whole. Other tenants were not targeted by either cleanup command. No claim that every retained dependent row is independently certified.
- **Safety:** authoritative frozen `/app/test_reports/cleanup160_reviewed_plan.json` (hash6b105febb0ce571081a82f6bc764ee29b2c49ecb129a7b16d85fc236629bab64), result `cleanup160_applied.json`; command328edc39582142651b993a664c6a4c8cb38fd3124c2e4e487367cbc2ca447c5e. Existing company lock/journal, exact tenant+ID predicates, before/after hashes and new dangling-reference gate used. Private recovery copy under gitignored `.cleanup-snapshots` (directory700/files600) plus durable journal preimages. This is LOCAL recovery, NOT activated off-server backup. Initial heuristic inventory160 was not executable: it missed P2commission linkage, virtual wallettransfer IDs and several completed manifests; main corrected all before applying.
- **Preserved amounts:** P2gross20000−commission15000=net5000, actualbankreceipts2000+3000, closed/pending0, bank6000; originalcommission source retained. PHAUD151 duplicate first branch removed; primary gross100.01/siteA50/siteB50.01/paid100.01/due0, bankJan1000→960/Feb960→899.99; budgetcash40Jan+60.01Feb. Historical151manifest/failed evidence not rewritten. Other retained salary/FD/BG/loan/material/fuel/receipt/retention/wallet/equipment contracts remain tested snapshots, not forced CLOSED.
- **Regression integrity:** independent pre-mutation cleanup verifier7pass; broad agent run191pass20skip0fail. Agent had skipped all8PhaseC checks when deleted XX diagnostics were absent; main separated diagnostic availability from JO2026 checks and reverified the7 unaffected date/bank/stock/permission/export checks. Only the removed disposable conversion diagnostic is now skipped. Corrected orphan verifier to read actual reference fields, command-state checks, and metadata-only post-test allowances backed by exact original journal/audit preimages. No arbitrary tolerated source or effective-permission drift.
- **Test residue resolved:** old112tests ignored WRITE_SETUP=0 for4write scenarios; two agent reruns created36 new business/master rows and changed4 shared stock/workprogramme positions. Exact new trial rows removed,4 hash-matched original stock preimages restored through separate journal command92be86dd20d50a6a5d3e62e73cc90e96e2f1e45f50a570fc44429ba5ffab78d1. Source-write tests now explicitly opt-in. Original history, monotonic numbering and revision counters retained, not rolled back. Test-produced manifest archived before excluding only deleted trial IDs. `cleanup160_test_residue_applied.json` documents this separately, not hidden in the initial634count.
- **Final proof:** `/app/test_reports/pytest/iteration160_final_readonly.xml`:36passed8intentional skips0fail (conversion diagnostic,5supplier/material source-write scenarios,1staff edit,1warning setup). Corrected source-scoped142 P2 selection explicitly checks200authorized/403outsideOffice rather than accepting either status. Final scan:0new nonhistory business rows vs cleanup baseline,0held locks, employee roles/directgrants/sites all empty. Business source/financial fields unchanged; legitimate test metadata timestamps/open counts and monotonic revisions may advance.
- **UI:** actual `/p2/{dealId}` retained detail loads desktop1920x800/mobile390x844, both overflowempty; existing `mobile-menu-btn` and `mobile-menu-close-button` passed2normal open/close cycles. No new UI changes needed. Earlier agent claim of missing menu testID was disproved. Final screenshot evidence `/root/.emergent/automation_output/20261027_102745_23978d023559/`. Existing cache flush200; bank epoch advanced and reports use live sources after snapshot invalidation.
- **P2unblock159 supersedes historical block below:** normal new deal/collection bookkeeping restored; supporting documents pending is NONBLOCKING and is not original-source certification. Latest frozen159 receipts are both BANK. UPI/cash/multi-bank end-to-end UI acceptance and broader Phase2report catalogue remain pending; don't relabel the second receipt UPI. No auth/integration/formula code changed in cleanup160. Real business APIs; **MOCKED** only controlled historical fault-injection branches in broad tests.
- **Next:** Phase2 broader source→ledger→summary/export reconciliation, remaining evidence-status coverage and outstanding cash/UPI collection acceptance.2000concurrency remains unverified; private object storage/off-server backups inactive. Enhancement: a frozen verified-journey fixture set with mandatory per-run disposable-trial teardown, avoiding renewed clutter.

### Historical verified checkpoint — 2026-10-27, approved Phase1 defined source exceptions155–158
- **Authority and proof:** `/app/plan/PHASE1_SOURCE_CLOSE_155.md` frozen examples/limits; `/app/memory/PHASE1_SOURCE_EVIDENCE_158.md` outcomes and20-location contract map; reports155/156/158 and frozen155/156manifests. **188passed,11intentional opt-in skips,0failures** in `/app/test_reports/pytest/iteration158_full_final.xml` (199collected). Source API journeys real, controlled failure/rollback tests **MOCKED** only. No whole-ERP/every-historic-entry/all20screens/2000-user certification.
- **Source corrections:** new journal-protected `/api/source-actions/{module}/{record_id}` provides dated reasoned FDrelease/reversal, BGlienchange, advance settlement reversal, loan draw reversal, equipment assignment and safely cancellable uncollected P2posting. Parent view+edit/site checks enforced; recovery additionally needs salaryview/edit and all slip sites. Denials403 (not ambiguous409); actual state conflicts409. Corrections reset checked state and retain originals. UI actions embedded in existing Effects&History; no new dashboard or mandatory warning-entry form. Idempotency key retained after network uncertainty; new attempt allowed only after confirmed rollback.
- **FD/BG:** explicit funded vsrecord_only atcreate; recordonly has no bankposting/income and cannot become fundedBGcollateral. Partial principalrelease/actualinterest/explicitloss; actualcash=principal+interest−loss, principalnotexpense. Activecollateral coverage validated, lien changes dated/history; release reversal signed linked event, laterreclose supported. Updated existing FDledger gives opening+funding−principalrelease=closingasset, separately cash/interest/loss; no mixing interest with blockedprincipal. Full loss permits zero-cash closure, no invented rate/penalty. Partial releases and event count checks bounded, no silent truncation.
- **FD index bug found/fixed:** initial155reclose503 rolled back because oldunique `(company_id,fd_id,movement_type)` prevented a secondclosure or multiplepartialreleases. Migration installs unique eventID/one-reversal-per-original and uniqueFDinterest-per-cashevent FIRST, then removes only exact known obsoleteindex; no financial documents deleted. Movement output now deterministically sorted. Original failedcommand/result retained; newattemptkey recorded before retry; reclose200 and identical successfulreplay verified. Fundedprincipalremaining0 with4events. UI record-onlyFD30c549a4-9378-4c2d-ba8f-9b683b511797 CLOSED; no bankeffects.
- **Salary advance recovery/refund:** dated negative settlements restore advanceasset+salarypayable while grosscost and cash unchanged. Original salary entitlement remains for combinedparty ledger; only explicit cash payouts/refunds movebank. Refundreversal posts opposite original-bankcash once, excluded fromordinaryexpense. Duplicatecontra prevented; mixedsite/crossmodule authority verified. Fixture156: advance30/gross100/recovery20/payout80→bank890; recoveryreverse→advance30/salarydue20/samecash; payout20/refund30→bank900,bothdue0; refundreverse/re-refund→bank900again. No statutory tax/deduction rules invented.
- **Loans:** dated drawdown contra uses originalbank; dependentrepayments prevent unsafe reversal. Repaymentreverse then drawreverse yields0principal/net0cash, then close. Existing principal/interest formulas unchanged. Legacy correction without reviewed source explicitlyunresolved, not silently migrated. **Found/fixed legacyinterest site leak** during independentFDprofit check: V2query scoped butlegacylookup/count omittedsite. Applysameexplicit sitefilter tolegacyparent; unallocatedlegacycost stayscompany-level, no arbitrarysiteallocation. RegressionA10/B20/unallocated30→A10/B20/both30/company60/empty0/foreign0 withcrosscompanytraps. Cacheversion157.
- **Equipment:** explicit dated assignments; source-linked expense stores equipment/assignment/site snapshot. Wrongdate/site/foreign refs denied, conflicting/backdated assignment cannot redistribute existing charges, future/current-state ambiguity rejected. Sourcehistory/current-site list scoped. Expense selector + master assignment/history controls onexisting screens. Fixture156: charge25SiteA then30SiteB after reassignment→totalcost55/bank945 from1000; original25 remainsA. No depreciation/rentalmarketplace/inventedhours added. Existing vehiclefuel/material/retainedreceipt correction regressions rerun, not rebuilt.
- **P2:** gross20000−withheldcommission15000=net5000 and Office attribution unchanged. Existing financialclosure is NOT commercial-sourcevalidation; explicitsource_unresolved UI/API. Newdeals/newcollections remain409 until genuine underlyingsource workflowvalidated; no fictionalinvoice expansion. Supported correction is ONLY dated cancellation of a single matching originaluncollectedcommissionposting; originalpositive kept, exactnegativecontra datedbycorrectionreason, anyreceipt/collectedcash blocks. Still source_unresolved aftercancel. Old no-body cancellation blocked. P2helper misuse (Request dependency called asservicechecker) investigated/fixed to `check(user,'p2_manage')`, verified withoutauthproviderchanges.
- **Income/cost/report inputs:** canonicalactualFDinterest now reads `fd_income` includingdatedcontras (previousreader omitted it); explicitFDprincipalloss is separate noncashcost. Frozen155FD: cashreturned101, actualinterest2, loss1, netprofit1, principal0; dedicatedsite no unrelatedinterest. Same155bank also has net-zero loanstory, final1001 (not standalone1000loanclosing). Public FDledger andfinancialsummary +bank reconcile; broadreportcatalogue notcertified. CompanyInsights/CurrentStatus formulas notredesigned; sourceinput corrections are separate and intentional.
- **Warnings:** missing/duplicate/inconsistent counts distinct fromrestricted/unresolved; refund/reversal cash andFDinterest per-eventlinks included, equipment charge assignmentreferences checked, legacyloans markedsourceunresolved forunsupportedcorrections. Complete-set checks notfirst50preview; no financialautofix. NewFD/expense/masters/P2 UI retains SitePe styling. Mobileoverflowroot cause was global `[data-testid*="modal"]` stylingtitles/body as95vw; removedonlybroadselector. Actual155record-onlyclosure andcorrection UI verified1920x800/390x844 withnooverflow, history/Escape/resize; latestbuild157served andready200.
- **Regression integrity/cleanup:** oldrouteinventory assertion intentionally650 withnewreviewedroute;142FD/BGsourcefixture now selects actor-authorizedsite instead ofarbitraryfirsttenantrow afterindexchange (no permissionbroadening). OldP2isolatedfixture now suppliesexplicitdate/reason andtestsMayoriginal/Juncontra. No moneyexpectations changed to matchresponses. Employee role/directgrants0, assignedsitesempty restored; isolatedTEST157fixtures0 andwarningdiagnostic0confirmed. No newauthaccounts/secrets orproductionchanges. Prior151duplicate diagnosticpayrolls remainexplicitlydocumented distincttrials; no blanket operationalcleanup orhiddenreportcompensation.
- **Next:** externally unresolved genuineP2source/unsupportedlegacyopening evidence stayspending; not everyhistorical row manuallyaudited. Expand only evidenced remaining sourceexceptions, notclaim allERPcomplete. Phase2 reportcatalogue reconciliation needsseparatescope; Phase3 measured2000activeusers unverified. Private storage/off-serverbackups INACTIVE; SiteLifecycle/CEOdashboard deferred. Usefulnextenhancement: warning→exactauthorized mismatchedposting navigation.

### Historical checkpoint — 2026-10-26, bounded source reconciliation151–154
- **Scope/authority:** `/app/plan/RECONCILIATION_151.md`; original APP_DEVELOPMENT_GUIDE, APP_BUILDER_GUIDE, PHASE_B_NATIVE_P2_AMENDMENT, CONNECTED_AUDIT_116, ERP_AUDIT_MASTER. This is bounded proof, NOT every ERP entry/family/20downstream consumers audited. Custom Company Insights/Current Status formulas/screens were not rewritten. Original largest-remainder payroll rounding and bank ledger algorithms unchanged; no auth/production/secret changes.
- **Missing linked-posting warnings implemented:** `global_audit/{link_checks,expectations,effects}.py`, response schema in `routers/global_audit.py`, `LinkReconciliation.jsx`. Read-only source expectations for material receipt/converted invoice, recorded payroll payout/recovery and cash mirrors, V2loan cash mirrors, advance disbursement/settlement, FD closure, receipt event mirrors, historical P2 netcollections/commission contra. Completeness checks use complete linked sets, not50-row previews; duplicate/wrong-amount/date/identity/tenant mirrors detected. Restricted checks reveal no hidden amounts/counts/IDs. Genuine unpaid dues and service-only bills are not missing payments/stock. Unsupported/deleted contracts explicitly not_evaluated. No form, extra entry, automatic repair or data mutation.
- **Payroll/report fixes:** removed profit_engine's stale current-staff allocation/cash override; use canonical immutable V2gross accrued salary/site costs, preserving explicitly labelled legacy cash fallback. Use existing source-classified `non_supplier_cash_cost`, scoped interest and receipt-related overhead instead of duplicate settlement cash. Salary KPI/cost helper now also honors all-allocation-sites record visibility; owner selected-site attribution remains intact. Scope cacheversion151 avoids old report payloads. P2 Effects source access uses office_site_id.
- **Budget corrections:** new `budget_actuals.py` clamps selected month inclDecember/firstday/future; today's cash cannot leak into past/future months. Live source actuals refresh on read without changing manual overrides. Budget SALARY REMAINS CASH BASIS, intentionally not payroll accrual. Original site/company planning rows preserved; API/UI disclose overlaps and label planning-row total, not consolidated expense. P2 Amount Sent explicitly unavailable from source instead of summing nonexistent `amount` asfake0 or inventing gross-value cash. DB exceptions no longer silently hidden. Category-name filter corrected.
- **Historical P2 only:** `p2_reconciliation.commission_cost` reads original Officecommission posting plus linked negativecontra; absent legacy mirror uses explicit labelled fallback, cancelled fallback0. No deal creation/source migration/paper-invoice workflow expansion. Frozen JO2026 gross20000−withheldcommission15000=net5000, actualreceipt5000/closed; Officecost15000/execution-site0, bankcredit5000once. Original source/receipt/commission/payment/reversal snapshots unchanged. A new lawful underlying source/write contract remains outstanding; existing rows do not certify commercial/tax correctness.
- **Important TEST SETUP variance preserved:** agent152 read paginated parties under incorrect `.parties` instead of `.data`, ran setup twice and produced TWO distinct labelled PHAUD151 business staff/slips, each gross100.01 paid40Jan+60.01Feb. Main independently traced both exact sources; bank920Jan/799.98Feb is correct (not duplicate native+mirror expense). Original plan incorrectly assumedSiteA gets tie paise; actual established site-ID tie break givesA50.00/B50.01 each. NO bank/rounding algorithms or real entries changed to satisfy false failures. Original failing152report/XML/manifest retained; full IDs, fixed independent equations and discrepancy in `/app/memory/PHAUD151_EVIDENCE_AMENDMENT.md`. Both diagnostic payrolls settled0due; Januarycostcombined200.02, SiteA100/SiteB100.02; Februarycost0; budgetcash80Jan/120.02Feb. Do not claim the original clean single-staff960/899.99scenario was achieved. Setup helper now respects completed frozen IDs, correct pagination and ambiguity checks. No new auth accounts.
- **Real source tests:** source/slip/native+main payments, exact bank periods, staff ledger, sitecost, canonical profit, Effects, V2audit/CSV, real RBAC126 A-only exclusion/A+B inclusion, actual staff allocation edit/restore with immutable oldslip costs, source snapshots, budget period/manualoverride preservation. Public business APIs not mocked. Main direct `calculate_profit` independent check: dedicated sites Januarysalary/totalexpense200.02 andnet−200.02; Februarysalary/expense/net0; nonsuppliercashcost0 both. An initial probe of dormant/unmounted profit-settings/reconciliation404 and wrong helper import was a verification-target mistake, not a live application endpoint regression; no dormant route mounted.
- **Final regression:** `/app/test_reports/pytest/iteration154_full_final.xml`: **176passed,11explicit opt-in skips,0failures/errors**,144.11s; compile/criticalruff passed; latest UI build151served externally. Skips9older source-write setups,1staff-edit rerun (actually executed152),1diagnostic-warning fixturecreation (actually executed153/154). Targeted rerun154:18passed2skips. Reports151/152/153 retained; final summary154. Business APIs REAL; **MOCKED only historical controlled rollback/fault injection**, not financial integrations. Synthetic corrupt warning/link fixtures are isolated test data, not real business stories.
- **UI proof/cleanup:** real missing-payout warning shows Recorded10/Linked0 without input/repair; history/resize/Escape verified. Agent153 genericSPAN overflow note was not reproduced by main154 actual warning-state capture: exact1920x800 and390x844 bothOVERFLOW[], no speculativeCSS/auth changes. Budget note and planning total visible at both widths. Temporary TEST153-WARNING fixture removed by exactcompany+ID and absence confirmed; temporary P2fixtures0. Employee role/direct grants0 and assignedsitesempty restored. Two diagnostic payroll sources retained with audit trail; no source deletion/reversal to hide setup error.
- **Current P0/P1 next:** do not universally close wholeERP: remaining originating families (equipment/deposits/legacy writes), broader20-location/report consumer comparisons, explicit cash-vs-cost reconciling bridges and genuine lawful P2source-write contract/migration still require feature-first tests. Extend warning expectations only from documented automatic-posting contracts, not arbitrary dues. P2/future:2000-user capacity unverified; private storage/off-server backups INACTIVE; Site Lifecycle/CEOdashboard deferred. Enhancement candidate: warning→direct authorized mismatched source/mirror navigation, with no auto-repair/data entry.

### Historical checkpoint — 2026-10-26, scoped access + source effects139–150
- **Latest user request:** “Complete kro yaar” — finish legacy explicit controls and scoped payroll/report queries, then remaining source journeys/history/reports; clarify whether source→effects→history requires additional operator input. Answer: **NO extra entry**; the read-only feature uses existing records and recorded mutations.
- **Implemented:** replaced temporary blanket site-restricted payroll and `/api/reports/*` blocks with allocation/source-scoped queries, scope-versioned caches and matching export authority. Staff/slips/payments/summary/ledgers/pickers/months/reports/CSV obey tenant+all-allocated-site visibility. Wrong explicit sites403; authorized empty scopes200. Native legacy salary validates site, bank and dates. Staff with salary history cannot be physically deleted. Legacy/comprehensive report reads scope before grouping; linked sources use validated reference fields, no company bank opening is mislabeled as site balance. Comprehensive Excel/PDF/CSV exports serialize the actual scoped report payload instead of placeholders. Active catalog59+9legacy; old budget-variance endpoint explicitly retired, not a missing report to fabricate.
- **Explicit UI actions:** removed text/icon/MutationObserver inference. Frozen `controlPolicyManifest.json` binds **1660 unique source/event identities across1708 occurrences** at build time through `explicit-access-plugin.cjs`/`ScopedControl.jsx`, including native clicks, form submit, Enter/blur/change handlers. Unknown commands fail build until reviewed. Navigation checks real destinations. Dynamic form/source permissions and independent create/edit/approve/convert/export remain explicit. Latest same-file mutation scan contains only a local `Set.delete` false-positive, not an API write. Counts are control inventory, NOT proof of every business journey.
- **Additional exposed bugs fixed:** salary Payroll Run shortcut requirescreate; BG Close requiresedit, AddCharge requirescreate on opener/form/submit; wallet toggle edit; saved-filter create/Enter/delete and widget customization have specific grants. BG read list is independent of optional forbidden bank-selector requests. Budget zero rows are usable real planning rows; its read/edit/recalculate/category APIs enforce assigned-site scope, finite nonnegative inputs, and company-wide category rules. Recalculate nowedit. No financial budget values were changed in UI tests. Budget financial category/overlap definitions still need their originating-family canonical audit; this checkpoint certifies access/usability, not all budget arithmetic.
- **Automatic source→effects→history delivered:** reviewed new `/api/global-audit/effects` (registry now**649** method/template identities,0unreviewed) requires `audit.history.view` AND exact source view/site access. Cross-module groups redact rows/IDs without target-view permission. Actual source references were checked against stored schema/services (bill/challan stock+payments; payroll payments/recoveries; loans/draws/rates/corrections; receipt settlements/cash mirrors; stock returns/transfers; FD/BG/P2/advance links). Records without an effects contract explicitly showhistory-only. No invented totals, posting, balance or assertion that “no links” proves complete downstream effects. First50 linked rows clearly flagged; groups may represent the same cash event and must not be summed. Existing detail-route button plus loan, salary, FD/BG affordances added. History uses actual source authorization, including deleted audit snapshots and salary rows without top-level site_id.
- **Responsive/accessibility fixes verified:** shared ResponsiveTable renders ONLY current desktop/mobile variant (unique action IDs), keeps hooks stable through empty/nonempty results, and supports keyboard row expansion. ReportModal moved to the existing Radix portal/focus/Escape system; it no longer inherits transformed-card fixed positioning. Budget table adapts to390px. Dialog description IDs are valid/no missing-description warnings. History overlay lives above rows, so orientation/breakpoint changes do not close it; route/access-scope changes dismiss it safely. Final browser proof150:1920x800+390x844, no overflow, actual two-event create/close history, Escape, unique table actions, resize persistence.
- **Final verification:** independent reports139,140,142,143,144,145,148 plus main targeted browser closure147/149/150. Full real financial/access regression **157 passed,10 skipped,2 dependency warnings,0 failures/errors**,213.81s (`test_reports/pytest/iteration149_full.xml`). Skips include deliberate write-setup avoidance and missing real mixed-staff scope fixture, not silently certified journeys. Final frontend build150 passed. Real A→B→A nonempty report/cache and extracted XLSX contents exclude forbidden bills; owner explicit scope matches limited actor. Correct PHAUD122 `period_interest_cost` is38.50 at its own assigned site/date window; earlier144 checked wrong site/cash metric, so NO loan maths was changed to satisfy that test.
- **Preview environment correction:** actual frontend supervisor runs `node scripts/static_server.mjs` serving `/app/frontend/build`, NOT CRA hot reload. Always run `yarn build` after frontend changes and confirm external index references the new `asset-manifest.json` bundle before browser testing. Do not “fix” this with cache clearing, auth broadening or port/service config edits. Earlier BG failures143–145 tested stale bundles; a speculative auth-alias RCA was disproved by actual catalog aliases. Request manager/auth limits were NOT changed.
- **Fixture hygiene:** existing employee RBAC126 role/direct-grant collections AND site assignments restoredempty. Temporary personal filter deleted. PHAUD144/145/146/147 zero-charge BG journeys all **CLOSED**, no linkedFD/charges/payment expense created, bank9990 and active liabilities restored. Several attempts were partial (response-envelope selector, duplicate hidden layouts, then modal overflow); evidence retained, not markedpass. Final147 proved ACTIVE create-vs-edit matrix on both widths before close;148/150 verified corrected modal layout on real retained records/unsaved forms. No reopening/deleting historical sources, no production reset, no new auth accounts/tokens stored.
- **Honesty/next priorities:** this closes the implemented control/scoped-payroll+legacy-report replacement and delivered drilldown slice, NOT whole-ERP source correctness. Continue remaining originating-family contracts and full handler/object/site coverage module-by-module; verify a real mixed-site payroll journey and nonempty P2 effects when its source-to-close contract is next. Canonical report/category totals and additional record affordances outside registered contracts remainP1. **2000-user capacity unverified; private object storage/off-server backups inactive; Site Lifecycle/CEO dashboard backlog.** Business APIs real; **MOCKED only controlled fault/rollback injection** in historical regression, not business integrations.
- Detailed scope: `/app/plan/SCOPED_ACCESS_139.md`; final evidence `/app/test_reports/iteration150_main_final.json`; fixture manifest `/app/test_reports/phaud146_147_permissions_manifest.json`.

### Historical checkpoint — 2026-10-26, permission coverage136–138
- **Architecture unchanged:** React/FastAPI/Motor, existing phone+company-code login, business-command journal and global mutation audit. No new auth provider/accounts, no production changes, no secrets/environment edits. Auth integration guidance consulted before authorization changes; authentication itself preserved.
- **Exact route boundaries:**648 method/template+endpoint identities frozen in `backend/access_control/route_policies.json`; `rules.py` isolates unknown/new endpoints into unassignable unreviewed keys so existing roles/public paths cannot silently grant them. Super Admin stays unrestricted. This is a registration inventory, NOT handler-by-handler whole-ERP certification.
- **Semantic fixes:** checking/open uses checking.view; challan conversion gets challan.convert; salary lock approve/unlock edit; loan rate-change edit; cash-expense review approve; transfer quick-complete approve. Real health routes readyz/livez explicitly publicGET. Report exports require matching source-view as well as export grants.
- **Data-scope hardening:** salary lock/unlock validates tenant+all allocation sites before mutation; salaryCSV is scoped, requires view+export, rejects unauthorized sites and >5000-row silent truncation. Legacy `/api/reports/*` and unreviewed old payroll handlers **fail closed for site-restricted actors** until their scoped implementation is complete. Validated salary payout, lock/unlock and filtered export remain available. Company-wide authorized actors retain old views. Do not describe this containment as completed payroll/report functionality for restricted actors.
- **Frontend:** explicit `pagePolicies.js` now maps mounted company routes to backend resources, removing legacy_access blanket bypass; navigation uses same policies. Corrected FD/BG, stock-count, source reports, market/audit/settings paths. Selected financial buttons render only for exact permissions through context/controlPolicies, including portals; source report Apply stays visible to view-only users. Unknown URLs show explicit unavailable state rather than misleading dashboard redirect. Existing DOM heuristics still handle UNMIGRATED legacy controls: full per-button rollout remainsP0.
- **Independent acceptance:** `/app/test_reports/iteration_136.json`,137,138 verify denial/grant/revoke, create-vs-approve/edit/convert isolation, source-export coupling, real foreign/same-company wrong-site salary source denials with unchanged source/audit, permitted salaryCSV amounts and inaccessible-source exclusion. Desktop1920x800/mobile390x844: FD/salary denied actions absent, exact create-vs-edit V2loan actions/dialog saves, report filters/export, unknown route, normal mobile sidebar interactions pass. No remaining defect in this tested slice.
- **Deterministic journey:** existing salary fixtures reused. Exactly one `PHAUD138 Permission Loan Limit` (limit100,drawdown basis,rate0) created→UI role matrix→closed via UI dated2029-04-01 with zero principal/interest/cash effects. Bank before/after opening10000,closing9990. Frozen IDs/evidence in `/app/test_reports/phaud138_permissions_manifest.json`; never reopen/recreate it on reruns. RBAC126 existing employee grants/roles/sites restored empty.
- **Final broad regression:** main foreground run **141 passed,9 intentional setup skips,2 dependency warnings in146.82s** (`test_reports/pytest/iteration138_full_paced.xml`), including original financial bundle plus135/136/137; builds and Python compile pass. Earlier full attempt timed out, then legacy actor batch hit login429. Root was unpaced test actor logins; TEST-ONLY helper now serializes/cache-reuses and paces logins9.2s. Actual auth limits and financial expected values unchanged. Prior failed logs preserved. Application APIs real; **MOCKED only controlled fault/rollback injection** in historical tests, not business integration results.
- **Honest remaining coverage:** static JSX inventory `permission_controls_138.json` counts1468 openings,657 missing direct selector attributes,12 direct permission attributes plus mapped/parent controls; library wrappers included, not a security-bypass count. NextP0: finish explicit action gates/native controls and record history module-by-module, scope old payroll/report handlers instead of broad containment. Mixed-site salary business journey remains unverified; no fabricated payroll fixture was added. NextP1: remaining originating families/deep reconciliation, then canonical reports. P2: capacity and secure private storage/backups remain unverified/inactive, Site Lifecycle/CEO dashboard later. No whole-ERP or2000-user claim.
- Details and reproducible fixture contract: `/app/plan/PERMISSION_COVERAGE_136.md`, `/app/plan/PERMISSION_FIXTURE_138.md`. Product improvement candidate: per-entry source→effects→permission/history drilldown after currentP0 closure.

### Verified Phase 1 fixes and Phase 2 start — 2026-10-26
- Corrected inventory-transfer alias to canonical scoped/paginated lifecycle. Fixed actual dashboard `/api/kpi/pack` internal-voucher exclusion, actor/site cache boundary and date-scoped activity. JO January222380/October0/all-time222380 are external purchases; original internal ₹8000 source/evidence preserved. Scope amendment: `PHASE1_INTERNAL_TRANSFER_SCOPE.md`.
- Fixed direct material→service edits leaving stale receipt rows; preserve movement identity but zero items/value. Mixed material/service bill receipt now uses tracked-material carrying value, not whole invoice total; shared create/edit receipt sync.
- Mobile dashboard real1920x800/390x844 screenshots passed with no right overflow; mobile main client/scroll390/390. Actual payment save, partial transfer receipt/source return and consumption return verified by iteration112.
- Iteration113 **27/27 backend passed**: connected suite7, historical/source regressions16, command rollback/idempotency4. Actual advance300→challan1000→conversion→allocation300→payments200+500 leaves supplier0, bank9000 from10000, stock10/value1000; Feb opening700 then closing0. Rollback-failure/uncertain-ack proofs use **MOCKED injected failures**, not mocked application integrations. Standalone compensation is not native ACID or capacity proof.
- Test harness now explicit WRITE_SETUP=1 for isolated write runs; use WRITE_SETUP=0 for verification. Original failed manifest preserved with SHA256; PH1V113R2 is latest completed fixture, not a deletion of earlier diagnostic evidence. Restored real actor sessions instead of tester's owner aliases.
- Phase2 **first slice verified**: generic payment form previously treated loan principal as interest and allowed salary-source mismatch/overpayment. Now generic source-linked payments call the native salary/loan command (`payment_sources.py`, `linked_payments.py`); native salary-v2/loans-v2 writes share the save journal and browser intent-key protections. Full Phase2 and Phase3 are NOT complete.

### Phase 2 first-slice acceptance and final checkpoint — 2026-10-26
- Generic loan repayments require source + explicit principal/interest splits; generic salary payouts require a linked slip. Party/type/site/bank identity and overpayment guards run before posting. Both sources at once, supplier allocation mixed into salary/loan, missing source and wrong source identity fail closed. Main/native payment reverse pointers and audits are preserved; bank/cash posts once. Old duplicate source-write branches removed.
- Loan principal reduces only by principal; paid interest comes from actual payment allocations, not schedule buckets. Detail and list show the same paid interest. Unapplied interest is exposed separately; full interest-credit/accrual lifecycle remains part of remaining Phase2 work. Loan GET/detail/schedule no longer generate/update schedules; explicit POST `/{loan_id}/schedule/refresh` is journal-protected.
- Salary canonical balance comes from source payment rows; equal legitimate instalments allowed with distinct intents, replay same intent protected. Native response includes main payment pointer. Largest-remainder paise split conserves salary cost; remaining ₹0.01 stays partial, not paid. Wrong or incomplete staff-party/site setup fails safely instead of silently dropping cash/cost effects.
- Payment UI exposes principal/interest inputs and computed total, inline rejection, resets stale source when switching type, and auto-selects correct loan/slip site. Fixed missing site projection in `/api/loans-v2/by-party/{party_id}` (root cause of iteration115 UI failure); lookup returns original site and `payment_site_id` (office fallback where relevant). Loan list/lookup respect site scope; lender lookups stay tenant-scoped.
- Iteration115 initial acceptance: **9/9 Phase2 backend tests passed**; real loan split saves at1920x800 and390x844 with source/bank verification; salary overpay inline error and stale-link clearing proven. Remaining autosite failure corrected by main and independently retested at both exact widths: loan auto-site, salary replaces deliberately wrong site, split1000+100=1100, overflow empty. Screenshot log `/root/.emergent/automation_output/20261026_063649_3c502933b3e7/console_20261026_063649.log`.
- FINAL combined rerun: `/app/test_reports/pytest/iteration115_main_final_readonly.xml` **32 passed, 8 intentionally skipped**, zero failures. Includes preserved Phase A/B/C, Phase1 saved sources, Phase2 exact salary balances990/700/989.99; loan outstanding3400/2800/2000; interest150/20/0; bank1650 vs cash0; bidirectional mirrors; site-source lookup and canonical list/detail consistency. Eight opt-in mutation tests were not repeated to avoid duplicate fixtures; initial mutation evidence above remains separate (do not sum counts into a unique coverage claim).
- Test-integrity fixes: real in-memory actor sessions reused with bounded pacing, no owner impersonation aliases and no auth weakening/token persistence. Testers initially accepted404/405 in a saved-record verifier; main tightened this to actual DB identity existence + exact200 supported API details + independent financial expectations. Latest Phase2 manifest: `/app/test_reports/phase2_linked/phase2v114_manifest.iter115.json`; **WRITE_SETUP=0** is mandatory for routine reruns. No credentials created/changed.
- Frontend build succeeded (`phase2_payment_sources_build.log`), Python compile/ruff passed. Tests include **MOCKED fault injections** for rollback/uncertain acknowledgements and summary-trust stubs; public business APIs/integrations are NOT mocked. No production rollout or infrastructure load certification was performed.

### Latest deep-audit implementation checkpoint — 2026-10-26 (iterations116–119)
- Audit identified real source-flow gaps rather than inferring correctness from existing report names: detached staff advances/recovery, salary net/payment counted as cost, missing FD closure bank credit, unrestricted wallet overdrafts, unbounded cash history and P2 cancellation erasing source evidence. Impact register maps20 surfaces per family with explicit no-effect rules; scope is not a formal security audit or whole-ERP certification.
- Staff advances: native and generic Payments entry now share `staff_advance_service.py`, validated site/staff/bank/dates, one linked payment; explicit cash/bank refund or salary recovery, no free-form/excess settlement. Legacy unlinked advances fail closed for reviewed reconciliation. `staff_advance_settlements` stores source identities/date/audit; recovery no extra cash, refunds signed cash contra not income. Read paths bounded/cursor + aggregate totals in `staff_advance_reads.py`.
- Payroll: `payroll_recoveries.py` binds actual outstanding advances to month-end recovery; additions beyond sources blocked. New V2 gross accrued cost separate from net salary payable/cash. Checked edits require reason, before-image/revision and rechecking; paid salary cannot be reduced below payouts; original cost allocations preserved. Native payout cannot predate its new V2 payroll. Exact-paisee cost conservation retained. UI bank selection fixed to real `accounts` response, native salary forms now require bank/slip rather than disconnected optional advances; mobile cards replace overflowing tables.
- `staff_financials.py` / `payroll_summary.py`: shared staff ledger/cost/AS-OF dues; January dues no longer consume February cash. Staff-specific summary filters avoid combining unrelated test staff. Legacy namedAdvanceRecovery added back to entitlement before subtracting original advance (fixed Deepak3000 double counting, preserved JO expected65200). Historical legacy salary cost remains explicitly labelled cash basis, not silently migrated. Ledger export fails closed on incomplete preview rather than exporting truncated rows as full history. Report catalogue redesign still pending.
- FD/BG: `fd_lifecycle.py`, FD source→active guarantee guard→release→closure creates one `fd_cash_movements` bank receipt principal+actual interest and interest-only income. Original FD active account/site/date/number checks; duplicate close prevented, bank principal never profit. Signed cash source included by `bank_ledger.py`; FD/BG mutations journal-protected. Principal-loss/penalty closure remains fail-closed pending explicit loss/reconciliation flow.
- Cash: `wallet_sources.py` uses authoritative aggregate entries and daily future-prefix availability. Admin cannot overdraw or spend future funding / consume cash already committed to later payments. Wallet/site/party identity, precision/dates, cash-only expense guards; funding/paired transfers not cost. Opening amount/ownership immutable; nonzero wallet cannot deactivate. `wallet_ledger.py` gives period opening/movement/closing and stable page balances without loading full history into Python. `/api/roznamcha` journal protection covers paired entries, expenses, adjustments and audit.
- Inactive-wallet UI defect discovered during actual testing: setup previously requested active-only wallets, making reactivation impossible. Added explicit include_inactive list query for setup; controls now surface state. Transfer UI stacks on390px; hidden Radix form mirrors cannot overflow grid. Desktop and mobile money submissions verified, not only component presence.
- Shared `ServerSelect` bug fixed: dropdown outside Radix Dialog inherited pointer-events:none/focus trap. Portal now stays inside modal when needed, receives actual keyboard input; selection-outside-first-page no longer triggers an infinite request loop. Real keyboard typing verified by iteration118. Changed frontend calls use configured REACT_APP_BACKEND_URL.
- P2 only **defensive evidence preservation**: cannot cancel a received deal; unreceived cancellation preserves original expense plus source-linked contra, never deletes history. Legacy module wording/purpose needs a lawful underlying-source contract before any expansion; no new paper-invoice/commission workflow is approved. Earlier tester mistakenly exercised public P2 diagnostic creates; these are not proof of business validity. Preserve audit; do not repeat them—tests now use isolated record-preservation fixtures only.

### Concrete closed stories and acceptance
- PHAUD116 staff: bank10000 → advance600 → payrollcost1100/recovery400/net700 → payout700 → refund200 => bank8900, advance0, salary0, partyledger0. January ledgerclosing500 carries toFebruary; January advance200; January unpaid salary700 excludes February payment.
- PHAUD116 FD: bank5000 → FD2000 → BGcharge50 → active-lien guard → BG release → FD principal2000+interest100 => bank5050; sourceincome100, chargecost50, one closurecash2100. Fault-injected blocked-lien and close rollback tests label **MOCKED failures**, not mocked public APIs.
- PHAUD117 actual UI branch completed at1920x800 and390x844: configured base220+10%HRA=gross242; advance40/recovery20; payouts100+100+22; bankrefund20 => bank758, salary/advance/party balances0, cost242. Original tester arithmetic was wrong and preserved; correction before remaining UI writes documented in `memory/PHAUD117_EVIDENCE_CORRECTION.md`. Generic/native cash10 test branches both fully refunded; no silent expectation change or source deletion.
- PHAUD119 cash: Aopening1000/B0 → transfer1000 → Bexpense400 → return600 => A600/B0, companycash600, cost400. Real desktop additional A→B100May06 and mobile B→A100May07 round-trip (IDs in manifest) conserved same final totals; B inactive only at zero and remains visible for reactivation. UI console/screenshots `/root/.emergent/automation_output/20261026_090930_51502266b795/` show both200 responses and **OVERFLOW []** at both exact viewports.
- FINAL AFTER UI: `/app/test_reports/pytest/iteration119_main_final_bundle.xml` **58 passed,9 intentionally skipped,0 errors/failures** (26.45s). Nine mutation/setup tests skipped to avoid new duplicate financial records; earlier actual setup/UI evidence separate. This includes historical A/B/C, Phase1, prior Phase2 and new stories plus rollback tests. No additive/blanket percentage of whole ERP coverage.
- Test harness corrected: async Motor tests share session loop (previous module/function loop caused event-loop-closed failures); wallet fault hook patches `JournalCollection.raw.name` not nonexistent `.collection.name`, uses real command_handler. Controlled failure on second transfer side now proves both sides/counters/audit rolled back, source balances restored, lock released. Isolated T119 test-only records left by failed probes were removed by exact company+wallet IDs after verifying no actual company/user; no business collections dropped or customer data deleted.
- No permanent login accounts or credentials created/changed. Fault tests no longer insert temporary authentication users; in-memory actor only. All persistent story records live in preview XX0000; JO2026 remains verify-only. No production deployment/mutation.

### Scale evidence / unresolved infrastructure (not certification)
- Added compound indexes for staff recovery/cursors, settlement links, salary source balances, FD unique closure/bank movement and wallet dated entries. Reused existing equivalent salary index name; no destructive index replacement. Actual staff cursor explain now LIMIT→FETCH→IXSCAN on `advance_staff_cursor`, no blocking SORT,3 keys/3 docs examined for3 rows (small fixture only).
- Old unbounded payrollhome/cashbalance/ledger downloads replaced with bounded responses + server aggregates. This does not establish every API is bounded or that large date-range window aggregations meet a latency SLA. Keep date scopes/count limits and audit remaining paths.
- Previous20 paced reads and tiny-fixture explain are **NOT a2000-user benchmark**. Current per-company serialized save journal/read fences are an identified throughput limitation. Need native transaction-capable topology and deliberate per-entity conflict/outbox design plus measured p50/p95/p99, errors and recovery under an authorized workload before capacity claims. Do not remove locks to fake throughput.
- Millions-of-photo storage, private thumbnail/download throughput and off-server backups remain BLOCKED/INACTIVE pending runtime storage configuration; do not report uploads/backups successful. No gateway-challenged load ramp repeated, no storage secrets re-requested from sleeping user.

### Further deep review and retained-work-bill journey — 2026-10-26 (120–121)
- Latest user direction reaffirmed: study every feature's intent/algorithm/connections before execution; no new approval/questions. Created reproducible static `backend/tools/map_business_effects.py` and `/app/plan/feature_effect_graph.json` (625 declared routes,95 collections,71 manual-review candidates after changes). This is a navigation index with documented dynamic/nested-prefix limitations, not proof625 routes were audited. Manual status register `/app/plan/FEATURE_REVIEW_STATUS_121.md` separates indexed/traced/journey-verified/pending.
- Before implementation wrote `/app/plan/RETAINED_BILL_CONTRACT_120.md`: Ggross, Rretention, Wwithholding, Pallocatedcash, Ldatedrelease, Ttaxremittance. Supplier liability=G-W-P; held=R-L; released payable=G-W-R+L-P; taxdue=W-T. Release is no cash/cost; withholding remittance is bank cash but no supplier payment or extra cost. No guessed tax rates/jurisdiction.
- New modular source services `bill_settlement_core.py`, `bill_settlement_events.py`, `trade_ledger.py` and nested `routers/bill_settlements.py`. BillRequest adds explicit withholding; retention stored regardless oldfeatureflag; version2 fields validated for supplier/labour/labour_contractor/subcontractor. Existing legacy invoices require reviewed save before retention release. New payments for these parties marked liability_settlement, not a second expense; historical legacy cost behavior is not silently migrated.
- Partial retention releases and full unused-release contras, explicit bank/reference withholding remittances, readonly positions with as_of, original audit/source IDs; checked invoice required for release/remit, actions reset checking. Source-aware bill edit protection prevents rewriting allocated/released/remitted terms. Dated database prefix calculations prevent future release funding older payments or a backdated contra invalidating historical allocated cash.
- As-of allocations now retain original payment until the actual contra's effective date. Current flags no longer erase historical allocation. New bill position, party ledger/period opening, outstanding and existing canonical profit agree on withholding and no double-counted cash cost. Canonical salary cost now respects site scope in profit decomposition. New source indexes cover tenant+bill+date, unique release contra, bank remittance reference and bank cash date.
- New bill UI exposes retention/tax inputs; invoice settlement panel shows8 source amounts, dated history, partial release/reverse/remit controls, actual check state and fully-settled status. Linked Pay opens the existing payment form with correct bill/party/site/amount and effective date; broader trade party types supported. Existing supplier-allocation controls use released payable rather than gross outstanding. Bill form mobile negative-margin overflow removed; realdesktop1920x800/mobile390x844 acceptance in iteration120 passed with no overflow.
- Closed PHAUD120: bank10000, advance200, gross service invoice1000/retention100/withholding20; allocate advance thenpay300+380 => bank9120, partydue100/held100/tax20; release40/pay40 and release60/pay60, remit20 => bank9000, party0/retention0/tax0, cost1000, stock0. January partyclosing780 carries intoFebruary. No extra unclosed public financial variant. Prior failed negative1-payment probes preserved with explicit API contra; not deleted or treated as successful flow.
- Agent120 discovered critical bug: selecting a non-payable bill silently dropped references and made an unintended advance. Fixed resolver to reject409 if any reference drops or full referenced cash cannot allocate. Explicit allocation mode may intentionally leave an advance; inconsistent reference/explicitIDs400. Agent121 verified realPOST409 with **no new payment, no counter increment, unchanged bank9000**.
- Agent121 tests `/app/test_reports/iteration_121.json`: targeted16/16; combined `/app/test_reports/pytest/iteration121_combined.xml` **83total=74passed+9intentionalsetupskips,0failures**. Includes genuine prior historical/financial regressions, retained source/current/as-of/cost/stock assertions, wrong-date/used-release guards, idempotency replay/conflict and actual journal rollback after **MOCKED audit-write failure**. Public APIs not mocked. Readonly test harness no longer rechecks/reverses release history or rewrites frozen manifest as routine setup; source-level negative probes remain controlled.
- No credentials/new login accounts, no storage integration, no deployment, no2000 concurrency proof. Do not claim wholeERP or all15–20 effects for every feature complete. New event preview is bounded latest25 (up to100), exact aggregates independent; full history pagination, tax-remittance reversal/jurisdiction reporting and legacy-source migrations remain explicit work, not hidden success.

### Current next action items (approved order, no new approval question)
- **MISSION126–129 ACCEPTANCE (2026-10-26):** RBAC/core global CRUD history implemented and independently checked: iteration128 targeted12/12 RBAC +1/1 PhaseB; iteration129 desktop1920x800/mobile390x844 actual visibility+keyboardfocus checks passed. Owner UI rolecreate/assign/save, mobile revoke, audit filter/diff and History popup verified. Existing employeeJWT gets403 immediately afterrevoke; fictional employee restored zero roles/directgrants. `test_credentials.md` holds currentexistinglogin. Code supports pluralroles/additivegrants, protectedSuperAdmin, zero newemployee, auto-catalogue, globalbusinessrouteguard, secret-redactedCRUD including softdelete labels, cursorhistory and recovery-safe automatic audit. This is targeted acceptance, NOT manual proof of every ERP page/route/field or 2000-user capacity.
- **Regression evidence:** main full financial suite `pytest/iteration128_financial_full.xml`99passed/9intentional setupskips/0failed. Caught/fixed newaudit wrapper handling Mongo aggregation-update pipelines (stock writes), legacyP2 and export/simple-report permission mapping. Legacy permission strings are preserved exactly, not broadened through alias unions. Initial128 UI report inferredvisibility fromDOMcounts;129 uses actualvisibility+focus. Still added explicit action rendering for project/site and all mastertab controls and in-edit sourcehistory. Maintainability of oldlargeMastersPage remains P2.
- **Test-data integrity:** Earlier UI rehearsals left two20-gross/20-retention/0-net originals and a100-gross125receipt open. Corrected through officialreview+dateddependent/rootreversals; no deletion or expectation rewrites. Current IDs vary byfixture context: use `test_reports/phaud127_receipt_amendment_manifest.json`, never old literalIDs. Original124 gross1000/expense10/fuel5L500/bank9990 restored and regressionconfirmed. SourceUI acceptance is still bounded: continue real fuel issue/return +receiptcheck/settlementverification, then firstloaninterest source-basedreport migration. Do not claim those pausedUIflows complete from APIreversals.
- **USER PRIORITY CHANGE (2026-10-26, mission126 in progress):** Complete tenant RBAC + global CRUD history first, then resume paused125 receipt/fuel UI acceptance and ERP source/report work. Added `plan/RBAC_GLOBAL_AUDIT_126.md`, access_control/catalog/service/guard, global_audit/service, admin routers/pages and fresh request-scoped authorization. New employees zero grants; existing legacy grants preserved until explicit save; protected owner/SuperAdmin guards. 209 hierarchical permission leaves at initial smoke (not completeness proof), every registered business API route has a deny-default policy; explicit existing health/auth/CEO boundaries separate. New `/admin/access-control` and `/admin/audit-logs`; generic source-history toolbar and granular UI metadata/fallback action visibility. Global source mutation adapter records redacted before/after/diff, integrates commit/rollback journal and guards cross-company mutations; audit/caches/counters excluded.
- **126 verification INCOMPLETE:** initial testing agent created fictional RBAC126 Employee in XX0000 via existing signup/approval and updated test_credentials.md; backend12checks=10pass/2fail. Fixed protected-role400→409 ordering and shared-master history wrongly filtered by site; removed unused5minute cache helpers; SiteContext now environment URL. These fixes still need independent retest. Agent timed out before report/UI/full-suite completion; only `pytest/iteration126_rbac_only.xml` exists, no iteration_126.json. Follow-up diagnostics found no active backend deadlock and advised longer/split test deadlines; do NOT repeat its unsubstantiated production-readiness claim. Initial126 test file creates per-run random role/project identifiers and leaves employee grants: MUST repair/freeze fixture discipline and restore employee to zero after verification before finishing.
- **124/125 checkpoint:** receipts+vehiclefuel new sources were APIverified99pass/9skip. UI notaccepted: bankdropdown response mismatch and shared VerifyPopup countdown stopped at29. Both fixes implemented and iteration125buildpassed; userpaused then reprioritized RBAC. Need real desktop/mobile normal-click receipt review/settlement + source-linked fuel return acceptance, not API fallback. Existing PHAUD124 frozen at receipt870+100+20cash990, revenue1000/expense10, fuelpurchase10L1000→issue6L→return1L leaves5L500; bank9990 final. Preserve existing manifests.
- P0 resolved for this slice: Phase1 documentation, connected verification, reported stock/KPI/transfer/UI defects and Phase2 payment-source issues. User hands-on verification remains not yet received; do not claim it occurred.
- P1 NEXT: lawful government receipts→deductions/retention→bank; vehicle/fuel usage→stock/cost. New loan V2 accrued/prepaid core now verified below, but legacy loan reconciliation, unrestricted correction of earlier rates/refunds, drawdown corrections, cash-wallet linkage and every downstream raw-schedule report consumer remain pending. Retained-work-bill core verified above; still handle remittance correction, complete source-history pagination and legacy tax/retention migrations. Other edges: payroll statutory liabilities/employer cost/recovery reversal, FD principal losses/penalties/partial guarantees, cash bank funding/reversals. Completed closed stories are not every edge case.
- P1 AFTER Phase2: Phase3 canonical report definitions/design and reporting/source reconciliations. Do not skip ahead or claim current reports all use the new contracts.
- P1 BLOCKED: secure off-server backups/private attachments (inactive configuration), authorized infrastructure capacity test path/resources (2000 first gate, earlier200000+ stretch both uncertified; preview edge challenge unresolved). P2 legacy commercial source semantics remain on hold for compliant source-model clarification; preserve records, no fake/paper-bill workflow expansion. Do not hammer/bypass preview gateway or re-ask skipped credentials without necessity.
- P2: Site Lifecycle V1 and CEO Performance Dashboard. Suggested enhancement: source-linked reconciliation exception alerts for unmatched/duplicate effects, not another detached dashboard number.

### Loan source lifecycle and mobile acceptance — 2026-10-26 (122–123)
- Wrote algorithm-first `plan/LOAN_INTEREST_CONTRACT_122.md`; corrected initial hypothesis after tracing actual canonical source: old report cost summed active schedules, not actual cash, thus future periods/closure history were wrong for new sources. New `interest_contract_version=2` applies only to newly created loans; old loans are NOT silently migrated. New principal basis explicitly distinguishes borrowing limit/drawdowns from opening debt without invented bank receipt.
- Modular `loan_positions.py` builds dated event balances once for period accrual; `loan_commands.py` records native↔main payment mirrors, dated full payment reversal, prepaid-interest refund, immutable rate events, effective-date overrides and guarded closure. Cost/earned/due/cash/prepaid/principal are separate. Targeted interest stays in its period pool. Principal and interest-cash timeline prefixes reject unfunded/negative balances; refund cannot exceed genuinely prepaid selected pool. No GET posts accrual or rewrites source rows.
- Historical rates/period identities cannot be overwritten by master edits; new master status cannot bypass closure. Corrections before a settled refund/rate event or later committed payments fail closed rather than silently changing settled history. This is a deliberate current restriction, not a fully general backdated correction engine. Interest continues beyond planned tenure while principal remains; old sources retain their previous labelled report basis.
- `loan_interest_cost.py` feeds central `canonical_interest`: new loan cost is earned closing minus opening (including closed loans), not payment or projected schedule amount; V2 site scope applied. Other consumers still reading raw schedules (`other_expenses`, `kpi_drilldown`, `company_insights`, multiple simple/detailed report branches) are **P1 not migrated**. Do not claim all ledgers/reports/15–20 surfaces agree yet.
- Added source-history cursor API, bounded source/list calculation batches, tenant+loan+date indexes, list cursors and explicit response models. Batch overflow returns409 instead of truncating totals; new loan lists bulk-fetch source data rather than N+1 per loan. Selected indexing/bounds are not millions-of-record latency or2000-user certification. Company-wide journal serialization remains the throughput limit; no lock removal or ACID claim.
- New UI: loan basis/site form, dated balances, paise display, bank-aware principal/interest split, refund/reversal/rate/correction/closure forms, historical-date selection, source history and linked payment details. Closed loans remain available in All/Closed; by-party is an active-only repayment picker by design, not a historical lender ledger.
- Initial PHAUD122 had a TEST-EXECUTION VARIANCE: tester selected bank option index1 instead of specified story bank. Original frozen manifest preserved. Earned interest38.50, all loan balances0; actual story bank9900 and another same-company bank credited61.50, rather than planned same-bank9961.50. Company cash delta remains-38.50. Initial closure used API fallback after mobile dialog failure; not counted as UI close proof. See `memory/PHAUD122_EVIDENCE_VARIANCE.md`.
- Iteration123 independently verified **all-UI PHAUD123 closed round-trip**, exact lender/site/bank: limit100/rate0 → draw100 → prepay10 → repay100 → desktop refund10 → mobile close2029-03-04. No API fallback. Bank9900 baseline conserved, principal/earned/unpaid/prepaid0. All source records preserved in existing preview XX0000; no auth accounts/credentials created.
- Mobile root cause fixed: global scroll CSS was replacing dialog centering transforms; malformed hidden-select selector chain was sizing unrelated overflow containers to1px. Removed unsafe broad transforms/selector chain, bounded dialog width, hid closed off-canvas sidebar from focus. Testing agent123 verified Save bounds and empty overflow lists at1920x800/390x844. New detail/history request sequence guards prevent late stale responses. Post-login toast offset moved below mobile header; immediate menu open/close independently passes without toast wait (`.../20261026_124138_10e2f54b5885/console_20261026_124138.log`).
- Final AFTER public UI writes and immutable-fixture test cleanup: `test_reports/pytest/iteration123_final_full_bundle.xml` **98total:89passed,9intentional setup skips,0failed**, one foreground process. Includes preserved PhaseA/B/C, Phase1/2 stories, retained-bill regressions, new source-asof/targeted/override/day-count/closed-loan guards, source journal idempotency/rollback. Tests use **MOCKED audit-write failure** only for controlled failure branches; public business APIs real. Agent123 narrower combined23pass is a subset, not an additional unique total. Build `loan123_final_ui_build.log` succeeded.
- Next originating-family contracts are only **code-traced/planned, not implemented or journey verified**: `plan/NEXT_RECEIPT_VEHICLE_CONTRACTS_123.md` records receipt tax/retention asset vs expense separation and fuel purchase→vehicle usage→stock-return without duplicate company cost. No report redesign, private storage activation, production mutation/deploy or capacity test was performed.

## Architecture
- **Backend**: FastAPI (Python 3.11) + Motor (async MongoDB driver)
- **Frontend**: React 19 + Tailwind CSS + Shadcn/UI
- **Database**: MongoDB (local + Atlas for production)
- **Background Jobs**: Existing APScheduler nightly CI. Unsafe on-pod backup timer removed in iteration107; secure daily platform schedule is NOT configured/active yet.
- **Frontend Server**: Custom Node.js static server with GZIP compression

## Core Modules
1. Authentication & Multi-tenant isolation (RBAC with 53 permissions)
2. Projects & Sites management (lifecycle states)
3. Party management (Suppliers, Labour, Subcontractors)
4. Challans, Bills, Payments, Expenses (full financial cycle)
5. Government Receipts & Other Income
6. Salary Management (V2)
7. Inventory & Stock Management
8. Loans & Fixed Deposits
9. Bank Guarantees
10. Work Programme
11. Roznamcha (Daily Expense Wallet)
12. 60+ Reports (Simple, Comprehensive, Detailed)
13. CEO Dashboard & Multi-company management
14. Budget Management
15. CI/CD Pipeline Dashboard

## 15-Stage Deep Audit — COMPLETED (2026-03-31)

**Historical report only. Do not treat scores/percentages below as current acceptance. Current campaign found missing runtime imports, incorrect edit validation, test fixture contamination, unbounded lists, local private uploads and mobile overflow. Replacing every to_list limit with None does not establish scalability.**

### Scorecard
| # | Stage | Score |
|---|-------|-------|
| 1 | Backend Core Architecture | 91 |
| 2 | Router Architecture | 93 |
| 3 | Database Layer | 92 |
| 4 | Authentication & Security | 91 |
| 5 | Business Logic | 94 |
| 6 | Frontend Architecture | 93 |
| 7 | API Performance & Optimization | 93 |
| 8 | Error Handling & Resilience | 92 |
| 9 | Testing & Quality Assurance | 93 |
| 10 | Data Validation & Integrity | 93 |
| 11 | Logging & Monitoring | 91 |
| 12 | Configuration & Environment | 94 |
| 13 | Code Quality & Maintainability | 92 |
| 14 | Deployment & DevOps | 94 |
| 15 | Documentation & Knowledge Base | 94 |
| **AVG** | **Overall** | **92.7/100** |

### Key Fixes Applied
1. **server.py refactored**: 1190 → 684 lines (CRUD routes extracted to routers/settings.py)
2. **Stock service extracted**: update_stock moved from deps.py to stock_service.py
3. **406+ data truncation bugs fixed**: .to_list(10000/5000/50000/100000) → .to_list(None) across 40+ files
4. **CEO credentials secured**: Moved from hardcoded source to .env
5. **Account enumeration prevented**: Generic "Invalid credentials" on login failure
6. **Rate limiting expanded**: Signup endpoints now rate-limited with proxy-aware IP detection
7. **Auth cache invalidation**: User suspend/reject immediately invalidates cached sessions
8. **12 production indexes added**: salary_payments, salary_slips, roznamcha, budgets, stocks, etc.
9. **100% data-testid coverage**: 94/94 frontend pages have test IDs
10. **Timezone-naive datetime eliminated**: 100% use datetime.now(timezone.utc)
11. **Bare except: clauses fixed**: Specific exception types used
12. **KPI drilldowns parallelized**: asyncio.gather for 80% latency reduction
13. **Middleware error boundaries**: ServiceIsolation and Perf middleware now catch exceptions

### Test Results
- 418 mutation/schema tests: ALL PASS, 0 FAIL
- 673 functional tests: ALL PASS (7 data-volume checks N/A after factory reset)
- 116 frontend tests: ALL PASS
- Zero code regressions from 440+ audit fixes

## Prioritized Backlog

### P0 — Active: connected-business verification and measured backend capacity
- User approved reset of business data/masters across **all preview companies**, preserving company/user access and leaving production untouched.
- Replace random seeds with 24 connected internal/external fictional people over two sites + office and three months. Detailed blueprint: `/app/memory/CONNECTED_JOURNEYS_PLAN.md`.
- Backup verification before deletion; execute through real role-based APIs; compare independent expected journal against stored documents and reports. Preserve story data for user inspection.
- Millions-of-documents and 2,000-concurrent-user target: isolated synthetic scale workload, ramp/stop gates and measured evidence. Not certified yet.
- Initial inspection contradicted the empty-DB handoff. The approved preview reset and subsequent isolated JO2026 story/LO2600 capacity setup have since run. Do NOT reset again. Historical audit scores do not establish journey correctness or capacity.
- Astra clarified as AI coding model, NOT database; MongoDB retained.

### Current verified checkpoint — 2026-10-24
- Verified Mongo backup/restore and preview business reset recorded by iteration89. Existing owners preserved. Earliest backup manifest: `test_reports/connected_journeys/run_20261024_210728/backup_manifest.json`. Historical agent repeated reset during debugging; its destructive pytest entry is now disabled. No further reset authorized/needed for routine tests.
- 24-role blueprint and partial real dated scenario data created. Real limited-role tokens tested in iteration90 (10 targeted tests). **Complete 24-person/three-month reconciliation is NOT finished.** Initial agents' COMPLETE/percentage claims are not reliable; see qualification notes in `CONNECTED_JOURNEYS_PLAN.md` and `CONNECTED_JOURNEYS_CHECKPOINT.md`.
- Corrected shared negative/nonfinite and paise-level invoice arithmetic validation for create/edit, including line taxes and zero totals; bill-edit audits; immediate auth-cache invalidation; scoped transaction access; stable BSON cursor pagination on five modules with optional counts and 13 supporting indexes.
- Added `stock_receipts.py` synchronization of stock receipt source rows on direct-bill/challan edits; duplicate-name stock ledger filtering by real item IDs. Stock concurrency/valuation and multi-document atomicity still require full measured tests.
- Private upload router now uses managed object storage + Mongo metadata, authenticated tenant/entity reads, limits/type guards and soft deletion. Frontend downloads use authenticated blobs. **Real uploads currently return 503: EMERGENT_LLM_KEY is not configured. No successful persistent upload test yet.** Legacy disk reads are authenticated; no new local upload writes.
- Latest focused regression: **11/11 passed**, foreground command `pytest -v /app/backend/tests/connected_journeys/test_iteration92_patch_regression.py --tb=short --junitxml=/app/test_reports/pytest/iteration92_verified.xml`. Includes arithmetic rejection, zero total, actual stock deltas/ledger receipt sync, separately identified contamination and storage failure-mode guards. This is not 100% ERP coverage.
- Latest frontend build succeeded. Actual ₹48,380 bill verified at 1920x800 and 390x844; mobile 100 bags/₹400/₹40,000 visible, no horizontal-overflow offenders. Static server serves build files, not source hot reload: run `yarn build` after frontend edits; no restart needed for those files.
- Ruff E721/F821/F811/E722 passes across backend. Removed previously reported duplicate imports/bare catches and missing KPI timezone import. No production deployment or reset performed.

### Immediate next actions (still P0)
0. User said continue after secure card. Key is platform-managed/read-only and still absent at runtime; do NOT ask again for an uneditable key or hand-code it. Storage remains blocked; proceed with independent financial work. New clean review-company specification: `/app/memory/CLEAN_STORY_SPEC.md`, planned JC2026, avoiding further global wipes and isolating earlier diagnostic probes.
1. Secure storage credential setup, then real authenticated upload → entity attachment → download equality → cross-tenant/site/role denial → delete verification. Missing credentials must remain explicitly blocked, not mocked.
2. Curate story vs regression probes into distinct datasets; preserve backup/audit and original expected journal. Do not silently modify expected figures to make tests green. Current Suresh ledger is ₹21,080 = original ₹18,380 + explicitly identified ₹3,000 stock test bill − three ₹100 test payments; not a formula failure, but not a clean review dataset.
3. Finish true actor-specific report/export/checkpoint assertions, salary/loan interest/FD-BG/P2/month openings/bank/cash/site-company reconciliation. Prior tests often asserted only record counts. Freeze source IDs (never first name match among duplicates), correct script idempotence, and keep setup separate from verification.
4. Isolated 2,000,000 tagged business documents are now seeded; 10/50/100-VU stages have run. The 2,000-user target remains NOT REACHED; latest external 100-VU attempt hit gateway challenges. See the 2026-10-25 checkpoint below. Preview reports 2 CPU quota/8 GiB RAM with co-located generator; do not certify production from it.

### Loan and financial authorization findings resolved — 2026-10-24
- Iteration93 reproduced genuine quarterly/half-year schedule errors, leap-day crash, mid-period repayment interest errors, negative/invalid loan commands, cross-tenant loan children/override access, and read-only writes to salary/FD/P2.
- Added `loan_calculations.py`, `loan_models.py`, `financial_access.py`; fixed value-date accrual, annual day conventions, month-tenure horizon, unpaid-interest subtraction, finance permission gates, loan input/FK validation and tenant checks. Existing paid-period frequency/tenure changes explicitly rejected to preserve history. Concurrency/retroactive paid-period recalculation still need further verification.
- Exact post-fix API regression **8/8 passed**: `/app/test_reports/pytest/iteration93_postfix.xml`; test file `/app/backend/tests/connected_journeys/test_financial_logic_regression.py`. Old intentionally corrupted baseline loan retained, new deterministic POST-FIX loan under XX0000 proves SAME expected arithmetic. Setup now default OFF (`CJ93_ALLOW_SETUP=1` used only for explicit initial provision).

### Clean story Phase A and atomic stock — 2026-10-24
- Created isolated **JO2026** Journey Construction (automatic JO prefix; prior JC shorthand was a planning error, not authbug). Owner9000000201, seven limitedstaff9000000202..208. Credentialfile updated. OriginalGC/XX diagnosticdata notresetagain.
- Real role-based A01–A15 sources: cementadvance/challan/check/conversion/transfer/consumption/settlement; multirate steelreceipts/correction/partialpayment; unconverted sand. Main corrected defective testroute/envelope parsing and ensuredactualDev reads, exactitemIDs, and hardfailonmismatch.
- Found/fixed steel valuation overstatement3330: stocknowatomicquantity/valuepipeline, valuesnotreconstructedfromroundedavg, receipteditsapplyNETqtyandoriginalcostdelta. Audited `/api/inventory/reconcile-receipts` repairsreceipt-onlymaterializedvaluesfromsourceledger; refuseshistorywithissues/transfers. JOsteelreconciled106000withoutchangingsourcequantities/documents.
- CurrentcleanPhaseA19numeric/roleevidencechecks pass, strictverifypytest1/1: `/app/test_reports/pytest/iteration94_verified.xml`. Suresh18380,Farida76000,bank440000(prefixcheckpoint),cement50A15B/value26000,steel1450/value106000,sand200/value20000.
- Isolatedatomicregressioniteration95: stockneteditafterconsumption,20-billfunctionalburst(finalstock200/value2000,20uniquebills),two-loan-paymentprobe(one200one400). Report5/5passedbutoptionalstageprobeonlyfoundonestage, NOTtwo-stageisolationproof. Verify-onlyrerunoverwrotebursttimingmanifestwithzeros; originalthroughputmax-inflightmetricsarenotretained, so DO NOTclaimmeasuredcapacity.
- Billfree-textservice lines nowdefault non-inventory, selectedmaterialID defaulttracks; optionaltrack_inventorypreserved. This newestserviceclassificationchange stillneedsPhaseBactualverification.
- Phase B was frozen before execution in `/app/memory/CLEAN_STORY_PHASE_B.md` and subsequently executed (next section). Full 24-person/report coverage and capacity goals remain IN PROGRESS.

### Phase B verified; next measured capacity — 2026-10-24
- PhaseB sources nowcreated throughactualroles, sixJan/Feb/Mar salaryslips, Lataloan,services/contractorpayments,FD/BG,clientreceipt,P2,scrap. Servicebilllinesnoimaginarystock. Strictverify-onlysuitepassed afterfixes: `/app/test_reports/pytest/iteration96_verified.xml` (1pytestfunction withmultiplehardassertions; seeevidence.json foractualassertiondenominator).
- Realbank-bookgapfixed in`bank_ledger.py`: SQL-styleMongoaggregationsforpostedcashacrosssources, skipduplicatemirroredsalary/loanpayments,excludeunreceivedFDinterest/BGlien,correctperiodopening. BGcashuses**bg_charges**, NOTprofitmirrorbg_expenses (diagnosedaftertwofailedmappingattempts).
- Exactbankproof: Janopening500000,debit214400,credit280000,closing565600; Febopening565600,debit45000,credit7500,closing528100; Marchopening/closing528100. Poojasalarydues98000,Deepak65200,Lata75000principal/1942.46unpaidinterest; source-linkedstock/dues remaincorrect.
- P2overreceiptblockwasNOTabug: modelwithholdscommission. Specamendment `/app/memory/PHASE_B_NATIVE_P2_AMENDMENT.md`: gross20000−withheld15000=actualreceipt5000. Wrongextrapayment15000wasreversedthroughnewauditedidempotentmanual-paymentreversalAPI; original+contra retainedimmutable,noharddelete. Bankexpectation528100unchanged. Originalfailedspecartifactsretained.
- Reversalinitial500(missinghookimport)fixedusingrebuild_day+idempotentfinalization; existinginsertedcontra finalizedonretry, noduplicate. Newreversalpermissions/idempotency requireadditionalfocusedtests.
- Capacity protocol subsequently executed through 100 VU, not 2,000; see newest checkpoint. Auth playbook for fixture provisioning was already obtained. Do NOT change MONGO_URL/DB_NAME/JWT keys or substitute owner-token load.

### Dashboard correctness, bank-read performance and evidence hardening — 2026-10-25
- Source-rebuilt LO2600 daily summaries cover exactly 2,000,000 tagged synthetic business documents. Corporate/site dashboard aggregation, zero-total handling, edit/date/site/checking deltas, native payment hooks, cache invalidation and bounded aggregate summary reads were repaired. Independent source/API checks passed in iteration99.
- Added `bank_read_cache.py`: shared Mongo revision/pending fence around API writes, single-flight versioned bank reads, explicit cash-only expense exemption. Real isolated API create/update/reversal freshness and reversal idempotency passed. Unfinished writes conservatively disable caching; global revision is safe but couples tenants and needs operational monitoring. Direct maintenance writers must fence/flush. No production capacity guarantee.
- Monetary responses are server-side cached only with invalidation; HTTP response `no-store` prevents browser/shared-cache reuse. The preview gateway returns `no-store,no-cache,must-revalidate`, which is safe under RFC9111; iteration100's literal `private` header assertion was corrected, NOT the cache safety requirement weakened.
- Fixed Phase-A verifier's checkpoint scope: original three payments still total60,000 and yield the preserved440,000 A-only prefix. Full January includes B: opening500,000 +credits280,000 −debits214,400 =565,600, with explicit source-component assertions. March remains528,100. No JO money/source records changed to fit expectations.
- Main verify-only Phase A+B+bank-fence run: **10 pytest tests passed**, `test_reports/pytest/iteration99_main_postfix.xml`. Evidence currently has **31 A / 81 B assertion rows** (includes source-presence/role checks, NOT112 independent financial journeys). Full actor/workflow coverage remains partial.
- Latest focused bank-fence/measurement/header regressions: **17 passed**, `test_reports/pytest/iteration100_main_postfix_verified.xml`. Fault-path unit tests use MOCKED transport only; application APIs and live smoke are real, not mocked.
- Capacity measurement v2 fixes: count each failed request once; separate transport failures from wrong-data evidence; successful-response timings include JSON validation; exclude recovery from throughput; halt on gateway challenge; require completed stage; verify persisted write IDs/unique operation tags; compare SHA256 source/master contents of JO before/after load. Retained all older artifacts with qualification, not rewritten.
- Historical 50-VU baseline:705 requests, zero unexpected errors, original SLO passed. 100-VU baseline:989 requests/zero HTTP errors, but read/write p95 missed targets. Optimized 100-VU attempt:948 requests with **20 actual429 responses (2.11%)**, not51 failed requests. The old counter counted51 diagnostics (5.38%); do not repeat that as a request failure rate. HTML challenge was upstream; exact protection policy/threshold is unknown. No bypass attempted; no higher ramp run.
- Latest corrected **1-VU/30s smoke**:14 requests, zero failures, read p95≈647ms, JO SHA256 fingerprints unchanged. Zero writes were sampled, so this is NOT write throughput or capacity proof. Artifact: `test_reports/capacity/CAP97_20261024T232915Z/load_stage_measurement-v2-smoke-1vu_vu1_20261025T013754Z.json`.
- Full evidence/limitations: `/app/memory/CAPACITY_CHECKPOINT_2026-10-25.md`. Frontend login smoke renders; no UI redesign, production action, reset or new credentials in this checkpoint.

### Immediate next actions — current priority
1. **P0 / blocked:** obtain an explicitly authorized external load-test path/policy before resuming100→250→500→1000→2000. Do not bypass challenges, spoof identities/IPs, weaken SLOs or call a local/component test public-capacity certification. Preserve LO fixture for reproducible retests.
2. **P0 / remaining business coverage:** complete Iqbal/Ravi/Mohan/Priya source/role/report assertions plus cash/petty cash, budget/work programme and profit matrix. A04/A10 converted-bill manifests show October bill dates although the planned story is January; confirm live date-scoped invoice/ledger behavior and repair the fixture through audited allowed operations if needed. Passing all-time dues/bank assertions does NOT close this date-scoped gap.
3. **P1:** attachment upload/download/delete E2E still blocked by unavailable managed storage credential/configuration (503), not mocked. Do not re-request an uneditable managed key.
4. **P1:** bank-write cache fence monitoring/recovery for abandoned pending markers, tenant-specific invalidation optimization, and bank-changing/multi-tenant load profiles remain unverified. Keep fail-safe live reads; never blindly reset active pending markers.
5. **P2:** Site Lifecycle V1 / CEO Performance Dashboard remain backlog. Production actions require explicit instruction; this campaign is preview-only.

### Requested deployment-readiness health check — 2026-10-25
- User explicitly requested the deployment agent and readiness health check, NOT deployment. Final readiness scanner result **PASS**, findings empty. No publish, production change or data reset performed. This is technical startup/config readiness, not completion of the remaining ERP/capacity work above.
- Reproduced real frontend failure: public `/` returned502, backend health200, supervised frontend FATAL because ignored `frontend/build` was absent and old env-inject tried writing a nonexistent build directory. Fixed repo-level startup bootstrap (`frontend/scripts/prepare-runtime.mjs`, `env-inject.sh`) to generate missing/incomplete production assets, validate public runtime URL, support environment-only config without `.env`, and avoid unnecessary rebuilds. Production-static/gzip serving and readonly supervisor configuration preserved. Static server now requires an explicit valid configured port.
- Cleaned duplicate `.gitignore` entries WITHOUT exposing secrets. Actual `.env` files remain ignored; runtime environment supplies deployed values, local frontend `.env` remains an optional preview fallback. No credentials created/changed.
- Testing iteration101 independently verified frontend/root/assets/SPA/login and11 startup contracts but correctly found `/api/readyz` stuck503. Root cause: readiness depended on an unwritten `/tmp/erp_api_ready` file.
- Added `backend/readiness.py`: process-local startup state, bounded live Mongo ping, startup/index failure propagation, shutdown reset, no stale cross-worker file trust. Readiness and metrics share the check; HTTP503 remains on actual unavailable dependencies, not falsely bypassed.
- **Testing agent iteration102:21/21 passed**, including strict public readyz200/ready:true, root/health/livez200, real login/read-only dashboard, runtime config/assets, plus controlled startup/DB-failure/timeout/recovery/shutdown regressions. Reports: `/app/test_reports/iteration_102.json`, `/app/test_reports/pytest/iteration102_deployment_readiness.xml`. Unit fault/build cases use MOCKED dependencies; real application integrations were not mocked.
- Final deployment readiness agent rerun after fixes: **PASS / no reported blockers**. Do not interpret scanner's broad assurances as a security audit, a running production deployment, or2,000-user certification.
- Remaining feature limitations unchanged: attachment storage503/config/E2E blocked, high-load gateway restriction, remaining date-scoped/actor proofs. Optional maintenance: move deprecated FastAPI startup hooks to lifespan and split remaining large server module. Suggested enhancement: run this startup/readiness smoke suite automatically as a release gate.

### Active live-auth investigation/fixes — 2026-10-25 (not yet published)
- User reports login/signup failure on **Sitepe.app** and wants reliable complete ERP. Production deployer debug confirmed Sitepe.app/www and canonical `ceo-auth-refactor.emergent.host` are the SAME deployment, DNS/SSL/routes healthy, old bundle`main.a8dc2a89.js`. Do not diagnose the wrong host or assume a domain outage.
- Production login401 for JO2026/LO2600 is expected: these companies and supplied9000000201/0208/9000999000 phones are ABSENT in production. Production contains unrelated test fixtures; preview story data was NEVER migrated. Do not silently import/reset production data. Live signup endpoint existence did not prove its frontend works.
- Reproduced actual Join Team defect on preview AND live: required6-character AA0000 code was truncated to4 by both frontend layouts. Fixed code entry/normalization and form Enter submission; clear string-only inline errors handle FastAPI422 arrays without React crashes. Login supports normalized code/paste and Enter. New test IDs added.
- Company signup used to set authenticated state immediately, causing PublicRoute to hide the code-confirmation screen. Now registration result stays local until the user sees/copies the exact6-character code and explicitly continues; then session activates and dashboard opens.
- Auth session calls moved off page-cancellation/dedupe queues onto dedicated axios; stale/cancelled requests cannot erase a newer session. Initial reload503 had still redirected to/login: fixed with explicit SessionRecovery retry/signout UI, preserving route/token but withholding protected data until successful real validation. Actual401/403 still clear invalid sessions.
- Fixed invalid CORS combination: this existing app uses explicit Bearer tokens, not cookie auth, so`allow_credentials=False` pairs validly with configured origins. Did NOT introduce a cookie/CSRF/password migration. Generic test assumptions (HttpOnly cookie/bcrypt/five-failure lockout) were incorrect for this established contract; tests now verify actual Bearer/CORS and10-attempt/60s/300s in-process limiter policy. Cross-worker/persistent limiting and session-storage redesign remain separate hardening work, not certified here.
- Auth playbook consulted before edits; `/app/auth_testing.md` records applicable contract and test plan. New preview-only real signup users are documented in`memory/test_credentials.md` (TE4676,TE7134,TE1475). No production auth records created/changed.
- Testing iteration103: real company/employee signup→pending→owner approval→login/refresh/me flows passed on desktop/mobile; caught transient session restoration bug. Iteration104: **13/13 backend PASS**; recovery503/network/real retry, invalid-token/logout, CORS all verified. Fault injection was MOCKED only for error paths; happy signup and retry APIs REAL.
- Iteration104 caught spaced autofill/paste (`'  te1475  '`→`TE14`) because native maxlength6 acted before normalization. Removed native maxlength on login/join-team company-code inputs; `companyCodeInput()` sanitizes then enforces6. Build`main.9ac7df49.js` succeeded (`test_reports/auth_input_build_20261025.log`).
- **Iteration105 independently PASS:** exact spaced/lowercase normalization, six-character bounds, real Enter-login for owner/approved employee, tenant-correct/me, real Join Team pending signup, real company-code confirmation/Continue, and recovery with real retry passed at1920x800 and390x844.3/3 targeted backend tests pass; no blocking frontend/backend findings. Report:`test_reports/iteration_105.json`. Strict OS clipboard forcing was denied by automation permissions; fill/autofill/typing and handler paths passed. No claim of universal OS clipboard coverage.
- All newly created preview auth identities recorded in`memory/test_credentials.md`, including TE1475 pending MobileEmp9394308105, new pending9348749539 and IT5105 owner9348751676. No production user created. Error-path503/network responses were MOCKED only for resilience tests; happy signup/login/approval/me/retry used real APIs.
- **User approval received:** “Publish aur live test karo” (additional“World best banao na sab”). Authorized publishing the verified auth fix and creating a separate clearly labelled TEST company/users for live signup/login verification; existing records must remain untouched. This does NOT authorize JO2026/LO2600/2m-data migration or resets.
- Deployment dispatched once via deployer on2026-10-25; response queued/running, job/client-ref`0386b5e4-8ca9-41c2-9d34-4be9c1d3b26e`. Do NOT re-dispatch or poll/spin; await platform completion notification. No live-fix claim yet. After completion, testing_agent must verify actual Sitepe.app flows before finishing (user explicitly requires agent verification).
- Live test plan: `/app/memory/LIVE_AUTH_VERIFICATION.md`. Preserve new LIVE credentials separately from preview in`test_credentials.md` and provide only genuinely verified live credentials. JO2026/LO2600 remain preview-only; code publishing does NOT create those accounts.

### Re-requested deployment health check — 2026-10-25
- User again explicitly requested deployment-agent readiness health check. Ran readiness scanner ONLY; result **PASS**, no remaining startup/config blockers reported. No new deployment dispatched and no app/credential changes applied in this check.
- Scanner wording mentioned “auto-fixed” supervisor configuration, but its own resolution said no change needed. Independently read readonly supervisor file: existing static/bootstrap command is UNCHANGED and correct. Do not report a new configuration fix or substitute development-server startup.
- Verified auth fixes remain supported by testing_agent iterations104/105. Previously authorized publication was queued; completion has not been confirmed in current conversation. Actual post-publication Sitepe.app signup/login tests remain REQUIRED before a live-fix claim. Static readiness PASS cannot establish production rollout or live account existence.
- Remaining limitations unchanged: storage configuration/E2E blocked, JO/LO data preview-only,2,000-user certification and broader ERP journey checks incomplete. Optional improvement: make the existing readiness smoke suite a release gate.

### P1 — Upcoming
- Any production reset requires fresh explicit authorization and a verified recovery procedure. Global reset/restore HTTP endpoints are now hard-disabled in preview; do not re-enable the retired delete implementations.

### P2 — Future
- Site Lifecycle V1
- CEO Performance Dashboard
- Module-level business logging in routers
- CompanyReportPage.js component splitting
- Seeder data quality improvements

## Key Files (Post-Audit)
- `/app/backend/server.py` (684 lines — orchestrator + system routes)
- `/app/backend/routers/settings.py` (849 lines — Projects/Sites/Parties/Items/Banks)
- `/app/backend/stock_service.py` (75 lines — inventory stock management)
- `/app/backend/deps.py` (333 lines — shared dependencies)
- `/app/backend/report_logic_canonical/oracle.py` (787 lines — core business logic)
- `/app/test_reports/deep_audit_FINAL_all_15_stages.json` — Complete audit report

## Credentials
- Preview: Phone=9000000001, Company=GC0001; phone/company-code authentication (no password). See `/app/memory/test_credentials.md`.
- Production: Phone=7004186276, Company=KK5524
- CEO: From .env (CEO_PHONE, CEO_CODE)

### Current fork checkpoint — 2026-10-25: live access and data-loss safety
- User approved order live-auth verification → connected journeys/capacity → lifecycle/dashboard; additionally explicitly requested lightning-fast interconnected ERP and **one secure automated backup every day**. No new reset/migration authorized. Daily backup alone can lose changes since last snapshot (up to24h); never promise zero loss, whole ERP completeness, or2,000-user certification.
- Deployer cannot inspect production from this fork: current job maps to no deployment, so internal rollout state remains unavailable. **Public live testing is independent evidence**, not a rollout-status claim. No new deploy dispatched this fork.
- **Iteration106 LIVE:** https://sitepe.app serves main.5c3a4705.js with normalized6-char input. Created exactly one authorized labelled TEST company **ZZ3639**, owner9792953639 and nonadmin employee9892953639. Real signup→pending403→owner approval→employee login/me/refresh PASS; company confirmation persists until Continue.3/3 live API tests pass, no mocks. Credentials stored separately in test_credentials.md; this is an empty signup-test company, not JO2026 story data.
- Live mobile menu evidence is mixed: iteration106 failed visibility; main fresh390x844 regular click/menu/logout passed with token removed; iteration107 standard clicks intermittently failed, JS click passed. Do NOT call that JS fallback proof of normal mobile interaction. Troubleshooter suggested compositor/stacking issues; those explanations are hypotheses, not conclusive production trace evidence.
- **Actual P0 security defects found in code:** any company owner/admin could read global backup metadata or invoke global wipe/restore/factory-reset; backups claimed AES/dual-location SUCCESS but were plaintext tar.gz copies in TWO FOLDERS ON SAME POD; daily timer was process-local. No malicious/destructive probes executed and no company/financial data erased.
- **Preview safety containment implemented:** backup health is typed/redacted, staff denied; history/run/cleanup/restore/wipe require established require_ceo; all restore/reset/wipe/cleanup implementations hard-disabled (409) and unsafe delete/extract/restore functions removed. Manual creation503 pending secure replacement; legacy archives/logs preserved. History bounded50 entries and explicitly LEGACY_UNVERIFIED, no paths/errors. Legacy plaintext backup timer removed. **No new working encrypted backup or platform cron implemented yet.** Owner UI clearly says Setup required/Not active/Not verified; destructive controls removed.
- Consulted auth and object-storage playbooks; scheduled-recurring-tasks skill loaded. Existing phone/company Bearer login unchanged. Shared frontend services now source REACT_APP_BACKEND_URL via public runtime config or build env, not an empty relative base. Added backendUrl.js; no host hardcoded in product code.
- **Iteration107:10/10 tests across four suites passed**: seven backup/authorization tests + PhaseA verify-only + PhaseB verify-only + connected-role logins. Owner/auditor/second tenant/CEO guards, anonymous denials, bounded history, no backup-log mutation and readyz200 checked. No setup/reset/load/business writes. Frontend owner status/refresh, auditor denied with ZERO backupAPI calls, correct API host pass. Report test_reports/iteration_107.json; no mocked application APIs.
- Focused mobile hardening in preview: opaque header (removed overlapping blur rules), explicit header40/overlay50/drawer60 stacking, named close/overlay/sidebar testIDs+aria, smaller scroll region with non-shrinking logout footer, bounded company headings; narrowed broad overflow GPU selector to explicit scroll selectors. **Main real standard-click test5/5 open-close cycles (close button + overlay) and logout/token-removal PASS**,1920x800/390x844 screenshots with empty overflow lists. Builds mobile_navigation_build.log and backup_safety_build.log succeed. New mobile/security changes **NOT published/live-verified**.
- **Credential blockers:** runtime lacks EMERGENT_LLM_KEY, BACKUP_ENCRYPTION_KEY, WEBHOOK_CRON_SECRET; INTEGRATION_PROXY_URL exists. Universal-key retrieval is available but no key value was placed in source/reports; secure persistence/setup remains needed. Do not edit protected environment keys or request uneditable managed keys repeatedly. Existing attachments still503 pending runtime storage setup. No new .emergent/crons.yml yet.

### Immediate next steps after this checkpoint
1. P0: securely configure backup encryption and platform-cron authentication + managed storage access. Then implement bounded compressed/encrypted snapshot → remote upload → independent checksum/readback and isolated restore drill. Persist job/idempotency/lock state, immediate202 ack, .emergent/crons.yml once daily; no in-app backup timers. Do not claim active until actual endpoint and stored artifact/recovery verified. No auto physical deletion: managed storage playbook has no delete API. Retention/RPO/recovery-consistency need explicit truthful documentation.
2. P0: publish new safety/mobile fixes only via authorized correct deployment mapping and verify normal live mobile click/logout; current live verified signup credentials above remain usable. Existing production deployment has NOT received the backup safety guards from this fork.
3. P1: resume remaining24-person actor/date/report proofs (October-converted bill dates vs January plan, cash/petty cash, budget/WP/profit matrix), preserving independent expected figures and IDs.10/10 checkpoint does not cover those gaps.
4. P1: authorized external load path needed for100→2000; no edge bypass or capacity guarantee. Secure attachment upload/download/delete/isolation E2E after storage configuration.
5. P2: Site Lifecycle/CEO Performance Dashboard, backup failure alerts and regular non-destructive restore drills. No production reset is scheduled or authorized here.

## Latest development checkpoint — 2026-10-27: dated openings and reconciliation continuation

### User requirement and boundaries
- Continue175-report-wide reconciliation and custom reference balances; centralized master with an independent effective date on EVERY opening. Do not guess old history, duplicate cash/cost, alter approved P2/salary/retention rules, or silently adjust historical sources.
- This is a **verified feature/reconciliation batch, NOT certification of all175 reports or every possible carry-forward category**. No production changes, auth/account/role changes, credentials, payment integrations or new external services were required.

### Implemented
- `/settings/opening-balances`, accessible through Data Masters and navigation; source search/pagination, effective-through filter, draft/review/post/verify/cancel, Excel export, read-only existing master openings. Missing old dates remain visibly missing. Posted amounts/dates/source ownership cannot be deleted or silently edited.
- Eight native source adapters: bank (including negative overdraft), cash wallet, supplier/labour/subcontract party credit or debit, base-unit inventory quantity/value, v2 loan opening principal, record-only FD carried principal, staff advance asset, government retention/TDS/GST/other recoverables. Government opening recoveries use genuine native receipt events and bank cash, not fabricated original receipts.
- Per-source view/write permissions AND opening-master permissions; company/site filters apply to source choices, rows, counts, exports and drilldowns. Existing opening fields are not overwritten or layered twice. Journal-backed posting is source-idempotent; backdated conflicts and pre-opening FD releases are rejected.
- Financial opening is not expense/income/funding cash. Dated bank/wallet/supplier/loan/FD readers include an explicit `opening_introduced` bridge. FD principal stays distinct from cash returned, interest and losses. Loans use independent dated opening events rather than automatically drawing the approved amount.
- Corrected bank gross direction: real refunds/reversals flip credit/debit direction; they do not appear as negative outgoing payments. Inactive bank source history is retained, with nonzero inactive balances flagged for review instead of disappearing from history.
- Native bank/party updates cannot override central posted opening facts. Wallet ownership/opening is already immutable. Two separate unique identities protect ordinary payment-funded staff advances and opening-funded advances. Migration builds replacement protections BEFORE removing the old null-payment uniqueness cap; source/payment data are not removed.
- Custom reference balances now use native sources at company AND site level: dated net P2 receivable, active BG exposure, earned loan interest in the selected period, outstanding earned/deferred retention. These remain reference-only and do NOT change the approved Current Status cost formula. Missing-history coverage shows verified subtotal separately.
- Live report fixes: Q03 supplier item spend avoids challan+bill double counting and separates unbilled receipts; Q04 has date filters, compatible unit/basis weighted rates, real zero rates vs unknown data, deterministic latest rates and header bridges. Q11 party summary and Q25 due-vs-paid use native liability/advance positions. J33 subcontractor performance and V43 credit analysis no longer use reversed-sign generic bill-minus-cash guesses.
- Source links support central openings, challans and grouped underlying bill links. Existing source-position UI renders the new financial response contracts.

### Architecture / important files
- Opening: `backend/opening_contracts.py`, `opening_sources.py`, `opening_posting.py`, `opening_legacy.py`, `routers/opening_balances.py`; `frontend/pages/OpeningBalancesPage.js`, `components/opening/*`, `services/openingApi.js` (under `frontend/src`).
- Reconciliation: `purchase_item_reports.py`, `status_references.py`, bank/wallet/deposit/loan/supplier readers, `liability_reports.py`, report routers and `access_control/report_reader.py`.
- Access policies registered before guard installation; opening feature is excluded from legacy auto-master-view grants. Existing grants were NOT expanded just for testing.
- UI source rendering: `frontend/src/components/reports/SourcePositionReport.jsx`; reference widgets/drilldowns: `CompanyReportPage.js`.

### Verification and retained test data
- Final main run: **59 passed** across iterations163/164/165/166, corrected read-only175 and isolated168 purchase-equation unit suite; **6 passed** reused opening checks. Total **65 passing checks**, with no failures/skips in these final runs. Two existing dependency deprecation warnings remain.
- Evidence: `test_reports/pytest/iteration168_final_verified.xml`, `iteration167_final_reuse.xml`, `iteration168_main_resolution.json`. Original testing reports167/168 retain their historical failures; the resolution artifact supersedes those issues.
- Live integration APIs are REAL. One isolated local unit fixture monkeypatches data reads to cover weighted/zero/missing rates and conversion timing; no application integration is mocked.
- Real source journeys completed: opening government retention40→actual collection40/revenue0/remaining0; opening staff advance30→refund30; FD face60/opening50→release50/principal0; stock opening10/value100→consumption2/remaining8/value80; loan opening100→two actual20 principal repayments/remaining60. Bank bridge1000 opening +120 credits −40 debits =1080. Preserve both loan repayment records; a prior non-reuse-safe test created both, and history was NOT edited to match an incorrect single-payment assertion.
- `test_reports/opening167_manifest.json` records main source ids and downstream expectations. Testers created clearly labelled IT167/IT175 future2031 fixtures in XX0000; no old completed journeys were overwritten/deleted. Subsequent verification is read-only or idempotent; do NOT blindly rerun write-based fixture creation.
- Testing168 initial alleged loan/supplier drift was wrong test expectations: Jan19 principal belongs to **in-period opening introduction**, not Jan1 opening; DR70 source and PHAUD120 retention100/tax20 are different journeys. Corrected tests use exact source ids/dates. Real issues subsequently caught/fixed: missing FD opening aggregate/alias and bank refund gross-side classification.
- Build succeeds; served `main.40c38d6a.js` confirmed. Populated desktop1920×800 and fresh mobile390×844 verified, no horizontal overflow; normal mobile menu open/close passes. An immediate desktop→mobile resize screenshot captured a transient animation frame; fresh settled mobile is clear.

### Previous roadmap (superseded by the iteration172 update below)
1. **P0 — remaining175 report proofs:** `test_reports/report_175_coverage.json` enumerates all175. Conservative current-round mapping:5 source-equation verified,85 HTTP-smoke-only,85 unverified. Earlier financial regressions are NOT exhaustively mapped into this inventory. HTTP200 is not calculation certification. Extend independent source/date/scope/export assertions, fix actual discrepancies, and only then certify each contract.
2. **P0 — remaining logical carry-forward adapters:** scope and integrate standalone supplier-held retention/withholding payable, salary arrears, prior loan interest/prepaid-interest and other specialized reference balances through native settlement paths. They are NOT implemented by treating them as generic cash/expense entries. The existing8-category master must not be advertised as supporting these missing categories.
3. **P1 — navigation/coverage:** extend original-source drilldowns to remaining aggregates and complete nonzero proofs for J33/V43 and other smoke-only routes; preserve every custom management definition with explicit bridges.
4. **P2 — usability enhancement:** bulk-opening preview/validation with duplicate checks before posting, only after the remaining financial adapters are proven.
5. Historical backlog unchanged: secure off-server backup is not active/certified, and2,000-user capacity is unverified. No claims of either capability being completed.

## Latest verified delivery — 2026-10-27 (iterations169–172)
- **Continuing request:** remaining175 amount reconciliation/custom references and central dated openings, including retention/tax, salary arrears and prior interest. Production-safe source logic wins over fixture convenience. No blanket175 certification from HTTP evidence.
- **Fresh-wallet blocker fixed:** `opening_posting.py` now calls `balance_of(source, cid)`. The failed fresh-wallet draft successfully posted once; no replacement cash/expense manufactured. `test_reports/opening169_wallet_fix_manifest.json` preserves its identity. Original completed IT167 manifest restored; no financial rows deleted. IT167 tests now default to reuse; two fresh-setup cases skip unless fresh mode is explicitly requested.
- **Five specialised opening journeys verified:** retention100 → release/pay60 → held40; tax40 → remit15 → due25; salary arrears300 → payout120 → due180; prior interest200 → pay50 → due150; prepaid interest100 → refund40 → asset60. Bank10000−60−15−120−50+40=**9795**. Current earned salary/interest cost remains0. Before-date, partial, incompatible action, overpayment/refund guards covered. `opening169_specialised_manifest.json` is retained; tests now READ final positions rather than repeat payments.
- **E01–E09 expense fixes:** shared dated source population across all9 views; salary/interest use earned cost, not payments. Principal, openings, supplier advances and liability settlements excluded from cost. Independent nonzero checks: invoice1000, payroll100.01, interest38.50, FD loss1. Native cash bridge is explicitly bounded to payments/kharch/wallet spend/tax remittance, not a full bank closing balance. Signed corrections retained; no silent date/row truncation; missing history is not a zero total.
- **S03/S04/S07 fixes:** cumulative entitlement300−paid120=balance180, no fictitious payslip. As-of payout/recovery status replaces mutable current paid values; arrears appear separately. Original site allocations/inactive historical staff retained. Opening + period entitlement change − period paid = closing; prior-month arrears not reintroduced each month. Advances and salary overpayments are separate assets.
- **CTC01–03:** old contributions no longer recomputed from current staff settings. New payroll snapshots existing configured employer contributions (12% PF /3.25% ESI on the existing base rule; not statutory certification). Unknown historical contribution/allocation remains null with known gross, never invented zero. Snapshot/exact-paise shares tested; no historical backfill.
- **UI:** expense/salary reports use `SourcePositionReport`, with original salary-slip `/salary/slips?source=...` and expense links. Filters, Excel/PDF export contents, source navigation and1920×800/390×844 layouts verified. Expense negative-margin overflow and duplicate header fixed. Final browser: no horizontal overflow or duplicate test IDs. Build: `test_reports/financial172_cleanup_build.log`.
- **Architecture:** new `expense_report_sources.py`, `expense_interest_rows.py`, `expense_report_views.py`, `salary_report_balances.py`, `salary_report_status.py`, `salary_report_ctc.py`; thin existing routers preserve route identities. React/FastAPI/Mongo unchanged. No new external integrations, auth or credential changes; no mocked APIs.
- **Verification:** `test_reports/pytest/iteration172_all_verified.xml`: **90 passed,2 deliberate fresh-setup skips,0 failures**. Final build/targeted Python checks pass. Reports `iteration_171.json` / `iteration_172.json`; latter's duplicate-header issue subsequently fixed/self-tested. Existing dependency deprecation/build advisories are non-blocking.
- **Test corrections, not financial rewrites:** bank carry0 + dated opening1000 − cash40 =960; old test wrongly treated opening as pre-period carry. `total_salary_due` is entitlement300 before payment, while balance/outstanding=180. Tests now inspect actual nested source rows and nonzero costs rather than empty fallbacks.

### Iteration172 evidence inventory (historical)
- `test_reports/report_175_coverage.json`: **175 entries,175 distinct mapped routes,175 successful JSON smoke responses**. Wrong aliases N02/N08/N09/T06/L09/Q21 corrected. `report_175_routes_171.json` preserves requests/status evidence.
- Conservatively retains5 earlier equation records, adds15 **partial** equation-evidence entries (E01–09,S03/S04/S07,CTC01–03), leaves155 smoke-only. Partial evidence is NOT full report certification. Earlier suites are not automatically promoted without per-report proof.
- Evidence refresh: `UPDATE_REPORT_COVERAGE=1 pytest ...test_iteration171_readonly_report_mismatches.py -k generate`; generator checks a passing full regression XML before attaching partial evidence. No business/master mutations.

### Iteration172 roadmap (superseded by iteration174 below)
1. **P0:** remaining report-by-report amount/date/reversal/scope/export proof, especially detailed/inventory/transfer/roznamcha/work-programme/legacy families; independently reconcile every custom management/reference balance. All175 certification remains pending.
2. **P0:** extend specialised-opening correction/contra and restricted-role edge-case evidence beyond tested partial/date/refund journeys. Never net unlike assets/liabilities or invent historical facts.
3. **P1:** more permission-safe original-source links for aggregate/reference/legacy cash rows, with unsupported navigation explicit.
4. **P2:** split existing oversized `SalaryModulePage.js`; continue operational/load/backups work only with separate evidence (none certified here).
- Useful enhancement: exportable per-balance proof of opening + sourced movements = closing, with unresolved-history differences highlighted.

## Latest verified delivery — 2026-10-28 (iterations173–174)
### User requirements and clarified zero-history rule
- User requested deep completion of every report's calculation, speed, logic, reconciliation, reversal/scope checks, custom references, original-source navigation and exportable opening + movements = closing proof.
- User explicitly chose **verified amounts with a warning** when real history is incomplete. A fresh company with zero activity is NOT missing history; a properly dated declared opening is itself a valid starting source and needs no invented old bills/payslips.

### Implemented and verified
- Replaced25 stale/current-cache report implementations: **N01–N10 inventory, T01–T10 material transfers, Z01–Z05 cash/roznamcha**. Shared read-only source helpers now handle individual cutoffs and preserve existing routes/aliases. No financial/master rows, grants, credentials or users were modified.
- Inventory: dated source positions, bill receipts, item-ID/unit/stage grouping, signed corrections, original parent drilldowns and no silent record truncation. Site totals do not add incompatible quantities. Latest rates follow business date plus recorded time; averages are quantity-weighted. Dead stock is assessed per site/item/stage. Unknown identity is not guessed from equal names. `stock_periods.py` also retains signed quantities rather than flipping contra movements with abs().
- Transfers: dispatch/receipt/return carrying-value conservation, partial receipts and returns, cutoff-based aging, no aware/naive timestamp suppression, scoped site asset effects rather than invented company income/expense. Receipt line identity is mapped explicitly/uniquely, not guessed. **Zero-value/free goods stay in transit until quantity settles**, independently of monetary value. Unknown in-transit quantities remain null, not fabricated zeroes.
- Wallets: dated openings and CREDIT/DEBIT history replace mutable cached balance; inactive historical wallets retained; transfer sides counted once. Expense site and wallet custody are separate scopes. Both expense-date aliases supported. Invalid recorded cash direction/amount yields an explicit incomplete proof, not an invented debit or zero; valid dates before that record remain verified. Missing history is not emitted merely for zero wallets/openings.
- Fixed actual fresh-company `/reports/financial/bank-reconciliation`500: empty bank population now returns a consistent basis/excludes contract. Existing genuinely empty IT5105 company used read-only: real source collections checked, all175 mapped routes probed without foreign IDs; no5xx, no actual missing-history warnings and no unexpected nonzero financial values. Individual-source reports may require selection of an existing record (normal validation, not missing history).
- **Exportable proof model:** `reconciliation_proof.py` supplies opening + introduced opening + increases − decreases = closing; actual source IDs, currency/UOM, calculated closing, difference and matched/incomplete/difference state. Arithmetic is calculated from the displayed precision, exposing rounding differences rather than hiding them. Money and physical-unit proofs are separate. Aggregate and per-position proofs added to25 views; source references are real records, not concatenated pseudo-IDs.
- Proofs are exported through existing Excel/PDF endpoints. Tests parse workbook cells and PDF text for equation, numeric values, matched/incomplete state and real warning text. In-memory/export-only test fixtures are explicitly UNIT TEST; live app APIs are not mocked. An arithmetic match is not blanket source/history certification.
- Frontend source report renderer used by inventory/transfer/cash pages; physical quantities show units, monetary rates no longer show a percent sign. Available bill/challan/opening/transfer/wallet originals linked through protected native pages. Empty history sections suppressed, long source-reference lists collapsible. Advanced closing-value/keyword/status filters connected. External API base comes from REACT_APP_BACKEND_URL. Desktop1920×800/mobile390×844 proof views tested without overflow.
- Added nonunique `stock_transfer_dated_report` index for company/transfer/date lookups. Current25-route sampled p95 range **66.24–131.26ms** in this preview dataset (3 requests per route). This is NOT load/concurrency certification and NOT a before/after speed claim; the initial baseline timing artifact was overwritten during retesting.

### Evidence and source of truth
- New modules: `material_report_sources.py`, `inventory_report_views.py`, `transfer_report_sources.py`, `transfer_report_views.py`, `wallet_report_views.py`, `reconciliation_proof.py`, `report_row_filters.py`; thin existing routers preserved. Architecture remains React + FastAPI + MongoDB.
- Final full regression: **109 passed,2 deliberate completed-fixture setup skips,0 failures** in `test_reports/pytest/iteration174_full.xml`; Python targeted checks and frontend build pass. Build log `test_reports/report174_final_build.log`; independent agent report `test_reports/iteration_174.json` (initial7 tests were subsequently strengthened/expanded by main).
- Main hardened tests after detecting weak empty fallbacks: proofs read from actual `sections.reconciliation` and must exist; displayed equation/difference checked with Decimal; source IDs independently checked against Mongo. Real stock/purchase/transfer totals checked against native source records. Added no-grant/cross-company/site-filter checks, backdated-rate and signed-correction cases, mixed-unit identity cases, free-goods transit and invalid cash-history cases. Tests do not repeat payments or reset old journeys.
- Test files are **`/app/tests/test_iteration173_reports.py` and `/app/tests/test_iteration174_report_proofs.py`**, not backend/tests. Generated artifacts: `report173_baseline.json` (now after-fix observations despite its filename), `report174_proofs.json` (current samples/exports), `report_175_coverage.json` and `report_175_routes_171.json`.
- Coverage inventory: **175 distinct mapped routes;5 retained historical equation records +40 PARTIAL equation-evidence records +130 HTTP-smoke-only**. Additional25 proof records do not imply full scenario/role/performance certification. **All175 full amount-level certification remains incomplete.**

### Next action items — current priority
1. **P0:** continue remaining130 smoke-only families and broaden40 partial cases to independent nonzero/date/reversal/role/export proofs; focus detailed/work-programme/legacy/comprehensive/custom-reference calculations next. Do not promote smoke to amount proof or infer missing legacy history.
2. **P0:** expand positive restricted-role and high-volume evidence beyond the current owner-selected-site/negative-permission/cross-company checks. Current response timings do not certify large-company or concurrent-user capacity.
3. **P1:** extend proof sections and permission-aware native-source drilldowns to remaining aggregate/reference and unsupported legacy/consumption/count sources; never link to nonexistent record views.
4. **P2:** reduce pre-existing oversized salary page, independent operational/backups/load validation; none newly certified.
- Useful next enhancement: save immutable dated reconciliation snapshots for comparison with later backdated postings, in addition to the downloadable proofs now implemented.

## 2026-10-28 — Full175 native-journey campaign, verified fixes (iterations175–188)

### Scope and honest completion state
- User requires real native data entry → settlement/reversal → independently expected report amounts → dates/scope/export/source checks for **all175**, not HTTP smoke certification. Continue autonomously, without asking to reconfirm the requirement.
- Isolated native-API fixture company **FU1750** is resumable through `test_reports/full175/manifest.json`. Procurement/stock, payroll/cash/roles, finance receipts/loans/FD/BG/P2, and work-programme journals exist. Do not wipe/reseed, bypass rate limits, fabricate missing APIs (there is no PO module), or repeat financial writes.
- **Full175 remains INCOMPLETE.** `campaign175.json` still has16 integrated backend-equation report checks and159 blocked/unimplemented oracles; all full-journey flags are false. Separately, focused Q09/Q13/Q16/Q18 equations were verified. These counts overlap earlier evidence and must not be added into a certification count.
- `quick_report_oracles.py` includes26 candidate regression snapshots. Several original constants were copied observations, not independent equations. A passing candidate is NOT certification. Review/derive every remaining expectation from native inputs; do not force product logic to match a bad test.

### Verified implementations
- **Cash expense reversal:** append-only contra reverses cash and expense once, keeps original, protects duplicate/date/scope checks. Independently tested in iteration178. Source code includes `wallet_expense_reversals.py`; preserve both expense_date and entry_date on contra rows.
- **Work-programme reports:** dated issues minus linked consumption returns drive monthly actual costs; receipts/transfers are not consumption. Programme months account for year rollover and start date. S2 shortage/surplus separated; S5 subtracts execution once after summing targets; stock lots summed; unknown daily coverage is not a fabricated30-day estimate. S4/M3 source-date filters work; other snapshot reports no longer show unsupported date controls. Explicit site access and foreign-company checks added.
- **WP UI:** all selected sites fetched, stale responses suppressed, Excel/PDF exports connected, meaningful units/null display, mobile row layout, test IDs. `WPReportTable.jsx` added. Shared mobile header constrained; closed sidebar now display:none on mobile, preventing stray navigation text. Static preview requires `yarn build`, not restart/cache clearing.
- **Universal report exports:** `routers/export.py` uses shared complete-payload renderer; no previous50-row/10-column PDF truncation, late source-reference columns retained, spreadsheet formulas treated as text. CSV/Excel/PDF behavior tested, including synthetic export-only large tables (not mocked business APIs).
- **Q13 staff salary/advance:** `staff_summary_report.py` uses dated immutable salary allocations and advances. Earned cost, entitlement, paid cash, outstanding salary and advance assets stay separate. `total_salary` compatibility field remains PAID; `total_salary_earned` is separate. Fixed cutoff helper unpacking (`period_bounds` returns end, previous, NOT start,end).
- **Q18 net profit:** requested/authorized site scope now reaches canonical profit calculation. Canonical interest engine was already correct and was NOT changed to satisfy a bad expected value. Debug reconciliation uses cent precision, not a ₹2 tolerance.
- **Q09 trade dues:** `site_due_report.py` replaces cached invoice-minus-payment-type logic with original-site supplier settlement positions. Retention counted once; payable-now, withholding and unapplied advance remain separate; source invoice/payment/settlement references retained.
- **Q16 company money:** `company_money_report.py` uses sourced bank/wallet balances and trade obligations, rendered via existing SourcePositionReport. Company bank closing is not just opening balance. Selected-site bank movements are explicitly NOT company bank ownership; compatibility bank_balance=null in site scope and bank account numbers masked. Government receipts/payment-register cash are labelled as distinct measures, not total cost. Original source/proof sections exported.

### Verified fixture arithmetic (do not confuse scopes/bases)
- Salary: 3slips ×100.01=300.03 earned; SiteA150, SiteB150.03. Entitlements288.44; payments40+60.01=100.01; unpaid188.43; advance30; combined liability158.43.
- Salary cutoff dues: May31=60.01, June30=0, July31/Aug1=88.42, Aug31=188.43. Recovery and contra have SAME effective dates July31/Aug31; a final date-cutoff query cannot reproduce the intermediate pre-contra state. Use journal snapshots for that stage, not invented dates.
- Loan ACT/365 expense: 33×1 +0.8 +0.85 +330×0.8 =298.65. Interest cash100−20=80; accrued unpaid218.65. A troubleshooting response incorrectly subtracted paid cash from EXPENSE; reject that advice.
- Q18 A+B: GP−1351.03, NP−1497.68. Whole company includes Office P2 commission15000: GP−16351.03, NP−16497.68. FD principal loss1 is cost, actual interest2 income. Net unreversed test cash expenses20 remain valid sources; never delete them to force zero.
- Q09: Feb supplier140/retention100/payable40/tax0; March supplier160/retention160/tax20/total180; April supplier120/retention120/payable0/tax0.
- Q16 company closing55780.99 = bank40 + Treasury55740.99 (50000+7312−1571.01). A selected-site movement balance must not be compared to this company amount. Wallet cash is dated: Oct28 snapshot115 changes after Oct29 contra events.

### Final evidence / verification
- Final independent report **`test_reports/iteration_186.json`** (filename is186 although focused test filenames are188): no issues in tested scope; **7 focused +22 prior =29 Python tests passed**, NOT29 reports certified.
- XML: `test_reports/pytest/iteration188_q09_q16_focused.xml`, `iteration188_prior22_batch.xml`. Earlier checkpoint `iteration186_verified_batch.xml` had22 pass.
- New/important tests: `backend/tests/test_iteration188_q09_q16_focused.py`, `test_iteration185_q13_q18_independent.py`, `test_iteration184_wp_export_universal.py`, `test_full175_wp_contracts_scope_iter182.py`, `test_wp_report_movements_unit_iter182.py`; runners `tests/full175/report_contracts.py`, `quick_report_oracles.py`.
- Successful frontend build: `test_reports/full175/iteration187_build.log`. Actual Q16/WP UI verified at1920×800 and390×844, bounding-rectangle overflow=[]; mobile nav opens/closes and closed sidebar does not paint. Header scrollWidth>clientWidth is valid ellipsis, NOT page overflow (actual right326<390).
- No source/auth data writes in final verification. Existing FU1750 read-only actor HAS report-view permission for SiteA; reading200 is correct, not a no-permission bug. No new external integration or mocked business API.

### Prioritized next work — still required
1. **P0:** genuine other-income history gap: `routers/other_income.py` DELETE `/entries/{entry_id}` physically deletes the financial source (line193 at review). Native current deletion was tested earlier, but dated immutable reversal/history was NOT repaired. Implement audited contra/native correction flow and verify historical bank/income/cash/report/export effects before certifying that journey. Do not casually change posted records or dates.
2. **P0:** independently derive and validate remaining Quick, detailed, comprehensive, operational and custom-reference report equations. Known candidate snapshots require review (e.g. cost/payment/salary distinctions); generic HTTP/scope reachability or one export token is insufficient.
3. **P0:** integrate separately verified report evidence into the resumable175 matrix, then complete ALL lifecycle/date/role/export/UI/source-link gates. Keep full175_certified=false until genuinely complete.
4. **P1:** wider nonzero operational inputs where native fields exist, positive restricted-role/source permissions, high-volume and concurrent performance. Never invent fuel/productivity inputs/PO workflows absent from native app.
5. **P1/P2:** remaining aggregate/source drilldowns and custom-reference bridges; immutable dated reconciliation snapshots remain a useful future enhancement.

## Latest user direction — sequential 15-batch plan (2026-10-28)
- User now explicitly wants **one report at a time**, with15 priority batches. Current task was list/planning only, not starting another broad testing/fixing pass.
- First9 priorities, in order: individual party/person ledgers; compiled totals; site cards; site transfers; P2; wallets; salary; roznamcha; stock.
- User clarified compiled totals means **all suppliers in one list, all sites, all materials, all staff**. Do not re-ask this or interpret it as only company profit comparison.
- Exact175-ID assignment and per-report execution/sign-off rules: **`/app/plan/report_15_batches.md`**. Validated15 batches,175 unique entries, none duplicated/missing. Counts: **4,19,8,13,6,2,10,4,19,17,5,13,20,19,16**.
- Batches10–15: purchasing/bills/challans/payments; government/other income/tax; banks/loans/FD/BG; company expenses/profit/cashflow; work programme/project progress; audit/checking/admin controls.
- **Next active report when execution begins: Batch1 → Q02 Supplier Transactions / individual supplier source ledger.** Then V38, Q12, S03. Reuse trustworthy prior evidence, but close applicable report-specific gates before moving on. No batch has been newly certified by this planning step.
- This user priority supersedes the previous broad next-task ordering. Known source defects remain real blockers: fix them as dependencies if they affect the active report; do not falsely certify an earlier report simply because its broken source is assigned to a later batch.

### Scope correction after the 15-batch list
- User: **"New mat banana kya tumhe mila mere 9 report jiski baat ki maine"**. No new/duplicate reports requested. Earlier175-ID grouping was broader than the actual screens and must not be treated as confirmed UI mapping.
- **Correct first target: existing `/ledgers` (`LedgersPage.js` / `ledgerAPI.getPartyLedger`) → individual supplier ledger**, NOT starting with a substituted Q02 Quick Report. This overrides the previous "Next active report Q02" line.
- Compiled views were located in existing **Current Status `/company-report`**: Concurrent Supplier Report; Concurrent Party (Except Suppliers); Concurrent Site Report (Site-wise); Concurrent Party Report (Site-wise), using existing aggregate/concurrent modals. Individual site cards are on this same page. Material-wise totals additionally exist in Inventory reports; do not invent a material tab in these four comparisons.
- Remaining named existing areas confirmed in App routes: Site Transfers, P2, Wallets, Salary, Roznamcha and Stock/Inventory. Detailed locations and caveat are at the top of `/app/plan/report_15_batches.md`. Planning clarification only; no application code changes or new tests run.

## Batch1 execution — supplier individual ledger verified (2026-10-28, iterations187–189)
- User requested **"Start batch1. In deep. Do not rush. Deep entry to report 100% journey"** and continuation without reconfirmation. Work is on existing `/ledgers`, NOT a replacement Q02/V38 screen. Batch1 and all175 are still incomplete.
- Supplier native fixture: `test_reports/batch1/supplier_ledger_journey.json`; original journal SHA preserved. Dated generic and supplier-specific openings, two sites, invoices, retention, withholding/remittance, partial payments, refund/reversal, advances, allocations and final settlement checked against independent input equations. Original concurrent same-key requests returned one payment ID and produced one cash/ledger effect. No financial writes in final fix verification.
- Backend fixes: `party_ledger_rows.py`, `trade_ledger.py`, `supplier_report_sources.py`, `supplier_report_math.py`, ledger routes and `party_ledger_export.py`. Dated openings are source rows, scoped carry is calculated separately, signed contras are not double-counted, withholding/retention are not duplicate cash/expense, source/event IDs are stable. Statement pagination retains whole-period totals; complete exports have no old200-row truncation. Proof references occupy separate rows rather than an oversized PDF cell.
- UI fixes: applied filters retained for exports; stale responses suppressed; custom dates remain usable; distinct debit/credit/source rows, single inline original-source expansion, permission-safe navigation and correct API-prefixed source URLs. Invalid source payloads show errors, NOT fabricated zero amounts. Two-decimal ledger money, negative refund summary signs and readable summary labels preserved. Attachments use the existing named component export.
- Same-day ordering uses normalized recorded timestamps with deterministic fallback; openings start their effective day and invoice precedes attached withholding. Native release/remittance timestamps now survive query projection and serialize safely.
- Evidence: `test_reports/iteration_189.json` independent final review found only timestamp projection remaining; main fixed it, then **17 focused backend/contract tests passed**, XML `test_reports/pytest/batch1_supplier_final_pass.xml`. Earlier independent UI checks **102/102 passed**. Final refund-only summary screenshot verified **−₹80.00**, desktop1920×800/mobile390×844 overflow=[]; frontend build passed (`test_reports/batch1/ledger_build.log`).
- Coverage: **63 native date/site combinations plus63 carry windows,22 native Excel/PDF pairs**, source/permission/cross-company/zero-state checks; actual native export fixture up to17 rows in the final refreshed evidence. **201/601-row export and601-row pagination checks are SYNTHETIC IN-MEMORY tests**, not601 native entries or large-company load certification. Simulated transport delays/non-JSON responses are browser robustness probes, not mocked business integrations. No unsupported credit-note/return module was invented.
- Final evidence folder: `test_reports/batch1/final_verification/`; generator `tests/batch1/supplier_final_evidence_summary.py`. Do not convert these test counts into175 report certifications. Read prior bank snapshots as historical evidence: later valid fixtures may change company totals.
- **P0 at iteration189:** remaining individual-party modes on the SAME `/ledgers` screen, one at a time. Labour-contractor/subcontractor subsequently verified below; staff/lender/applicable other-party types remain. Do not assume supplier equations fit every category. Related Q02/V38/Q12/S03 report IDs still need their own evidence if included later.
- **P1:** user's existing compiled comparisons → site cards → Site Transfers → P2 → Wallet → Salary → Roznamcha → Stock, then remaining inventory/backlog. **P2:** broader source drilldowns, immutable dated statement snapshots and separately evidenced scale testing.

## Batch1 trade modes — actual browser entry through final report (2026-10-28, iterations190–194)
- **Scope/status:** existing supplier financial regression + labour_contractor/subcontractor ledgers verified within recorded native scenarios. **NOT wholeBatch1/175 certification**, not a new report. No native standalone `labour` master type exists in the current company; no unsupported type, credit-note/return or work-measurement module was invented. Bills establish recorded liabilities, not independently measured work earned.
- Native API baseline: `test_reports/batch1/trade_journey.json` and `trade_evidence_summary.json`; dedicated native bank2000, final1140. Two real trade kinds covered dated generic openings, bills at two sites, retention/withholding, partial/allocated/unallocated payments, release, remittance, same-day refund, advance use and settlement. Exact input amounts are retained in the journal; old data was not rewritten to fit a balance.
- **Actual UI supplementary journey:** `test_reports/batch1/trade_ui_journey.json`, **postfix193 authoritative**. Two NEW labeled trade parties and separate bank opening500 datedApr1. Each has retention opening40 datedApr2 and tax opening7 datedApr3; real UI service bills41.23/53.47 datedApr10; release40 Apr11; partial cash20.01 Apr12; cash19.99 Apr13; tax remittance7 Apr14; bill-Pay41.23/53.47 Apr15. Existing20.01 was allocated without a second cash payment. Every accepted write has a captured native response/ID; rejected attempts remain as historical evidence.
- **Independent final bridge:** `500 − (41.23 + 53.47 + 40 + 40 + 7 + 7) = 311.30`. Both ledgers/positions/unapplied advances/retention/tax remaining0. Labour debit=credit88.23 (cash81.23 + withholding7); subcontractor debit=credit100.47 (cash93.47 + withholding7). Service bills create no inventory transactions. Original supplier journal and old trade bank1140 preserved.
- UI/business fixes: free-text **service/work versus stock** lines (`BillLineIdentity.jsx`); Decimal.js half-up line/tax/header calculation (`billPricing.js`, installed with yarn); native active payment-type resolution on bill-Pay and master retention-Pay (`tradePaymentType.js`, `opening_payment_type.py`). Existing material path retained. `SmartPartySelector` now honors stable test IDs. Bank name is supplied by tenant-scoped original-payment lookup; source pages/line tables/position panels show exact paise. Native reversal `source_payment_id` becomes ledger `reversal_of`, including a permission-aware original-payment link.
- Settlement fixes: `routers/supplier_settlements.py` includes real invoices PLUS explicitly labeled scoped/dated opening positions in cursor pagination, totals and allocation rows; openings are NOT new bills/costs. Opening links go to their native master screen. Read rows/links are outside the write form; only inputs/save use the actual canonical route grant `operations.supplier_settlements.edit`. No roles/auth/grants widened or changed.
- **Critical all-time fix:** previous missing-reversal sentinel9999 collided with a valid max-date cutoff and discarded unreversed allocations. `supplier_settlement.unreversed_at()` now means **absent reversal OR reversal strictly after cutoff**, reused in positions/summary. All-time, explicit9999 and Apr30 return consistent settled gross balances. Backend/formatter normalize signed zero; settled UI uses₹0.00 rather than hardcoded₹0.
- **Final independent194 evidence:** `/app/test_reports/iteration_194.json` and `/app/test_reports/batch1/trade_ui194/final_matrix.json`: **71/71 unique pytest cases (72 executions),291/291 UI observations**,12 cutoff/scope ledger snapshots,24 API exports,4 newly downloaded actual-UI XLSX/PDF exports. Includes prior supplier17 and GET-only trade16, new native15, precise pricing,9 SYNTHETIC read-only Mongo reversal-expression cases, granular-policy unit and source/journal immutability. These are TEST counts, not report counts. A-viewer/read_only see3 allowed source rows/links but no write form; B scope denied. Final desktop1920×800/mobile390×844 screenshots have no horizontal overflow.
- All final194 verification was **GET-only/no financial writes**. **NEVER replay** successful allocation/payment setup scripts190–193. Reuse closed fixture IDs; start any future cases in a separately journaled fixture. All3 journal SHA/source snapshots/banks were checked unchanged. Old193 XLSX/PDF files preserve wrong-gross defect evidence; they must not be compared as current exports. A testing-script redirection initially overwrote some193 screenshots; final scrolled194 screenshots are authoritative, so do not claim every old screenshot is immutable.
- **Attachment status remains BLOCKED/INACTIVE:** storage credentials absent; prior user-skipped keys were not re-requested or changed. Managed storage playbook checked, no fallback/public/local upload invented. Queued upload handler now counts non-2xx as failed, not success; 503 error test is **MOCKED UNIT transport only**, not a working live upload/download. Actual financial APIs/flows are NOT mocked.
- Native date inputs remain (working, not a new calendar redesign). Builds passed: `trade_ui_fixes_build.log`, `trade_final_fixes_build.log`, `trade_readonly_fix_build.log`. Current `/api/health` verified healthy/database connected after final tests.
- Operational incident: existing20:30 APScheduler regression overlapped hot reload and left an executor/subprocess blocking backend restart (502). Read-only RCA confirmed orphaned regression process; a safe supervisor recovery restored service, no source/auth/DB fixes. Permanent runner/shutdown isolation is **P1 operational follow-up**, not claimed solved by a restart.
- **Next P0:** staff ledger, then lender ledger and remaining applicable individual-party modes on `/ledgers`, each native entry→source→date/scope/reversal→export journey. Inspect actual salary/advance and loan/interest sources; the legacy route must not be assumed correct. WholeBatch1 is still in progress. **P1 product sequence unchanged:** existing compiled totals/comparisons, site cards, Site Transfers, P2, Wallet, Salary, Roznamcha, Stock, then rest of175/custom references. **P2:** saved immutable reconciliation checkpoints, remaining aggregate source drilldowns and separately evidenced large-company scale tests.


## Batch1 staff + lender ledgers — native entry → ledger → reports → bank reconciled (2026-11-12, iterations195–196)
- User: **"Resume batch 1. Giveyour best"**, then chose: fix loan error first, then fully test both ledgers; attachments **right after Batch1**; next order **Site cards → Site transfers → Totals/comparisons**; "Be sure 100%". Reply in Hinglish.
- **Root cause of the 404:** journey script called the banned legacy `POST /api/loans` (finance.py → `db.loans`, no dated contract, invisible to all reports) and `/api/loans/{id}/disbursements` (does not exist). Native routes are `/api/loans-v2`. The single legacy residue row was removed by exact id+company (preimage in journal `residue_cleanup`); superseded ops kept under journal `superseded`. Legacy `POST /api/loans` is still mounted (old tests use it) — UI never calls it.
- Journal/fixture: `test_reports/batch1/staff_lender_journey.json`, script `tests/batch1/staff_lender_journey.py` (resumable, recorded writes never replayed). Company FU1750, bank `B1StaffLender Bank` opening 300000 dated 2026-06-30.
- **Staff journey:** base 1000.07 + HRA → gross 1100.08, PF 120.01 → entitlement 980.07/month split A60/B40; dated arrears opening 300 (A), advance opening 50 (B), bank advance 200 (A), July recovery 150 (50 opening + 100 advance), refund 40 + reversal, recovery-100 reversal, payouts incl. two dated payout reversals (one through the actual Salary Payments UI dialog, then native repay). Final: salary payable 760.07, advance 200, net 560.07; Site A 328.04 / Site B 232.03. Reports agree: salary total-report (due-after-recovery 2210.14 − paid 1450.07 = 760.07), C3 per site, C1 payables/receivables.
- **Lender journey:** L1 drawdowns 50000+20000, interest 1000, principal 10000 + reversal, rate 12%→10% from 09-01, Oct prepay 500, refund 200, drawdown reversal 20000, pay 6500; L2 opening principal 30000 + prior interest 450 + prepaid credit 100, payments 450 (targeted) + 300. Hand-computed ACTUAL/365 interest matched engine to paise. Final 75107.42 = L1 44508.77 + L2 30598.65 (principal 75000 + unpaid 598.65 − prepaid 491.23). C5/source loan-interest/C1 agree. Bank closing 339799.93 (22 txns, each once). 10 lender guard probes (double reversal, excess refund, overdraw, backdated, close with balance, etc.) all 409 with zero writes.
- Fixes this session: `ledgerAPI.getSource` loan → `/loans-v2` (was 404 "Source details unavailable"); staff ledger `salary_recovered_net` + "Recovered from salary" card (entitlement − recovered − paid = payable visible); lender closed-status check case-insensitive; Salary module money now paise-exact (slips, payments, staff master, KPIs) + slip shows entitlement before recovery; ledger "Original staff advance" link; `/advances` site label derived from site_id (opening advances showed "Legacy site unassigned").
- Evidence: `tests/batch1/test_staff_lender_readonly.py` **29/29 pass** (XML `test_reports/pytest/iteration196_staff_lender_final.xml`); testing agent `test_reports/iteration_195.json` UI ~95% → both reported UI issues fixed and re-verified; prior Batch1 supplier/trade suites 98 pass + 3 pass via `run_trade194.py` runner (those suites MUST run through the runner; a plain combined run rewrites old journals/evidence — restored from HEAD). Frontend is a static build: run `yarn build` after UI edits (current build OK).
- RBAC as designed: single-site actors don't see 60/40 multi-site payroll slips (salary_scope); site-A viewer staff ledger −20.00 (arrears 180 − advance 200), lender only L1; exports 403 for viewers; opposing site 403; cross-company 404.
- **Remaining in Batch1:** configured party types `government` and `bank` still use the generic ledger path — unverified. Site picker lists out-of-scope site names to restricted viewers (data still 403-protected).
- **Next (user order):** P0 attachments storage (Emergent object storage, upload/download flow) → P1 Site cards → Site transfers → Totals/comparisons → P2/Wallet/Salary/Roznamcha/Stock → rest of 175. P2: harden orphaned regression subprocesses blocking reload.

## User direction 2026-11-12 (latest) — batches only
- Suggest ONLY the next batch/report from `/app/plan/report_15_batches.md`; no random feature ideas. Parked items are in that file under "Future — after Batch15" (govt/bank party ledgers, attachments, site-card source tracing, lender interest statement).
- Wrong/clutter features list: `/app/plan/wrong_features_list.md` — remove/hide only after user approval.
- Next: close Batch1 report IDs Q02, V38, Q12, S03 using existing fixtures, then Batch2 (19 compiled-total reports).

## Batch2 — Current Status popups + Suppliers step verified (2026-11-13, iterations197–198)
- User (Hinglish only): popups testing-agent desktop+mobile on the **0→full journey company FU1750**, then Suppliers step incl. labour contractors + subcontractors; every supplier total = its own ledger. Order stays: Current Status → **Suppliers (DONE)** → Sites → Materials → Staff.
- **Current Status / Company Insights popups (#40–#43 cards; shared `KpiDrilldownModals.js`)**: mobile popups were off-screen (mobile.css `translateZ(0)` on `[data-testid]`/`main` makes fixed elements relative) → special modals now `createPortal(document.body)` in `CompanyInsightsPage.js`. Amounts show paise (`positionParts.fmt`), remark/colour still rupee-rounded (custom). #43 Concurrent Party got date inputs, search-recomputed grand, persistent site chips, display serials. Latest-request-wins `useReport` hook. Subtitles no longer say KPI #33–36. CompanyReportPage local modal copies are unreachable (current_status_v1 returns no kpis) — left untouched.
- **Suppliers step reports: Q01, L01, V37, V39, V40, Q14, Q03, V41/L06/F11 (supplier families), V48.** Proof `tests/batch2/sup_tie.py` → 8 windows × (all/SiteA/SiteB) = 24 scopes, 192 party checks, 0 failures vs party ledger (closing/opening/payable/retention/tax/advance), raw Mongo (bills, payments, openings, releases, remittances), Current Status, sibling reports. `sup_rbac.py`: site viewers/read-only scoped, foreign site 403, 0 failures.
- Fixes: (1) `supplier_reports.py` new `period_party_opening` (dated party opening inside window) so Q01-family bridge closes: opening + bills + opening liability + opening TDS + party opening − TDS − cash = net (Jan2026: 0+250+100+0+100−10−390=50). (2) V48 `/reports/parties/transaction-summary` rebuilt on party ledger rows (bill side incl. openings, paid incl. TDS, balance before/period change/till end, status); export accepts `party_id`. (3) ReportsCenterPage: requires_party reports send `party_id`, no auto-load without party, 422 detail no longer crashes; summary/table money paise (`formatReportMoney`). (4) Global `toast.error` guard in `index.js` (array/object detail → text). (5) Outstanding rows titled "Family · Party/Loan no". Scoped report cache v168.
- Batch1 regression 103/103 pass after pinning lender all-time assertions to `EVIDENCE_DATE=2026-11-12` (interest accrues daily; expected numbers unchanged).
- Evidence: `test_reports/iteration_197.json`, `iteration_198.json` (97%, only V48 UI crash → fixed and self-verified via screenshot desktop+mobile), `test_reports/batch2/sup_tie.json`, `sup_rbac.json`, XML `pytest/iteration197_batch1_regression.xml`.
- Known/custom (not changed): Q01 keeps gross payable + unapplied advance when an opening credit was paid without allocation (net 0 equals ledger). Card "#40 (8 suppliers)" = active suppliers in master; popup lists those with entries.
- **Next (user order): Sites (Q06 Site Money Snapshot, E02 Site-wise Comparison) → Materials (Q08, N04, N05, I23) → Staff (Q11, Q13 + staff/loan/receipt/P2 families of V41/L06/F11).**

## Batch3 UI follow-ups + Batch4 Site Transfers verified (2026-11-14, iterations201–202)
- User (Hinglish): paise only in reports/report popups; single-site viewer sees own site's full salary; L02 Excel/PDF; Batch4 = every transfer on both sites, company total zero, transfer Excel/PDF tie. Order chosen: UI bugs first, then Batch4; if mismatch → fix code, NEVER touch data.
- Batch4 proof `tests/batch4/site_transfers_tie.py` → **30,402 checks, 0 failures** (14 windows × 7 scopes, owner + site_a/b viewers), JSON `test_reports/batch4/site_transfers_tie.json`. 4 transfers ST00001–ST00004; no bills/income from transfers; challans internal; stock moves on correct sites; card/drill/T07 company net = 0; N10/I17/D09 = T06; exports carry same rows/totals, PDF opens.
- UI fixes (iteration_202, 13/13 pass): Total Transfers plain count; one header/back arrow on /reports/site-transfers and on every Detailed Report (ReportShell onBack/actions); T08 route labels; Status/Keyword filters wired (same options as D09); distinct catalog descriptions; Yes/No booleans + humanised status/kind/type; PartBDrill Escape + no raw *_id columns; Simple Reports/Detailed Reports money with paise; J26 margin %; Reports Center period shows 'Custom dates'; L02 viewer sees project name (name-only raw lookup, budgets still scoped; cache key v5).
- Data question answered: FU1750 contains only journey-entered data (incl. deliberate reversal-probe entries). Other preview companies (old test cos, SYNTHETIC load company LO2600 with 600k bills, PE9301 perf probe) still exist separately; NOT deleted — needs explicit user approval.
- Remaining optional: readable exports (labelled headers, no raw UUID cols); duplicate Site/Party panels on non-transfer Detailed Reports.
- **Next (batch order):** Batch5 P2 per `/app/plan/report_15_batches.md` (user previously also mentioned Government Bank Ledgers as P1).

## Batch5 close-out + Batch1–5 cross-sync (2026-11-15, iterations203–204)
- User (Hinglish): "jo karna hai karo, be logical, mera custom logic touch mat karna"; D10 duplicate filter → agent's choice; next = Batch6 (Z01/Z02); "everything should talk to each other… before starting, check Batch1–5 are in sync".
- UI polish: /p2 dashboard paise + cancelled deals listed with CANCELLED badge (dashboard = P01 deal_row incl. cancelled; supplier summary shows "N cancelled"); cancelled deal detail labels "Declared commission / Reversed on <date>"; Detailed Reports ONE filter panel (old ReportFilterPanel removed on all detailed reports), D10 label follows loaded view, singular "Record", contra chip, human dates, FLAT commission in ₹, P2 Status hidden for receipts/expenses, testids `detailed-filter-*`, `detailed-p2-view-*`; site dropdown limited to actor's sites; failed load clears old cards. P2 report tables: '—' for empty mode/last4, Title-case modes (UPI/Bank/Cash), human dates, nowrap date/ref columns, YTD/UPI labels.
- Readable exports (`report_export.py`): transfer-only labels/columns (From/To Site, Transfer No, Site) apply only to transfer payloads; acronyms UPI/YTD/GST/TDS/%; '—' for empty mode/last4/reference; modes Title-case.
- **RBAC sync fix:** `/api/detailed-reports/{bills,payments,challans,roznamcha,other-income,inventory-transactions,total-expense,p2-deals}` now use `scoped_sites()` (site-only actors default to own sites, other site → 403); salary-payments uses Salary-module `salary_payment_pipeline`; `/api/other-expenses/summary` scoped too. Before: site viewers saw ALL sites' bills/payments in Detailed Reports.
- **Salary share consistency:** `salary_site_shares()` in `other_expenses.py` (paise shares per payment by staff allocation, remainder to last site) used by Other Expenses summary and Detailed total-expense → a site's salary is identical with/without a site filter (was: Site B filter showed whole 1550.08). By-site split moved 1 paisa (A 920.04 / B 630.04).
- Evidence: `tests/sync15/cross_sync.py` (stock ↔ Inventory page ↔ N05 ↔ site-cost; bank closing on 4 screens = independent raw sum of every module; every native entry appears once in its Detailed Report; dashboard = raw; viewer scope) **574/0** → `test_reports/sync15/cross_sync.json`. Re-runs: Batch1 pytest 103/103, sup/cs/site/mat/staff ties 0 fail, site cards 8693/0, exports 328/0, transfers 30364/0 (test updated: readable export prints identical Breakdown once), p2_tie 3337/0, p2_cross_tie 238/0, all RBAC suites 0 fail, testing-agent `backend/tests/batch5/test_iter204_site_scope_rbac.py` 27/27. Iteration report `test_reports/iteration_204.json`.
- Test fixes (oracle bugs, not app): staff_tie used `cancelled_date` (field is `cancellation_date`); RBAC/Batch1 tests used deleted XX0000 → now JO2026 owner (cross-company) and new **JO2026 no-access employee 9000000209** (created via normal signup + approve, zero grants).
- Known/not changed: `/api/sites` lists all company sites to site viewers (needed by transfer forms); UI dropdowns now filter. Other Expenses salary still uses current staff-master allocation (legacy/custom), not slip site_costs.
- **Next: Batch6 Wallet (Z01 wallet-balances, Z02 transfers-summary)** — FU1750 has 3 wallets (Office 120 opening, SiteA, one Staff), transfers Office→SiteA 50, SiteA→Staff 20, P2 cash collection 1000.5, deliberate reversal-probe entries. Missing journeys: Site B wallet, staff→site / returns to office, debit adjustment, inactive wallet. Open question for user: cash payments from Payments module (e.g., PAY00010 staff advance 30 cash) do not debit any wallet.

## Batch6 Wallet + Factory Cash Wallet — VERIFIED (2026-11-15, iteration205)
- User rules (Hinglish): Office wallet renamed **Factory Cash Wallet**; EVERY cash outflow (payments, expenses, staff advance, salary, loan) is paid from it via `backend/factory_cash.py` (prepare_cash/commit_cash/resync_cash); insufficient dated cash → 409 "Factory Cash Wallet: …" ("payment rok do"); cancelled cash payment restores exactly the original (CASH_PAYMENT_REVERSAL credit); cash coming in goes to no wallet. Old cash (PAY00010 ₹30) linked via `/api/roznamcha/factory-cash/link-existing`.
- New UI: `components/wallet/{CashWalletCard,FactoryCashHint,FactoryCashPanel,RenameWalletDialog,CancelPaymentDialog,PaymentCancelState}.jsx`; PaymentDetailPage **Cancel** button for manual payments (dated contra via `/api/payments/{id}/reverse`, reason ≥5, local-date default ≥ payment date), cancelled/contra banners, "Cancelled" chip in Payments list, wallet money in paise (Wallet Setup, wallet ledger, hint/panel), quick Transfer/Spend gated by `finance.roznamcha.create`.
- Evidence: API journey `tests/batch6/wallet_journey.py` (NEVER re-run) → journal `test_reports/batch6/wallet_journey.json`; GET-only oracle `tests/batch6/wallet_tie.py` **2197 checks / 0 failures**; testing agent `test_reports/iteration_205.json` 100% (UI journey PAY00070/2026-27 ₹3.75 cash → REV00071/2026-27 cancel; Factory 996.00 → 992.25 → 996.00; ledger RZ00030 debit / RZ00031 credit). Final balances: Factory 996.00, SiteA 20.00, SiteB 5.25, Staff1 55.00, Staff2 0.00 (inactive).
- Known/not changed: after a successful create the Payment form returns to the list (existing behaviour).
- **Next (user choice): Government + Bank party ledgers on `/ledgers` (milan / reconciliation), then Batch7.**

## Government + Bank party ledgers (milan) — VERIFIED (2026-11-15, iteration206)
- User choice: **"Supplier jaisa: kharcha sirf bill par"** — Government/Bank parties settle exactly like suppliers: cost = bill only; every payment (bill-linked, opening or advance) only settles the ledger (fixed double-count of bill + payment). Staff and lenders keep their own engines.
- Backend: `deps.get_payable_party_types` now = all types except staff/lender; `/api/ledgers/{id}` uses `trade_ledger` for every non-staff/lender party (legacy generic path removed); `settles_liability()` sets `cost_basis=liability_settlement` on create/update; `current_status_comparisons.OWN_ENGINE={staff,lender}`; V38 `party_report_sources` same statement; Opening Balances master allows dated `party` openings for govt/bank (follows payable types).
- Frontend: `components/ledger/settlementParty.js` (isSettlementParty) → Bill detail Invoice-settlement + settlement panels, Payment detail settlement panel, Payment form pending bills for govt/bank; Bill form lists active master bill types (not lender ones) and maps `party_type_code`; payment header shows master payment-type label; ledger closing card says "Settled" at 0; settlement panel label "Not linked to a bill" (testid unchanged `settlement-unallocated`).
- Masters added via API: bill types `government_bill`, `bank_charges_bill`; payment types `govt_fee`, `bank_charges`; bank "B7 GovtBank Bank" (opening 5000 @2026-09-14); parties "B7 Govt Mining Office" (government, Site A) and "B7 Bank Charges Desk" (bank, Site B).
- Journey `tests/govtbank/govt_bank_journey.py` (journaled, NEVER edit payloads) → `test_reports/govtbank/govt_bank_journey.json`: BILL00014–18, PAY00072–83 (REV00076, REV00083 cancels), 2 rejected probes (cross-site allocation, cash beyond Factory cash). Final: both party ledgers 0.00; B7 bank 3466.75; **Factory Cash Wallet 786.75** (996.00 − 150.25 − 59.00).
- Evidence: GET-only oracle `tests/govtbank/govt_bank_tie.py` **5175 checks / 0 failures** (ledger × 20 windows × 4 scopes, Q12, V38, V48, Q01, C1, Current Status, bill positions, bank book, Factory cash legs, Excel/PDF, site viewers, read-only 403, cross-company 404). Regressions after the change: wallet_tie 2215/0 (EXPECTED Factory updated to 786.75), batch2 site_tie 1956/0 (oracle fixed: cash expense money + govt/bank payable), site_cards_tie 8707/0, sup_tie 0 fails (11 parties), cs_ledger_tie 0, cs_source_tie 126/0. UI `test_reports/iteration_206.json` 100% (read-only).
- Run tie scripts ONE AT A TIME — parallel runs trigger Cloudflare 429.
- Known (existing Batch1 behaviour, unchanged): a payment that clears a generic dated opening can't be linked to it, so summary shows payable_now = unapplied_advance (net 0).
- Next: Batch7 per `/app/plan/report_15_batches.md`.

## Owner-only "Reset Company Data" (2026-11-15) — for clearing LIVE data
- User (Hindi): "Live का सारा data delete कर दो… Features पे कुछ नहीं होना चाहिए." Agent cannot write production, so built an in-app owner-only reset that the user runs on live after deploy. Choices: delete entries AND masters; only the pressing owner's company; NO backup (permanent).
- Backend `routers/company_reset.py`: `GET /api/admin/company-reset/preview`, `POST /api/admin/company-reset {company_code, confirm_text:"DELETE"}` (extra=forbid; is_owner required; route policies admin.access_control.view/delete). Deletes every company_id doc in every collection except KEEP (companies, users, roles/permissions/designations, settings, party/payment/bill types, salary/wp templates, platform/support/lock/version collections); keeps OFFICE site + its project + its system wp stage, the current business command and `company_data_reset` audit rows; non-owner users' assigned sites pruned (+access_revision); revisions/bank cache bumped. Runs inside the business-command lock; deletes are concurrent (semaphore 12). Numbering restarts at 00001.
- Frontend `pages/CompanyResetPage.js` at `/admin/company-reset` (sidebar Settings → "Reset Company Data", ownerOnly), counts list, button enabled only for exact company code + DELETE.
- Verified: curl negatives (wrong code 400, wrong word 400, extra 422, non-owner 403); UI iteration207 (non-owner blocked, disabled states, mobile); main agent ran a real UI reset on throwaway preview company RE9911 (129 deleted; OFFICE + types + logins kept; employee sites cleared; new site/party/bank/bill BILL00001 created fine; dashboard OK); FU1750/JO2026 counts unchanged (only login audit rows). RE9911 then removed from preview.
- User must redeploy, then on LIVE: login as owner → Settings → Reset Company Data → type company code + DELETE.

## Batch 7 — Salary, payroll & CTC reports S01–S07 + CTC01–03 (2026-11-16) — DONE
- Backend `routers/salary_v2.py`: `/api/salary-v2/reports/{salary-register,site-cost-summary,staff-ledger-summary,payment-status,components-breakdown,designation-summary,total-report}` + `/api/salary-v2/ctc-reports/{site-wise,month-wise,period-wise}`; filters month / date_from / date_to / site_id (multi). Frontend `/salary/reports` (`components/salary/SalaryReportConfig.js`, `SalaryReportView.jsx`).
- Journey `tests/batch7/salary_journey.py` (B7TEST staff → advance 1500 → Sep/Oct slips → bank+cash payouts, 1 reversal, 4 rejected probes) → oracle `salary_tie.py` **6539 checks / 0 failures**; UI iteration_208 passed.
- Cleanup (user: "Test ke baad hata do", "Sirf test wali entries delete karo"): `tests/batch7/cleanup.py` removed only B7TEST docs (110 docs incl. 56 journey audit rows), restored number series + Factory Cash 786.75; 0 references left anywhere; DB vs pre_journey = only login audit rows; `report_matrix.py` + `compare_matrix.py`: **357/357 surfaces numerically identical to before** (`test_reports/batch7/cleanup_result.json`). Backup `/app/.cleanup-snapshots/batch7/pre_cleanup.json.gz`.
- Dashboard "Fresh Start Guide/Checklist" dropped by user — do NOT build.
- Next: Batch 8 per `/app/plan/report_15_batches.md`.

## Batch 8 — Roznamcha Z03 Site Cash Spent, Z04 Staff Cash Spent, Z05 Pending Unchecked, D06 (2026-11-16) — DONE
- User (Hinglish): all reports together; test only with a fresh 0→end journey; **test data KEPT** ("Rehne do" — he will delete everything himself at the end; old data doesn't matter). He also ticked Batch 9 (Stock) → do it next, one batch at a time.
- Backend: new `cash_spent_views.py` (wallet_view delegates Z03–Z05): rows = dated roznamcha_expenses (reversal = negative row) with RZ entry no, paid_to, purpose, staff, kind, "Reverses" entry no; summary spent/reversed/net + checked/pending/rejected; groups `sites` (Z03/Z05) / `staff` (Z04); staff/wallet-type filters use all company wallets (site viewer + staff filter fixed); keyword searches paid_to/purpose/entry no. Catalog codes Z01–Z05 + real descriptions. D06 cards get `entry_no` + `kind`, keyword also searches purpose. `wallet_ledger.py` total_expenses now nets reversals (was adding them). Roznamcha check/reject now writes an audit log.
- Frontend: generic `components/reports/SectionReportView.jsx` (SalaryReportView is now a wrapper, `salary-*` testids unchanged); `components/wallet/cashReportConfig.js`; RoznamchaReportsPage single header (ReportShell onBack/actions, wide for Z03–Z05), Z04 Staff filter, advanced filters now actually sent; ReportHomeGrid shows codes; D06 TxnCard shows RZ no / paid_to / reversal badge, rejected chip red, raw ids hidden; "Total Wallets" shown as a count.
- Journey `tests/batch8/rozn_journey.py` (NEVER re-run writes) → `test_reports/batch8/rozn_journey.json`: B8 Cash Staff + B8 Staff Wallet, imprest 300/200, 6 expenses (incl. 10-31/11-01 edge, ₹0.35), check/reject, 3 reversals, returns, wallet closed; 16 probes rejected. Final: B8 wallet 0 (inactive), Site A wallet 20, **Factory Cash 625.80**.
- Evidence: GET-only oracle `tests/batch8/rozn_tie.py` **4603 checks / 0 failures** (8 windows × 4 scopes delta = journey, Z03=D06, Z04⊂Z03, Z05=unchecked, A+B=AB=All, Z01 wallet cash = Z03, ledgers, filters, Excel/PDF, viewers/read-only/cross-company, audit). UI `test_reports/iteration_209.json` 12/12 (LOW polish items fixed after).
- Next: Batch 9 (Stock/Inventory, 19 reports) per plan.

## Batch 9 — Stock/Inventory 19 reports (N01–N03, N06–N09, I13, I14, I16, I18–I22, I24, D13, Q04, V46) + Demo login (2026-11-17) — DONE
- Journey `tests/batch9/stock_journey.py` (NEVER re-run writes) → `test_reports/batch9/stock_journey.json`. Final B9: A Cement 35 bag ₹13,172.35 · A Steel 180.5 ₹11,281.25 · B Cement 78 ₹30,264.58 · B Steel 200 ₹12,350.00 · B Bricks 2000 ₹17,000.00. FU1750 total stock ₹1,63,980.18 (11 positions).
- GET-only oracle `tests/batch9/stock_tie.py` **2381 checks / 0 failures** (8 windows × 4 scopes; cross-report equalities; exports; viewers/read-only/cross-company; probes). Oracle deltas corrected: 14 stock docs, 3 challans (2 supplier + 1 internal site_to_site transfer challan).
- Fixes: PDF export crashed (500) on rows taller than a page → `report_export.py` Table `splitInRow=1`. `tests/batch9/export_probe.py`: 18 reports × raw/readable × Excel/PDF = 72 OK. I13 adds `zero_stock_items` section so the Zero Stock count is traceable.
- UI: `SourcePositionReport.jsx` counts no longer shown as ₹ (COUNTISH/MONEYISH suffix rules; reorder_level/min_stock/deficit = quantities); collapsed rows now show Item · Supplier · Site · Qty · ₹Value · @rate · doc no (supplier rows show names, V46 "Best supplier @ rate", movement rows txn no + type). Inventory exports (N-series page, Reports Center inventory + V46) use readable export. Global Toaster moved to bottom-right (offset above chat bubble) so toasts never cover header Export buttons. D13 Item filter testid `detailed-filter-item`.
- Login page: preview-only "Demo IDs" panel (`demo-login-panel`, chips `demo-login-{fu-owner,fu-site-a,fu-read-only,jo-owner,jo-accountant,jo-storekeeper}`); tap = fill code+phone only (user choice), then Sign In. Hidden outside *.preview.emergentagent.com/localhost. LoginPage is exempt from the control-policy plugin (no manifest change).
- UI test `test_reports/iteration_211.json` (all flows pass; 3 display bugs + toast overlap fixed after and self-verified).
- Open product question (not changed): V46/Q04 also list service/charge bill lines (Inspection Fee, BG Commission) as "items".
- Next: Batch 10 per `/app/plan/report_15_batches.md`.

## Insight section (2026-11-17) — DONE (iteration_212 all pass + fixes self-verified)
- Sidebar "Insight": Material Rates `/insights/material-rates` (reports.parties), Low Stock Alert `/insights/low-stock`, Stock Table `/insights/stock-table` (reports.inventory_reports). Pages in `pages/insights/`, shared `components/insights/InsightKit.jsx` (useScopedSites filters by canAccessSite; StatGrid uses own `.insight-stats` class because `styles/mobile.css` forces `.grid-cols-2` to 1 col <640px).
- V46 backend split (`supplier_rate_comparison.py`): material = line item_id in item master; `comparisons`/`supplier_rates` materials only, `fees_and_charges` separate, `paid_above_best` per row + summary `paid_above_best_rate`, `fee_and_charge_lines`. Tie updated (2429/0).
- Low Stock = N03 rows + last purchase (N06 sources) → order qty (deficit), last supplier/rate, est cost; Copy list (WhatsApp text) + Excel. Home `components/home/LowStockAlertCard.jsx` (tap → page; follows Home site filter).
- Stock Table = N01 positions: sortable list (status/qty/value/reorder), status chips, as-of date, Item × Site matrix, Excel.
- Generic `components/reports/SortableTable.jsx` (+ `reportFormat.js` shared display): sort, search, sticky header, totals (money; qty only single unit; never rates or signed movement rows). `SourcePositionReport tableToggle` → Cards/Table toggle (persisted `sitepe.reportView`) used in Inventory Reports + Reports Center inventory section.
- New onClick handlers registered in `controlPolicyManifest.json` via `node scripts/missing-control-policies.cjs <files>`.

## Batch 10 — Registers (Bill/Payment/Challan/GRN, Q22–Q26 F02 F03 I15 D01 D02 D04 V42 L03 L04 L09 O49 O59) (2026-11-17) — DONE
- `/reports/old` Bill/Payment/Challan Register tabs now render the elite `SectionReportView` (same menu); reversal/refund = separate rose minus rows (desktop inset accent, mobile card border); loan reversals link via cash mirror. Details + evidence in `CHANGELOG.md` (Batch 10). Tie 7416/0 with journey, 6993/0 after cleanup; UI iteration_213/214 pass.
- B10 TEST journey removed after testing (user: "Test ke baad hata do") with `tests/batch10/cleanup.py`; FU1750 counts = pre-journey. Next: Batch 11 per `/app/plan/report_15_batches.md`.

## Batch 11 — Govt receipts, other income, tax, receivables (F04 F09 F12 D03 D08) (2026-11-17) — DONE
- Elite `SectionReportView` via `incomeReportConfig.js` (registerView by report_name): D03/D08 in `/reports/detailed` (shell now wide for elite tables), F04/F09/F12 in `/reports/advanced`. User choice "Naye elite design se badal do": the Other Income page's 3 old reports (`/api/other-income/reports/{source-wise,all-source,ledger}`) now return the SAME site-scoped D08 payload (old ones were company-wide → Site viewer could see other sites; fixed, 403 for out-of-scope site). Other income delete = hard delete + full entry in audit log (user choice).
- Evidence: `tests/batch11/income_tie.py` **4395 / 0** with journey (8 windows × 4 scopes), **2986 / 0** after cleanup; UI `test_reports/iteration_215.json` 100% (polish fixed after: wide shell, "Total Total" mobile label, Cash label, F12 receipt rows named "REC… · RA…", Reports Center mobile header stack, clearer load error toast).
- B11 TEST journey removed (user: "Test ke baad hata do") via `tests/batch11/cleanup.py` (journey command preimages + journey-id docs); FU1750 counts = journey `pre_counts` (only login audit rows added). Next: Batch 12 per `/app/plan/report_15_batches.md` (user: "Seedha Batch 12 shuru karo").

## Batch 12 — Bank book / reconciliation, loans, interest, FD/BG (L07 R02 F10 Q15 D11 R01 D12 G01–G06) (2026-11-17) — DONE
- User choices: Finance section on Reports page; old Loan/Bank Book screens → elite design; delete TEST entries after testing; then start Batch 13 directly. "Elegant, powerful, and perfect."
- `/reports` home has `FinanceReportsSection` (Bank · Loans & Interest · FD & Bank Guarantee, 13 links with codes) deep-linking (`?open=`) into the owning pages, all rendered by `SectionReportView` via `financeReportConfig.js`. Details/evidence in `CHANGELOG.md` (Batch 12).
- Tie 3903/0 with journey, 2485/0 after cleanup; UI iteration_216 100%. B12 TEST journey removed via `tests/batch12/cleanup.py`; FU1750 counts = journey pre_counts. Next: Batch 13 (Q16–Q21, F01, F05–F07, D05, E01, E03–E09, L05) per `/app/plan/report_15_batches.md`.

## Batch 13 — Profit, Kharcha & Cash Flow (Q16–Q21, F01, F05–F07, D05, E01, E03–E09, L05) + owner accounting rule (2026-11-18) — DONE
- **Owner's rule (binding, do not use textbook accounting):** kharcha = bill raised / salary earned / interest earned (paid amount never matters); advance = kharcha on the day given until adjusted; closed-loan interest = kharcha; govt receipt income = gross − retention, TDS/GST/other = kharcha on receipt date (net effect = cheque), retention (and any deduction refund) = income on the day it actually comes; IT adjustment/write-off changes no profit. Central code: `backend/profit_rules.py`; Insights (`routers/reports_simple.py`) and Q21 (`company_analysis_report.py`) use it → Q21 difference 0 for every window/site filter (loan interest now site-scoped in Insights).
- Govt receipt UI: form shows Govt bill → Cut by govt (cross) → Cheque amount + kharcha/retention notes (old treatment selects removed); detail page `ReceiptBreakdown`, `RetentionTracker` ("Retention Received" button, many parts, dated), `DeductionTracker` (Refund Received / Adjusted in IT), `ReceiptEvents` history. Receipts list: 6 tiles incl. retention held/received.
- Q21: bridge title, Break-even chip, "Site transfers (net)" column + "Company level" row so site total = Insights net profit; F07/Insights margins 2 decimals; Insights card renamed "Retention Held (not income yet)".
- Tests: `test_reports/iteration_219.json` (13/14 → fixed; pytest `tests/batch13/test_t1_*.py` 14/14). B13 TEST journey + later receipt test events removed via `tests/batch13/cleanup.py` (counts = pre_counts; only login audits added). Next: **Batch 14** (J28–J36, WPS1–5, WPT1–2, WPM1–3).

## Batch 14 — Work Programme, Material vs Plan, Progress (J28–J36, WPT1–2, WPM1–3, WPS1–5) (2026-11-18) — DONE
- Owner choices: progress "kaam kitna hua" = Work done % (WP achieved) in its own column beside Govt billed % (never used as progress); material = target AND executed both shown, every fark in its own column (Executed − target qty/value, WP − stock qty/value) and highlighted; new "Work Programme & Progress" section on the Reports page; Batch14 TEST entries deleted after testing. Critical slip = more than 20 pts behind (high > 10, medium any).
- Backend: `wp_sources.py`, `wp_progress_reports.py`, `wp_material_reports.py`, `project_activity_reports.py`; routes `/api/wp-reports/{S1..S5,T1,T2,M1..M3}` and `/api/reports/projects/{progress-tracking … monthly-review}` (site filter via report guard).
- Frontend: `progressReportConfig.js` (diff() highlight flags), `SectionReportView.jsx` (DIFF tones: up/down/any; no qty total across mixed units), `ProgressReportsSection.jsx` on `/reports`, `WP_ReportsPage.js` elite views.
- Evidence: `tests/batch14/{snapshot,journey,check,cleanup}.py`; check 76/76 hand-worked; `test_reports/iteration_220.json` frontend 100%. Cleanup applied: 63 TEST docs deleted, 2 stock positions + 2 number series restored; FU1750 = snapshot (only 10 login audits added).

## Backups · Monthly Lender Statements · Site Card Trace (2026-11-19) — DONE (parked features activated before Batch 15)
- User: "world best level perfect, elegant, and powerful"; plan approved; real restore + Undo test on FU1750 approved; Lender Statements link in 3 places (Loans header, Reports Finance LS01, sidebar).
- Backups `/settings/backups` (owner = Super Admin; admins read-only; others denied, sidebar item hidden): health strip (status protected / first_run / no_backup / attention / setup_required), nightly 2:00 AM IST cron, day-wise timeline + kind filters, detail sheet (facts, Check backup, Excel of backup, In-backup-vs-now module grid), Restore dialog (type RESTORE → safety copy → restore → recount) with Undo + persistent undo banner, "Download all data (Excel)". Restores run inside the business command (company lock) so they are serialized.
- Lender statements `/loans/statements`: month chips + select, status banner (up_to_date / stale + re-make + "PDF as made" / running / not_saved + Make & save / site_live for site-scoped users), KPI strip, loan table (desktop) / cards (mobile), preview with opening→closing, dated movements, day-wise interest working (P × R × days/365) and paise tie seal; PDF/Excel per loan and all loans. Cron on the 1st 2:30 AM IST. Fixed backend months "saved" flag.
- Site trace: Trace button on every Current Status site card + Grand Total (`SiteCardTracePanel.jsx`); card value vs sum of entries per line, Matches/Differs seals, 3 bridges, tap line → existing drilldown on top, Excel trace pack. Grand trace hidden when a site filter is applied. Current Status / drilldown / trace default "today" now IST.
- Files: `pages/BackupPage.js`, `components/backups/*`, `pages/MonthlyLenderStatementsPage.js`, `components/lender/*`, `components/reports/SiteCardTracePanel.jsx`, `services/fileDownload.js`; backend `routers/backup.py`, `routers/lender_statements.py`, `routers/site_trace.py`. Backup files under `/app/backups/{companies,statements}` are now gitignored.
- Tests: `test_reports/iteration_221.json` (backend 20/20, all UI flows; real restore 1,258 records + undo 1,259, all business modules change 0 afterwards); mobile/overflow + polish fixes self-verified; `tests/test_backups_lender_trace.py` 20/20 after fixes.
- Next: Batch 15 per `/app/plan/report_15_batches.md` (audit, checking, approval, admin control reports). Backlog: file/attachment storage (bill photos); streaming Excel export for very large companies.

## Screen-jaisa export (Ledger, Company Insights, Current Status) + Party-wise purchases (2026-11-24) — DONE in preview, not live
- PDF = print page built from the screen's own cards (`components/print/PrintSheet.jsx`); Excel in screen order (`utils/screenExcel.js`); only these three screens changed.
- Party-wise purchased material with site names, totals first, challan / bill on tap: `routers/party_purchases.py`, `components/reports/PartyPurchases.jsx` on Real Stock Status (Part E) and WP Reports (Purchases card).
- Tests: `test_reports/iteration_259.json` (backend 13/13, frontend 100%).

## Payment 0-box fix · one pricing rule for Challan + Bill (optional GST per charge) · Tracking quarter / half-year / year (2026-11-24) — DONE in preview, not live
- Owner report (live): payment amount became 10x (typed digits joined the 0 in the box); challan discount not reflected in the final figure; wanted tracking for quarter / half-year / year too.
- Number boxes: `frontend/src/hooks/useNumberBox.js` used by shared `components/ui/input.jsx` (every type=number box).
- Pricing: `components/ledger/billPricing.js` + `components/entry/PricingParts.jsx`; forms `ChallanFormPage.js`, `BillFormPage.js`; detail pages show "of which on charges". Backend fields `transport_gst_percent`, `labour_gst_percent`, `other_gst_percent`; `transaction_validation.py` (charge_gst, paise rounding), `routers/transactions.py`, `receipt_invoicing.py`.
- Final amount everywhere: `routers/kpi.py`, `routers/dashboard.py` recent activity, `routers/reports_comprehensive.py` transaction summary, `pages/BillsPage.js` list + CSV.
- Tracking: `routers/employee_tracking.py` (366-day limit, lean mode over 92 days, `user_id`, `days`), `EmployeeTrackingPage.js`, `components/tracking/{TrackingParts.jsx,trackingFormat.js,trackingExport.js}`.
- Tests: `test_reports/iteration_262.json` (backend 15/15, UI green); `tests/test_pricing_tracking_iter262.py`; regression 74 passed; old-entry no-change update proved (totals + party ledger same). Stale test `test_step9_access_tracking.py::test_sections_grid_shape` updated for the "Company Drive" section.
- Test entries left in ST7301 (preview): CH00013–CH00018, BILL00008, BILL00009 and TEST_iter262 challans.

## 2026-11-24/25 — Audit (CA) book + PC from Factory Cash Wallet (preview)
- New: `/audit-book` page, `backend/audit_book.py`, `routers/audit_book.py`, right `finance.audit_book.view/export`, Owner-only section-wise "Left out" tab, PDF / Excel of In Audit rows.
- New: `backend/pc_cash.py`; `pc_entries.py` create / edit / reverse / check call it; `routers/transactions.py` verify_entry hooks for `pc_entries`; `company_cash_report.py` PC purpose; ledger labels.
- Tests: iteration_263 (15/15), rule matrix + access grant + generic checking self-run, old PC tests 37/37.

## 2026-11-25 — CA Master Book (preview, not live)
- New: `backend/ca_book/` (reports, tax, lens, share, tally, desk), `routers/ca_book.py`, `routers/ca_portal.py`; `/audit-book` tabs CA Master Book / Tally / Share with CA; `/ca/<token>` secret link page; CA-only sign-in (`ca_only`); optional `supplier_invoice_no` on Bills.
- Tests: `tests/test_ca_book.py` 15/15, `tests/test_ca_book_iter264.py` 8/8, `tests/test_audit_pc_iter263.py` 15/15; `test_reports/iteration_264.json` (backend 23/23; frontend = smoke of the owner's four tabs only). Main agent browser run: CA sign-in confinement, secret link gate / code / exit, phone width, checker denied.
- Not clicked through on screen: download buttons, Share screen actions (make / switch / renew link, CA sign-in make / edit / PIN reset), Tally ledger rename, Supplier invoice no in the Bill form, view-without-export staff, link with download OFF, screen regression of Bill / Challan / Payment / Users / Universal Report.

## 2026-11-25 (b) — Universal Report: Current Status first, own chapter order, every site's card (preview, not live)
- `universal_book/book.py` (chapter order, `arranged`), `filters.py` (`BookState.order`), `chapters_company.py` (`site_cards` in the Current Status chapter), `pdf.py` (`whole` cards and their headings stay together), `components/universal/BookBuilder.jsx` (numbered chapter list with number box, arrows, reset), `services/universalBook.js` (`EMPTY.order`), 4 control-policy entries.
- Tests: `tests/test_universal_order_iter265.py` 14/14; regression iter260 + deep 48/48, iter261 16/16, `test_ca_book.py` 15/15. Browser run by the main agent (desktop + phone). No testing agent run.

## 2026-11-25 (c) — Universal Report: picked site cards, saved usual chapter order, download buttons screen-checked (preview, not live)
- New: `universal_book/usual.py`, `components/universal/SiteCardsPick.jsx`, `PUT /api/universal-report/usual-order`, `BookState.card_site_ids`. Changed: `book.py` (check, estimate), `chapters_company.py` (`site_cards` chosen), `pdf.py` (`lead_room`), `monthly.py` (usual order), `routers/universal_report.py`, `route_policies.json`, `BookBuilder.jsx`, `UniversalReportPage.js`, `services/universalBook.js`, 7 control-policy entries.
- Tests: `tests/test_universal_cards_usual_iter266.py` 16/16; regression 78/78 + 16/16 + 15/15; `test_reports/iteration_265.json` (screen run by the testing agent, 5 items skipped by it and then run by the main agent on the final build); download buttons + Copy link checked on screen with sha256 match.


## 2026-11-27 — Old list + Audit Book pocket (iterations 277–280, PREVIEW ONLY)
- Done + tested: Approve From Report (Report se Checking, same rules as Checking page, reason required for reject/flag); Morning Control Email (7:00 AM IST, max 3 confirmed owner emails, counts only; real scheduled send NOT yet seen); IST default dates; busy-retry on Company Insights.
- Audit fixes (tested): A06 company-scoped name lookups; A12 after-save summary repair (projections.py); A13 fresh inactive-site check on every write; A21 stock count asks before approving if stock moved after count (StockMovedDialog); A50 restore reads every list back and compares records + money (PARTIAL: no staging restore / interruption proof yet); A51 CI fails closed when 0 tests parsed.
- Investigated, safe, guard test added: A42 report cache identity (company+user+sites+access); A31 fast dashboard path stays off until certified.
- Checking pending list: up to 500 per type (oldest first) with real total + note when more are waiting (was silent cut at 100).
- Tests: iteration_280 frontend 100% (S1–S6); backend regression 22 files pass. Do NOT run test_check_rules_api_iter278.py (mutates WA2606).
- Still open: A50 staging restore, other Audit Book items, old-list leftovers (Budget backdate, BG/FD current status, Aggregate date range, CA Master Book controls, "Dildol" site), morning/haazri cron real-send proof, 10 lakh users load proof.


## 2026-11-27 — Cash rules + common-person lender (iteration 282, PREVIEW ONLY)
- Owner rule: Payment page cannot make a cash payment (new or bank->cash edit; old cash entries may stay cash). Cash goes out via Wallet (Individual, party ledger) or Daily Kharch. Salary / staff advance / loan kisht cash unchanged (owner asked to discuss only).
- Loans: "Naya lender jodo" inside Create Loan (also Parties page). Drawdown can be "Cash — Factory wallet me jama" (roznamcha CREDIT LOAN_CASH_RECEIPT, reversal DEBIT); bank drawdown unchanged. Lender ledger marks cash drawdowns; cash-flow report shows Loan drawdowns bank/cash split.
- No Factory Cash wallet => clear error + Wallet Setup link. Live JO2026 has NO Factory Cash wallet yet (deployer RCA); prod DB has no JEELIVE company.
- Tests: test_cash_rules_lender_iter281.py (3 pass), iteration_282 frontend+backend 100%. Not deployed to live.


## 2026-11-27 — Cash wallet choice for salary / staff advance / loan kisht (iteration 284, PREVIEW ONLY)
- New CashWalletPicker on Salary slip Pay, Salary Payments form, /salary/old, Staff Advance (cash) and Loan Payment (cash). Default = Factory Cash wallet (unchanged); or any wallet the person may use (GET /api/daily-kharch/options).
- Backend: factory_cash.pick_wallet; prepare_cash/cash_precheck take wallet_id; request field pay_from_wallet_id on SalaryPaymentRequest, SalaryEntry, AdvanceCreate, PayReq. Not enough cash on that date => 409 before any write. Wallet ledger narration names Staff advance / Salary / Loan kisht.
- Tests: test_cash_wallet_choice_iter283.py (4 pass) + iter281 (3 pass); iteration_284 frontend 100% of reachable (slip Pay dialog not clicked: no slip with balance in WA2606). Not deployed.


## 2026-11-27 — Cash Day Book (iterations 285–286, PREVIEW ONLY)
- Page /reports/cash-day-book (sidebar Roznamcha > Cash Day Book). GET /api/reports/cash-day-book?date_from&date_to&site_ids (backend/cash_day_book.py).
- Site-wise segments: Date, Wallet/Bank, Kya, Kisko/Kisse, Kis kaam ke liye, Aaya, Gaya, Ref. IN includes loan cash, P2 (wallet cash + bank), Govt receipt NET cheque amount; transfers listed apart (never in/out); wallet-wise opening/in/out/transfer/closing; owner also sees cash outside wallets (old cash payments, Other Income cash).
- Universal ReportFilterPanel (site + date presets, All Time = up to today) + separate one-day PDF/Excel download + on-screen range export.
- Access: new permission reports.cash_day_book.view (Role Access section "Expenses & Daily Kharch", NOT auto-given to old roles); non-boss sees only wallets ticked with balance, cheques/P2 only with those view rights. Site filter picks rows; wallet table stays whole-wallet (labelled).
- Tests: test_cash_day_book_iter285.py (6) + test_cash_day_book_public_iter286.py (9) pass; iteration_286 UI pass after All Time fix.


## 2026-11-28 — 14-pocket plan, pockets 11–14: inactive-site proof, real delete, 7-day photo delete, 120-day archive (iterations 297–300, PREVIEW ONLY)
- Pocket 11 (iteration_297): Make inactive proves Before = After on every report number of the site; drift re-activates the site. memory/INACTIVE_SITE_SABOOT.md.
- Pocket 12 (iteration_298): Supabase real delete with read-back, old built-in files moved to Supabase (8 files / 8,814,478 bytes), "Storage ki buniyaad" block. memory/PHOTO_DELETE_BUNIYAAD.md.
- Pocket 13 (iteration_299): owner-only per-company switch (OFF everywhere), 7 days with Restore / Stop, nightly delete with certificate Excel / PDF; entries untouched. memory/PHOTO_7DIN_DELETE.md.
- Pocket 14 (iteration_300): photo older than 120 days by entry date AND upload moves to the second private bucket `sitepe-archive` (copy -> size + fingerprint asked from storage -> pointer -> working copy deleted last); preview stays; "Archive" chip; "Working aur Archive shelf" block on Photo Storage; runs in the existing 2:30 AM job; inactive-site delete also deletes from the archive. memory/PHOTO_120DIN_ARCHIVE.md.
- After iteration_300 (own tests only): a photo whose bytes are not in storage / whose size differs from the register is set aside once and no longer stops the night for the others; amber block with names; read-only reader tests/tools/p14_storage_check.py; the tester's break suite no longer deletes its TEST files itself.
- Tests 2026-11-28: test_photo_archive_iter305.py 13/13, test_photo_archive_break_iter300.py 12/12, regression (p11 + p12 + p13 + morning mail) 88/88.
- Not proven in Preview: platform scheduler really firing, mail really arriving, restore on Live data. Not deployed.


## 2026-11-29 — Salary TDS jama, Slip PDF + company logo, PAN everywhere, Labour deals (iterations 325–334, PREVIEW ONLY)
- K1: `salary_report_status.py` no longer crashes on old slips without dated history (JO2026 payment-status 500 -> 200).
- N1: optional PAN in every individual form (staff PAN lives on the staff's Individual: `backend/staff_pan.py`; `components/parties/panRule.js`).
- T1-T6: `salary_tds.py`, `salary_tds_deposits.py`, `routers/salary_tds.py` (GET /api/salary-tds/pending, POST /deposits, POST /deposits/{id}/cancel), TDS Register tab + Excel sheet "Salary TDS", Checking type "Salary TDS deposit" (27 types), bank books / CA / Tally / liabilities / cash flow. Frontend `components/tds/*`.
- D1-D2: `salary_slip_pdf.py` (GET /api/salary-v2/slips/{id}/pdf, ?payments=true), `company_logo.py` + `routers/company_logo.py` (/api/company/logo), `components/salary/SlipPdfButtons.jsx`, `CompanyLogoButton.jsx`. PDFs are never stored.
- L1-L7: `labour_deals.py`, `labour_kist.py`, 6 routes under /api/labour-register (deals, parts, status, kist-bill), entry field `deal_part_id`, contractor report `parts` + Excel sheet "Hisse", frontend `components/labour/DealsTab.jsx`, `DealDialog.jsx`, `PartFields.jsx`, `KistBillDialog.jsx`, bill page card. Guide: memory/LABOUR_DEALS_GUIDE.md.
- L8: Deals tab phone layout (stacked part blocks below 768 px).
- Tests: iter325-iter333 own suites 54 green; `test_reports/iteration_334.json` backend 54/54, frontend 100%, 0 issues; main-agent screen flows (deal, kist, deposit + cancel, munshi view, 390 px). Route policies 888; 41 Labour control-policy entries.
- Not proven: phone share sheet into WhatsApp on a real device; anything on Live.



## 2026-11-29 (late night) — Phase 2 Checking speed + Phase 3 speed pockets (iterations 335–336, PREVIEW ONLY)
- Checking (`pages/CheckingPage.js`): memo `EntryCardView`, `ShowMore` ("Showing 50 of N" / "Show K more"), oldest first, `searchText` + 200 ms `searchQuery`, `useDeferredValue` for tab / sites / search / drawn count, drawn count resets on any filter change, site filter options include sites of waiting entries; phone card text no longer squeezed. Backend `GET /api/checking/pending?light=true` (`PENDING_LIGHT_KEYS`, Drive files whole); `checkingAPI.getPendingEntries` sends light. Manifest +4 local keys (`scripts/policy-rules-checking-speed.json`). Test `tests/test_checking_light_iter335.py` (7). Tool `tests/tools/a_checking_snap.py`.
- `components/access/AccessBoundary.jsx`: `/` -> Dashboard / first allowed screen.
- `components/alerts/AlertSlot.jsx` (+ `useAlertAnswered` in TrackingAlert, HaazriAlert, OwnerAlertBanner; Layout wraps them).
- `staff_ledger.py`: `staff_sources_many`, `sources_until`, `staff_statement`; `universal_book/positions.py` batch for staff parties. Tools `tests/tools/b_dues_probe.py` (OLD_CODE=1 loads /root/old_*.py), `b_dues_compare.py`.
- `routers/reports_inventory.py` low-stock `card=true`; `components/home/LowStockAlertCard.jsx`. Test `tests/test_low_stock_card_iter336.py` (6).
- `components/StableBlock.jsx`; Payments / Bills / Challans pages defer list loading + rows.
- `App.js`: ScrollDebugBanner lazy, only with ?debugScroll.
- Proof files: test_reports/phase2_snaps/*, test_reports/phase3_snaps/*; iteration_335.json, iteration_336.json.


## 2026-11-30 — Budget "Salaries" + FD four buttons (PREVIEW ONLY)
- `budget_actuals.py`: `auto_sources` list, `OLD_SALARY`; Salaries head = slip salary + old Salary Entry screen cash (incl. its reversals), each rupee once. Basis text updated. Test `tests/test_budget_old_salary_iter337.py` (4), tool `tests/tools/s_budget_salary_probe.py`.
- `routers/fd_bg.py` intent-summary: record-only FD counted, money not added; `record_only` counts. `components/fdbg/BreakIntent.jsx` note line + top-aligned buttons. Test `tests/test_fd_four_buttons_iter338.py` (2); `test_fd_bg_card_blocks_iter291.py` assertion now "equal".


## 2026-11-30 — Total Party Dues counts bill TDS (PREVIEW ONLY)
- `routers/reports_simple.py`: `_type_dues` uses `liability_expression()`; `BILL_TDS_TYPES`; `_dues_line`; `total_party_dues` `tds_total`; cache `company:detailed-v6`.
- `routers/kpi_drilldown.py`: `_drilldown_dues_by_type` bill TDS (column / card only when present).
- `components/insights/TotalDuesModal.jsx` Bill TDS column, detail, bottom note; `components/PaymentDuesModals.js` Bill TDS tile + formula.
- Tests `tests/test_party_dues_bill_tds_iter339.py` (5); tool `tests/tools/d_party_dues_snap.py`; iteration_337.json.


## 2026-11-30 (later) — Total Party Dues = every party's ledger (PREVIEW ONLY)
- NEW `backend/party_dues_card.py`. `routers/reports_simple.py` Dues cards + `total_party_dues` rewritten on it (cache `company:detailed-v7`; lender interest-only override removed). `routers/kpi_drilldown.py` dues_by_type on it.
- `components/insights/TotalDuesModal.jsx` rewritten; `components/PaymentDuesModals.js` DuesByTypeModal.
- Tests `tests/test_party_dues_ledger_iter340.py` (7), `tests/test_party_dues_bill_tds_iter339.py` (5, rewritten).

## 2026-12-01 — Plan Phase 1 complete (PREVIEW ONLY)
- Money 2-decimal display, Challan list fit, popup guard, BG Purposes + required free FD, FD/BG Edit/Delete, Masters Edit/Delete/History, Android Yes/No + guide zip 3.1.0. Tests iter343 + iter344 pass.

## 2026-12-02 — Masters early delete warning, friendly History + Go to list, friendly FD/BG Checking popup, single Apply on FD&BG Reports (PREVIEW ONLY). Tests iter345 + iter346 pass.

## 2026-12-03 — Subcontract S2 (Site Works <-> Work Programme sync) + S3 (Subcontract tab, theka design)
- New: routers/site_works_wp.py, subcontracts.py, routers/subcontracts.py, components/masters/WpSyncDialog.jsx, components/labour/subcontract/* (9 files), tests/test_subcontract_s2_s3.py.
- Changed (additive): routers/site_works.py (add_work, /site-works/in-use), master_changes.py (site_works in-use check, in_use_map match), server.py (router + indexes), backup_service.py, record_scope.py, global_audit/names.py, route_policies.json (+12), controlPolicyManifest.json, historyPlaces.js, SiteWorksTab.jsx, LabourRegisterPage.js (new tab).
- Verified: iteration_350 + iteration_351 (100%).

## 2026-12-03 (b) — Theka Print + Subcontract S4 + Kaam Progress
- New: backend/subcontract_pdf.py; frontend subcontract/ThekaPdfButton.jsx, entryTheka.jsx, ThekaProgress.jsx; tests/test_subcontract_s4.py.
- Changed: subcontracts.py (entry_theka, measured, progress_of, price_entry, lr_theka index), labour_register.py (entry_fields theka branch, THEKA_KEYS, sc_record in Bill baaki filter), routers/labour_register.py (work_id, outside_theka), register_billing.py (both sides, sc_record claim filter), checking_types.py (marks, charge_on label, HIDDEN sc_record), routers/subcontracts.py (pdf route), route_policies.json (+1), LabourEntryForm.jsx, lrKit.jsx, LabourRegisterPage.js, RegisterBillDialog.jsx, ThekaCard.jsx, SubcontractTab.jsx, controlPolicyManifest.json.
- Verified: iteration_352 + iteration_353 (100%).

## 2026-12-02 Subcontract S5 bill + S6 retention + Rate re-apply
- backend/subcontract_billing.py, routers/subcontract_bills.py (billable / preview / create / edit, no delete); subcontracts.py reprice preview/apply (Owner/Super Admin); corrections.py + transactions.py guards (generic edit / adjustment blocked for subcontract bills); Fixed-change guard on theka edit; Hinglish refusal when retention already released.
- Frontend: ScBillDialog + BillEntriesPick / BillFixedPick / BillKatautiFields / BillRetentionFields / BillSummary, ThekaBills (last 3 + 'Sab N bills dikhao'), RetentionReleaseDialog, RepriceDialog, ScBillFacts (Bill page + Checking, held/released), PaymentFormPage retention note.
- Tested: iteration_354 (backend 59/59, frontend all flows). Cleaned probe data on iter352 fixture theka (TEST rate version removed, entries cancelled, BILL00237 entry removed).

## 2026-12-03 Subcontract S7 report
- backend/subcontract_report.py + GET /api/labour-register/subcontracts/report (route policy: labour_register view; handler needs money view). Shared bills split by kaam + Fixed share (paise exact); bina-bill as of To uses the bill's own date; ledger from supplier_report.
- Frontend: pages/SubcontractReportPage.js, components/labour/subcontract/report/{scReportKit.js, ScReportFilters, ScReportTiles, ContractorSegment, ThekaReportCard}; App route + pagePolicies; SC7 row in ProgressReportsSection; 'Report' link in SubcontractTab.
- Tested: iteration_355 (backend 28/28, frontend all flows); follow-ups fixed (bina-bill as of To, period labels on ledger strip, no 5000 cap, no filters on a no-permission screen).

## 2026-12-03 S8 Labour Deals freeze
- backend/labour_deals.py (FROZEN, not_frozen, part_for_entry rule, list frozen flag), backend/labour_kist.py (kist refused). Frontend: LabourRegisterPage (tab 'Purane Deals', kist top button removed, subtitle), DealsTab (frozen note, no write buttons, 'Ruka hua' chip), LabourEntryForm (no part picker for new entries). S7 report default To = IST today.
- Tested: iteration_356 (backend 11/11, frontend 100%).

## 2026-12-03 Lean Context skill saved
- /app/memory/product/lean-context/{SKILL.md, ctx.py, EMERGENT_NOTES.md}. ctx.py run in this pod: email, 3 phones (IN/US/UK), card, Aadhaar, PAN masked and restored exactly; date, amount, year, IP left alone; run() keeps tail + exit code; poll() survives errors; note()/changed()/wipe_pii() work. No app code changed.

## 2026-12-03 Names: Work / Subcontract / Subcontractor / Old Deals
- Wording sweep across Subcontract pocket (tab, cards, dialogs, entry picker, bills, report, Excel/PDF, theka PDF -> SUBCONTRACT SHEET), Site Works master, Old Deals tab + backend messages. No data / API / testid change. subcontracts.shown() shows stored 'Theka ...' history rows as 'Subcontract ...'. rangeExportKit: optional detail.title (default unchanged). Tests updated (iter352, iter353) + new test_subcontract_wording_iter357.py. iteration_357 passed.

## 2026-12-03 — Subcontractor Statement PDF, Work Disconnect, S9 Owner app Subcontract (Preview)
- Statement: `backend/subcontract_statement.py`, `GET /api/labour-register/subcontracts/statement/{party_id}`; buttons `ScStatementButtons.jsx` on each S7 contractor segment (Download; phone WhatsApp / Share). Ties to /ledgers statement closing to the paisa; no Checking / remarks / Fixed plan.
- Work Disconnect: `POST /api/masters/site-works/{work_id}/unlink-wp` (Owner / Super Admin, reason); Site Works WP cell 'Disconnect'. Same name relinks on next sync (owner choice).
- S9: `owner_app/r_subcontract.py` (subcontract.report / .contractor / .cards), `/files/subcontract-statement/{party_id}`, `registry.allowed` `also`; guide 3.2.0 (58 reports).
- Tests: test_subcontract_statement (4), test_work_disconnect (2), test_owner_app_s9_subcontract (4), test_iter358_statement_disconnect_s9 (6); iteration_358.


## 2026-12-03 — Client Portal Phase 1 (Preview)
- 12 pockets of the approved plan: Client Companies master + tags; Settings → Client Portal (switches, ticks, downloads, website, keys); one-time link door + read-only session; light page `/api/client-portal/app` (filters, drill-down, Excel / PDF, mobile); guard + auto-stop + rate limit; Check (manual / nightly / after code change) + access log + Global History "Client Portal" lines; client transfer lines (outside site name only there); Current Status, Site Cost, Cash Day Book (no wallet opening / closing), Subcontract report / ledger / cards / Statement PDF; guide zip.
- Fixes after iteration_359: View as client opened two tabs (one-time code used by the Settings tab) → one tab only; Check time stale (read from raw doc); site chip squeezing the name → own row; rotated old key now ends its open pages at expiry.
- Tests: 25 passed (p1 11, guard 4, agent extra 10).


## 2026-12-03 — Client Portal Phase 2 (Preview)
- Total Party Dues, Dues & Advance Book, Individual ledger for clients; Individuals only from the client's sites; lender / bank / government hidden; party / type gates; site-driven lists.
- After iteration_360: missing type → 400; p1_extra teardown keeps P13's own tag; p2_extra fixture makes and removes its own client (no key file); unique repeated testids; Check rows hidden while running.
- Tests: 57 passed (guard 4, p1 11, p1_extra 10, p2 5, p2_extra 27).

## 2026-12-05 — Phase 12 Deep API Audit (preview only)
- Route registry 1023 = baseline, 0 unreviewed; no-sign-in probe 1974 calls all refused; cross-company GET (599 x2) and write (215) probes: 0 leaks, victim unchanged.
- Site isolation fixed for site-limited people: recent activity, outstanding payables / receivables / receivable entries, company insights (403), Real Stock Status (input narrowed before the frozen handler), expense-category options, site-transfer KPIs, source bank book, WP cascade-check / run-alerts, edit other site, cost centers. Owner answers unchanged.
- UI wording for site-limited people (dashboard "Your sites", Insights card hidden, "Bank book · your sites").
- Tools: backend/tests/tools/p12_*.py; tests: test_p12_site_scope_iter410.py (8), test_t1_iter411_p12_exact_values.py (8); report iteration_406.json.

## 2026-12-05 (b) — Speed pockets after Phase 12 (owner: "Site-trace 26 s, Backup Excel 14-40 s, Owner-app check 11 s — perfect kro") — PREVIEW only
- Root cause of the 26 s site-trace / 14 s backup file in the owner sweep: the all-entries Excel was built on the server's single event loop and froze every other request for ~20 s.
- Pocket 1 Backup Excel: backend/heavy_work.py makes the file in its own helper process (one at a time, waits max 45 s then 503 "try again", helper ends after each job, killed if the person leaves, parent-death watchdog); data_workbook.py writes each row's own cells (History sheet = 32k rows x 1990 columns) + SparseSheet (xlsxwriter 3.2.9 only) + cached secret check; live Excel skips lists the Excel never shows; backup_format.py (NEVER_COPIED / pack / unpack(skip)) shared; create_backup packs off the loop. Byte-identical files for 7 companies. ST7301: live 23.3 -> ~10.5 s, backup 14 -> ~7.6 s; health ping while a file is made 5.55 s -> 0.05 s.
- Pocket 2 Owner-app check: current_status_comparisons reads every staff party's sources once (staff_sources_many, the Universal Report's way) -> Site parties 2.4 -> 0.3-0.55 s, 128 snapshots identical; Report check reads each website address once per check (Reader memo=True) and checks 4 reports at a time -> ST7301 10.5 -> ~2.2-2.8 s, identical answers for 4 actors.
- Pocket 3 Site-trace: 0.8 s alone; under the same 4-parallel sweep now ~1.3 s (was 26 s). Sweep slow list 9 -> 2 (only the two Excel files queuing), same status counts, 0 5xx.
- Tests: test_heavy_excel_iter412.py (4), test_speed_check_iter413.py (3), testing agent test_t1_speed_pockets_iter414.py (5); report iteration_407.json 100%.

## 2026-12-05 (c) — Compact History sheet + remaining reports (PREVIEW only)
- All-entries / backup Excel "History" sheet: 10 columns (When, Who, Action, Module, Entry, Site, What Changed, IP Address, Entry Record ID, Change ID)
  instead of one column per field ever changed (~2000). One row per change record, nothing dropped; "What Changed" = "Field: old → new; ..." for edits,
  "Field: value; ..." for new / deleted entries, "Only time stamp / counter changed" for timer-only saves, cut at ~1500 characters with "… +N more"
  (the app's History screen keeps the whole change). Ids shown as names / numbers where the workbook knows them; old ('party') and new ('parties')
  log names share one Module name; secrets never written. Read Me explains the sheet. Every other sheet unchanged (sheets before History byte-identical,
  all others same cell values; 5 companies). ST7301: build 9.6 -> ~4.1 s, file 8.8 -> 4.3 MB; live Excel ~6.5 s, backup Excel ~5 s.
- Rule-change (Pehle / Baad) Excel 0.06-0.14 s and lender statement month / PDF / Excel 0.01-0.31 s on their own; ~1 s worst while big files are made.
  Their 23 s / 14 s in the old sweep came only from the Excel freezing the server (fixed in speed pocket 1) — no code change needed; tests keep them < 3 s.
- Tests: test_heavy_excel_iter412.py (5), test_speed_check_iter413.py (4), testing agent test_t1_history_sheet_iter415.py (7); report iteration_408.json 100%.
- Honest note: under 4 clients hammering heavy reports nonstop, the single server worker is the limit (owner-app check ~11 s each), not the Excel.

## 2026-12-06 — Speed Plan Phase 1 (Preview)
Full numbers: /app/memory/speed/SPEED_MAP.md (section 7). Tested: iteration_409 (frontend 7/7, backend 12/12) + tests/test_speed_guards_iter416.py.
- P1 map: speed_map.py / speed_ops.py (DB trips + scans) / speed_writes.py / speed_load.py / speed_same.py / screens_check.pw.txt.
- P2: App frame (Layout) lazy + preloaded -> main.js 212 -> 144 KB gzip; login on Slow 4G ~0.45 s sooner.
- P3: measured only (screens already ask light copies; guard is one concurrent round trip; no permission caching — role grant edits do not bump access_revision).
- P4: index audit_signins_by_user (User activity sign-in counts no longer read whole history).
- P5: per-GET memo of the Part-B site table and lender loans/site names -> Site trace 862 -> 277 trips (836 -> 254 ms), Home showcase 438 -> 243, Dues book 428 -> 233, Report check 2821 -> 1957 (2.4 -> 2.0 s). Same answers proven.
- P6: shared rules audited — already shared via MongoDB (shared_state.py); no change.
- P7: one worker ~90-106 everyday answers/s; app CPU 3-8 ms per request. 1 lakh active people (~5,000/s) needs ~25-50 workers; Live has 2. Platform scaling question sent to Emergent support.
- P8: speed guards test (same answers, trip budgets, login code size).
Open: Report check first run 2.0 s (target 0.5 s) needs a remembered-answer cache across requests (Phase 2); Monday-mail slow-report line not built;
test_backups_lender_trace.py has 4 stale expectations (month / FU1750 values) from before; S1 supervisor sees a harmless console 403 for saved filters (permission not ticked).

## 2026-12-06 (b) — Lean Audit Phase 1 (Preview)
Plan: /app/plan/plan.md (lean audit). Notes: /app/memory/lean/NOTES.md, kit card /app/memory/lean/KIT_CARD.md, ledger/census json in /app/memory/lean/.
Tested: iteration_410 (backend 100%, frontend 100%) + tests/test_lean_trial1_iter417.py, test_lean_trial23_iter418.py, test_lean_audit_scope_iter419.py.
- Fixed: Profit-by-site fast path counted a final Rejected govt receipt's gross amount (profit_site_batch._gross_receipts).
- Fixed: async-export bills/payments CSV now has a 'Checking' column (Rejected row says 'Rejected (counts nowhere)').
- Fixed: /api/audit-logs (Audit trail) site scope for site-limited people (+ filter type list scoped).
- Checked, no change: Final-Rejected in ledgers/Excel/balances/lists; Checking maker/2nd-opinion code paths; client portal walls.
- Side effects of re-running old write tests (no deletion done): one TEST Rs 1 challan in ST7301 (iter375 probe); REC00003/REC00016
  re-decided by iter371 and ended Checked as before. These tests are listed in lean/NOTES.md as not for read-only work.
Next: Phase 2 module-by-module audit (money -> Checking -> permissions/privacy -> reports -> owner app -> files/backups -> screens -> speed).

## 2026-12-06 (c) — Lean Audit Phase 2, part 1: Money + Checking — DONE IN PREVIEW, NOT LIVE
Tested: iteration_411 (backend, read-only, no critical) + tests/test_lean_money_checking_iter420.py (6 passed). Notes: lean/NOTES.md.
- Checked, no change: 758 party ledgers (9 companies) add up paisa-exact; Dues Book / Site parties / Total party dues / Party
  aggregate = ledger closing; 430 bills + 987 payments each in their ledger once with own amount; no Rejected/cancelled rows.
- Checked, no change: no Checked/2nd Opinion/Rejected decision survived a content Edit; 162 Current Status drill-downs count no
  final Rejected entry (2 Rejected P2 deals shown at 0 named REJECTED in a reference list - by design).
- Fixed: Site trace bridges (Total Expense, Status) used the old card formula -> false 'not matching' on 7 sites + 2 grand; now the
  live card rule (Advance to Supplier + Site transfer kharcha). Card numbers untouched.
- Fixed (text only): dashboard contract metadata wording for status/total_expense/advance_to_supplier (endpoint flag is off).
Next: Phase 2 part 2 - permissions/privacy, then reports, owner app, files/backups/schedules, screens, speed.

## 2026-12-06 (d) — Lean Audit Phase 2, part 2: Permissions, Reports, Rejected badge, Owner app pipeline — DONE IN PREVIEW, NOT LIVE
Tested: iteration_412 + iteration_413 (frontend, no retest), tests/test_lean_perm_reports_iter421.py (6 passed),
tests/test_lean_badge_app_iter422.py (4 passed), owner app suites p1/p2/p3/s9 (56 passed). Notes: lean/NOTES.md pockets A-D.
- Checked, no change: permissions (1024 routes, no-sign-in 0 bad, other company 0 hits, 8599 denied-right checks all 403,
  14 site-limited people 0 other-site canaries); reports vs ledgers (333 outstanding numbers, registers 0 problems, 114 reports
  JSON = Excel 79,426 numbers, 101 ledger Excels). Kept as notes: 5 'not verified' old rows, 1 old slipless salary party (WA2606).
- New: Rejected badge, last 30 days IST, own sites only: GET /api/rejected-counts (26 modules); clickable badge on Bills / Payments /
  Challans / Expenses / Govt receipts lists; count pill on the other 21 module lists; module-wise strip on Checking.
- Owner app pipeline (app itself not built yet): every report + tap level = website numbers for the same person (9 owners,
  14 limited); Report Check ok. Fixed: Total Party Dues -> one type no longer needs the Party Types master right (was 403).
Next: Phase 2 part 3 - files/backups/schedules, then screens, then speed.

## 2026-12-06 (e) — Lean Audit Phase 2, part 3: Client Portal + CA doors, Files, Backups, Schedules — DONE IN PREVIEW, NOT LIVE
Tested: iteration_414 (backend, 100%, no retest), tests/test_lean_portals_iter423.py (2) + tests/test_lean_files_backups_iter424.py (4).
- Checked, no change: Client Portal pages carry no other site / PII / internal column, client token opens no website route;
  CA link and CA sign-in stay inside the shared site + period, downloads Off refused, Off ends the session.
- Fixed: salary payment photos now follow the Salary payments wall (site-limited people saw the photo list of payments their
  salary list hides). Other photos unchanged; every live file's bytes match the stored fingerprint.
- Checked, no change: 9/9 companies backup 'protected', newest nightly whole and reopened (88,741 records), 30-day keep;
  crons.yml contract and secret checks ok. Note: preview nights miss when the preview pod sleeps (production not seen here).
Next: Phase 2 part 4 - Screens, then Speed.

## 2026-12-06 (f) Lean Audit Phase 2 part 4 - Mobile screens, Rejected lists, Live nights (PREVIEW code; Live only read)
- Mobile screen audit (small Android 360 + iPhone 390): tool backend/tests/tools/lean/mobile_audit.py measures sideways scroll
  (document AND the page area app-main-content), cut totals, taps < 32 px, labels/icons pushed out of buttons, long text spilling,
  page errors, failed calls, writes on open. Final naapa: Owner 238 page-visits, CEO 14, site-limited supervisor 232 -> all 0
  (only POST is universal-report/estimate, a size estimate). Left by rule: frozen /company-report (F8) ~5 px over on 360 + 10 px money text.
- Fixes (mobile only, desktop same): mobile.css PHASE 16 (.tap-32 class, checkbox label 32 px), .text-xs 10 -> 11 px under 480 px;
  tap-32 on small links/icon buttons (report source links, Drive pill, alert pills, stock links, Roznamcha payment link, inventory edit,
  report back, masters link, signup links, Other Income/WP matrix delete, Budget pencils, stock clear x, CEO menu); heart badge shrink-0;
  header rows wrap (FD, BG, Salary payroll/slips, WP matrix + legend, CI pipeline, Other Income, Parties tabs); CI failure text breaks;
  Other Expenses breakdown rows fit (bar hidden < 640 px); CEO: date range wraps, broadcast columns stack, type tiles auto-fit, company tabs scroll.
  Small font bumps to 11 px: Real Stock badge totals, subcontract 'Fixed + plan' line, Payments TDS line.
  A first global button min-width rule squeezed text buttons (iteration_416) and was removed.
- Rejected pills on Loans / P2 / FD / BG open the same page's Rejected-only list (iteration_415 + polish; guard test_lean_rejected_rows_iter425 passes).
- Live Night Check (deployer, read-only, RCA_bf5d170d): nightly backup + morning mail ran and succeeded every night IST 11-30..12-06,
  0 failed rows, all 11 companies have a fresh remote-verified copy. Notes: monthly-book night row left 'running' on 12-01/03/04
  (the book waits 1 h in memory; a server restart cuts it; the 7 AM catch-up makes it) - bookkeeping only, not fixed yet;
  off-server copies 11-29..12-02 missing (key was not set then), fine from 12-03; one company failed 12-04 (network), fine next night.
- Tests: iteration_416 (found regression), 417 (fixed, found sideways page area), 418 (all fixed, retest_needed false);
  guard backend/tests/test_lean_mobile_iter426.py (2 passed).
Next: optional LOW - chevrons/alert X/budget icons to 32 px wide; monthly-book interrupted-row bookkeeping; then Speed.

## 2026-12-06 (g) Mobile polish follow-up (PREVIEW)
- Taps now must be >= 32 wide AND tall: tap-32 on table expand chevron (ResponsiveTable), red alert close X (Tracking/Owner alert strips),
  Roznamcha wallet icons, salary payout Edit, lender PDF/Excel icons, Universal Report chapters Clear, Budget month arrows;
  Parties type tabs smaller side padding on phones; CEO broadcast type tiles minmax 72 px (3 per row on phones, 5 on desktop).
- Naapa: Owner 238, CEO 14, site-limited 232 page-visits -> 0 sideways (frozen /company-report left), 0 cut, 0 small taps, 0 squeezed, 0 errors.
  iteration_419: frontend 100%, retest_needed false. Guard test_lean_mobile_iter426 2 passed.
- Found, NOT changed (auth, needs owner OK): login form's company-code box turns letters to CAPS, the CEO check is exact,
  so a CEO code with small letters fails from the form ("Invalid credentials") - reproduced on Preview; Live value not checked.

## 2026-12-06 (h) Live reports: stale files, Checking order, Speed Phase 2 (PREVIEW code; Live after next publish)
- Live RCA (deployer, read-only): A) Settings / Universal Report error once then OK = browser held old screen files after
  5 releases that day (old file gone). Fix App.js lazyRetry: after 3 failed tries of a screen file, one quiet reload
  (sessionStorage 'sp-code-reload-at', at most once a minute); background warm-up never reloads. B) wallet->supplier payment:
  no data defect on Live (19/19 mirrors ok, pending, far below 500); the new one sat at the bottom of oldest-first list.
- Checking: owner chose oldest first + 'Nayi pehle' button (GET /api/checking/pending?newest=true sorts the 500 window newest first);
  the 'X waiting · sabse purani/nayi N · M aur baaki' note moved to the top. Every 2nd Opinion (flagged) entry is now always
  listed outside the 500 window (tab counts no longer change with the order); total = shown + not shown. Card right part wraps on phones.
- Speed Phase 2: shared_state.py builds the Upstash TLS address from the saved REST URL + token (REDIS_URL still wins), keys carry
  a per-database prefix (Preview and Live never mix), and Redis is used only if its median PING <= REDIS_MAX_RTT_MS (30).
  Preview measured 212 ms -> 'SHARED_STATE|redis too far ... MongoDB kept' (Mongo here 0.3 ms). Live decides at its own start.
  Guard tests/test_speed_redis_iter427.py (3 passed).
- Answers given: wallet Category spend is checked in Roznamcha -> Expense Review, not the Checking dashboard. Concurrent Party
  (Except Suppliers) shows only types where no bill is made (Staff, Lender, and types flagged no_bill); every other type is a
  bill type and shows on the supplier side. no_bill is read by the rules but there is no switch in the app to set it (open item).
- Tests: iteration_420 (all pass) + iteration_421 (two minor follow-ups, all pass), retest_needed false.

## 2026-12-07 Phase 1 business-logic audit "Har Individual ka Hisaab" (read-only, PREVIEW data ST7301 / WA2606)
- No app, data or Live change. Added read-only tools backend/tests/tools/lean/individual_audit.py (Mongo) and individual_audit_http.py (GET only).
- Guide /app/memory/audit/individual/GUIDE_PHASE1.md: A–Z pages, F1–F10, owner decisions D1–D7, Phase 2 order (Supplier first).
- Measured: card Non-supplier payments Rs 2,550 vs contractor payments Rs 6,55,777 not counted (F1); supplier advance Rs 1,91,261 counted as
  kharcha (F2); salary earned Rs 54,66,819 vs paid Rs 8,26,291 (F3); 127 unbilled supplier challans Rs 30,675 kharcha on card but not in
  ledger / dues (F6); old profit_engine total Rs 1,27,19,618 vs card Rs 1,25,64,296 (F10).


## 2026-12-07 (b) Kharcha ka Ek Niyam — Phase 1 Pocket 1: Supplier advance sirf jaankari (PREVIEW only)
- Flag KHARCHA_SUPPLIER_ADVANCE_INFO_V27 (ENABLED) + kharcha_live.advance_in_total(); gated in kharcha_live.expense_rows,
  dashboard_widgets (site Total Expense), reports_simple (detailed analysis, waterfall, 2a line, cache key detailed-v8),
  status_drilldown (total_expense rows, info_only), insights_drilldowns, site_trace bridge, rule_v26 (Pehle/Baad new side),
  universal_book chapters_company, owner_app r_status (tile role info) + texts in company_profit_report, company_analysis_report,
  expense_report_views, rule_v26_sheet, CompanyReportPage.js (info tag, formula, export label, sub text), SimpleReportsPage.js header.
- ST7301 Total Expense 1,25,64,295.65 -> 1,23,73,034.65; Advance to Supplier 1,91,261 still shown. Tests updated to new rule:
  test_kharcha_live_iter271, test_aggregate_heads_iter297, test_rule_v26_iter267. Probe: backend/tests/tools/lean/pocket1_supplier_advance_check.py.
- iteration_422 pass; texts flagged by it fixed and re-tested (65 + 29 passed).



## 2026-12-07 (c) Contractor Deals C1-C7 (PREVIEW)
- C1 register_billing: register bills carry subcontract_ids + refs theka_id; link_old_bills backfill (metadata only).
- C2 sc_deals.py (deals, migration "Deal 1", live_key deal:work), subcontract_billing scope by deal; UI DealCard/DealDialog/StageWhere, deal-wise + work-wise views.
- C3 subcontracts.stage_work (new_work_name / wp_stage_id), progress_of wp {stage_name, achieved_pct}; ThekaProgress WP bar.
- C4 labour_register.entry_fields -> auto_deal; entries?deal_id; deals/{id}/move-entries (per-entry claim); FixDeals + DealEntries UI; auto_of_old_entries backfill.
- C5 sc_deal_ledger.py (pay_fields, deal_ledgers), PaymentRequest/ExpenseDebitRequest/WalletSpendEdit sc_deal_id, mirror_payment copies it; DealPick, DealLedgerModal.
- C6 LrTiles (clickable, period totals kept), URL-shared site/party, lr-filter-deal, RegisterBillDialog preset + one-deal rule.
- C7 Old Deals tab removed; old_deals_retire.py (GET/POST /labour-register/deals/retire, Owner, reason); ST7301 preview retired. S8 frozen-deal tests skipped.
- Deal delete refused when stages, active entries, bills or payments exist. Tests: test_contractor_c1..c5, c7, edge_iter423 (all pass); iteration_423 (no functional defect; all minor items fixed).

## 2026-12-07 (d) B1 Live check + B2 milaan + auto-deal restart repair (PREVIEW)
- B1 (deployer, read-only, RCA /app/deployer-agent-docs/RCA_c21a8f98-...MD): Live has C1-C7; reported register-bill bug fixed (LR00007-10 bills linked); migration checks 0; labour_deals in Live = 0 (nothing to retire).
- Bug found: sc_deals.migrate cleaned every system deal without stages on each start, so automatic "Bina deal (rate list)" deals got deleted (Live 59, Preview 106) while entries/bills pointed at them.
  Fix: clean only unused system "Deal 1" (in_use: stage/entry/bill/payment); restore_wrongly_removed() brings them back (same id, history line, name + number if taken). Preview: 0 entries/bills on deleted deals. Test test_restart_never_removes_a_deal_that_has_entries; iteration_424 pass.
- FixDeals shows 6 rows + "Sab N dikhaiye".
- B2 milaan: /app/plan/milaan_B2_2026-12-07.md; plan.md D (5 real decisions) and E lists cleaned.
- Pocket 2 Pehle/Baad probe: backend/tests/tools/lean/pocket2_unbilled_challan_check.py (ST7301: 3 suppliers, un-billed challan 30,674.95; supplier dues 26,15,212.07 -> 26,45,787.02; advance 1,91,261 same).

## 2026-12-07 Kharcha Pocket 2 (Preview)
- New backend/supplier_unbilled.py; supplier_report_sources.with_challans; trade_ledger challan_unbilled rows + checked_status on bill/payment rows; BILL_SIDE challans; labels in party_dues_card, chapters_parties, owner_app r_insights/r_ledgers; dues_book challan figure.
- Frontend: LedgerEntries yellow rows + Unchecked chip + legend; DuesBookParts 'isme challan' notes + legend; TotalDuesModal / positionParts yellow part + ChallanNote; OutstandingPayables note.
- Re-based tests (deliberate rule change): iter293, iter295, iter307 PLAIN_KEYS, iter339 P10, iter340 (FU1750; ST7301/WA2606 engines-agree), iter365 payables (ledger minus yellow), iter421 EXPENSE_PARTS (Pocket 1).

## 2026-12-07 Kharcha Pocket 3 (Preview)
- kharcha_live settled_payments_count/info_payment_types + flag; dashboard_widgets, reports_simple, status_drilldown supplier-info = supplier only; rule_v26 payment_buckets; ExpenseAggregateModal subtitle; owner_app r_dues guards.
- Tests: tests/test_kharcha_p3_payments.py (6), tests/test_t1_kharcha_p3_iter426.py (18, testing agent); iter422 re-based to 'equals card'.

## 2026-12-07 Kharcha Pocket 4 (Preview)
- Staff kharcha = paid salary + Salary TDS deposited + advance diya − wapsi. Tests: tests/test_kharcha_p4_staff.py (5), tests/test_t1_kharcha_p4_iter427.py (11);
  iter331/iter272/iter426 re-based to the new rule (FU1750 golden −167068.83 -> −166118.72 = salary earned 2500.19 -> paid 1550.08).

## 2026-12-07 Kharcha Pocket 5 (Preview) — lender
- Lender kharcha = byaaj DIYA only (loan_payments_v2 interest part; payment reversal / lender interest refund = minus; final Rejected = 0;
  reversal of a Rejected payment skipped) at the loan's site. Mool kabhi kharcha nahi. Flag KHARCHA_INTEREST_PAID_V27 via expense_interest_rows.interest_paid_rule.
- Card: tab names/places unchanged; byaaj diya sits INSIDE site Other cost (cost_components.interest_paid); Interest Accrued stays sirf jaankari.
  Insights: no separate interest add (int_outside = 0 under the rule); bridges show '↳ of which Interest paid'.
- Plain payment to a lender (Payment form / wallet / edit) refused 409: loan chuniye, mool / byaaj alag. Lender ledger block + Insights loan cards.
- Fixes after iteration_428: Active Loans KPI #34 carries loan_summaries; Other-Cost KPI note; Interest modal title from backend; CompanyReportPage reuses shared LoanAggregateModal.
- Tests: tests/test_kharcha_p5_lender.py (12), tests/test_kharcha_p5_lender_t1_iter428.py; re-based iter427 one-number (WA2606 gap closed), iter297 company-level heads,
  iter272 FU1750 golden −166118.72 -> −169668.72 (= byaaj diya 3,550), iter420 site-trace bridge (advance only if advance_in_total), lean checking_edits ignores 'retired' markers.
- Pehle/Baad ST7301: Other cost 9,01,149.60 -> 9,01,721.60; Total Expense 87,71,583.62 -> 87,72,155.62. WA2606 Insights/expense report 50,405.01 -> 49,983.75 (= card).
- Found (separate pocket): loan engine uses server UTC date.today(); 00:00–05:30 IST entries dated today miss loan stats ('as on 07 Dec' at 08 Dec IST).

## 2026-12-07 Pocket 5b (Preview) — loan engine uses India's date
- loan_calculations.ist_today() (Asia/Kolkata) replaces server-UTC date.today() in loan_positions, loan_interest_cost, routers/loans, lender_ledger.
  Before: 00:00–05:30 IST a loan payment dated today was missing from loan stats ('as on 07 Dec' on 08 Dec IST). No rule change.
- Verified: iter391/392/405 (failed at 03:00 IST before) + iter379 = 22 passed; Pocket 5 tests pass.

## 2026-12-07 Kharcha Pocket 6 Milaan (Preview) — iteration_429 all pass (64/64)
- 6a: backend/old_pl_kharcha.py (flag KHARCHA_OLD_PL_MILAAN_V27): profit_engine.calculate_profit + profit_site_batch take kharcha pieces from
  compute_partb_site_table (card). Per site old cost = card total_expense − transfer_kharcha + FD loss; company = card (+FD loss) = Insights.
  Revenue / FD loss / profit formulas unchanged. Cache keys rpt:site-profit-v6, rpt:site-performance-v2 (a42 registry updated).
  Pehle/Baad ST7301 1,34,61,873.27 -> 87,72,533.62; WA2606 47,269.01 -> 49,983.75. /api/profit-settings/* is not mounted (404): no screen.
- 6b words: expense_report_sources.kharcha_rule_words() used by company_profit_report.owner_basis, control_dashboards.owner, project_activity_reports.owner,
  site_cost_split_report; cost-analysis kinds use FAMILY labels; staff_summary_report.earned_words; owner app expense_heads() and website ExpenseAggregateModal
  heads 'Staff Advance (Diya − Wapsi)', 'Interest Paid (Byaaj Diya)', 'Salary Kharcha (Paid + TDS Jama)'; loan-interest report tiles 'Interest paid (byaaj diya = kharcha)'
  first, 'Interest bana (sirf jaankari)'; Staff Salary & Advance tile 'Salary earned in period (sirf baaki, kharcha nahi)'.
- Tests: tests/test_kharcha_p6_old_pl.py (14), tests/test_kharcha_p6_t1_iter429.py (28); diagnostic tests/tools/lean/pocket6_old_pl_check.py.
  test_rejected_bills_iter365 control check windowed to 4 Dec (Checking Status lists latest 500 checks); lean checking_edits ignores 'retired' markers.
- Harness note: tests/test_rule_v26_iter267.py direct-call tests fail only after other files in the same pytest process (event loop); pass alone.

## 2026-12-08 Phase 2.1 Payment ka prakar + Jama wapas + Jama (wapas lena hai) (Preview) — iteration_430 + fixes, 32/32
- 2.1a backend/payment_purpose.py: non-supplier payments (Payment form + wallet individual spend) carry payment_purpose payment/advance/deposit and
  deposit_kind (security/emd/rent_deposit/other). Supplier/lender/staff refuse Advance/Jama (409). Jama needs a kind; no TDS on Jama; Advance/Jama never
  link to a bill (payment form, and PUT /api/supplier-settlements/payments/{id}/allocations). Edits: a field not sent keeps its stored value.
  Ledger words 'Party bank payment · Jama (Security)'. Payments list chip + filter; payment detail chip; settlement panel hidden for Advance/Jama.
- 2.1b backend/deposit_refunds.py: POST /api/payments/{id}/deposit-refund (payment_create) + GET /api/payments/{id}/deposit-position. Wapsi = negative
  payment source_module 'deposit_refund' (JW numbers), bank credit, unchecked (Checking), minus kharcha on its date, never more than baaki, per-jama lock.
  A jama with live wapsi cannot be edited below / moved / changed / reversed / final-Rejected (payments, wallet edit, wallet reverse, wallet reject).
  A wapsi is corrected by Reject in Checking (generic edit refused). UI: DepositRefundDialog from the Payments list row (clicks stay in the dialog).
- 2.1c backend/jama_book.py jama_rows; status_references key jama_outstanding (card + site cards, info only), partb drill with Retention + FD mool side lines
  (meta.side_lines, total_column); Insights card #51 'Jama (wapas lena hai)' appended last (Type-wise, Party-wise, Kis cheez ka); owner app tile + entries.
- Tests: tests/test_p21_payment_purpose.py (8), test_p21b_deposit_refund.py (4), test_p21c_jama_line.py (2), T1 test_p21_jama_t1_iter430.py (18).
  test_checking_order_iter428 window now leaves flagged payments out (they are always listed beside the window).

## 2026-12-08 Phase 2.2 + 2.3 (Preview)
- 2.2 party_models.py (MODELS, SYSTEM, CHOOSABLE, guessed); party_types API returns hisaab_model/title/note/fixed; PUT hisaab_model (system 409, bad 400;
  leaving 'trip' with open trips 409). Manual challan create/update only Supplier (409). UI: PartyTypeModels.jsx (Parties 'Hisaab ka tareeka'), new-type pick.
- 2.3 backend trip_register.py (entries, transporter(), double_fare(), edit reason, cancel), trip_billing.py (claim race-safe, one bill per site,
  katauti = discount, due_date checked), routers/trip_register.py (/api/trip-register/*), route policies operations.trip_register.view/create/edit,
  checking type 'Trip', RULE_ON trip_register, billed-trip reject waits (labour_rejects guard), corrections: trip bill lines/amount/discount/GST locked.
- UI: TripRegisterPage, components/trips/* (TripForm, TripLines, TripBillDialog, tripKit), sidebar 'Trip Register', Bill detail 'Trip Register trips' card,
  Checking date filter uses the entry's own date (_date).
- Tests: tests/test_p22_challan_hisaab.py (3), tests/test_p23_trip_register.py (5), T1 tests/test_p23_t1_iter431.py (13).
- Known (same as Labour Register): a trip bill final Rejected keeps its trips locked (fix path = correct the bill).
- 2.4a (Preview): backend usage_register.py (Book engine: party_of, entry_fields, edit/cancel, find/totals, usage_bill) + usage_billing.py
  (one bill per site, katauti = discount); trip_register.py / trip_billing.py now thin TRIP book; kiraya_register.py (KIRAYA book: thing_no,
  meter_start/end/used) + routers/kiraya_register.py (/api/kiraya-register/*), route policies operations.kiraya_register.*, Checking 'Kiraya'.
  UI: components/trips/usageBooks.jsx (TRIP_BOOK, KIRAYA_BOOK), UsageRegister.jsx, UsageForm, UsageBillDialog; pages/KirayaRegisterPage.js.
  Tests: tests/test_p24_kiraya_register.py (3), T1 tests/test_p24_t1_iter432.py (12).

## 2026-12-08 — Phase 2.4b Kiraya agreement (Preview)
- backend/agreements.py (generic monthly-agreement engine, model kiraya now, fees next): create, catch_up (unique bills index agreement_month_once), edit_month (reason, back to Checking, allocation guard), change_rate (history kept, latest row of a month wins, same amount 409), close, run_night (via lender-statements cron; no free cron slot).
- routes /api/kiraya-register/agreements* (6, route policies operations.kiraya_register.*, mutations also need bill rights).
- Month bills: source=agreement; PUT /api/bills and adjustments refused (corrections.protect_linked_invoice, transactions).
- Frontend: UsageRegister views/tabs; components/trips/AgreementsPanel.jsx; KirayaRegisterPage tab 'Agreement (har mahine)'.
- Tests: test_p24b_kiraya_agreement.py (3), T1 test_p24b_t1_iter433.py (11).

## 2026-12-08 — Phase 2.5 Fee Register (Preview)
- backend/fee_register.py + routers/fee_register.py (11 routes, operations.fee_register.*): fee entry is itself the bill (source fee_entry, fee_work, fee_tds_percent, fee_tds_expected; supplier_invoice_no = consultant bill no); edit with reason via agreements.rewrite_bill; Fee agreements on agreements engine (FA).
- agreements.py refactor: amounts / one_line_bill / rewrite_bill shared; backup includes agreements collection.
- corrections + transactions: fee_entry bills locked from bill page edit/adjustment. PENDING_LIGHT_KEYS + source, agreement_id, agreement_model (T1 fix) so Checking Edit goes to the source screen.
- Frontend: pages/FeeRegisterPage.js, components/fees/FeeEntries.jsx + FeeForm.jsx, trips/BillSourceCard.jsx (BillDetailPage + CheckingPage), AgreementsPanel ?agreement= deep link, GST prefill in rate box.
- Tests: test_p25_fee_register.py (3), T1 test_p25_t1_iter434.py (8).

## 2026-12-08 — Phase 2.6 Govt Demand (Preview)
- backend/direct_bills.py (shared by fee_register + govt_demand), backend/govt_demand.py + routers/govt_demand.py (6 routes, operations.govt_demand.*): demand = bill (source govt_demand, govt_kind/label/detail/demand_no, due_date); receipt_check reminder from govt_receipts seigniorage_fee / labour_cess (original, not Rejected, not reversed, ~400 days).
- Locks: bill page edit / adjustment refused for govt_demand. BillSourceCard covers govt demand.
- Frontend: pages/GovtDemandPage.js, components/govt/GovtEntries.jsx + GovtForm.jsx; stale-response guard in Fee + Govt lists.
- Tests: test_p26_govt_demand.py (2), T1 test_p26_t1_iter435.py (7).

## 2026-12-08 — Phase 2.7 Reports (Preview)
- routers/reports_simple.py: SUPPLIER_ONLY for supplier-aggregate, concurrent-suppliers, KPI #33/#35 labels; party-individual-aggregate = every type except Supplier, with type label. New GET /company/baaki-lines (reports.simple_reports.view).
- backend/baaki_lines.py: card lines (supplier dues/advance, salary, lender mool/byaaj, others type-wise) from party_dues_card; company + per site; sirf jaankari.
- dues_book.py side_lines/side_total/total_of: jama (jama_book.jama_rows, as of end) per line; lender principal/interest/other split (party_dues_card.lender_effects); BASIS['info']. dues_book_files.py: PDF Jama / Mool / Byaaj columns; Excel 3 columns appended after Status (Saar after Settled).
- Frontend: components/reports/CardBaaki.jsx + CompanyReportPage wiring; DuesBookParts.jsx (GRID via --dues-cols, Side cells, Saar columns, Legend, Basis 'Sirf jaankari'); PositionModals + CompanyReportPage use type label.
- Tests: test_p27_reports.py (5), T1 test_p27_reports_http_iter436.py (9+1 skip); test_dues_book_iter293 / _files_iter295 updated to the new contract (total_of, basis info, PDF cells).

## 2026-12-08 — Phase 2.8 Wallet kharch in Checking (Preview)
- checking_types.TYPES['roznamcha_expenses'] (party_id None/'', every=True: no legacy cut; control=False: control_sources already reads Roznamcha); label 'Wallet kharch' / 'Wallet kharch reverse'.
- routers/transactions.py verify_entry: wallet_spend_rejects.before_check + new wallet_spend_rejects.checked (wallet line mark, payment sync, after_check: cash back on final Reject).
- routers/roznamcha.py POST /expenses/{id}/check closed (404 unknown, 409 known). checking_reports.checker_rows: a logged roznamcha check is not counted again.
- Frontend: RoznamchaExpenseReviewPage view-only + link to /checking; CheckingPage MODULE_CFG 'Wallet kharch'.
- Tests: test_p28_wallet_checking.py (5), T1 test_t1_p28_wallet_checking_iter437.py (5); updated iter369, wallet_kharch_maker_checker, iter385, roznamcha_module to the new rule.

## 2026-12-08 — Kharcha Phase 3: Cumulative real kharcha (iteration_438 + fixes, iteration_439 all pass) — PREVIEW ONLY
- Cumulative = card Total Expense + har non-supplier individual ka due (sirf DUES, type-wise; staff salary baaki, lender sirf byaaj, supplier kabhi nahi; ek ka advance doosre ka due kam nahi karta). Sirf jaankari, kisi total mein nahi.
- backend/baaki_lines.py: card() -> 'due' (due_of: total, types, principal_info); view(user, sites, as_of). party_dues_card.view(..., end) clamped to today. Route /simple-reports/company/baaki-lines?as_of=&sites=.
- Insights (company detailed-analysis, cache company:detailed-v9): 2 last KPIs in group 'Cumulative' ('Cumulative real kharcha', 'Non-supplier due (Cumulative ka hissa)'); site filter / past date read their own dues.
- Frontend: components/reports/CardCumulative.jsx (block + modal) on Grand + every site card; useCardBaaki(allowed, asOf, sites) follows card's To date and Site Filter (Grand Baaki block too); Current Status Excel top line + column (rounded); Insights 4th tab 'Cumulative'.
- Preview ST7301: kharcha ₹91,34,591.12 + due ₹77,60,304.40 = ₹1,68,94,895.52 (staff ₹48,49,976.24 ...). No other number moved.
- Tests: test_p3_cumulative.py (5), test_p3_cumulative_http_iter438.py (5).
- PRD.md split: checkpoint history moved to memory/PRD_CHECKPOINTS_2026-11_12.md.

## 2026-12-08 — Simplicity programme R0–R3 (Preview, iteration_440 all pass)
- R0: AGENTS.md (+ CLAUDE.md link) with owner's simplicity words; backend/ruff.lean.toml, frontend/eslint.lean.config.mjs, scripts/lean_check.py (ratchet vs a base commit).
- Proof tools: backend/tools/parity.py (API snapshot, every GET route × user), backend/tools/ui_parity.py (screen text + test ids). Snapshots in memory/parity/.
- R1 routers/reports_simple.py 2511 -> 1673 lines, lint findings 138 -> 83; API parity 3380 calls, 0 real differences; site_trace parity 280/280. Removed the disabled CANON_PAYABLES_V1 shadow compare inside detailed-analysis (never shown).
- R2 dead modules deleted (never imported/mounted; route table 1080 = 1080): report_pipelines.py, routers/company_report_v1.py, routers/async_export.py, routers/profit_settings.py, seed_data.py, wp_report_movements.py, canonical/ (backend, ~3.4k lines); frontend DealsTab.jsx, KistBillDialog.jsx, MetalGatewayCard.jsx, services/runtimeConfig.js, utils/theme.js + their manifest keys; their dead-only tests.
- R3 pages/CompanyReportPage.js 2536 -> 1416 lines, findings 76 -> 22: removed the Part-A KPI UI that could never render (data.kpis always []), unused vars/imports. UI parity 0 differences. Added test ids company-modal-reset, company-filter-reset.
- test_p21_jama_t1_iter430: Jama KPI found by label (Phase 3 added KPIs after it).

## 2026-12-08 — Simplicity programme R4–R12 (Preview; iteration_441 all pass, 139/139 backend regression)
- Owner 2026-12-08: "You are my CTO, decide yourself, never risk making it worse, never stop."
- R4 CompanyReportPage.js 1416 -> 1171: removed the hidden spec/registry debug system (?debugSpec / ?debugCoverage, one extra API call on every load); deleted components/debug/DebugSpecPanel.js, utils/specCoverage.js. Modal Reset now refetches like the page Reset (company-modal-reset). UI parity 0 diff.
- R5 backend: 54 never-referenced helper functions deleted (~780 lines; _retired_* in transactions / inventory / work_programme, unused validators, ledger_periods.period_opening ...). 139/139 regression tests pass.
- R6 frontend: ~309 unused import specifiers removed in 84 files; dead exports SmartVehicleSelector, PremiumTableHeader, DRILL_GRID3, getDocumentStatus, siteTransferReportsAPI, refreshToken, unused FF_* constants.
- R8 dashboard_widgets.py 954 -> 543: removed 5 switched-OFF endpoints (widget1_site_summary_v2, current_status_contract_v1/v2, current_status_registry_v1, current_status_v2) + their 5 flags + route policies.
- R10 frontend: orphan pages with no link removed: WP_ReconciliationPage (its API was removed Feb 2026, page gave 404), SalaryEntryPage (/salary/old, old salary API). Backend old salary router (routers/salary.py, /api/salary alias) removed: no reader of salary_entries anywhere, data untouched.
- R12 next-themes dependency removed (never imported).
- Kept on purpose: Insights v1 API (read by site_inactive_proof on every site status change), Seed Center + CI dashboard (tests and admins use them).

## 2026-12-08 — Simplicity R13–R15 + fixes found by the full regression (Preview)
- R13 backend: 95 unused imports, dead local reads (one unused DB query in work-programme schedule summary), 285 lines of never-used classes/constants. Static check: every `from X import Y` and `module.attr` across backend resolves (tool /root/check_imports.py). Routes 1071 unchanged. GET parity: work_programme 1440/0, real_stock_status 80/0 (order noise only).
- R14 frontend: 29 unused locals (PlaceholderPage, unused useNavigate/useAuth/useSite reads, unused lookup tables). Build OK.
- R15 SavedFilters: no call to /api/saved-filters when the user lacks operations.saved_filters.view (S1 supervisor console 403 gone).
- FIX (real, from Phase 3): Owner app Company Insights had 3 tabs / 57 KPIs vs website 4 tabs / 59 KPIs; added the Cumulative tab -> owner-app Report check ok=True again.
- FIX D1: CEO sign-in compares the CEO code ignoring capitals (login box sends capitals). Wrong code still 401.
- Stale tests re-based (deliberate rule changes / data growth, not code faults): checking pending lists use newest=True (p24b/p25/p26); iter422 advance figure = card (no fixed number); iter421 ledger closing minus un-billed challan rows (Kharcha Pocket 2); trial_checking skips owner retire of old deals; checking_edits treats stock-count approve fields as workflow; iter416 trip budgets re-based (same trip counts measured on pre-refactor code 4d17ee95, so the rise came from Kharcha pockets).
- 360 px /company-report: measured 0 px overflow now (E item closed).


## 2026-12-08 — Speed + night job + report fixes (Preview, iteration_444 100%)
- Owner app Report check: duplicate Dues Book reads removed (2290 -> 1974 DB trips, ok=True, ~2.5 s).
- Checking pending: new cursor indexes on bills/payments/challans/expenses/govt_receipts; capped-list note keys in fixed order.
- Monday mail: new slow_reads counter (reports taking > 3 s, measured at response start, owner-app check excluded, one row per company/week/path, 60-day TTL); top 3 shown in the Monday mail. tests/test_slow_reads_monday_line.py.
- Night job: monthly book no longer waits 1 h in memory (a restart killed it, leaving 'running' rows in Live); it now starts right after the lender statements. cron start() marks 'running' rows older than 6 h as 'interrupted' (honest, not 'done'). Live RCA: deployer-agent-docs/RCA_88731720-...MD.
- FIX /inventory/reports: was showing 0 items (read wrong response key / fields, sent object as site id). Now 98 items + total = API; Movement tab by type; Excel/PDF; one site at a time; avg rate 2 decimals.
- NEW Detailed Reports: Excel/PDF of every record of the open report (all pages; Bills 560 = Count chip, total = summary). Needs reports.export.export.

## 2026-12-08 — Phase 1C + 1D (Govt kataution, Outstanding Receivables)
- 1C.1 Receipt form: cuts grouped Tax Credit / Refundable / Non-refundable; new names; saved fields unchanged.
- 1C.2 Receipts list + receipt page: Tax Credit / Refundable / Non-refundable boxes (expense = tax credit + non-refundable).
- 1C.3 Retention return date: site master field (retention_due_date) + optional receipt override; date <= report as-of = Due, later/blank = Deferred. Positions report shows "Retention date". Blank dates = old numbers (parity SAME).
- 1D.1/1D.2 Outstanding Receivables Govt: pending = gross not yet certified + retention not yet back (TDS/GST/Other excluded); built from Receipt Positions (mirror rows, rejected, reversed excluded; openings included). Six boxes: Tax Credit, Refundable, Non-refundable, Recoverable Now (= Retention Due), Retention Due, Deferred. Party/P2 rows unchanged.
- 1D.3 Positions report: "Recoverable now (= Retention due)" tile (verified_recoverable_now); old tile renamed "Govt recoverable incl. opening b/f". receipt_service.receivable(): in-app receipt TDS/GST/Other never a recoverable balance (old 'recoverable' receipts moved to refund_pending; profit unchanged); opening b/f stays recoverable.
- 1D.4 Every Govt box / site pending opens RA bill-wise list; receipt row opens the receipt (components/receivables/GovtBills.jsx).
- Fixes from review: receipt Edit now keeps expected_amount; Outstanding age days were always 0 (naive vs UTC date) — fixed.
- Testing: /app/.emergent/testing/reports/iteration_1 (cold whole-app review; 36 findings, most belong to later pockets).

## 2026-12-09 — Expected Gross, Retention Reminder, Tax Office, Tax Payment (Preview)
- Expected Gross box on Govt receipt form (receipt-expected); breakdown shows "Full bill · still to come"; unbilled gross shows as Govt pending.
- Dashboard Retention Due card (GET /api/outstanding/retention-due; same rows as Outstanding Receivables).
- Tax Office (1E.1/1E.2/1E.4): protected type tax_office + two offices per company (Income Tax (TDS), GST; fixed uuid5 ids); no rename/deactivate/new/bill. /tax-office page: receipt TDS/GST credit lines (from Positions), tax payments, refunds (Other Income sources "Income Tax Refund"/"GST Refund"), FY box: credit + paid − refund − Tax bana => Aur dena / Refund milega. tax_office_years stores Tax bana (info only).
- Tax Payment (1E.3/1E.7): payment type tax_payment; payment to an office needs FY (IT) / month (GST) + Challan/UTR + bank; plain Payment only; stored tax_head, tax_period, category "Tax"; kharcha via existing non-supplier rule.
- Review fixes: refund now reduces the FY verdict; office picker cache per sign-in; Tax Office payments/refunds site-scoped; FY/office switch clears old figures (no save under wrong FY).
- Testing: .emergent/testing/reports/iteration_2 (25 findings; 4 fixed, rest parked).

## 2026-12-09 (b) — Tax period visible, GST monthly, CA Tax Credit, refund bank (Preview)
- Checking popup + payment detail show "Income Tax · FY 2026-27" / "GST · Nov 2026" and Challan / UTR (components/tax/taxPeriod.js).
- Tax Office GST tab: month table (deposited by GST month, Govt cut by receipt month, supplier bill ITC with GSTIN / without GSTIN apart; Rejected bills out) — tax_office.gst_months.
- CA Master Book: new section "Tax Credit" (segment Balance with Govt authority; in Excel + PDF): TDS FY-wise (receipts + Income Tax deposited) and GST month-wise — built ONLY from the book's own In Audit rows of the period (CA confidentiality; review fix), deposit counted on payment date; Tax bana not shown to CA.
- Other Income: bank / both mode needs an active company bank (IncomeBankPick); entry shows in Bank Book; Tax Office "Refund darj karo" opens the form prefilled (?refund=income_tax|gst); hidden-mode amount never adds income (frontend + backend).
- Testing: .emergent/testing/reports/iteration_3 (24 findings; fixed CA In-Audit/period scope, signed/abs issue removed, hidden amount).

## 2026-12-09 (c) — Refund bank list, refund FY, GST drilldown, CA tax tables (Preview)
- Owner: tax payment kharcha treatment stays as built ("jo bna hai shi hai. No change").
- GET /api/other-income/banks (Other Income create right): active banks only {id, bank_name, last4}; form picker uses it (IncomeBankPick).
- Refund (Income Tax / GST Refund) needs refund_fy "YYYY-YY" (400 otherwise); Tax Office counts it in that FY (else income date FY); RefundFyPick; Tax Office button passes ?fy=.
- GET /api/tax-office/gst-month?month&part: exact receipts / bills / GST payments behind a GST month cell (GstMonthDialog); uses the same FY window as the table.
- CA Tax Credit: FY-wise adds it_refund / gst_refund; new "GST entries" table; IT deposit counted in its saved tax FY and GST deposit in its GST month (review fix).
- Review fixes (iteration_4, 18 findings; 4 fixed): drilldown parts need bill / payment view (403), GST table hides bill ITC / deposits without those rights, drilldown == cell after later reversal, CA tax-period FY.
- Open (owner): Tax Office page itself only needs receipt view (shows tax payments/refunds); any entry maker gets Bank Master view via form lists (pre-existing rule); refund retry double-save guard; site check on Other Income writes.

## 2026-12-09 (d) — Phase 1 pockets 1J, 1K, 1L, 1M, 1F (Preview; self-checked, scripts /root/.lean/pockets/p1j.py p1k.py p1l.py p1m.py)
- 1J Tax Office right: tax payments, refunds and FY "diya / refund / bacha" only with finance.payment.view (owner always); others see receipt credit + "Yeh dekhne ka haq nahi". GST table hides bill / payment columns without bill / payment view (hidden_parts). Role Access: ticking CA Master Book view (finance.audit_book.view) also ticks Payment view at that moment (caPaymentTick.js; removable; old roles untouched).
- 1K Opening retention: "Already earned" follows the date rule (blank = Deferred) — moved 200 in ST7301 from receivable to deferred claim; income unchanged. "Retention mil gaya" on every retention line of Outstanding (RetentionGot.jsx, same settlement API, goes to Checking). An earned opening retention collected adds bank money, not income (event + mirror earned_before=True; govt_income / GOVT_INCOME_EXPR / calculate_receipt / rule_revenue honour it; old entries unchanged).
- 1L Refund: "Badlo" (RefundEdit.jsx) changes only FY / bank via PUT (refund_fy now in OtherIncomeUpdate) → back to Checking, history before/after; Other Income create sends Idempotency-Key (one entry on double tap); own-site check on create / edit / delete; GET /api/other-income/refund-years (next FY back to company's first year, min 10 years); GST drilldown shows site of bills / payments.
- 1M GST Return Sheet: receipt box ra_bill_gst ("RA bill me GST", 18% / 12% buttons; info only, not in income / kharcha / pending); PUT /api/govt-receipts/{id}/ra-bill-gst (stays checked, audit "ra_bill_gst"); full edit with only that change takes the same path. GET /api/tax-office/gst-sheet/{excel|pdf}?month= (gst_return_sheet.py: Saar, RA bill GST, Govt GST TDS, Supplier ITC with GSTIN, ITC without GSTIN, jama with challan, "RA bill GST nahi bhara"). CA Master Book section "GST Return Sheet" (In Audit rows only).
- 1F: India "today" for receipt position, opening position, equipment, Bank Book, Work Programme, KPI, Dashboard, Insights; Detailed Reports bill card shows its BILL no; detailed export over 10,000 entries says so and stops; new tick operations.labour_deal.create/edit "Deal aur Subcontract banana / badalna" (default off) for subcontract + sc deal write routes (need_boss → deal_maker).
- 1G Inventory Reports (InventoryReportsPage.js): Qty / Avg Rate / Value 2 decimals on screen + Excel/PDF; Movement dates use the app calendar (PeriodDropdown); any number of sites (site_id=a,b; server site_scope adds them); valuation total_qty now from the server (screen = server). p1g.py: A+B = A + B, server = DB, entries = DB without Rejected.
- 1H Recent First: hooks/useRecentFirst.js (per screen, remembered per device, one press updates every part of the screen) + components/RecentFirstButton.jsx ("Recent First" pill, aria-pressed). Screen order only; exports / print keep their order; balances stay per row.
  - Server pages (page 1 = newest): Ledgers (newest_first → party_ledger_rows.statement turns the whole period), Roznamcha wallet ledger (newest_first, window balance kept), single-item Stock ledger (newest_first cursor pages, balance before the oldest row on the page).
  - Lists already newest first (button starts pressed; off = server oldest_first): Bills, Payments, Challans, Govt Receipts, Other Income, Audit Trail, Salary Slips (transaction_page oldest= / sort flip).
  - Browser lists: KPI popups (all useKpiDrilldown modals; ExportBar button; file keeps _rows), CA Master Book dated tables (Blocks recent; tables with inline totals keep order), Audit Book sections, Dues & Advance Book (party last bill / payment = last_at), Cash Day Book (+ transfers), Bank Book + Detailed Reports source views (SectionReportView recent=; active / inactive parts each), multi-item Stock ledger, Labour Register entries + month table, P2 deals, Tax Office ledger. Checking already had its toggle (unchanged).
  - Not given a button: Detailed Reports card lists (server already newest first, 25 per page).
  - p1h.py / p1h_ledger.py / p1h_cursor.py: every paged list newest desc / oldest asc, totals same; ledger rows exact reverse with same balances; wallet + stock ledgers same balances.
- Other Income list (GET /api/other-income/entries) now applies the user's own-site scope (site_scope), like create / edit / delete; owner / admin see all.

## 2026-12-10 — CA Module plan: GST G1–G4, Tally T1–T6 (Preview)
- G1 RA bill GST form: 'GST gross ke andar' / 'GST alag se jodo' (base + 18/12/5/apna % = final gross); detail card edit. G2 manual Govt GST cut + '= final gross ka X%' hint. G3 GST sheet cancellation: same month pair omitted, later month negative line with original month. G4 every month selectable; download needs reports.export.export + finance.receipt.view.
- T1 `ca_book/tally_settings.py`: start date + books beginning required, all sections OFF by default. T2 `ca_book/tally_list.py`: Tally masters XML (UTF-16 ok), exact Tally spelling, decisions 'Tally me hai' / 'Naya ledger banao'; masters only new ledgers (party GSTIN/state/PAN); voucher type names (tick covers only the types shown).
- T3 `ca_book/tally_register.py`: register (ca_tally_register) + numbered batches (ca_tally_batches, one open per company, zip stored, same file on re-download); confirm with Tally Created + Altered / Errors; radd frees entries; old GET /tally/file -> 409.
- T4 sudhaar list: badli / cancel / In Audit se hatayi; 'Ulta + naya' (reversal GUID <old>-ulta on original date, Payment<->Receipt, Purchase/Sales->Journal; new version <base>-vN) or 'khud theek kiya'; undo.
- T5 `ca_book/tally_daybook.py`: Day Book XML; date + amount + party match -> 'Shayad CA pehle hi daal chuka', out of the batch until 'Ye alag hai, bhejo' / 'Haan, Tally me pehle se hai'.
- T6 backup tick on batch + file download (server 400 without), preflight (debit=credit, books beginning, same type+number twice), read-me Hinglish 4 steps (overwrite same GUID = Yes).
- Portal (secret link) has the same batch / correction / Day Book routes (public kind, share session checked). Routes in access_control/route_policies.json; UI actions in controlPolicyManifest.json.
- Review iteration_6 fixes: batches limited to a CA's shared dates/sites (lens.of_any, tally_register.limits/fits); corrections only for rows in the viewed period/sites; confirm accepts Created + Altered; receipt form re-works RA GST from the picked % when gross changes.
- Self-check scripts: /root/.lean/pockets/p_g3.py, p_t1.py … p_t6.py. ST7301 test data: batches 1–8, Day Book test upload, all 42 purchase vouchers 'Tally mein gayi'.


## 2026-12-09 — Scale plan Phase 1 (10 lakh staff) + CA H1/H2/A1/A2 (Preview)
- Safety net: golden figures + company isolation (`backend/tests/safety_net.py`), last run p5: money/status/leak/missing 0, isolation 481 probes 0 leaks.
- LOADTEST: 200 throw-away companies (904,600 rows) made, ladder 1→200 run, then removed: 999,368 rows removed, 0 left (`test_reports/loadtest/cleanup_proof.json`).
- Switches (backend/feature_flags.py, env FLAG_<NAME> overrides): ONE_TRIP_ACCESS_V1, READ_REPLAY_V1, FAIR_SHARE_V1, COMPANY_INDEXES_V1 ENABLED; REPORT_LANE_V1 CANARY (20%).
- report_lane: each helper reply carries the request token; a late reply is dropped, never given to another request (review R-BUG-152).
- scale_indexes.py: company_id index on 81 collections (full-scan requests 286 → 10).
- Refund retry: Other Income keeps the same save key after an unclear failure; post-commit cleanup error no longer reads as a failed save.
- Tally batch all-or-nothing: preparing → open / confirming → imported / cancelling → cancelled; half-done steps healed on next look (check_tally_atomic.py A–F).
- H1 CA period: queued reversals only inside the CA's shared dates/sites. H2 'Entries dekho' on each batch + Excel (`/tally/batches/{id}/entries[/file]`, app + portal); a cancelled-then-resent voucher stays listed (register `batches`).
- A2: Tax Office payments → 'Advance Tax / Income Tax Paid FY <fy>' / 'GST Electronic Cash Ledger', Income Tax / GST refunds the other way, section 'TDS / Tax jama aur refund'.
- A1: Govt receipt Labour Cess, Royalty / Seigniorage, Penalty / Time Extension → own ledgers (cancel mirror reverses the same parts); vouchers already in Tally under the old rule stay 'in Tally' (legacy fingerprint).
- Capacity evidence: `/app/memory/CAPACITY_2026-12.md`. Review: iteration_7 (28 findings; 4 fixed: 152, 154, 145, 153).

## 2026-12-09 (e) — 13-pocket plan (pre 1 Jan 2027): pockets 5–13 done in Preview
- P5 Time Extension: 'Penalty' / 'Rok liya' choice (old = Penalty), blank return date stays unknown; held = like retention (income on the day it comes back, zabt = no profit change). Tally 'Time Extension Held by Department'. check_time_extension.py (13 checks).
- P6 EMD / Security jama: given = kharcha, wapas = minus kharcha, zabt only clears baaki (deposit_forfeits.py, DepositForfeitPanel). Tally 'EMD Deposits' / 'Security Deposits Given' / 'EMD / Security Forfeited'; optional per-department ledger switch. check_deposits.py (8).
- P7 Salary TDS (Tally only): month-end Journal Salary Dr / TDS Payable Cr, deposit TDS Payable Dr / Bank Cr. Business books unchanged. check_salary_tds.py.
- P8 CA sudhaar: old-rule exemption removed, renamed ledger = badli, cancel after sending = Sudhaar (no mirror voucher), ulta = exact opposite of sent snapshot, 'khud theek kiya' refreshes it. check_ca_corrections.py.
- P9 CA period/site limits on Sudhaar list, decisions, queued ulta and batches. check_ca_scope.py.
- P10 Batch history: all batches, 10 per page + search (app + portal GET /tally/batches), failed batch gives its number back, ulta rows keep number/party, cancelled batch keeps its list, Tally section label (Tax jama), tax entries held back listed in 'Nahi bheja'. check_ca_history.py.
- P11 Tally list / Day Book upload: whole XML must be well-formed; DOCTYPE/ENTITY refused; bad file never replaces the last upload. check_tally_upload.py.
- P12 'Business aur CA ka milaan' card (GET /api/ca-book/milaan + /api/ca-portal/milaan, MilaanCard.jsx): read only, Dashboard totals vs Tally totals + 13 reason lines (count + amount) + 'Baaki farak'. check_ca_milaan.py.
- P13 1 January readiness report (read only): tests/readiness/jan1_report.py -> test_reports/jan1_readiness.json + memory/JAN1_READINESS.md (9 test companies, 2092 rows of 59 removed companies, 0 cross-company links, 11 old 'running' backup commands, ST7301 Tally register/batches, golden figures). Nothing deleted.
- Safety net k8 -> k9: no business money change, isolation 481 probes 0 leaks.
- Review iteration_8 (18 findings), fixed 4: R-BUG-167 Detailed Analysis now leaves a held Time Extension out of income AND kharcha (profit unchanged); R-BUG-163 each Salary TDS journal has its own number (STDS-<month>-<slip>); R-BUG-165 each jama zabt has its own number (<payment>/ZABT-<id>); R-BUG-171 (and 172) a multi-site slip's TDS is split by site allocation, a one-site CA sees only its share.

## 2026-12-09 (Phase 1 programme, plan/plan.md) — Preview only
- Pocket 1 baseline: tests/readiness/speed_baseline.py, screen_speed.py, canon_check.py (9 companies x 2 periods: Analysis = Total Expense = Net Profit kharcha, munafa, dues = Dues Book, jama = Jama Book, party balance = Ledger, Checking split; 0 differences), golden_parity.py (8 companies identical to 9 Dec readiness; ST7301 changed only by test writes).
- Pocket 2 Dashboard: lock kept until projection repaired; reads 423 while a save is written; frontend retries reads on 423 (700/1500 ms) and Dashboard shows 'Figure update ho rahe hain…' panel (dashboard-updating) instead of old figures, auto-asks again (R-BUG-156/176).
- Pocket 3 Tally batch history: per-batch immutable sent snapshot + live 'aaj ki haalat' (check_batch_today.py).
- Pocket 4 Jama wapsi tareekh: deposit_return.py; new EMD/Security need expected_return_date (>= payment date), rent/other optional; PUT /api/payments/{id}/return-date (history, Checking stays); GET /api/deposits/overdue; Jama Book drill columns + overdue first; Dashboard JamaOverdueCard; party ledger PartyJamaOverdue; payment editor date-only change goes the informational way (R-BUG-177) and cannot blank an existing EMD/Security date (R-BUG-178). check_jama_return.py.
- Pocket 5: refund_part (royalty/cess/penalty refund ledger), Milaan label/profit/site-limited users (site rows), report_lane old-EOF fix, switches HELD_TIME_EXTENSION_V1 + SALARY_TDS_TALLY_V1 (FLAG_<NAME>=DISABLED + restart = old rule), Salary TDS Journal on slip's first live salary payment date (first_paid), RA GST mode/% saved on receipts (ra_gst_mode/ra_gst_rate), Analysis gr_refunds via govt_income (already-earned retention = 0, R-BUG-191).
- Pocket 6 speed: DUES_BOOK_CACHE_V1 ENABLED (shadow 0 mismatch; key carries save revision) dues book 278->10 ms warm, Home showcase 277->17 ms warm; SHOWCASE_SHARE_V1 ENABLED (same answers all 9 companies, cold ~40% less). Phone: fast 4G first 1.41 s / repeat 0.91 s; slow 4G 3.46 s (preview proxy forces no-store on static files).
- Review iteration_9: 20 findings; fixed 176, 177, 178, 191. Open: 183/184 (Salary TDS first-paid with later reversal / cash payments outside Audit), 189/190 (multi-site salary payment site split), 186 (site-only Milaan FD loss), 161/187 (pre-change batches lack snapshot/section), 147 (moved voucher shown cancelled), 164 (multi-part refund needs refunded component), 131/185 (site rate memo / detail card mode), 179-182, 188 (overdue UI polish).
- Tests no longer runnable: check_post_commit.py, check_one_trip.py (LOADTEST LT* companies gone).

## 2026-12-10 — Plan 10 Dec: save ke baad tezi + bache Phase 1 kaam (Preview only)
- Speed after a save: PREWARM_V1 (backend/prewarm.py, CANARY = ST7301 + WA2606) re-asks the Home / Dues Book / Company Analysis reads opened in the last 20 min through the app's own front door right after the save lock is freed (one round at a time per server; replays never go to the report helper nor count as heavy). POSITIONS_FAST_V1 (skip the empty "before beginning" ledger read; shadow 9 companies same). Home showcase single-flight per person+rights+revision. Dues Book cache key carries the rights fingerprint.
- Measured (live Preview, after_save_speed.py): save p95 24/21 ms; after-save Home p95 71 ms (ST7301) / 15 ms (WA2606); Dues Book 11 / 5 ms; repeat 11 / 5 ms; 0 errors in 72 requests. Browser Dashboard after save: every call ≤ 95 ms server time.
- Shared paid memory store: existing Upstash answers ~237 ms (> 30 ms gate) → stays off. Note: prewarm warms only the server that took the save.
- Salary TDS (tally.py tds_events): Journal on the first live In Audit (bank) payout day; opposite Journal on the reversal day when no live In Audit payout remains; booked again on the next one; cash-only = no Journal + Milaan line 'Salary TDS: payment Audit me nahi' (sign 0). Multi-site salary payment vouchers split like the slip cost (paisa-exact), share vouchers numbered -S<n>; site CA gets its share on any booking site.
- CA history: legacy batch rows say 'Purana batch — bheja tab ki details save nahi thi' (no today's figures); sends keep section/title; a voucher outside its batch period is looked up a year either side (changed, not cancel); 'Doosre batch me gaya'. Milaan site view: site FD loss + company-level line.
- Receipts: 'Other' refund asks 'Kaunsa hissa wapas aaya' when several parts (auto for one), capped by what of that part is still not back; Tally ledger follows the chosen part. RA GST card saves way + % (unchanged card keeps its way); site memory from the site's last saved receipt; a site with no % starts clean.
- Jama overdue: CA lens site filter, party line lists every jama with baaki, date button for payment-edit users (DepositDateButton), full history with IST date+time, error + 'Dobara dekhein'; Dashboard failed load never keeps old figures.
- Proof: canon_check DIFFERENCES 0; golden_parity REGRESSIONS [] (7 read-only companies SAME); non200_classes.py: all 93 non-200 of k10 classified (CEO-only 403, sample-id 404, input 400, not-a-jama 409); check_lane_twenty (Preview has 9 companies = all; with 50 → exactly 20); old XX0000/LO2600 checks moved to ST7301/WA2606 (check_old_two.py).
- Review iteration_10 (FAIL, 25): fixed 192 (duplicate share voucher numbers blocked batch), 209 (primary-site CA share), 194 (per-part refund cap), 202 (card kept way).

## 2026-12-10 (b) — revised Phase 1 in Preview
- Company Other Income (existing screen extended; site_id '' = company), DA company-level include + detail section; Tally ledger 'Other Income'. Self-test check_company_other_income.py all pass; canon 0 differences on 9 companies.
- Receipt GST memory (server last saved only, gstTouched guard, inside->added uses site %), other_parts on receipt detail, Badlein gated by payment_edit, JamaOverdueCard per-deposit rows, /api/ca-portal/overdue-jama + CaOverdueJama.
- speed_rollout.py (bundle PREWARM/POSITIONS_FAST/SHOWCASE_SHARE/DUES_BOOK_CACHE): runtime switch in speed_switches, CEO card (pages/CeoSpeedSwitch.jsx), 1-in-10 idle quiet check (27/27 same over 9 companies), auto-disable, prewarm.poll_revisions, figures_only shared cache, startup store probe log. Preview state left CANARY.
- tally_register: >365-day moved voucher not 'cancel'; indexes salary_slip_site_share, payments_salary_slip_date.
- After-save speed (Preview): ST7301 home p95 253 / median 20 ms, WA2606 15 ms, repeat <=20 ms, save p95 194 ms, 0 errors (64 requests).
- iteration_11 fixes: 222, 216, 217, 226.


## 2026-12-10 — Nine-pocket programme (plan.md "Bache hue kaam")
- P1 Other Income: entry ever seen in Checking (checked/flagged/rejected, opened by checker, verification/audit history) never deletable (409); edit only.
- P2 Receipt GST: GET /api/govt-receipts/last-gst = site's last SAVED receipt with GST (created_at); typed-amount receipt gives no %; site change clears previous GST incl. typed amount; message on none/failure.
- P3 Salary TDS (CA/Tally only): tds_events walk with amounts; sent check = batch covering day + slip site, made before the action; TDS change after send -> opposite + new Journal (salary_slips.tds_changes); cash part Milaan line salary_tds_cash_part; running cumulative instalment split (= staff ledger).
- P4 Company Other Income: income drilldown includes company rows (whole-company view); Dashboard card extra line; Milaan line other_income_cash; list Edit (pencil); Checking type other_income visible with Checking right.
- P5 Dashboard: GET /api/home/revision polled every 5 s (useRevisionWatch) -> quiet reload.
- P6 Run check: named mismatch lines (party/type + both amounts); type table + site-parties checks all 4 figures; empty report list -> not ok + message.
- P7 CA-link overdue jama: amounts to shared end, overdue clock today (jama_rows clock).
- P8 Portal page keyboard (tabindex/role/Enter/Space); portal Excel 'Summary' sheet with tiles.
- P9 Production read-only review (deployer): Upstash 32/37 ms over 30 ms gate -> not used; zero SPEED lines; no errors; FLAG_* none.
- Tests: backend/tests/loadtest/check_p1..p8 (pass). Independent review iteration_14: FAIL, 25 findings; fixed 252, 254, 262, 131. Open: 255/257/269 (TDS edge: removed deduction, per-site sent, reversal of unsent journal), 197 (single-site instalment fallback), 270 (dashboard dedupe in-flight), 271 (net profit drilldown company income), and medium/low items.


## 2026-12-10 (b) — Dashboard refresh, Net Profit match, TDS edge cases
- Dashboard: `fresh` reads skip in-flight dedupe + master cache (requestManager); only newest showcase answer paints; revision watch also compares with the revision the KPI figures were read at (X-Company-Revision).
- Net Profit / Gross drilldown: company's own Other Income row; PC taken off site profit (PC column); loan interest row = interest not already on sites. All 9 companies: card = rows (0.00).
- Salary TDS: per-site lanes (lanes_of / walk_lane); 'sent' for corrections = that exact Journal in a sent batch (ca_tally_register); slip with TDS removed still exports its sent Journal + opposite; TDS added back after removal = new Journal on its own day.
- Other Income delete guard also reads first_opened_at / opened_by in old audit snapshots.
- Review iteration_15: FAIL 16; fixed 275, 280, 281, 252. Open: 276/277 (GST default: latest-saved-without-GST and GST-corrected older receipt), 279/282/284 (drilldown modal error/race/export totals), 283 (updating banner after 6 tries), 285 (Dues Book lock across revisions), 278 (gross office interest), indexes 259/260/272, 267 (reversed cash instalment in Milaan).
- Tests: check_p3_salary_tds.py (A-G), check_net_profit_company_income.py, check_salary_tds*.py pass.

## 2026-12-11 — धर्म pipeline v4 Phase 1
- Home 35 + 13 registers; Create (7 types) with Jaanch dry-run + idempotent save; photos (10/entry); Checking door; phone write whitelist; audit via=app + "App se" badge; Guide 4.0.0.
- Review iteration_16: fixed R-BUG-303, 312, 290, 293.


## 2026-12-11 — Phase 1 plan (13 pockets) built in Preview
- Pipeline A (धर्म): Create without View (names-only options incl. item last_rate null, Jaanch own figures), photos by Create right (own-only without View, exactly 10), Home line 35 = Checking flow, Checking filters/business date/open = clock + full detail (salary slips + staff advances now open), registers: website filters (income-sources list, salary payouts by staff), row → entry links (`GET /entries/{module}/{id}`), Excel/PDF (`/reports/{id}/files/{fmt}`), row-by-row Report check with screen filters, office_expense bill type. Guide 4.1.0 (`docs/owner-app/08-CHANGES-4.1.md`, fresh samples).
- Pipeline B (billpe): party reports were 403 for clients (process-only inner mark differed in the heavy-report helper) → mark shared via process env (owner_app/phone.py); empty type/party levels give a note page; Universal-Book-only page shows books; Run check message counts untested reports; indexes; guide `06-JANUARY-HANDOVER.md`. Run check on TEST billpe Preview Client: sab theek, 14/14 tested.
- Pipeline C: Jaanch safety proven (test_reports/safety_net/jaanch_proof_v41.json) — Jaanch kept. KPI drilldowns GST/TDS/Retention/Other now include reversal lines (= KPI); site-limited persons limited to own sites in kpi-drilldown (company-wide types refused). CORS exposes X-Company-Revision etc.; showcase newest-request guard. Raw Jaanch journal only for Owner/Super Admin. Publish checklist: docs/RELEASE_CHECKLIST_JAN2027.md.
- Testing: iteration_17 (18 findings): fixed R-BUG-313, 315, 316, 319; others listed in ROADMAP.

## 2026-12-11 — Client Monthly Summary (billpe.com portal)
- New "Mahine ka saar" at the top of the client portal (only when Current Status is ticked / in the person's role list): month picker (this month + 23 before), tiles (Recognised Income, Total Expense, Current Status), one line per own site (Kharcha, Aaya gross, Status) + total, buttons WhatsApp par bhejo (phone share sheet with the PNG, else wa.me text), Image (PNG download), Text copy.
- Backend `client_portal/summary.py`: read only through `views.read(current-status)` (same site-limited reader, client shape, guard, rate limit, access log); nothing stored, no new figure. Routes `GET /api/client-portal/v1/summary?month=YYYY-MM`, `GET /api/client-portal/v1/summary/image?month=` (route policies kind self). `me.summary` flag. Guide 04-REPORTS.md paragraph.
- Test: backend/tests/owner_app_v4/check_summary.py (lines = client's Current Status = owner's Current Status for the client's site, PNG 1080 px, bad months 400) BAD 0; portal screenshot OK.


## 2026-12-11 — Salary plan Phase 1, Pockets 1-4 (plan/plan.md)
- P1: salary payment popups fit (FIT_DIALOG / FIT_FOOTER in components/salary/SalaryPayParts.jsx: content scrolls, Save row sticky); no unpaid slip -> amber box "Slip banaiye" (/salary/payroll) + "Advance dijiye" (/advances), Save off; staff's own account = PartyBankSelect on the staff's Individual (main first), saved as `party_bank` copy on salary_payments AND its main payment (salary_v2.payee_bank); Staff Master edit shows the accounts + "Naya" and a UPI ID (staff.bank_details = StaffBank {upi} only, extra=forbid). Test tests/owner_app_v4/check_salary_p1.py.
- P2: backend salary_slip_edit.py + routes POST /api/salary-v2/slips/{id}/edit | /cancel | /make-again (policies finance.salary.edit). Basic = monthly amount - (amount / calendar days x absent) or rate x days (daily); pct_of_basic lines follow; bonus/penalty/HRA/TDS/named lines; reason always; fully paid = 409 (next-month adjustment or reverse first); partly paid net >= paid. Cancel = checked_status rejected + cancelled:true (counts nowhere via the Rejected rule; Checking cannot revive it; payments/recovery refused; Payroll Run/night skip it); Make again = new unchecked slip (made_again_from). run_payroll body moved to slip_lines()/make_slip(); save_slip() = old update_slip body (+cancelled guard, extra fields). Frontend EditSlipDialog/SlipEditParts/slipEditMath/SlipActions (CorrectSlipDialog removed). Daily-rate slips start at calendar days. Test check_salary_p2.py.
- P3: salary_auto.py: missing_staff (active, joined by month end: joining_date else created_at), make_missing (unique partial index salary_auto_month_once on auto_month), run_night (only the 1st, only month >= 2027-01, per company once, raw_db.salary_auto_runs), mail_lines in morning_mail. Hooked into /api/cron/lender-statements (never called in tests). GET /api/salary-v2/auto/missing, POST /auto/make (100 per click). Banner MissingSlipsBanner on Salary home. Test check_salary_p3.py (direct ST7301-only calls).
- P4: party_banks.payee_of / payee_text / payout_rows: Checking payment detail (get_payment) has payee_bank (kept copy, else party main account with fallback label); salary_payments Checking fields show company bank + staff account; phone facts rows "Kis account me gaya (party)" / "Account kaunsa". Website PayeeBank card (components/checking/PayeeBank.jsx). Party payment form already had the picker (autoMain). Test check_salary_p4.py.
- Test-data note: first P2 run put one Rs 1 bank salary payment on an ST7301 TEST slip that had a Govt TDS deposit (selection bug in the test, fixed); left as is (test company).
- Pending: P5 shared popup frame (also DialogHeader title overlaps the fullscreen/close icons on phone), P6 drill-down full page + Back, P7 audit, one independent review at the end.

- P5 (popups fit): components/ui/dialog.jsx DialogContent max-h(100dvh-2rem) + inner scroll, DialogFooter sticky (white plate), DialogHeader pr-12 (title clear of icons); alert-dialog same; index.css: a Radix popup's own last button row (no fields) sticky; 3 custom popups (Outstanding Receivable, Wallet setup, WP config) max-h 90dvh.
- P6 (drill-down = full page + Back): hooks/useDrillPage.js (layer stack on history; browser/phone Back closes only the top; own Back/Esc removes its step; per-area switch localStorage drill_popup_areas: 'insights', 'status'); components/DrillPageParts.jsx (DrillBack, DrillStyleSwitch, UpdatingLine, drillPageProps -> data-drill-page CSS). Shells: DrilldownShared ModalShell/ModalHeader/DrillPanel, TotalDues row, PositionDrill, CompanyReportPage site summary + PartB field drill, SiteCardTracePanel, CardFdBgList, ReportModal drillArea (CardBaaki, CardCumulative). services/visitMemo.js (30 views, memory only, token-keyed): KPI drill, useReport, usePeriodKpi, PartB, site trace reopen instantly; filters keep old figures + thin updating line.
- P7 audit: memory/audit/AUDIT_2026-12-11_SALARY_PHASE.md. Fixed: WP R1 stock value nondeterministic (sort created_at); 4 unreviewed labour-register routes reviewed (route_policies.json); party_banks new functions typed. Evidence: safety_net salary_p7 (compare vs post_v41; isolation 0 leaks).
- Review iteration_18 (FAIL, 22 findings): fixed R-BUG-326 (payment lists mask payee account to last 4: party_banks.masked on /api/payments and /api/salary-v2/payments), R-BUG-346 (percent-of-basic named lines stay and follow Basic on slip edit, backend + slipEditMath), R-BUG-334 (account chosen on the party Payment form for a salary slip now saved on the salary payout too, linked_payments), R-BUG-329 (Expense aggregate / position drill exports off while new figures load). Open: listed in ROADMAP.

## 2026-12-12 — Plan 12 Dec, Phase 1 Pocket A (salary) done in Preview
- A1: night slip run now saves like the button — `business_commands.service.system_save` (company lock, journal, revision bump, replay-safe key), 100 slips per save; nights 1-3 retry a company whose run did not finish (`salary_auto_runs.done`). Night + 2 Payroll Run clicks at once = one slip (check_dec12_a1.py).
- A2: CA Tally `tds_cuts` keeps Journals of cancelled / rejected slips (sent Journal + reversal stay); only cash explanations need a counting slip.
- A3: Staff Master `advance_recovery_monthly`; automatic slips (night, Abhi banaiye, Make again) cut min(amount, pending at month end, net); cancel reverses the recovery (dated `salary_recovery_reversal`) via `payroll_recoveries.give_back`.
- A4: Staff form Joining date (create + edit, YYYY-MM-DD); banner line "joining date nahi hai" (`no_joining`).
- A5: employer PF/ESI remembered (`pf_on`/`esi_on`) after a zero-Basic edit; Staff edit "Naya" bank account waits for staff Save (`holdNew`); "Slip banaiye" -> Payroll Run for that staff -> back to the payment; old payouts find the staff party via slip / staff record.
- A6: `GET /api/parties/{id}/pay-accounts` (kind self; Party View or Payment/Bill/Salary create-edit right; last 4 digits only) used by every account picker.
- Checks: tests/owner_app_v4/check_dec12_a1.py, check_dec12_a3.py, check_dec12_a5.py all BAD 0.

## 2026-12-12 (b) — Phase 1 pockets B-E + Phase-end review (iteration_19)
- B: Checking `can_decide` on cards + detail (website maker-checker / 2nd opinion / final Rejected); `/entries/{module}/{id}` read-only without Checking right; Checking-only photos while unchecked/flagged; `pdfs`; refused uploads erased; row-by-row + deeper Report check; labour search count; Salary Register payout filters; Owner "Jaanch: sirf checks" switch (Settings -> Android app). Check `check_dec12_b.py` BAD 0.
- C: 6 new phone Creates (site-transfer, labour, trip, kiraya, fee, other-income) -> 13, owner's order; Fee needs Bill create; Trip `double_fare` warning. `check_dec12_c.py` BAD 0 (also `--phone`, through a real linked phone session).
- D: `/version` `drafts` {20, 7 days, save key 30 days+, Jaanch again}. `check_dec12_d.py` BAD 0.
- E: Guide 4.2.0: `09-CHANGES-4.2.md`, `10-LOOK.md`, `look/` 10 jpg mock-ups (`tools/owner_app_mockups.py`, live ST7301 answers) + `design-4.2.json`; 07 regenerated (13); zip + START-HERE + release checklist. `check_dec12_e.py` BAD 0.
- Review iteration_19 fixed: R-BUG-352 (phone inner save allowlist now = every Create form's own path; the 6 new forms were refused on a real phone), R-BUG-350 (Trip double-fare warning without the other challan's rupee charge), R-BUG-326 (Detailed Salary Payments cards masked to last 4), R-BUG-311 (Other Income register row opens read-only via its own website page). Checks `check_review19.py`, `check_review19_311.py` PASS.

## 2026-12-13 — Guide 5.0.1: App Phase 0 complete, exact item filter, App look pages
- Pipeline (sirf juda): owner_app/r_family.py + r_more.py + webshape.py (QuickJS, website report configs) — 167 new reports for the 19 missing
  website screens (+ Quick Reports, WP Reports, Rate Intelligence, Reports Hub), each with a Report check; rights = website route rights.
- Website bug fix R-BUG-417: Real Stock Status / Party purchases Items filter = exact item id (same-name items never mixed). check_g5_exact_item.py.
- Guide 5.0.1: looks/ (100 app-look pictures), family pages, PENDING empty, download refuses a missing look. check_g5_phase0.py, check_g5_guide.py BAD 0.
- requirements: quickjs==1.19.4.

## 2026-12 — Review iteration 24: four fixes (Guide 5.0.1 re-rendered)
- R-BUG-440: Real Stock Status keeps two same-named items apart (one card per item id; same name shown with its code). Test check_g5_exact_item.py BAD 0.
- R-BUG-444: Staff Ledger picker now uses new list `salary-staff` (website /api/salary-v2/dropdown/staff ids); ledger opens 200 from it.
- R-BUG-441: catalog-membership lines are opens_only (never make an OK alone); family checks now compare tiles to the website summary. ST7301: 121 ok, 21 nothing-to-compare, 0 failing, 6 need a party/site pick (400 by design).
- R-BUG-456: Checking filter only on register.other-expenses (only website address that reads it); others refuse `checked` with 400.
- Open from iteration_24 (not fixed): R-BUG-460 picker shows only name+unit for same-named items; R-BUG-447 Material Rates default period; R-BUG-390/450 salary Make-again carry-over; R-BUG-442 one page per family not per report; plus mediums (renderer links/empty states, indexes, audit fields, old samples in zip).

## 2026-12-13 — Test-suite quality audit (read-only on app code; report in memory/test_audit/)
- Census in a throwaway env (own mongod + own server): 556 files, 5,148 tests -> 42% pass, 42% error, 8% fail, 8% skip; 180 files never pass (1,852 tests); 35 of 54 phone check scripts exit 0 even on BAD; no CI / publish gate.
- Mutation testing: 16 deliberate bugs, 11 caught. NOT caught: bill discount, GST %, paise rounding (also survive the 27-file wide net), Bills list company filter (only a 429 flake turned red), stock below zero (no test asserts "Insufficient stock"). Report check (pipeline = website) stays OK when stock value is 10% wrong.
- Live regression found by an existing test nobody ran: overall phone Check (/api/owner-app/v1/check) ok:false since 5.0.1, because 8 needs-a-pick reports count as errors. Not fixed yet (Owner asked to approve fixes first).
- Test-trust score 38/100 average over 20 levels; phase plan F1, T1-T7 in TEST_SUITE_AUDIT.md section 9, awaiting Owner permission.
- Safety: pod is 8 GB / 2 CPU; 4 parallel throwaway envs restarted the pod twice; a scratch copy inside the preview mongod hit its 1,024 open-files limit and restarted it. No data lost. Rules in memory/test_audit/LEARNINGS.md.

## 2026-12-13 (b) — T5 legacy-test triage + 5 website fixes (review iteration_25)
- Approval Workflow: Check button only where Checking can open the entry (was 404 'Entry not found'); on a past To date only for entries
  still waiting today (R-BUG-468: a Flag from an old report could send a checked entry back to 2nd Opinion); new-type entries (loan, FD,
  wallet kharch...) now show their saved details in the popup (R-BUG-463). Rows, totals, summary unchanged (proved on ST7301 + WA2606).
- Site Inactive / Reactivate: the before/after proof's heavy reads (e.g. Money Summary) went to the report helper process, which does not
  know the proof token -> 423 -> reactivation refused, site stuck inactive. Proof reads now stay in the main process, only with a live
  token (R-BUG-464: a forged header changes nothing). test_phase2_lock_recheck_iter247 10 passed.
- ~35 legacy test files updated to the Owner's current rules (salary TDS, CA 12 reports, Tally batch-only, EMD return date, no future
  Individual TDS date, interest = byaaj diya, list max 200...); list in memory/t5/TRIAGE.md. Gate scripts/gate.py 11/0/0.
- Open from iteration_25: R-BUG-471 (staff advance popup has no detail), R-BUG-466 (check-all sampler: picker 500 counts as nothing-to-pick),
  R-BUG-441/465/440 (family row contents; Real Stock Status after item rename), 467, 469, 470, 472.

## 2026-12-14 (T6 pockets)
- R-BUG-471 Staff Advance in Checking popup; R-BUG-473 Factory Cash wallet name; R-BUG-466 phone false all-clear (400 vs 502);
  R-BUG-469 as-on reports; R-BUG-472 indexes; R-BUG-465/440 Real Stock rename (item id); read-only views (company_masters, R-BUG-474 only
  allowed saves, R-BUG-476 payment-type defaults shown unsaved); legacy tests 182/184/188 + S4 unit; TDS Rs120 read-only finding.
- Tests: 16 legacy passed; test_view_never_makes_masters (scratch 27018) passed; proof_466 ok; lean ok.
- 2026-12-14 Phone Row Check: 1st / every 3rd / last line + every footer total in all catalog-family report checks (owner_app/rowcheck.py).
- 2026-12-14 Correctness pocket: R-BUG-475/477(journal)/478/479/480/483/490/491/495 (see PRD). Tests: test_view_never_makes_masters 2 passed.

## 2026-12 — First-50 phone pipeline + masters shown-not-saved (iteration_28 fixes)
- First 50 phone reports (owner_app/first50.py, guide 5.1.0, REPORTS-50.md); full registry kept; 137 top-level reports deferred (recorded in first50/REPORTS-50).
- Login no longer makes company masters (fixes R-BUG-477 at sign-in, R-BUG-504, and removes login-path R-BUG-483/474).
- R-BUG-491: Daily Kharch default heads shown (fixed ids, not saved) via kharch_defaults.py; the first save makes them.
- R-BUG-495: Tax Office type, its 2 offices (fixed ids) and Tax Payment type shown (not saved) via tax_defaults.py in party-types, parties and payment-types lists.
- Self-check: TE2520/NI0901 lists show them, DB counts unchanged; scratch tests 2 passed; first50 tests 3 passed.
- Open (iteration_28): R-BUG-466 all-clear on empty/forbidden picker, R-BUG-501 ZIP still packs 5.0 PDF, R-BUG-500/505/507 first-50 reach, 496/499 checking dates/counters, 506/508 background jobs, 502/503/509 guide extras, 465 rename history, 477 first-save adoption of same-name Payment head.

## 2026-12-16 — Phone 5.2: Naye 25 reports (Phase 1 of the 25-report plan)
- owner_app/first50.py: NAYE (7 groups: Important 8 + 17), NEW_25, PHONE = 75; 6 new दिखाओ forms; later = 106. Check everything stays FIRST_50 (by owner choice until background check).
- owner_app/naye.py: catalog `naye` = {name, story {place 2, Important}, groups [{key,name,reports [{report,name,form_of?}]}]}; story place 2 (owner: Insta-like stories, 1st or 2nd).
- registry.alone(): R-BUG-505 forms shown alone when parent closed; home.more now carries dikhao (R-BUG-507).
- Guide 5.2.0: 15-CHANGES-5.2.md, book DHARM-GUIDE-5.2.pdf + GUIDE-5.2.md (tools/guide5/phone.py front page); old 5.0 book moved to docs/owner-app-history/guide-5.0 (not in zip).
- Verified: catalog 75 tops / home 35 / more 23 / naye 25 (owner ST7301, WA2606); limited roles naye empty; one-time website match of 25+6 forms: 0 bad checks (rest nothing to compare); check_g5_guide BAD 0; tests 6 passed.
- Next: Phase 2 honest check (Mila/Fail/Band/Kuch nahi), Phase 3 background check (then add the 25 to Check everything).
- iteration_29 fixes: R-BUG-512 (virtual Tax Offices only on the last parties page, after paging), R-BUG-477/518 (first-save adoption keeps an owner-made Payment head's own settings), R-BUG-515 (samples/catalog.json + version.json regenerated at 5.2.0). R-BUG-513/514 checked: website itself is single-site / tax-summary ignores site_id (parity kept).
- Open from iteration_29: R-BUG-511 Excel/PDF for family reports (new 25 and first-50 family reports have files []), 510 per-report worked answers in book, 516 loan filter carry to Loans Register, 517 guide check pointer, 519 gzip at app server.

## 2026-12-16 Backdate window + wallet payee (Phase 1)
- entry_window.py, wallet_payee.py, ui/entry-date.jsx, wallet/PayeeNarration.jsx; iteration_30 fixes 528/521/522/523.

## 2026-12-16 Phase 2 dates/wallet/checking + guide 5.3
- late_entry.py, entry_days.py, LateTag.jsx, ledgerExport.js, entry-window.js, guide 5.3; iteration_31 fixes 534/535/537/543.

## 2026-12-17 Guide 5.4: background jobs, exports everywhere, account closing + sign out everywhere
- owner_app/jobs.py, routers/owner_app_jobs.py, owner_app/empty.py, owner_app/file_blocks.py, account_close.py, routers/account.py, pages/AccountPage.jsx, pages/DeleteAccountPage.jsx, components/account/*, services/signOut.js; docs 17-CHANGES-5.4.md, book guide-5/DHARM-GUIDE-5.4.pdf; iteration_32 fixes 537/560/562+566/569.

## 2026-12 — Review iteration_33 (after 5.4.1) — 4 fixes
- R-BUG-574: phone PDF export (direct + background job) was broken (filename lost behind a comment) → fixed in owner_app/files.py; tax-summary PDF 200, 100872 bytes.
- R-BUG-554: require_ceo now checks the CEO session number (Sign out everywhere ends old CEO tokens on /api/ceo/*) — deps.py.
- R-BUG-577: /alive for a CEO token checks the CEO session number — emergency_lock.py.
- R-BUG-585: wallet-ledger Check skips the closing-balance comparison when the website hides the balance — r_more.py.
- Open from iteration_33 (not fixed this turn): 558/559/575/587/560 interrupted/concurrent closure races, 567/584 old stored files after right/site removal, 576/578/588 sign-out client edge cases, 573/548/579/580/581 job races/index, 582/583/510/586 guide/contract extras.

## 2026-12-18 — Phase 1 (plan /app/plan/plan.md) + review iteration_34 (4 fixes)
- Pocket 1: kept Excel/PDF refused (403 + reason) when rights/role/sites/wallets shrank since it was made — owner_app/file_reach.py (reach stored in jobs.begin, checked in jobs.file). Wallet grants added after review (R-BUG-590).
- Pocket 2: Hindi shaping in phone report PDFs — owner_app/pdf_text.py (para + cell), uharfbuzz==0.57.0 in requirements; only Hindi lines shaped; sweep memory/t9/pdf_hindi_sweep.py ST7301: 77 SAME / 0 differ. Card facts + tile values too (R-BUG-593).
- Pocket 3: samples/naye regenerated (paged tables limit=3, cut tables carry _sample); guide front page tools/guide5/samples.py ("Sample answers").
- Pocket 4: account_staff.py (staff side split out); one winner for staff ask (cancel only from waiting → 409; decide only waiting/approving); waiting() finishes 'approving'; settle re-checks after writing closes_at; emergency_lock.refuse_if_locked → closing_kept; Users screen writes NOT_CLOSED + stays_closed.
- Review 34 fixes: 600 loan-interest export tiles/footer now sum every cursor page (file_blocks.next_table; ST7301 31 loans, 9200 = rows = footer); 590 wallets in reach; 593 Hindi in value cells; 589 version back to 5.4.1 per plan (changes noted as "5.4.2", 17-CHANGES-5.4.md §9).
- Open from review 34: 559/575/591/595 interrupted/concurrent company-closing recovery edges (existing sessions read only the lock row; cancelling with date still present); 594 queued job reach snapshot vs later grant; 597 reach over-strict (any removed key blocks); 592/599/596 audit duplicate / stuck decided ask / id index; 510/598/586 samples page totals, tile cut at 8, loan cursor sample.

## 2026-12-18 — Fuller Samples (user ask)
- tools/naye_samples.py: tiles / facts no longer cut at 8 (R-BUG-598); totals kept. tools/guide5/samples.py: every tile, every fact, each table's whole Total line by column label; cursor report (loan-interest) marked "sirf is page ke lines ka"; no 8-block cap.
- Verified: all 25 samples' tile counts and table-total presence = live ST7301 API; book re-rendered (238 PDF pages, samples on 8 pages, 130 Total lines); check_g5_guide BAD 0.

## 2026-12-18 — Phase 2 + Phase 3 (plan /app/plan/plan.md)
- Company closing: company_closing.py (lock row carries closes_at + close_ask + close_set_at; day written before the ask; reconcile at sign-in / phone open / CA link / Account page / when a session meets a due day) — 559, 575, 591, 595. account_close.py now uses it; ask() pre-checks open ask; cancel clears only its own day. account_staff: audit once via `logged` claim (592); waiting() clears decided marks and lists only waiting (599); id indexes (596).
- Jobs: owner_app/job_slot.py claim() atomic slot (548), other work running → 409 (580), id index (581); check done = len(reports) (573); kept check answer summary rebuilt from shown rows via check.summary (579); file reach = widest(start, end via /api/auth/me) (594); file_reach reads wallet_access fresh.
- Sign-out: signOut.js 8s timeout, only r.ok counts (576/588); signOutHere for Layout + CEO (578); manifest key for CEO button updated.
- Android page shows guide version (583) via GET /api/owner-app-links stamp.
- Hindi in every server PDF: backend/pdf_hindi.py installed in server.py (Canvas draw*String + Paragraph init, only Hindi lines; English byte-identical; salary slip verified).
- Phase 3: Checking late filter + filtered counts (website checkingFilters.js + phone r_checking `late` flag), entry day shown (496); entry-window midnight timer + visibilitychange (525); entry-date keeps own day or window only (540); wallet ledger remarks for P2 cash receipts + cash loan drawdowns (544). 477 verified fixed; ₹120 by design; 465/440 no id-less lines in preview.
- Not done by decision: 597 (reach over-strict, safe), 582 (Create menu in /version: waits for mobile entry forms), browser-made jsPDF exports Hindi (jsPDF cannot shape).
- Review iteration_35 fixes: 601 Checking header "filter me" counts the open tab; 602 a kept Check everything answer is hidden (failed + "dobara chalaiye") when the person's rights / sites / wallets shrank since it ran (jobs.rights_now async); 586 loan cursor sample keeps its whole 25-row page; 510 guide sample shows each sample line whole (+N more note). Guide re-rendered (tools/guide5/jobs.py reads job_slot.STALE).
- Open from iteration_35: 595/605 company-closing interleavings (cancel A + ask B during A's recovery; interrupted ask is discarded after 60 s rather than completed), 594 a right granted and removed during one export, 592 audit after claim, 603 native picker still shows in-between days (refused on pick), 604 dates west of UTC, 606 Clear keeps module, 607 zero badges.

## 2026-12 — Guide / API 5.5.0: Aur kaam ki reports (30)
- Phone catalog 75 -> 105 main reports (first50.NEW_30 + DIKHAO forms), Naye gets 6 groups with box "Aur kaam ki reports"; Home 35 / More 23 unchanged; held back 68.
- Files (Excel/PDF), Check everything, `either` (Party Transactions: party_types or parties), samples in docs/owner-app/samples/aur (30, all 200), DHARM-GUIDE-5.5.pdf + 18-CHANGES-5.5.md; integrity BAD 0.
- Sweep (memory/t9/sweep30.py): WA2606/FU1750/JO2026 owner + accountant + supervisor + checker: 0 unexpected bad; ST7301 owner files ok (Audit Trail file 409 by design).
- Review iteration_36 fixes: 611 + 612 the 5 new Full Reports show only the filter boxes their website report uses (r_family.TAKES: credit-analysis site+to; progress-tracking / daily-progress to only; subcontractor / labour-contractor period+dates, no site); 608 guide zip needs all 30 samples/aur files (503 if one is missing).
- Not changed by decision: 589 (5.5.0 was approved by Owner for this batch), 609 (website Full Reports also take one site).
- Open from iteration_36: 602 saved Check everything answer vs a wallet right removed while it runs; 610 staff with only a new form's right (form alone not in Naye/More, no form_of); 510 guide prints 3 sample lines + count; first 75 Full Reports (site-performance, supplier-analysis, bank-reconciliation, cost-analysis, material-vs-budget, approval-workflow, document-aging, overview) still show boxes the website ignores — kept unchanged on purpose (first 75 must not change) until Owner says.

## 2026-12-18 — Guide / API 5.5.1 (App Agent W-44 / W-47 + open points)
- W-44: Category Kharch rows open phone places (r_more.kharch_open: Daily Kharch -> /entries/expenses/{id}; Wallet Spend -> wallet-ledger that wallet + day). App Agent had made these lines non-tappable; they can enable them again.
- W-47: a दिखाओ form named like its report gets the website box: "Audit Trail (Full Reports)" + Stock Movement / Consumption Analysis / Dead Stock (registry.py, Reports Hub keeps plain names).
- 610: every दिखाओ form row carries form_of (first50.FORM_OF, registry.public).
- 611/612 generalised: website_catalogs.json Full Reports rows carry `takes` (route query params, tools/export_report_catalogs.py) + `as_of`; r_family offers only boxes the website reads (13 reports; 8 of them in the first 75; figures unchanged). Removed boxes in an old link are ignored (spec `quiet`, kit.Ask), other unknown filters still 400.
- 602: Check everything job keeps reach_at_end (wider of queue + end) like files (jobs.reach_at_end).
- Review iteration_37 fixes: 614 Category Kharch Wallet Spend limited to the person's ticked wallets (daily_kharch.kharch_report, website + phone; owner unchanged 82 entries / 368); 613 wallet-ledger accepts inactive wallets from /api/roznamcha/wallets?include_inactive=true.
- Proof: snapshot before/after 9 people (memory/t9/snap551), sweeps ST7301 109 ok/7 nothing/0 bad, WA2606 38 bad 0, JO2026 accountant 6 expected 403, ST7301 files ok (Audit Trail 409 by design); tests test_owner_551 (3), test_owner_jobs_reach (1, scratch), first50 (7), jobs (3); guide integrity BAD 0.
- Open (by decision): 602/594 grant given AND removed inside one running job (rare race); 615 Daily Kharch reversal opens the original like the website does; 609 Full Reports single site (website endpoints take one site_id); 617 Create menu in /version (waits for mobile forms); 618 restored rights show the old answer again; 619 roznamcha_entries (company_id, expense_id) index; 510 guide sample 3 lines; 616 Home pin (not asked).
- 2026-12-18 correction (5.5.1, same version): Site box restored on EVERY Full Report. access_control/guard.py reads ?site_id / ?site_ids for every /api/reports/* call and
  narrows every read (ReportDBProxy / financial_report_common.requested_sites), so a report's own signature not naming site_id proves nothing. Real-data proof
  (memory/t9/boxes_real.py, JO2026 / ST7301 / FU1750, GET only): Site changed figures in 58 of 59 Full Reports (Daily Progress: no data). From / Period never changed in the
  7 phone reports that lost them (approval-workflow, document-aging, overview (+To), material-vs-budget, credit-analysis, progress-tracking, daily-progress). R-BUG-611 was a
  wrong finding (static reading); 5.5.0's late fix had removed Site from 5 new reports — undone. Multi-site already works at the reading layer (site_ids=a,b; site-performance
  total_sites 1+1=2) -> Kai Site Filter phase is mostly website picker + phone box + per-report proof.

## 5.6.0 — 2026-12-18 (Preview) — plan /app/plan/plan-5.6.md
- Phase 1: company_close_day.py (set_day held / clear_day / save_stopped, R-BUG-595/605), account_staff.finish logs unless already in history (592), owner_app/job_watch.py (reach read every 2 s while a job runs, 594/602; Reader.get(fresh=True)), index wallet_leg_of_spend (619).
- Phase 2: website ReportsCenterPage many sites (site_id for one, site_ids for many), boxes from catalog `takes` (report_boxes.with_takes), All Time preset = from 2000-01-01 (R-BUG-625, ReportFilterPanel onPreset); phone full.* `site` multi; labels via report_boxes.asked_sites; Inactive Parties + Data Quality are as_of (R-BUG-622).
- Phase 3: Category Kharch reversal row opens its own entry; phone entry `original` link.
- Phase 4: Checking Clear resets module (606), tabs show 0 (607), formatDate local day (604), EntryDate older day held read-only + "Apni tareekh" chip (603).
- Phase 5: owner_app/pins.py + routers/owner_app_pins.py (GET/PUT /api/owner-app/v1/pins, catalog.pinned), owner_app_pins collection.
- R-BUG-628: Category Kharch Wallet Spend for a use-only (no balance) wallet = own spends only, like the wallet ledger.
- Guide 5.6.0: 19-CHANGES-5.6.md, DHARM-GUIDE-5.6.pdf (254 pages); 5.5 book moved to docs/owner-app-archive. check_g5_guide BAD 0.
- Verified: all 59 phone Full Reports with 2 sites open + Report check (ST7301 Owner, FU1750 site viewer) bad 0; catalog/home/more/naye same for 9 people apart from the Site box; scratch suites pass (run each file alone).
- Testing iteration_38: fixed 622, 625, 628 (+ docs). Open: 624 Project Overview with one site of a multi-site project, 602/594 a grant given and taken back inside 2 s, 620 pins over 8 with hidden ones, 626 duplicate approval log on simultaneous approve, 629 stock From (real data shows From does change those reports), 627 phone pin UI = App Agent.
- 18 Dec (App Agent W-49..W-54): wallet-ledger applied.period (one day = "29 Nov 2026 (Sunday)", kit.period_words); pins no-right = 403, wrong / 9+ = 400; sign-out routes documented (POST /api/owner-app/v1/sign-out, POST /api/auth/sign-out-all; no /api/auth/logout); FU1750 9017532602 = site-403 test person; 500/502 = preview reloads during edits. 19-CHANGES-5.6.md §6-7.
- Testing iteration_39 fixes: R-BUG-634 Category Kharch phone category choices (key), R-BUG-635 Reader retries a GET 5xx once + retry hint, R-BUG-620 pinned capped at 8. Open: 602 (<2 s grant), 632 (Daily Kharch rows follow expense rights like the Expenses page, not wallet ledger rule), 625 All Time = 2000-01-01 (same as server's own all-history start), 633 two-phone pin race, 623 takes still lists from_date for as_of reports.
- 18 Dec: public /privacy page (frontend/src/pages/PrivacyPage.jsx, route in App.js next to /delete-account), Hinglish + English, contact Abhishek@billpe.com, name SitePe. Self-checked by screenshot. Needs redeploy for production.
- 18 Dec: sign-in page footer links Privacy Policy (/privacy) + Delete account (/delete-account) on mobile and desktop (components/LegalLinks.jsx). Self-checked by screenshot (both open).

## 2026-12-20 App Agent final list (website-final.md) — website ka jawab (version stays 5.6.0)
- Reply: docs/owner-app/20-JAWAB-5.6.md (in guide zip). No business entry changed.
- Phone: `as_of` on every report answer; hero marks (owner_app/marks.py + marks.json, 194 marks / 111 reports) and 60 opens (only with right; days only ISO; site kept or open dropped).
- NC fixes: Loans/FD 'Opening added' column; expense tiles + Staff advance / Site transfer / PC (= Total cost); salary arrears counted once per line (NC-18); 'Advance (Individuals not in Salary)' tile; new staff links an Individual only on same name + phone (NC-19, old links untouched); labels for NC-5/6/7/12/16/22/23, P-16; P-23 counts; P-25 margin null at 0 revenue (cache v3).
- Checks: 232/240 phone report checks ok (8 need a selector). Testing iteration_40: fixed 647, 637, 638, 636. Open: 643 (old supplier-advance rule tile), 639/640 outside-Salary advance edge cases, 641 cached as_of, 642 Cash Day Book site-titled table hero, 644 index, 645 no company net-profit tile, 646 pins, 635 retry after 423, 602.
- 2026-12-20 (Owner): Supplier advance = its own tab on Expense Summary (website + phone): tile 'Supplier advance (total me nahi)' + table of payments (ST7301 ₹1,90,453 = Total Party Dues supplier advance). Old switch KHARCHA_SUPPLIER_ADVANCE_INFO_V27 / advance_in_total removed everywhere (reports_simple, dashboard_widgets, site_trace, status/insights drilldowns, rule_v26, r_status, universal book); before/after snapshot of 8 money endpoints × 2 companies: 0 existing figures changed. Self-tested (no testing agent run).
- 2026-12-20: Supplier advance ageing: `age_days` per line (IST today − payment date; kharcha_live.expense_rows), website column 'Din se pending' red over 30 days (oldest first), tile 'Supplier advance 30+ din purana' (summary.supplier_advance_old, hidden at 0). ST7301: 23 lines, all 22 days → tile hidden. Self-tested (API + phone check ok).

## 2026-12-20 Liquid Glass redesign
- glass.css tokens/classes, services/look.js, Droplet, LoginGlass, LookCard; Home/Insights tokens glass; FloatCard lg-float;
  ui popups lg-pop; GLASS_PAGES in Layout. Fixes: R-BUG-648, R-BUG-652, R-BUG-649.

## 2026-12-20 — New SitePe logo
- User-supplied ruby/water "Sitepe" logo (public asset URL) via shared `frontend/src/components/BrandLogo.jsx` (CSS crop: `full` wordmark / `icon` ruby S).
- Login (desktop + mobile top bar) shows full logo; page loader, company/employee signup, CEO sidebar show S icon. Company sidebar still shows customer company name (unchanged).
- Login still one-screen (1440x800, 375x667 no scroll). Old public/sitepe-logo.png no longer referenced.

## 2026-12-20 — Login 2 tiles, blade scrollbar, no "धर्म" on website
- Login: Privacy/Delete tiles removed (pages /privacy, /delete-account still public for Play Store); Create Company + Join Team tiles bigger; login scroller hidden; column top-safe (flex-start + auto margins); fits 1366x657, 1280x600, 390x700, 360x600 without scroll.
- Global scrollbar (index.css): clear track, glowing blade thumb pointed at both ends (radial-gradient), Night cyan/violet, Day teal/violet; Firefox thin fallback.
- Website text: "धर्म app" -> "SitePe Android/phone app" on Privacy, Delete account, Account pages; guide zip fallback name sitepe-app-guide.zip. App Agent guide zip contents/folder (dharm-app-guide-*, DHARM-GUIDE PDF) unchanged (tests + App Agent depend on it).

## 2026-12-20 — Company logo on sidebar, clickable Home lists, readable toasts
- Sidebar top shows the company's own Company logo (existing /api/company/logo) instead of the name; poster-like pictures crop to middle band (services/companyLogo.js fitOf). Owner/Super Admin "Logo" pill opens the existing LogoDialog (now exported). Logo reads use own cancel group + fresh (no loss on page change, no stale after save); failed read keeps shown logo, 1 retry.
- Home Top parties (components/home/TopParties.jsx) -> /ledgers?party=&name=&from=&to=&site=<comma list of the sites the figures were read for>; LedgersPage deep link accepts comma site list. kpi pack top_parties now carry id.
- Home Recent activity (components/home/RecentActivity.jsx) -> /challans|/bills|/payments/<id>; links only when the person can open that page.
- Toasts follow Night/Day (ui/sonner.jsx + sonner.css, selectors [data-sonner-theme]).
- Testing iteration_43: fixed R-BUG-661/667 (ledger sites), R-BUG-665 (logo lost on page change), R-BUG-666 (stale logo). Open: R-BUG-664 (KKT must upload logo in production), R-BUG-662 (legal links removed from login on purpose by user), older R-BUG-646/651/652/633/663; R-BUG-654 is intended (All time = 10 years).
- ST7301 left without a logo after tests.

## 2026-12-20 (night) — Home glass look + see-through logos
- SitePe logo = see-through ruby/water wordmark on a glass plate with a few droplets (login, signup desktop+phone, loader, CEO). Company logo plate in sidebar: see-through logos float (glow in own colours), poster logos melt in with feathered edges.
- Home: sliding glass lens for period chips (spring + stretch) and Night/Day switch (also Insights), soft glass cards/panels, gel CTA, light droplets on KPI rims, silk art and logos.
- KKT see-through logo: /brand/kkt-logo-glass.png (installed on ST7301 preview; owner uploads it in production via Logo pill).
- Testing iteration_44: fixed R-BUG-666 (old logo read could win), R-BUG-668 (chip lit for a custom To date), R-BUG-669 (phone signup emoji -> logo). Open: R-BUG-667 (top-party link during site reload, short race), R-BUG-664 (needs upload), R-BUG-654 intended (All time = 10 years).

## 2026-12-21 — Lists: payment search, check on the list, back to the list, wallet/kharch photos, bill party filter
- Payments list: search box (payment no / UTR / party / remarks / exact amount); Type menu uses the company's own payment types + Wallet Spend; several types really filter (backend comma lists, backend/list_filters.py).
- Bills list: several types filter together; Party menu shows only the chosen types' parties (masters smart party_type comma list); changing Type clears the Party.
- Payments/Bills/Challans/Daily Kharch lists + entry pages: red "Check" button opens the Checking window right there (components/checking/CheckHere.jsx, maker-checker kept); phone cards show it too.
- Entry page Back (and Daily Kharch edit Save/Cancel) goes back to where you came from; lists remember filters, search AND page on Back (hooks/useListState.js, sessionStorage sp-list:*).
- Wallet Spend (Individual + Category) and Daily Kharch: compact "Photos & documents" strip near the top; edit dialogs show/add the entry's photos. Payment checking window also shows a wallet-spend payment's receipts (components/checking/PopupPhotos.jsx).
- Testing iteration_45: fixed R-BUG-670 (page not remembered), 673 (party kept after type change), 674 (wallet receipts missing in payment check), 681 (Daily Kharch edit Back returned to form). Open for discussion: 671 (fast typing overlapping results), 672 (unmapped type -> all parties), 686 (?query lists don't restore), 677/678/680/682/683 and smaller items.

## 2026-12-21 (night) — Check Next Entry + Daily Kharch search
- After a Pass / Reject / 2nd Opinion from a list (Payments, Bills, Challans, Daily Kharch), a toast offers the next entry waiting for this checker on that page; "Agli check karo" (check-next-btn) opens its Checking window right there (components/checking/checkQueue.jsx; CheckHere rows prop).
- Daily Kharch list search (filter-search): Kharch No, naam, category, wallet, remarks or exact amount (backend/text_search.py kharch_search; GET /api/expenses?search=). Payments search moved onto the same helper, results proven identical (memory/parity/list_search_before|after.json).
- Testing iteration_46 fixed: R-BUG-697 (phone Challans Check now on the card), 695 + 691 (no Check / Next on your own 2nd Opinion), 694 (message now says "Is page par"). Open: 699 (Next tapped while a slow list is still loading can miss), 700 (another checker may have checked the offered entry meanwhile; server refuses), 696/698/701/678/682.

## 2026-12-21 (late) — App agent asks NC-25, NC-26
- NC-25: owner-app period text for an "All recorded history" open (date_from 1900-01-01 or earlier) now reads "Shuru se – <to>" (owner_app/kit.py period_words; kind/from/to unchanged). Checked: bank-book 1900 -> 'Shuru se – 21 Dec 2026'.
- NC-26: Monthly Lender Statements tiles "Principal repaid" and "Interest paid" now show minus like the loan lines (website LenderKpiStrip + owner_app r_ledgers tiles), matching the page note "Minus = paid off". PDF/Excel files unchanged. WA2606 Nov 2026: tile −8,960, lines −1,000 / −100.

## 2026-12-22 — KKT office WhatsApp list (9 points)
- Checking popup photo viewer buttons dead: Radix modal sets body pointer-events:none; DocumentLightbox now pointer-events:auto + data-keep-dialog (closeGuard keeps the popup open while a photo is open).
- Browser tab title per page: hooks/usePageTitle.js ("Parties · SitePe").
- Challan edit: Site can be changed (only active sites listed; backend challan_view.edited_site blocks moving to an inactive site; line stages cleared to null).
- Site-transfer dispatch challans: list/detail show Company Challan No = transfer no and Party = "Sender → Receiver" (challan_view.name_transfers, display only).
- Site transfer detail: Rate per line (book rate + "Aapka rate X · stock ka average rate laga"); form shows the source stock average rate dispatch will use. Valuation unchanged (carrying cost, by design: ST00013 typed 290, book 286.51).
- Bill form: "Site Challan No" block (challan_refs) moved into Bill Details where Supplier invoice no was; Supplier invoice no (GST/Tally) kept after it.
- Wallet-to-wallet transfer photos: Cash Transfer page + ledger Transfer modal (components/wallet/TransferPhotos.jsx); saved on both legs (roznamcha_entries, entry_ids from POST/GET transfer).
- Bills party filter: production RCA (deployer, read-only) — EG5524 data correct; the 6 names in the screenshot are party_type=supplier; filter request carries party_type. No code change.
- Testing iteration_47: fixed R-BUG-705, 711, 708. Open: 704 (wallet grant not checked on wallet photos), 702 (ledger rows don't show photos), 703, 706, 707, 709, 710, 712.

## 2026-12-22 (eve) — Ledger photo icon, wallet photo wall, Check Next across pages
- Wallet ledger: every line carries photos {module,id,count} (backend/wallet_photos.py; own photos for transfers/adjustments, else wallet spend / Daily Kharch / payment receipts; count 0 where the viewer lacks that module's view right); camera+count button opens a photo dialog (components/wallet/LedgerPhotos.jsx).
- Wallet photo wall (backend/documents/reach.py wallet_gate, in load_entity for every /api/documents route): roznamcha_entries + roznamcha_expenses photos only for Owner/Super Admin, people given the wallet, or the maker (not in Factory Cash); checkers (workflow.checking.view) may view only; others 404. Add/Remove buttons follow the same wall (wallet_allows). Probe: backend/tests/wallet_photo_gate_probe.py.
- Check Next: when a page has no more waiting entries and a next page exists, toast "Is page par sab check ho gayi" + "Agla page kholo" (check-next-page-btn) opens the next page and its first waiting entry (checkAsk.js first/not wish; CheckHere `more` prop).
- Ledger Transfer modal closes before photos upload (no double transfer).
- Testing iteration_48 fixed: R-BUG-713, 715, 716, 717. Open: 724 (GET /api/roznamcha/expenses lists all wallets' spends to roznamcha viewers), 714/718/725/726 (next-page timing with Unchecked filter / slow loads), 719 (count refresh after adding in dialog), 722, 711, 700, 699.
