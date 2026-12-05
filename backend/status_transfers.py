"""Current Status transfer value: counted when the destination receives, same value on both sites."""
from collections import defaultdict
from deps import db
from rejected_rule import COUNTS
from supplier_settlement import money


def _value(items):
    total = 0.0
    for line in items or []:
        amount = line.get("amount")
        if amount is None and line.get("rate") is not None:
            amount = (line.get("quantity") or 0) * line["rate"]
        total += amount or 0
    return money(total)


async def transfer_components(company_id, start, end, site_ids):
    selected = list(site_ids or [])
    if not selected:
        return {}, []
    docs = await db.stock_transactions.aggregate([
        {"$match": {"company_id": company_id, "txn_type": "transfer_in", "txn_date": {"$gte": start, "$lte": end},
                    "transfer_id": {"$nin": [None, ""]}, "is_deleted": {"$ne": True}}}, {"$match": COUNTS},
        {"$lookup": {"from": "site_transfers_v2", "let": {"t": "$transfer_id"}, "pipeline": [
            {"$match": {"company_id": company_id, "$expr": {"$eq": ["$id", "$$t"]}}}, {"$match": COUNTS},
            {"$project": {"_id": 0, "transfer_no": 1, "source_site_id": 1, "destination_site_id": 1}}], "as": "transfer"}},
        {"$unwind": "$transfer"},
        {"$match": {"$or": [{"transfer.source_site_id": {"$in": selected}}, {"transfer.destination_site_id": {"$in": selected}}]}},
        {"$project": {"_id": 0, "id": 1, "txn_date": 1, "transfer_id": 1, "transfer": 1, "items": 1}},
    ]).to_list(None)
    by_site = defaultdict(lambda: {"sent": 0.0, "received": 0.0, "count": 0})
    rows = []
    for doc in sorted(docs, key=lambda d: (d["txn_date"], d["id"])):
        value, t = _value(doc.get("items")), doc["transfer"]
        for side, site_id, sign in (("sent", t.get("source_site_id"), 1), ("received", t.get("destination_site_id"), -1)):
            if site_id not in selected:
                continue
            by_site[site_id][side] += value
            by_site[site_id]["count"] += 1
            rows.append({"source_id": doc["id"], "transfer_id": doc["transfer_id"], "ref": t.get("transfer_no", ""),
                         "date": doc["txn_date"], "site_id": site_id, "side": side,
                         "from_site_id": t.get("source_site_id"), "to_site_id": t.get("destination_site_id"),
                         "amount": money(sign * value)})
    for values in by_site.values():
        values["sent"], values["received"] = money(values["sent"]), money(values["received"])
    return dict(by_site), rows
