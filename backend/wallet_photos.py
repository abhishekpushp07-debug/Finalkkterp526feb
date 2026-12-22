"""Each wallet ledger line's photo shelf: its own photos (transfer, adjustment) or those of the entry behind it."""
from deps import db
from documents.service import can

SOURCES = (("roznamcha_expenses", "expense_id"), ("expenses", "source_expense_id"), ("payments", "source_payment_id"))


def count(doc: dict) -> int:
    return len(doc.get("attachments") or [])


async def with_photos(user: dict, entries: list) -> list:
    """photos = {module, id, count}: a wallet spend, Daily Kharch or payment line shows that entry's receipts (count 0 if not yours to see)."""
    company_id = user["company_id"]
    for module, key in SOURCES:
        ids = list({e[key] for e in entries if e.get(key) and "photos" not in e})
        if not ids:
            continue
        found = {d["id"]: count(d) async for d in db[module].find({"company_id": company_id, "id": {"$in": ids}}, {"_id": 0, "id": 1, "attachments": 1})}
        for e in entries:
            if e.get(key) in found and "photos" not in e:
                e["photos"] = {"module": module, "id": e[key], "count": found[e[key]] if can(user, module, "view") else 0}
    for e in entries:
        e.setdefault("photos", {"module": "roznamcha_entries", "id": e["id"], "count": count(e)})
    return entries
