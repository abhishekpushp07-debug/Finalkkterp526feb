# SitePe — Phase 1 Calculation Planning Completion

**Date:** 2026-10-27. **Status:** calculation documents completed and checked offline. **Not a live report, application or historical-source certificate.**

## Approved scope delivered

The [approved plan](plan.md) authorises calculation-level planning only. All examples are explanatory business equations. No application code, API behaviour, financial transaction, source record, permission, configuration, cleanup or integration was changed by this phase.

| Governing document | Completed content |
|---|---|
| [Event-Level Decision Book](deep_logic_contracts.md) | Source ownership, dated movement/position equations, retention/tax/advance/payroll/loan/FD/BG/material/fuel/equipment/P2/WP/Budget examples, zero-effects, company cash-to-contribution bridge |
| [175 Report Calculation Sheets](deep_report_sheets.md) | 175 unique named contracts and a one-to-one175-row date/population/recommendation index; quantities, clocks, boundaries and proposed changes independently identified |
| [Resolved Custom Formula Decisions](deep_custom_decisions.md) | 41 Insights recommendations, earned/cash salary separation, Field Gross vs Source Gross, S10A opening/settlement bridges, Company Analysis and Budget dependencies |
| [Cash/UPI Collection Contract](collection_logic.md) | Exact account/custody balances, January/February carryforward, retry/count/paise requirements, correction vs transfer vs refund, deterministic cancellation precedence |
| [Custom Field Register](custom_report_logic.md) | 180 distinct field/view decision IDs; stable dynamic-child identities and B1–B12 reference key; no inheritance of another report's meaning-change approval |

## Exact inventory

| Existing report family | Count |
|---|---:|
| Quick | 26 |
| Comprehensive: finance11 + inventory12 + project/site12 + parties12 + operations12 | 59 |
| Detailed | 13 |
| Expense | 9 |
| Inventory specialists | 10 |
| P2 | 5 |
| FD/BG | 6 |
| Roznamcha | 5 |
| Transfers | 10 |
| Work Programme | 10 |
| Salary | 7 |
| CTC | 3 |
| Legacy | 9 |
| Source reports | 3 |
| **Total existing entrypoints** | **175** |

Custom field/view inventory is separate: CS16 + IN41 + CR45 + CA41 + BU13 + EM24 =180. These are not180 additional report entrypoints. Dynamic cards may have multiple concrete party-type/source instances without changing their parent formula.

## Gaps completed during document review

1. The earlier draft claimed175 but contained174 sheets. Missing **F07 Profitability Analysis** was confirmed from the existing static catalogue declaration and its calculation sheet added. No new application report was built; retired F08 was not revived.
2. Every report now has its own exact date/population entry, including dual activity/as-of views and independently named meaning-change recommendations. Current operational state is not substituted for a historical closing position.
3. Added explicit source eligibility before allocation, remittable payroll-deduction example, early loan payment/reversal balances, zero-effect checklist, classification boundary examples and complete company illustration assumptions.
4. Added the full site/Office/company bridge and exact CA17/CA18 vs Current Status cost differences, so interest/FD loss are not silently appended or deducted twice.
5. Added complete Cash/BankA/BankB January/February statements and four distinct correction stories. Independent review identified one cancellation ambiguity; section16 now specifies unchanged balances for unsupported requests, refund liability only after a supported entitlement reduction, and cash change only on an actual refund source.

## Offline validation

- Independent documentation-only report: [iteration161](../test_reports/iteration_161.json). Reviewed report counts, custom IDs, illustrative arithmetic, cross-document source meanings and relative links. No application tests or live data access.
- Final text checks:175 unique calculation IDs exactly matched by175 index rows;180 unique custom IDs;41 resolved Insights recommendations. The amended cancellation matrix conserves signed entitlement/collection/refund balances and net cash over its illustrated full refund journey.
- Independent numeric checks covered supplier, government-receipt variants, salary/advance, loan accrual/prepaid, FD gross release/loss, stock/fuel/transit, WP forecast/variance, Budget override, whole-company738/632/572/563 and gross532/519 bridges, and Cash/UPI period/paise examples.
- The minor ambiguity in the independent report is preserved as historical review evidence and resolved in the final documents; it is not an outstanding application bug diagnosis.
- No mocked integration results: only illustrative equations. No backend/frontend/API/DB/auth checks, source corrections, source certification, capacity test or storage activation occurred.

## What is and is not approved next

**Phase 1 complete:** the revised documents are the governing planning specification. Numerical examples do not establish that existing reports already return those values.

**Phase 2 requires its separate scope:** select each report/field by stable ID and review its approved basis against sources. Distinguish legitimate basis differences, missing detail, wrong interpretation/date/scope and unsupported evidence. No source mutation is implied.

**Phase 3 requires individually accepted corrections:** implement only that report's accepted changes or narrowly accepted Cash/UPI behaviour. A custom meaning change retains explicit basis/version treatment. A report discrepancy never authorises invented entries, data deletion, a new tax convention or blanket formula replacement.

Optional next review candidate: F10 Bank Reconciliation together with P03 Receipts Register can expose gross-flow/account/channel mistakes even when net bank closing agrees; each keeps its own approval decision. No such review was started here.