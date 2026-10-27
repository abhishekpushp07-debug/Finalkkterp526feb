# SitePe — First Connected Implementation Batch

**Date:** 2026-10-27. **Status:** implemented, built and verified in preview. This is not completion of every175report or original-evidence certification.

## Authority and boundaries

User authorised implementation after the calculation-only delivery and selected **earned cost + labelled cash comparison**. Original custom formulas govern. No report-balancing entries, old financial source edits/deletions, reassignment of historical payroll, new payment gateway, credentials or permission grants were introduced. One clearly labelled preview journey was created for end-to-end verification; it records test money, not external transfers.

## Delivered scope

| Contract | Implementation |
|---|---|
| Cash/UPI collection | Cash selects actual existing wallet custody; Bank/UPI selects actual active company bank. Final mode clears incompatible fields. Saved receipt retains channel, account/custody and reference separately. Cash creates one linked wallet credit, never an expense. Company command journal/idempotency retained. |
| P01 Deal Summary | Origin-date cohort; actual receipts and derived status through selected cutoff, rather than today's mutable aggregate. |
| P02 Outstanding | All origins through cutoff; period opening/new entitlement/adjustments/actual collections/closing bridge. Older deals are not dropped by a new month. |
| P03 Receipts Register | Actual receipt-date activity; cash/bank/UPI totals and counts; bank/cash custody distinct from reference. Missing old custody is unresolved. |
| P04 Commission Cost | Dated Office commission originals and contras, period/cutoff-year totals, explicit pricing-rate basis. No commission cash gross-up. |
| P05 Party Statement | Interleaved dated deal/receipt events with opening and running position; party identity uses ID, not name. Unsupported cancellation dates are not certified. |
| P2 dashboard/supplier summary | Same source-derived cutoff logic and parent-site visibility; origin-cohort basis explicitly stated. |
| F10 Bank Reconciliation | Native source bank book, real prior-period opening, receipts/debits/source counts, including linked P2/FD/loan movements once. R02bank-book reused, not rewritten. |
| Current Status salary/component amendment | EarnedV2 salary, original source allocations, labelled legacy-cash fallback and actual-paid comparison. Dated P2commission; source govt classification and actual FDinterest. Protected transfer signs/non-bill TotalCost/Office treatment remain. |
| Current Status drilldown/export | Same cost/income source components and scope; real source IDs and paise; CSV allselectedrows, print recognisedincome/totalexpense/transfer explanation and cash-salary comparison. |

Actual endpoints remain the existing routes:
- `/api/p2-reports/deal-summary`, `/pending`, `/receipts`, `/commission-cost`, `/party-statement`.
- `/api/reports/financial/bank-reconciliation` and `/api/source-reports/bank-book`.
- `/api/dashboard/company-report/current_status_v1`, using `from_date`, `to_date`, `site_id`.
- `/api/simple-reports/company/partb-drilldown`, using `date_from`, `date_to`, `site_id`, `field`.
- New read-only custody choices: `/api/p2/collection-options`, under existing P2view access.

## Saved test proof

### P2 manual-bookkeeping journey

Manifest: `test_reports/phase162_source_manifest.json`.

| Position | Bank A | Bank B | Cash wallet | Pending |
|---|---:|---:|---:|---:|
| Opening / new net5,000 entitlement | 1,000 | 2,000 | 100 | 5,000 |
| January31 cash2,000 receipt | 1,000 | 2,000 | 2,100 | 3,000 |
| February1 UPI3,000 receipt | 1,000 | 5,000 | 2,100 | 0 |

UI-created receipts reopen with their persisted channels and sources. There are exactly2receipt identities and1linked cash credit. Replaying the same successful request does not change counts or balances. Commission is15,000; no fake20,000 bank inflow/15,000 bank outflow. February opening pending is3,000. Supporting commercial proof remains pending.

### Retained payroll proof

Manifest: `test_reports/phaud151_payroll_manifest.json`; actual existing example dates January/February2028. Site names are **PHAUD151 Site A** and **PHAUD151 Site B**.

| Period | Earned | Paid | Earned-minus-paid basis difference |
|---|---:|---:|---:|
| January | 100.01 | 40.00 | 60.01 |
| February | 0.00 | 60.01 | −60.01 |

Original earned shares A50.00/B50.01 remain unchanged. The basis difference is not generically called salary due: deductions/recoveries can make those concepts differ. Backend and actual browser-selected site/date outputs agree. CSV contains bothselectedsites plus total, exactpaise/date/basis; print uses recognisedincome and full expense, not a mismatched gross/cash/non-bill subtotal.

## Verification evidence

- `test_reports/pytest/iteration163_final_backend.xml`: **33passed,2intentional skips**.
- Skips: no existing inactive-bank fixture for that live negative branch; old disposableITER108conversion diagnostic intentionally removed by earliercleanup160. Neither is falsely marked verified.
- Backend modules covered new P2source journey/replay/rejections/reports, CurrentStatus salary/allocations/formulas/drilldowns, F10/source bank parity, existing-scope/tenant restrictions and retained159/108regression.
- Frontend built successfully; served asset hash matched the local build.
- Final browser proof: `/root/.emergent/automation_output/20261027_145846_612db1241325/console_20261027_145846.log`.
- Final **1920×800** and **390×844** checks: correct two-site/month selection,100.01/40/60.01 amounts, realCSV download, print figures, report modal close returning to the report, no horizontaloverflow on modal or page. P2mobile/desktop collections/register/exports passed in iteration162.
- Business APIs are real; no mocked integration results. No auth credentials or grants changed. No production actions occurred.

Intermediate testing reports preserve earlier observations. The disabled CurrentStatusscaffold was replaced by its working source-cost alias without rewriting storedflagsettings. Incorrect testing-brief route/selector names were corrected rather than adding aliases. ModalApply already worked when correctly targeted; deterministic IDs were added, and actual export access/print-basis/mobile-layout issues were fixed.

## Important limits and next work

1. **175report catalogue is not fully implemented or verified.** This batch delivers the connected scope above, not a blanket rewrite.
2. Existing custom FieldGross, source contribution, CurrentStatus and actualcash remain different metrics; no forced equality. Loaninterest and FDprincipal loss are not silently added to fixedPartB.
3. Supplemental CurrentStatus reference widgets without supported returned amounts remain unavailable rather than guessed zero; their report-wise implementation remains pending. The dedicated P2reports above are working.
4. Supporting evidence, review state, financial reconciliation and financial closure remain separate. Collected-deal cancellation/refund service and arbitrary historical corrections were not introduced.
5. Next connected families: supplier payable/heldretention/tax/advance; government earned/deferred/recoverable receipts; loan earned/prepaid interest and FD/BG release/exposure; remaining custom reports, WP/Budget and other175contracts individually.
6. No 2,000-user capacity claim; private object storage and off-server backups remain outside scope/inactive.

Potential improvement: attach a compact source/component/basis coverage record to each report, making explained differences and unresolved evidence directly distinguishable during later review.