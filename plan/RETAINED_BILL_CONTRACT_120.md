# Retained labour/subcontractor invoice — source-to-close contract

Study before implementation: `BillRequest`, `validate_invoice`, create/update_bill,
`supplier_settlement`, `supplier_settlements`, `payment_reversals`, party-ledger
period openings, `bank_ledger`, canonical cost oracle and actual bill/payment UI.

## Root causes
- `resolve_allocations` rejects every retained invoice; even its ordinary payable cannot settle.
- Supplier position/UI computes gross-minus-payment only; no distinction between current payable,
  withheld tax and retained liability. Bill UI shows panel only for supplier, not labour/subcontractor.
- Retention persistence is feature-flag dependent despite accepted request field.
- Existing party ledger wrongly leaves withholding in supplier debt; an unlinked expense/payment
  workaround would instead double cost or supplier cash. No source-linked tax remittance exists.
- Current invoice edit guard compares allocations to gross only, allowing retention changes to
  consume funds already committed. Existing reversal flags can erase historical allocations.

## Immutable meaning / arithmetic (currency stays company-configured)
G=gross invoice, R=retention held initially, W=explicit tax withholding, P=allocated cash,
L=sum dated retention release events, T=actual withholding remitted.
Require G>=R+W>=0; all currency in paise; no inferred tax jurisdiction/rate.
- Recognised invoice cost remains G under current company invoice-cost convention.
- Total supplier liability=G-W-P, including retained liability.
- Retained liability=R-L. Payable now=G-W-R+L-P.
- Withholding liability=W-T. Remittance changes bank and withholding liability only.
- Release changes retained/current classification; **no bank, expense, stock or company profit**.
- Bill settlement closes only when supplier due0, retained0 and withholding liability0.
- Payment allocation is metadata against an actual payment; never another cash posting.

## Lifecycle and correction
1. Optional real supplier/labour/subcontractor advance, same-party/site source.
2. Work/service bill with validated totals/retention/withholding; financial-only lines no stock.
3. Allocate advance and pay ordinary amount partially/finally within dated payable capacity.
4. Release retention in partial dated events with reason; explicit checked evidence required.
5. Pay released amount through existing payment entry/allocations, no second payment service.
6. Remit withheld tax with bank/account/date and external challan/reference, one cash source.
7. Preserve events/audit; unsafe bill edit, reclassification or release reversal denied.
   Corrections reset bill checking and expose original sources. No deletion of old evidence.
8. As-of reads include only events effective then; future release cannot fund earlier payment.

## Same20-surface map
S1bill identity/revision; S2payment/release/remittance links; S3check/reset/audit;
S4party ledger=G-W-P; S5due split held/current; S6allocation=P; S7unallocated advance;
S8bank=P+T(actual cash once); S9cash only if payment is cash; S10-11no stock for services;
S12site and S13project retained; S14R/W liabilities separate; S15budget gross cost unchanged;
S16no second cost on pay/release/remit; S17dated opening/movement/closing;
S18existing detail/position consistency; S19source contracts now, catalogue redesign later;
S20existing private attachment protection remains blocked, not fabricated.

## Independent closed-story acceptance (freeze before any writes)
One preview-only contractor, site, bank opening10000: Janadvance200; JanbillG1000/R100/W20.
Allocate200; Febpay300+380 => supplier due100/current0/held100/tax20; bank9120.
Marchrelease40→pay40; Aprilrelease60→pay60; remit20 => bank9000, supplier0,held0,tax0,
cost1000, stock0. Release-only changes no bank. January closing party780 carries toFebruary.
Complete declared variant for safe release reversal before payment and no prior-period rewriting.
Same-intent replay, excessive/early/foreign-source operations and fault compensation must be proven.
No JO2026 mutations, no random fixtures, no changing expected totals to fit results.

## Capacity boundaries
Batch bills<=100, bounded latest-event preview with an explicit more-results indicator,
aggregate totals independent of preview size. Full event-history pagination remains pending. Compound
tenant+bill+effective-date and tenant+bank+remittance-date indexes; explain actual queries.
This does not prove2000 concurrency; existing serialized compensation remains a known limit.

## Verified checkpoint121
- Actual PHAUD120 uses party_type=labour_contractor (supported alongside supplier,
  labour and subcontractor); site reused from existing isolated test workspace,
  one dedicated party/bank. Business formula remains unchanged from above.
- Desktop release40→linked pay40, mobile release60→pay60, and remittance20 completed
  using real APIs/UI/rechecking. Source IDs and final bank9000 in PHAUD120 manifest
  (actual path `/app/test_reports/phaud120_manifest.json`). Stock0, cost1000, party0,
  retained0, withholding0 verified, not merely endpoint200 responses.
- Found/fixed silent conversion of fully-referenced payment into an unallocated
  advance. Explicit bill references now fail409 if full allocation cannot happen;
  genuine advance requires intentional empty references or explicit allocations.
- Algorithm now preserves original allocation until its actual reversal date;
  past as-of results survive a later reversal and cannot fund unsafe backdated releases.
- Agent121: targeted16/16; combined74passed,9intentionalsetupskips,0failed. Fault
  injection is **MOCKED**; public financial APIs are real. No capacity certification.