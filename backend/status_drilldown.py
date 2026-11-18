"""Source rows for the same Current Status components; no separate balancing logic."""
from deps import db, get_payable_party_types
from supplier_settlement import money
from payment_mirrors import CASH_MIRROR_MODULES
from status_salary import salary_components, bounded
from status_commission import commission_components
from profit_rules import advance_rows, govt_cost


async def source_cost_detail(user, field, start, end, site_id=None):
    from routers.dashboard_widgets import compute_partb_site_table
    sites, totals, _ = await compute_partb_site_table(user["company_id"], start, end,
        [site_id] if site_id else None, user=user)
    names = {s["site_id"]: s["site_name"] for s in sites}
    ids = list(names)
    base = {"company_id": user["company_id"], "site_id": {"$in": ids}}
    rows = []

    async def add(collection, date_field, amount_field, source, extra=None):
        docs = await bounded(db[collection].find({**base, date_field: {"$gte": start, "$lte": end}, **(extra or {})}, {"_id": 0}))
        for doc in docs:
            amount = doc.get(amount_field)
            if collection == "bills":
                amount = doc.get("grand_total", doc.get("total_amount", 0))
            if collection == "govt_receipts":
                amount = govt_cost(doc)
            rows.append({"source": source, "source_id": doc["id"], "date": doc.get(date_field),
                "category": doc.get("category") or doc.get("party_name") or source,
                "site": names.get(doc.get("site_id"), "Unallocated"), "entry_count": 1, "total_amount": money(amount or 0)})

    if field == "income_from_source":
        await add("other_income", "income_date", "total_amount", "Recognised other income", {"auto_source": {"$ne": "fd_interest"}})
        await add("fd_income", "income_date", "amount", "Actual FD interest income")
    if field in {"non_supplier_cost", "total_cost", "total_expense"}:
        await add("payments", "payment_date", "amount", "Independent non-supplier cost", {
            "party_type": {"$nin": await get_payable_party_types(user["company_id"])},
            "source_module": {"$nin": CASH_MIRROR_MODULES},
            "source_expense_id": {"$in": [None, ""]}, "cost_basis": {"$ne": "liability_settlement"}})
        for row in await advance_rows(user, start, end, ",".join(ids) if ids else None):
            if row["site_id"] in names:
                rows.append({"source": "Advance not yet adjusted", "source_id": row["source_id"], "date": row["date"], "category": row["category"],
                    "site": names[row["site_id"]], "entry_count": 1, "total_amount": row["amount"], "basis": row["basis"]})
    if field == "total_expense":
        await add("bills", "bill_date", "grand_total", "External invoice cost", {"bill_type": {"$ne": "site_transfer_bill"}})
    if field in {"other_cost", "total_cost", "total_expense"}:
        await add("expenses", "expense_date", "amount", "Daily Kharch", {"expense_type": {"$ne": "salary"}})
        salary = await salary_components(user["company_id"], start, end, ids, user)
        for row in salary["rows"]:
            rows.append({"source": row["source"], "source_id": row["id"], "date": row["date"],
                "category": row["category"], "site": names[row["site_id"]], "entry_count": 1,
                "total_amount": row["amount"], "basis": row["basis"]})
        wallet = await bounded(db.roznamcha_expenses.find(base, {"_id": 0}))
        for row in wallet:
            when = row.get("entry_date") or row.get("expense_date") or ""
            if start <= when <= end:
                rows.append({"source": "Cash wallet expense", "source_id": row["id"], "date": when,
                    "category": row.get("category") or "Wallet", "site": names[row["site_id"]],
                    "entry_count": 1, "total_amount": money(row.get("amount", 0))})
        _, commissions = await commission_components(user["company_id"], start, end, ids)
        for row in commissions:
            rows.append({"source": "P2 commission", "source_id": row["id"], "date": row["date"],
                "category": row["event"], "site": names.get(row["site_id"], "Unallocated"),
                "entry_count": 1, "total_amount": row["commission_amount"], "basis": row["basis"]})
        await add("bg_expenses", "expense_date", "amount", "BG charges")
        await add("govt_receipts", "receipt_date", "deduction_expense", "Government deduction (TDS / GST / other)")
    rows.sort(key=lambda row: (row["date"] or "", row["source_id"], row["site"]))
    total = money(sum(row["total_amount"] for row in rows))
    return {"rows": rows, "count": len(rows), "meta": {"field": field, "label": field.replace("_", " ").title(),
        "site_name": ", ".join(names.values()) or "No active sites", "period": {"from": start, "to": end},
        "total": total, "headline_total": totals[field], "reconciliation_difference": money(total - totals[field]),
        "formula": "Same dated source components as Current Status; original site allocations, no duplicate mirrors or principal income.",
        "columns": ["source", "date", "category", "site", "entry_count", "total_amount", "source_id"]},
        "calculation_basis": "earned_source_cost_v162", "rows_complete": True}