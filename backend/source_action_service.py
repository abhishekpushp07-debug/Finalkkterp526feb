"""Explicit source edit authority and bounded correction choices for existing records."""
from fastapi import HTTPException
from deps import db
from access_control.record_scope import authorized_record, can_view
from transaction_queries import assert_site_access
from source_corrections import recheck_update, dated
from deposit_positions import deposit_position, lien_total


def can_edit(user, resource, module=None):
    """Owner rule: corrections and reversals only by the owner or a user with the Edit right."""
    return bool(user.get("is_owner") or user.get("is_super_admin") or f"{resource}.edit" in user.get("permission_keys", []))


async def action_options(user, module, source, resource, deleted=False):
    if deleted or not can_edit(user, resource, module):
        return []
    scope = {"company_id": user["company_id"]}
    def option(key, title, **more):
        return {"key": key, "title": title, "permission": f"{resource}.edit", **more}
    options = []
    if module == "expenses":
        from daily_kharch import wallet_kharch_options
        if wallet_kharch_options(source):
            options.append(option("reverse_kharch", "Reverse Daily Kharch and return cash to wallet"))
    if module == "roznamcha_expenses" and source.get("amount", 0) > 0 and not source.get("reverses_expense_id"):
        existing = await db.roznamcha_expenses.find_one({**scope, "reverses_expense_id": source["id"]}, {"_id": 0, "id": 1})
        if not existing:
            from wallet_sources import get_wallet_source
            try:
                await get_wallet_source(user, source["wallet_id"], active=False)
                options.append(option("reverse_expense", "Reverse cash expense and restore cash"))
            except HTTPException:
                pass
    if module == "p2_deals" and user.get("is_admin"):
        from p2_source_evidence import cancellable_posting
        if await cancellable_posting(source):
            options.append(option("cancel_recorded_posting", "Cancel uncollected recorded posting"))
    if module == "equipment":
        from transaction_queries import site_scope
        site_query = site_scope(user)
        if "site_id" in site_query:
            scope["id"] = site_query["site_id"]
        rows = await db.sites.find({**scope, "status": "active"}, {"_id": 0, "id": 1, "name": 1}).limit(501).to_list(501)
        if len(rows) > 500:
            return []
        targets = [{"id": r["id"], "label": r["name"]} for r in rows if r["id"] != source.get("current_site_id")]
        if targets:
            options.append(option("assign_site", "Change equipment assignment", targets=targets))
    from rejected_rule import counts as _counts
    if module == "fd_master" and not _counts(source):
        pass
    elif module == "fd_master":
        if source.get("funding_basis") == "record_only":
            if source["status"] == "ACTIVE":
                options.append(option("close_record", "Close record-only deposit"))
        else:
            if source["status"] == "ACTIVE":
                options.append(option("release", "Release FD principal", amount=True, interest=True, principal_loss=True))
            rows = (await deposit_position(source))["movements"]
            reversed_ids = {r.get("reverses_movement_id") for r in rows}
            active = [r for r in rows if not r.get("reverses_movement_id") and r["id"] not in reversed_ids]
            if active:
                r = active[-1]
                options.append(option("reverse_release", "Reverse latest FD release", targets=[{"id": r["id"], "label": f"{r['movement_date']} · {r['amount']:.2f}"}]))
    elif module == "bg_master" and source.get("linked_fd_id") and source["status"] == "ACTIVE" and _counts(source):
        options.append(option("change_lien", "Change pledged FD collateral", amount=True))
    elif module == "staff_advances" and source.get("financial_contract_version") == 2:
        from rejected_rule import counting
        rows = await db.staff_advance_settlements.find(counting({**scope, "advance_id": source["id"]}), {"_id": 0}).limit(1001).to_list(1001)
        if len(rows) > 1000:
            return []
        reversed_ids = {r.get("reverses_settlement_id") for r in rows}
        from access_control.salary_scope import salary_scope
        salary_ids = [r["salary_slip_id"] for r in rows if r.get("salary_slip_id")]
        visible_slips = set()
        if can_edit(user, "finance.salary") and can_view(user, "finance.salary"):
            visible_slips = {r["id"] for r in await db.salary_slips.find({"company_id": user["company_id"],
                "id": {"$in": salary_ids}, **salary_scope(user)}, {"_id": 0, "id": 1}).limit(1000).to_list(1000)}
        targets = [{"id": r["id"], "label": f"{r['settlement_date']} · {r['settlement_type']} · {r['amount']:.2f}"} for r in rows
                   if r["amount"] > 0 and not r.get("reverses_settlement_id") and r["id"] not in reversed_ids
                   and (r["settlement_type"] != "salary_recovery" or r.get("salary_slip_id") in visible_slips)]
        if targets:
            options.append(option("reverse_settlement", "Reverse advance settlement", targets=targets))
    elif module == "loans_v2" and source.get("interest_contract_version") == 2 and source["status"] == "active":
        from rejected_rule import counting
        rows = await db.loan_disbursements_v2.find(counting({**scope, "loan_id": source["id"]}), {"_id": 0}).limit(1001).to_list(1001)
        if len(rows) > 1000:
            return []
        reversed_ids = {r.get("reverses_drawdown_id") for r in rows}
        targets = [{"id": r["id"], "label": f"{r['date']} · {r['amount']:.2f}"} for r in rows
                   if r.get("event_type") == "drawdown" and r["id"] not in reversed_ids]
        if targets:
            options.append(option("reverse_drawdown", "Reverse loan drawdown", targets=targets))
    return options


async def perform_correction(module, record_id, req, user):
    source, resource, _ = await authorized_record(user, module, record_id)
    if not can_edit(user, resource, module):
        raise HTTPException(403, "Source edit permission required")
    # Authorization failures are not business-state conflicts. Evaluate every
    # affected source's authority before filtering available correction choices.
    if module == "equipment" and req.action == "assign_site":
        if not req.target_id:
            raise HTTPException(400, "Choose the target site")
        assert_site_access(user, req.target_id)
    if module == "staff_advances" and req.action == "reverse_settlement":
        original = await db.staff_advance_settlements.find_one({"company_id": user["company_id"],
            "advance_id": record_id, "id": req.target_id}, {"_id": 0})
        if original and original.get("settlement_type") == "salary_recovery":
            if not can_edit(user, "finance.salary") or not can_view(user, "finance.salary"):
                raise HTTPException(403, "Salary view and edit permissions required for recovery reversal")
            slip = await db.salary_slips.find_one({"company_id": user["company_id"], "id": original["salary_slip_id"]}, {"_id": 0})
            if not slip:
                raise HTTPException(409, "Original salary source is missing")
            from access_control.salary_scope import assert_salary_record
            assert_salary_record(user, slip)
    options = await action_options(user, module, source, resource)
    action = next((a for a in options if a["key"] == req.action), None)
    if not action or (action.get("targets") and req.target_id not in {r["id"] for r in action["targets"]}):
        raise HTTPException(409, "Correction is unavailable or its original source has already changed")
    if action.get("amount") and req.amount is None:
        raise HTTPException(400, "Enter the correction amount")
    if module == "fd_master":
        from fd_lifecycle import release_deposit, reverse_release, close_deposit
        if req.action == "close_record":
            from types import SimpleNamespace
            return await close_deposit(record_id, SimpleNamespace(close_date=req.date.isoformat(), amount_received=0,
                interest_earned=0, principal_loss=0, reason=req.reason, interest_to_site=True), user)
        return await (release_deposit(source, req, user) if req.action == "release" else reverse_release(source, req, user))
    if module == "staff_advances":
        from advance_reversals import reverse_settlement
        return await reverse_settlement(source, req, user)
    if module == "roznamcha_expenses":
        from wallet_expense_reversals import reverse_cash_expense
        return await reverse_cash_expense(source, req, user)
    if module == "expenses":
        from daily_kharch import reverse_daily_kharch
        return await reverse_daily_kharch(source, req, user)
    if module == "loans_v2":
        from loan_commands import reverse_drawdown
        return await reverse_drawdown(source, req, user)
    if module == "equipment":
        from equipment_sources import record_assignment
        from material_movements import valid_site
        await valid_site(user, req.target_id)
        await record_assignment({**source, "current_site_id": req.target_id}, source, user, req.date.isoformat(), req.reason)
        await db.equipment.update_one({"company_id": user["company_id"], "id": record_id}, recheck_update({"current_site_id": req.target_id}))
        return {"message": "Equipment reassigned; earlier dated charges unchanged", "equipment_id": record_id}
    if module == "p2_deals":
        from p2_source_evidence import cancel_recorded_posting
        return await cancel_recorded_posting(source, req, user)
    # BG explicit collateral is not cash; legacy links without a recorded amount
    # remain conservatively full-principal until this authorized change.
    from rejected_rule import counting
    fd = await db.fd_master.find_one(counting({"company_id": user["company_id"], "id": source["linked_fd_id"]}), {"_id": 0})
    if not fd or fd["status"] != "ACTIVE":
        raise HTTPException(409, "Active linked FD required")
    assert_site_access(user, fd["site_id"])
    position = await deposit_position(fd)
    when = dated(req, max([source["issue_date"], source.get("lien_changed_date", source["issue_date"]),
                           *[r["movement_date"] for r in position["movements"]]]))
    if req.amount + await lien_total(fd, exclude_bg=record_id) > position["principal_remaining"]:
        raise HTTPException(409, "Collateral exceeds remaining unpledged FD principal")
    import uuid
    from datetime import datetime, timezone
    event = {"id": str(uuid.uuid4()), "company_id": user["company_id"], "bg_id": record_id,
        "fd_id": fd["id"], "site_id": source["site_id"], "date": when,
        "previous_lien": source.get("lien_amount", fd["principal_amount"]), "lien_amount": req.amount,
        "reason": req.reason, "created_by": user["id"], "created_at": datetime.now(timezone.utc).isoformat()}
    await db.bg_lien_events.insert_one(dict(event))
    await db.bg_master.update_one({"company_id": user["company_id"], "id": record_id}, recheck_update({"lien_amount": req.amount, "lien_changed_date": when}))
    return {"message": "Guarantee collateral changed without cash posting; checking required", "event": event}