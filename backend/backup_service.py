"""Company backups: consistent snapshot → encrypted file on this server + verified off-server copy → one-button restore.

Backup = every document stored under the company's id (all collections, incl. ones added later) + the company profile.
Restore puts the company's business data back exactly; logins, roles, settings of people and the audit trail are never
overwritten (restoring must not lock anyone out or erase history). A safety backup of the current data is always taken first,
so every restore can be undone with the same button."""
import asyncio
import gzip
import hashlib
import uuid
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from bson import json_util
from fastapi import HTTPException

import backup_store as store
from deps import raw_db

IST = ZoneInfo("Asia/Kolkata")
NEVER_COPIED = {"business_locks", "backup_records", "backup_runs", "backup_logs", "company_reset_attempts", "lender_statements",
                "upload_sessions", "upload_chunks", "user_pins",
                # Emergency Lock and linked phones: like PINs, never inside a backup file and never rolled back by a restore
                "company_emergency", "owner_app_links", "security_code_guard"}
KEPT_ON_RESTORE = {"companies", "users", "user_pins", "company_emergency", "owner_app_links", "security_code_guard", "roles", "role_has_permissions", "user_has_roles", "user_has_direct_permissions", "permissions",
                   "designations", "user_settings", "audit_logs", "ceo_support_tickets", "ceo_broadcasts", "ceo_audit_logs",
                   "business_read_versions", "report_versions", "owner_alerts", "owner_alert_settings", "owner_mail_log",
                   # photos deleted for ever stay deleted: their register, the site counts and the switch are never rolled back
                   "photo_purge_register", "site_photo_plans", "photo_delete_switch", "storage_jobs",
                   # photos moved to the archive stay there: where each one lives is never rolled back
                   "photo_archive_register", "photo_archive_runs"}
MODULES = [
    ("Bills & challans", ("bills", "challans", "bill_retention_events", "bill_withholding_remittances", "labour_register", "labour_deals", "subcontracts")),
    ("Payments & advances", ("payments", "staff_advances", "staff_advance_settlements")),
    ("Govt receipts & income", ("govt_receipts", "govt_receipt_events", "other_income", "receivable_entries")),
    ("Expenses & cash wallets", ("expenses", "roznamcha_", "verification_audit")),
    ("Stock", ("stock_", "inventory_stock")),
    ("Salary", ("salary_",)),
    ("Loans, FD & BG", ("loan", "fd_", "bg_")),
    ("P2 deals", ("p2_",)),
    ("PC (govt officers)", ("pc_",)),
    ("Site transfers", ("site_transfers", "transfer_accounting")),
    ("Work programme", ("wp_", "monthly_budgets", "budget_")),
    ("Masters & openings", ("sites", "projects", "parties", "items", "bank_accounts", "units", "party_types", "payment_types", "bill_types",
                            "opening_balances", "item_", "site_party_mappings", "rate_contracts", "service_rates", "hsn_codes", "cost_centers", "departments",
                            "expense_categories", "labour_categories", "vehicles", "equipment", "profit_settings", "saved_filters", "site_works")),
    ("Team & access", ("users", "roles", "role_has_permissions", "user_has_", "permissions", "designations", "user_settings")),
    ("History & system", ("audit_logs", "business_commands", "daily_summary", "number_series", "master_audit_trails", "companies")),
]
DAILY_HOUR_IST = 2
KEEP_DAYS = 30
MAX_UPLOAD_BYTES = 200 * 1024 * 1024
KIND_LABELS = {"daily": "Daily", "manual": "Manual", "pre_restore": "Safety before restore", "pre_reset": "Safety before reset",
               "pre_undo": "Safety before undo", "uploaded": "From downloaded file", "pre_wallet_link": "Safety before wallet → ledger link"}


def module_of(collection):
    for label, keys in MODULES:
        if any(collection == k or (k.endswith("_") and collection.startswith(k)) or (k == "loan" and collection.startswith("loan")) for k in keys):
            return label
    return "Other records"


def modules(counts):
    grouped = {}
    for name, n in counts.items():
        row = grouped.setdefault(module_of(name), {"module": module_of(name), "records": 0, "collections": {}})
        row["records"] += n
        row["collections"][name] = n
    order = [m for m, _ in MODULES] + ["Other records"]
    return sorted(grouped.values(), key=lambda r: order.index(r["module"]))


def now_utc():
    return datetime.now(timezone.utc)


def ist_day(when=None):
    return (when or now_utc()).astimezone(IST).date().isoformat()


def next_daily_run():
    local = now_utc().astimezone(IST)
    run = local.replace(hour=DAILY_HOUR_IST, minute=0, second=0, microsecond=0)
    return (run if run > local else run + timedelta(days=1)).astimezone(timezone.utc).isoformat()


async def _collections():
    return [n for n in await raw_db.list_collection_names() if not n.startswith("system.") and n not in NEVER_COPIED]


async def _revision(cid):
    lock = await raw_db.business_locks.find_one({"_id": cid}, {"_id": 0, "command_id": 1})
    version = await raw_db.business_read_versions.find_one({"_id": cid}, {"_id": 0, "revision": 1}) or {}
    return version.get("revision", 0), (lock or {}).get("command_id")


async def read_company(cid):
    names = await _collections()
    gate = asyncio.Semaphore(8)

    async def one(name):
        async with gate:
            query = {"id": cid} if name == "companies" else {"company_id": cid}
            return name, await raw_db[name].find(query).to_list(None)
    return {name: rows for name, rows in await asyncio.gather(*(one(n) for n in names)) if rows}


async def consistent_snapshot(cid, own_command=None):
    """No save may land while copying: the company revision and save-lock must be unchanged before and after."""
    for attempt in range(4):
        before = await _revision(cid)
        if before[1] and before[1] != own_command:
            await asyncio.sleep(2 + attempt * 2)
            continue
        docs = await read_company(cid)
        if await _revision(cid) == before:
            return docs, before[0]
        await asyncio.sleep(1 + attempt)
    raise HTTPException(423, "Company data kept changing during the copy; backup will retry")


def pack(manifest, docs):
    lines = [json_util.dumps({"manifest": manifest})]
    for name, rows in docs.items():
        lines.extend(json_util.dumps({"c": name, "d": row}) for row in rows)
    return gzip.compress("\n".join(lines).encode(), compresslevel=6)


def unpack(plain):
    lines = gzip.decompress(plain).decode().split("\n")
    manifest = json_util.loads(lines[0])["manifest"]
    docs = {}
    for line in lines[1:]:
        row = json_util.loads(line)
        docs.setdefault(row["c"], []).append(row["d"])
    return manifest, docs


def public(record):
    if not record:
        return None
    out = {k: v for k, v in record.items() if k not in ("_id", "remote_parts", "local_path")}
    out["kind_label"] = KIND_LABELS.get(record.get("kind"), record.get("kind"))
    out["modules"] = modules(record.get("counts", {}))
    return out


async def create_backup(cid, kind, actor=None, *, own_command=None, note=None, docs=None, revision=None, extra=None):
    if docs is None:
        docs, revision = await consistent_snapshot(cid, own_command)
    company = (docs.get("companies") or [{}])[0]
    backup_id, created = str(uuid.uuid4()), now_utc()
    day = ist_day(created)
    counts = {name: len(rows) for name, rows in docs.items()}
    manifest = {"format": 1, "backup_id": backup_id, "company_id": cid, "company_code": company.get("code"), "company_name": company.get("name"),
                "created_at": created.isoformat(), "kind": kind, "counts": counts, "revision": revision}
    plain = pack(manifest, docs)
    blob = store.encrypt(plain)
    record = {"_id": backup_id, "id": backup_id, "company_id": cid, "kind": kind, "note": note, "created_at": created.isoformat(), "day": day,
              "created_by": (actor or {}).get("name") or "Automatic", "created_by_id": (actor or {}).get("id"), "revision": revision,
              "counts": counts, "total_records": sum(counts.values()), "size_bytes": len(blob), "sha256": store.sha256(blob),
              "content_sha256": store.sha256(plain), "key_fingerprint": store.key_fingerprint(), "expired": False,
              "local_ok": False, "remote_ok": False, "remote_verified": False, "errors": [], **(extra or {})}
    path = store.local_path(cid, day, backup_id)
    try:
        await asyncio.to_thread(store.write_local, path, blob)
        record.update(local_ok=True, local_path=str(path))
    except OSError as error:
        record["errors"].append(f"Server copy failed: {error}")
    try:
        parts = await store.put_remote(store.remote_prefix(cid, day, backup_id), blob)
        record.update(remote_ok=True, remote_parts=parts)
        record["remote_verified"] = store.sha256(await store.get_remote(parts)) == record["sha256"]
    except store.BackupStoreError as error:
        record["errors"].append(str(error))
    record["status"] = "ready" if record["local_ok"] and record["remote_verified"] else "partial" if record["local_ok"] or record["remote_ok"] else "failed"
    await raw_db.backup_records.insert_one(record)
    return record


async def get_record(cid, backup_id):
    record = await raw_db.backup_records.find_one({"_id": backup_id, "company_id": cid})
    if not record or record.get("expired"):
        raise HTTPException(404, "Backup not found")
    return record


async def open_plain(record):
    """Prefer the server copy; fall back to the off-server copy. Every byte is checksum-checked before it is trusted."""
    blob, source = None, None
    if record.get("local_ok"):
        local = await asyncio.to_thread(store.read_local, record.get("local_path"))
        if local and store.sha256(local) == record["sha256"]:
            blob, source = local, "server"
    if blob is None and record.get("remote_ok"):
        blob, source = await store.get_remote(record["remote_parts"]), "off-server"
        if store.sha256(blob) != record["sha256"]:
            raise HTTPException(409, "Off-server copy is damaged")
    if blob is None:
        raise HTTPException(409, "No readable copy of this backup is left")
    try:
        plain = store.decrypt(blob)
    except store.BackupStoreError as error:
        raise HTTPException(409, str(error)) from None
    if store.sha256(plain) != record["content_sha256"]:
        raise HTTPException(409, "Backup content check failed")
    return plain, source


async def load(record):
    plain, source = await open_plain(record)
    manifest, docs = unpack(plain)
    return manifest, docs, source


async def verify(record):
    """Recovery test without touching live data: both copies are read, opened and every record counted."""
    result = {"checked_at": now_utc().isoformat(), "server_copy": "missing", "off_server_copy": "missing"}
    if record.get("local_ok"):
        local = await asyncio.to_thread(store.read_local, record.get("local_path"))
        result["server_copy"] = "ok" if local and store.sha256(local) == record["sha256"] else "damaged"
    if record.get("remote_ok"):
        try:
            remote = await store.get_remote(record["remote_parts"])
            result["off_server_copy"] = "ok" if store.sha256(remote) == record["sha256"] else "damaged"
        except store.BackupStoreError:
            result["off_server_copy"] = "unreachable"
    manifest, docs, source = await load(record)
    counted = {name: len(rows) for name, rows in docs.items()}
    result.update(opened_from=source, records=sum(counted.values()), counts_match=counted == record["counts"] == manifest["counts"])
    result["passed"] = result["counts_match"] and "ok" in (result["server_copy"], result["off_server_copy"])
    await raw_db.backup_records.update_one({"_id": record["_id"]}, {"$set": {"last_check": result}})
    return result


async def current_counts(cid):
    names = await _collections()
    counts = await asyncio.gather(*(raw_db[n].count_documents({"id": cid} if n == "companies" else {"company_id": cid}) for n in names))
    return {n: c for n, c in zip(names, counts) if c}


def comparison(backup_counts, now_counts):
    rows = []
    for name in sorted(set(backup_counts) | set(now_counts)):
        b, n = backup_counts.get(name, 0), now_counts.get(name, 0)
        rows.append({"collection": name, "module": module_of(name), "in_backup": b, "now": n, "change": n - b,
                     "restored": name not in KEPT_ON_RESTORE})
    grouped = {}
    for r in rows:
        g = grouped.setdefault(r["module"], {"module": r["module"], "in_backup": 0, "now": 0, "change": 0, "restored": False, "collections": []})
        g["in_backup"] += r["in_backup"]
        g["now"] += r["now"]
        g["change"] += r["change"]
        g["restored"] = g["restored"] or r["restored"]
        g["collections"].append(r)
    order = [m for m, _ in MODULES] + ["Other records"]
    return sorted(grouped.values(), key=lambda g: order.index(g["module"]))


MONEY_FIELDS = ("amount", "grand_total", "total_amount", "net_amount", "cash_amount", "principal_amount", "bg_amount", "opening_balance")


def fingerprint(rows):
    """Audit A50: what a list really holds — every record's full content (digest) and its money total, not only the count."""
    h = hashlib.sha256()
    for line in sorted(json_util.dumps(r, sort_keys=True) for r in rows):
        h.update(line.encode() + b"\n")
    money = sum(v for r in rows for f in MONEY_FIELDS for v in [r.get(f)] if isinstance(v, (int, float)) and not isinstance(v, bool))
    return {"count": len(rows), "money": round(money, 2), "digest": h.hexdigest()}


def proof(expected, actual, names):
    """Per list: count, money and content as in the backup. business_commands is skipped (the restore's own save is in it)."""
    rows, bad = [], []
    for n in names:
        if n == "business_commands":
            continue
        want, got = fingerprint(expected.get(n, [])), fingerprint(actual.get(n, []))
        ok = want == got
        rows.append({"collection": n, "count": want["count"], "count_now": got["count"], "money": want["money"], "money_now": got["money"], "same": ok})
        if not ok:
            bad.append(n)
    money = round(sum(r["money"] for r in rows), 2), round(sum(r["money_now"] for r in rows), 2)
    return {"lists": len(rows), "same": not bad, "mismatch": bad, "money_in_backup": money[0], "money_now": money[1], "rows": rows}


async def _replace(cid, docs, names, own_command):
    for name in names:
        query = {"company_id": cid}
        if name == "business_commands" and own_command:
            query["_id"] = {"$ne": own_command}
        await raw_db[name].delete_many(query)
        rows = [d for d in docs.get(name, []) if not (name == "business_commands" and d.get("_id") == own_command)]
        for i in range(0, len(rows), 1000):
            await raw_db[name].insert_many(rows[i:i + 1000], ordered=False)


async def restore(cid, backup_id, actor, own_command, *, kind="pre_restore"):
    record = await get_record(cid, backup_id)
    manifest, docs, source = await load(record)
    if manifest["company_id"] != cid:
        raise HTTPException(409, "This backup belongs to another company")
    current, revision = await consistent_snapshot(cid, own_command)
    label = datetime.fromisoformat(record["created_at"]).astimezone(IST).strftime("%d %b %Y, %I:%M %p")
    safety = await create_backup(cid, kind, actor, own_command=own_command, docs=current, revision=revision,
                                 note=f"Taken automatically before restoring the backup of {label}")
    if safety["status"] == "failed":
        raise HTTPException(503, "Safety copy of today's data could not be saved; nothing was restored")
    names = sorted((set(docs) | set(current)) - KEPT_ON_RESTORE)
    try:
        await _replace(cid, docs, names, own_command)
    except Exception:
        await _replace(cid, current, names, own_command)
        raise HTTPException(503, "Restore stopped and today's data was put back exactly; nothing changed") from None
    await raw_db.business_read_versions.update_one({"_id": cid}, {"$inc": {"revision": 1}}, upsert=True)
    await raw_db.report_versions.update_one({"_id": "bank-book"}, {"$inc": {"revision": 1}}, upsert=True)
    check = proof(docs, await read_company(cid), names)   # every record read back: content + money, not only the count
    from site_photo_purge import restamp
    await restamp(cid)   # photos deleted for ever stay deleted: the restored file register is marked again
    from photo_archive import restamp as reshelve
    await reshelve(cid)   # photos moved to the archive are pointed at the archive again
    mismatch = check["mismatch"]
    event = {"_id": str(uuid.uuid4()), "company_id": cid, "type": "restore", "backup_id": backup_id, "safety_backup_id": safety["id"],
             "restored_at": now_utc().isoformat(), "by": actor.get("name"), "by_id": actor.get("id"), "opened_from": source,
             "collections": len(names), "records": sum(len(docs.get(n, [])) for n in names), "check_passed": not mismatch,
             "money_in_backup": check["money_in_backup"], "money_now": check["money_now"]}
    await raw_db.backup_records.update_one({"_id": backup_id}, {"$set": {"last_restored_at": event["restored_at"]}})
    await raw_db.backup_records.update_one({"_id": safety["id"]}, {"$set": {"undo_for": backup_id}})
    return {"status": "restored", "restored_from": public(record), "safety_backup": public(safety), "check_passed": not mismatch,
            "mismatch": mismatch, "money_in_backup": check["money_in_backup"], "money_now": check["money_now"], "lists_checked": check["lists"], "records_restored": event["records"], "opened_from": source, "event": event}


def keep_set(records, today):
    """Owner rule: every backup (nightly, manual, safety, uploaded) is kept for the last 30 days, then removed."""
    return {r["_id"] for r in records if (today - datetime.fromisoformat(r["day"]).date()).days < KEEP_DAYS}


async def apply_retention(cid):
    records = await raw_db.backup_records.find({"company_id": cid, "expired": False}).to_list(None)
    keep = keep_set(records, datetime.fromisoformat(ist_day()).date())
    expired = [r for r in records if r["_id"] not in keep]
    for r in expired:
        await asyncio.to_thread(store.delete_local, r.get("local_path"))
        await raw_db.backup_records.update_one({"_id": r["_id"]}, {"$set": {"expired": True, "expired_at": now_utc().isoformat()}})
    return len(expired)


async def import_file(cid, data, actor):
    """A full data file downloaded from this app comes back as a normal backup (then restorable with undo).
    Only an untouched file of this company is accepted: its fingerprint must match the backup it was made from."""
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "This file is too large to be a SitePe backup")
    source = await raw_db.backup_records.find_one({"company_id": cid, "content_sha256": store.sha256(data)})
    if not source:
        raise HTTPException(409, "This file is not an untouched SitePe backup of this company, so it cannot be used")
    # Same file uploaded again: hand back the copy already made instead of piling up duplicates.
    again = await raw_db.backup_records.find_one({"company_id": cid, "kind": "uploaded", "expired": False, "uploaded_from": source["_id"]})
    if again:
        return again
    manifest, docs = await asyncio.to_thread(unpack, data)
    when = datetime.fromisoformat(source["created_at"]).astimezone(IST).strftime("%d %b %Y, %I:%M %p")
    return await create_backup(cid, "uploaded", actor, docs=docs, revision=manifest.get("revision"),
                               note=f"Uploaded copy of the backup of {when} IST", extra={"uploaded_from": source["_id"]})


async def run_daily(run_id):
    """Cron work: one daily backup per company per IST day (re-delivery safe), then retention."""
    if await raw_db.backup_runs.find_one({"_id": run_id}):
        return
    run = {"_id": run_id, "started_at": now_utc().isoformat(), "day": ist_day(), "results": []}
    await raw_db.backup_runs.insert_one(run)
    async for company in raw_db.companies.find({}, {"_id": 0, "id": 1, "code": 1}):
        cid = company["id"]
        try:
            done = await raw_db.backup_records.find_one({"company_id": cid, "kind": "daily", "day": run["day"], "status": {"$ne": "failed"}})
            if done:
                result = {"company_id": cid, "status": "already_done", "backup_id": done["_id"]}
            else:
                record = await create_backup(cid, "daily")
                result = {"company_id": cid, "status": record["status"], "backup_id": record["id"], "errors": record["errors"]}
            result["expired"] = await apply_retention(cid)
        except Exception as error:  # one company's failure must not stop the others
            result = {"company_id": cid, "status": "failed", "errors": [str(getattr(error, "detail", error))]}
        run["results"].append(result)
        await raw_db.backup_runs.update_one({"_id": run_id}, {"$set": {"results": run["results"]}})
    await raw_db.backup_runs.update_one({"_id": run_id}, {"$set": {"finished_at": now_utc().isoformat()}})
