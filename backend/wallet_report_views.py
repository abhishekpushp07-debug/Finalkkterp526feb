"""Dated wallet reports; custody movements never become company expenses."""
from collections import defaultdict
from math import isfinite
from financial_report_common import complete, scoped, period_bounds, inside, report
from opening_contracts import opening_signed
from material_report_sources import ids
from reconciliation_proof import balance_proof
from supplier_settlement import money
from report_row_filters import matches


async def wallet_view(view, user, filters):
    start = filters.get("date_from")
    end, previous = period_bounds(start, filters.get("date_to"))
    scope = scoped(user, filters.get("site_ids"))
    query = {"company_id": user["company_id"]}
    if scope.get("site_id"):
        query["$or"] = [{"site_id": scope["site_id"]}, {"wallet_type": "SITE", "owner_id": scope["site_id"]}]
    wallets = await complete("roznamcha_wallets", query)
    visible = {w["id"]: w for w in wallets}
    staff = set(ids(filters.get("staff_ids")))
    selected = [w for w in wallets if (not filters.get("wallet_type") or w["wallet_type"] == filters["wallet_type"])
        and (not staff or (w["wallet_type"] == "STAFF" and w.get("owner_id") in staff))]
    chosen = {w["id"]: w for w in selected}
    entries = await complete("roznamcha_entries", {"company_id": user["company_id"],
        "wallet_id": {"$in": list(chosen)}, "entry_date": {"$lte": end}}) if chosen else []
    grouped = defaultdict(list)
    for e in entries:
        try:
            amount = float(e["amount"])
            e["amount_missing"] = not isfinite(amount)
        except (KeyError, TypeError, ValueError):
            amount, e["amount_missing"] = 0, True
        e["amount"] = 0 if e["amount_missing"] else money(amount)
        grouped[e["wallet_id"]].append(e)
    balances, proofs, missing = [], [], []
    for wallet in selected:
        source = grouped[wallet["id"]]
        prior = [e for e in source if start and e["entry_date"] < start]
        period = [e for e in source if inside(e["entry_date"], start, end)]
        delta = lambda seq: money(sum(e["amount"] * (1 if e["entry_type"] == "CREDIT" else -1) for e in seq if e.get("entry_type") in ("CREDIT", "DEBIT")))
        initial = opening_signed(wallet, previous) if previous else 0
        introduced = money(opening_signed(wallet, end) - initial)
        opening = money(initial + delta(prior))
        credits = money(sum(e["amount"] for e in period if e.get("entry_type") == "CREDIT"))
        debits = money(sum(e["amount"] for e in period if e.get("entry_type") == "DEBIT"))
        closing = money(opening + introduced + credits - debits)
        unknown_opening = bool(wallet.get("opening_balance") and wallet.get("opening_events") is None and not (wallet.get("opening_date") or wallet.get("opening_balance_date")))
        gaps = ["Recorded nonzero opening lacks an effective date"] if unknown_opening else []
        if any(e.get("entry_type") not in ("CREDIT", "DEBIT") or e["amount_missing"] for e in source):
            gaps.append("A recorded cash entry lacks a valid direction or amount")
        unknown = bool(gaps)
        if gaps:
            missing.append({"source_id": wallet["id"], "source_type": "wallet", "issues": gaps})
        balances.append({"source_id": wallet["id"], "source_type": "wallet", "wallet_name": wallet["name"],
            "wallet_type": wallet["wallet_type"], "active": wallet.get("active", True),
            "opening_balance": None if unknown_opening else opening, "opening_introduced": introduced, "credits": credits, "debits": debits,
            "current_balance": None if unknown else closing, "known_recorded_balance": closing})
        proofs.append(balance_proof(wallet["id"], wallet["name"], opening=None if unknown_opening else opening,
            introduced=introduced, increases=credits, decreases=debits, closing=None if unknown else closing,
            missing=gaps, source_ids=[e["id"] for e in source] + [e.get("source_id") or wallet["id"] for e in wallet.get("opening_events", [])]))
    if view == "wallet-balances":
        balances = [b for b in balances if matches(b, filters, "current_balance", ("wallet_name", "wallet_type"))]
        keep = {b["source_id"] for b in balances}
        proofs = [p for p in proofs if p["entity_id"] in keep]
        missing = [m for m in missing if m["source_id"] in keep]
        entries = [e for e in entries if e["wallet_id"] in keep]
    period_entries = [e for e in entries if inside(e["entry_date"], start, end)]
    sources = [{"source_id": e["wallet_id"], "source_type": "wallet", "entry_id": e["id"], "date": e["entry_date"],
        "wallet": chosen[e["wallet_id"]]["name"], "direction": e.get("entry_type"), "amount": None if e["amount_missing"] else e["amount"],
        "kind": e.get("sub_type"), "transfer_id": e.get("transfer_id")} for e in period_entries]
    data = balances
    summary = {"total_wallets": len(balances), "total_balance": None if missing else money(sum(b["current_balance"] for b in balances)),
        "known_recorded_balance": money(sum(b["known_recorded_balance"] for b in balances)), "missing_history_count": len(missing)}
    proofs.insert(0, balance_proof("selected-wallets", "Selected wallet cash", opening=None if any(b["opening_balance"] is None for b in balances) else sum(b["opening_balance"] for b in balances),
        introduced=sum(b["opening_introduced"] for b in balances), increases=sum(b["credits"] for b in balances),
        decreases=sum(b["debits"] for b in balances), closing=summary["total_balance"], missing=missing,
        source_ids=[p["entity_id"] for p in proofs]))
    if view == "transfers-summary":
        transfers = defaultdict(list)
        for e in period_entries:
            if e.get("transfer_id"):
                transfers[e["transfer_id"]].append(e)
        data = []
        for tid, legs in transfers.items():
            first = next((e for e in legs if e.get("entry_type") == "DEBIT"), legs[0])
            debit = money(sum(e["amount"] for e in legs if e.get("entry_type") == "DEBIT"))
            credit = money(sum(e["amount"] for e in legs if e.get("entry_type") == "CREDIT"))
            counterpart = visible.get(first.get("counterparty_wallet_id"))
            data.append({"transfer_id": tid, "date": first["entry_date"], "source_id": first["wallet_id"], "source_type": "wallet",
                "wallet": chosen[first["wallet_id"]]["name"], "counterparty": counterpart.get("name") if counterpart else "Outside report scope",
                "transfer_amount": money(first["amount"]), "scoped_debit": debit, "scoped_credit": credit,
                "scoped_cash_change": money(credit - debit), "company_expense": 0})
        data = [r for r in data if matches(r, filters, "transfer_amount", ("wallet", "counterparty"))]
        summary.update(transfer_count=len(data), total_transferred=money(sum(r["transfer_amount"] for r in data)),
            scoped_cash_change=money(sum(r["scoped_cash_change"] for r in data)))
    elif view in ("site-expenses", "staff-expenses", "pending-expenses"):
        q = {**scope, "$expr": {"$and": [
            {"$lte": [{"$ifNull": ["$entry_date", "$expense_date"]}, end]},
            {"$gte": [{"$ifNull": ["$entry_date", "$expense_date"]}, start or "0001-01-01"]}]}}
        if view == "pending-expenses":
            q["checked_status"] = "unchecked"
        if filters.get("categories"):
            q["category"] = {"$in": ids(filters["categories"])}
        if staff or filters.get("wallet_type"):
            q["wallet_id"] = {"$in": list(chosen)}
        expenses = await complete("roznamcha_expenses", q)
        expense_wallets = {w["id"]: w for w in await complete("roznamcha_wallets", {"company_id": user["company_id"],
            "id": {"$in": list({e["wallet_id"] for e in expenses})}})} if expenses else {}
        if view == "staff-expenses":
            expenses = [e for e in expenses if expense_wallets.get(e["wallet_id"], {}).get("wallet_type") == "STAFF"]
        sources = [{"source_id": e["wallet_id"] if e["wallet_id"] in visible else None, "source_type": "wallet", "expense_id": e["id"],
            "date": e.get("entry_date") or e.get("expense_date"), "wallet": visible.get(e["wallet_id"], {}).get("name", "Outside custody scope"),
            "site_id": e.get("site_id"), "site": e.get("site_name", "Unallocated"), "category": e.get("category"),
            "amount": e["amount"], "checked_status": e.get("checked_status")} for e in expenses]
        sources = [r for r in sources if matches(r, filters, "amount", ("wallet", "site", "category"))]
        data = sources
        summary.update(total_expenses=len(sources), total_spent=money(sum(e["amount"] for e in sources)))
    result = report("Cash " + view.replace("-", " ").title(), start, end, summary,
        basis="Dated opening + credits − debits = closing. Inactive wallets retained historically; transfers change custody, never company expense. Empty wallets are valid zero balances, not missing history.",
        breakdown=data, sources=sources, reconciliation=proofs, missing_history=missing)
    return {**result, "data": data, "tiles": summary}