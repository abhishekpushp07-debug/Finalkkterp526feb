# Feature-by-feature review register — checkpoint123

User's mandate: study intent + source algorithms + every downstream effect first;
autonomous execution, no approval/questions; features first, report catalogue last.

## Evidence labels (never interchangeable)
- **Indexed**: source dependency candidates discovered. No correctness claim.
- **Traced**: business algorithm/source identity reviewed manually, gaps identified.
- **Journey verified**: named finite story + source assertions + correction/negative
  cases tested. This is not all edge states, all20 surfaces, or load certification.
- **Blocked/remaining**: no success claim; preserve safe old records/guards.

Baseline121 generated index: `feature_effect_graph.json`,625 declared routes/95 collections,
71 conservative review flags. Nested router prefixes, dynamic calls, decorators,
read-time generation and source projections still require manual tracing. These
are not625 individually audited/proven endpoints. Reproduce with
`PYTHONPATH=/app/backend python /app/backend/tools/map_business_effects.py --output /app/plan/feature_effect_graph.json`.

| Family | Intention and source algorithm | Current evidence | Remaining, in priority order |
|---|---|---|---|
| Material challan→bill | Physical receipt once; invoice creates liability; conversion links original receipt | Phase1 story, stock edit/valuation/source regressions | Historical mixed-version reconciliation; every budget/report reader |
| Supplier advances/payments | Real cash once; allocations consume bill capacity; unallocated cash is advance, not expense | Phase1 +120/121; explicit referenced payment must fully allocate or409 | Advanced cross-site reclassification, period locking |
| Labour/subcontractor retained bill | Gross cost; held liability; withheld-tax liability; release reclassifies; payment/remit reduce correct liabilities | **New closed PHAUD120 +121**: bank10000→9000, party/retention/tax0, cost1000,stock0; exact date reversal/rollback proof | Remittance corrections/reversals, jurisdiction-specific liabilities, full history pagination and final reports |
| Site transfers | Source+transit+destination quantity/value conserved; no external invoice/income | Phase1 partial receipt/dispute/source return evidence | More long-lived disputes and historical adjustment migration |
| Consumption/returns | Quantity and original carrying cost by stage; return reverses use, not a new purchase | Phase1 closed usage/return | Full budget/usage-cost model agreement across all reports |
| Staff advance/payroll | Gross cost, net salary, dated advance recovery and actual cash are distinct |116–118 full advance→payroll→recovery→payout/refund; checked edits and exact paise | Statutory liabilities/employer cost, recovery reversal and legacy source migration |
| Loan principal/interest | Version2 dated principal/rate sources, earned/due/cash/prepaid split, targeted pools, original+contra/refund, cost independent of cash |122 source story with documented bank-selection variance;123 full UI closed100/10 roundtrip, bank baseline9900 preserved; as-of and journal regressions | Legacy reconciliation, drawdown corrections, unrestricted earlier corrections, cash-wallet linkage and all raw-schedule report consumers |
| FD/guarantee | Funding asset, lien restricts release; closure principal+interest cash once |116–119 source/closure/active-lien guards and rollback; bank5050 from5000 afterfee50+interest100 | Principal-loss/penalty path, partial-lien valuation/reversals |
| Cash custody/expense | Paired transfers conservecash; only actual spending cost; dated prefix balance remains solvent |119 real desktop/mobiletransfer/return; cost400,cash600; noadminoverdraft; rollback proven | Bank funding/returns, expense reversal and attachment activation |
| Govt receipt/retention/deductions | Entitlement, tax/retention, receivable and actual net cash must be separated | Intent/source code traced, legacy conflation documented | Full lawful source model + closed receipt journey before final reports |
| P2 legacy | Existing wording/source assumptions need lawful underlying commercial evidence | Defensive source preservation only, never erase receipts on cancellation | **Hold expansion**; do not create paper/fake invoices; reviewed compliant source model |
| Vehicles/fuel | Dated vehicle/site assignment; fuel from physical source, cost once |123 source traced: vehicle master/GRN vehicle number are not fuel-use linkage; contract planned | Implement vehicle→fuel→stock/cost story; no journey verification yet |
| Checking/corrections/audit | Source-revision history, guard linked values, resetchecking on changes | Reused real review/recheck UI; retained release/remit and payroll correction verified | Consistency across still-unwrapped legacy modules, period locks |
| Reports/dashboard/exports | Exact source meaning, scopes, openings and drilldown, never another ledger | Critical existing views corrected with each originating feature | **After remaining features:** one report contract+independent reconciliation at a time |
| Attachments/backups | Private durable storage, bounded upload/download, recoverable off-server copy | Blocked/inactive, not successful | Runtime secure storage configuration, measured throughput/recovery |
| Performance/API packaging | Bounded projection/pagination, tenant/source indexes, complete saves and retry safety | Selected explain/bounded regression checks; modular new services | Global company serialization/native transaction topology, remaining unbounded readers, measured2000 workload |

## New retained-bill source surfaces actually exercised
Bill fields/revision; linked allocation; check-reset/recheck; event audit;
party ledger; ordinary vsheld payable; advance consumption; bank cash;
retention and withheld-tax liabilities; as-of opening/movement/closing;
cost/profit no double count; outstanding summary; actual UI actions and source IDs;
stock absence for service; idempotency and rollback. No new private-storage or
jurisdiction tax-rate integration was implemented or claimed.

## Testing discipline lessons
- PHAUD120 public story is now CLOSED and immutable for readonly reruns. Existing
  failed negative probes were reversed audibly through the app, not deleted.
- Old test-stage assumptions (before release vsafter closure) must use as_of and
  current assertions separately; never change fixed amounts simply to match data.
- Isolated synthetic-company docs are for algorithm/fault branches only, cleaned
  in finally; actors in memory only, no new login accounts.
- Iteration121 agent verified the exact silent-unallocated-payment defect is fixed:
 409, no payment/counter/bank change. Combined83 tests=74pass+9intentionalsetupskips.
  This denominator is a regression bundle, NOT percentage of all ERP correctness.

## Checkpoint123 evidence
- `iteration_123.json` validates mobile dialog fix and all-UI PHAUD123 journey;
  `iteration123_final_full_bundle.xml`:89passed/9intentional setupskips/0failed.
- PHAUD122 bank-selection variance/API-close fallback preserved, never rebranded
  as the planned same-bank/UI story. Frozen manifests are now read-only oracles.
- New contracts `LOAN_INTEREST_CONTRACT_122.md` and
  `NEXT_RECEIPT_VEHICLE_CONTRACTS_123.md` distinguish source work from future work.
- No change to storage/capacity blocks or feature-first/report-last ordering.