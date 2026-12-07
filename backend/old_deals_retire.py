"""C7 (owner 2026-12-07): the old "Deals" (labour_deals, the Old Deals tab) go away: "remove the tab and cancel their bills;
remove all deals, only testing is going on". One Owner / Super Admin action per company, with a reason. Nothing is hard-deleted:
- their kist / part bills become final Rejected (count nowhere: no total, ledger, due, report), visible with the reason;
- a Fixed part's Rs 0 record entry is cancelled; any other entry under a part leaves the part and joins the contractor's automatic
  deal at the site (rate list, amount unchanged; "Fix deals"), keeping the old part's name;
- the deal itself is marked deleted (history + History log keep everything)."""
from fastapi import HTTPException

from deps import create_audit_log, db
from labour_deals import need_boss, reason_of
from labour_register import DEAL_KEYS, stamp

ALIVE = {"status": {"$ne": "deleted"}}


async def what(cid):
    deals = await db.labour_deals.find({"company_id": cid, **ALIVE}, {"_id": 0, "id": 1}).to_list(5000)
    ids = [d["id"] for d in deals]
    bills = await db.bills.count_documents({"company_id": cid, "deal_id": {"$in": ids}, "deal_part_id": {"$nin": [None, ""]}, "checked_status": {"$ne": "rejected"}}) if ids else 0
    entries = await db.labour_register.count_documents({"company_id": cid, "deal_id": {"$in": ids}, "deal_part_id": {"$nin": [None, ""]}}) if ids else 0
    return ids, {"deals": len(ids), "bills": bills, "entries": entries}


async def preview(user):
    need_boss(user)
    return (await what(user["company_id"]))[1]


async def retire(user, reason_text):
    need_boss(user)
    reason = reason_of(reason_text)
    cid, now, name = user["company_id"], stamp(), user.get("name", "")
    ids, counts = await what(cid)
    if not ids:
        raise HTTPException(409, "Koi purana deal nahi bacha")
    note = f"Purana deal hataya (Old Deals band): {reason}"
    async for b in db.bills.find({"company_id": cid, "deal_id": {"$in": ids}, "deal_part_id": {"$nin": [None, ""]}, "checked_status": {"$ne": "rejected"}}, {"_id": 0}):
        fields = {"checked_status": "rejected", "checked_by": user["id"], "checked_at": now, "checker_comment": note, "old_deal_retired": True, "updated_at": now}
        await db.bills.update_one({"company_id": cid, "id": b["id"], "checked_status": b.get("checked_status")}, {"$set": fields})
        await create_audit_log(cid, "bill", b["id"], "update", user["id"], name, before_data=b, after_data={**b, **fields})
    from sc_deals import auto_deal, happened
    async for e in db.labour_register.find({"company_id": cid, "deal_id": {"$in": ids}, "deal_part_id": {"$nin": [None, ""]}}, {"_id": 0}):
        old = {"deal_id": e.get("deal_id"), "part_id": e.get("deal_part_id"), "part_name": e.get("deal_part_name"), "method": e.get("deal_method")}
        change = {"$set": {"old_deal_part": old, "updated_at": now}, "$unset": {k: "" for k in DEAL_KEYS}}
        if e.get("fixed_deal") and e.get("status") == "active":       # Rs 0 record of a Fixed part: nothing left to count
            change["$set"].update(status="cancelled", cancel_reason=note, cancelled_at=now, cancelled_by=user["id"], cancelled_by_name=name)
        elif e.get("status") == "active":
            site, party = {"id": e["site_id"], "name": e.get("site_name")}, {"id": e["party_id"], "name": e.get("party_name")}
            change["$set"]["sc_deal_id"] = (await auto_deal(cid, site, party, happened(user, "Deal bana apne aap (purane deal ki entry)", reason)))["id"]
        await db.labour_register.update_one({"company_id": cid, "id": e["id"]}, change)
        await create_audit_log(cid, "labour_register", e["id"], "update", user["id"], name, before_data=e, after_data={**e, **change["$set"], "removed": list(DEAL_KEYS)})
    for deal_id in ids:
        event = {"at": now, "by": user["id"], "by_name": name, "action": "Deal delete (Old Deals band)", "reason": reason}
        await db.labour_deals.update_one({"company_id": cid, "id": deal_id}, {"$set": {"status": "deleted", "deleted_at": now, "deleted_by": user["id"],
                                                                                    "deleted_by_name": name, "delete_reason": reason}, "$push": {"history": event}})
        await create_audit_log(cid, "labour_deal", deal_id, "delete", user["id"], name, after_data={"status": "deleted", "reason": reason})
    return {"message": f"{counts['deals']} purane deal hataye · {counts['bills']} bill Rejected (kahin nahi gine jayenge) · {counts['entries']} entry deal se alag",
            **counts}
