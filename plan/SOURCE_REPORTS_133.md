# First canonical report slices — 2026-10-26

Source acceptance precedes these reports: loans122/123, receipt130 UI closed
correction loop, fuel132 UI issue+return. Global access/audit126–129 in place.

1. Loan earned interest: V2 only, opening+closing as-of positions from same
   dated source engine. Period expense = accrued(end)−accrued(day beforestart),
   cash change separately, principal/prepaid never expense. Closed loans included.
   Legacy contracts explicitly counted as excluded reconciliation work, not0cost.
   Cursor rows, page totals labelled; no silently truncated company total.
2. Bank book: chosen bank, dated opening+cash credit−cash debit=closing using
   existing canonical bank_book; mirror dedup preserved. Source family subtotals.
   Selected inactive bank remains available for historical view. No siteallocation
   invented: this is an explicitly company-bank-level report.
3. Purchase/stock usage: ONE authorized site, dated canonical external bill cost
   with internaltransferexclusion; fuel issues−returns shown as analytic allocation,
   never added again to purchasecost. Stock closing sourced from stock ledger.

Endpoints/resources have distinct auto-registered view permissions. Narrow report
filter options do not grant write/masterpermissions. All filters tenant/sitechecked;
read-only, bounded lists and deterministic UI hooks. Existing rawschedule legacy
reports are NOT implicitly converted. No 2000user/capacity certification.

Acceptance fixtures are frozen existing sources, no newtransactions: PHAUD122
Jan2029 interest31 (even afterFebclosure), PHAUD124 bank9990, billpurchase1000,
fuelnetallocation500, stock500 after1L132roundtrip. PHAUD122 bankselectionvariance
remains documented; do not claim its planned same-bankbalance9961.50.