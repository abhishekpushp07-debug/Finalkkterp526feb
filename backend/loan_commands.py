"""New loan contract commands; original sources and dated contras remain auditable."""
from datetime import date, datetime, timezone
import uuid

from fastapi import HTTPException

from deps import db, create_audit_log, get_next_number
from loan_calculations import rounded
from loan_positions import loan_sources, calculate_position, validate_timeline
from materialized_changes import on_source_change
from payment_sources import loan_site


def scope(loan):
    return {"company_id": loan["company_id"], "loan_id": loan["id"]}


def event(loan, user, when, **fields):
    return {"id": str(uuid.uuid4()), **scope(loan), "date": when, **fields, **({"checked_status": "unchecked"} if fields.get("event_type") else {}),
            "created_by": user["id"], "created_at": datetime.now(timezone.utc).isoformat()}


async def writable(loan, when, bank_id=None):
    if loan.get("interest_contract_version") != 2:
        raise HTTPException(409, "Legacy loan requires reviewed reconciliation before using the dated interest contract")
    if loan["status"] != "active" or when < loan["start_date"]:
        raise HTTPException(409, "Loan must be active and the event must not precede its start date")
    if bank_id and not await db.bank_accounts.find_one({"company_id": loan["company_id"], "id": bank_id, "status": "active"}, {"_id": 0, "id": 1}):
        raise HTTPException(400, "Select an active company bank account")
    sources = await loan_sources(loan)
    # Corrections cannot rewrite already settled refunds or dated contractual changes.
    latest = max([loan["start_date"], *[r["effective_date"] for r in sources["rates"]],
                  *[r["effective_date"] for r in sources["overrides"]]])
    from rejected_rule import counting
    last_refund = await db.loan_payments_v2.find_one(counting({**scope(loan), "event_type": "interest_refund"}), {"_id": 0, "date": 1}, sort=[("date", -1)])
    latest = max(latest, (last_refund or {}).get("date", loan["start_date"]), *[e["effective_date"] for e in loan.get("interest_openings", [])])
    if when < latest:
        raise HTTPException(409, f"Entry precedes a settled refund or dated correction on {latest}; use a current dated correction")
    return sources


async def touch(loan, user, action, source):
    from source_corrections import recheck_update
    await db.loans_v2.update_one({"company_id": loan["company_id"], "id": loan["id"]},
        {"$inc": {"revision": 1}, **recheck_update({})})
    await create_audit_log(loan["company_id"], "loan", loan["id"], action, user["id"], user.get("name", ""), after_data={k: v for k, v in source.items() if k != "_id"})


async def post_payment(loan, user, pay):
    site = await loan_site(user, loan)
    pay["source_payment_id"] = str(uuid.uuid4())
    main = {"id": pay["source_payment_id"], "company_id": loan["company_id"],
        "payment_no": await get_next_number(loan["company_id"], "payment", "PAY"),
        "payment_date": pay["date"], "amount": pay["amount_total"], "payment_type": "loan_repayment",
        "site_id": site["id"], "project_id": site.get("project_id"),
        "party_id": loan.get("lender_party_id") or loan.get("lender_bank_id"),
        "party_type": "bank" if loan["lender_type"] == "BANK" else "lender",
        "bank_account_id": pay.get("bank_account_id"), "is_cash": not bool(pay.get("bank_account_id")),
        "is_audit": bool(pay.get("bank_account_id")), "source_module": "loan",
        "source_loan_id": loan["id"], "source_loan_payment_id": pay["id"],
        "allocation_principal": pay["allocation_principal"], "allocation_interest": pay["allocation_interest"],
        "event_type": pay["event_type"], "reverses_payment_id": pay.get("reverses_payment_id"),
        "remarks": pay.get("remarks", ""), "checked_status": "unchecked", "reference_no": loan["loan_no"],
        "created_by": user["id"], "created_at": pay["created_at"], "updated_at": pay["created_at"]}
    from factory_cash import prepare_cash, commit_cash
    cash_leg = await prepare_cash(user, main, wallet_id=pay.get("pay_from_wallet_id"))
    await db.loan_payments_v2.insert_one(dict(pay))
    await db.payments.insert_one(dict(main))
    await commit_cash(user, cash_leg)
    await on_source_change(loan["company_id"], "payments", None, main)
    await touch(loan, user, pay["event_type"], pay)
    return {"message": "Loan cash event recorded", "payment": pay}


async def pay_loan(loan, req, user):
    sources = await writable(loan, req.date, req.bank_account_id)
    opening_ids = {e["source_id"] for e in loan.get("interest_openings", []) if e["kind"] == "loan_interest_due"}
    if req.linked_schedule_id and req.linked_schedule_id not in opening_ids and not any(s["id"] == req.linked_schedule_id for s in sources["schedules"]):
        raise HTTPException(400, "Linked schedule not found for this loan")
    pay = event(loan, user, req.date, **req.model_dump(exclude={"date"}), event_type="payment")
    sources["payments"].append(pay)
    validate_timeline(loan, sources)
    if loan.get("interest_openings"):
        calculate_position(loan, sources, req.date)
    return await post_payment(loan, user, pay)


async def cash_or_undo(user, leg, row):
    """A drawdown is never left without its wallet leg: if posting the leg fails, the just-saved drawdown is taken back."""
    from factory_cash import commit_cash
    try:
        await commit_cash(user, leg)
    except Exception:
        await db.loan_disbursements_v2.delete_one({"company_id": user["company_id"], "id": row["id"]})
        raise


async def draw_loan(loan, req, user):
    sources = await writable(loan, req.date, req.bank_account_id)
    if req.is_cash and req.bank_account_id:
        raise HTTPException(400, "Paisa bank me aaya ya cash me: ek hi chuniye")
    if not req.is_cash and not req.bank_account_id:
        raise HTTPException(400, "Drawdown requires a bank account or cash (Factory wallet); opening debt uses opening balance basis")
    row = event(loan, user, req.date, **req.model_dump(exclude={"date"}), event_type="drawdown")
    sources["draws"].append(row)
    validate_timeline(loan, sources)
    from factory_cash import loan_cash_leg
    leg = await loan_cash_leg(user, loan, row) if req.is_cash else None
    await db.loan_disbursements_v2.insert_one(dict(row))
    await cash_or_undo(user, leg, row)
    await touch(loan, user, "drawdown", row)
    return {"message": f"Cash loan {leg['wallet_name']} me jama" if leg else "Disbursement recorded", "disbursement": row}


async def refund_interest(loan, req, user):
    sources = await writable(loan, req.date, req.bank_account_id)
    if any(p["date"] > req.date for p in sources["payments"]):
        raise HTTPException(409, "Refund cannot precede later committed loan payments")
    position = calculate_position(loan, sources, req.date)
    pool = next((p for p in position["interest_pools"] if p["linked_schedule_id"] == (req.linked_schedule_id or None)), None)
    if not pool or rounded(req.amount) > rounded(pool["prepaid_credit"]):
        raise HTTPException(409, "Refund exceeds unearned prepaid interest in the selected pool")
    pay = event(loan, user, req.date, amount_total=-req.amount, allocation_principal=0,
        allocation_interest=-req.amount, linked_schedule_id=req.linked_schedule_id,
        bank_account_id=req.bank_account_id, remarks=req.reason, event_type="interest_refund")
    return await post_payment(loan, user, pay)


async def reverse_loan_payment(loan, payment_id, req, user):
    sources = await writable(loan, req.date)
    original = await db.loan_payments_v2.find_one({**scope(loan), "id": payment_id}, {"_id": 0})
    if not original or original.get("event_type") != "payment":
        raise HTTPException(409, "Only an original loan payment can be reversed")
    if req.date < original["date"]:
        raise HTTPException(409, "Reversal cannot precede its original payment")
    existing = await db.loan_payments_v2.find_one({**scope(loan), "reverses_payment_id": payment_id}, {"_id": 0})
    from loan_rejects import refuse_reverse
    refuse_reverse(original, existing)
    if existing:
        raise HTTPException(409, "Payment already has a reversal")
    pay = event(loan, user, req.date, amount_total=-original["amount_total"],
        allocation_principal=-original["allocation_principal"], allocation_interest=-original["allocation_interest"],
        linked_schedule_id=original.get("linked_schedule_id"), bank_account_id=original.get("bank_account_id"),
        remarks=req.reason, event_type="payment_reversal", reverses_payment_id=payment_id)
    sources["payments"].append(pay)
    validate_timeline(loan, sources)
    return await post_payment(loan, user, pay)


async def change_rate(loan, req, user):
    sources = await writable(loan, req.date)
    if any(p["date"] > req.date for p in sources["payments"]):
        raise HTTPException(409, "Rate change cannot precede committed payments; use a dated current correction")
    if any(r["effective_date"] == req.date for r in sources["rates"]):
        raise HTTPException(409, "A rate change already exists on this date")
    row = event(loan, user, req.date, effective_date=req.date, interest_rate=req.interest_rate, reason=req.reason)
    await db.loan_rate_events.insert_one(dict(row))
    await touch(loan, user, "interest_rate_change", row)
    return {"message": "Dated rate change recorded", "rate_event": row}


async def close_loan(loan, req, user):
    sources = await writable(loan, req.date)
    if any(r["date"] > req.date for r in sources["draws"] + sources["payments"]):
        raise HTTPException(409, "Loan has later dated cash commitments")
    position = calculate_position(loan, sources, req.date)
    if any(rounded(position["stats"][key]) != 0 for key in ("principal_outstanding", "interest_accrued_unpaid", "prepaid_interest")):
        raise HTTPException(409, "Settle principal, earned interest and prepaid credit before closure")
    await db.loans_v2.update_one({"company_id": loan["company_id"], "id": loan["id"]}, {"$set": {"status": "closed", "closed_date": req.date, "closure_reason": req.reason}})
    await touch(loan, user, "close", {"date": req.date, "reason": req.reason, "stats": position["stats"]})
    return {"message": "Loan closed", "position": position}


async def reverse_drawdown(loan, req, user):
    when = req.date.isoformat()
    sources = await writable(loan, when)
    original = await db.loan_disbursements_v2.find_one({**scope(loan), "id": req.target_id}, {"_id": 0})
    if not original or original.get("event_type") != "drawdown" or not (original.get("bank_account_id") or original.get("is_cash")):
        raise HTTPException(409, "Select an original funded drawdown, not an opening balance")
    from loan_rejects import refuse_reverse
    from rejected_rule import counting
    refuse_reverse(original)
    if await db.loan_disbursements_v2.find_one(counting({**scope(loan), "reverses_drawdown_id": original["id"]}), {"_id": 0, "id": 1}):
        raise HTTPException(409, "Drawdown already reversed")
    from source_corrections import dated
    dated(req, max([original["date"], *[r["date"] for r in sources["draws"] + sources["payments"]]]))
    row = event(loan, user, when, amount=-original["amount"], bank_account_id=original.get("bank_account_id"),
        is_cash=bool(original.get("is_cash")), event_type="drawdown_reversal", reverses_drawdown_id=original["id"],
        remarks=req.reason, site_id=loan.get("site_id"))
    sources["draws"].append(row)
    validate_timeline(loan, sources)
    from factory_cash import loan_cash_leg
    leg = await loan_cash_leg(user, loan, row, original.get("cash_wallet_id"), original.get("cash_wallet_entry_id")) if original.get("is_cash") else None
    await db.loan_disbursements_v2.insert_one(dict(row))
    await cash_or_undo(user, leg, row)
    await touch(loan, user, "drawdown_reversal", row)
    where = f"cash {leg['wallet_name']} se wapas" if leg else "in original bank"
    return {"message": f"Drawdown reversed {where}; principal and history retained", "disbursement": row}