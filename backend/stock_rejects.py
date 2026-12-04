"""Phase 2.5 stock (owner 2026-12-05): the material of a final Rejected bill / challan leaves site stock (balance, value, ledgers, WP)
until the entry is corrected. If that material was already used (from the receipt's date on, site stock would no longer hold it:
issued, consumed, moved, returned), the final Reject waits ("Final Reject tab tak ruke") until that use is fixed or the entry is approved."""
from fastapi import HTTPException

from deps import db
from rejected_rule import REJECTED, counted, counting

SOURCES = {"bills": "source_bill_id", "challans": "source_challan_id"}
WAIT = ("Is {kind} ka maal site par aage use ho chuka hai ({use}). Final Reject tab tak ruka hai: "
        "pehle us maal ki entry theek kariye, ya {kind} ko Approve kariye.")
SHORT = ("Is {kind} ka maal site stock mein ab poora nahi bacha (aage use / transfer ho chuka). Final Reject tab tak ruka hai: "
         "pehle us maal ki entry theek kariye, ya {kind} ko Approve kariye.")


def kind_of(module):
    return "bill" if module == "bills" else "challan"


async def live_receipt(company_id, module, entry):
    """The stock receipt this bill / challan put into site stock, while it still counts there."""
    key = SOURCES.get(module)
    if not key or (module == "bills" and entry.get("source_challan_id")):   # a challan's bill: the material came with the challan
        return None
    row = await db.stock_transactions.find_one({"company_id": company_id, key: entry["id"]}, {"_id": 0})
    return row if row and row.get("items") and not row.get("source_rejected") else None


async def removed(company_id, document):
    """True when this bill / challan's material is already out of stock because the entry was final Rejected."""
    key = SOURCES["bills" if "bill_date" in document else "challans"]
    return bool(document.get("id") and await db.stock_transactions.find_one(
        {"company_id": company_id, key: document["id"], "source_rejected": True}, {"_id": 1}))


async def used_at(cid, row):
    """(date, entry no) where site stock after this IN row's date would fall below its quantity without it; None when it still holds."""
    from stock_periods import IN_TYPES, OUT_TYPES

    def key(line):
        return line.get("item_id"), line.get("wp_stage_id") or None, (line.get("unit") or "").strip().lower()
    need = {}
    for line in row["items"]:
        if line.get("item_id"):
            need[key(line)] = need.get(key(line), 0) + float(line.get("quantity") or 0)
    if not need:
        return None
    ids = list({k[0] for k in need})
    days = await db.stock_transactions.aggregate(counted([
        {"$match": {"company_id": cid, "site_id": row["site_id"], "items.item_id": {"$in": ids}}},
        {"$unwind": "$items"}, {"$match": {"items.item_id": {"$in": ids}}},
        {"$group": {"_id": {"item": "$items.item_id", "stage": "$items.wp_stage_id", "unit": "$items.unit", "date": "$txn_date"},
                    "net": {"$sum": {"$cond": [{"$in": ["$txn_type", IN_TYPES]}, {"$abs": "$items.quantity"},
                                               {"$cond": [{"$in": ["$txn_type", OUT_TYPES]}, {"$multiply": [-1, {"$abs": "$items.quantity"}]}, 0]}]}}}},
        {"$sort": {"_id.date": 1}}]), maxTimeMS=10000).to_list(None)
    balance = {}
    for day in days:
        k = key({"item_id": day["_id"]["item"], "wp_stage_id": day["_id"].get("stage"), "unit": day["_id"].get("unit")})
        if k not in need:
            continue
        balance[k] = round(balance.get(k, 0) + day["net"], 4)
        if day["_id"]["date"] >= row["txn_date"] and balance[k] < round(need[k], 4) - 0.0001:
            use = await db.stock_transactions.find_one(counting({"company_id": cid, "site_id": row["site_id"], "txn_type": {"$in": OUT_TYPES},
                "txn_date": day["_id"]["date"], "items.item_id": k[0]}), {"_id": 0, "txn_no": 1})
            return " ".join(filter(None, [(use or {}).get("txn_no"), day["_id"]["date"]]))
    return None


async def guard(user, module, entry, outcome):
    """Dated check: from the receipt's date on, the site's end-of-day stock must keep this receipt's quantity; where it does not,
    the material was already used (issued / consumed / moved) and the final Reject waits."""
    if outcome != REJECTED:
        return
    row = await live_receipt(user["company_id"], module, entry)
    use = row and await used_at(user["company_id"], row)
    if use:
        raise HTTPException(409, WAIT.format(kind=kind_of(module), use=use))


async def follow(user, module, entry, outcome):
    """After the final Reject: take the receipt out of site stock (the save journal undoes the Reject if stock would go below zero)."""
    if outcome != REJECTED:
        return
    cid = user["company_id"]
    row = await live_receipt(cid, module, entry)
    if not row:
        return
    from stock_receipts import apply_receipt_change
    try:
        await apply_receipt_change(cid, entry, {**entry, "line_items": []})
    except HTTPException as error:
        if error.status_code == 409:
            raise HTTPException(409, SHORT.format(kind=kind_of(module))) from error
        raise
    await db.stock_transactions.update_one({"company_id": cid, "id": row["id"]},
                                           {"$set": {"checked_status": REJECTED, "source_rejected": True}})


# A Stock entry of its own (issue / consumption / adjustment / material return): its own movement leaves site stock.
SOURCE_ROW = "Bill / challan ka stock uske bill ya challan ke saath Check hota hai; yeh row yahan alag se Check nahi hoti."
TRANSFER = "Site transfer ka stock uski transfer journey se theek hota hai (Site Transfer kholiye); yeh entry yahan Reject nahi hoti."
RETURNS = "Is issue ki wapsi (return) entry baaki hai ({ref}). Final Reject tab tak ruka hai: pehle woh return theek kariye."
ENTRY_WAIT = ("Is stock entry ka maal site par aage use ho chuka hai ({use}). Final Reject tab tak ruka hai: "
              "pehle us maal ki entry theek kariye, ya isse Approve kariye.")
ENTRY_SHORT = "Is stock entry ko hatane se site stock shunya se neeche jaata. Final Reject tab tak ruka hai: pehle aage ki entries theek kariye."


async def guard_entry(user, entry, outcome):
    if outcome not in (REJECTED, "flagged"):
        return
    # rows Checking does not list (bill / challan rows, transfer legs) cannot start a 2nd Opinion either
    if entry.get("source_bill_id") or entry.get("source_challan_id") or entry.get("txn_type") in ("bill_receive", "opening_stock"):
        raise HTTPException(409, SOURCE_ROW)
    if entry.get("transfer_id") or entry.get("txn_type") in ("transfer_out", "transfer_in"):
        raise HTTPException(409, TRANSFER)
    if outcome != REJECTED:
        return
    from stock_periods import IN_TYPES
    cid = user["company_id"]
    if entry.get("txn_type") == "consumption":
        back = await db.stock_transactions.find_one(counting({"company_id": cid, "source_consumption_id": entry["id"]}), {"_id": 0, "txn_no": 1})
        if back:
            raise HTTPException(409, RETURNS.format(ref=back.get("txn_no") or "return"))
    if entry.get("txn_type") in IN_TYPES:
        use = await used_at(cid, entry)
        if use:
            raise HTTPException(409, ENTRY_WAIT.format(use=use))


async def follow_entry(user, entry, outcome):
    """After the final Reject: undo this movement in site stock at its own recorded value (an issue comes back, an addition leaves)."""
    if outcome != REJECTED:
        return
    from stock_periods import IN_TYPES, OUT_TYPES
    from stock_service import update_stock
    kind = entry.get("txn_type")
    direction = -1 if kind in IN_TYPES else 1 if kind in OUT_TYPES else 0
    try:
        for line in entry.get("items", []) if direction else []:
            stage = line.get("stock_wp_stage_id", line.get("wp_stage_id"))
            await update_stock(user["company_id"], entry["site_id"], line.get("item_id"), line["item_name"], line.get("unit", "nos"),
                               direction * float(line.get("quantity") or 0), line.get("rate", 0), stage,
                               value_delta=direction * float(line.get("amount") or 0))
    except HTTPException as error:
        if error.status_code == 409:
            raise HTTPException(409, ENTRY_SHORT) from error
        raise
    from material_usage import post_material_use     # Work Programme material use follows the stock movement
    if kind == "consumption":
        await post_material_use(user["company_id"], entry["site_id"], entry.get("items", []), -1)
    elif kind == "return_in" and entry.get("source_consumption_id"):
        await post_material_use(user["company_id"], entry["site_id"], entry.get("items", []), 1)
