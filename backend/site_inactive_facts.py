"""What a site holds: every collection that carries its id is counted, summed and fingerprinted."""
import asyncio
import hashlib

import bson

from deps import raw_db

# collection -> (label, entry-date field, amount field)
ENTRY_TYPES = {
    "bills": ("Bills", "bill_date", "grand_total"),
    "challans": ("Challans", "challan_date", "grand_total"),
    "payments": ("Payments", "payment_date", "amount"),
    "expenses": ("Daily Kharch", "expense_date", "amount"),
    "govt_receipts": ("Govt Receipts", "receipt_date", "gross_amount"),
    "govt_receipt_events": ("Govt Receipt Events", "date", "amount"),
    "other_income": ("Other Income", "income_date", "total_amount"),
    "roznamcha_expenses": ("Wallet Expenses", "expense_date", "amount"),
    "roznamcha_entries": ("Wallet Cash Entries", "entry_date", "amount"),
    "salary_slips": ("Salary Slips", "salary_date", "net_salary"),
    "salary_payments": ("Salary Payments", "payment_date", "amount"),
    "staff_advances": ("Staff Advances", "advance_date", "amount"),
    "staff_advance_settlements": ("Advance Settlements", "settlement_date", "amount"),
    "stock_transactions": ("Stock Movements", "txn_date", "total_amount"),
    "inventory_stock": ("Stock Balances", None, "value"),
    "stock_counts": ("Stock Counts", "count_date", None),
    "site_transfers_v2": ("Site Transfers", "transfer_date", "total_amount"),
    "loans_v2": ("Loans", "start_date", "principal_amount"),
    "loan_disbursements_v2": ("Loan Disbursements", "date", "amount"),
    "fd_master": ("Fixed Deposits", "start_date", "principal_amount"),
    "fd_income": ("FD Income", "income_date", "amount"),
    "fd_cash_movements": ("FD Cash Movements", "movement_date", "amount"),
    "bg_master": ("Bank Guarantees", "issue_date", "bg_amount"),
    "bg_lien_events": ("BG Lien Events", "date", "lien_amount"),
    "p2_receipts": ("P2 Receipts", "receipt_date", "amount_received"),
    "p2_expenses": ("P2 Expenses", "expense_date", "amount"),
    "opening_balances": ("Opening Balances", "effective_date", "amount"),
    "pc_entries": ("PC", "pc_date", "amount"),
    "bill_retention_events": ("Retention Events", "effective_date", "amount"),
    "bill_withholding_remittances": ("Individual TDS deposits", "remittance_date", "amount"),
}
SITE_FIELDS = {"site_transfers_v2": ("source_site_id", "destination_site_id")}
CHECKED = ("bills", "challans", "payments", "expenses", "govt_receipts", "roznamcha_expenses")
# Logs, caches and derived tables are not entries: they may be rebuilt at any time.
NOT_ENTRIES = {
    "sites", "site_status_events", "site_status_claims", "companies", "users", "user_settings", "saved_filters",
    "audit_logs", "master_audit_trails", "budget_audit", "loan_interest_audit", "verification_audit", "backup_logs", "backup_records",
    "business_commands", "business_locks", "business_read_versions", "upload_sessions", "upload_chunks", "uploaded_files", "storage_jobs",
    "site_photo_plans", "photo_purge_register", "photo_delete_switch", "owner_alerts", "photo_archive_register", "photo_archive_runs",
    "daily_summary", "report_jobs_v1", "report_snapshots_daily_v1", "report_snapshots_monthly_v1", "report_versions", "export_jobs", "ci_runs",
    "universal_book_parts", "dues_book_file_parts",   # index review 12 Dec: made report files (no site id), each read cost ~1 s
}
NOT_ENTRY_PREFIXES = ("system.", "ceo_", "it1", "perf_guard")
_gate = asyncio.Semaphore(12)


def label_of(name):
    return ENTRY_TYPES[name][0] if name in ENTRY_TYPES else name.replace("_", " ").title()


async def entry_collections():
    names = await raw_db.list_collection_names()
    return sorted(n for n in names if n not in NOT_ENTRIES and not n.startswith(NOT_ENTRY_PREFIXES))


def site_match(name, company_id, site_id):
    refs = [{field: site_id} for field in SITE_FIELDS.get(name, ("site_id",))]
    return {"company_id": company_id, **(refs[0] if len(refs) == 1 else {"$or": refs})}


async def _ledger_row(name, company_id, site_id, fingerprint):
    async with _gate:
        collection, match = raw_db[name], site_match(name, company_id, site_id)
        count = await collection.count_documents(match)
        if not count:
            return None
        _, date_field, amount_field = ENTRY_TYPES.get(name, (None, None, None))
        group = {"_id": None}
        if amount_field:
            group["amount"] = {"$sum": f"${amount_field}"}
        if date_field:
            group["last"] = {"$max": f"${date_field}"}
        if name in CHECKED:
            group["unchecked"] = {"$sum": {"$cond": [{"$ne": ["$checked_status", "checked"]}, 1, 0]}}
        found = (await collection.aggregate([{"$match": match}, {"$group": group}]).to_list(1))[0] if len(group) > 1 else {}
        row = {"key": name, "label": label_of(name), "count": count,
               "amount": round(float(found["amount"] or 0), 2) if amount_field else None,
               "last_date": found.get("last"), "unchecked": found.get("unchecked", 0)}
        if fingerprint:
            digest = hashlib.sha256()
            async for doc in collection.find(match).sort("_id", 1):
                digest.update(bson.encode(doc))
            row["fingerprint"] = digest.hexdigest()
        return row


async def site_ledger(company_id, site_id, fingerprint=False):
    """One row per collection that holds entries of this site."""
    rows = await asyncio.gather(*(_ledger_row(n, company_id, site_id, fingerprint) for n in await entry_collections()))
    known = list(ENTRY_TYPES)
    return sorted((r for r in rows if r), key=lambda r: (known.index(r["key"]) if r["key"] in known else len(known), r["key"]))


async def site_photos(company_id):
    """Photos per site, counted from the entries that carry them (the entry decides the site, not the tag)."""
    totals = {}

    async def read(name, field):
        async with _gate:
            rows = await raw_db[name].aggregate([
                {"$match": {"company_id": company_id, "attachments.0": {"$exists": True}}},
                {"$unwind": "$attachments"},
                {"$group": {"_id": f"${field}", "count": {"$sum": 1}, "bytes": {"$sum": {"$ifNull": ["$attachments.size", 0]}}}},
            ]).to_list(None)
        for row in rows:
            bucket = totals.setdefault(row["_id"], {"count": 0, "bytes": 0})
            bucket["count"] += row["count"]
            bucket["bytes"] += int(row["bytes"] or 0)

    from documents.service import MODULES
    await asyncio.gather(*(read(cfg["collection"], cfg["site"]) for cfg in MODULES.values() if cfg["site"]))
    # Photos deleted for ever are still named on their entries (entries are never written): they are not counted as held.
    gone = await raw_db.photo_purge_register.aggregate([
        {"$match": {"company_id": company_id, "status": {"$in": ["deleted", "blanked", "missing"]}, "removed_earlier": {"$ne": True}}},
        {"$group": {"_id": "$site_id", "count": {"$sum": 1}, "bytes": {"$sum": "$size"}}}]).to_list(None)
    for row in gone:
        bucket = totals.setdefault(row["_id"], {"count": 0, "bytes": 0})
        bucket["count"] = max(0, bucket["count"] - row["count"])
        bucket["bytes"] = max(0, bucket["bytes"] - int(row["bytes"] or 0))
    return totals


async def sites_summary(company_id):
    """Entries, last entry date and unchecked count for every site in a few grouped reads."""
    summary = {}

    async def read(name, field):
        _, date_field, _ = ENTRY_TYPES.get(name, (None, None, None))
        group = {"_id": f"${field}", "count": {"$sum": 1}}
        if date_field:
            group["last"] = {"$max": f"${date_field}"}
        if name in CHECKED:
            group["unchecked"] = {"$sum": {"$cond": [{"$ne": ["$checked_status", "checked"]}, 1, 0]}}
        async with _gate:
            rows = await raw_db[name].aggregate([{"$match": {"company_id": company_id, field: {"$nin": [None, ""]}}}, {"$group": group}]).to_list(None)
        for row in rows:
            bucket = summary.setdefault(row["_id"], {"entries": 0, "last_entry_date": None, "unchecked": 0})
            bucket["entries"] += row["count"]
            bucket["unchecked"] += row.get("unchecked", 0)
            if row.get("last") and (not bucket["last_entry_date"] or str(row["last"]) > bucket["last_entry_date"]):
                bucket["last_entry_date"] = str(row["last"])

    names = await entry_collections()
    await asyncio.gather(*(read(n, f) for n in names for f in SITE_FIELDS.get(n, ("site_id",))))
    return summary


async def entries_since(company_id, site_id, since):
    """Entries saved on this site after it became inactive."""
    if not since:
        return 0

    async def count(name):
        async with _gate:
            return await raw_db[name].count_documents({**site_match(name, company_id, site_id), "created_at": {"$gte": since}})

    return sum(await asyncio.gather(*(count(n) for n in await entry_collections())))


NUMBER_FIELDS = ("bill_no", "challan_no", "payment_no", "expense_no", "receipt_no", "entry_no")


async def pending_entries(company_id, site_id, limit=50):
    """Entries of this site still waiting in Checking, newest first."""
    async def read(name):
        label, date_field, amount_field = ENTRY_TYPES[name]
        match = {**site_match(name, company_id, site_id), "checked_status": {"$ne": "checked"}}
        async with _gate:
            docs = await raw_db[name].find(match, {"_id": 0}).sort(date_field, -1).limit(limit).to_list(limit)
        return [{"type": label, "id": d.get("id"), "number": next((d[f] for f in NUMBER_FIELDS if d.get(f)), ""),
                 "date": d.get(date_field), "party": d.get("party_name") or d.get("paid_to_name") or "",
                 "amount": d.get(amount_field)} for d in docs]

    rows = [row for group in await asyncio.gather(*(read(name) for name in CHECKED)) for row in group]
    return sorted(rows, key=lambda row: str(row["date"] or ""), reverse=True)[:limit]
