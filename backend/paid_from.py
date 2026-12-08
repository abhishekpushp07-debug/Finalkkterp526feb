"""'Kis bank se' for payment rows: bank name + a/c last 4, or Cash — wallet name."""
from deps import db

BANK_FIELDS = {"_id": 0, "id": 1, "bank_name": 1, "name": 1, "account_no": 1}
PAY_FIELDS = {"_id": 0, "id": 1, "is_cash": 1, "bank_account_id": 1, "cash_wallet_id": 1, "wallet_name": 1}


def _text(pay: dict, banks: dict[str, dict], wallets: dict[str, str]) -> str:
    if pay.get("is_cash"):
        return " — ".join(filter(None, ["Cash", wallets.get(pay.get("cash_wallet_id")) or pay.get("wallet_name")]))
    bank = banks.get(pay.get("bank_account_id")) or {}
    last4 = str(bank.get("account_no") or "")[-4:]
    return " · ".join(filter(None, [bank.get("bank_name") or bank.get("name"), last4 and f"a/c ••{last4}"]))


async def paid_from_map(company_id: str, payment_ids: list[str]) -> dict[str, str]:
    """payment id -> 'Kis bank se' text, in three reads whatever the number of payments."""
    pays = await db.payments.find({"company_id": company_id, "id": {"$in": payment_ids}}, PAY_FIELDS).to_list(None)
    bank_ids = list({p["bank_account_id"] for p in pays if p.get("bank_account_id")})
    wallet_ids = list({p["cash_wallet_id"] for p in pays if p.get("cash_wallet_id")})
    banks = {b["id"]: b for b in await db.bank_accounts.find({"company_id": company_id, "id": {"$in": bank_ids}}, BANK_FIELDS).to_list(None)}
    wallets = {w["id"]: w["name"] for w in await db.roznamcha_wallets.find({"company_id": company_id, "id": {"$in": wallet_ids}}, {"_id": 0, "id": 1, "name": 1}).to_list(None)}
    return {p["id"]: text for p in pays if (text := _text(p, banks, wallets))}


async def add_paid_from(company_id: str, ledger: dict) -> dict:
    """Each ledger row made by a payment gets 'paid_from'; nothing else changes."""
    rows = [e for e in ledger.get("entries") or [] if e.get("entity_type") == "payment" and e.get("entity_id")]
    names = await paid_from_map(company_id, list({e["entity_id"] for e in rows}))
    for entry in rows:
        if entry["entity_id"] in names:
            entry["paid_from"] = names[entry["entity_id"]]
    return ledger
