"""Wallet Spend to a party (Individual) = a real Payment of that party: Payments list, party ledger and Checking.

The wallet entry stays the cash leg and the company cost (roznamcha) exactly as before, so the payment is a cash mirror
(payment_mirrors.CASH_MIRROR_MODULES): KPI / P&L cost and profit do not change. It is corrected only from the wallet."""
import asyncio
import logging
from datetime import datetime, timedelta, timezone
from uuid import uuid5, NAMESPACE_URL

from pymongo.errors import DuplicateKeyError

from deps import db, get_next_number, create_audit_log
from supplier_settlement import money

MODULE = "wallet_spend"
log = logging.getLogger("wallet_payments")


def stamp():
    return datetime.now(timezone.utc).isoformat()


def payment_id(cid, expense_id):
    return str(uuid5(NAMESPACE_URL, f"sitepe:{cid}:wallet-payment:{expense_id}"))


async def _payable(cid, party_type):
    from routers.transactions import settles_liability
    return await settles_liability(cid, party_type)


async def mirror_payment(cid, expense, entry, actor=None):
    """Idempotent: one payment per wallet spend with a party. Returns the payment id or None."""
    if not expense.get("party_id") or money(expense.get("amount") or 0) <= 0 or expense.get("reverses_expense_id"):
        return None
    pid = payment_id(cid, expense["id"])
    if await db.payments.find_one({"company_id": cid, "id": pid}, {"_id": 0, "id": 1}):
        return pid
    party = await db.parties.find_one({"company_id": cid, "id": expense["party_id"]}, {"_id": 0, "party_type": 1, "name": 1})
    site = await db.sites.find_one({"company_id": cid, "id": expense.get("site_id")}, {"_id": 0, "project_id": 1})
    party_type = (party or {}).get("party_type") or expense.get("party_type") or "other"
    wallet_name = expense.get("wallet_name") or entry.get("wallet_name") or ""
    now = stamp()
    payment = {"id": pid, "company_id": cid, "payment_no": await get_next_number(cid, "payment", "PAY"),
               "payment_date": expense["expense_date"], "payment_type": MODULE, "site_id": expense.get("site_id"),
               "project_id": (site or {}).get("project_id"), "party_id": expense["party_id"], "party_type": party_type,
               "bank_account_id": None, "is_cash": True, "is_audit": False, "amount": money(expense["amount"]),
               "reference_no": entry.get("entry_no"), "bill_references": [], "allocations": [],
               "remarks": expense.get("remarks") or f"Wallet se diya: {wallet_name}", "attachments": [],
               "checked_status": expense.get("checked_status") or "unchecked", "source_module": MODULE,
               "source_wallet_expense_id": expense["id"], "source_wallet_entry_id": entry["id"],
               "wallet_id": entry.get("wallet_id"), "wallet_name": wallet_name, "payment_mode_label": f"Wallet — {wallet_name}",
               "cash_wallet_id": entry.get("wallet_id"), "cash_wallet_entry_id": entry["id"],
               "bill_ref": expense.get("bill_ref"), "challan_ref": expense.get("challan_ref"),
               **({"sc_deal_id": expense["sc_deal_id"], "sc_deal_name": expense.get("sc_deal_name")} if expense.get("sc_deal_id") else {}),
               **{k: expense[k] for k in ("payment_purpose", "deposit_kind", "expected_return_date") if k in expense},
               "created_by": expense.get("created_by"), "created_by_name": expense.get("created_by_name"),
               "created_at": expense.get("created_at") or now, "updated_at": now, "linked_at": now}
    for key in ("checked_by", "checked_at"):
        if expense.get(key):
            payment[key] = expense[key]
    if await _payable(cid, party_type):
        payment["cost_basis"] = "liability_settlement"
    await db.payments.update_one({"company_id": cid, "id": pid}, {"$setOnInsert": payment}, upsert=True)
    await db.roznamcha_expenses.update_one({"company_id": cid, "id": expense["id"]}, {"$set": {"wallet_payment_id": pid}})
    await db.roznamcha_entries.update_one({"company_id": cid, "id": entry["id"]}, {"$set": {"wallet_payment_id": pid}})
    from materialization import rebuild_day
    await rebuild_day(cid, payment["payment_date"])
    if actor:
        await create_audit_log(cid, "payment", pid, "create", actor["id"], actor.get("name", ""), after_data=payment)
    return pid


async def mirror_reversal(cid, original, reversal, credit_entry, actor=None):
    """The reversed wallet spend cancels its payment with a dated contra (minus) payment; both stay in the ledger."""
    original_pid = original.get("wallet_payment_id")
    if not original_pid:
        return None
    first = await db.payments.find_one({"company_id": cid, "id": original_pid}, {"_id": 0})
    if not first:
        return None
    rid = str(uuid5(NAMESPACE_URL, f"sitepe:{cid}:wallet-payment-reversal:{original['id']}"))
    now = stamp()
    contra = {**first, "id": rid, "payment_no": await get_next_number(cid, "payment", "REV"), "payment_date": reversal["expense_date"],
              "amount": -money(first["amount"]), "reference_no": credit_entry.get("entry_no"), "source_payment_id": original_pid,
              "reversal_of": original_pid, "reverses_payment_id": original_pid, "source_wallet_expense_id": reversal["id"],
              "source_wallet_entry_id": credit_entry["id"], "cash_wallet_entry_id": credit_entry["id"],
              "remarks": f"Reversal of {first.get('payment_no')}: {reversal.get('remarks') or ''}".strip(), "checked_status": "unchecked",
              "created_by": reversal.get("created_by"), "created_by_name": reversal.get("created_by_name"),
              "created_at": reversal.get("created_at") or now, "updated_at": now, "linked_at": now}
    for key in ("_id", "checked_by", "checked_at", "first_opened_at", "opened_by", "page_session_id", "reversal_id", "flagged_by",
                "flagged_at", "flag_reason", "checker_comment", "open_count"):
        contra.pop(key, None)
    await db.payments.update_one({"company_id": cid, "id": rid}, {"$setOnInsert": contra}, upsert=True)
    await db.payments.update_one({"company_id": cid, "id": original_pid}, {"$set": {"reversal_id": rid, "updated_at": now}})
    await db.roznamcha_expenses.update_one({"company_id": cid, "id": reversal["id"]}, {"$set": {"wallet_payment_id": rid}})
    await db.roznamcha_entries.update_one({"company_id": cid, "id": credit_entry["id"]}, {"$set": {"wallet_payment_id": rid}})
    from materialization import rebuild_day
    await rebuild_day(cid, contra["payment_date"])
    if actor:
        await create_audit_log(cid, "payment", rid, "create", actor["id"], actor.get("name", ""), after_data=contra)
    return rid


async def sync_check(cid, payment=None, wallet_expense=None, fields=None):
    """One check for both faces: checking the payment checks the wallet spend, and the other way round."""
    if payment and payment.get("source_module") == MODULE:
        await db.roznamcha_expenses.update_one({"company_id": cid, "id": payment.get("source_wallet_expense_id")}, {"$set": fields})
        await db.roznamcha_entries.update_one({"company_id": cid, "id": payment.get("source_wallet_entry_id")},
                                              {"$set": {"checked_status": fields["checked_status"]}})
    if wallet_expense and wallet_expense.get("wallet_payment_id"):
        await db.payments.update_one({"company_id": cid, "id": wallet_expense["wallet_payment_id"]}, {"$set": fields})


async def candidates(cid):
    """Old wallet spends to a party that have no payment yet (originals first, then their reversals)."""
    rows = await db.roznamcha_expenses.find({"company_id": cid, "party_id": {"$nin": [None, ""]}, "wallet_payment_id": {"$exists": False}},
                                            {"_id": 0}).to_list(None)
    return sorted(rows, key=lambda r: (bool(r.get("reverses_expense_id")), r.get("expense_date") or "", r.get("created_at") or ""))


async def link_company(cid):
    linked = []
    for row in await candidates(cid):
        if row.get("reverses_expense_id"):
            original = await db.roznamcha_expenses.find_one({"company_id": cid, "id": row["reverses_expense_id"]}, {"_id": 0})
            credit = await db.roznamcha_entries.find_one({"company_id": cid, "id": row.get("roznamcha_entry_id")}, {"_id": 0})
            if not original or not credit or not original.get("wallet_payment_id"):
                continue
            pid = await mirror_reversal(cid, original, row, credit)
        else:
            entry = await db.roznamcha_entries.find_one({"company_id": cid, "id": row.get("roznamcha_entry_id")}, {"_id": 0})
            if not entry or money(row.get("amount") or 0) <= 0:
                continue
            pid = await mirror_payment(cid, row, entry)
        if pid:
            pay = await db.payments.find_one({"company_id": cid, "id": pid}, {"_id": 0, "payment_no": 1, "amount": 1, "payment_date": 1})
            linked.append({"wallet_expense_id": row["id"], "payment_id": pid, "payment_no": pay.get("payment_no"), "amount": pay.get("amount"),
                           "date": pay.get("payment_date"), "party_id": row.get("party_id"), "party_name": row.get("paid_to"),
                           "wallet_name": row.get("wallet_name"), "reversal": bool(row.get("reverses_expense_id"))})
    return linked


async def link_old_entries(cid):
    """Backup first, then link, then a report for the owner. Never links when the backup could not be saved."""
    if not await candidates(cid):
        return None
    from backup_service import create_backup
    stale = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
    try:
        await db.wallet_link_runs.find_one_and_update(
            {"company_id": cid, "$or": [{"status": {"$ne": "running"}}, {"started_at": {"$lt": stale}}]},
            {"$set": {"status": "running", "started_at": stamp()}}, upsert=True)
    except DuplicateKeyError:
        return None  # another server copy is linking this company right now
    report = {"id": str(uuid5(NAMESPACE_URL, f"sitepe:{cid}:wallet-link:{stamp()}")), "company_id": cid, "ran_at": stamp(),
              "linked": [], "count": 0, "total": 0.0, "backup_id": None, "status": "failed"}
    try:
        backup = await create_backup(cid, "pre_wallet_link", note="Purani wallet entries party ledger me jodne se pehle")
        report["backup_id"], report["backup_status"] = backup["id"], backup["status"]
        if backup["status"] == "failed":
            report["error"] = "Backup save nahi hua; purani entries nahi jodi gayi"
        else:
            report["linked"] = await link_company(cid)
            report["count"] = len(report["linked"])
            report["total"] = money(sum(r["amount"] or 0 for r in report["linked"]))
            report["status"] = "done"
    except Exception as exc:  # noqa: BLE001 - reported to the owner, retried on next start
        report["error"] = str(exc)[:300]
        log.exception("WALLET_LINK|%s", cid)
    finally:
        await db.wallet_link_reports.insert_one(dict(report))
        await db.wallet_link_runs.update_one({"company_id": cid}, {"$set": {"status": report["status"], "finished_at": stamp()}})
    return report


async def link_all_companies():
    await asyncio.sleep(20)
    await db.wallet_link_runs.create_index([("company_id", 1)], unique=True, name="wallet_link_run_per_company")
    await db.payments.create_index([("company_id", 1), ("source_wallet_expense_id", 1)], unique=True, name="wallet_payment_per_spend",
                                   partialFilterExpression={"source_wallet_expense_id": {"$type": "string"}})
    for cid in await db.roznamcha_expenses.distinct("company_id", {"party_id": {"$nin": [None, ""]}, "wallet_payment_id": {"$exists": False}}):
        try:
            await link_old_entries(cid)
        except Exception:  # noqa: BLE001
            log.exception("WALLET_LINK|%s", cid)


async def latest_reports(cid, limit=5):
    return await db.wallet_link_reports.find({"company_id": cid}, {"_id": 0}).sort("ran_at", -1).to_list(limit)
