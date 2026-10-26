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