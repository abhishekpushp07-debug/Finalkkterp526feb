"""Phase 2 wallet cash (owner choice 2026-12-05): the cash of a final Rejected cash entry (cash payment, Daily Kharch, cash expense)
is back in its wallet. Its wallet line stays in the wallet book, marked "Rejected: cash wapas", and counts in no wallet balance or
cash book until the entry is corrected: Edit sends it to Checking again and its cash goes out again (only if the wallet has it)."""
from datetime import datetime, timezone

from deps import create_audit_log, db
from rejected_rule import REJECTED

FLAG = "source_rejected"
LIVE = {FLAG: {"$ne": True}}
LINKS = {"payments": "source_payment_id", "expenses": "source_expense_id", "roznamcha_expenses": "expense_id", "p2_receipts": "source_receipt_id",
         "loan_disbursements_v2": "source_loan_disbursement_id"}
# a wallet line's amount as the wallet counts it
AMOUNT = {"$cond": [{"$eq": [f"${FLAG}", True]}, 0, "$amount"]}


def live(query):
    return {**query, **LIVE}


def stamp():
    return datetime.now(timezone.utc).isoformat()


async def wallet_of(cid, leg):
    return await db.roznamcha_wallets.find_one({"company_id": cid, "id": leg["wallet_id"]}, {"_id": 0})


async def guard(user, module, entry, outcome):
    """Before a final Reject: a rejected reverse takes back the cash it had put back, so that cash must still be in the wallet."""
    if outcome != REJECTED or module not in LINKS:
        return
    from daily_kharch import wallet_cash
    cid = user["company_id"]
    for leg in await db.roznamcha_entries.find(live({"company_id": cid, LINKS[module]: entry["id"], "entry_type": "CREDIT"}), {"_id": 0}).to_list(None):
        await wallet_cash(user, await wallet_of(cid, leg), leg["amount"], leg["entry_date"])


async def follow(user, module, entry, outcome):
    """After a final Reject: the entry's wallet lines stop counting (its cash is back in the wallet; a reverse's cash goes out again)."""
    if outcome != REJECTED or module not in LINKS:
        return
    from factory_cash import refresh_balance
    cid = user["company_id"]
    legs = await db.roznamcha_entries.find(live({"company_id": cid, LINKS[module]: entry["id"]}), {"_id": 0}).to_list(None)
    for leg in legs:
        await db.roznamcha_entries.update_one({"company_id": cid, "id": leg["id"]}, {"$set": {FLAG: True, "updated_at": stamp()}})
        await create_audit_log(cid, "roznamcha_cash_payment", leg["id"], "rejected_cash_back", user["id"], user.get("name", ""),
                               before_data=leg, after_data={FLAG: True})
    for wallet_id in {leg["wallet_id"] for leg in legs}:
        await refresh_balance(cid, wallet_id)


async def fix_kharch(user, before, after):
    """A Rejected Daily Kharch corrected in full: its wallet line takes the new rakam / tareekh / wallet and counts again
    (the form already checked the wallet holds it)."""
    from factory_cash import refresh_balance
    cid = user["company_id"]
    leg = await db.roznamcha_entries.find_one({"company_id": cid, "source_expense_id": before["id"], "sub_type": "CASH_PAYMENT"}, {"_id": 0})
    if not leg:
        return
    wallet = await db.roznamcha_wallets.find_one({"company_id": cid, "id": after["wallet_id"]}, {"_id": 0})
    change = {"amount": after["amount"], "entry_date": after["expense_date"], "wallet_id": wallet["id"], "wallet_name": wallet["name"],
              "wallet_type": wallet["wallet_type"], "site_id": wallet.get("site_id"), "source_site_id": after.get("site_id"), "updated_at": stamp()}
    await db.roznamcha_entries.update_one({"company_id": cid, "id": leg["id"]}, {"$set": change, "$unset": {FLAG: ""}})
    await create_audit_log(cid, "roznamcha_cash_payment", leg["id"], "rejected_kharch_fixed", user["id"], user.get("name", ""),
                           before_data=leg, after_data=change)
    for wallet_id in {leg["wallet_id"], wallet["id"]}:
        await refresh_balance(cid, wallet_id)
