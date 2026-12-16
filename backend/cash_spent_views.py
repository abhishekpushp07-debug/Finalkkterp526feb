"""Z03–Z05 wallet cash spent: dated expense rows (original − reversal), grouped by site or staff, with checking status."""
from collections import defaultdict
from financial_report_common import complete, scoped, period_bounds, report
from material_report_sources import ids
from supplier_settlement import money
from report_row_filters import matches
from rejected_rule import counting

STATUSES = ("checked", "unchecked", "rejected")
BASIS = ("Cash spent = wallet expense entries dated in the period; a reversal is a negative dated row, so net = spent − reversed. "
         "Transfers and opening cash only move custody and are never spent. Rejected entries stay spent until reversed. "
         "Pending = entries not yet checked.")
TEXT = ("entry_no", "wallet", "staff", "site", "category", "paid_to", "purpose", "bill_ref")


def totals(rows):
    out = {"expense_count": len(rows), "gross_spent": money(sum(r["amount"] for r in rows if r["amount"] > 0)),
           "reversed": money(sum(r["amount"] for r in rows if r["amount"] < 0)), "net_spent": money(sum(r["amount"] for r in rows))}
    for status in STATUSES:
        chosen = [r for r in rows if r["checked_status"] == status]
        out[f"{status}_count"], out[f"{status}_amount"] = len(chosen), money(sum(r["amount"] for r in chosen))
    return out


def grouped(rows, key, label):
    groups = defaultdict(list)
    for r in rows:
        groups[r[key]].append(r)
    return sorted(({label: g[0][label], **({"wallet": g[0]["wallet"]} if label == "staff" else {}), **totals(g)}
                   for g in groups.values()), key=lambda g: str(g[label]))


async def cash_spent_view(view, user, filters):
    start = filters.get("date_from")
    end, _ = period_bounds(start, filters.get("date_to"))
    scope = scoped(user, filters.get("site_ids"))
    day = {"$ifNull": ["$expense_date", "$entry_date"]}
    q = {**scope, "$expr": {"$and": [{"$lte": [day, end]}, {"$gte": [day, start or "0001-01-01"]}]}}
    if view == "pending-expenses":
        q["checked_status"] = "unchecked"
    if filters.get("categories"):
        q["category"] = {"$in": ids(filters["categories"])}
    wallets = {w["id"]: w for w in await complete("roznamcha_wallets", {"company_id": user["company_id"]})}
    limit = filters.get("_wallet_scope")   # None = owner / Super Admin
    if limit is not None:
        wallets = {i: w for i, w in wallets.items() if i in limit["use"] and not w.get("is_factory_cash")}
        q["wallet_id"] = {"$in": list(wallets)}
    staff = set(ids(filters.get("staff_ids")))
    wanted = [w for w in wallets.values() if (not filters.get("wallet_type") or w["wallet_type"] == filters["wallet_type"])
              and (view != "staff-expenses" or w["wallet_type"] == "STAFF") and (not staff or w.get("owner_id") in staff)]
    if staff or filters.get("wallet_type") or view == "staff-expenses":
        q["wallet_id"] = {"$in": [w["id"] for w in wanted]}
    expenses = await complete("roznamcha_expenses", counting(q))
    by_id = {x["id"]: x for x in expenses}
    outside = list({x["reverses_expense_id"] for x in expenses if x.get("reverses_expense_id") and x["reverses_expense_id"] not in by_id})
    originals = {**by_id, **({x["id"]: x for x in await complete("roznamcha_expenses",
        {"company_id": user["company_id"], "id": {"$in": outside}})} if outside else {})}
    entries = {e["id"]: e for e in await complete("roznamcha_entries", {"company_id": user["company_id"],
        "id": {"$in": [x.get("roznamcha_entry_id") for x in originals.values()]}}, projection={"_id": 0, "id": 1, "entry_no": 1})} if expenses else {}
    restricted = "site_id" in scope
    allowed = set(scope.get("site_id", {}).get("$in", []))
    rows = []
    for x in expenses:
        w = wallets.get(x["wallet_id"], {})
        visible = bool(w) and (not restricted or w.get("site_id") in allowed or (w.get("wallet_type") == "SITE" and w.get("owner_id") in allowed))
        original = originals.get(x.get("reverses_expense_id")) or {}
        rows.append({"date": x.get("expense_date") or x.get("entry_date"),
            "entry_no": entries.get(x.get("roznamcha_entry_id"), {}).get("entry_no"),
            "site": x.get("site_name") or "Unallocated", "wallet": w.get("name") if visible else "Outside custody scope",
            "wallet_type": w.get("wallet_type"), "staff": w.get("owner_name") if w.get("wallet_type") == "STAFF" else None,
            "category": x.get("category"), "paid_to": x.get("paid_to"), "purpose": x.get("purpose") or x.get("remarks"), "bill_ref": x.get("bill_ref"),
            "kind": "Reversal" if x.get("reverses_expense_id") else "Expense",
            "reverses": entries.get(original.get("roznamcha_entry_id"), {}).get("entry_no") if original else None,
            "reversed_on": x.get("reversal_date"), "amount": money(x["amount"]), "checked_status": x.get("checked_status") or "unchecked",
            "source_id": x["wallet_id"] if visible else None, "source_type": "wallet", "expense_id": x["id"],
            "site_id": x.get("site_id"), "owner_id": w.get("owner_id")})
    rows = sorted((r for r in rows if matches(r, filters, "amount", TEXT)), key=lambda r: (r["date"] or "", r["entry_no"] or ""))
    summary = {**totals(rows), "total_expenses": len(rows), "total_spent": money(sum(r["amount"] for r in rows)),
               "site_count": len({r["site_id"] for r in rows}), "staff_count": len({r["owner_id"] for r in rows if r["staff"]})}
    groups = {"staff": grouped([r for r in rows if r["staff"]], "owner_id", "staff")} if view == "staff-expenses" \
        else {"sites": grouped(rows, "site_id", "site")}
    if view == "pending-expenses":
        summary["oldest_pending_date"] = rows[0]["date"] if rows else None
    names = {"site-expenses": "Site Cash Spent", "staff-expenses": "Staff Cash Spent", "pending-expenses": "Pending Unchecked"}
    result = report(names[view], start, end, summary, basis=BASIS, **groups, expenses=rows, missing_history=[])
    return {**result, "data": rows, "tiles": summary}
