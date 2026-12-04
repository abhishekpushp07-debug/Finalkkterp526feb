# Phase 2 — final Rejected counts nowhere (owner rule 2026-12, Phase 2 chosen FIRST)

## Rule (decided, never ask again)
- Final Rejected entry: stays in its own module list, entry page, Checking ("Correct and send again") and history, named Rejected.
- Its value counts NOWHERE: totals, balances, ledgers, dues, GST/TDS, stock, CA book, Tally, Universal Report, owner app, client portal, dashboards.
- Money view: a rejected bill's challan / register entries show as NOT billed in reports; a rejected kist bill is not in "Bill bana"; a rejected subcontract bill frees its Fixed room (its Edit re-checks the room).
- Workflow view (decided 2.1): a challan / register entry held by a rejected bill can NOT go into a new bill; the fix is Edit of that rejected bill (Correct and send again). So receipt_invoicing capacity, supplier_invoice billed-per-challan and control_sources (approval workflow) keep the rejected bill's hold.
- Edit of a rejected entry sends it back to Checking (existing recheck rule) -> counts again only after it is passed.
- Ledger-payment business: bills one side, payments other side; a payment is never tied to a bill.
- Everything before 1 Jan 2027 is test data: no migration questions.

## Shared helper
- `backend/rejected_rule.py`: COUNTS (`$nor`, never overwrites a query's own checked filter), counts(doc), counting(query), counting_for(collection, query) for code that reads many modules by name (only RULE_ON collections change), counted(pipeline).
- Each pocket adds its collection to RULE_ON and wraps its own direct reads. Never filter: lists, entry pages, Checking / control / approval / exception / activity counts, site_inactive data ledger, opening first-movement date, number validators.

## Proof method (every module pocket)
- Fixture: final-reject chosen ST7301 entries with `tests/tools/rj_fixture.py module:NO ...` (Step Checker, then Step Checker Two).
- `tests/tools/rj_snap.py snap A.json` (old code) -> change -> `snap B.json` -> `twin COLL IDS C.json ST7301` (entries moved out of company for the read).
- diff B C: only lists / entry pages / checking may differ (Rejected == not there everywhere else). diff A B: what changed.

## Pockets
- 2.1 Bills — fixtures BILL00227 (kist + GST + TDS), BILL00009 (from challan, GST), BILL00261 (register + retention), BILL00008 (direct, stock, GST): DONE 2026-12-05
  - Bill money reads wrapped in ~30 files (external_bill_query consumers via supplier_settlement, report_pipelines x12, profit / oracle / rule_v26 / kharcha, CEO center money, dashboards, KPI, insights, outstanding, market, legacy + simple reports, async ledger export, ledger_periods, snapshot_engine, status_drilldown, profit_site_batch, labour_deals usage, subcontract billing / report, purchase_item_reports, register_reports, wp material).
  - Proof: snapshots 177 reads. diff B C (new code: rejected vs absent) = only Checking / control / list / activity. diff B AC (old code, bills absent) = same, plus tax-summary row order (fixed: rows now newest first, explicit sort).
  - Tests: tests/test_rejected_bills_iter364.py (rule unit + 4 fixtures visible but not in ledger; waiting + 2nd Opinion still count; payments untouched).
  - UI: components/checking/CheckStatusBadge.jsx (CheckStatusBadge, CheckStatusText, RejectedNote); BillDetailPage badge + note; BillsPage colours + 2nd Opinion / Rejected filter.
  - Left for the Stock pocket: a direct bill's stock receipt (stock_transactions GRN row, own Checking) still adds stock. materialization daily_summary (flag OFF) untouched.
  - 2nd Opinion fixture: BILL00228/2026-27 (first reject by Step Checker only) stays flagged, counts in its ledger.
  - Decided: Pending Challans COUNT (insights) and approval workflow keep a challan held by a rejected bill as converted (workflow = fix the bill); site kharcha still counts the challan value. Plain Bills CSV list export keeps rejected rows with status.
  - Tester: test_reports/iteration_364.json (0 critical; note wording fixed for subcontract bills -> "Labour Register → Subcontract Bill badlo").
- Next pockets (one by one, same proof): challans, payments, expenses / PC, receipts & income, labour register, salary, stock, P2, FD/BG, site transfers, openings.
