"""Edit of a wallet spend (Roznamcha kharch) — owner 2026-12: "Har ek mein Edit button jodo", same as Daily Kharch:
amount / date / wallet / site / note change; the wallet line and the party's payment (if any) follow; everything goes back to Checking.
A Rejected spend (its cash back in the wallet) takes its cash out again only if the wallet has it. A reversed spend or a reverse
entry is not edited (Reverse + new entry is the fix there)."""
from datetime import datetime, timezone
from typing import Optional

from fastapi import HTTPException
from pydantic import BaseModel, Field

from deps import create_audit_log, db
from materialized_changes import on_source_change
from material_movements import valid_site
from supplier_settlement import money
from wallet_sources import get_wallet_source

UNCHECK = {"checked_by": "", "checked_at": "", "checker_comment": "", "first_opened_at": "", "opened_by": "", "page_session_id": "",
           "open_count": "", "flagged_by": "", "flagged_at": "", "flag_reason": "", "flag_kind": "", "flagged_by_name": ""}


class WalletSpendEdit(BaseModel):
    wallet_id: str
    amount: float = Field(gt=0, allow_inf_nan=False)
    entry_date: str
    site_id: str
    paid_to_name: Optional[str] = Field(None, max_length=200)
    purpose: Optional[str] = Field(None, max_length=500)
    bill_ref: Optional[str] = Field(None, max_length=150)
    challan_ref: Optional[str] = Field(None, max_length=150)
    remarks: Optional[str] = Field(None, max_length=1000)
    correction_reason: str = Field(default="", max_length=500)
    sc_deal_id: Optional[str] = None      # C5: the contractor's deal (ledger only); sent empty = Common
    payment_purpose: Optional[str] = None  # Phase 2.1: payment | advance | deposit (party spends only); not sent = unchanged
    deposit_kind: Optional[str] = None


async def edit_wallet_spend(expense_id, req, user):
    from daily_kharch import can
    if not can(user, "finance.roznamcha.edit"):
        raise HTTPException(403, "Edit sirf owner ya Edit haq wale kar sakte hain")
    cid = user["company_id"]
    spend = await db.roznamcha_expenses.find_one({"company_id": cid, "id": expense_id}, {"_id": 0})
    if not spend:
        raise HTTPException(404, "Wallet spend not found")
    from transaction_queries import assert_site_access
    assert_site_access(user, spend.get("site_id"))   # the spend's own site, like Reverse
    if spend.get("reverses_expense_id") or spend.get("reversal_id"):
        raise HTTPException(409, "Reverse hua kharch / reverse entry Edit nahi hoti; sahi kharch nayi entry se likhiye")
    leg = await db.roznamcha_entries.find_one({"company_id": cid, "expense_id": expense_id, "entry_type": "DEBIT"}, {"_id": 0})
    if not leg:
        raise HTTPException(409, "Is kharch ki wallet line nahi mili; reviewed reconciliation chahiye")
    purpose_now = req.payment_purpose if "payment_purpose" in req.model_fields_set else spend.get("payment_purpose")   # not sent = kept
    kind_now = req.deposit_kind if "deposit_kind" in req.model_fields_set else spend.get("deposit_kind")
    if spend.get("payment_purpose") == "deposit":   # 2.1b: money already back keeps its jama in place
        from deposit_refunds import guard_refunds
        stays = req.site_id == spend.get("site_id") and purpose_now == "deposit"
        await guard_refunds(cid, spend.get("wallet_payment_id"), req.amount if stays else None)
    reason = req.correction_reason.strip()
    if spend.get("checked_status") == "checked" and len(reason) < 3:
        raise HTTPException(400, "A correction reason is required for a checked entry")
    if money(req.amount) != req.amount:
        raise HTTPException(400, "Amount must use at most two decimal places")
    await get_wallet_source(user, leg["wallet_id"], active=False)
    wallet = await get_wallet_source(user, req.wallet_id, active=req.wallet_id != leg["wallet_id"])
    site = await valid_site(user, req.site_id)
    from wallet_access import available_or_stop
    live = not leg.get("source_rejected")
    await available_or_stop(user, wallet, req.amount, req.entry_date, leg["id"] if live and wallet["id"] == leg["wallet_id"] else None)
    now = datetime.now(timezone.utc).isoformat()
    paid_to = " ".join((req.paid_to_name or "").split()) or spend.get("paid_to")
    common = {"wallet_id": wallet["id"], "wallet_name": wallet["name"], "amount": req.amount, "site_id": req.site_id, "site_name": site["name"],
              "purpose": req.purpose, "bill_ref": req.bill_ref, "challan_ref": req.challan_ref, "checked_status": "unchecked",
              "correction_reason": reason or None, "updated_by": user["id"], "updated_at": now}
    leg_set = {**common, "wallet_type": wallet["wallet_type"], "entry_date": req.entry_date, "paid_to_name": paid_to,
               "narration": req.remarks or f"Expense: {spend.get('category')} - {paid_to}"}
    spend_set = {**common, "expense_date": req.entry_date, "paid_to": paid_to, "remarks": req.remarks,
                 "revision": int(spend.get("revision") or 1) + 1}
    if spend.get("party_id") and {"payment_purpose", "deposit_kind"} & req.model_fields_set:
        from payment_purpose import purpose_fields
        spend_set.update(purpose_fields(spend.get("party_type"), purpose_now, kind_now))
        leg_set.update({k: spend_set[k] for k in ("payment_purpose", "deposit_kind")})
    deal = {}
    if spend.get("party_id") and ("sc_deal_id" in req.model_fields_set or (spend.get("sc_deal_id") and req.site_id != spend.get("site_id"))):
        from sc_deal_ledger import pay_fields
        deal = await pay_fields(user, req.site_id, spend["party_id"], req.sc_deal_id if "sc_deal_id" in req.model_fields_set else None)
        spend_set.update(deal)
        leg_set.update(deal)
    await db.roznamcha_entries.update_one({"company_id": cid, "id": leg["id"]}, {"$set": leg_set, "$unset": {**UNCHECK, "source_rejected": ""}})
    await db.roznamcha_expenses.update_one({"company_id": cid, "id": expense_id}, {"$set": spend_set, "$unset": UNCHECK})
    after_spend = {**{k: v for k, v in spend.items() if k not in UNCHECK}, **spend_set}
    await on_source_change(cid, "roznamcha_expenses", spend, after_spend)
    payment = await db.payments.find_one({"company_id": cid, "id": spend.get("wallet_payment_id")}, {"_id": 0}) if spend.get("wallet_payment_id") else None
    if payment:
        project = (await db.sites.find_one({"company_id": cid, "id": req.site_id}, {"_id": 0, "project_id": 1}) or {}).get("project_id")
        pay_set = {"payment_date": req.entry_date, "amount": req.amount, "site_id": req.site_id, "project_id": project, "wallet_id": wallet["id"],
                   "wallet_name": wallet["name"], "cash_wallet_id": wallet["id"], "payment_mode_label": f"Wallet — {wallet['name']}",
                   "remarks": req.remarks or payment.get("remarks"), "checked_status": "unchecked", "correction_reason": reason or None,
                   "updated_by": user["id"], "updated_at": now, **deal,
                   **{k: spend_set[k] for k in ("payment_purpose", "deposit_kind") if k in spend_set}}
        await db.payments.update_one({"company_id": cid, "id": payment["id"]}, {"$set": pay_set, "$unset": UNCHECK})
        after_pay = {**{k: v for k, v in payment.items() if k not in UNCHECK}, **pay_set}
        await on_source_change(cid, "payments", payment, after_pay)
        await create_audit_log(cid, "payment", payment["id"], "update", user["id"], user.get("name", ""), payment, after_pay)
    from routers.roznamcha import _recalc_balance
    for wallet_id in {leg["wallet_id"], wallet["id"]}:
        await _recalc_balance(wallet_id, cid)
    await create_audit_log(cid, "roznamcha_expense", expense_id, "update", user["id"], user.get("name", ""), spend, after_spend)
    return {"message": "Wallet kharch badal gaya; dobara Checking mein", "expense": after_spend}
