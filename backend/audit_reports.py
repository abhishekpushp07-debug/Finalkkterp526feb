"""O52 Audit Trail and O53 User Activity: who did what, when — from the durable change history (every saved change, redacted).

Automatic system writes (report caches, stock / wallet running balances, checking-popup timers, photo lists already shown as
Photo rows) are counted but not listed, so each row is one real action by a person."""
import asyncio
from collections import defaultdict

from control_sources import control_rows, ist, names, site_ids_of, today_ist, utc_window
from deps import db as raw_db
from financial_report_common import complete, report
from supplier_settlement import money

LABELS = {
    "bills": "Bill", "challans": "Challan", "payments": "Payment", "expenses": "Other expense", "govt_receipts": "Govt receipt",
    "govt_receipt_events": "Govt receipt event", "other_income": "Other income", "roznamcha_expenses": "Roznamcha", "roznamcha_entries": "Wallet entry",
    "roznamcha_transfers": "Wallet transfer", "roznamcha_wallets": "Wallet", "staff_advances": "Staff advance", "staff_advance_settlements": "Advance adjustment",
    "salary_slips": "Salary slip", "salary_payments": "Salary payment", "salary_staff": "Staff master", "loans_v2": "Loan", "loan_payments_v2": "Loan repayment",
    "loan_disbursements_v2": "Loan drawdown", "loan_rate_events": "Loan rate change", "fd_master": "FD", "fd_income": "FD interest", "fd_cash_movements": "FD cash",
    "bg_master": "Bank guarantee", "bg_charges": "BG charge", "bg_lien_events": "BG lien", "p2_deals": "P2 deal", "p2_receipts": "P2 receipt", "p2_expenses": "P2 expense",
    "opening_balances": "Opening balance", "site_transfers_v2": "Site transfer", "stock_transactions": "Stock movement", "stock_counts": "Stock count",
    "stock_transfers": "Stock transfer", "bill_retention_events": "Retention release", "bill_withholding_remittances": "Individual TDS deposit",
    "salary_tds_deposits": "Salary TDS deposit", "uploaded_files": "Photo / file",
    "parties": "Party", "items": "Item", "sites": "Site", "projects": "Project", "bank_accounts": "Bank account", "users": "User", "user_has_roles": "User role",
    "user_has_direct_permissions": "User permission", "roles": "Role", "role_has_permissions": "Role permission", "designations": "Designation",
    "party_types": "Party type", "bill_types": "Bill type", "payment_types": "Payment type", "units": "Unit", "item_categories": "Item category",
    "expense_categories": "Expense category", "equipment": "Equipment", "vehicles": "Vehicle", "wp_stage": "Work programme", "wp_site_config": "Work programme",
    "wp_stage_plan_monthly": "Work programme", "wp_stage_achieved_monthly": "Work programme", "wp_stage_material_plan": "Work programme",
    "wp_stage_material_exec": "Work programme", "monthly_budgets": "Budget", "rate_contracts": "Rate contract",
}
LINKS = {"bills": "bill", "challans": "challan", "payments": "payment", "expenses": "expense", "govt_receipts": "receipt", "staff_advances": "staff_advance",
         "salary_slips": "salary_slip", "loans_v2": "loan", "fd_master": "fd", "bg_master": "bg", "p2_deals": "p2_deal", "opening_balances": "opening",
         "site_transfers_v2": "transfer"}
NOISE = ["first_opened_at", "open_count", "opened_by", "page_session_id", "updated_at", "updated_by", "current_balance", "attachments", "revision", "access_revision"]
REF = ["bill_no", "payment_no", "challan_no", "receipt_no", "expense_no", "advance_no", "entry_no", "loan_no", "transfer_no", "deal_no", "fd_no", "bg_no",
       "count_no", "slip_no", "original_name", "name", "staff_name", "reference", "purpose", "phone"]
AMOUNT = ["grand_total", "amount", "total_amount", "gross_amount", "net_amount"]
SPECIAL = {"company_data_exported": "Data exported", "company_data_restored": "Backup restored"}
PEOPLE_BASIS = "People = signed-in users; automatic system writes are not a person's action."


def label_expr():
    status = lambda field, value: {"$eq": [f"$changed_fields.{field}.new", value]}  # noqa: E731
    return {"$switch": {"branches": [
        {"case": {"$eq": ["$action", "deleted"]}, "then": "Deleted"}, {"case": {"$eq": ["$action", "created"]}, "then": "Created"},
        {"case": status("checked_status", "checked"), "then": "Checked"}, {"case": status("checked_status", "rejected"), "then": "Rejected"},
        {"case": status("checked_status", "flagged"), "then": "Flagged"}, {"case": status("is_deleted", True), "then": "Deleted"},
        {"case": {"$in": ["$changed_fields.status.new", ["reversed", "cancelled"]]}, "then": "Cancelled / reversed"},
        {"case": status("status", "approved"), "then": "Approved"}], "default": "Edited"}}


def pick(prefix, fields):
    return [f"${prefix}.{f}" for f in fields]


def events_pipeline(user, start, end, site_ids):
    lo, hi = utc_window(start, end)
    match = {"company_id": user["company_id"], "audit_version": 2, "created_at": {"$lt": hi, **({"$gte": lo} if lo else {})}}
    ids = site_ids_of(user, site_ids)
    if ids:
        match["site_id"] = {"$in": ids}
    keys = {"$map": {"input": {"$objectToArray": {"$ifNull": ["$changed_fields", {}]}}, "in": {"$arrayElemAt": [{"$split": ["$$this.k", "."]}, 0]}}}
    return [{"$match": match}, {"$sort": {"created_at": -1, "id": -1}}, {"$project": {
        "_id": 0, "id": 1, "created_at": 1, "user_id": 1, "user_name": 1, "module": "$module_name", "record_id": 1, "site_id": 1, "actor_type": 1,
        "action": label_expr(), "keys": keys, "ref": {"$ifNull": [*pick("new_values", REF), *pick("old_values", REF), ""]},
        "amount": {"$ifNull": [*pick("new_values", AMOUNT), *pick("old_values", AMOUNT), None]},
        "expense_mirror": {"$ifNull": ["$new_values.is_expense", "$old_values.is_expense", False]},
        "day": {"$dateToString": {"format": "%Y-%m-%d", "date": {"$toDate": "$created_at"}, "timezone": "Asia/Kolkata"}}}},
        {"$set": {"noise": {"$or": [{"$eq": ["$actor_type", "system"]}, {"$not": [{"$in": ["$module", list(LABELS)]}]},
                                     {"$and": [{"$eq": ["$module", "roznamcha_entries"]}, {"$eq": ["$expense_mirror", True]}]},
                                     {"$and": [{"$eq": ["$action", "Edited"]}, {"$setIsSubset": ["$keys", NOISE]}]}]}}}]


async def events(user, start, end, site_ids, limit=2000):
    group = lambda key, **more: [{"$match": {"noise": False}}, {"$group": {"_id": key, "count": {"$sum": 1}, **more}}]  # noqa: E731
    facets = {"rows": [{"$match": {"noise": False}}, {"$limit": limit}], "total": [{"$match": {"noise": False}}, {"$count": "n"}],
              "hidden": [{"$match": {"noise": True}}, {"$count": "n"}], "by_action": group("$action"), "by_module": group("$module"),
              "by_user": group({"user_id": "$user_id", "user_name": "$user_name", "action": "$action"}, last={"$max": "$created_at"}),
              "by_day": group({"day": "$day", "action": "$action"}, users={"$addToSet": "$user_id"})}
    result = (await raw_db.audit_logs.aggregate(events_pipeline(user, start, end, site_ids) + [{"$facet": facets}], maxTimeMS=60000).to_list(1))[0]
    return result, (result["total"][0]["n"] if result["total"] else 0), (result["hidden"][0]["n"] if result["hidden"] else 0)


async def special_rows(user, start, end, site_ids):
    if site_ids_of(user, site_ids):
        return []
    lo, hi = utc_window(start, end)
    docs = await complete("audit_logs", {"company_id": user["company_id"], "action": {"$in": list(SPECIAL)}, "created_at": {"$lt": hi, **({"$gte": lo} if lo else {})}})
    return [{"when": ist(d["created_at"], True), "user": d.get("user_name") or "", "action": SPECIAL[d["action"]], "module": "Company data", "ref": "",
             "site": "Company", "fields": "", "amount": None, "_at": d["created_at"]} for d in docs]


def fields_text(keys):
    shown = [k.replace("_", " ") for k in keys if k not in NOISE][:6]
    more = len([k for k in keys if k not in NOISE]) - len(shown)
    return ", ".join(shown) + (f" +{more} more" if more > 0 else "")


async def audit_trail(user, start=None, end=None, site_ids=None):
    end = end or today_ist()
    (result, total, hidden), special = await asyncio.gather(events(user, start, end, site_ids), special_rows(user, start, end, site_ids))
    sites = await names(user["company_id"], "sites", [r.get("site_id") for r in result["rows"]])
    rows = [{"when": ist(r["created_at"], True), "user": r.get("user_name") or "", "action": r["action"], "module": LABELS.get(r["module"], r["module"]),
             "ref": str(r.get("ref") or ""), "site": sites.get(r.get("site_id")) or ("Company" if not r.get("site_id") else ""),
             "fields": "" if r["action"] in ("Created", "Deleted") else fields_text(r.get("keys") or []),
             "amount": money(r["amount"]) if isinstance(r.get("amount"), (int, float)) else None, "_at": r["created_at"],
             **({"source_type": LINKS[r["module"]], "source_id": r["record_id"]} if r["module"] in LINKS and r["action"] != "Deleted" else {})}
            for r in result["rows"]]
    rows = sorted(rows + special, key=lambda r: r["_at"], reverse=True)
    actions = defaultdict(int, {g["_id"]: g["count"] for g in result["by_action"]})
    for s in special:
        actions[s["action"]] += 1
    users = defaultdict(lambda: {"count": 0, "last": ""})
    for g in result["by_user"]:
        u = users[g["_id"]["user_name"] or "Unknown"]
        u["count"] += g["count"]
        u["last"] = max(u["last"], g["last"])
        u[g["_id"]["action"]] = u.get(g["_id"]["action"], 0) + g["count"]
    for s in special:  # exports / restores are a person's action too, so per-user counts add up to the total
        u = users[s["user"] or "Unknown"]
        u["count"] += 1
        u["last"] = max(u["last"], s["_at"])
    by_user = sorted(({"user": k, "actions": v["count"], "created": v.get("Created", 0), "edited": v.get("Edited", 0), "deleted": v.get("Deleted", 0),
                       "checked": v.get("Checked", 0) + v.get("Rejected", 0) + v.get("Flagged", 0), "last_action": ist(v["last"], True)} for k, v in users.items()),
                     key=lambda r: -r["actions"])
    summary = {"action_count": total + len(special), "shown_count": len(rows), "user_count": len(by_user), "created_count": actions["Created"],
               "edited_count": actions["Edited"], "deleted_count": actions["Deleted"], "checking_count": actions["Checked"] + actions["Rejected"] + actions["Flagged"],
               "reversed_count": actions["Cancelled / reversed"], "hidden_count": hidden}
    return report("Audit Trail", start, end, summary, events=[{k: v for k, v in r.items() if k != "_at"} for r in rows],
                  by_action=sorted(({"action": k, "count": v} for k, v in actions.items()), key=lambda r: -r["count"]),
                  by_module=sorted(({"module": LABELS.get(g["_id"], g["_id"]), "count": g["count"]} for g in result["by_module"]), key=lambda r: -r["count"]),
                  by_user=by_user,
                  basis=("Every saved change from the app's permanent change history (IST time), newest first; at most the latest 2,000 rows are "
                         "listed — counts cover the whole period. Site users see only changes tagged to their sites. Automatic system writes "
                         "(report caches, running balances, checking-popup timers) are counted as 'hidden', not listed. Logins are in User Activity."))


async def logins(user, start, end, people):
    lo, hi = utc_window(start, end)
    base = {"company_id": user["company_id"], "module": "auth", "action": "login", "user_id": {"$in": list(people)}}
    inside, ever = await asyncio.gather(
        raw_db.audit_logs.aggregate([{"$match": {**base, "created_at": {"$lt": hi, **({"$gte": lo} if lo else {})}}},
                                     {"$group": {"_id": "$user_id", "n": {"$sum": 1}}}]).to_list(None),
        raw_db.audit_logs.aggregate([{"$match": {**base, "created_at": {"$lt": hi}}}, {"$group": {"_id": "$user_id", "last": {"$max": "$created_at"}}}]).to_list(None))
    return {g["_id"]: g["n"] for g in inside}, {g["_id"]: g["last"] for g in ever}


async def user_activity(user, start=None, end=None, site_ids=None):
    end = end or today_ist()
    cid, ids = user["company_id"], site_ids_of(user, site_ids)
    query = {"company_id": cid, **({"assigned_site_ids": {"$in": ids}} if ids else {})}
    people = await complete("users", query, projection={"_id": 0, "id": 1, "name": 1, "phone": 1, "status": 1, "is_owner": 1, "designation_id": 1, "assigned_site_ids": 1})
    (result, _, _), (login_n, last_login), rows = await asyncio.gather(
        events(user, start, end, site_ids, limit=1), logins(user, start, end, {p["id"] for p in people}), control_rows(user, None, None, site_ids))
    titles, sites = await asyncio.gather(names(cid, "designations", [p.get("designation_id") for p in people]),
                                         names(cid, "sites", [s for p in people for s in p.get("assigned_site_ids") or []]))
    acts = defaultdict(lambda: defaultdict(int))
    last = defaultdict(str)
    for g in result["by_user"]:
        acts[g["_id"]["user_id"]][g["_id"]["action"]] += g["count"]
        last[g["_id"]["user_id"]] = max(last[g["_id"]["user_id"]], g["last"])
    checks = defaultdict(int)
    for r in rows:
        if r["checker_id"] and r["checked_status"] in ("checked", "rejected", "flagged") and r["checked_on"] and (not start or r["checked_on"] >= start) and r["checked_on"] <= end:
            checks[r["checker_id"]] += 1
    out = []
    for p in people:
        a, n = acts[p["id"]], login_n.get(p["id"], 0)
        changes = sum(v for k, v in a.items() if k not in ("Checked", "Rejected", "Flagged"))
        state = "active" if changes or checks[p["id"]] else "logged in only" if n else "no activity"
        out.append({"user": p.get("name") or "", "phone": p.get("phone") or "", "role": "Owner" if p.get("is_owner") else titles.get(p.get("designation_id")) or "No designation",
                    "sites": "All sites" if not p.get("assigned_site_ids") else ", ".join(sites.get(s) or "" for s in p["assigned_site_ids"]),
                    "access": p.get("status") or "", "logins": n, "last_login": ist(last_login.get(p["id"]), True) or "Never",
                    "created": a["Created"], "edited": a["Edited"] + a["Approved"] + a["Cancelled / reversed"], "deleted": a["Deleted"], "checks": checks[p["id"]],
                    "last_action": ist(last.get(p["id"]), True) or "", "activity": state})
    out.sort(key=lambda r: (-(r["created"] + r["edited"] + r["deleted"] + r["checks"]), -r["logins"], r["user"]))
    days = defaultdict(lambda: {"changes": 0, "users": set()})
    for g in result["by_day"]:
        days[g["_id"]["day"]]["changes"] += g["count"]
        days[g["_id"]["day"]]["users"] |= set(g["users"])
    by_day = [{"day": d, "changes": v["changes"], "active_users": len(v["users"])} for d, v in sorted(days.items(), reverse=True)]
    summary = {"user_count": len(out), "active_count": sum(r["activity"] == "active" for r in out), "login_count": sum(r["logins"] for r in out),
               "change_count": sum(r["created"] + r["edited"] + r["deleted"] for r in out), "check_count": sum(r["checks"] for r in out),
               "idle_count": sum(r["activity"] == "no activity" for r in out), "pending_access_count": sum(r["access"] == "pending" for r in out)}
    return report("User Activity", start, end, summary, users=out, by_day=by_day,
                  basis=("Per user for the period (IST): logins, entries created / edited / deleted (from the change history, automatic writes "
                         "excluded) and checking decisions. Site users see only colleagues on their sites and only changes tagged to their "
                         f"sites. {PEOPLE_BASIS}"))
