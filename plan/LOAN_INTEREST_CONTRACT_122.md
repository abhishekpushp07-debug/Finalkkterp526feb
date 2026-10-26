# Loan accrued/prepaid interest — source algorithm before implementation

## Traced intention and defects
Sources: `loan_calculations.py`, `loan_models.py`, `routers/loans.py`,
`linked_payments.py`, `payment_sources.py`, `bank_ledger.py`, canonical interest
cost, existing loan UI. Existing Decimal/day-count math is preserved as oracle.

- Payment currently only applies to DUE/PARTIAL buckets at wall-clock today;
  unused interest disappears from later application. GET no longer writes, but
  stored schedule status is still mistaken for an as-of calculation.
- Rate edit changes master rate and recomputes only unpaid periods; paid periods
  and subsequent reports can disagree, no effective-date contract.
- Re-read of actual canonical source corrected the initial hypothesis: report
  interest cost sums active loan schedules (including projected future periods
  without an end date), not cash. Closing an old loan removes its historical cost.
  Principal is not expense/income; new loans need earned interest by value date.
- First drawdown currently replaces implicit initial principal; opening debt and
  undrawn sanctioned principal are ambiguous. New contracts need an explicit basis.
- linked_schedule_id is validated but allocation ignores it; targeting must be
  meaningful, not silently treated as unrestricted cash.
- Principal availability is checked only on transaction date, not against later
  committed repayments. Reversals/close can otherwise break the whole timeline.

## New-source semantics (legacy records preserved, not guessed/migrated)
`interest_contract_version=2` on new loans. Principal basis:
- drawdowns (default): principal_amount is the borrowing limit; no debt/cash until
  an actual drawdown. Drawdown credits bank; same cash is never mirrored twice.
- opening_balance: initial liability at start date, no invented bank receipt;
  subsequent signed drawdowns add to this explicit opening principal.

At date D, accrued interest comes from value-dated principal and rate segments,
using existing ACTUAL/365, ACTUAL/360 or30/360 calendar math with paise rounding
per interest period. Completed periods are due; current-period accrual is not
yet due. Rate changes are dated immutable events, not overwritten master history.

Cash interest pools: unrestricted payments and explicitly targeted period payments.
Targeted cash covers its own earned period first; unrestricted cash covers remaining
earned periods oldest first. Surplus is prepaid credit, not cost. A targeted future
credit does not silently settle an older unrelated due period.
Invariants: cash-interest-net = earned-covered + prepaid-credit;
accrued-interest = earned-covered + accrued-unpaid. Due unpaid is the completed-
period subset. Period schedule fields are computed from sources at D, not counters.

Refund only a pool's genuinely unearned/prepaid balance at its effective date;
one negative native cash source + linked main-payment mirror, no extra cost.
Payment reversal preserves original and dated contra; both principal and interest
restore on reversal date. No negative principal or interest-cash prefix at any
date; no duplicate refunds/reversals. Closed loan requires principal0, earned
unpaid0, prepaid0 and no later cash commitments. Read paths never post accrual.

Overrides remain audited agreed-period-interest corrections. They become effective
no earlier than that period end; later override must not change an earlier as-of
statement. Do not silently rewrite paid schedules or discard source/audit history.

## One independent closed business story, before public writes
2029 non-leap year, ACTUAL/365, limit1000, initial rate36.5% (1000 =>1/day):
bank opening10000; draw1000 Jan01; prepay100 Jan10; bank reverses it Jan11;
successful replacement prepay100 Jan12. Jan31 earned31, paid cash100,
prepaid69, principal1000, bank10900. Dated rate change Feb01 to18.25%
(0.50/day); repay principal1000 Feb16 (zero principal from that date).
Feb earned15*0.50=7.50; total accrued38.50, remaining prepaid61.50.
Refund61.50 Feb17; close => principal0, accrued-unpaid0, prepaid0,
bank9961.50, actual net interest cash38.50, recognised interest cost38.50.
Historical Jan report stays31, even after Feb rate/refund/closure commands.

## Impact map / limits
Contract+revision; drawdown/payment/refund/contra/rate sources; reason/audit;
lender liability; principal/earned/due/prepaid splits; native↔main mirror identity;
bank/cash once; site/project cost; period opening/movement/closing; existing
loan list/detail/schedule/payment UI consistent; canonical cost excludes principal
and does not expense unused prepayment. No stock/quantity effect, no invented tax
rates, no private-storage success. Full report catalogue remains after features.

All mutations already enter save journal. Bound per-loan grouped event/schedule
reads and projected lists, add tenant/source/date indexes. 2000-user capacity is
NOT proven by the story; company-wide serialized compensation remains a limit.
Use a persistent named preview-only story; no JO mutations/random open fixtures.