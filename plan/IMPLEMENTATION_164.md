# Report implementation164 — supplier settlement batch

Date: 2026-10-27. Authority: “Analysis ke baad report fixes bhi”; “World best . Slow but perfect”.
This is a bounded implemented batch, **not completion of all175 reports or the whole supplier/tax family**.

## Delivered report entrypoints

| Contract | Existing endpoint | Implemented basis |
|---|---|---|
| Q01 | `/api/simple-reports/suppliers/due-summary` | Supplier×site cutoff position and separate period movement bridge |
| Q14 | `/api/simple-reports/people/labour-subcontract` | Same contract, dynamic labour/contractor types |
| V37 | `/api/reports/parties/supplier-analysis` | Same source equations, report context site selection |
| V39 | `/api/reports/parties/subcontractor-analysis` | Same equations, subcontractor relationship only |
| V40 | `/api/reports/parties/labour-contractor-analysis` | Same equations, labour-contractor relationship only |

Implementation: `supplier_report_sources.py`, `supplier_report_math.py`, `supplier_reports.py`.
Existing native `bill_settlement_core.positions` remains the invoice calculation owner.
No new sources, cash movement, expense, tax rate, statutory assumption, authentication, permissions, or integrations.

## Equations and limits

- Invoice supplier liability = gross − withholding − allocated settlement at cutoff.
- Held retention = original retained − signed dated releases.
- Payable-now + held = supplier liability. A release is NOT a cash payment or cost.
- Tax due = withholding − dated remittance. Tax remittance cash is separate from supplier cash.
- Unapplied settlement cash remains separate; no invoice is cleared by arbitrary party-level netting.
- Credit opening means **we owe**, debit opening means **they owe**. Company/unallocated opening is not duplicated across sites. Opening credit is an unallocated liability, not fabricated old invoice allocation.
- Period cash and period allocation are NOT interchangeable: earlier advance cash may be applied in this period. Prior invoices remain in cutoff balances and period openings.
- Legacy contractor cash-only work without supported allocation/cost-basis evidence is separately unclassified, not automatically an advance asset.
- Checked/item filters select source invoices, not pro-rata portions of invoice debt; cash/advance/net values cannot be attributed and are `null`, not fake zero. Inactive parties with recorded balances remain included.
- Missing payable due date remains unknown. Held retention is not automatically overdue.
- Complete-row limit fails explicitly; no hidden first500/first1000 truncation. Historical **overwritten** allocation terms cannot be reconstructed from current source records: limitation is exposed, not certified away.

## Additional fixes established during real checks

1. Scoped `ReportReader.payments` excluded ordinary records having `source_salary_slip_id: null`. Missing/null/empty links now remain visible; nonempty links still require the scoped salary parent. Cache namespace164 invalidates old scoped report snapshots.
2. `allocated_by_bill` verifies linked invoice company, party and site before aggregation; an unrelated payment reference cannot contribute another site's amount.
3. Native supplier-position summary previously used current reversal flags even with historical `as_of`. It now uses the actual reversal date, consistent with invoice positions. Other-site/company opening is not disclosed via the returned party header.
4. New shared frontend `SupplierReportResult.jsx` shows six separate positions, opening/period bridge, invoice/cash/retention/tax source IDs, null states, coverage, and paginated source details. No new action grants.
5. Simple exports of this basis use the complete exporter, not generic PDF's50row/10column preview. PDF column groups retain row identity; Excel/CSV/PDF keep source basis and dates.
6. Simple report shells now use inset layout; main containers are width constrained; legacy `/reports/old` negative margins removed. No mobile clipping or sidebar overlap in final fresh navigation.

## Independent financial evidence

Reused **existing** `/app/test_reports/phaud120_manifest.json`; no new business data.
This fixture's site is shared with other retained journeys. Select its exact party, or compare only its row; never assume the whole-site total equals the fixture.

| Cutoff | Supplier liability | Current payable | Held | Tax due | Advance |
|---|---:|---:|---:|---:|---:|
| Jan31/2028 | 780 | 680 | 100 | 20 | 0 |
| Feb29/2028 | 100 | 0 | 100 | 20 | 0 |
| Mar31/2028 | 60 | 0 | 60 | 20 | 0 |
| Apr30/2028 | 0 | 0 | 0 | 0 | 0 |

February opening780 + new invoice0 − supplier cash680 = closing100. Separate retention100 and tax20 are not extra invoice cost. Total supplier cash980 plus tax remittance20 settles original gross1000.

## Verification

- Independent agent `/app/test_reports/iteration_164.json`:17pass; initially reported mobile wrappers. Those UI issues fixed and main retested.
- Main strengthened overly permissive checks: zero-grant actor MUST403; V37/V40 MUST contain the exact fixture, V39 MUST exclude its different type; native allocated/paid amounts exact; parse XLSX/PDF contents rather than only file length; real comprehensive export equals its scoped summary.
- Final `/app/test_reports/pytest/iteration164_final_connected.xml`: **27passed,0skipped,0failures**,37.34s;18supplier tests plus9retained CurrentStatus/P2/F10/source regression cases.
- Public APIs real. In-memory synthetic rows used ONLY for math and export stress (>50rows/>10columns), not saved financial sources or mocked business APIs. No auth/permission writes or source cleanup.
- Build success; external served main hash matches `main.43362ca7.js`.
- Final UI log `/root/.emergent/automation_output/20261027_154733_9747e13821db/console_20261027_154733.log`: actual February retained data, expanded details, desktop1920×800 and fresh mobile390×844 **OVERFLOW[]**; legacy reports mobile also **OVERFLOW[]**.
- Not tested/certified here: every permission-role combination, historical allocation rewrites, nonempty V39-specific independent business journey, large concurrency, all175 reports, production.

## Deeper analysis register — NOT yet implemented

| Next area | Established code-level gap / required investigation | Source contract to use |
|---|---|---|
| Q02 supplier transactions | `a2_supplier_transactions` builds running values before chronological merge, lacks prior opening, truncates500; still separate legacy implementation | Ordered source ledger, withholding-aware opening, allocations separate from cash |
| L01/V38/V41/F11/F12 | Several handlers retain generic bills−payments/current opening or period-gap logic; not native relationship positions | Native supplier/staff/loan/P2/receipt gross liabilities/assets, not netting all families |
| F09 tax summary | Existing tax fields/receipt deductions only; supplier withheld/due/remitted bridge absent; document tax is not automatic legal credit eligibility | Separate supplier tax liability, recoverable receipt deductions, documentary tax totals |
| F04/D03 govt receipts | Existing aggregate uses original receipt headers; no full dated settlement/recognition/recoverable balance bridge | Append-only `receipt_service`, earned/deferred retention and recoverable/permanent deductions |
| D10/Q15 loan views | Detailed master uses lifetime schedule totals/current status; child date field/tenant predicates and explicit loan-ID intersection need native-source reconciliation | `loan_interest_cost`, loan positions; principal/earned interest/paid interest/prepaid separated |
| G01/G02 FD | Summary uses current status/principal after origin-date filter; maturity subtracts naive parsed date from aware `today`, caught as9999; range parameters ignored | Dated funded principal and lifecycle, record-only separate; explicit as-of vs origin cohort |
| G04/G05 BG | Current status/cached total charges; `other_total` subtracts commission from an already noncommission bucket | Dated BG lifecycle and native charges; components sum once |
| G06 FD↔BG | Linked FD query lacks explicit tenant predicate in router and fixed500list; visible parent/collateral scope and duplicate FD denominator require focused verification | Tenant + authorized parent intersection, dated liens, unknown/restricted values not zero |

**P0 next:** verify/close remaining linked-source tenant/site read boundaries before exposing combined FD/BG/loan totals; establish historical allocation correction coverage rather than inventing past state.
**P1 next:** Q02/legacy supplier ledgers and F09/F11/F12, then government receipt, loan and FD/BG report implementations with saved-source tests. Do not describe this batch as whole-family completion.
**P2:** remaining175/custom reference balances; private backups/storage inactive and2000-user certification still unverified.