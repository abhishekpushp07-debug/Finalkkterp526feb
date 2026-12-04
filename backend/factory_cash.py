"""Every cash outflow is paid from the one designated Factory Cash Wallet; a cancelled cash outflow restores it.
Owner rule: cash coming in (staff refunds, other income, lender refunds) stays outside every wallet,
except a loan received in cash, which goes into the Factory Cash Wallet (owner rule 2026-11-27)."""
from datetime import datetime, timezone
import uuid

from fastapi import HTTPException

from deps import db, get_next_number, create_audit_log
from supplier_settlement import money
from wallet_sources import balance_of, require_available
from transaction_queries import assert_site_access

OUTSIDE_WALLETS = {"staff_advance_refund", "staff_advance_refund_reversal"}
CONTRAS = {"payment_reversal", "salary_payout_reversal"}
LINKS = ("cash_wallet_id", "cash_wallet_entry_id")
SOURCES = {"payments": ("payment_date", "payment_no", "source_payment_id", "Cash payment"),
           "expenses": ("expense_date", "expense_no", "source_expense_id", "Cash expense")}


def stamp():
    return datetime.now(timezone.utc).isoformat()


def can_see(user, wallet):
    try:
        assert_site_access(user, wallet.get("site_id"))
        return True
    except HTTPException:
        return False


async def factory_wallet(cid):
    return await db.roznamcha_wallets.find_one({"company_id": cid, "is_factory_cash": True}, {"_id": 0})


async def check_wallet_cash(user, wallet, amount, when, exclude_id=None):
    if not wallet.get("active", True):
        raise HTTPException(409, "Factory Cash Wallet is inactive; activate it before recording cash payments")
    if when < wallet.get("opening_date", ""):
        raise HTTPException(409, f"Factory Cash Wallet starts on {wallet['opening_date']}; a cash payment cannot be dated before it")
    try:
        await require_available(user, wallet, money(amount), when, exclude_id)
    except HTTPException as exc:
        from wallet_access import is_boss, FACTORY_SHORT
        if "Insufficient dated cash" in str(exc.detail) and not is_boss(user):
            raise HTTPException(exc.status_code, FACTORY_SHORT) from None   # owner rule: never show the factory balance
        detail = exc.detail if can_see(user, wallet) else "Insufficient dated cash"
        raise HTTPException(exc.status_code, f"Factory Cash Wallet: {detail}") from None


async def outflow_wallet(user, amount, when):
    wallet = await factory_wallet(user["company_id"])
    if not wallet:
        raise HTTPException(409, "Set a Factory Cash Wallet in Wallet Setup before recording cash payments")
    await check_wallet_cash(user, wallet, amount, when)
    return wallet


async def pick_wallet(user, amount, when, wallet_id=None):
    """Factory Cash by default; a chosen wallet must be one this person may use, active, dated and holding the cash."""
    if not wallet_id:
        return await outflow_wallet(user, amount, when)
    wallet = await db.roznamcha_wallets.find_one({"company_id": user["company_id"], "id": wallet_id}, {"_id": 0})
    if wallet and wallet.get("is_factory_cash"):
        await check_wallet_cash(user, wallet, amount, when)
        return wallet
    from wallet_sources import get_wallet_source
    from daily_kharch import wallet_cash
    wallet = await get_wallet_source(user, wallet_id)
    await wallet_cash(user, wallet, amount, when)
    return wallet


async def cash_precheck(user, is_cash, amount, when, wallet_id=None):
    """Reject an unaffordable cash outflow before a multi-document command writes anything."""
    if is_cash and money(amount) > 0:
        await pick_wallet(user, amount, when, wallet_id)


async def original_leg(cid, row):
    module = row.get("source_module")
    if module in CONTRAS:
        original_id = row.get("source_payment_id")
    elif module == "loan" and row.get("event_type") == "payment_reversal":
        original = await db.payments.find_one({"company_id": cid, "source_loan_payment_id": row.get("reverses_payment_id")},
                                              {"_id": 0, "id": 1})
        original_id = (original or {}).get("id")
    else:
        return False, None
    leg = await db.roznamcha_entries.find_one({"company_id": cid, "source_payment_id": original_id,
                                               "sub_type": "CASH_PAYMENT"}, {"_id": 0}) if original_id else None
    return True, leg


async def prepare_cash(user, row, kind="payments", wallet_id=None):
    """Validate and build the wallet leg of a cash source before it is saved; None when no wallet moves."""
    for key in LINKS:
        row.pop(key, None)
    if not row.get("is_cash") or row.get("source_module") in OUTSIDE_WALLETS:
        return None
    cid = user["company_id"]
    date_key, no_key, link_key, label = SOURCES[kind]
    amount, when = money(row["amount"]), row[date_key]
    contra, original = await original_leg(cid, row) if kind == "payments" else (False, None)
    if contra:
        if not original:
            return None  # the original predates the Factory Cash rule; nothing to restore
        wallet = await db.roznamcha_wallets.find_one({"company_id": cid, "id": original["wallet_id"]}, {"_id": 0})
        if not wallet or not wallet.get("active", True):
            raise HTTPException(409, "Activate the original cash wallet before cancelling this cash payment")
        if money(-amount) != money(original["amount"]):
            raise HTTPException(409, "Cancellation must restore exactly the original cash payment")
        entry_type, sub_type, amount = "CREDIT", "CASH_PAYMENT_REVERSAL", money(-amount)
        narration = f"Cancelled {original.get('source_no')}: cash restored"
    elif amount > 0 and kind == "expenses" and row.get("wallet_kharch"):
        from daily_kharch import spend_wallet
        wallet = await spend_wallet(user, row.get("wallet_id"), amount, when)
        entry_type, sub_type = "DEBIT", "CASH_PAYMENT"
        narration = f"Daily Kharch {row.get(no_key)}: {row.get('category')} · {row.get('paid_to')}"
    elif amount > 0:
        wallet = await pick_wallet(user, amount, when, wallet_id)
        entry_type, sub_type, narration = "DEBIT", "CASH_PAYMENT", f"{label} {row.get(no_key)}"
        named = {"loan": "Loan kisht", "staff_advance": "Staff advance", "salary": "Salary"}.get(row.get("source_module")) \
            or ("Salary" if row.get("payment_type") == "staff_salary" else None)
        if named and kind == "payments":
            narration = f"{named} {row.get('reference_no') or ''} · {row.get(no_key)}".replace("  ", " ")
    else:
        return None
    now = stamp()
    leg = {"id": str(uuid.uuid4()), "company_id": cid, "entry_no": await get_next_number(cid, "roznamcha", "RZ"),
           "wallet_id": wallet["id"], "wallet_name": wallet["name"], "wallet_type": wallet["wallet_type"],
           "site_id": wallet.get("site_id"), "entry_type": entry_type, "sub_type": sub_type, "amount": amount,
           "entry_date": when, "is_expense": False, "source_module": kind, link_key: row["id"],
           "source_no": row.get(no_key), "source_site_id": row.get("site_id"), "party_id": row.get("party_id"),
           "reverses_entry_id": original["id"] if contra else None, "narration": narration,
           "checked_status": "unchecked", "created_by": user["id"], "created_by_name": user.get("name", ""),
           "created_at": now, "updated_at": now}
    row["cash_wallet_id"], row["cash_wallet_entry_id"] = wallet["id"], leg["id"]
    return leg


async def loan_cash_leg(user, loan, row, wallet_id=None, reverses=None):
    """Wallet leg of a cash loan drawdown (CREDIT into Factory Cash) or of its reversal (DEBIT from the same wallet)."""
    cid, amount, when = user["company_id"], money(row["amount"]), row["date"]
    wallet = await (db.roznamcha_wallets.find_one({"company_id": cid, "id": wallet_id}, {"_id": 0}) if wallet_id else factory_wallet(cid))
    if not wallet:
        raise HTTPException(409, "Cash loan ke liye pehle Wallet Setup me Factory Cash Wallet chuniye")
    if not wallet.get("active", True):
        raise HTTPException(409, f"{wallet['name']} band hai; pehle use chalu kijiye")
    if when < wallet.get("opening_date", ""):
        raise HTTPException(409, f"{wallet['name']} {wallet['opening_date']} se shuru hota hai; cash loan us se pehle ki tareekh ka nahi ho sakta")
    if amount < 0:
        await check_wallet_cash(user, wallet, -amount, when)
    now = stamp()
    leg = {"id": str(uuid.uuid4()), "company_id": cid, "entry_no": await get_next_number(cid, "roznamcha", "RZ"),
           "wallet_id": wallet["id"], "wallet_name": wallet["name"], "wallet_type": wallet["wallet_type"],
           "site_id": wallet.get("site_id"), "entry_type": "CREDIT" if amount > 0 else "DEBIT",
           "sub_type": "LOAN_CASH_RECEIPT" if amount > 0 else "LOAN_CASH_RECEIPT_REVERSAL", "amount": abs(amount),
           "entry_date": when, "is_expense": False, "source_module": "loan", "source_loan_id": loan["id"],
           "source_loan_disbursement_id": row["id"], "source_no": loan.get("loan_no"), "source_site_id": loan.get("site_id"),
           "party_id": loan.get("lender_party_id"), "reverses_entry_id": reverses,
           "narration": f"{'Loan cash mila' if amount > 0 else 'Cash loan wapas (drawdown reversed)'}: {loan.get('loan_no')} · {loan.get('lender_name', '')}",
           "checked_status": "unchecked", "created_by": user["id"], "created_by_name": user.get("name", ""),
           "created_at": now, "updated_at": now}
    row["cash_wallet_id"], row["cash_wallet_entry_id"] = wallet["id"], leg["id"]
    return leg


async def refresh_balance(cid, wallet_id):
    wallet = await db.roznamcha_wallets.find_one({"company_id": cid, "id": wallet_id}, {"_id": 0})
    await db.roznamcha_wallets.update_one({"company_id": cid, "id": wallet_id},
        {"$set": {"current_balance": await balance_of(wallet, cid), "updated_at": stamp()}})


async def commit_cash(user, leg):
    if not leg:
        return
    cid = user["company_id"]
    await db.roznamcha_entries.update_one({"company_id": cid, "id": leg["id"]}, {"$setOnInsert": leg}, upsert=True)
    await refresh_balance(cid, leg["wallet_id"])


async def resync_cash(user, before, after, kind="payments"):
    """An edited cash source keeps exactly one matching wallet leg, or none once it is no longer cash."""
    cid = user["company_id"]
    date_key, no_key, link_key, label = SOURCES[kind]
    leg = await db.roznamcha_entries.find_one({"company_id": cid, link_key: before["id"], "sub_type": "CASH_PAYMENT"}, {"_id": 0})
    if not leg:
        draft = dict(after)
        await commit_cash(user, await prepare_cash(user, draft, kind))
        return {key: draft.get(key) for key in LINKS}
    if after.get("is_cash") and money(after["amount"]) > 0:
        wallet = await db.roznamcha_wallets.find_one({"company_id": cid, "id": leg["wallet_id"]}, {"_id": 0})
        await check_wallet_cash(user, wallet, after["amount"], after[date_key], exclude_id=leg["id"])
        change = {"amount": money(after["amount"]), "entry_date": after[date_key], "source_site_id": after.get("site_id"),
                  "party_id": after.get("party_id"), "updated_at": stamp()}
        # an edit sends the entry to Checking again: a Rejected entry's cash (back in the wallet) goes out again
        await db.roznamcha_entries.update_one({"company_id": cid, "id": leg["id"]}, {"$set": change, "$unset": {"source_rejected": ""}})
        action, links = "source_edit", {"cash_wallet_id": wallet["id"], "cash_wallet_entry_id": leg["id"]}
    else:
        from wallet_sources import assert_enabled
        assert_enabled(await db.roznamcha_wallets.find_one({"company_id": cid, "id": leg["wallet_id"]}, {"_id": 0}))
        await db.roznamcha_entries.delete_one({"company_id": cid, "id": leg["id"]})
        action, links, change = "source_no_longer_cash", {key: None for key in LINKS}, None
    await refresh_balance(cid, leg["wallet_id"])
    await create_audit_log(cid, "roznamcha_cash_payment", leg["id"], action, user["id"], user.get("name", ""),
                           before_data=leg, after_data=change)
    return links


async def unlinked_cash(cid):
    """Cash outflows (and their cancellations) recorded before the Factory Cash rule, oldest first."""
    rows = []
    for kind, extra in (("payments", {}), ("expenses", {"salary_payment_id": {"$exists": False}})):
        date_key, no_key, _, _ = SOURCES[kind]
        async for doc in db[kind].find({"company_id": cid, "is_cash": True, "cash_wallet_entry_id": None,
                                        "is_deleted": {"$ne": True}, **extra}, {"_id": 0}):
            if doc.get("source_module") in OUTSIDE_WALLETS:
                continue
            if money(doc.get("amount", 0)) <= 0 and not (doc.get("source_module") in CONTRAS or doc.get("event_type") == "payment_reversal"):
                continue
            rows.append({"kind": kind, "id": doc["id"], "no": doc.get(no_key), "date": doc[date_key],
                         "amount": money(doc["amount"]), "module": doc.get("source_module") or kind,
                         "created_at": doc.get("created_at", ""), "doc": doc})
    return sorted(rows, key=lambda r: (r["date"], r["created_at"], r["id"]))


async def link_existing(user):
    cid, linked = user["company_id"], []
    for row in await unlinked_cash(cid):
        doc = row.pop("doc")
        try:
            leg = await prepare_cash(user, doc, row["kind"])
        except HTTPException as exc:
            raise HTTPException(exc.status_code, f"{row['no']} dated {row['date']}: {exc.detail}. "
                                f"Linked before it: {len(linked)}") from None
        if leg:
            await commit_cash(user, leg)
            await db[row["kind"]].update_one({"company_id": cid, "id": row["id"]},
                {"$set": {key: doc[key] for key in LINKS}})
            await create_audit_log(cid, "roznamcha_cash_payment", leg["id"], "link_existing", user["id"], user.get("name", ""),
                                   after_data={"source": row["no"], "amount": leg["amount"], "entry_type": leg["entry_type"]})
            linked.append({**row, "entry_id": leg["id"], "entry_no": leg["entry_no"], "entry_type": leg["entry_type"]})
    return linked
