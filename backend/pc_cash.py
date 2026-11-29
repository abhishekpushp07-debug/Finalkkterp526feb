"""Owner rule 2026-11-25: every new PC entry is paid from the Factory Cash Wallet. Older PC entries stay records only.
The wallet mirrors the counted PC entries: a debit for an entry, a credit for its reversal, nothing for a rejected one.
Nothing is deleted: a leg that no longer counts is cancelled by an opposite leg on the same date."""
from uuid import uuid4

from fastapi import HTTPException

from deps import db, get_next_number, create_audit_log
from factory_cash import check_wallet_cash, factory_wallet, refresh_balance, stamp
from supplier_settlement import money

NO_WALLET = "Factory Cash Wallet set nahi hai. Pehle Wallet Setup me Factory Cash Wallet chuniye, tab PC save hogi."
LINKS = ("cash_wallet_id", "cash_wallet_entry_id")
SUB_TYPE = {"DEBIT": "PC_PAYMENT", "CREDIT": "PC_PAYMENT_REVERSAL"}


def side(doc):
    from pc_entries import counted
    if not doc.get("factory_cash") or not counted(doc):
        return None
    return "CREDIT" if doc.get("reverses_pc_id") else "DEBIT"


async def leg_of(cid, pc_id):
    """The one wallet leg that stands for this PC entry right now."""
    return await db.roznamcha_entries.find_one({"company_id": cid, "source_pc_id": pc_id, "pc_live": True}, {"_id": 0})


async def wallet_of(cid, doc, leg=None):
    wallet_id = (leg or {}).get("wallet_id") or doc.get("cash_wallet_id")
    wallet = await db.roznamcha_wallets.find_one({"company_id": cid, "id": wallet_id}, {"_id": 0}) if wallet_id else await factory_wallet(cid)
    if not wallet:
        raise HTTPException(409, NO_WALLET)
    return wallet


async def guard(user, after):
    """Before a PC entry is saved as `after`: stop when the Factory wallet cannot take the change."""
    if not after.get("factory_cash"):
        return
    cid = user["company_id"]
    leg, want = await leg_of(cid, after["id"]), side(after)
    if want == "DEBIT":
        await check_wallet_cash(user, await wallet_of(cid, after, leg), abs(money(after["amount"])), after["pc_date"],
                                exclude_id=(leg or {}).get("id"))
    elif want == "CREDIT" and not leg:
        if not (await wallet_of(cid, after)).get("active", True):
            raise HTTPException(409, "Factory Cash Wallet band hai; pehle use chalu kariye")
    elif not want and leg and leg["entry_type"] == "CREDIT":   # the restored cash goes back out
        await check_wallet_cash(user, await wallet_of(cid, after, leg), leg["amount"], leg["entry_date"])
    elif not want and leg:   # the cash comes back into the wallet it left
        from wallet_sources import assert_enabled
        assert_enabled(await wallet_of(cid, after, leg))


def new_leg(user, doc, wallet, entry_type, entry_no, **fields):
    now = stamp()
    return {"id": str(uuid4()), "company_id": user["company_id"], "entry_no": entry_no, "wallet_id": wallet["id"], "wallet_name": wallet["name"],
            "wallet_type": wallet["wallet_type"], "site_id": wallet.get("site_id"), "entry_type": entry_type, "sub_type": SUB_TYPE[entry_type],
            "is_expense": False, "source_module": "pc_entries", "source_pc_id": doc["id"], "source_no": doc.get("pc_no"),
            "source_site_id": doc["site_id"], "checked_status": "unchecked", "created_by": user["id"],
            "created_by_name": user.get("name", ""), "created_at": now, "updated_at": now, **fields}


async def settle(user, pc_id):
    """After a PC entry is saved: make its Factory wallet leg match it. Returns the wallet links of the entry."""
    cid = user["company_id"]
    doc = await db.pc_entries.find_one({"company_id": cid, "id": pc_id}, {"_id": 0})
    if not doc or not doc.get("factory_cash"):
        return {}
    leg, want = await leg_of(cid, pc_id), side(doc)
    if not leg and not want:
        return {key: doc.get(key) for key in LINKS}
    if leg and not want:
        closed = await db.roznamcha_entries.update_one({"company_id": cid, "id": leg["id"], "pc_live": True},
                                                       {"$set": {"pc_live": False, "updated_at": stamp()}})
        if closed.modified_count:
            back = "CREDIT" if leg["entry_type"] == "DEBIT" else "DEBIT"
            wallet = await wallet_of(cid, doc, leg)
            await db.roznamcha_entries.insert_one(new_leg(
                user, doc, wallet, back, await get_next_number(cid, "roznamcha", "RZ"), amount=leg["amount"], entry_date=leg["entry_date"],
                reverses_entry_id=leg["id"], pc_live=False,
                narration=f"PC {doc.get('pc_no')} rejected: cash {'restored' if back == 'CREDIT' else 'paid again'}"))
            await create_audit_log(cid, "roznamcha_pc_payment", leg["id"], "pc_not_counted", user["id"], user.get("name", ""), before_data=leg)
        links = {"cash_wallet_id": leg["wallet_id"], "cash_wallet_entry_id": None}
    elif leg:
        change = {"amount": abs(money(doc["amount"])), "entry_date": doc["pc_date"], "source_site_id": doc["site_id"]}
        links = {"cash_wallet_id": leg["wallet_id"], "cash_wallet_entry_id": leg["id"]}
        if all(leg.get(key) == value for key, value in change.items()):
            return links
        await db.roznamcha_entries.update_one({"company_id": cid, "id": leg["id"]}, {"$set": {**change, "updated_at": stamp()}})
        await create_audit_log(cid, "roznamcha_pc_payment", leg["id"], "pc_edit", user["id"], user.get("name", ""),
                               before_data=leg, after_data=change)
    else:
        wallet = await wallet_of(cid, doc)
        original = await leg_of(cid, doc["reverses_pc_id"]) if want == "CREDIT" else None
        fresh = new_leg(user, doc, wallet, want, await get_next_number(cid, "roznamcha", "RZ"), amount=abs(money(doc["amount"])),
                        entry_date=doc["pc_date"], reverses_entry_id=(original or {}).get("id"), pc_live=True,
                        narration=f"PC {doc.get('pc_no')}" if want == "DEBIT" else f"Reversed {doc.get('reverses_pc_no')}: cash restored")
        await db.roznamcha_entries.update_one({"company_id": cid, "source_pc_id": pc_id, "pc_live": True}, {"$setOnInsert": fresh}, upsert=True)
        leg = await leg_of(cid, pc_id)
        links = {"cash_wallet_id": leg["wallet_id"], "cash_wallet_entry_id": leg["id"]}
    await db.pc_entries.update_one({"company_id": cid, "id": pc_id}, {"$set": links})
    await refresh_balance(cid, leg["wallet_id"])
    return links


async def ensure_indexes():
    await db.roznamcha_entries.create_index([("company_id", 1), ("source_pc_id", 1)], name="wallet_one_live_leg_per_pc", unique=True,
                                            partialFilterExpression={"pc_live": True})
