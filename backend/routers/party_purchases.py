"""Party-wise purchased material: what each party supplied, per material and site, with every challan / bill behind it."""
from typing import Optional

from fastapi import APIRouter, Depends

from deps import db, get_current_user
from transaction_queries import site_scope
from rejected_rule import counting

router = APIRouter(prefix="/api/wp-reports", tags=["WP Reports - Party Purchases"])

# The same stock receipts Real Stock Status counts as "bought": one receipt per delivery, so a challan billed later is never counted twice.
RECEIPTS = {"grn_receive": "challan", "bill_receive": "bill"}
BASIS = ("Purchased material = material received at site through a challan or a bill, on its receipt date. "
         "A challan that is billed later is counted once. Value = quantity x rate of the receipt.")
FIELDS = {"_id": 0, "id": 1, "site_id": 1, "party_id": 1, "txn_type": 1, "txn_date": 1, "txn_no": 1, "source_challan_id": 1, "source_bill_id": 1,
          "items.item_id": 1, "items.item_name": 1, "items.unit": 1, "items.quantity": 1, "items.rate": 1}


def split(value):
    return [part.strip() for part in (value or "").split(",") if part.strip()]


async def names(collection, company_id, ids):
    ids = [i for i in ids if i]
    if not ids:
        return {}
    return {d["id"]: d.get("name", "") async for d in db[collection].find({"company_id": company_id, "id": {"$in": ids}}, {"_id": 0, "id": 1, "name": 1})}


async def fill_missing_party(company_id, rows):
    """An old receipt saved without its party takes the party of its own challan / bill."""
    for key, collection in (("source_challan_id", "challans"), ("source_bill_id", "bills")):
        ids = [r[key] for r in rows if not r.get("party_id") and r.get(key)]
        if not ids:
            continue
        found = {d["id"]: d.get("party_id") async for d in db[collection].find({"company_id": company_id, "id": {"$in": ids}}, {"_id": 0, "id": 1, "party_id": 1})}
        for r in rows:
            if not r.get("party_id") and r.get(key) in found:
                r["party_id"] = found[r[key]]


async def receipts(user, site_ids, date_from, date_to):
    query = {"company_id": user["company_id"], "txn_type": {"$in": list(RECEIPTS)}, **site_scope(user, site_ids or None)}
    if date_from:
        query["txn_date"] = {"$gte": date_from}
    if date_to:
        query.setdefault("txn_date", {})["$lte"] = date_to
    rows = await db.stock_transactions.find(counting(query), FIELDS).to_list(None)
    await fill_missing_party(user["company_id"], rows)
    return rows


def lines(row):
    """(item id, item name, unit, quantity, value) of every line that brought material."""
    for line in row.get("items") or []:
        quantity = abs(line.get("quantity") or 0)
        if quantity:
            yield line.get("item_id") or "", line.get("item_name") or line.get("item_id") or "", line.get("unit") or "nos", quantity, quantity * (line.get("rate") or 0)


async def only_names(company_id, ids):
    """Names that identify a picked item by themselves (no other item has that name): only an old line without an item id is matched by name."""
    if not ids:
        return set()
    seen = {}
    async for d in db.items.find({"company_id": company_id}, {"_id": 0, "id": 1, "name": 1}):
        name = (d.get("name") or "").strip().lower()
        seen.setdefault(name, set()).add(d["id"])
    return {name for name, owners in seen.items() if name and len(owners) == 1 and owners & ids}


@router.get("/party-purchases")
async def party_purchases(site_ids: Optional[str] = None, item_ids: Optional[str] = None, date_from: Optional[str] = None,
                          date_to: Optional[str] = None, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    rows = await receipts(user, site_ids, date_from, date_to)
    wanted_ids = set(split(item_ids))
    wanted_names = await only_names(cid, wanted_ids)
    parties, all_docs, grand = {}, set(), 0.0
    for row in rows:
        for item_id, name, unit, quantity, value in lines(row):
            if wanted_ids and not (item_id in wanted_ids if item_id else name.strip().lower() in wanted_names):
                continue
            party = parties.setdefault(row.get("party_id") or "", {"items": {}, "docs": set(), "value": 0.0})
            item = party["items"].setdefault((name, unit), {"qty": 0.0, "value": 0.0, "docs": set(), "sites": {}})
            site = item["sites"].setdefault(row.get("site_id") or "", [0.0, 0.0])
            item["qty"] += quantity; item["value"] += value; site[0] += quantity; site[1] += value
            party["value"] += value; grand += value
            for bucket in (item["docs"], party["docs"], all_docs):
                bucket.add(row["id"])
    site_names = await names("sites", cid, {sid for p in parties.values() for i in p["items"].values() for sid in i["sites"]})
    party_names = await names("parties", cid, parties)
    out = []
    for party_id, party in parties.items():
        items = [{"item": name, "unit": unit, "qty": round(i["qty"], 3), "value": round(i["value"], 2), "doc_count": len(i["docs"]),
                  "sites": sorted(({"site_id": sid, "site": site_names.get(sid) or "Unassigned", "qty": round(q, 3), "value": round(v, 2)}
                                   for sid, (q, v) in i["sites"].items()), key=lambda s: s["site"])}
                 for (name, unit), i in sorted(party["items"].items(), key=lambda kv: -kv[1]["value"])]
        out.append({"party_id": party_id, "party_name": party_names.get(party_id) or "Party not recorded", "total_value": round(party["value"], 2),
                    "item_count": len(items), "doc_count": len(party["docs"]),
                    "sites": sorted({s["site"] for i in items for s in i["sites"]}), "items": items})
    out.sort(key=lambda p: (-p["total_value"], p["party_name"]))
    return {"report_name": "Party-wise Purchased Material", "basis": BASIS, "parties": out, "party_count": len(out),
            "doc_count": len(all_docs), "total_value": round(grand, 2),
            "filters_applied": {"site_ids": split(site_ids), "item_ids": sorted(wanted_ids), "date_from": date_from, "date_to": date_to}}


@router.get("/party-purchases/documents")
async def party_purchase_documents(item: str, unit: str = "nos", party_id: str = "", site_ids: Optional[str] = None, item_ids: Optional[str] = None,
                                   date_from: Optional[str] = None, date_to: Optional[str] = None, user: dict = Depends(get_current_user)):
    """Every challan / bill behind one party + material line of the summary (with an Items filter: only the very items picked)."""
    rows = [r for r in await receipts(user, site_ids, date_from, date_to) if (r.get("party_id") or "") == party_id]
    wanted_ids = set(split(item_ids))
    wanted_names = await only_names(user["company_id"], wanted_ids)

    def picked_lines(row):
        for line in lines(row):
            if not wanted_ids or (line[0] in wanted_ids if line[0] else line[1].strip().lower() in wanted_names):
                yield line
    site_names = await names("sites", user["company_id"], {r.get("site_id") for r in rows})
    documents, total_qty, total_value = [], 0.0, 0.0
    for row in rows:
        quantity = sum(q for _, name, u, q, _ in picked_lines(row) if name == item and u == unit)
        value = sum(v for _, name, u, _, v in picked_lines(row) if name == item and u == unit)
        if not quantity:
            continue
        source = RECEIPTS[row["txn_type"]]
        total_qty += quantity; total_value += value
        documents.append({"source": source, "source_id": row.get(f"source_{source}_id") or "", "doc_no": row.get("txn_no") or "",
                          "date": row.get("txn_date") or "", "site": site_names.get(row.get("site_id")) or "Unassigned",
                          "qty": round(quantity, 3), "unit": unit, "rate": round(value / quantity, 2), "value": round(value, 2)})
    documents.sort(key=lambda d: (d["date"], d["doc_no"]), reverse=True)
    return {"item": item, "unit": unit, "party_id": party_id, "documents": documents, "doc_count": len(documents),
            "total_qty": round(total_qty, 3), "total_value": round(total_value, 2)}
