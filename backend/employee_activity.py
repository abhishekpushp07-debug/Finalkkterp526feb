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
                "flag_reason", "flagged_at", "flagged_by", "flagged_by_name", "flag_cleared_at", "flag_cleared_by", "flag_kind",
                "current_balance", "avg_rate", "status_change_at"]
# When one save touched several records, the first of these is the entry shown.
PRIMARY = ("bills", "challans", "payments", "expenses", "other_expenses", "roznamcha_expenses", "pc_entries", "govt_receipts", "p2_deals", "p2_receipts",
           "salary_payments", "salary_tds_deposits", "salary_slips", "staff_advances", "loan_payments_v2", "loan_disbursements_v2", "loans_v2", "fd_cash_movements",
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


# Business entries (a save on anything else is a master / setting change). The label is all the daily report shows: counts, never details.
ENTRY_LABELS = {"bills": "Bill", "challans": "Challan", "payments": "Payment", "expenses": "Daily Kharch", "other_expenses": "Other expense",
                "roznamcha_expenses": "Wallet kharch", "pc_entries": "PC", "govt_receipts": "Govt receipt", "p2_deals": "P2 deal", "p2_receipts": "P2 collection",
                "salary_payments": "Salary payment", "salary_tds_deposits": "Salary TDS deposit", "salary_slips": "Salary slip", "staff_advances": "Staff advance", "loan_payments_v2": "Loan repayment",
                "loan_disbursements_v2": "Loan drawdown", "loans_v2": "Loan", "fd_cash_movements": "FD movement", "fd_master": "FD", "bg_charges": "BG charge",
                "bg_master": "BG", "other_income": "Other income", "site_transfers_v2": "Site transfer", "stock_counts": "Stock count",
                "opening_balances": "Opening balance", "special_expenses": "Special expense", "monthly_budgets": "Budget",
                "roznamcha_entries": "Wallet top-up / transfer", "stock_transactions": "Stock entry"}
# Rows another entry posts as its side effect: they make a save a "new entry" only when they are the entry itself (a GRN, a top-up).
POSTINGS = {"stock_transactions", "roznamcha_entries"}
REJECTED = ["rejected", "flagged"]


def _main_row(rows):
    """The entry a save is about: what it created (a payment also updates its bills), else the main record it changed."""
    top = min(rows, key=lambda r: _rank(r["m"]))
    made = [r for r in rows if r["a"] == "created" and r["m"] in ENTRY_LABELS and (r["m"] == top["m"] or r["m"] not in POSTINGS)]
    return min(made, key=lambda r: _rank(r["m"])) if made else top


SITE_OF = {"$ifNull": ["$site_id", {"$ifNull": ["$new_values.source_site_id", "$new_values.office_site_id"]}]}


async def save_counts(company_id, first, after, user_id=None):
    """(user, IST day) -> {edits, made, changed, masters, by_type, sites, first_entry_at, last_entry_at}.
    One save = one count, however many records it touched. Sites and entry times come from entry saves only, never from masters."""
    pipeline = [{"$match": _edit_match(company_id, first, after, user_id)}, {"$match": {"$expr": _is_real_edit()}},
                {"$group": {"_id": {"u": "$user_id", "d": _ist_day("created_at"), "k": {"$ifNull": ["$command_id", "$id"]}},
                            "at": {"$min": "$created_at"}, "rows": {"$addToSet": {"m": "$module_name", "a": "$action", "s": SITE_OF}}}}]
    counts = {}
    async for save in raw_db.audit_logs.aggregate(pipeline, maxTimeMS=20000):
        tally = counts.setdefault((save["_id"]["u"], save["_id"]["d"]), {"edits": 0, "made": 0, "changed": 0, "masters": 0, "by_type": {}, "sites": {},
                                                                         "first_entry_at": None, "last_entry_at": None})
        main = _main_row(save["rows"])
        label = ENTRY_LABELS.get(main["m"])
        tally["edits"] += 1
        if not label:
            tally["masters"] += 1
            continue
        if main["a"] == "created":
            tally["made"] += 1
            tally["by_type"][label] = tally["by_type"].get(label, 0) + 1
        else:
            tally["changed"] += 1
        tally["first_entry_at"] = min(tally["first_entry_at"] or save["at"], save["at"])
        tally["last_entry_at"] = max(tally["last_entry_at"] or save["at"], save["at"])
        for site in {r.get("s") for r in save["rows"] if r.get("s") and r["m"] in ENTRY_LABELS}:
            tally["sites"][site] = tally["sites"].get(site, 0) + 1
    return counts


async def mistake_counts(company_id, first, after, user_id=None):
    """(user, IST day) -> {found, fixed}. Found: a checker rejected or flagged this person's entry.
    Fixed: this person corrected a rejected / flagged entry (the edit sends it back to unchecked)."""
    span = {"company_id": company_id, "audit_version": 2, "created_at": {"$gte": first, "$lt": after}}
    counts = {}

    def bump(person, stamp, field):
        tally = counts.setdefault((person, _day_of(stamp)), {"found": 0, "fixed": 0})
        tally[field] += 1
    caught = raw_db.audit_logs.find({**span, "changed_fields.checked_status.new": {"$in": REJECTED}},
                                    {"_id": 0, "user_id": 1, "created_at": 1, "new_values.created_by": 1, "new_values.updated_by": 1})
    async for row in caught:
        values = row.get("new_values") or {}
        maker = next((p for p in (values.get("updated_by"), values.get("created_by")) if p and p != row.get("user_id")), None)
        if maker and user_id in (None, maker):
            bump(maker, row["created_at"], "found")
    fixes = raw_db.audit_logs.find({**span, "action": "updated", "changed_fields.checked_status.old": {"$in": REJECTED},
                                    "changed_fields.checked_status.new": {"$nin": REJECTED + ["checked"]}, **({"user_id": user_id} if user_id else {})},
                                   {"_id": 0, "user_id": 1, "created_at": 1})
    async for row in fixes:
        if row.get("user_id") not in (None, "system"):
            bump(row["user_id"], row["created_at"], "fixed")
    return counts


def _day_of(stamp):
    from datetime import datetime, timedelta, timezone
    try:
        return datetime.fromisoformat(stamp).astimezone(timezone(timedelta(hours=5, minutes=30))).date().isoformat()
    except (TypeError, ValueError):
        return ""


async def open_mistakes(company_id):
    """maker -> entries that are rejected or flagged right now and still wait for a correction."""
    import asyncio
    from checking_types import TYPES
    names = set(TYPES) | {"challans", "bills", "payments", "expenses", "govt_receipts", "staff_advances", "salary_slips", "roznamcha_expenses"}
    group = [{"$match": {"company_id": company_id, "checked_status": {"$in": REJECTED}}},
             {"$group": {"_id": {"$ifNull": ["$updated_by", "$created_by"]}, "n": {"$sum": 1}}}]
    waiting = {}
    for rows in await asyncio.gather(*(raw_db[name].aggregate(group, maxTimeMS=20000).to_list(None) for name in sorted(names))):
        for row in rows:
            if row["_id"]:
                waiting[row["_id"]] = waiting.get(row["_id"], 0) + row["n"]
    return waiting


CLASSIC_CHECKING = {"challans": {"status": {"$ne": "converted"}}, "bills": {}, "payments": {}, "expenses": {}, "govt_receipts": {},
                    "staff_advances": {}, "salary_slips": {}, "roznamcha_expenses": {}}


async def open_pending(company_id):
    """maker -> his entries that wait in Checking right now (not checked yet, or sent back after a correction). Same population as the Checking screen."""
    import asyncio
    from datetime import datetime, timezone
    from checking_types import TYPES
    row = await raw_db.checking_settings.find_one({"company_id": company_id}, {"_id": 0, "new_types_from": 1})
    live = (row or {}).get("new_types_from") or datetime.now(timezone.utc).isoformat()

    def group(status, extra):
        return [{"$match": {"company_id": company_id, "checked_status": status, **extra}},
                {"$group": {"_id": {"$ifNull": ["$updated_by", "$created_by"]}, "n": {"$sum": 1}}}]
    jobs = [raw_db[name].aggregate(group("unchecked", extra), maxTimeMS=20000).to_list(None) for name, extra in CLASSIC_CHECKING.items()]
    # The newer types also wait when the mark was never written (the Checking screen reads them the same way).
    jobs += [raw_db[name].aggregate(group({"$in": ["unchecked", None]}, {"is_deleted": {"$ne": True}, **(cfg.get("filter") or {}), "created_at": {"$gte": live}}),
                                    maxTimeMS=20000).to_list(None) for name, cfg in TYPES.items()]
    waiting = {}
    for rows in await asyncio.gather(*jobs):
        for r in rows:
            if r["_id"]:
                waiting[r["_id"]] = waiting.get(r["_id"], 0) + r["n"]
    return waiting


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
