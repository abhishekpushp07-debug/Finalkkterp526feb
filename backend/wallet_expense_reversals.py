"""Source-linked full cash-expense reversal; original cost and cash history retained."""
from datetime import datetime, timezone
from uuid import uuid5, NAMESPACE_URL
from fastapi import HTTPException
from deps import db, get_next_number, create_audit_log
from wallet_sources import get_wallet_source, balance_of, assert_enabled
from source_corrections import dated
from supplier_settlement import money


async def reverse_cash_expense(source, request, user):
    from wallet_spend_rejects import guard_reverse
    cid = user["company_id"]
    guard_reverse(source, await db.roznamcha_expenses.find_one({"company_id": cid, "reverses_expense_id": source["id"]}, {"_id": 0, "checked_status": 1}))
    if source.get("reverses_expense_id") or source.get("amount", 0) <= 0:
        raise HTTPException(409, "Only an original positive cash expense can be reversed")
    if source.get("payment_purpose") == "deposit":   # 2.1b: a jama with money back stays
        from deposit_refunds import guard_refunds
        await guard_refunds(cid, source.get("wallet_payment_id"))
    wallet = await get_wallet_source(user, source["wallet_id"], active=False)
    assert_enabled(wallet)
    original = await db.roznamcha_entries.find_one({"company_id": cid,
        "id": source.get("roznamcha_entry_id"), "expense_id": source["id"], "wallet_id": wallet["id"]}, {"_id": 0})
    amount = money(source["amount"])
    if not original or original.get("entry_type") != "DEBIT" or money(original.get("amount")) != amount:
        raise HTTPException(409, "Original cash debit and expense must reconcile before reversal")
    if request.amount is not None and request.amount != amount:
        raise HTTPException(409, "This action reverses the full expense, not a partial amount")
    when = dated(request, max(source.get("expense_date") or original["entry_date"], original["entry_date"]))
    if await db.roznamcha_expenses.find_one({"company_id": cid, "reverses_expense_id": source["id"]}, {"_id": 0, "id": 1}):
        raise HTTPException(409, "Expense already reversed")
    now = datetime.now(timezone.utc).isoformat()
    rid = str(uuid5(NAMESPACE_URL, f"sitepe:{cid}:wallet-expense-reversal:{source['id']}"))
    eid = str(uuid5(NAMESPACE_URL, f"sitepe:{cid}:wallet-credit-reversal:{source['id']}"))
    credit = {**original, "id": eid, "entry_no": await get_next_number(cid, "roznamcha", "RZ"),
        "entry_type": "CREDIT", "sub_type": "EXPENSE_REVERSAL", "entry_date": when,
        "amount": amount, "expense_id": rid, "reverses_entry_id": original["id"],
        "reverses_expense_id": source["id"], "narration": request.reason,
        "checked_status": "unchecked", "created_by": user["id"], "created_by_name": user["name"],
        "created_at": now, "updated_at": now}
    reversal = {**source, "id": rid, "amount": -amount, "expense_date": when, "entry_date": when,
        "roznamcha_entry_id": eid, "reverses_expense_id": source["id"],
        "remarks": request.reason, "checked_status": "unchecked", "created_by": user["id"],
        "created_by_name": user["name"], "created_at": now, "updated_at": now}
    for row in (credit, reversal):
        for field in ("_id", "checked_at", "checked_by", "opened_by", "first_opened_at", "reversal_id", "attachment", "wallet_payment_id",
                      "updated_by", "reversal_date", "page_session_id", "open_count"):
            row.pop(field, None)
    # /api/source-actions runs inside the existing atomic financial command boundary.
    await db.roznamcha_entries.insert_one(dict(credit))
    await db.roznamcha_expenses.insert_one(dict(reversal))
    await db.roznamcha_expenses.update_one({"company_id": cid, "id": source["id"]}, {"$set": {"reversal_id": rid, "reversal_date": when}})
    from wallet_payments import mirror_reversal
    await mirror_reversal(cid, source, reversal, credit, actor=user)
    current = await balance_of(wallet, cid)
    await db.roznamcha_wallets.update_one({"company_id": cid, "id": wallet["id"]}, {"$set": {"current_balance": current, "updated_at": now}})
    from materialization import rebuild_day
    await rebuild_day(cid, when)
    await create_audit_log(cid, "roznamcha_expense", source["id"], "reverse", user["id"], user["name"],
        before_data=source, after_data={"reversal_id": rid, "entry_id": eid, "amount": amount, "date": when, "reason": request.reason})
    return {"message": "Cash expense reversed with linked cash and cost contra entries; original retained", "reversal": reversal,
        "cash_entry_id": eid, "wallet_balance": current}