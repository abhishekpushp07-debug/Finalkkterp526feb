"""Source rows for the same Current Status components; no separate balancing logic.

Owner rule 2026-11-23 (profit_rules): one rupee sits in one tab only. Supplier payment / advance are showcase tabs, never kharcha."""
import kharcha_live
from deps import db, get_payable_party_types
from supplier_settlement import money
from status_salary import salary_components, bounded
from status_commission import commission_components
from profit_rules import (advance_rows, supplier_advance_rows, govt_cost, independent_payment_query, WALLET_KHARCH, pc_match, staff_paid_rule)
from rejected_rule import counting, counting_for
from expense_interest_rows import interest_paid_rows, interest_paid_rule

LABELS = {"non_supplier_cost": "Non-supplier payments", "other_cost": "Other cost", "pc_cost": "PC", "total_cost": "Total expense excl suppl",
          "total_expense": "Total Expense", "supplier_payment": "Supplier payment (sirf jaankari)", "bill_value": "Bill Value (supplier)",
          "advance_to_supplier": "Advance to Supplier", "income_from_source": "Income From Source",
          "transfer_kharcha": "Site transfer kharcha", "transfer_income": "Site transfer income", "interest_paid": "Interest paid (byaaj diya)"}
FORMULAS = {
    "bill_value": "Supplier challan apni tareekh par kharcha; uska bill aane par bill ki tareekh par sirf farak (bill − challan ka hissa). Subcontractor / labour ke bill yahan nahi (unka kharcha payment hai).",
    "non_supplier_cost": "Supplier ke alawa har individual ko diya payment (bank, cash, wallet; subcontractor / labour contractor bhi; Payment + TDS poori rakam) + staff advance (diya plus, wapsi minus).",
    "other_cost": "Daily Kharch + wallet ka category kharch + salary (jo di + Salary TDS jama; bani hui salary sirf baaki) + P2 commission + BG charges + govt katautiyan + byaaj diya (loan ki site par; mool nahi). Wallet se kisi party ko diya paisa yahan nahi.",
    "pc_cost": "Is site ki PC entries ka jod (reverse hui entry minus me).",
    "total_cost": "Total expense excl suppl = Non-supplier payments + Other cost + PC.",
    "interest_paid": "Lender ko diya hua byaaj hi kharcha hai (loan payment ka byaaj hissa; payment reverse ho ya lender byaaj lautaye to minus), loan ki site par. Mool ki wapsi kabhi kharcha nahi.",
    "total_expense": "Total Expense = Bill Value + Total expense excl suppl + Site transfer kharcha. Advance to Supplier sirf jaankari hai, isme nahi.",
    "supplier_payment": "Sirf Supplier type ko diya kul payment: bank, cash, wallet. Sirf jaankari: kisi total, Status ya profit me nahi judta. Contractor / subcontractor / baaki individuals ki payment kharcha hai (Non-supplier payments).",
    "advance_to_supplier": "Supplier ko bill + bina bill wale challan se zyada diya paisa (aaj tak). Sirf jaankari: kharcha nahi, kisi total, Status ya profit me nahi judta.",
    "transfer_kharcha": "Har dusri site ke saath: aaya maal vs bheja maal (dono dikhte hain). Aaya zyada = farak kharcha. Company card par andar ka transfer cancel ho jata hai.",
    "transfer_income": "Har dusri site ke saath: bheja maal vs aaya maal. Bheja zyada = farak Site transfer income (Income from Source se alag).",
}
TRANSFER_REPORT = "/reports/site-transfers?report=by-item"


async def source_cost_detail(user, field, start, end, site_id=None):
    from routers.dashboard_widgets import compute_partb_site_table
    sites, totals, _ = await compute_partb_site_table(user["company_id"], start, end,
        [site_id] if site_id else None, user=user)
    names = {s["site_id"]: s["site_name"] for s in sites}
    ids = list(names)
    cid = user["company_id"]
    base = {"company_id": cid, "site_id": {"$in": ids}}
    payable = await get_payable_party_types(cid)
    live = totals.get("calculation_basis") == kharcha_live.RULE
    rows = []

    def add_event(row, source):
        if row["site_id"] in names:
            rows.append({"source": source or row.get("label"), "source_type": row["source_type"], "source_id": row["source_id"], "date": row["date"],
                         "category": party_names.get(row.get("party_id")) or "Supplier", "site": names[row["site_id"]], "entry_count": 1,
                         "total_amount": row["amount"], "basis": " · ".join(x for x in (row.get("ref"), row.get("label")) if x)})

    party_names = {}

    async def load_party_names(items):
        ids = list({i.get("party_id") for i in items} - {None})
        if ids:
            party_names.update({p["id"]: p["name"] async for p in db.parties.find({"company_id": cid, "id": {"$in": ids}}, {"_id": 0, "id": 1, "name": 1})})

    async def add_supplier_bills():
        events = await kharcha_live.period_events(cid, start, end, ids)
        await load_party_names(events)
        for e in events:
            add_event(e, e["label"])

    async def add_supplier_advances():
        advances = await kharcha_live.supplier_advances(cid, start, end, ids)
        await load_party_names(advances)
        for a in advances:
            add_event({**a, "label": "Advance to supplier"}, "Advance to supplier")

    def add_pairs(side):
        """Site: its counterpart lines of that side. Company: only lines with sites outside the chosen ones (inside ones cancel)."""
        if site_id:
            pairs = [{**p, "for_site": s["site_name"], "for_site_id": s["site_id"]} for s in sites if s["site_id"] == site_id
                     for p in s.get("transfer_pairs") or [] if p["counted_as"] == side]
        else:
            pairs = [p for p in kharcha_live.boundary_pairs(sites, ids) if p["counted_as"] == side]
        for p in pairs:
            here, there = p["for_site_id"], p["site_id"]
            rows.append({"source": "Site transfer", "date": end, "category": p["counted_as"], "site": p["for_site"], "counterpart": p["site"],
                         "received": p["received"], "sent": p["sent"], "entry_count": p.get("transfers", 0), "total_amount": p["net"],
                         "source_id": f"transfer:{here}:{there}",
                         "open_url": f"{TRANSFER_REPORT}&date_from={start}&date_to={end}&source_sites={there},{here}&dest_sites={here},{there}",
                         "basis": f"Aaya {money(p['received'])} · Bheja {money(p['sent'])} · farak {p['counted_as']}"})

    async def add(collection, date_field, amount_field, source, extra=None):
        docs = await bounded(db[collection].find(counting_for(collection, {**base, date_field: {"$gte": start, "$lte": end}, **(extra or {})}), {"_id": 0}))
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
        if live:
            docs = await bounded(db.payments.find(kharcha_live.payment_query(cid, start, end, ids), {"_id": 0}))
            await load_party_names(docs)
            for doc in docs:
                label = f"Payment to {doc.get('party_type') or 'individual'}".replace("_", " ")
                if doc.get("source_module") == "wallet_spend":
                    label = f"{label} (wallet se: {doc.get('wallet_name') or 'wallet'})"
                rows.append({"source": label, "source_id": doc["id"], "date": doc.get("payment_date"),
                    "category": doc.get("party_name") or party_names.get(doc.get("party_id")) or (doc.get("party_type") or "Payment").replace("_", " ").title(),
                    "site": names.get(doc.get("site_id"), "Unallocated"), "entry_count": 1, "total_amount": money(doc.get("amount") or 0)})
        else:
            await add("payments", "payment_date", "amount", "Non-supplier payment", independent_payment_query(payable))
        for row in await advance_rows(user, start, end, ",".join(ids) if ids else None):
            if row["site_id"] in names:
                rows.append({"source": row["category"] if staff_paid_rule() else "Staff advance not yet adjusted", "source_id": row["source_id"], "date": row["date"], "category": row["category"],
                    "site": names[row["site_id"]], "entry_count": 1, "total_amount": row["amount"], "basis": row["basis"]})
    if field in {"bill_value", "total_expense"} and live:
        await add_supplier_bills()
    if field == "total_expense" and live:
        if kharcha_live.advance_in_total():
            await add_supplier_advances()
        add_pairs("kharcha")
    if field in {"transfer_kharcha", "transfer_income"}:
        add_pairs(field.removeprefix("transfer_"))
    if field == "total_expense" and not live:
        await add("bills", "bill_date", "grand_total", "External invoice cost", {"bill_type": {"$ne": "site_transfer_bill"}})
    if field in {"other_cost", "total_cost", "total_expense"}:
        await add("expenses", "expense_date", "amount", "Daily Kharch", {"expense_type": {"$ne": "salary"}})
        salary = await salary_components(cid, start, end, ids, user)
        for row in salary["rows"]:
            rows.append({"source": row["source"], "source_id": row["id"], "date": row["date"],
                "category": row["category"], "site": names[row["site_id"]], "entry_count": 1,
                "total_amount": row["amount"], "basis": row["basis"]})
        wallet = await bounded(db.roznamcha_expenses.find(counting({**base, **WALLET_KHARCH}), {"_id": 0}))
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
    if field in {"interest_paid", "other_cost", "total_cost", "total_expense"} and live:
        paid = [r for r in await interest_paid_rows(user, start, end, ",".join(ids)) if r["site_id"] in names] if ids and interest_paid_rule() else []
        await load_party_names(paid)
        for r in paid:
            rows.append({"source": r["category"], "source_id": r["source_id"], "date": r["date"], "category": party_names.get(r.get("party_id")) or "Lender",
                "site": names[r["site_id"]], "entry_count": 1, "total_amount": r["amount"], "basis": " · ".join(x for x in (r.get("ref"), r["basis"]) if x)})
    if field == "supplier_payment":
        kinds = kharcha_live.info_payment_types(payable) if live else payable
        docs = await bounded(db.payments.find(counting({**base, "payment_date": {"$gte": start, "$lte": end}, "party_type": {"$in": kinds}}), {"_id": 0}))
        parties = {p["id"]: p["name"] async for p in db.parties.find({"company_id": cid, "id": {"$in": list({d.get("party_id") for d in docs} - {None})}},
                                                                    {"_id": 0, "id": 1, "name": 1})}
        for doc in docs:
            mode = f"Wallet — {doc.get('wallet_name') or ''}".strip(" —") if doc.get("source_module") == "wallet_spend" else "Cash" if doc.get("is_cash") else "Bank"
            rows.append({"source": "Supplier payment" if (doc.get("amount") or 0) >= 0 else "Supplier payment reversed", "source_id": doc["id"],
                "date": doc.get("payment_date"), "category": parties.get(doc.get("party_id")) or doc.get("party_type") or "Supplier",
                "site": names.get(doc.get("site_id"), "Unallocated"), "entry_count": 1, "total_amount": money(doc.get("amount") or 0),
                "basis": " · ".join(x for x in (doc.get("payment_no"), mode) if x)})
    if field == "advance_to_supplier" and live:
        await add_supplier_advances()
    if field == "advance_to_supplier" and not live:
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
    key = {"bill_value": "total_bill_value"}.get(field, field)
    headline = (sites[0].get(key, 0) if site_id and sites else totals.get(key, 0))
    return {"rows": rows, "count": len(rows), "meta": {"field": field, "label": LABELS.get(field, field.replace("_", " ").title()),
        "site_name": ", ".join(names.values()) or "No active sites", "period": {"from": start, "to": end},
        "total": total, "headline_total": headline, "reconciliation_difference": money(total - headline),
        "info_only": field == "supplier_payment" or (field == "advance_to_supplier" and (not live or not kharcha_live.advance_in_total())),
        "formula": FORMULAS.get(field, "Same dated source components as Current Status; original site allocations, no duplicate mirrors or principal income."),
        "columns": (["site", "counterpart", "category", "total_amount", "received", "sent", "entry_count", "basis"] if field in ("transfer_kharcha", "transfer_income")
                    else ["source", "date", "category", "site", "entry_count", "total_amount", "basis", "source_id"])},
        "calculation_basis": totals.get("calculation_basis"), "rows_complete": True}
