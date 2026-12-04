"""Ek supplier invoice, kai challan (owner 2026-11-28: same supplier, koi bhi site).
Every chosen challan still becomes its own bill through invoice_challan, so stock (no second receipt), the kharcha rule
(challan first, bill adds only the difference), ledgers and every site's figures stay exactly as for one conversion.
The bills share one invoice group (supplier invoice no, date, total). The group is one save: if one challan fails,
every bill of the group is undone."""
from collections import defaultdict
from uuid import uuid4

from fastapi import HTTPException

from conversion_models import ChallanConversionRequest
from deps import db, create_audit_log, serialize_doc
from labour_register import clean, stamp, valid_date
from receipt_invoicing import invoice_challan
from supplier_settlement import money
from transaction_queries import assert_site_access, site_scope
from rejected_rule import REJECTED_CHALLAN, counting, counts

MAX_CHALLANS = 50
OPEN = ["approved", "partially_invoiced"]
CHALLAN_FIELDS = {"_id": 0, "id": 1, "challan_no": 1, "company_challan_no": 1, "vehicle_no": 1, "challan_date": 1, "site_id": 1,
                  "party_id": 1, "party_type": 1, "status": 1, "grand_total": 1, "total_amount": 1, "checked_status": 1, "document_type": 1}
GROUP_BILL_FIELDS = {"_id": 0, "id": 1, "bill_no": 1, "bill_date": 1, "site_id": 1, "grand_total": 1, "status": 1, "checked_status": 1,
                     "source_challan_id": 1, "challan_refs": 1, "invoice_group_index": 1, "invoice_group_size": 1,
                     "supplier_invoice_no": 1, "party_id": 1, "invoice_group_id": 1}


async def _names(cid, site_ids=(), party_ids=()):
    sites = await db.sites.find({"company_id": cid, "id": {"$in": list(set(site_ids))}}, {"_id": 0, "id": 1, "name": 1}).to_list(None) if site_ids else []
    parties = await db.parties.find({"company_id": cid, "id": {"$in": list(set(party_ids))}}, {"_id": 0, "id": 1, "name": 1}).to_list(None) if party_ids else []
    return {s["id"]: s["name"] for s in sites}, {p["id"]: p["name"] for p in parties}


async def _open_rows(user, party_id=None):
    cid = user["company_id"]
    q = counting({"company_id": cid, "status": {"$in": OPEN}, "party_type": "supplier", "document_type": {"$ne": "site_to_site"}, **site_scope(user)})
    if party_id:
        q["party_id"] = party_id
    challans = await db.challans.find(q, CHALLAN_FIELDS).sort([("challan_date", 1), ("challan_no", 1)]).to_list(2000)
    billed = defaultdict(float)
    legacy = set()
    if challans:
        async for b in db.bills.find({"company_id": cid, "source_challan_id": {"$in": [c["id"] for c in challans]}, "status": {"$ne": "cancelled"}},
                                     {"_id": 0, "source_challan_id": 1, "grand_total": 1, "source_challan_lines": 1}):
            billed[b["source_challan_id"]] += money(b.get("grand_total"))
            if not b.get("source_challan_lines"):
                legacy.add(b["source_challan_id"])
    rows = []
    for c in challans:
        if c["id"] in legacy or not c.get("party_id"):
            continue
        total = money(c.get("grand_total", c.get("total_amount")))
        rows.append({**c, "grand_total": total, "billed_amount": money(billed[c["id"]]), "remaining_amount": money(total - billed[c["id"]])})
    return rows


async def open_challans(user, party_id=None):
    """No supplier: suppliers that have un-billed challans. With a supplier: its un-billed challans of every site the user may see."""
    cid = user["company_id"]
    rows = await _open_rows(user, party_id)
    sites, parties = await _names(cid, [r["site_id"] for r in rows], [r["party_id"] for r in rows])
    if not party_id:
        summary = {}
        for r in rows:
            s = summary.setdefault(r["party_id"], {"party_id": r["party_id"], "party_name": parties.get(r["party_id"], ""), "challans": 0, "amount": 0.0, "site_ids": set()})
            s["challans"] += 1
            s["amount"] = money(s["amount"] + r["remaining_amount"])
            s["site_ids"].add(r["site_id"])
        out = [{**{k: v for k, v in s.items() if k != "site_ids"}, "sites": len(s["site_ids"])} for s in summary.values()]
        return {"suppliers": sorted(out, key=lambda s: s["party_name"].lower())}
    for r in rows:
        r["site_name"] = sites.get(r["site_id"], "")
    return {"party_id": party_id, "party_name": parties.get(party_id, ""), "challans": rows}


def _request(challan, body):
    numbers = {"company_challan_no": challan.get("company_challan_no"), "system_challan_no": challan.get("challan_no"),
               "vehicle_no": challan.get("vehicle_no")} if challan.get("company_challan_no") else {}
    return ChallanConversionRequest(bill_date=body.bill_date, due_date=body.due_date or None,
                                    **{k: str(v) for k, v in numbers.items() if v})


async def create_group(user, body):
    cid = user["company_id"]
    ids = list(dict.fromkeys(body.challan_ids))
    if not ids or len(ids) > MAX_CHALLANS:
        raise HTTPException(400, f"1 se {MAX_CHALLANS} challan chuniye")
    bill_date = valid_date(body.bill_date)
    if body.due_date:
        if body.due_date < bill_date:
            raise HTTPException(400, "Due date bill ki tareekh se pehle nahi ho sakti")
        try:
            ChallanConversionRequest(bill_date=bill_date, due_date=body.due_date)
        except ValueError:
            raise HTTPException(400, "Due date sahi nahi hai") from None
    invoice_no = clean(body.supplier_invoice_no, 60, "Supplier invoice no")
    if not invoice_no:
        raise HTTPException(400, "Supplier ka invoice number likhiye")
    party = await db.parties.find_one({"company_id": cid, "id": body.party_id}, {"_id": 0, "id": 1, "name": 1, "party_type": 1})
    if not party or party.get("party_type") != "supplier":
        raise HTTPException(404, "Supplier nahi mila")
    challans = await db.challans.find({"company_id": cid, "id": {"$in": ids}}, CHALLAN_FIELDS).to_list(MAX_CHALLANS)
    if len(challans) != len(ids):
        raise HTTPException(404, "Kuch challan nahi mile; list dobara kholiye")
    for c in challans:
        assert_site_access(user, c["site_id"])
        if c.get("party_id") != party["id"]:
            raise HTTPException(409, f"Challan {c['challan_no']} is supplier ka nahi hai")
        if c.get("status") not in OPEN:
            raise HTTPException(409, f"Challan {c['challan_no']} ka bill ban chuka hai ya woh abhi approve nahi hua")
        if not counts(c):
            raise HTTPException(409, f"Challan {c['challan_no']}: {REJECTED_CHALLAN}")
        if (c.get("challan_date") or "") > bill_date:
            raise HTTPException(409, f"Challan {c['challan_no']} bill ki tareekh ke baad ka hai; tareekh aage kariye")
    same_no = await db.bills.find_one({"company_id": cid, "party_id": party["id"], "status": {"$ne": "cancelled"},
                                       "supplier_invoice_no": {"$regex": f"^{_escape(invoice_no)}$", "$options": "i"}}, {"_id": 0, "bill_no": 1})
    if same_no:
        raise HTTPException(409, f"Is supplier ka invoice {invoice_no} pehle se {same_no['bill_no']} me darj hai")
    sites, _ = await _names(cid, [c["site_id"] for c in challans])
    challans.sort(key=lambda c: (sites.get(c["site_id"], ""), c.get("challan_date") or "", c.get("challan_no") or ""))
    group_id, size = str(uuid4()), len(challans)
    remarks = clean(body.remarks, 500, "Remarks") or None
    bills = []
    for index, challan in enumerate(challans, start=1):
        made = (await invoice_challan(challan["id"], _request(challan, body), user))["bill"]
        tag = {"invoice_group_id": group_id, "supplier_invoice_no": invoice_no, "invoice_group_index": index,
               "invoice_group_size": size, "invoice_remarks": remarks}
        await db.bills.update_one({"company_id": cid, "id": made["id"]}, {"$set": tag})
        bills.append({**made, **tag, "site_name": sites.get(challan["site_id"], "")})
    group = _summary(group_id, invoice_no, party, bill_date, bills)
    await create_audit_log(cid, "bill_invoice_group", group_id, "create", user["id"], user.get("name", ""),
                           after_data={**group, "bill_ids": [b["id"] for b in bills], "created_at": stamp()})
    return {"group": group, "bills": [serialize_doc(b) for b in bills]}


def _escape(text):
    import re
    return re.escape(text)


def _summary(group_id, invoice_no, party, bill_date, bills):
    live = [b for b in bills if b.get("status") != "cancelled"]
    return {"invoice_group_id": group_id, "supplier_invoice_no": invoice_no, "party_id": party["id"], "party_name": party.get("name", ""),
            "bill_date": bill_date, "bills": len(live), "sites": len({b["site_id"] for b in live}),
            "grand_total": money(sum(money(b.get("grand_total")) for b in live))}


async def group_view(user, group_id):
    cid = user["company_id"]
    rows = await db.bills.find({"company_id": cid, "invoice_group_id": group_id}, GROUP_BILL_FIELDS).sort("invoice_group_index", 1).to_list(MAX_CHALLANS)
    if not rows:
        raise HTTPException(404, "Invoice group nahi mila")
    allowed = site_scope(user).get("site_id", {}).get("$in")
    visible = [b for b in rows if allowed is None or b["site_id"] in allowed]
    if not visible:
        raise HTTPException(403, "Is invoice ki kisi site ki permission nahi hai")
    sites, parties = await _names(cid, [b["site_id"] for b in visible], [rows[0]["party_id"]])
    challans = {c["id"]: c for c in await db.challans.find({"company_id": cid, "id": {"$in": [b["source_challan_id"] for b in visible if b.get("source_challan_id")]}},
                                                          {"_id": 0, "id": 1, "challan_no": 1, "company_challan_no": 1, "challan_date": 1, "grand_total": 1}).to_list(MAX_CHALLANS)}
    parts = [{**b, "site_name": sites.get(b["site_id"], ""), "challan": challans.get(b.get("source_challan_id"))} for b in visible]
    party = {"id": rows[0]["party_id"], "name": parties.get(rows[0]["party_id"], "")}
    return {"group": {**_summary(group_id, rows[0].get("supplier_invoice_no"), party, rows[0]["bill_date"], visible), "hidden_bills": len(rows) - len(visible)},
            "parts": parts}
