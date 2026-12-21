"""Search boxes of the lists: a field contains the typed text (any case), or the exact amount."""
import re


def contains(text: str) -> dict:
    """The field contains the text, any case."""
    return {"$regex": re.escape(text), "$options": "i"}


def matches(text: str, fields: list[str]) -> list[dict]:
    """$or parts for the text: each field containing it, plus the exact amount when it is a number."""
    pattern = contains(text)
    amount = text.replace(",", "").replace("₹", "").strip()
    exact = [{"amount": float(amount)}] if re.fullmatch(r"\d+(\.\d+)?", amount) else []
    return [{field: pattern} for field in fields] + exact


def kharch_search(text: str | None) -> dict:
    """Daily Kharch No, naam, category, wallet or remarks, or the exact amount; {} when the box is empty."""
    text = (text or "").strip()[:80]
    return {"$or": matches(text, ["expense_no", "paid_to", "description", "category", "wallet_name", "remarks"])} if text else {}
