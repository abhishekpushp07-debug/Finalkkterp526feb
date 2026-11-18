# SitePe — user-prioritized 15-batch report plan

## Latest scope correction — existing screens, NOT new reports
- User explicitly said: **"New mat banana kya tumhe mila mere 9 report jiski baat ki maine"**.
- The175-ID table below is only a broad inventory/backlog grouping. It did NOT by itself identify the user's exact screens. Do not use its "19 compiled reports" count as confirmation of what the user meant.
- **Batch1 must begin with the existing `/ledgers` screen (`LedgersPage.js`, `ledgerAPI.getPartyLedger`)**, not substitute the separate Q02 Quick Report for the user's individual ledger. Existing staff/stock/wallet ledger screens remain native related views.
- Confirmed existing priority areas: Ledgers; Current Status Concurrent/Aggregate comparisons; Current Status individual site cards; Site Transfers; P2; Wallets; Salary; Roznamcha; Inventory/Stock.
- Compiled comparisons are already in `/company-report` (`CompanyReportPage.js`): **Concurrent Supplier Report**, **Concurrent Party (Except Suppliers)**, **Concurrent Site Report (Site-wise)**, **Concurrent Party Report (Site-wise)**. These open existing aggregate/concurrent modals, not new standalone reports. Supplier/material/staff-related totals must be tied to actual existing views; do not claim these four all contain a dedicated material aggregate without checking it. Existing item-wise material totals are in Inventory reports.
- Site cards also live in `/company-report` (individual site cards/site summary), not just generic Q/J report endpoints.
- Other confirmed routes: `/site-transfers`, `/p2`, `/roznamcha/wallets`, `/salary`, `/roznamcha/ledger/:walletId`, `/roznamcha/expenses`, `/inventory`, `/inventory/stock`, `/inventory/ledger`.
- No new report, screen, module, or duplicate view is requested. Read-only existence mapping is not a correctness sign-off. No feature implementation was started for this clarification.

## User direction
- Work on **one report at a time**, inside one batch at a time.
- Preserve the user's first nine priorities: individual ledgers → compiled totals → site cards → site transfer → P2 → wallet → salary → roznamcha → stock. Everything else follows.
- Latest clarification of compiled totals: **all suppliers together, all sites together, all materials together, all staff together**. These are four business groups, not merely company profit summaries or site comparisons. Related existing report variants are included; no new reports are invented.
- This request is planning only. Do not claim Batch1 started or any batch certified by preparing this list. Earlier verified work remains useful evidence, not blanket sign-off.

## Exact inventory assignment
Source: `/app/test_reports/report_175_coverage.json`. All175 existing IDs assigned exactly once; no missing IDs or duplicates. Counts are report entries, not numbers of people/sites or test cases.

| Batch | Priority / focus | Reports | Assigned report IDs |
|---|---|---:|---|
| 1 | Individual party/person ledgers | 4 | Q02, V38, Q12, S03 |
| 2 | Compiled supplier/site/material/staff totals and related summaries | 19 | Q01, Q03, Q06, Q08, Q11, Q13, Q14, V37, V39, V40, V41, V48, E02, N04, N05, I23, L01, L06, F11 |
| 3 | Site cards and supporting site cost/due/profit views | 8 | Q07, Q09, Q10, J25, J26, J27, L02, R03 |
| 4 | Site transfers | 13 | T01, T02, T03, T04, T05, T06, T07, T08, T09, T10, I17, N10, D09 |
| 5 | P2 deals | 6 | P01, P02, P03, P04, P05, D10 |
| 6 | Wallet balances and fund transfers | 2 | Z01, Z02 |
| 7 | Salary/payroll/CTC reports not already assigned to ledgers/totals | 10 | S01, S02, S04, S05, S06, S07, CTC01, CTC02, CTC03, D07 |
| 8 | Roznamcha, site/staff cash spending and checking | 4 | Z03, Z04, Z05, D06 |
| 9 | Stock, purchase/consumption quantities, valuation and rates | 19 | N01, N02, N03, N06, N07, N08, N09, I13, I14, I16, I18, I19, I20, I21, I22, I24, D13, Q04, V46 |
| 10 | Bills/challans/GRN/payment registers and reconciliation | 17 | Q22, Q23, Q24, Q25, Q26, F02, F03, I15, D01, D02, D04, V42, L03, L04, L09, O49, O59 |
| 11 | Government receipts, other income, tax and receivables | 5 | F04, F09, F12, D03, D08 |
| 12 | Bank books/reconciliation, loans, interest, FD/BG | 13 | Q15, F10, D11, D12, G01, G02, G03, G04, G05, G06, R01, R02, L07 |
| 13 | Company expenses, gross/net profit and cash flow | 20 | Q16, Q17, Q18, Q19, Q20, Q21, F01, F05, F06, F07, D05, E01, E03, E04, E05, E06, E07, E08, E09, L05 |
| 14 | Work programme, budget/achievement, project progress/resources | 19 | J28, J29, J30, J31, J32, J33, J34, J35, J36, WPS1, WPS2, WPS3, WPS4, WPS5, WPT1, WPT2, WPM1, WPM2, WPM3 |
| 15 | Remaining audit/checking/approval/data-quality/admin controls | 16 | Q05, V43, V44, V45, V47, O50, O51, O52, O53, O54, O55, O56, O57, O58, O60, L08 |
| | **Total** | **175** | |

Site cards, ledger drawers and native input screens are UI acceptance surfaces linked to these reports; do not invent extra report IDs for them. Bank-account/FD-specific ledgers belong to batch12; batch1 is the individual party/person ledger family.

**Batch2 checkpoint 2026-11-13 (iter197–198):** Current Status popups + Suppliers step verified on FU1750 (Q01, L01, V37, V39, V40, Q14, Q03, V48 + supplier families of V41/L06/F11). Next: Sites (Q06, E02) → Materials (Q08, N04, N05, I23) → Staff (Q11, Q13, remaining V41/L06/F11 families).

**Batch10 DONE 2026-11-17 (iter213–214). Batch11 DONE 2026-11-17 (F04 F09 F12 D03 D08; tie 4395/0, iter215; test journey removed). Batch12 DONE 2026-11-17 (L07 R02 F10 Q15 D11 R01 D12 G01–G06; tie 3903/0 → 2485/0 after cleanup, iter216; Finance section on /reports; test journey removed). Next: Batch13 (user: "Seedha Batch 13 shuru karo").**

**Batch13 DONE 2026-11-18 (iter217–219; owner accounting rule in `profit_rules.py`; Q21 tie 0; retention received in parts; B13 TEST removed).**
**Batch14 DONE 2026-11-18 (iter220 frontend 100%; tests/batch14/check.py 76/76; B14 TEST removed via tests/batch14/cleanup.py). Next: Batch15.**

## Batch1 sequence
**Checkpoint 2026-11-12 (iterations195–196):** `/ledgers` screen verified for all 5 party types (supplier, labour contractor, subcontractor, staff, lender) with native journeys, reports, bank and access checks. **Still open to close Batch1:** the 4 assigned report IDs need their own evidence using the SAME existing fixtures (no new data): Q02 Supplier Transactions, V38 Party Ledger, Q12 Party Transactions, S03 Staff Salary Ledger. Then Batch2.
**Latest execution checkpoint 2026-10-28, iteration194:** existing `/ledgers` supplier financial regression plus labour_contractor/subcontractor native/UI journeys verified within recorded fixture scope:71 unique pytest cases,291 UI observations, actual source entry and fresh exports. See `test_reports/batch1/trade_ui194/final_matrix.json` and PRD latest section. This is NOT wholeBatch1, Q02/V38 or175 certification. Attachments remain INACTIVE/unconfigured. **Next: staff, lender, remaining applicable individual-party modes**, then the user's compiled-total priority. All financial fixtures190–193 are CLOSED; do not replay successful writes. The original planning-only notes above are historical.

1. **Existing `/ledgers` → one supplier's individual ledger first.** Dated opening, invoice, payment, allocations, retention/tax, partial settlement, reversal/return and closing, as applicable. Q02 is a separate related Quick Report, not a substitute for this screen.
2. **V38 Party Ledger** — applicable labour/subcontractor/lender/other-party cases; source-specific balance definitions, not one guessed formula for every party type.
3. **Q12 Party Transactions** — dated source history, correct classification, row/total agreement and permissions.
4. **S03 Staff Salary Ledger** — earnings, payable, paid cash, advances/recoveries, reversals and site allocation kept distinct.

## Execution / completion rules
- Keep exactly one active report. Resolve its source dependencies and real defects before moving to the next report; do not quietly defer a blocker while claiming it complete.
- Use native, traceable entries and an independent expected calculation. Reuse valid journaled fixtures and earlier verified helper tests; never change expected numbers merely to match returned output.
- Check that report's applicable date boundaries/openings/partial and full settlements/returns/reversals, company/site/role scope, actual exported values, source links and UI rendering. Nonfinancial reports get appropriate count/list checks; mark inapplicable monetary scenarios explicitly with reasons.
- Zero new-company state is valid, not missing history. Every entered opening has its own effective date. Do not manufacture historical transactions, balancing plugs or missing native modules.
- Test one report plus directly affected regressions when shared logic changes. Do not run a fresh blanket175 smoke campaign after every small fix or repeatedly post the same financial sources.
- Per-report record: source IDs, input steps, expected vs actual, cases passed, applicable checks remaining, evidence paths. Only verified scope is signed off; no universal bug-free claim.
- Similar views share fixtures/logic but remain separately assigned. Later batch cross-checks do not double-count a report or erase earlier evidence.
- Batch summary reports actual completed report IDs and blockers, not number of passing Python tests as number of completed reports.

## Known dependency warning
Other-income physical deletion/history is a known unresolved issue, assigned with D08 in batch11. If it affects an earlier current ledger/report, fix that dependency then rather than certifying an incorrect earlier report. Other previously documented risks remain in PRD; this plan changes execution priority, not historical verification claims.

Planning validation:15 batches,175 assigned IDs,175 unique IDs, exact match with existing inventory. No application code/data changes or report tests executed for this planning request.
## User direction 2026-11-12 — follow batches only, no random features
- User: "You already made the plan in batches. Why are you not suggesting a batch? Why are you suggesting random features? Keep them in memory. Add them in the last batch." ERP must be professional, no clutter.
- Next-step suggestions must ONLY be the next batch/report from this plan. Do not suggest new features.
- Wrong/clutter features list: `/app/plan/wrong_features_list.md` (nothing removed without user approval).

## Future — after Batch15 (user parked these; do not suggest earlier)
1. ~~Government and bank party-type ledgers on `/ledgers`~~ — **DONE 2026-11-15** (user pulled it forward; supplier-like rule; `tests/govtbank/govt_bank_tie.py` 5175/0).
2. Attachment uploads (bill photos/proofs) with secure upload + download (storage currently inactive).
3. Site card totals traced to source entries (note: site cards are also Batch3 acceptance surface — verify numbers there; this future item is only the extra traced-source view).
4. One-click monthly lender interest statement per loan (new feature).
