# MASTER PLAN — 12 phases (owner order 2026-12-05: "12 phase ka plan bana kr execute kro, sare left work")

Owner gave full authority; asleep; no questions; never stop: if a pocket is blocked, note it here and move to the next pocket.
Rules that never change: small perfect pockets (one module / one behaviour each; editing one never disturbs another), Preview only
(never Live / redeploy), no hard deletes of data, Golden Rules (memory/GOLDEN_RULES.md, ABSOLUTE_RULES.md), proof per pocket:
snapshot / twin or targeted API tests + own pytest file + testing agent for multi-surface pockets, memory updated after each pocket.
Frontend: run `yarn build` (static server). Never change a JSX event-handler expression (onClick/onChange/...) without a
controlPolicyManifest entry: plugins/explicit-access-plugin.cjs hashes the handler code (build fails "Action policy review required").

Status legend: [ ] todo, [~] in progress, [x] done (with proof), [!] blocked (reason).

## Phase 1 — Close Phase 2.4 Expenses / wallet cash  [~]
- [x] 2.4a expenses rule, 2.4b wallet cash back, 2.4c Daily Kharch full fix, 2.4d wallet spend (own tests 43/43 with bills/challans/payments)
- [ ] testing agent for 2.4 (a-d); fix every finding; PHASE2_REJECTED.md + PRD

## Phase 2 — 2.5 Rejected Stock out  [ ]
- Stock of a final-Rejected bill / challan out of every stock balance / valuation / stock report until corrected (Edit -> Checking).
- Owner choice: if that material is already issued / consumed, BLOCK the final Reject (409, clear Hindi) until the stock conflict is fixed.
- Keep first Reject (2nd Opinion) free; audit history.

## Phase 3 — 2.6 Remaining modules Rejected-out (one pocket each, same proof)
- [ ] govt_receipts   - [ ] other_income   - [ ] p2_receipts / p2_deals   - [ ] salary_payments / salary_slips / staff_advances
- [ ] loans (loan_payments_v2 / loan_disbursements_v2)   - [ ] FD / BG (fd_master, fd_cash_movements, bg_master, bg_charges)
- [ ] site_transfers_v2   - [ ] opening_balances   - [ ] TDS deposits (bill_withholding_remittances, salary_tds_deposits)
- [ ] roznamcha_entries own (wallet top-up / transfer: both legs together)   - [ ] stock_transactions / stock_counts   - [ ] labour_register
- Each: RULE_ON += collection, wrap money reads, R1/R2/R3 reverse rules where the module has reverses, cash / bank follow.

## Phase 4 — Owner 2nd Opinion reminder  [ ]
- Daily (scheduled-recurring-tasks skill, .emergent/crons.yml) company-scoped owner alert when entries wait in 2nd Opinion > 2 days.
- Owner choice: ONLY the app's red banner (OwnerAlertBanner); no email.

## Phase 5 — TDS deposit Checking  [ ]
- Separate editable Checking entry for each bill-Individual TDS deposit; future dates allowed.

## Phase 6 — Edit everywhere (owner: "Har ek mein Edit button jodo")  [ ]
- Govt Receipt, Site Transfer, Stock entry, Salary payment, Wallet transfer, Opening, Loan repayment, TDS deposit (+ wallet spend).
- Each: reason, history, Checking reset (unchecked, second-opinion fields cleared), canonical correction contract of that module.

## Phase 7 — P2 recovery + Edit  [ ]
- Rejected P2 cancellation recovery; Edit on BOTH P2 deals and P2 collections.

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
