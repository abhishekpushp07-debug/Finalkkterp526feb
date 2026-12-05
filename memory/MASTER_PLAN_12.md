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
- [x] roznamcha_entries own (wallet top-up / transfer: both legs together) (2026-12-05; iter399 6/6, tester iter400 9/9 + UI 100%, wallet regressions 81 + 6 skip, twin clean 228 reads)   - [x] stock_transactions (done in 2.5)   - [x] stock_counts (2026-12-05; iter401 10/10, tester iter402 11/11 + UI 100%, combined 21/21, stock regressions 11 + 1 skip, twin clean 233 reads)   - [ ] labour_register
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

## Phase 8 — Rejected-out consistency sweep  [ ]
- Owner app, client portal (14 reports), CA / Tally exports, Universal Report, KPI drilldowns: a final Rejected entry counts nowhere.
- Checking / control workload views keep listing Rejected (correction work).

## Phase 9 — Test hygiene  [ ]
- Known old failures: test_canonical_assertions (interest_entries in ceo.py; REPORTS_AGG_MODE 'off'); legacy suites with old credentials.
- Fix only what is a real defect; document the rest.

## Phase 10 — Speed pass  [ ]
- Heaviest reports / ledgers (page_size 10000 ledger took 267 s in a test run): measure, index or cap without changing results.

## Phase 11 — January 2027 readiness  [ ]
- Real company start 1 Jan 2027: readiness checklist, data-start guard, monthly pack email scheduling verification (preview).

## Phase 12 — Deep API Audit (last, owner order)  [ ]
- Every /api route: permission policy, company / site isolation, client-portal privacy, ObjectId-safe responses, error texts.
