"""List filters of the Bills and Payments lists: several types at once, and the Payments search box."""
import re

from deps import db


def one_or_many(value: str) -> str | dict:
    """'a' -> 'a'; 'a,b' -> {'$in': ['a', 'b']} (a multi-select sends its picks comma-separated)."""
    picks = [v.strip() for v in value.split(",") if v.strip()]
    return picks[0] if len(picks) == 1 else {"$in": picks}


async def payment_search(company_id: str, text: str | None) -> dict:
    """Payment No, reference (UTR / cheque), remarks, party name or the exact amount; {} when the box is empty."""
    text = (text or "").strip()[:80]
    if not text:
        return {}
    pattern = {"$regex": re.escape(text), "$options": "i"}
    ors = [{"payment_no": pattern}, {"reference_no": pattern}, {"remarks": pattern}]
    parties = await db.parties.find({"company_id": company_id, "name": pattern}, {"_id": 0, "id": 1}).limit(500).to_list(500)
    if parties:
        ors.append({"party_id": {"$in": [p["id"] for p in parties]}})
    amount = text.replace(",", "").replace("₹", "").strip()
    if re.fullmatch(r"\d+(\.\d+)?", amount):
        ors.append({"amount": float(amount)})
    return {"$or": ors}
