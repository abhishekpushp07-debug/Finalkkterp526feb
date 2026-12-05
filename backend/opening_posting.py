"""Journal-protected native opening adapters. Never manufacture funding payments."""
from datetime import datetime, timezone
from fastapi import HTTPException
from deps import db, get_payable_party_types
from opening_contracts import KINDS
from opening_sources import first_activity, resolve
from supplier_settlement import money


def stamp():
    return datetime.now(timezone.utc).isoformat()


async def validate_post(user, entry, repost=False):
    """repost: Edit of a Rejected (withdrawn) opening, same source and date: its stock's later activity is not a conflict."""
    from rejected_rule import counting
    source, sid = await resolve(user, entry, writing=True)
    cid, kind = user["company_id"], entry["kind"]
    duplicate = {"company_id": cid, "kind": kind, "entity_id": source["id"], "status": "posted", "id": {"$ne": entry.get("id")}}
    if kind in ("stock", "government", "staff_advance", "supplier_retention", "supplier_tax", "salary_arrears"):
        duplicate["site_id"] = sid
    if kind == "stock":
        duplicate["wp_stage_id"] = entry.get("wp_stage_id")
    if kind == "government":
        duplicate.update(component=entry["component"], retention_basis=entry["retention_basis"] if entry["component"] == "retention" else "earned")
    if await db.opening_balances.find_one(counting(duplicate), {"_id": 0, "id": 1}):
        raise HTTPException(409, "This source already has a posted opening; a second opening would double-count it")
    if kind in ("bank", "wallet", "party") and (source.get("opening_balance") or source.get("opening_events")):
        raise HTTPException(409, "An existing master opening already owns this balance; it will not be overwritten or added twice")
    if kind in ("party", "supplier_retention", "supplier_tax") and source.get("party_type") not in await get_payable_party_types(cid):
        raise HTTPException(409, "Use the native staff, loan or government opening for this party; generic openings support supplier/labour/subcontract balances")
    if kind.startswith("loan_interest_"):
        if source.get("interest_contract_version") != 2 or entry["effective_date"] < source["start_date"]:
            raise HTTPException(409, "Use a version-2 loan and a carry-forward date on/after its start")
        if await db.loan_payments_v2.find_one({"company_id": cid, "loan_id": source["id"]}, {"_id": 0, "id": 1}):
            raise HTTPException(409, "Record interest carry-forwards before settling this loan; prior payments cannot be reallocated")
        from loan_positions import loan_position
        from datetime import date, timedelta
        before = (date.fromisoformat(entry["effective_date"]) - timedelta(days=1)).isoformat()
        if (await loan_position(source, before))["stats"]["interest_accrued_total"]:
            raise HTTPException(409, "This loan already accrues before the proposed cutover; use its true cutover date to avoid double interest")
    if kind == "salary_arrears":
        if not source.get("masters_party_id"):
            raise HTTPException(409, "Link the payroll staff to its staff party first")
        if await db.salary_slips.find_one({"company_id": cid, "staff_id": source["id"],
                "salary_date": {"$lt": entry["effective_date"]}}, {"_id": 0, "id": 1}):
            raise HTTPException(409, "Earlier payroll already exists; reconcile its arrears rather than import a second balance")
    if kind == "stock" and not repost:
        existing = await db.inventory_stock.find_one({"company_id": cid, "site_id": sid, "item_id": source["id"], "wp_stage_id": entry.get("wp_stage_id")}, {"_id": 0})
        if existing and (existing.get("quantity") or existing.get("value")):
            raise HTTPException(409, "Existing stock requires source reconciliation; do not layer an opening over an existing position")
    if kind == "loan":
        if source.get("interest_contract_version") != 2 or source.get("principal_basis") == "opening_balance":
            raise HTTPException(409, "Choose a version-2 drawdown loan without an existing opening")
        if entry["amount"] > source["principal_amount"]:
            raise HTTPException(409, "Opening principal exceeds the approved loan amount")
        if entry["effective_date"] < source["start_date"]:
            raise HTTPException(409, "Opening cannot precede the loan's approved start date")
    if kind == "fd":
        if source.get("funding_basis") != "record_only":
            raise HTTPException(409, "Choose a record-only FD; funded principal already has its own source")
        if entry["amount"] > source["principal_amount"] or entry["effective_date"] < source["start_date"]:
            raise HTTPException(409, "Opening must not exceed the certificate principal or predate it")
        if await db.bg_master.find_one({"company_id": cid, "linked_fd_id": source["id"]}, {"_id": 0, "id": 1}):
            raise HTTPException(409, "Linked guarantee history needs source review before converting this deposit")
    first = None if repost and kind == "stock" else await first_activity(cid, kind, source["id"], sid, entry.get("wp_stage_id"))
    if first and (kind in ("stock", "loan", "fd") or entry["effective_date"] > first):
        raise HTTPException(409, "Opening conflicts with recorded source activity; existing history will not be rewritten")
    return source, sid


async def post_native(user, entry, source):
    cid, kind, now = user["company_id"], entry["kind"], stamp()
    signed = -entry["amount"] if kind in ("party", "bank") and entry["direction"] == "debit" else entry["amount"]
    event = {"source_id": entry["id"], "effective_date": entry["effective_date"], "amount": signed}
    fields = {"source_opening_balance_id": entry["id"], "opening_events": [event], "updated_at": now}
    if kind.startswith("loan_interest_"):
        await db.loans_v2.update_one({"company_id": cid, "id": source["id"]}, {"$push": {
            "interest_openings": {"source_id": entry["id"], "kind": kind, "effective_date": entry["effective_date"], "amount": entry["amount"]}}})
        return source["id"]
    if kind in ("supplier_retention", "supplier_tax", "salary_arrears"):
        return entry["id"]
    if kind in ("bank", "wallet", "party", "loan", "fd"):
        if kind in ("bank", "wallet", "party"):
            fields.update(opening_balance=entry["amount"], opening_balance_date=entry["effective_date"])
        if kind == "bank":
            fields["opening_balance"] = signed
        if kind == "wallet":
            from wallet_sources import balance_of
            fields.update(opening_date=entry["effective_date"], current_balance=money(await balance_of(source, cid) + entry["amount"]))
        if kind == "party":
            fields.update(opening_balance_type="dr" if signed < 0 else "cr", assigned_site_id=entry["site_id"])
        if kind == "loan":
            fields["principal_basis"] = "opening_balance"
        if kind == "fd":
            fields["funding_basis"] = "opening_balance"
        await db[KINDS[kind]["collection"]].update_one({"company_id": cid, "id": source["id"]}, {"$set": fields})
    elif kind == "stock":
        from material_movements import record_movement, move_lines
        from item_identity import reject_service_items
        await reject_service_items(user["company_id"], [source["id"]])
        line = {"item_id": source["id"], "item_name": source["name"],
            "unit": entry.get("unit") or source.get("base_unit") or source.get("unit"), "quantity": entry["quantity"],
            "rate": entry["amount"] / entry["quantity"], "amount": entry["amount"], "wp_stage_id": entry.get("wp_stage_id")}
        if not line["unit"]:
            raise HTTPException(409, "Choose the unit for this opening stock")
        movement = await record_movement(user, entry["site_id"], "opening_stock", entry["effective_date"], [line], source_opening_balance_id=entry["id"])
        await move_lines(user, entry["site_id"], [line], 1)
        fields["native_source_id"] = movement["id"]
    elif kind == "staff_advance":
        doc = {"id": entry["id"], "company_id": cid, "staff_party_id": source["id"], "staff_name": source["name"],
            "site_id": entry["site_id"], "advance_date": entry["effective_date"], "advance_no": entry["reference"],
            "amount": entry["amount"], "remaining_amount": entry["amount"], "settled_amount": 0,
            "purpose": entry["notes"], "remarks": entry["reference"], "financial_contract_version": 2,
            "status": "outstanding", "source_opening_balance_id": entry["id"], "source_payment_id": None,
            "bank_account_id": None, "is_cash": False, "checked_status": "unchecked",
            "created_by": user["id"], "created_at": now, "updated_at": now}
        await db.staff_advances.insert_one(dict(doc))
        fields["native_source_id"] = entry["id"]
    return fields.get("native_source_id", source["id"] if kind != "government" else entry["id"])