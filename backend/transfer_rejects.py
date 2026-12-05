"""Phase 3 site transfer (owner 2026-12): a final Rejected site transfer counts nowhere. Its stock legs (dispatch out of the source,
receipts at the destination, returns to the source) leave site stock, value, stock ledgers and transfer reports, and its transit challan
is Rejected with it. If the destination already used the received material, the final Reject waits ("Final Reject tab tak ruke").
A Rejected transfer takes no journey step; Edit makes it a fresh request (approve, dispatch, receive again); its old legs stay Rejected.
The transit challan and the stock legs are decided with their transfer, never on their own."""
from collections import defaultdict

from fastapi import HTTPException

from deps import db
from material_movements import move_lines
from rejected_rule import REJECTED, counted, counting

UNDO = {"transfer_out": 1, "transfer_in": -1, "return_in": -1}   # direction that takes each leg back out of site stock
WAIT = ("Is transfer ka maal {site} par aage use ho chuka hai ({use}). Final Reject tab tak ruka hai: "
        "pehle us maal ki entry theek kariye, ya transfer ko Approve kariye.")
SHORT = "Is transfer ko hatane se site stock shunya se neeche jaata. Final Reject tab tak ruka hai: pehle aage ki entries theek kariye."
EDIT = "Yeh site transfer Rejected hai: pehle Edit karke theek kariye (nayi request banegi), phir Approve / Dispatch / Receive."
CHALLAN = "Site transfer ka transit challan uske Site Transfer ke saath Check hota hai (Site Transfer kholiye); yeh challan yahan alag se Reject nahi hota."


def refuse_rejected(transfer):
    if transfer.get("checked_status") == REJECTED:
        raise HTTPException(409, EDIT)


def transit_challan(entry):
    return entry.get("document_type") == "site_to_site" or bool(entry.get("transfer_id"))


def guard_challan(entry, outcome):
    if outcome in (REJECTED, "flagged") and transit_challan(entry):
        raise HTTPException(409, CHALLAN)


async def legs(cid, transfer_id):
    return await db.stock_transactions.find(counting({"company_id": cid, "transfer_id": transfer_id, "txn_type": {"$in": list(UNDO)}}),
                                            {"_id": 0}).sort([("txn_date", 1), ("created_at", 1)]).to_list(1000)


def _key(line):
    return line.get("item_id"), line.get("wp_stage_id") or None, (line.get("unit") or "").strip().lower()


async def used_after(cid, site_id, rows):
    """(entry no, date) where the site's end-of-day stock would fall below zero once these IN rows leave; None when it holds."""
    from stock_periods import IN_TYPES, OUT_TYPES
    taken = defaultdict(lambda: defaultdict(float))
    for row in rows:
        for line in row.get("items", []):
            if line.get("item_id"):
                taken[_key(line)][row["txn_date"]] += float(line.get("quantity") or 0)
    if not taken:
        return None
    ids = list({k[0] for k in taken})
    days = await db.stock_transactions.aggregate(counted([
        {"$match": {"company_id": cid, "site_id": site_id, "items.item_id": {"$in": ids}}},
        {"$unwind": "$items"}, {"$match": {"items.item_id": {"$in": ids}}},
        {"$group": {"_id": {"item": "$items.item_id", "stage": "$items.wp_stage_id", "unit": "$items.unit", "date": "$txn_date"},
                    "net": {"$sum": {"$cond": [{"$in": ["$txn_type", IN_TYPES]}, {"$abs": "$items.quantity"},
                                               {"$cond": [{"$in": ["$txn_type", OUT_TYPES]}, {"$multiply": [-1, {"$abs": "$items.quantity"}]}, 0]}]}}}},
        {"$sort": {"_id.date": 1}}]), maxTimeMS=10000).to_list(None)
    balance = defaultdict(float)
    for day in days:
        k = _key({"item_id": day["_id"]["item"], "wp_stage_id": day["_id"].get("stage"), "unit": day["_id"].get("unit")})
        if k not in taken:
            continue
        balance[k] = round(balance[k] + day["net"], 4)
        gone = sum(q for d, q in taken[k].items() if d <= day["_id"]["date"])
        if balance[k] < round(gone, 4) - 0.0001:
            use = await db.stock_transactions.find_one(counting({"company_id": cid, "site_id": site_id, "txn_type": {"$in": OUT_TYPES},
                "txn_date": day["_id"]["date"], "items.item_id": k[0]}), {"_id": 0, "txn_no": 1})
            return " ".join(filter(None, [(use or {}).get("txn_no"), day["_id"]["date"]]))
    return None


async def guard(user, entry, outcome):
    """Before Checking writes: the destination must still hold everything it received from this transfer, on every day since."""
    if outcome != REJECTED:
        return
    cid = user["company_id"]
    received = [row for row in await legs(cid, entry["id"]) if row["txn_type"] == "transfer_in"]
    use = received and await used_after(cid, entry["destination_site_id"], received)
    if use:
        raise HTTPException(409, WAIT.format(site=entry.get("destination_site_name") or "destination site", use=use))


async def follow(user, entry, outcome):
    """After the final Reject: every leg leaves site stock at its own recorded value (dispatch back to the source first), the legs and
    the transit challan are Rejected with the transfer (the save journal undoes the Reject if stock would go below zero)."""
    if outcome != REJECTED:
        return
    cid = user["company_id"]
    rows = await legs(cid, entry["id"])
    try:
        for row in sorted(rows, key=lambda r: UNDO[r["txn_type"]] < 0):
            await move_lines(user, row["site_id"], row.get("items", []), UNDO[row["txn_type"]])
    except HTTPException as error:
        if error.status_code == 409:
            raise HTTPException(409, SHORT) from error
        raise
    mark = {"$set": {"checked_status": REJECTED, "source_rejected": True}}
    if rows:
        await db.stock_transactions.update_many({"company_id": cid, "id": {"$in": [r["id"] for r in rows]}}, mark)
    if entry.get("challan_id"):
        await db.challans.update_one({"company_id": cid, "id": entry["challan_id"]}, mark)
