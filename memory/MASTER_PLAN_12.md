# MASTER PLAN — 12 phases (owner order 2026-12-05: "12 phase ka plan bana kr execute kro, sare left work")

Owner gave full authority; asleep; no questions; never stop: if a pocket is blocked, note it here and move to the next pocket.
Rules that never change: small perfect pockets (one module / one behaviour each; editing one never disturbs another), Preview only
(never Live / redeploy), no hard deletes of data, Golden Rules (memory/GOLDEN_RULES.md, ABSOLUTE_RULES.md), proof per pocket:
snapshot / twin or targeted API tests + own pytest file + testing agent for multi-surface pockets, memory updated after each pocket.
Frontend: run `yarn build` (static server). Never change a JSX event-handler expression (onClick/onChange/...) without a
controlPolicyManifest entry: plugins/explicit-access-plugin.cjs hashes the handler code (build fails "Action policy review required").

Status legend: [ ] todo, [~] in progress, [x] done (with proof), [!] blocked (reason).

## Phase 1 — Close Phase 2.4 Expenses / wallet cash  [x] 2026-12-05
- [x] 2.4a expenses rule, 2.4b wallet cash back, 2.4c Daily Kharch full fix, 2.4d wallet spend (own tests 43/43 with bills/challans/payments)
- [x] tester iteration_369: backend 53/53, UI ok; fixed: Review footer total skips Rejected, badge words Checked/Unchecked, default report 'today' = IST (supplier_report_sources.period_bounds), fix_kharch refuses 409 before any write when the wallet line is missing

## Phase 2 — 2.5 Rejected Stock out  [x] 2026-12-05 (tests/test_rejected_stock_iter370.py 8/8; details PHASE2_REJECTED.md)
- Stock of a final-Rejected bill / challan out of every stock balance / valuation / stock report until corrected (Edit -> Checking).
- Owner choice: if that material is already issued / consumed, BLOCK the final Reject (409, clear Hindi) until the stock conflict is fixed.
- Keep first Reject (2nd Opinion) free; audit history.

## ORDER NOTE (2026-12-05): owner's explicit asks first -> after govt + other income, do Phase 4, 5, 6, 7, then return to the
## rest of Phase 3 (salary family, loans, FD/BG, site transfers, openings, TDS deposits, wallet entries, stock counts), then 8-12.

## Phase 3 — 2.6 Remaining modules Rejected-out (one pocket each, same proof)
- [x] govt_receipts (2026-12-05)   - [x] other_income (2026-12-05)   - [x] p2_receipts / p2_deals / p2_expenses (2026-12-06, Phase 7)   - [x] salary_payments (2026-12-06)   - [x] salary_slips (2026-12-06)   - [x] staff_advances + settlements (2026-12-06)
- [x] loans (loan_payments_v2 / loan_disbursements_v2) (2026-12-06; iter391 5/5, tester iter392 11/11, loan regressions 21/21, twin parity clean)   - [x] FD / BG (fd_master, fd_cash_movements, bg_master, bg_charges) (2026-12-05; iter393 9/9, tester iter393 17/17 + 1 skip covered in-process, FD/BG regressions + p1 journey pass, twin parity clean on 211 reads)
- [x] site_transfers_v2 (2026-12-05; iter394 9/9, tester iter395 12/12 + UI 100%, iter383 + kharcha 22/22, twin parity clean on 224 reads)   - [x] opening_balances (2026-12-05; iter396 7/7, tester 15/15 + UI 100%, reruns 7/7 + 7/7 + 8/8, twin parity clean on 224 reads)   - [x] TDS deposits (2026-12-05; salary_tds_deposits Rejected rule + Edit recovery; iter397 7/7, tester iter398 10/10 + 2/2 + UI 100%, regressions 34/34 + 4/4, twin clean on 225 reads)
- [x] roznamcha_entries own (wallet top-up / transfer: both legs together) (2026-12-05; iter399 6/6, tester iter400 9/9 + UI 100%, wallet regressions 81 + 6 skip, twin clean 228 reads)   - [x] stock_transactions (done in 2.5)   - [x] stock_counts (2026-12-05; iter401 10/10, tester iter402 11/11 + UI 100%, combined 21/21, stock regressions 11 + 1 skip, twin clean 233 reads)   - [x] labour_register (2026-12-05; iter403 6/6, tester iter404 8/8 + UI 100%, labour regressions 69 + 1 skip, twin clean 235 reads; frozen Old Deals usage untouched)
- [x] loan_rate_events (2026-12-05; gap found in the Phase 3 close-out sweep of Checking types vs RULE_ON; iter405 3/3, loans iter391 5/5, loan/cash regressions 21/21)
- Phase 3 close-out: Checking types not in RULE_ON are only fd_bg_deleted / uploaded_files (no money), pc_entries (own counted() rule since 2.4) and
  roznamcha_entries (source_rejected flag rule, wallet pocket). PHASE 3 DONE.
- Each: RULE_ON += collection, wrap money reads, R1/R2/R3 reverse rules where the module has reverses, cash / bank follow.

## Phase 4 — Owner 2nd Opinion reminder  [x] 2026-12-05
- Built LIVE (like the backup strip), no cron: second_opinion_alert.py counts flagged entries (flagged_at, or updated_at for older flags)
  older than 2 days over all Checking collections, kept 5 min per company; /api/owner-alerts/summary -> "second_opinion";
  OwnerAlertBanner strip testId second-opinion-red-alert ("Checking kholiye"), dismiss hides it for that day only.
  Decision: a daily cron would add a moving part for the same red strip; the live read shows it every day it is true. tests iter373 2/2.
- Daily (scheduled-recurring-tasks skill, .emergent/crons.yml) company-scoped owner alert when entries wait in 2nd Opinion > 2 days.
- Owner choice: ONLY the app's red banner (OwnerAlertBanner); no email.

## Phase 5 — TDS deposit Checking  [x] 2026-12-05 (tests/test_tds_deposit_checking_iter374.py 4/4)
- checking_types TYPES += bill_withholding_remittances ("Individual TDS deposit", view workflow.checking.view = whoever checks bills).
- record_remittance no longer resets the checked bill; audit rows on the deposit + on the bill history.
- PUT /api/supplier-settlements/bills/{bill_id}/withholding-remittances/{id} (payment_edit / operations.supplier_settlements.edit,
  route policy added): date (future allowed) / amount (<= still-to-deposit + its own) / bank / reference (unique per bank) / reason;
  back to Checking, second-opinion fields cleared, revision +1, audit before/after.
- Rejected-out: RULE_ON += bill_withholding_remittances; event_totals counting_for, tds_register, expense + supplier sources, CA book x2.
- UI BillLiabilityPanel: deposit rows show status word + Edit (manifest key ...Button:cb4be253a348, permission supplier_settlements.edit).
- Separate editable Checking entry for each bill-Individual TDS deposit; future dates allowed.

## Phase 6 — Edit everywhere (owner: "Har ek mein Edit button jodo")  [x] 2026-12-06
- Govt Receipt, Site Transfer, Stock entry, Salary payment, Wallet transfer, Opening, Loan repayment, TDS deposit (+ wallet spend).
- Each: reason, history, Checking reset (unchecked, second-opinion fields cleared), canonical correction contract of that module.
- Helpers: govt receipt (PUT /govt-receipts/{id}, original only; settlement/reversal 409), wallet_transfer_edit.py (both legs),
  salary_tds_deposits edit (PUT /salary-tds/deposits/{id}), loan_payment_edit.py, opening_edit.py, salary_payout_edit.py,
  stock_entry_edit.py (own entries only; GET carries edit_blocked -> page shows a locked note), transfer_edit.py, wallet_spend_edit.py.
- Own tests iter376-384 all pass. Tester iteration_385: all 9 Edit screens save from the UI, checker 403 on all, maker cannot check own edit.
  Fixed after it: Edit uses the Edit right (receipt_edit / challan_edit legacy, finance.receipt.edit / operations.inventory.edit keys),
  wallet spend Edit checks the spend's own site, stock Edit page locked for bill/challan/opening/transfer rows, phone title fix.
  iter375 leftover fixed: Checking open/verify 404 for unlisted stock rows + guard_entry refuses Flag too.
- Decision: Salary TDS deposit keeps "no future date" (its own rule since 2026-11-29; the owner's future-date allowance was for the
  bill Individual TDS deposit only). Site transfer Edit keeps legacy site_transfer_create (no legacy edit code; modern key is .edit).

## Phase 7 — P2 recovery + Edit  [x] 2026-12-06 (tests iter386 8/8 + tester iter386b 9/9 + iter299 10/10; tester iteration_386)
- Rejected P2 cancellation recovery; Edit on BOTH P2 deals and P2 collections. Details PHASE2_REJECTED.md "2.6d P2".
- Backfill of old Preview P2 data applied (tests/tools/p2rj_backfill.py, idempotent: skips legacy_rule_fix rows). Twin D vs E: only
  Checking / list workload + the Rejected deal's own 200 collection (expected: collection = money received) differ.

## Phase 8 — Rejected-out consistency sweep  [x] 2026-12-05
- Owner app, client portal (14 reports), CA / Tally exports, Universal Report, KPI drilldowns: a final Rejected entry counts nowhere.
- Checking / control workload views keep listing Rejected (correction work).
- Proof (tests/tools/rj_snap.py, every Rejected row of the company held out at once = 28 collections, all put back exactly):
  ST7301 G1 vs G2 (235 reads: 4 website catalogs, money books, CA Excel / Tally zip / audit export, ledgers, settlements, salary ledgers,
  owner app + ties, Universal Report): only money difference = 300 "P2 excess to refund" (2 Rejected P2 deals whose 200 + 100 bank
  collections stay = owner ledger rule 2.6d; the twin hides the deal but not its collections). Rest: Checking workload, list visibility,
  CA Excel Prepared time / Reference, cash-book purpose text, float tails. WA2606 H1 vs H2 (232 reads, wallet / Daily Kharch / PC):
  no money difference (PC total 4700.75 both); only workload counts, list paging, labels.
  NEW reads (RJ_ONLY=portal mode): all 27 KPI drilldown types + the 14 client-portal reports read the portal way (owner-app pipeline, own
  site = S1 Site, 186 Rejected rows; ledger + dues party of a Rejected payment): P1 vs P2 twin 42 reads, 0 differences.

## Phase 9 — Test hygiene  [x] 2026-12-05
- Known old failures: test_canonical_assertions (interest_entries in ceo.py; REPORTS_AGG_MODE 'off'); legacy suites with old credentials.
- Fix only what is a real defect; document the rest.
- Done: test_canonical_assertions 14/14 (ceo.py obsolete interest_entries name; flag test accepts report-mode values off|shadow|on);
  test_wallet_kharch_maker_checker 14/14 (fixtures use auth_session_helper.login_session, PIN aware); iter367 never-switched example =
  uploaded_files; test_salary_options_iter321 15/15 ("old staff" = made before the HRA option, 2026-11-29T11:00; later TEST D1 slip
  staff tick HRA on purpose); test_iteration152 skips with the reason (story company XX0000 removed in the owner-approved 2026-11-14
  cleanup); test_salary_v2_p1 skips (golden company 0001 gone; run it with REACT_APP_BACKEND_URL set, else the URL is empty).
- Old "source stock final Reject 404 instead of 409": iter375 6/6 now (test_source_receipt_row_final_reject_409 passes); iter370 8/8.
- Old "stock cache vs ledger" note: /root/sal/stock_cache_probe.py (inventory_stock quantity vs counting stock_transactions items,
  IN - OUT) = 0 mismatches in ST7301 / WA2606 / FU1750 / JO2026 / NI0901.

## Phase 10 — Speed pass  [x] 2026-12-05
- Heaviest reports / ledgers (page_size 10000 ledger took 267 s in a test run): measure, index or cap without changing results.
- Measured (HTTP, ST7301 = 659 parties): ledger page_size 10000 now 180 ms; concurrent-parties 2.3 s and party-individual-aggregate
  3.0 s (376 staff + lender ledgers x2, already 8 at a time; canonical engine, left as is); owner-app /check 10 s (opens every report,
  diagnostic); all other money books < 0.8 s. Mongo profiler over a full 277-read snapshot: only 2.4 s of queries above 30 ms.
- Fixed the one real scale risk: bank_ledger.exclude_mirrored ($expr $or join read every company payment per row: 43,105 docs for 149
  salary payments) -> two indexed equality joins + 3 partial indexes payments_mirror_{source_salary_payment_id, source_expense_id,
  source_loan_payment_id} (transaction_indexes.py): 149 docs. bank-book 354 -> 219 ms, audit-book 279 -> 186, CA Excel 533 -> 386.
  Same rows: tests/test_bank_mirror_join_iter406.py 5/5 (old vs new join in every company); full snapshot SP1 vs SP2 (536 reads, ST7301 +
  WA2606): no money difference (only tie order, CA Excel time, backup age). CA / audit / bank regressions 53 + 1 (a42 review list
  updated for the earlier company:detailed-v7 key bump).

## Phase 11 — January 2027 readiness  [x] 2026-12-05
- Real company start 1 Jan 2027: readiness checklist, data-start guard, monthly pack email scheduling verification (preview).
- Decision: no data-start guard. Live gets a NEW company in January (LIVE_CLIENT_SETUP.md); Preview data never goes to Live, so there is
  nothing old to fence, and a guard would touch the frozen Bills / Payments entry.
- Schedules checked (cron_runs): backup, lender statements, employee report, photo night, client portal check, client pack, client
  book, morning mail, haazri all ran and succeeded in Preview. Found: the monthly Universal Report waits 1 hour IN MEMORY after 2:30;
  every server restart in that hour killed it (Dec 1-5 claims stuck "running"); one night backup was also cut (12-02).
  Fix (routers/cron_jobs.py, no new cron slot): the 7 AM morning-mail call also starts "backup-catchup" (backup_service.run_daily:
  a company already backed up today = already_done) and the monthly book (universal_book.monthly: month made once, mailed once).
  tests/test_morning_catchup_iter407.py 3/3 (wrong secret 401, nothing repeated, same webhook twice = one run).
- Fresh company: signed up DA2698 "Day One Rehearsal" (fictional, test_credentials.md). Empty company: all 259 snapshot reads open
  (only the 8 old harness 4xx), owner-app ties ok. Day-1 journey tests/test_day1_fresh_company_iter408.py 5/5: masters -> challan ->
  bill -> bank payment; ledger 2500 due, outstanding, stock 10 / 4000, Checking queue, dashboard, owner-app check.
  Found + fixed: Bank Book lines missed a bank-form opening dated inside the period (closing tile had it, running balance did not):
  bank_book_report adds that dated opening as its "Opening balance" line (undated openings stay in the opening, as before).
  Regressions: CA book / finance reports / FD-BG cross 36 passed 9 skip; lo2600 suite skips (XX0000 / LO2600 removed 2026-11-14).
- Independent tester /app/test_reports/iteration_405.json: backend 100% (iter406 5/5, iter407 3/3, iter408 5/5, iter405 loan rates 3/3,
  iter391 5/5, regressions 47 + 9 skip, its own 11/11: tests/test_t1_iter409_bank_mirror_catchup.py, test_t1_iter409_bank_opening_line.py);
  UI 100% (DA2698 dashboard / ledger / Bank Book / Checking; ST7301 Bank Book 18 banks 1506 lines, CA Master Book).
  Its finding fixed: dashboard "N entries pending verification" counted converted challans (their check rides on the bill; Checking
  skips them): routers/dashboard.py live stats + routers/kpi.py unchecked leave status converted out -> DA2698 dashboard 8 = Checking 8
  (iter408 asserts it). Its polish note done: Bank Book / Loan interest / Site cost source reports default From = FY start
  (utils/istDate.fyStartIST, was 1 Jan). Left as is (decided): bank form has no Dr/Cr choice (a minus amount already gives an OD
  opening); the 1506-line table draws at once (fast enough; Excel / PDF carry the lines, CSV is the bank summary by design).
- Old invariant tests (frr_campaign I2) count 92 "negative bills": all belong to a synthetic parity-* company id, no real company;
  negative payments are reversal minus lines (owner design). Old no-PIN suites (frr_campaign, iter199, auth_no_password) = 401 / 422.
PHASE 11 DONE (2026-12-05).

## Phase 12 — Deep API Audit (last, owner order)  [x] 2026-12-05
- Every /api route: permission policy, company / site isolation, client-portal privacy, ObjectId-safe responses, error texts.
- 12.1 Registry: 1023 live routes = 1023 baseline (access_control/route_policies.json), 0 unreviewed, 0 stale. Kinds: business 864,
  self 91, public 36, platform 32. All 32 platform routes carry require_ceo. 36 public reviewed one by one: cron (bearer), CA portal
  (hashed link + 6-digit code, lock after tries, Emergency Lock), client portal (key / one-time open link / session), morning-mail
  confirm/stop (token), owner-app phone link/open/unlink (paced, unknown device = no-op), health/readyz/livez (no host, no secrets),
  login / signup / pin/create (rate limit). Seed + CI runners need ENABLE_TEST_TOOLS=1 (not set) -> 403. Factory reset retired (CEO, 410).
- 12.2 No sign-in: tests/tools/p12_noauth_probe.py, 987 non-public routes x (no token, bad token) = 1974 calls, all 401/403 (guard runs
  before body parsing, so no handler work). Re-run after the fixes: same.
- 12.3 Company isolation: tests/tools/p12_cross_company_probe.py, DA2698 Owner calls all 599 GET routes with ST7301 ids in path and
  filters (x2) -> 0 leaks of 453 ST7301 names / numbers / company id, 0 5xx (positive control: ST7301 Owner sees them). Writes:
  tests/tools/p12_write_probe.py, throwaway company PR1212 (Probe Audit Co, fictional) sends 215 id-carrying write routes with DA2698
  ids + schema-built bodies -> DA2698 byte-for-byte unchanged; the 5 "200" were own-company jobs (fmt / month) or empty WP checks.
  Static: tests/tools/p12_static_company_filters.py (432 dict filters without company_id: id lookups after a company-checked read).
- 12.4 Site isolation (site-limited person): tests/tools/p12_site_scope_probe.py (entry numbers) + tests/tools/p12_site_twin.py
  (answers with every OTHER site's entries taken away for the read and put back; FU1750 / JO2026 / NI0901 / PR1212). FIXED:
  dashboard recent-activity; outstanding payables / receivables / receivable-entries (site_scope); company-insights insights_v1 = 403
  (same rule as Company detailed analysis; website never calls it); Real Stock Status (FROZEN F1: input narrowed before the handler,
  access_control/site_narrow.py, handler untouched); expense-category options; site-transfer KPIs 1-8 (only transfers touching his
  sites; stock of his source sites only); source Bank Book R02 = site view for him (same as /api/reports/bank-book); work-programme
  cascade-check / run-alerts (assert_site_access); PUT /api/sites/{other} (403); cost centers list / create / update; receivable entry
  create / update. After: all twins clean except DECIDED-OK: 403 vs 404 on other-site entry status (no content), supplier last-rate
  helper (company-wide price memory for entry forms), Factory Cash Wallet meta (company cash), party masters (company-level list).
  Same-company write probe (PR1212 site-A person with all 246 grantable keys): 57 id routes + 39 create routes with site B -> site B
  unchanged, 0 creations. Test: tests/test_p12_site_scope_iter410.py 8/8.
- 12.5 Owner sweep ST7301 (tests/tools/p12_owner_sweep.py): 599 GET, 0 5xx, 0 raw _id / ObjectId; slow > 8 s under load: backups excel
  / file, lender statement month, rule-change excel, site-trace (26 s), owner-app check (11 s).
- 12.6 Independent check /app/test_reports/iteration_406.json: backend 16/16 (iter410 8 + new test_t1_iter411_p12_exact_values 8),
  frontend site-A viewer + owner pages 100%. Its follow-ups done: a site-limited person cannot create / edit a company-level (no site)
  receivable entry ("Pick one of your sites"); update uses matched_count (same values no longer 404). UI words only for site-limited
  people: dashboard "Overview · Your sites", Company Insights card hidden (API is 403 for him), source bank book title
  "Bank book · your sites". Owner screens unchanged (checked by screenshot).
- Old suites red for old reasons (not from Phase 12): XX0000 / GC0001 companies removed 2026-11-14 (iteration133 / 172 source reports),
  pre-PIN login codes "0001" / "3345" (company_insights, site_transfer_kpi_iteration30), iter182 WP tests call handlers with the old
  signature / old "tiles" contract / old month format.
- Noted, not changed (owner's existing design): a person with no PIN yet can make it from company code + phone (first sign-in rule);
  /api/users lists all users to a site-limited person (F2, owner-app uses access-control); async export job keeps str(error);
  Hinglish texts in portal / tracking refusals are existing choices. Regression after fixes: 110 passed 4 skip (site inactive,
  phase2 steps, client portal guard / p3, owner app p2 / p3, canonical, cache identity, day1, iter410); earlier batch 106 passed.
