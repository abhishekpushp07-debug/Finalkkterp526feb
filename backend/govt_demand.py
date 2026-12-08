"""Phase 2.6 Govt (owner 2026-12-07, Kharcha ka Ek Niyam M6): a govt demand is itself the bill — tareekh, site, kis cheez ka
(Royalty / Labour cess / Fees, License / Penalty / Stamp duty / EMD, Security / Doosra), demand ya challan no, rakam, aakhri tareekh.
Kharcha is the payment (EMD / security too). When royalty or labour cess was already cut from a govt receipt of the site, the form
reminds, so the same amount is not written again."""
from datetime import date, timedelta

from fastapi import HTTPException

import direct_bills as dbl
import usage_register as ur
from agreements import amounts, money_in
from deps import db
from labour_register import clean, today, valid_date
from supplier_settlement import money

SOURCE = "govt_demand"
KINDS = {"royalty": "Royalty", "labour_cess": "Labour cess", "fees_license": "Fees / License", "penalty": "Penalty",
         "stamp_duty": "Stamp duty", "emd_security": "EMD / Security", "other": "Doosra"}
RECEIPT_PART = {"royalty": ("seigniorage_fee", "Seigniorage / royalty"), "labour_cess": ("labour_cess", "Labour cess")}
LOOK_BACK_DAYS = 400
GOVT = ur.Book(key="govt_demand", model="govt", prefix="GD", name="Govt Demand", who="Govt vibhag", one="demand",
               lines_hint="", ref="govt", extra=dbl.no_extra)


async def receipt_check(cid, site_id, kind, amount=None, day=None):
    """Royalty / labour cess already cut from this site's govt receipts (last ~13 months): reminders, not a block."""
    part = RECEIPT_PART.get(kind)
    if not part or not site_id:
        return []
    field, label = part
    since = (date.fromisoformat(day or today()) - timedelta(days=LOOK_BACK_DAYS)).isoformat()
    rows = await db.govt_receipts.find({"company_id": cid, "site_id": site_id, field: {"$gt": 0}, "receipt_date": {"$gte": since},
                                        "checked_status": {"$ne": "rejected"}, "record_type": {"$in": [None, "original"]}},
                                       {"_id": 0, "id": 1, "receipt_no": 1, "receipt_date": 1, field: 1}).sort("receipt_date", -1).to_list(10)
    gone = set(await db.govt_receipts.distinct("source_receipt_id", {"company_id": cid, "record_type": "receipt_reversal",
                                                                    "source_receipt_id": {"$in": [r["id"] for r in rows]}})) if rows else set()
    out = []
    for r in [r for r in rows if r["id"] not in gone][:5]:
        same = amount is not None and abs(float(r[field]) - float(amount)) < 0.005
        out.append(f"{'Wahi rakam! ' if same else ''}Receipt {r.get('receipt_no') or ''} ({r['receipt_date']}) me {label} ₹{money(r[field]):,.2f} "
                   f"pehle hi kata hai. Agar yeh wahi hai to demand dobara mat likhiye.")
    return out


def real_day(value, what):
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError:
        raise HTTPException(400, f"{what} sahi nahi hai") from None


async def fields(user, body):
    day = valid_date(body.entry_date)
    party, site = await dbl.party_and_site(GOVT, user, body)
    if body.kind not in KINDS:
        raise HTTPException(400, "Kis cheez ka: Royalty, Labour cess, Fees / License, Penalty, Stamp duty, EMD / Security ya Doosra")
    due = real_day(body.due_date, "Aakhri tareekh") if body.due_date else day
    if due < day:
        raise HTTPException(400, "Aakhri tareekh demand ki tareekh se pehle nahi")
    detail = clean(body.detail, 120, "Kis cheez ka (detail)")
    if body.kind == "other" and not detail:
        raise HTTPException(400, "Doosra: kis cheez ka hai, likhiye")
    no = clean(body.demand_no, 40, "Demand / challan no")
    label = " · ".join(x for x in (KINDS[body.kind], detail, no) if x)
    head = {"bill_date": day, "due_date": due, "physical_receipt_date": day, "site_id": site["id"], "project_id": site.get("project_id"),
            "party_id": party["id"], "party_type": party["party_type"], "govt_kind": body.kind, "govt_kind_label": KINDS[body.kind],
            "govt_detail": detail, "govt_demand_no": no or None, "remarks": clean(body.remarks, 500, "Remarks")}
    return head, amounts(money_in(body.amount, "Demand ki rakam"), 0.0, label, "demand", "Govt demand")


async def with_warnings(user, entry):
    return {**entry, "warnings": await receipt_check(user["company_id"], entry["site_id"], entry["govt_kind"], entry["subtotal"], entry["bill_date"])}


async def create(user, body):
    dbl.can_write(GOVT, user, "create")
    return await with_warnings(user, await dbl.create(GOVT, SOURCE, user, *await fields(user, body)))


async def load(user, bill_id):
    return await dbl.load(user, SOURCE, bill_id)


async def edit(user, bill_id, body):
    dbl.can_write(GOVT, user, "edit")
    before = await dbl.own(user, SOURCE, bill_id)
    reason = ur.reason_of(body.reason)
    return await with_warnings(user, await dbl.edit(GOVT, SOURCE, user, before, *await fields(user, body), reason))


async def listing(user, date_from=None, date_to=None, site_ids=None, party_id=None, kind=None):
    rows = await dbl.find(user, SOURCE, date_from, date_to, site_ids, party_id)
    if kind:
        rows = [r for r in rows if r.get("govt_kind") == kind]
    live = [r for r in rows if r.get("checked_status") != "rejected"]
    by_kind = {k: money(sum(r["grand_total"] for r in live if r.get("govt_kind") == k)) for k in KINDS}
    return {"entries": rows, "kinds": KINDS,
            "totals": {"entries": len(rows), "amount": money(sum(r["grand_total"] for r in live)), "by_kind": {k: v for k, v in by_kind.items() if v}}}
