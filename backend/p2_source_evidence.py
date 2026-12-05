"""Financial settlement is not proof of a genuine underlying commercial source."""
from fastapi import HTTPException
from deps import db
from supplier_settlement import money


def source_evidence(deal):
    # There is no verified commercial-source workflow in the legacy module.
    # A filename, note, matching total or status=CLOSED cannot certify one.
    return {"status": "source_unresolved", "financial_status": deal.get("status", "OPEN"),
        "message": "Supporting evidence pending review. The declared commercial entry and actual collections can be recorded; financial settlement does not certify supporting documents.",
        "is_blocking": False, "can_create_financial_effect": True}


async def cancellable_posting(deal):
    """A recorded financial posting may be voided, never validated as commercial evidence."""
    scope = {"company_id": deal["company_id"], "p2_deal_id": deal["id"]}
    if deal.get("status") not in {"OPEN", "CLOSED"} or deal.get("received_total", 0):
        return None
    from rejected_rule import counting
    if await db.p2_receipts.find_one(counting({**scope, "reversal_id": None, "reverses_receipt_id": None}), {"_id": 0, "id": 1}):
        return None   # a live collection; a deal whose every collection was cancelled (or Rejected) has none
    rows = await db.p2_expenses.find(counting(scope), {"_id": 0}).limit(2).to_list(2)   # a Rejected cancel's contra never happened
    if len(rows) == 1 and rows[0].get("amount", 0) >= 0 and money(rows[0]["amount"]) == money(deal.get("commission_amount", 0)) and rows[0].get("site_id") == deal.get("office_site_id"):
        return rows[0]
    return None


async def cancel_recorded_posting(deal, request, user):
    from financial_access import check
    from transaction_queries import assert_site_access
    from source_corrections import recheck_update, dated
    from deps import create_audit_log
    from datetime import datetime, timezone
    import uuid
    check(user, "p2_manage")
    assert_site_access(user, deal.get("office_site_id"))
    from rejected_rule import counts
    if not counts(deal):
        from p2_rejects import NO_CANCEL
        raise HTTPException(409, NO_CANCEL)
    original = await cancellable_posting(deal)
    if not original:
        raise HTTPException(409, "No safe uncollected original posting to cancel. Collected cash is never erased; unresolved sources need review.")
    last = await db.p2_receipts.find({"company_id": deal["company_id"], "p2_deal_id": deal["id"]}, {"_id": 0, "receipt_date": 1}).sort("receipt_date", -1).limit(1).to_list(1)
    earliest = max([deal["deal_date"], original["expense_date"], *[r["receipt_date"] for r in last]])
    when = dated(request, earliest)
    from p2_collection_sources import not_ahead
    not_ahead(when, earliest)
    contra = {**original, "id": str(uuid.uuid4()), "amount": -original["amount"], "expense_date": when,
        "reversal_of": original["id"], "source": "p2_cancellation", "reason": request.reason,
        "checked_status": "unchecked", "created_by": user["id"], "created_at": datetime.now(timezone.utc).isoformat()}
    for key in ("checked_by", "checked_at", "opened_by", "first_opened_at"):
        contra.pop(key, None)
    await db.p2_expenses.insert_one(dict(contra))
    await db.p2_deals.update_one({"company_id": deal["company_id"], "id": deal["id"]}, recheck_update({
        "status": "CANCELLED", "pending_amount": 0, "cancellation_date": when, "cancellation_reason": request.reason,
        "updated_by": user["id"]}))   # the person who cancels never checks his own cancellation
    await create_audit_log(deal["company_id"], "p2_deal", deal["id"], "cancel_recorded_posting", user["id"], user["name"], before_data=deal, after_data=contra)
    return {"message": "Recorded uncollected posting cancelled with dated contra; commercial source remains unresolved", "contra": contra, "source_validation": source_evidence({**deal, "status": "CANCELLED"})}