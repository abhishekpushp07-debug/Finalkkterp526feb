"""Pipeline v4 Pocket 10: Create P2 New Deal and P2 Receipt, the website's /p2/new form and the deal page's "Add receipt" box."""
from decimal import ROUND_HALF_UP, Decimal

from p2_collection_sources import cash_choices

from .create import can, doc, field, line, register
from .kit import rupees, today

COMMISSION = [{"id": "PERCENT", "name": "Percent (%)"}, {"id": "FLAT", "name": "Flat amount"}]
MODES = [{"id": "bank", "name": "Bank"}, {"id": "upi", "name": "UPI"}, {"id": "cash", "name": "Cash"}]


def r2(x):
    return float(Decimal(str(x or 0)).quantize(Decimal("0.01"), ROUND_HALF_UP))


def commission(v):
    gross, rate = v.get("bill_amount") or 0, v.get("commission_rate_or_amount") or 0
    return r2(gross * rate / 100) if (v.get("commission_type") or "PERCENT") == "PERCENT" else r2(rate)


async def no_options(reader, user: dict, values: dict, name: str) -> list[dict]:
    return []


def deal_check(v):
    if not (v.get("bill_amount") or 0) > 0:
        return ["Bill amount must be positive"]
    if not 0 <= commission(v) <= v["bill_amount"]:
        return ["Commission must be between zero and the gross amount"]
    return []


async def deal_body(reader, user, v):
    return {"deal_date": v.get("deal_date") or today().isoformat(), "counterparty_party_id": v["counterparty_party_id"], "bill_amount": r2(v["bill_amount"]),
            "commission_type": v.get("commission_type") or "PERCENT", "commission_rate_or_amount": v.get("commission_rate_or_amount", 3.0),
            "notes": str(v.get("notes") or "")}


def deal_preview(saved, v):
    d = doc(saved, "p2_deals") or {}
    return [line("Deal number (save par yahi ya agla)", d.get("deal_no"), "text"), line("Gross deal amount", d.get("bill_amount")),
            line("Commission", d.get("commission_amount")), line("Net receivable", d.get("net_receivable_amount")),
            line("Party", d.get("counterparty_name"), "text"), line("Checking", "Unchecked", "text")]


register({
    "key": "p2-deal", "name": "P2 New Deal", "about": "Naya P2 deal: gross, commission aur net receivable.", "website": "/p2/new", "path": "/api/p2/deals",
    "right": "finance.p2.create", "module": "p2_deals",
    "fields": [field("deal_date", "Deal date", "date", True, default="today"),
               field("counterparty_party_id", "Counterparty (supplier)", "list", True, lst="parties", about="parties list, filter type = supplier"),
               field("bill_amount", "Gross deal amount", "money", True),
               field("commission_type", "Commission type", "choice", True, choices=COMMISSION, default="PERCENT"),
               field("commission_rate_or_amount", "Rate (%) / Amount", "number", True, default=3),
               field("notes", "Notes", "text")],
    "options": no_options, "check": deal_check, "build": deal_body, "preview": deal_preview,
    "entry": lambda r: (r["deal"]["id"], r["deal"].get("deal_no")),
})


async def receipt_options(reader, user: dict, values: dict, name: str) -> list[dict]:
    """The website's own open deals and cash custody (deal page, Add receipt); a create-only person gets names only, never a deal's baaki."""
    from routers.p2 import list_deals
    if name == "wallets":
        return [{"id": w["id"], "name": f"{w['name']} · {str(w.get('wallet_type') or '').title()}"} for w in (await cash_choices(user)).get("wallets") or []]
    rows = (await list_deals(status="OPEN", party_id=None, date_from=None, date_to=None, checked_status=None, page=1, limit=200, user=user))["deals"]
    sees = can(user, "finance.p2.view")
    return [{"id": d["id"], "name": f"{d.get('deal_no')} · {d.get('counterparty_name') or ''}" + (f" · baaki {rupees(d.get('pending_amount') or 0)}" if sees else ""),
             "pending": d.get("pending_amount") if sees else None} for d in rows]


def receipt_check(v):
    if not (v.get("amount_received") or 0) > 0:
        return ["Amount required"]
    mode = v.get("mode") or "bank"
    if mode != "cash" and not v.get("bank_account_id"):
        return ["Select the receiving bank account"]
    if mode == "cash" and not v.get("cash_wallet_id"):
        return ["Select the actual receiving cash custody"]
    return []


async def receipt_body(reader, user, v):
    v["_sees_dues"] = can(user, "finance.p2.view")   # Jaanch shows the deal's baaki only to whom the website shows it
    mode = v.get("mode") or "bank"
    return {"p2_deal_id": v["p2_deal_id"], "receipt_date": v.get("receipt_date") or today().isoformat(), "amount_received": r2(v["amount_received"]),
            "mode": mode, "bank_account_id": None if mode == "cash" else v["bank_account_id"], "cash_wallet_id": v["cash_wallet_id"] if mode == "cash" else None,
            "reference_no": str(v.get("reference_no") or ""), "remarks": str(v.get("remarks") or "")}


def receipt_preview(saved, v):
    r = doc(saved, "p2_receipts") or {}
    deal = next((s["after"] for s in saved if s["collection"] == "p2_deals" and s["before"] and s["after"]), {})
    dues = [line("Deal me ab baaki", deal.get("pending_amount")), *([line("Zyada mila", deal["over_received_amount"])] if deal.get("over_received_amount") else [])]
    return [line("Receipt number (save par yahi ya agla)", r.get("receipt_no"), "text"), line("Mila", r.get("amount_received")),
            line("Deal", deal.get("deal_no"), "text"), *(dues if v.get("_sees_dues") else []),
            line("Deal ki halat", deal.get("status"), "text"), line("Checking", "Unchecked", "text")]


register({
    "key": "p2-receipt", "name": "P2 Receipt", "about": "Chalu P2 deal par aaya paisa.", "website": "/p2/{deal} → Add receipt", "path": "/api/p2/receipts",
    "right": "finance.p2.create", "module": "p2_receipts",
    "fields": [field("p2_deal_id", "P2 deal", "option", True, option="deals"), field("receipt_date", "Receipt date", "date", True, default="today"),
               field("amount_received", "Amount received", "money", True), field("mode", "Mode", "choice", True, choices=MODES, default="bank"),
               field("bank_account_id", "Receiving bank account", "list", True, lst="bank-accounts", when={"field": "mode", "in": ["bank", "upi"]}),
               field("cash_wallet_id", "Cash kiske paas aaya", "option", True, option="wallets", when={"field": "mode", "in": ["cash"]}),
               field("reference_no", "Reference no", "text"), field("remarks", "Remarks", "text")],
    "options": receipt_options, "check": receipt_check, "build": receipt_body, "preview": receipt_preview,
    "entry": lambda r: (r["receipt"]["id"], r["receipt"].get("receipt_no")),
})
