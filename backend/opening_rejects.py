"""Phase 3 openings (owner 2026-12): a final Rejected opening counts nowhere. A posted opening already became native entries; the final
Reject withdraws them (bank / wallet / party master figure cleared, loan / FD basis set back, loan interest opening pulled, stock movement
out of site stock, staff advance Rejected; government / supplier / salary arrears openings leave their readers by the rule). Where
something already stands on the opening (wallet money spent, stock used, advance settled, payout / settlement / loan / FD activity),
the final Reject waits ("Final Reject tab tak ruke"). A Rejected opening is fixed by Edit: the same source and date, corrected figures,
posted again and back in Checking. A Rejected draft is edited like any draft and posted after that."""
from fastapi import HTTPException

from deps import db
from rejected_rule import REJECTED, counting

WAITS = "Final Reject tab tak ruka hai"
WAIT = {
    "wallet": f"Is wallet ka opening paisa aage kharch ho chuka hai (balance {{low:.2f}} ho jayega). {WAITS}: pehle wallet ki entries theek kariye, ya opening ko Approve kariye.",
    "stock": f"Is opening stock ka maal site par aage use ho chuka hai ({{use}}). {WAITS}: pehle us maal ki entry theek kariye, ya opening ko Approve kariye.",
    "staff_advance": f"Is opening advance ka hisaab (settlement / wapsi) ho chuka hai. {WAITS}: pehle woh settlement theek kariye, ya opening ko Approve kariye.",
    "government": f"Is opening par Govt receipt event (release / receipt) ho chuka hai. {WAITS}: pehle woh event theek kariye, ya opening ko Approve kariye.",
    "supplier": f"Is opening par payment / release / deposit ho chuka hai. {WAITS}: pehle woh entry theek kariye, ya opening ko Approve kariye.",
    "salary_arrears": f"Is salary arrears par payment ho chuka hai. {WAITS}: pehle woh payment theek kariye, ya opening ko Approve kariye.",
    "loan": f"Is loan par drawdown / repayment ho chuka hai. {WAITS}: pehle woh entry theek kariye, ya opening ko Approve kariye.",
    "fd": f"Is FD par release / closure ya BG ho chuka hai. {WAITS}: pehle woh entry theek kariye, ya opening ko Approve kariye.",
}
SHORT = f"Is opening stock ko hatane se site stock shunya se neeche jaata. {WAITS}: pehle aage ki entries theek kariye."
EDIT = "Yeh opening Rejected hai: pehle Edit karke theek kariye (sahi rakam ke saath dobara post hoga)."
OWNER = "This master's opening no longer belongs to this entry; it needs a reviewed reconciliation"
SECOND = "Yeh opening 2nd Opinion mein hai: doosra checker Checking se faisla karega."
MASTER = {"bank": "bank_accounts", "wallet": "roznamcha_wallets", "party": "parties", "loan": "loans_v2", "fd": "fd_master"}


def refuse_rejected(entry, second_opinion=False):
    if entry.get("checked_status") == REJECTED:
        raise HTTPException(409, EDIT)
    if second_opinion and entry.get("checked_status") == "flagged":
        raise HTTPException(409, SECOND)


def withdrawn(entry):
    return entry.get("checked_status") == REJECTED and entry.get("status") == "posted" and bool(entry.get("withdrawn_at"))


async def released(cid, eid):
    """Retention released from this opening and not reversed (releases and their reversals net out)."""
    rows = await db.bill_retention_events.aggregate([{"$match": counting({"company_id": cid, "bill_id": eid})},
                                                     {"$group": {"_id": None, "net": {"$sum": "$amount"}}}]).to_list(1)
    return bool(rows) and round(rows[0]["net"], 2) != 0


async def _master(cid, entry):
    return await db[MASTER[entry["kind"]]].find_one({"company_id": cid, "id": entry["entity_id"]}, {"_id": 0})


async def guard(user, entry, outcome):
    """Before Checking writes: the final Reject waits while something already stands on this posted opening."""
    if outcome != REJECTED or entry.get("status") != "posted":
        return
    cid, kind, eid = user["company_id"], entry["kind"], entry["id"]
    if kind in MASTER:
        source = await _master(cid, entry)
        if not source or source.get("source_opening_balance_id") != eid:
            raise HTTPException(409, OWNER)
    if kind == "wallet":
        from opening_edit import wallet_low
        before, after = await wallet_low(cid, source, source.get("opening_balance", 0)), await wallet_low(cid, source, 0)
        if after < 0 and after < before:
            raise HTTPException(409, WAIT["wallet"].format(low=after))
    elif kind == "stock":
        from stock_rejects import used_at
        row = await db.stock_transactions.find_one(counting({"company_id": cid, "id": entry.get("native_source_id")}), {"_id": 0})
        use = row and await used_at(cid, row)
        if use:
            raise HTTPException(409, WAIT["stock"].format(use=use))
    elif kind == "staff_advance":
        advance = await db.staff_advances.find_one({"company_id": cid, "id": eid}, {"_id": 0})
        settled = await db.staff_advance_settlements.find_one(counting({"company_id": cid, "advance_id": eid}), {"_id": 0, "id": 1})
        if settled or (advance and round(advance.get("remaining_amount", 0), 2) != round(advance.get("amount", 0), 2)):
            raise HTTPException(409, WAIT["staff_advance"])
    elif kind == "government":
        if await db.govt_receipt_events.find_one(counting({"company_id": cid, "receipt_id": eid}), {"_id": 0, "id": 1}):
            raise HTTPException(409, WAIT["government"])
    elif kind in ("supplier_retention", "supplier_tax"):
        if (await db.payments.find_one(counting({"company_id": cid, "allocations.bill_id": eid}), {"_id": 0, "id": 1})
                or await released(cid, eid)
                or await db.bill_withholding_remittances.find_one(counting({"company_id": cid, "bill_id": eid}), {"_id": 0, "id": 1})):
            raise HTTPException(409, WAIT["supplier"])
    elif kind == "salary_arrears":
        if await db.salary_payments.find_one(counting({"company_id": cid, "slip_id": eid}), {"_id": 0, "id": 1}):
            raise HTTPException(409, WAIT["salary_arrears"])
    elif kind in ("loan", "loan_interest_due", "loan_interest_credit"):
        q = {"company_id": cid, "loan_id": entry["entity_id"]}
        if (await db.loan_payments_v2.find_one(counting(q), {"_id": 0, "id": 1})
                or (kind == "loan" and await db.loan_disbursements_v2.find_one(counting(q), {"_id": 0, "id": 1}))):
            raise HTTPException(409, WAIT["loan"])
    elif kind == "fd":
        q = {"company_id": cid}
        if (await db.fd_cash_movements.find_one(counting({**q, "fd_id": entry["entity_id"]}), {"_id": 0, "id": 1})
                or await db.bg_master.find_one(counting({**q, "linked_fd_id": entry["entity_id"]}), {"_id": 0, "id": 1})):
            raise HTTPException(409, WAIT["fd"])


async def withdraw(user, entry):
    """Take a posted opening's native entries back out (the inverse of opening_posting.post_native)."""
    cid, kind, eid = user["company_id"], entry["kind"], entry["id"]
    unset = {"source_opening_balance_id": "", "opening_events": ""}
    if kind in ("bank", "wallet", "party", "loan", "fd"):
        source = await _master(cid, entry)
        if not source or source.get("source_opening_balance_id") != eid:
            raise HTTPException(409, OWNER)
        fields = {}
        if kind in ("bank", "wallet", "party"):
            fields["opening_balance"] = 0
            unset["opening_balance_date"] = ""
        if kind == "wallet":
            from supplier_settlement import money
            fields["current_balance"] = money(source.get("current_balance", 0) - source.get("opening_balance", 0))
        if kind == "party":
            unset["opening_balance_type"] = ""
        if kind == "loan":
            fields["principal_basis"] = "drawdowns"
        if kind == "fd":
            fields["funding_basis"] = "record_only"
        await db[MASTER[kind]].update_one({"company_id": cid, "id": source["id"]}, {"$set": fields, "$unset": unset})
    elif kind.startswith("loan_interest_"):
        await db.loans_v2.update_one({"company_id": cid, "id": entry["entity_id"]}, {"$pull": {"interest_openings": {"source_id": eid}}})
    elif kind == "stock":
        from material_movements import move_lines
        row = await db.stock_transactions.find_one(counting({"company_id": cid, "id": entry.get("native_source_id")}), {"_id": 0})
        if row:
            try:
                await move_lines(user, row["site_id"], row["items"], -1)
            except HTTPException as error:
                if error.status_code == 409:
                    raise HTTPException(409, SHORT) from error
                raise
            await db.stock_transactions.update_one({"company_id": cid, "id": row["id"]}, {"$set": {"checked_status": REJECTED, "source_rejected": True}})
    elif kind == "staff_advance":
        await db.staff_advances.update_one({"company_id": cid, "id": eid}, {"$set": {"checked_status": REJECTED, "source_rejected": True}})
    # government, supplier_retention, supplier_tax, salary_arrears: read straight from the opening, which now counts nowhere


async def follow(user, entry, outcome):
    if outcome != REJECTED or entry.get("status") != "posted" or entry.get("withdrawn_at"):
        return
    from opening_posting import stamp
    await withdraw(user, entry)
    await db.opening_balances.update_one({"company_id": user["company_id"], "id": entry["id"]},
                                         {"$set": {"withdrawn_at": stamp(), "withdrawn_by": user["id"]}})


async def repost(user, entry, new):
    """Edit of a withdrawn opening: validate again (same source and date) and post the corrected figures natively."""
    from opening_posting import post_native, validate_post
    source, _ = await validate_post(user, new, repost=True)
    if new["kind"] == "staff_advance":
        await db.staff_advances.update_one({"company_id": user["company_id"], "id": new["id"]}, {
            "$set": {"amount": new["amount"], "remaining_amount": new["amount"], "settled_amount": 0, "advance_no": new["reference"],
                     "remarks": new["reference"], "purpose": new["notes"], "checked_status": "unchecked"},
            "$unset": {"source_rejected": "", "checked_by": "", "checked_at": "", "flagged_by": "", "flagged_at": "", "flag_reason": "",
                       "first_opened_at": "", "opened_by": ""}})
        return new["id"]
    return await post_native(user, new, source)
