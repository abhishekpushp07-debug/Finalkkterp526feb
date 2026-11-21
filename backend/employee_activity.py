"""Kisne kya badla aur kaunsi photo lagayi/hatayi — per employee, per day.

Edits come from the global audit trail (every save is recorded there with its user); one save that touched
several records (bill + stock + ledger) is ONE edit, shown by its main entry. Photos come from the file register.
Only links and short labels are returned — never file bytes or thumbnails (owner rule: no double photo data)."""
import json

from deps import raw_db

# Rows the system writes as a side effect, or that other columns already show (checks, photos).
NOT_EDITS = ["report_versions", "inventory_stock", "uploaded_files", "verification_audit", "permissions", "site_status_events",
             "employee_day_time", "employee_screen_time", "employee_daily_reports", "upload_sessions", "upload_chunks",
             "user_settings", "saved_filters", "loan_schedule_v2", "budget_audit"]   # personal screen settings + derived logs
# Field changes that are not an employee's edit: opening a record, checking, photos, counters, timestamps.
NOISE_FIELDS = ["revision", "pending", "updated_at", "updated_by", "updated_by_name", "access_revision", "first_opened_at",
                "opened_by", "open_count", "page_session_id", "last_opened_at", "name_key", "name_lower", "native_source_id",
                "attachments", "checked_status", "checked_at", "checked_by", "checked_by_name", "checker_comment",
                "flag_reason", "flagged_at", "flagged_by", "flagged_by_name", "flag_cleared_at", "flag_cleared_by",
                "current_balance", "avg_rate", "status_change_at"]
# When one save touched several records, the first of these is the entry shown.
PRIMARY = ("bills", "challans", "payments", "expenses", "other_expenses", "roznamcha_expenses", "govt_receipts", "p2_deals", "p2_receipts",
           "salary_payments", "salary_slips", "staff_advances", "loan_payments_v2", "loan_disbursements_v2", "loans_v2", "fd_cash_movements",
           "fd_master", "bg_charges", "bg_master", "other_income", "site_transfers_v2", "stock_counts", "opening_balances", "special_expenses",
           "monthly_budgets", "roznamcha_entries", "parties", "items", "item_categories", "units", "sites", "projects", "bank_accounts",
           "users", "roles", "designations", "roznamcha_wallets", "stock_transactions")
NUMBER_FIELDS = ("bill_no", "challan_no", "payment_no", "expense_no", "receipt_no", "advance_no", "transfer_no", "loan_no",
                 "deal_no", "fd_no", "bg_no", "ra_bill_no", "reference_no", "code")
NAME_FIELDS = ("name", "party_name", "item_name", "staff_name", "paid_to", "lender_name", "loan_name", "bank_name",
               "beneficiary_name", "received_from", "destination_site_name", "site_name", "purpose")
AMOUNT_FIELDS = ("grand_total", "total_amount", "net_amount", "amount", "principal_amount", "gross_amount")
PARENT_FIELDS = ("p2_deal_id", "loan_id", "wallet_id")
_SUMMARY_FIELDS = NUMBER_FIELDS + NAME_FIELDS + AMOUNT_FIELDS + PARENT_FIELDS


def _ist_day(field):
    parsed = {"$dateFromString": {"dateString": f"${field}", "onError": None, "onNull": None}}
    return {"$dateToString": {"format": "%Y-%m-%d", "timezone": "+05:30", "date": parsed}}


def _is_real_edit():
    """An update counts only if it changed at least one field outside NOISE_FIELDS."""
    changed = {"$filter": {"input": {"$objectToArray": {"$ifNull": ["$changed_fields", {}]}}, "cond": {"$not": [{"$in": ["$$this.k", NOISE_FIELDS]}]}}}
    return {"$or": [{"$ne": ["$action", "updated"]}, {"$gt": [{"$size": changed}, 0]}]}


def _edit_match(company_id, first, after, user_id=None):
    return {"company_id": company_id, "audit_version": 2, "created_at": {"$gte": first, "$lt": after},
            "module_name": {"$nin": NOT_EDITS}, **({"user_id": user_id} if user_id else {"user_id": {"$nin": [None, "system"]}})}


async def edit_counts(company_id, first, after, user_id=None):
    """(user, IST day) -> number of saves. One save = one edit, however many records it touched."""
    pipeline = [{"$match": _edit_match(company_id, first, after, user_id)},
                {"$match": {"$expr": _is_real_edit()}},
                {"$group": {"_id": {"u": "$user_id", "d": _ist_day("created_at"), "k": {"$ifNull": ["$command_id", "$id"]}}}},
                {"$group": {"_id": {"u": "$_id.u", "d": "$_id.d"}, "n": {"$sum": 1}}}]
    rows = await raw_db.audit_logs.aggregate(pipeline, maxTimeMS=20000).to_list(None)
    return {(r["_id"]["u"], r["_id"]["d"]): r["n"] for r in rows}


async def photo_counts(company_id, first, after, user_id=None):
    """(user, IST day) -> photos/PDFs added + removed."""
    counts = {}
    for who, when in (("uploaded_by", "uploaded_at"), ("deleted_by", "deleted_at")):
        pipeline = [{"$match": {"company_id": company_id, when: {"$gte": first, "$lt": after}, who: user_id or {"$ne": None}}},
                    {"$group": {"_id": {"u": f"${who}", "d": _ist_day(when)}, "n": {"$sum": 1}}}]
        for r in await raw_db.uploaded_files.aggregate(pipeline, maxTimeMS=20000).to_list(None):
            key = (r["_id"]["u"], r["_id"]["d"])
            counts[key] = counts.get(key, 0) + r["n"]
    return counts


def _short(value):
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str)
    return text if len(text) <= 140 else text[:137] + "…"


def _summary(row):
    values = {**(row.get("old_values") or {}), **(row.get("new_values") or {})}

    def pick(fields):
        return next((values[f] for f in fields if values.get(f) not in (None, "")), None)
    amount = next((values[f] for f in AMOUNT_FIELDS if isinstance(values.get(f), (int, float))), None)
    return {"number": pick(NUMBER_FIELDS), "name": pick(NAME_FIELDS), "amount": amount, "parent_id": pick(PARENT_FIELDS)}


def _changes(row):
    if row.get("action") != "updated":
        return []
    fields = [(k, v) for k, v in (row.get("changed_fields") or {}).items() if k not in NOISE_FIELDS and not k.startswith("_")]
    return [{"field": k, "old": _short((v or {}).get("old")), "new": _short((v or {}).get("new"))} for k, v in fields[:12]]


def _rank(module):
    return PRIMARY.index(module) if module in PRIMARY else len(PRIMARY) - 1


async def edit_list(company_id, first, after, user_id):
    projection = {"_id": 0, "id": 1, "created_at": 1, "action": 1, "module_name": 1, "record_id": 1, "command_id": 1, "changed_fields": 1,
                  **{f"new_values.{f}": 1 for f in _SUMMARY_FIELDS}, **{f"old_values.{f}": 1 for f in _SUMMARY_FIELDS}}
    rows = await raw_db.audit_logs.aggregate([
        {"$match": _edit_match(company_id, first, after, user_id)}, {"$match": {"$expr": _is_real_edit()}},
        {"$sort": {"created_at": 1, "id": 1}}, {"$limit": 3000}, {"$project": projection}], maxTimeMS=20000).to_list(None)
    saves = {}
    for row in rows:
        saves.setdefault(row.get("command_id") or row["id"], []).append(row)
    edits = []
    for group in saves.values():
        main = min(group, key=lambda r: _rank(r["module_name"]))
        also = sorted({r["module_name"] for r in group if r["module_name"] != main["module_name"]})
        edits.append({"at": group[0]["created_at"], "action": main.get("action"), "module": main["module_name"], "record_id": main.get("record_id"),
                      **_summary(main), "changes": _changes(main), "also": also})
    return sorted(edits, key=lambda e: e["at"], reverse=True)


async def photo_list(company_id, first, after, user_id):
    projection = {"_id": 0, "id": 1, "module": 1, "entity_id": 1, "original_name": 1, "kind": 1, "size": 1,
                  "uploaded_by": 1, "uploaded_at": 1, "deleted_by": 1, "deleted_at": 1}
    rows = await raw_db.uploaded_files.find({"company_id": company_id, "$or": [
        {"uploaded_by": user_id, "uploaded_at": {"$gte": first, "$lt": after}},
        {"deleted_by": user_id, "deleted_at": {"$gte": first, "$lt": after}}]}, projection).to_list(2000)
    photos = []
    for r in rows:
        base = {"file_id": r["id"], "module": r.get("module"), "entity_id": r.get("entity_id"), "file_name": r.get("original_name"),
                "kind": r.get("kind"), "size": r.get("size")}
        if r.get("uploaded_by") == user_id and first <= (r.get("uploaded_at") or "") < after:
            photos.append({**base, "action": "added", "at": r["uploaded_at"]})
        if r.get("deleted_by") == user_id and first <= (r.get("deleted_at") or "") < after:
            photos.append({**base, "action": "removed", "at": r["deleted_at"]})
    await _label_entries(company_id, photos)
    return sorted(photos, key=lambda p: p["at"], reverse=True)


async def _label_entries(company_id, photos):
    """Entry number / name for each photo's entry, one small read per module (labels only)."""
    from documents.service import MODULES
    by_module = {}
    for p in photos:
        by_module.setdefault(p["module"], set()).add(p["entity_id"])
    for module, ids in by_module.items():
        if module not in MODULES:
            continue
        fields = {f: 1 for f in _SUMMARY_FIELDS}
        docs = await raw_db[MODULES[module]["collection"]].find({"company_id": company_id, "id": {"$in": list(ids)}}, {"_id": 0, "id": 1, **fields}).to_list(len(ids))
        found = {d["id"]: _summary({"new_values": d}) for d in docs}
        for p in photos:
            if p["module"] == module:
                # An entry that no longer exists gets no link.
                p.update(found.get(p["entity_id"], {"number": None, "name": None, "amount": None, "parent_id": None, "missing": True}))
