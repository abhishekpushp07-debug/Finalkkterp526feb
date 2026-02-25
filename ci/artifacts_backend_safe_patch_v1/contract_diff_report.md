# Contract Diff Report — Backend Safe Patch v1
Generated: 2026-02-25 12:51 IST

## Flag OFF Contract Gate (must be identical to baseline)

| Endpoint | Identical? | Verdict |
|----------|-----------|---------|
| ledger_no_flag | True | ✅ PASS |
| bills_list | True | ✅ PASS |
| challans_list | True | ✅ PASS |
| payments_list | True | ✅ PASS |

**Gate Result: ✅ ALL IDENTICAL — contract stable**

## Flag ON Changes (additive only)

### Fix A: include_links=true
- `entity_type` and `entity_id` added to each entry ONLY when `include_links=true&FF_LEDGER_INCLUDE_LINKS=ENABLED`
- Without `include_links`, entries unchanged
- Existing keys (date, type, ref_no, description, remarks, debit, credit, site_id, site_name, balance) UNCHANGED

### Fix B: due_amount / advance_amount
- `summary.due_amount`, `summary.advance_amount`, `summary.settlement_status` added when `FF_LEDGER_DUE_ADV_SUMMARY=ENABLED`
- Derived purely from existing `closing_balance` — no formula change
- Example: closing=74999500 → due_amount=74999500, advance_amount=0, settlement_status=DUE

### Fix C: List remarks
- Already present in bills/challans/payments list responses (pre-existing)
- `FF_LIST_REMARKS_EXPOSE=ENABLED` is a documentation flag only (noop)

### Fix D: File endpoint hardening
- `FF_FILES_AUTH_HARDEN=ENABLED`: adds Content-Type + Content-Disposition headers to file serve
- Images → inline, PDFs/docs → attachment disposition
- Backward compatible (files still served without auth)
