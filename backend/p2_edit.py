"""Edit of a P2 deal and of a P2 collection (owner 2026-12: "Deal aur collection dono par Edit", the Rejected P2 recovery).
Every Edit: correction reason (required for a Checked entry), audit before/after, back to Checking (2nd Opinion fields cleared).
A collection's bank / cash line follows; cash <-> bank is not switched by Edit (cancel and enter again). A cancel entry is Edited
for its date and reason only (its amount and account are its collection's); a Rejected cancel Edited is a cancel again, in Checking."""
from datetime import datetime, timezone
from decimal import Decimal
from typing import Literal, Optional

from fastapi import HTTPException
from pydantic import BaseModel, Field

from deps import create_audit_log, db
from ledger_periods import validate_period
from p2_rejects import UNCHECK, NO_CANCEL
from rejected_rule import counting, counts
from supplier_settlement import money
from transaction_queries import assert_site_access


class P2DealEdit(BaseModel):
    deal_date: str
    counterparty_party_id: str
    bill_amount: float = Field(gt=0, allow_inf_nan=False)
    commission_type: Literal["PERCENT", "FLAT"] = "PERCENT"
    commission_rate_or_amount: float = Field(ge=0, allow_inf_nan=False)
    notes: Optional[str] = Field(None, max_length=1000)
    correction_reason: str = Field(default="", max_length=500)


class P2ReceiptEdit(BaseModel):
    receipt_date: str
    amount_received: Optional[float] = Field(None, gt=0, allow_inf_nan=False)
    mode: Literal["bank", "upi", "cash"] = "bank"
    bank_account_id: Optional[str] = None
    cash_wallet_id: Optional[str] = None
    reference_no: Optional[str] = Field(None, max_length=150)
    remarks: Optional[str] = Field(None, max_length=500)
    correction_reason: str = Field(default="", max_length=500)


def stamp():
    return datetime.now(timezone.utc).isoformat()


def reason_of(entry, req):
    reason = req.correction_reason.strip()
    if entry.get("checked_status") == "checked" and len(reason) < 3:
        raise HTTPException(400, "A correction reason is required for a checked entry")
    return reason or None


def bare(doc):
    return {k: v for k, v in doc.items() if k not in UNCHECK}


async def live_received(cid, deal_id, exclude_id=None):
    query = counting({"company_id": cid, "p2_deal_id": deal_id, **({"id": {"$ne": exclude_id}} if exclude_id else {})})
    rows = await db.p2_receipts.aggregate([{"$match": query}, {"$group": {"_id": None, "total": {"$sum": "$amount_received"}}}]).to_list(1)
    return money(rows[0]["total"] if rows else 0)


async def edit_deal(deal_id, req, user):
    from financial_access import check
    from routers.p2 import _recalc_deal
    check(user, "p2_manage")
    cid = user["company_id"]
    deal = await db.p2_deals.find_one({"company_id": cid, "id": deal_id}, {"_id": 0})
    if not deal:
        raise HTTPException(404, "Deal not found")
    assert_site_access(user, deal.get("office_site_id"))
    if deal.get("status") == "CANCELLED":
        raise HTTPException(409, "Cancel hui deal Edit nahi hoti. Cancel galat ho to Checking me us cancel ko Reject kariye; deal phir khadi hogi.")
    reason = reason_of(deal, req)
    validate_period(req.deal_date, req.deal_date)
    if money(req.bill_amount) != req.bill_amount:
        raise HTTPException(400, "Amount must use at most two decimal places")
    party = await db.parties.find_one({"company_id": cid, "id": req.counterparty_party_id}, {"_id": 0})
    if not party or party.get("party_type") != "supplier":
        raise HTTPException(400, "P2 deals can only be made with suppliers")
    if req.commission_type == "PERCENT":
        if req.commission_rate_or_amount > 100:
            raise HTTPException(400, "Withheld commission cannot exceed the gross receivable")
        commission = money(Decimal(str(req.bill_amount)) * Decimal(str(req.commission_rate_or_amount)) / Decimal(100))
    else:
        commission = money(req.commission_rate_or_amount)
        if commission != req.commission_rate_or_amount:
            raise HTTPException(400, "Commission amount must use at most two decimal places")
    if commission > req.bill_amount:
        raise HTTPException(400, "Withheld commission cannot exceed the gross receivable")
    net = money(req.bill_amount - commission)
    received = await live_received(cid, deal_id)
    if received > net:
        raise HTTPException(409, f"Is deal par {received:.2f} ki collection aa chuki hai; net receivable ({net:.2f}) usse kam nahi ho sakta")
    first = await db.p2_receipts.find(counting({"company_id": cid, "p2_deal_id": deal_id}), {"_id": 0, "receipt_date": 1}).sort("receipt_date", 1).limit(1).to_list(1)
    if first and first[0]["receipt_date"] < req.deal_date:
        raise HTTPException(409, f"Is deal ki collection {first[0]['receipt_date']} ki hai; deal ki tareekh usse baad ki nahi ho sakti")
    now = stamp()
    change = {"deal_date": req.deal_date, "counterparty_party_id": party["id"], "counterparty_name": party.get("name", ""),
              "bill_amount": req.bill_amount, "commission_type": req.commission_type, "commission_rate_or_amount": req.commission_rate_or_amount,
              "commission_amount": commission, "net_receivable_amount": net, "notes": req.notes, "checked_status": "unchecked",
              "correction_reason": reason, "revision": int(deal.get("revision") or 1) + 1, "updated_by": user["id"], "updated_at": now}
    await db.p2_deals.update_one({"company_id": cid, "id": deal_id}, {"$set": change, "$unset": UNCHECK})
    # the commission posting follows its deal (and comes back if the deal was Rejected)
    post_set = {"amount": commission, "expense_date": req.deal_date, "paid_to": party.get("name", ""), "party_id": party["id"],
                "purpose": f"P2 Commission on bill {deal.get('deal_no')} - {party.get('name', '')}", "remarks": req.notes, "checked_status": "unchecked", "updated_at": now}
    await db.p2_expenses.update_many({"company_id": cid, "p2_deal_id": deal_id, "deal_rejected": True},
                                     {"$set": {"checked_status": "unchecked", "updated_at": now}, "$unset": {"deal_rejected": ""}})
    await db.p2_expenses.update_one({"company_id": cid, "p2_deal_id": deal_id, "source": "p2_commission", "reversal_of": {"$in": [None, ""]}},
                                    {"$set": post_set})
    status = await _recalc_deal(deal_id, cid, reopen=True)
    after = {**bare(deal), **change}
    await create_audit_log(cid, "p2_deal", deal_id, "update", user["id"], user.get("name", ""), deal, after)
    return {"message": "P2 deal badal gayi; dobara Checking mein", "deal": after, "deal_status": status}


async def solvent_after(user, wallet, leg, add_amount=0, add_date=None):
    """The wallet's dated balance with this cash line taken out (and, same wallet, the new amount put on its new date):
    refused when a day would go below zero (and below where it already stood)."""
    from rejected_cash import live
    rows = await db.roznamcha_entries.aggregate([
        {"$match": live({"company_id": user["company_id"], "wallet_id": wallet["id"]})},
        {"$group": {"_id": "$entry_date", "net": {"$sum": {"$cond": [{"$eq": ["$entry_type", "CREDIT"]}, "$amount", {"$multiply": ["$amount", -1]}]}}}},
    ]).to_list(None)
    before = {r["_id"]: r["net"] for r in rows}
    after = dict(before)
    if leg and not leg.get("source_rejected"):
        after[leg["entry_date"]] = after.get(leg["entry_date"], 0) - leg["amount"]
    if add_date:
        after[add_date] = after.get(add_date, 0) + add_amount

    def lowest(days):
        running, low = money(wallet.get("opening_balance", 0)), None
        for day in sorted(days):
            running = money(running + days[day])
            low = running if low is None else min(low, running)
        return low if low is not None else running
    low_before, low_after = lowest(before), lowest(after)
    if low_after < 0 and low_after < low_before:
        raise HTTPException(409, f"{wallet['name']} me baad ki entries ke liye cash kam pad jaata (lowest {low_after:.2f}); yeh badlaav nahi ho sakta")


async def move_leg(user, leg, wallet, amount, when, narration):
    from factory_cash import refresh_balance
    cid = user["company_id"]
    change = {"wallet_id": wallet["id"], "wallet_name": wallet["name"], "wallet_type": wallet["wallet_type"], "site_id": wallet.get("site_id"),
              "amount": amount, "entry_date": when, "narration": narration, "checked_status": "unchecked", "updated_by": user["id"], "updated_at": stamp()}
    await db.roznamcha_entries.update_one({"company_id": cid, "id": leg["id"]}, {"$set": change, "$unset": {"source_rejected": ""}})
    await create_audit_log(cid, "roznamcha_entry", leg["id"], "update", user["id"], user.get("name", ""), leg, {**leg, **change})
    for wallet_id in {leg["wallet_id"], wallet["id"]}:
        await refresh_balance(cid, wallet_id)


async def edit_receipt(receipt_id, req, user):
    from financial_access import check
    check(user, "p2_manage")
    cid = user["company_id"]
    receipt = await db.p2_receipts.find_one({"company_id": cid, "id": receipt_id}, {"_id": 0})
    if not receipt:
        raise HTTPException(404, "Collection not found")
    deal = await db.p2_deals.find_one({"company_id": cid, "id": receipt["p2_deal_id"]}, {"_id": 0})
    if not deal:
        raise HTTPException(404, "Deal not found")
    assert_site_access(user, deal.get("office_site_id"))
    reason = reason_of(receipt, req)
    validate_period(req.receipt_date, req.receipt_date)
    if receipt.get("reverses_receipt_id"):
        if deal.get("status") == "CANCELLED":
            raise HTTPException(409, "A cancelled deal cannot accept collections")
        return await edit_cancel(receipt, deal, req, user, reason)
    if receipt.get("reversal_id"):
        raise HTTPException(409, "Cancel hui collection Edit nahi hoti. Cancel galat ho to Checking me us cancel entry ko Reject kariye.")
    if deal.get("status") == "CANCELLED":
        raise HTTPException(409, "A cancelled deal cannot accept collections")
    if not req.amount_received or money(req.amount_received) != req.amount_received:
        raise HTTPException(400, "Amount must be positive and use at most two decimal places")
    if (req.mode == "cash") != (receipt.get("mode") == "cash"):
        raise HTTPException(409, "Cash se bank (ya bank se cash) Edit se nahi badalta; is collection ko cancel karke nayi entry banaiye")
    validate_period(deal["deal_date"], req.receipt_date)
    from p2_collection_sources import receiving_source
    custody = await receiving_source(user, req)
    received = await live_received(cid, deal["id"], exclude_id=receipt_id)
    net = money(deal.get("net_receivable_amount", 0))
    if money(received + req.amount_received) > net:
        raise HTTPException(400, f"Over-receipt blocked. Net receivable: {net}, other collections: {received}, trying: {req.amount_received}")
    if req.mode == "cash":
        from wallet_sources import get_wallet_source
        leg = await db.roznamcha_entries.find_one({"company_id": cid, "id": receipt.get("source_wallet_entry_id")}, {"_id": 0}) \
            if receipt.get("source_wallet_entry_id") else None
        if not leg:
            raise HTTPException(409, "Is cash collection ki wallet line nahi mili; reviewed reconciliation chahiye")
        new_wallet = await get_wallet_source(user, custody["cash_wallet_id"])
        old_wallet = await get_wallet_source(user, leg["wallet_id"], active=False)
        same = old_wallet["id"] == new_wallet["id"]
        await solvent_after(user, old_wallet, leg, req.amount_received if same else 0, req.receipt_date if same else None)
        await move_leg(user, leg, new_wallet, req.amount_received, req.receipt_date, f"P2 collection {receipt.get('receipt_no')}")
    now = stamp()
    change = {"receipt_date": req.receipt_date, "amount_received": req.amount_received, "mode": req.mode, **custody,
              "reference_no": req.reference_no, "remarks": req.remarks, "checked_status": "unchecked", "correction_reason": reason,
              "revision": int(receipt.get("revision") or 1) + 1, "updated_by": user["id"], "updated_at": now}
    await db.p2_receipts.update_one({"company_id": cid, "id": receipt_id}, {"$set": change, "$unset": UNCHECK})
    return await finish(user, receipt, change, deal, "P2 collection badal gayi; dobara Checking mein")


async def edit_cancel(contra, deal, req, user, reason):
    """A cancel entry: date and reason. A Rejected cancel Edited becomes a cancel again (its collection is cancelled again, in Checking)."""
    from p2_collection_sources import not_ahead
    cid = user["company_id"]
    original = await db.p2_receipts.find_one({"company_id": cid, "id": contra["reverses_receipt_id"]}, {"_id": 0})
    if not original:
        raise HTTPException(409, "Is cancel ki asli collection nahi mili; reviewed reconciliation chahiye")
    if not counts(original):
        raise HTTPException(409, NO_CANCEL)
    if original.get("reversal_id") not in (None, "", contra["id"]):
        raise HTTPException(409, "Yeh collection kisi aur entry se cancel ho chuki hai")
    when = req.receipt_date
    if when < original["receipt_date"]:
        raise HTTPException(409, f"Cancel ki tareekh collection ({original['receipt_date']}) se pehle ki nahi ho sakti")
    not_ahead(when, original["receipt_date"])
    amount = money(original["amount_received"])
    note = (req.remarks or "").strip() or contra.get("remarks")
    if original.get("mode") == "cash":
        from wallet_sources import get_wallet_source
        from daily_kharch import wallet_cash
        leg = await db.roznamcha_entries.find_one({"company_id": cid, "id": contra.get("source_wallet_entry_id")}, {"_id": 0}) \
            if contra.get("source_wallet_entry_id") else None
        if not leg:
            raise HTTPException(409, "Is cancel ki wallet line nahi mili; reviewed reconciliation chahiye")
        wallet = await get_wallet_source(user, original["cash_wallet_id"])
        live_leg = not leg.get("source_rejected")
        await wallet_cash(user, wallet, amount, when, leg["id"] if live_leg and leg["wallet_id"] == wallet["id"] else None)
        await move_leg(user, leg, wallet, amount, when, f"P2 collection {original.get('receipt_no')} cancelled: {note}")
    now = stamp()
    change = {"receipt_date": when, "amount_received": -amount, "cancelled_amount": amount, "mode": original.get("mode"),
              "bank_account_id": original.get("bank_account_id"), "cash_wallet_id": original.get("cash_wallet_id"),
              "receiving_account_name": original.get("receiving_account_name"), "remarks": note, "checked_status": "unchecked",
              "correction_reason": reason, "revision": int(contra.get("revision") or 1) + 1, "updated_by": user["id"], "updated_at": now}
    await db.p2_receipts.update_one({"company_id": cid, "id": contra["id"]}, {"$set": change, "$unset": UNCHECK})
    await db.p2_receipts.update_one({"company_id": cid, "id": original["id"]}, {"$set": {"reversal_id": contra["id"], "reversal_date": when, "updated_at": now}})
    return await finish(user, contra, change, deal, "Cancel entry badal gayi; collection phir cancel, dobara Checking mein")


async def finish(user, before, change, deal, message):
    from routers.p2 import _recalc_deal
    cid = user["company_id"]
    status = await _recalc_deal(deal["id"], cid, reopen=True)
    after = {**bare(before), **change}
    await create_audit_log(cid, "p2_receipt", before["id"], "update", user["id"], user.get("name", ""), before, after)
    return {"message": message, "receipt": after, "deal_status": status}

