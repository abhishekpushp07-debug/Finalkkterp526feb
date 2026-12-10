"""Phase 2.1c (owner 2026-12-07, Kharcha ka Ek Niyam §4): Jama (wapas lena hai) — every jama given and not yet back, as of a day.
Sirf jaankari: never added to Total Expense (the jama was already kharcha on the day it was given)."""
from collections import defaultdict

from deposit_refunds import OWN_SOURCES, REFUND
from deps import db
from payment_purpose import DEPOSIT_KINDS
from rejected_rule import counting
from supplier_settlement import money


async def jama_rows(cid, site_ids, end, clock=None):
    """One row per jama with money still to come back on `end`: given, wapas aaya, baaki (reversed jama is cancelled).
    `clock`: the day overdue is counted on (Pocket 7: a CA link counts amounts to its shared end, overdue as of today)."""
    deposits = await db.payments.find(counting({"company_id": cid, "payment_purpose": "deposit", "source_module": {"$in": list(OWN_SOURCES)},
        "amount": {"$gt": 0}, "payment_date": {"$lte": end}, "site_id": {"$in": site_ids}}),
        {"_id": 0, "id": 1, "payment_no": 1, "payment_date": 1, "amount": 1, "site_id": 1, "party_id": 1, "party_type": 1,
         "deposit_kind": 1, "checked_status": 1, "expected_return_date": 1}).to_list(None)
    if not deposits:
        return []
    backs = await db.payments.find(counting({"company_id": cid, "source_payment_id": {"$in": [d["id"] for d in deposits]},
        "amount": {"$lt": 0}, "payment_date": {"$lte": end}}), {"_id": 0, "source_payment_id": 1, "source_module": 1, "amount": 1}).to_list(None)
    from deposit_forfeits import forfeited
    kept = await forfeited(cid, [d["id"] for d in deposits], end)   # pocket 6: a zabt jama is not coming back
    returned, reversed_ = defaultdict(float), set()
    for b in backs:
        if b.get("source_module") == REFUND:
            returned[b["source_payment_id"]] -= b["amount"]
        else:
            reversed_.add(b["source_payment_id"])   # its contra (payment or wallet reverse) cancels the jama
    parties = {p["id"]: p.get("name", "") for p in await db.parties.find(
        {"company_id": cid, "id": {"$in": list({d["party_id"] for d in deposits})}}, {"_id": 0, "id": 1, "name": 1}).to_list(None)}
    types = {t["code"]: t.get("label") or t["code"] for t in await db.party_types.find({"company_id": cid}, {"_id": 0, "code": 1, "label": 1}).to_list(None)}
    from deposit_return import standing, today_ist
    as_of, rows = clock or min(end, today_ist()), []
    for d in sorted(deposits, key=lambda d: (d["payment_date"], d.get("payment_no") or "")):
        left = money(d["amount"] - returned[d["id"]] - kept.get(d["id"], 0))
        if d["id"] in reversed_ or left <= 0:
            continue
        rows.append({"source_type": "payment", "source_id": d["id"], "site_id": d["site_id"], "reference": d.get("payment_no", ""),
                     "party": parties.get(d["party_id"], ""), "party_id": d["party_id"], "party_type": types.get(d.get("party_type"), d.get("party_type")),
                     "kind": DEPOSIT_KINDS.get(d.get("deposit_kind"), "Jama"), "date": d["payment_date"], "given": money(d["amount"]),
                     "returned": money(returned[d["id"]]), "forfeited": kept.get(d["id"], 0), "amount": left, "status": d.get("checked_status"),
                     "expected_return_date": d.get("expected_return_date"), **standing(d.get("expected_return_date"), left, as_of)})
    return rows
