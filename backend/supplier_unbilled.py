"""Kharcha Pocket 2 (owner 2026-12-07): a supplier's challan whose bill is not made yet is part of his baaki (dues), shown yellow.
The amount is the challan minus the part its bills (up to the date asked) already replaced: the same split the kharcha rule
uses (rule_v26.bill_shares), so ledger baaki and supplier kharcha stay one number. A cancelled / final Rejected challan, or a site
to site transfer, never counts; a final Rejected bill replaces nothing. Only parties of type Supplier have challans here."""
from collections import defaultdict

from deps import db
from kharcha_live import BILL_FIELDS, CHALLAN_FIELDS, SUPPLIER
from rule_v26 import amount, bill_shares, challan_counts
from supplier_settlement import external_bill_query, money

FIELDS = {**CHALLAN_FIELDS, "remarks": 1, "created_at": 1}


async def unbilled_challans(cid, reader, parties, end):
    """{party id: [challan with "remaining" > 0]} for the Supplier parties given, as on `end` (site scope = the reader's)."""
    ids = [p["id"] for p in parties if p.get("party_type") == SUPPLIER]
    if not ids:
        return {}
    challans = [c for c in await reader.challans.find({"company_id": cid, "party_id": {"$in": ids}, "challan_date": {"$lte": end}}, FIELDS).to_list(None)
                if challan_counts(c)]
    if not challans:
        return {}
    bills = await db.bills.find({"company_id": cid, **external_bill_query(), "source_challan_id": {"$in": [c["id"] for c in challans]},
                                 "bill_date": {"$lte": end}}, BILL_FIELDS).to_list(None)
    taken = defaultdict(list)
    for b in bills:
        taken[b["source_challan_id"]].append(b)
    out = defaultdict(list)
    for c in challans:
        remaining = money(amount(c) - sum(bill_shares(c, taken[c["id"]]).values())) if taken[c["id"]] else amount(c)
        if remaining > 0:
            out[c["party_id"]].append({**c, "remaining": remaining})
    return dict(out)
