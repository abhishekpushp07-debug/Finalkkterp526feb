"""Pipeline v4 Pocket 8: Create Daily Kharch, the website form's own boxes, rules and words (/expenses/new, DailyKharchForm)."""
from daily_kharch import form_options

from .create import can, doc, field, line, register
from .kit import rupees, today


def amount_ok(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0


# ── Daily Kharch: Kiske wallet se → Naam → Site → Category → Rakam → Remarks (DailyKharchForm) ──

async def kharch_options(reader, user: dict, values: dict, name: str) -> list[dict]:
    """The website form's own lists; a create-only person (no Daily Kharch view) gets names only, never a balance."""
    data = await form_options(user)
    if name == "wallets":
        sees = can(user, "finance.expense.view")
        rows = [{**w, "balance": w.get("balance") if sees else None} for w in data.get("wallets") or []]
        return [{"id": w["id"], "name": w["name"], "type": w.get("wallet_type"), "balance": w["balance"],
                 "text": f"{w['name']} · {w.get('wallet_type', '').title()}" + (f" · {rupees(w['balance'])}" if w["balance"] is not None else "")}
                for w in rows]
    return [{"id": c["id"], "name": c["name"]} for c in data.get("categories") or [] if c.get("status", "active") == "active"]


def kharch_check(v):
    errors = []
    if not str(v.get("paid_to") or "").strip():
        errors.append("Naam likhiye: kisko diya / kis cheez par kharch hua")
    if not amount_ok(v.get("amount")):
        errors.append("Sahi rakam likhiye")
    if not str(v.get("remarks") or "").strip():
        errors.append("Remarks likhiye: kya aur kyun")
    return errors


async def kharch_body(reader, user, v):
    categories = {c["id"]: c["name"] for c in await kharch_options(reader, user, v, "categories")}
    wallet = next((w for w in await kharch_options(reader, user, v, "wallets") if w["id"] == v["wallet_id"]), {})
    v["_sees_balance"] = wallet.get("balance") is not None   # the website shows this wallet's balance to this person
    paid_to = str(v["paid_to"]).strip()
    return {"expense_date": v.get("expense_date") or today().isoformat(), "site_id": v["site_id"], "wallet_id": v["wallet_id"], "paid_to": paid_to,
            "kharch_category_id": v["kharch_category_id"], "category": categories.get(v["kharch_category_id"], ""), "description": paid_to,
            "amount": float(v["amount"]), "remarks": str(v["remarks"]).strip(), "is_cash": True, "bank_account_id": None, "party_id": None, "equipment_id": None}


def kharch_preview(saved, v):
    e = doc(saved, "expenses") or {}
    wallet = next((s["after"] for s in saved if s["collection"] == "roznamcha_wallets" and s["before"] and s["after"]), None)
    out = [line("Entry number (save par yahi ya agla)", e.get("expense_no"), "text"), line("Rakam", e.get("amount")), line("Category", e.get("category"), "text"),
           line("Kisko", e.get("paid_to"), "text"), line("Wallet", e.get("wallet_name"), "text"), line("Checking", "Unchecked", "text")]
    if wallet and wallet.get("current_balance") is not None and v.get("_sees_balance"):
        out.insert(2, line("Wallet me bachega", wallet["current_balance"]))
    return out


register({
    "key": "daily-kharch", "name": "Daily Kharch", "about": "Wallet se roz ka kharcha.", "website": "/expenses/new", "path": "/api/expenses",
    "right": "finance.expense.create", "module": "expenses",
    "fields": [field("wallet_id", "Kiske wallet se", "option", True, option="wallets", about="Sirf staff / site wallet; bank ya Factory Cash se nahi."),
               field("paid_to", "Naam (kisko diya / kis cheez par)", "text", True), field("site_id", "Site", "list", True, lst="sites"),
               field("kharch_category_id", "Kharch category", "option", True, option="categories"), field("amount", "Rakam", "money", True),
               field("expense_date", "Tareekh", "date", default="today"), field("remarks", "Remarks (kya aur kyun)", "text", True)],
    "options": kharch_options, "check": kharch_check, "build": kharch_body, "preview": kharch_preview,
    "entry": lambda r: ((r.get("expense") or {}).get("id") or r.get("id"), (r.get("expense") or {}).get("expense_no") or r.get("expense_no")),
})
