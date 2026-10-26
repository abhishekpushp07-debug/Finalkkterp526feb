# Next originating families — code traced, NOT journey verified

## Government receipt deductions
Read actual `routers/transactions.py` GovtReceiptRequest and create/get routes,
`bank_ledger.py`, `report_logic_canonical/oracle.py`, and deduction consumers.
Current source: gross, TDS, GST deduction, retention, other deduction, net,
expected/pending and bank. Net cash is already in bank book. Current create
validation can be feature-flag conditional; save journal WRITE_ROOTS does NOT
include govt receipts. Canonical/legacy cost consumers treat TDS/GST/other as
expense; pending=expected-net conflates withheld assets with unpaid RA value.

Required contract BEFORE changes: separate certified revenue/receivable from
cash receipt; exact net=gross-explicit deductions; deduction classifications
are explicit (tax credit receivable, retention receivable, actual expense,
contract recovery), never inferred tax rates/jurisdiction. Source-linked
retention release/tax-credit settlement must reduce only the right receivable;
release receipt adds cash once and never recognizes revenue again. Prevent
mixed company/site/bank, duplicate receipt, receipt-date reversal rewriting
past statements. Do not silently recast historical deduction expenses.

Proposed closed numeric story: gross1000, tax credit20, retention100, actual
charge10, net870. Initial cash870+taxasset20+retentionasset100+expense10=1000.
Later retention receipt100 leaves tax20 only; explicit reviewed tax-credit
utilisation20 clears asset without another cash receipt. Revenue1000,
expense10, actual total cash970, all specified source balances reconciled.
This is an arithmetic contract, not tax advice or evidence of verification.

## Vehicle/fuel
Read actual `routers/masters.py` vehicle CRUD, `routers/inventory.py` receipt
and consumption routes and searched `consumption_service.py` + consumption UI.
Vehicle number on GRN/challan is transport metadata, not vehicle fuel usage.
No vehicle-specific fuel-use source was found in these inspected flows.
Do not mark this as connected because a `vehicles` master exists.

Required contract BEFORE changes: purchase fuel through current purchase/stock
journey; issue existing stock to an identified active vehicle/site (unit fuel
litres, actual dated odometer/hour reading if supplied), value at canonical
stock carrying cost, return unused quantity through the original issue.
Vehicle usage allocation is analytic cost attribution, NOT second company
expense on top of the purchase-recognition accounting basis. External pump
purchase vs internal issue must be explicit to avoid imaginary stock receipts.
No invented mileage standards, rates, owner liability or trip billing.

Proposed closed story: purchase10L at100 => stock10/value1000, supplier1000;
pay1000 => supplier0/bank-1000; issue6L to vehicle => stock4/value400 and
vehicle-use600; return1L => stock5/value500 and netvehicle-use500. Company
purchase cost remains1000 on the existing basis; attribution must not add500.
Before UI implement source identity/date/stock/returns/access/idempotency/
rollback/index/history requirements; then independent closed story verification.

## Status / order
Both above are **traced intention + planned contract**, not implemented or
tested. Loan version2 source work precedes these; report catalogue migration
comes after the originating families. Existing reports reading raw loan
schedule rows (`other_expenses`, `kpi_drilldown`, `company_insights`, multiple
`reports_simple`/`reports_detailed` branches) are explicitly P1 consumers,
NOT converted by the central `canonical_interest` change. Their projections
must not be advertised as authoritative version2 source-to-effects totals.
Whole ERP completeness, 2000-user capacity and private storage remain unproven/
inactive as recorded in PRD; code inventory counts are not acceptance evidence.

## Implementation contract refinement —124, awaiting tests
Further source review found old explicitly documented business rules: deductions
are expense and retention revenue deferred. Those defaults are preserved, not
replaced by an assumed tax regime. New receipts permit explicit `recoverable`
classification per TDS/GST/other component and explicit earned/deferred retention.
Net=gross−deductions validated always. Planning expected−gross is NOT another
receivable or revenue. Reference+active receiving bank required for actual cash.

Confirmed tax utilisation cannot be faked without a statutory liability source.
Therefore this slice implements source-linked actual bank refund/collection and
approved writeoff, not standalone off-book tax utilisation. Revised closed story:
gross1000, TDSrecoverable20, retention100, expense10, net870; retentionbank100
and actual taxrefund20 => bank990, revenue1000, expense10, all receivables0.
Deferred retention recognises100 only on collection; earned retention recognises
no extra income. Writeoff of deferred retention eliminates the contingent amount,
not a second expense. Original+settlement reversals are dated, source-linked and
must unwind dependent settlements first. Root must pass existing review workflow.

Every new receipt event has one cash/accounting mirror in govt_receipts so bank,
dashboard, cash aggregations and canonical cost/revenue see it once. Event table
is audit/receivable truth, NOT a second bank source. Roots now join save journal.
Historical receipt records remain untouched and cannot enter new settlements
without reviewed classification; reads clearly distinguish legacy and mirrors.

Fuel is optional usage_type on existing stock consumption, not parallel expense
or duplicate stock table. Requires active vehicle, explicit fuel voucher, litres,
dated source-supported stock; optional km/hour reading checked against adjacent
dated readings. Returns retain original vehicle/site/issue cost. Issues/returns
cannot precede later stock movements because current carrying value is not a
historical valuation replay engine. No invented mileage or depreciation model.
Usage register totals are complete aggregates; row details cursor-paged.

Both implementations need independent124 business-journey and UI acceptance
before changing the status table above. Tests must use labelled closed journeys,
explicit bank IDs, preserve frozen123 sources and verify no duplicate expense.