# Phase 2 — final Rejected counts nowhere (owner rule 2026-12, Phase 2 chosen FIRST)

## Rule (decided, never ask again)
- Final Rejected entry: stays in its own module list, entry page, Checking ("Correct and send again") and history, named Rejected.
- Its value counts NOWHERE: totals, balances, ledgers, dues, GST/TDS, stock, CA book, Tally, Universal Report, owner app, client portal, dashboards.
- Money view: a rejected bill's challan / register entries show as NOT billed in reports; a rejected kist bill is not in "Bill bana"; a rejected subcontract bill frees its Fixed room (its Edit re-checks the room).
- Workflow view (decided 2.1): a challan / register entry held by a rejected bill can NOT go into a new bill; the fix is Edit of that rejected bill (Correct and send again). So receipt_invoicing capacity, supplier_invoice billed-per-challan and control_sources (approval workflow) keep the rejected bill's hold.
- Edit of a rejected entry sends it back to Checking (existing recheck rule) -> counts again only after it is passed.
- Ledger-payment business: bills one side, payments other side; a payment is never tied to a bill.
- Everything before 1 Jan 2027 is test data: no migration questions.

## Owner decisions 2026-12-04 (second round, never ask again)
- Order: 2.2 Challans -> 2.3 Payments -> 2.4 Expenses -> 2.5 Stock -> 2nd Opinion reminder -> Edit pockets.
- STOCK: if the rejected bill/challan's material is already issued (stock would go below zero), the FINAL Reject is BLOCKED with a clear message to the checker ("pehle kharch wali entry theek karo"). Never negative stock.
- EDIT: every module that today has only Cancel / Reverse gets its own Edit button (one pocket each, after the 4 tasks): Govt Receipt, Site Transfer, Stock entry, Stock count, Salary payment, Salary TDS deposit, Bill TDS deposit, Wallet top-up / transfer, Opening balance, Loan drawdown / repayment, P2 deal + collection. Edit -> back to Checking.
- REMINDER: only the in-app red banner (no email, no new cron): entries waiting in 2nd Opinion > 2 days.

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
- 2.2 Challans — fixtures CH00024 (approved, GST) + CH00019 (final Rejected by rj_fixture), five TEST Rs 1 challans of iter363: DONE 2026-12-04
  - RULE_ON += challans. Kharcha (rule_v26.challan_counts) and audit_book already left rejected challans out.
  - challan_rows (register / ageing / mismatch / approval billing): rejected out unless the Rejected filter is chosen; "_held" = challan whose bill is Rejected -> NOT in "Make the bill" (fix = that bill's correction).
  - A rejected challan cannot be billed: receipt_invoicing + group invoice refuse (rejected_rule.REJECTED_CHALLAN); open-challans list leaves it out; UI hides Convert for it.
  - Totals: dashboard + KPI + insights challan count/amount, party summary challan value, company_report challan stock fallback, item-spend / rate-compare pending challans.
  - UI: ChallanDetailPage badge + RejectedNote, ChallansPage colour word + 2nd Opinion / Rejected filter.
  - Proof: diff B C = only Checking / control / list / activity + GRN / rate-history rows losing the challan's number label (stock rows stay: Stock pocket). Tests tests/test_rejected_challans_iter366.py 7/7.
- 2.3 Payments — fixtures PAY00580 (supplier bank), PAY00581 (Payment + TDS), PAY00582 (Only TDS), PAY00585 (labour) final Rejected; REV00616 (reverse of PAY00615) final Rejected: DONE 2026-12-05 (tester iteration_368: 56/56, UI ok)
  - RULE_ON += payments. ~45 files: every payment money read wrapped (counting / counted / counting_for): profit + kharcha + rule_v26, supplier sources / settlement / bill_settlement_core / opening timeline, staff + lender ledgers, registers (payment_rows: out unless Rejected filter), bank_ledger + bank_book lines + audit_book (find + its own bank specs), TDS register, CA book, oracle, outstanding, company_report_v1, CEO money (activity counts kept), KPI, dashboard (+ monthly chart), insights, widgets, legacy + simple reports, report_pipelines x13, budget actuals, site money, quality, control kpi paid, new-parties paid, ledger export.
  - Reverse rules (payment_rejects.py, same as PC): Rejected payment -> Reverse refused 409 (already out; fix = Edit). Reversed payment -> Reject refused 409 at first and final Reject (its reverse already cancels it; Approve it, or Reject the reverse). Rejected manual reverse -> never happened: its payment gets status / reversal_id unset (audit "reverse_rejected"), counts again and can be Edited; reversing it again refused 409 (the rejected reverse row keeps the unique key).
  - Mirrors (salary / loan / wallet / staff advance payment rows): a rejected payments-face row leaves the payments-based books; its module face (salary_payments etc.) is the later module pocket. Module reverse rows (salary payout / staff refund reversal): reverse out, original counts (labels stay "reversed": module pocket).
  - Allocation change (PUT /supplier-settlements/payments/{id}/allocations) refused 409 for a Rejected payment (fix = Edit); settlement panel read-only for it.
  - NOT yet: wallet cash legs (roznamcha_entries of a cash payment / wallet spend) -> Wallet + Expenses pocket 2.4. Also there: roznamcha check_expense -> wallet_payments.sync_check must run payment_rejects.guard_check on the linked wallet_spend payment (tester 368 note).
  - UI: PaymentDetailPage badge + RejectedNote, Cancel hidden for Rejected (Edit stays); PaymentsPage colour word + 2nd Opinion / Rejected filter.
  - Proof: snapshots A / B2 / C 177 reads; diff B2 C = only Checking / control / list / activity (+ known top-party / payables-site order noise); all app ties hold, audit bank_check matches.
  - Tests: tests/test_rejected_payments_iter367.py 10/10 (+ bills / challans 35 = 45). Regression TDS iter307-310 + second opinion 363 pass; canonical_assertions only the 2 known old failures.
- 2.4 Expenses + wallet cash: DONE 2026-12-05 (own tests 17/17 tests/test_rejected_expenses_iter369.py; tester iteration_369 53/53 + UI; extra suite test_rejected_expenses_extra_iter369.py)
  - Owner choices 2026-12-05: (1) a Rejected cash entry's money is back in its wallet ("Paisa wallet mein wapas dikhe"); (2) a Rejected Daily Kharch is fixed in full by Edit (rakam / tareekh / wallet too).
  - 2.4a expenses: RULE_ON += expenses; ~30 expense money reads wrapped (report_pipelines x7, oracle, kpi + drilldown, ceo money, dashboard x2, widgets, reports_simple x4, company_report_v1 x4, insights x2, other_expenses, profit_engine, expense_report_sources, project_activity, category kharch report). kharch_rejects.py: Rejected Daily Kharch never reversed (409), reversed one never Rejected (409), Rejected reverse -> original live again (reversal_id unset, audit reverse_rejected), reversing it again 409.
  - 2.4b wallet cash (rejected_cash.py): wallet line of the Rejected source gets source_rejected=True (stays in wallet book, struck through, badge "Rejected: cash wapas", running balance does not move). LIVE filter in wallet_sources.balance_of + require_available, wallet_ledger (AMOUNT expr), wallet_report_views, cash_day_book. guard(): a Rejected reverse takes back its restored cash -> wallet must hold it (409 otherwise). Edit of a Rejected cash payment / expense: factory_cash.resync_cash unsets the flag (with its availability check).
  - 2.4c: daily_kharch.kharch_edit allows amount/date/wallet when Rejected (spend_wallet checks cash; flagged line excluded) -> rejected_cash.fix_kharch moves the line + unflags. UI DailyKharchForm: `fixing` unlocks fields (note kharch-fix-note). NOTE: button onClick code is hashed by plugins/explicit-access-plugin.cjs -> never change an onClick expression without a controlPolicyManifest entry.
  - 2.4d wallet spend (roznamcha_expenses): RULE_ON += roznamcha_expenses; 12 reads wrapped; wallet_spend_rejects.py hooks in roznamcha check_expense AND payments verify of a wallet_spend payment (both faces): R1/R2/R3 + cash via rejected_cash (LINKS expense_id). UI: Review page hides Reverse for Rejected; ledger hides Reverse on flagged lines.
  - Fixtures WA2606 (kept): EXP00001 (bank 700), EXP00003 (DK 12), REV00007 (reverse of EXP00006), PAY00066 (cash 10), wallet spends b5090545 (200 site wallet), 3743a78b (500 party, PAY00005), 54b8d108 (reverse of c23ad30b). Second checker WK Checker Two 9111102608 made for this.
  - Known: wallet spend has no Edit (correction = new entry) -> add Edit in the Edit phase. Module mirror faces (salary / loan / staff advance) follow their payments face; module pockets later.
- Next pockets (one by one, same proof): challans, payments, expenses / PC, receipts & income, labour register, salary, stock, P2, FD/BG, site transfers, openings.


## 2.5 Stock (2026-12-05) — done, self-tested (tests/test_rejected_stock_iter370.py, 8 passed)
- `stock_rejects.py`: bill / challan final Reject -> its receipt leaves site stock (inventory_stock cache via apply_receipt_change(entry -> no lines);
  receipt row kept, marked checked_status rejected + source_rejected). Bills made from a challan carry no stock (the challan does).
- "Final Reject tab tak ruke" = DATED check `used_at`: from the receipt date on, the site's end-of-day stock (live ledger) must keep the receipt
  quantity; else 409 naming the use (STK no + date). Plus cache check (update_stock 409 -> journal rolls the Reject back).
  (A first strict "any later issue of the item" rule blocked nearly every receipt -> replaced by the dated rule.)
- Correction: Edit of the rejected bill/challan -> apply_receipt_change treats `before` as empty when `removed()`; sync_stock_receipt unsets
  source_rejected and resets checked_status -> material comes back once.
- Own Stock entries (module stock_transactions): guard_entry / follow_entry. Transfer legs (transfer_id / transfer_in/out) -> 409 (use the transfer
  journey). Consumption with live returns -> 409. IN types (adjustment_plus / return_in) dated check. Follow: OUT types come back at their own
  value, IN types leave; WP material use (post_material_use) follows consumption / linked return.
- Readers wrapped (counting / counted): stock ledgers (inventory.py item ledger + multi ledger + history, stock_periods), valuation/movement
  totals, real stock status, source report, material usage, party purchases, stock register sums, material reports, WP movements / sources /
  work programme (+reports), reconciliation, vehicle fuel totals + meter / reference / later-movement checks, consumption returns, corrections
  downstream-use check. Not wrapped (structural / list): transaction lists, recent list, item identity, transfer legs (2.6 Site transfer).
- RULE_ON now includes stock_transactions.
- Backfill (Preview test data): tests/tools/rj_stock_backfill.py --apply took 10 rejected challans + BILL00008 out of stock (none used).
  Cache vs live-ledger mismatches 4 (all pre-existing, also present vs all-rows ledger: 5).
- Fixture right: ST7301 checkers 9111107303/04 got operations.inventory.view (tests/tools/so_grant.py) to check Stock entries.
- UI: InventoryDashboard recent movements show CheckStatusBadge (Rejected / 2nd Opinion).


## 2.6a Dashboard counters (2026-12-05)
- materialized_changes.on_source_change skips a final Rejected document (modules in RULE_ON); materialization.rebuild_day matches counting_for.
  (daily_summary is fail-closed / never certified today, so no visible change; keeps the counters right if it is ever switched on.)

## 2.6b Govt receipts (2026-12-05) — done, self-tested (tests/test_rejected_govt_iter371.py 4/4; snapshots gr_A / gr_B / gr_C twin)
- RULE_ON += govt_receipts; 25 reads wrapped (report_pipelines x5, oracle x2, quality, company profit, WP progress, cash day book, KPI drilldown x2,
  outstanding, CEO agg, dashboard widgets, reports_simple x5, company insights, kpi x2, profit_engine, expense sources, project activity,
  control_dashboards cash_in (found by twin diff)); govt-receipts-summary counts Rejected only when asked by status; receipt positions skip Rejected.
- govt_rejects.py: original with a live follow-up (settlement / reverse) -> 409; settlement already reversed -> 409 (R2);
  a final Rejected settlement / reverse marks its govt_receipt_events row checked_status rejected + source_rejected (events_for, retention
  summary and receipt_reports skip it) -> a rejected receipt reverse makes the receipt live again (R3); a settlement reverse cannot be rejected
  while the receipt reverse stands (409) and nothing may break the receipt timeline (calculate_receipt over-settle -> 409).
- Fixtures ST7301: REC00026 + REC00008 final Rejected; REC00003 / REC00016 refused (409) then approved.
- Twin B vs C: only Checking / approval / exception workload + site-inactive counts differ (expected); A vs B: bank credit -9200 (REC00026),
  debit -9100 (REC00008), received -100, deductions follow.
- UI: Receipts list status word (CheckStatusText), receipt page RejectedNote.


## 2.6c Other income (2026-12-05) — done (tests/test_rejected_other_income_iter372.py 4/4; twin oi_B vs oi_C: only Checking workload differs)
- RULE_ON += other_income; 9 reads wrapped (report_pipelines, oracle, company profit, cash day book, dashboard widgets, reports_simple x2,
  income_reports, insights_drilldowns); bank / audit / site money / profit batch via counting_for. Edit (PUT) already resets Checking.
- UI: Other income list shows status word; page "Total Income" skips Rejected.
- Fixtures ST7301: OI00001 final Rejected (kept); OI00032 Rejected then edited (unchecked again).


## Tester iteration_375 (2026-12-05): backend 6/6 probes, UI ~95%. Fixed after it:
- checking_types.load applies TYPES[kind].filter -> rows the Checking list leaves out (bill/challan stock receipt rows, wallet spend legs,
  cancelled labour rows ...) answer 404 on /open /verify /detail (no hidden 2nd Opinion rows).
- second_opinion_alert counts with the same TYPES filters.
- CheckStatusText words capitalised (Checked / Unchecked); banner opens /checking?view=flagged (CheckingPage reads ?view=flagged);
  other-income-total testid; Receipts page note when the Rejected filter is on (summary of rows that count nowhere).
