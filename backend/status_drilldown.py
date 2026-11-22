"""Source rows for the same Current Status components; no separate balancing logic.

Owner rule 2026-11-23 (profit_rules): one rupee sits in one tab only. Supplier payment / advance are showcase tabs, never kharcha."""
from deps import db, get_payable_party_types
from supplier_settlement import money
from status_salary import salary_components, bounded
from status_commission import commission_components
from profit_rules import (advance_rows, supplier_advance_rows, govt_cost, independent_payment_query, WALLET_KHARCH, pc_match)

LABELS = {"non_supplier_cost": "Non-supplier payments", "other_cost": "Other cost", "pc_cost": "PC", "total_cost": "Total expense excl suppl",
          "total_expense": "Total Expense", "supplier_payment": "Supplier payment (sirf jaankari)",
          "advance_to_supplier": "Advance to Supplier (sirf jaankari)", "income_from_source": "Income From Source"}
FORMULAS = {
    "non_supplier_cost": "Supplier ke alawa individuals ko diya payment (bank, cash, wallet) + staff advance jo abhi adjust nahi hua. Supplier ka payment / advance yahan nahi.",
    "other_cost": "Daily Kharch + wallet ka category kharch + salary (bani hui) + P2 commission + BG charges + govt katautiyan. Wallet se kisi party ko diya paisa yahan nahi.",
    "pc_cost": "Is site ki PC entries ka jod (reverse hui entry minus me).",
    "total_cost": "Total expense excl suppl = Non-supplier payments + Other cost + PC.",
    "total_expense": "Total Expense = Bill Value + Total expense excl suppl.",
    "supplier_payment": "Suppliers (bill wali parties) ko diya kul payment: bank, cash, wallet. Sirf jaankari: kisi total, Status ya profit me nahi judta.",
    "advance_to_supplier": "Supplier ko bill se zyada diya paisa (aaj tak). Sirf jaankari: kharcha nahi; bill aane par bill hi kharcha banta hai.",
}


async def source_cost_detail(user, field, start, end, site_id=None):
    from routers.dashboard_widgets import compute_partb_site_table
    sites, totals, _ = await compute_partb_site_table(user["company_id"], start, end,
        [site_id] if site_id else None, user=user)
    names = {s["site_id"]: s["site_name"] for s in sites}
    ids = list(names)
    cid = user["company_id"]
    base = {"company_id": cid, "site_id": {"$in": ids}}
    payable = await get_payable_party_types(cid)
    rows = []

    async def add(collection, date_field, amount_field, source, extra=None):
        docs = await bounded(db[collection].find({**base, date_field: {"$gte": start, "$lte": end}, **(extra or {})}, {"_id": 0}))
        for doc in docs:
            amount = doc.get(amount_field)
            if collection == "bills":
                amount = doc.get("grand_total", doc.get("total_amount", 0))
            if collection == "govt_receipts":
                amount = govt_cost(doc)
            label = source
            if collection == "payments" and doc.get("source_module") == "wallet_spend":
                label = f"{source} (wallet se: {doc.get('wallet_name') or 'wallet'})"
            rows.append({"source": label, "source_id": doc["id"], "date": doc.get(date_field),
                "category": doc.get("category") or doc.get("party_name") or source,
                "site": names.get(doc.get("site_id"), "Unallocated"), "entry_count": 1, "total_amount": money(amount or 0)})

    async def add_pc():
        from pc_entries import can as pc_can
        if field == "pc_cost" and pc_can(user, "view"):
            for doc in await bounded(db.pc_entries.find(pc_match(cid, start, end, ids), {"_id": 0}).sort("pc_date", 1)):
                rows.append({"source": "PC", "source_id": doc["id"], "date": doc["pc_date"], "category": doc.get("officer_name") or "PC",
                    "site": names.get(doc.get("site_id"), "Unallocated"), "entry_count": 1, "total_amount": money(doc.get("amount") or 0),
                    "basis": " · ".join(x for x in (doc.get("pc_no"), "Cash" if doc.get("is_cash") else "Cash nahi", doc.get("given_by")) if x)})
            return
        for site in sites:  # outside the PC section PC is only a total: no names, no remarks
            if site.get("pc_cost"):
                rows.append({"source": "PC (sirf total)", "source_id": f"pc:{site['site_id']}", "date": end, "category": "PC",
                    "site": site["site_name"], "entry_count": site.get("counts", {}).get("pc", 0), "total_amount": site["pc_cost"]})

    if field == "income_from_source":
        await add("other_income", "income_date", "total_amount", "Recognised other income", {"auto_source": {"$ne": "fd_interest"}})
        await add("fd_income", "income_date", "amount", "Actual FD interest income")
    if field in {"non_supplier_cost", "total_cost", "total_expense"}:
        await add("payments", "payment_date", "amount", "Non-supplier payment", independent_payment_query(payable))
        for row in await advance_rows(user, start, end, ",".join(ids) if ids else None):
            if row["site_id"] in names:
                rows.append({"source": "Staff advance not yet adjusted", "source_id": row["source_id"], "date": row["date"], "category": row["category"],
                    "site": names[row["site_id"]], "entry_count": 1, "total_amount": row["amount"], "basis": row["basis"]})
    if field == "total_expense":
        await add("bills", "bill_date", "grand_total", "External invoice cost", {"bill_type": {"$ne": "site_transfer_bill"}})
    if field in {"other_cost", "total_cost", "total_expense"}:
        await add("expenses", "expense_date", "amount", "Daily Kharch", {"expense_type": {"$ne": "salary"}})
        salary = await salary_components(cid, start, end, ids, user)
        for row in salary["rows"]:
            rows.append({"source": row["source"], "source_id": row["id"], "date": row["date"],
                "category": row["category"], "site": names[row["site_id"]], "entry_count": 1,
                "total_amount": row["amount"], "basis": row["basis"]})
        wallet = await bounded(db.roznamcha_expenses.find({**base, **WALLET_KHARCH}, {"_id": 0}))
        for row in wallet:
            when = row.get("entry_date") or row.get("expense_date") or ""
            if start <= when <= end:
                rows.append({"source": "Wallet kharch (category)", "source_id": row["id"], "date": when,
                    "category": row.get("category") or "Wallet", "site": names[row["site_id"]],
                    "entry_count": 1, "total_amount": money(row.get("amount", 0))})
        _, commissions = await commission_components(cid, start, end, ids)
        for row in commissions:
            rows.append({"source": "P2 commission", "source_id": row["id"], "date": row["date"],
                "category": row["event"], "site": names.get(row["site_id"], "Unallocated"),
                "entry_count": 1, "total_amount": row["commission_amount"], "basis": row["basis"]})
        await add("bg_expenses", "expense_date", "amount", "BG charges")
        await add("govt_receipts", "receipt_date", "deduction_expense", "Government deduction (TDS / GST / other)")
    if field in {"pc_cost", "total_cost", "total_expense"}:
        await add_pc()
    if field == "supplier_payment":
        docs = await bounded(db.payments.find({**base, "payment_date": {"$gte": start, "$lte": end}, "party_type": {"$in": payable}}, {"_id": 0}))
        parties = {p["id"]: p["name"] async for p in db.parties.find({"company_id": cid, "id": {"$in": list({d.get("party_id") for d in docs} - {None})}},
                                                                    {"_id": 0, "id": 1, "name": 1})}
        for doc in docs:
            mode = f"Wallet — {doc.get('wallet_name') or ''}".strip(" —") if doc.get("source_module") == "wallet_spend" else "Cash" if doc.get("is_cash") else "Bank"
            rows.append({"source": "Supplier payment" if (doc.get("amount") or 0) >= 0 else "Supplier payment reversed", "source_id": doc["id"],
                "date": doc.get("payment_date"), "category": parties.get(doc.get("party_id")) or doc.get("party_type") or "Supplier",
                "site": names.get(doc.get("site_id"), "Unallocated"), "entry_count": 1, "total_amount": money(doc.get("amount") or 0),
                "basis": " · ".join(x for x in (doc.get("payment_no"), mode) if x)})
    if field == "advance_to_supplier":
        advances = await supplier_advance_rows(user, start, end, ",".join(ids) if ids else None)
        parties = {p["id"]: p["name"] async for p in db.parties.find({"company_id": cid, "id": {"$in": list({a.get("party_id") for a in advances} - {None})}},
                                                                    {"_id": 0, "id": 1, "name": 1})}
        for row in advances:
            if row["site_id"] in names:
                rows.append({"source": "Advance to supplier", "source_id": row["source_id"], "date": row["date"],
                    "category": parties.get(row.get("party_id")) or row["category"], "site": names[row["site_id"]], "entry_count": 1,
                    "total_amount": row["amount"], "basis": " · ".join(x for x in (row.get("ref"), row["category"]) if x)})
    rows.sort(key=lambda row: (row["date"] or "", row["source_id"], row["site"]))
    total = money(sum(row["total_amount"] for row in rows))
    headline = totals.get(field, 0)
    return {"rows": rows, "count": len(rows), "meta": {"field": field, "label": LABELS.get(field, field.replace("_", " ").title()),
        "site_name": ", ".join(names.values()) or "No active sites", "period": {"from": start, "to": end},
        "total": total, "headline_total": headline, "reconciliation_difference": money(total - headline),
        "info_only": field in ("supplier_payment", "advance_to_supplier"),
        "formula": FORMULAS.get(field, "Same dated source components as Current Status; original site allocations, no duplicate mirrors or principal income."),
        "columns": ["source", "date", "category", "site", "entry_count", "total_amount", "basis", "source_id"]},
        "calculation_basis": "earned_source_cost_v163_one_rupee_one_tab", "rows_complete": True}
