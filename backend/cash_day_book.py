"""Cash Day Book (owner 2026-11-27): every cash movement of the period, site-wise: which wallet, to/from whom, for what.
Wallet-to-wallet transfers are listed apart and never counted as money in/out; Govt receipt cheques (net cheque amount)
and P2 bank collections count as money in; cash kept outside every wallet is shown to the owner / Super Admin."""
from collections import defaultdict

from access_control.record_scope import can_view
from access_control.report_reader import report_context
from control_sources import today_ist
from deps import db
from financial_report_common import complete, scoped
from supplier_report_sources import period_bounds
from supplier_settlement import money
from wallet_access import is_boss, report_scope
from wallet_report_views import wallet_view
from rejected_rule import counting

KINDS = {"EXPENSE": "Kharch", "EXPENSE_REVERSAL": "Kharch wapas", "CASH_PAYMENT": "Payment", "CASH_PAYMENT_REVERSAL": "Payment wapas",
         "PC_PAYMENT": "PC", "PC_PAYMENT_REVERSAL": "PC wapas", "LOAN_CASH_RECEIPT": "Loan cash mila",
         "LOAN_CASH_RECEIPT_REVERSAL": "Loan cash wapas", "P2_COLLECTION": "P2 collection", "P2_COLLECTION_REVERSAL": "P2 wapas"}
PAID_FOR = {"loan": "Loan kisht", "staff_advance": "Staff advance", "salary": "Salary"}
NO_SITE = "Company / Office"


async def name_map(collection, cid, ids, field="name"):
    ids = list({i for i in ids if i})
    if not ids:
        return {}
    return {d["id"]: d async for d in db[collection].find({"company_id": cid, "id": {"$in": ids}}, {"_id": 0})}


def joined(*parts):
    return " · ".join(str(p) for p in parts if p)


def wallet_row(e, look):
    sub = e.get("sub_type") or e.get("entry_type")
    pay = look["payments"].get(e.get("source_payment_id")) or {}
    party = look["parties"].get(e.get("party_id") or e.get("linked_party_id") or pay.get("party_id")) or {}
    kind = KINDS.get(sub, sub.replace("_", " ").title())
    whom, purpose = e.get("paid_to_name") or party.get("name"), e.get("narration")
    if sub.startswith("CASH_PAYMENT"):
        named = PAID_FOR.get(pay.get("source_module")) or ("Salary" if pay.get("payment_type") == "staff_salary" else None)
        kind = f"{named} wapas" if named and sub.endswith("REVERSAL") else named or kind
        purpose = joined(look["ptypes"].get(pay.get("payment_type")), pay.get("remarks"), e.get("narration"))
    elif sub.startswith("EXPENSE"):
        purpose = joined(e.get("category"), e.get("purpose"), e.get("narration"))
    elif sub.startswith("PC_"):
        pc = look["pcs"].get(e.get("source_pc_id")) or {}
        whom = pc.get("officer_name") or whom
        purpose = e.get("narration") if sub.endswith("REVERSAL") else pc.get("remarks") or e.get("narration")
    elif sub.startswith("P2"):
        whom = (look["deals"].get(e.get("p2_deal_id")) or {}).get("counterparty_name") or whom
    return {"id": e["id"], "date": e["entry_date"], "entry_no": e.get("entry_no"), "wallet_id": e["wallet_id"], "wallet": e.get("wallet_name"),
            "mode": "Cash", "direction": "in" if e["entry_type"] == "CREDIT" else "out", "kind": kind, "whom": whom or "—",
            "purpose": purpose or "—", "amount": money(e["amount"]), "ref": e.get("source_no") or e.get("bill_ref") or e.get("entry_no") or "",
            "site_id": e.get("source_site_id") or e.get("site_id"), "checked_status": e.get("checked_status"),
            "created_by_name": e.get("created_by_name"), "created_at": e.get("created_at", "")}


def signed_row(doc, date, amount, wallet, mode, kind_in, kind_out, whom, purpose, ref):
    return {"id": doc["id"], "date": date, "entry_no": ref, "wallet_id": None, "wallet": wallet, "mode": mode,
            "direction": "in" if amount > 0 else "out", "kind": kind_in if amount > 0 else kind_out, "whom": whom or "—",
            "purpose": purpose or "—", "amount": money(abs(amount)), "ref": ref, "site_id": doc.get("site_id"),
            "checked_status": doc.get("checked_status"), "created_by_name": doc.get("created_by_name"), "created_at": doc.get("created_at", "")}


def transfer_lines(legs, sites):
    lines = []
    for tid, pair in legs.items():
        out = next((e for e in pair if e["entry_type"] == "DEBIT"), None)
        into = next((e for e in pair if e["entry_type"] == "CREDIT"), None)
        first = out or into
        site_id = (into or {}).get("site_id") or first.get("site_id")
        lines.append({"transfer_id": tid, "date": first["entry_date"], "entry_no": first.get("entry_no"), "amount": money(first["amount"]),
                      "from_wallet": out["wallet_name"] if out else first.get("counterparty_wallet_name"),
                      "to_wallet": into["wallet_name"] if into else first.get("counterparty_wallet_name"),
                      "site": (sites.get(site_id) or {}).get("name") or NO_SITE, "narration": first.get("narration") or "",
                      "created_by_name": first.get("created_by_name")})
    return sorted(lines, key=lambda r: (r["date"], r["entry_no"] or ""))


CASH_MODES = ("Cash", "Cash (wallet ke bahar)")


def totals(rows):
    cash = [r for r in rows if r["mode"] in CASH_MODES]
    cash_in = money(sum(r["amount"] for r in cash if r["direction"] == "in"))
    cash_out = money(sum(r["amount"] for r in cash if r["direction"] == "out"))
    cheque_in = money(sum(r["amount"] if r["direction"] == "in" else -r["amount"] for r in rows if r["mode"] not in CASH_MODES))
    return {"cash_in": cash_in, "cash_out": cash_out, "net_cash": money(cash_in - cash_out), "cheque_in": cheque_in, "entries": len(rows)}


async def outside_rows(user, query, start, end, look):
    """Cash that never went through a wallet: old cash payments and the cash part of Other Income (owner rule: it stays outside)."""
    payments = await complete("payments", counting({**query, "is_cash": True, "payment_date": {"$gte": start, "$lte": end},
        "source_module": {"$ne": "wallet_spend"}, "$or": [{"cash_wallet_entry_id": {"$exists": False}}, {"cash_wallet_entry_id": None}]}))
    income = await complete("other_income", counting({**query, "income_date": {"$gte": start, "$lte": end}, "cash_amount": {"$nin": [0, None]}}))
    parties = await name_map("parties", user["company_id"], [p.get("party_id") for p in payments])
    rows = [signed_row(p, p["payment_date"], -money(p.get("amount") or 0), "Wallet ke bahar", "Cash (wallet ke bahar)", "Cash wapas mila",
                       PAID_FOR.get(p.get("source_module"), "Payment"), (parties.get(p.get("party_id")) or {}).get("name"),
                       joined(look["ptypes"].get(p.get("payment_type")), p.get("remarks")), p.get("payment_no")) for p in payments if money(p.get("amount") or 0)]
    rows += [signed_row(i, i["income_date"], money(i["cash_amount"]), "Wallet ke bahar", "Cash (wallet ke bahar)", "Other income (cash)",
                        "Other income wapas", i.get("received_from"), joined(i.get("income_source"), i.get("remarks")),
                        i.get("entry_no")) for i in income]
    return rows


async def bank_in_rows(user, query, start, end):
    """Money in that is not cash but the owner wants in the day book: Govt receipt cheques (net) and P2 bank collections."""
    cid, rows = user["company_id"], []
    if can_view(user, "finance.receipt"):
        receipts = await complete("govt_receipts", counting({**query, "receipt_date": {"$gte": start, "$lte": end}, "net_amount": {"$nin": [0, None]}}))
        banks = await name_map("bank_accounts", cid, [r.get("bank_account_id") for r in receipts])
        projects = await name_map("projects", cid, [r.get("project_id") for r in receipts])
        rows += [signed_row(r, r["receipt_date"], money(r["net_amount"]), (banks.get(r.get("bank_account_id")) or {}).get("bank_name") or "Bank", "Cheque", "Govt receipt (cheque)", "Govt receipt wapas",
                            (projects.get(r.get("project_id")) or {}).get("name") or "Govt", joined(r.get("ra_bill_no") and f"RA bill {r['ra_bill_no']}",
                            r.get("cheque_no") and f"Cheque {r['cheque_no']}", r.get("remarks")), r.get("receipt_no")) for r in receipts]
    if can_view(user, "finance.p2"):
        p2 = await complete("p2_receipts", counting({**query, "receipt_date": {"$gte": start, "$lte": end}, "mode": {"$ne": "cash"}, "amount_received": {"$nin": [0, None]}}))
        deals = await name_map("p2_deals", cid, [r.get("p2_deal_id") for r in p2])
        banks = await name_map("bank_accounts", cid, [r.get("bank_account_id") for r in p2])
        rows += [signed_row(r, r["receipt_date"], money(r["amount_received"]), (banks.get(r.get("bank_account_id")) or {}).get("bank_name") or "Bank",
                            (r.get("mode") or "bank").upper(), "P2 collection (bank)", "P2 wapas", (deals.get(r.get("p2_deal_id")) or {}).get("counterparty_name"),
                            joined((deals.get(r.get("p2_deal_id")) or {}).get("deal_no"), r.get("reference_no"), r.get("remarks")), r.get("receipt_no")) for r in p2]
    return rows


async def all_visible_wallets(user, start, end):
    """Dated balances of every wallet this person may see; a site filter picks rows, not wallets (a staff wallet spends on many sites)."""
    ctx = report_context.get()
    token = report_context.set({**ctx, "requested": None}) if ctx else None
    try:
        view = await wallet_view("wallet-balances", user, {"date_from": start, "date_to": end, "_wallet_scope": await report_scope(user)})
    finally:
        if token:
            report_context.reset(token)
    return view["sections"]["breakdown"]


async def cash_day_book(user, date_from=None, date_to=None, site_ids=None):
    cid = user["company_id"]
    end = date_to or today_ist()   # "All Time" / open end = up to today
    start = date_from or end
    end, _ = period_bounds(start, end)
    wanted = {s for s in (site_ids or "").split(",") if s}
    query = scoped(user, site_ids)
    balances = await all_visible_wallets(user, start, end)
    wallet_ids = [b["source_id"] for b in balances]
    from rejected_cash import live
    entries = await complete("roznamcha_entries", live({"company_id": cid, "wallet_id": {"$in": wallet_ids},
                                                        "entry_date": {"$gte": start, "$lte": end}})) if wallet_ids else []
    look = {"payments": await name_map("payments", cid, [e.get("source_payment_id") for e in entries]),
            "pcs": await name_map("pc_entries", cid, [e.get("source_pc_id") for e in entries]),
            "deals": await name_map("p2_deals", cid, [e.get("p2_deal_id") for e in entries]),
            "ptypes": {t["code"]: t.get("name") async for t in db.payment_types.find({"company_id": cid}, {"_id": 0, "code": 1, "name": 1})}}
    look["parties"] = await name_map("parties", cid, [e.get("party_id") or e.get("linked_party_id") for e in entries]
                                     + [p.get("party_id") for p in look["payments"].values()])
    sites = {s["id"]: s async for s in db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1, "status": 1})}
    legs, rows = defaultdict(list), []
    for e in entries:
        if e.get("transfer_id"):
            legs[e["transfer_id"]].append(e)
        elif e.get("entry_type") in ("CREDIT", "DEBIT"):
            rows.append(wallet_row(e, look))
    rows += await bank_in_rows(user, query, start, end)
    if is_boss(user):
        rows += await outside_rows(user, query, start, end, look)
    if wanted:
        rows = [r for r in rows if r["site_id"] in wanted]
    transfers = transfer_lines(legs, sites)
    if wanted:
        transfers = [t for t in transfers if any(e.get("site_id") in wanted for e in legs[t["transfer_id"]])]
    groups = defaultdict(list)
    for r in sorted(rows, key=lambda r: (r["date"], r["created_at"], r["entry_no"] or "")):
        r["site"] = (sites.get(r["site_id"]) or {}).get("name") or NO_SITE
        groups[r["site_id"] if r["site_id"] in sites else None].append(r)
    order = sorted(groups, key=lambda s: (s is None, (sites.get(s) or {}).get("status") == "inactive", (sites.get(s) or {}).get("name", "")))
    segments = [{"site_id": s, "site": (sites.get(s) or {}).get("name") or NO_SITE, "site_status": (sites.get(s) or {}).get("status", "active"),
                 **totals(groups[s]), "rows": groups[s]} for s in order]
    kept = {t["transfer_id"] for t in transfers}
    moved = {r["wallet_id"] for r in rows if r["wallet_id"]} | {e["wallet_id"] for tid in kept for e in legs[tid]}
    wallets = []
    for b in balances:
        if wanted and b["source_id"] not in moved:
            continue
        mine = [e for t in legs.values() for e in t if e["wallet_id"] == b["source_id"]]   # the wallet table is always the whole wallet
        t_in = money(sum(e["amount"] for e in mine if e["entry_type"] == "CREDIT"))
        t_out = money(sum(e["amount"] for e in mine if e["entry_type"] == "DEBIT"))
        opening = None if b["opening_balance"] is None else money(b["opening_balance"] + b["opening_introduced"])   # opening cash recorded inside the period counts as opening
        wallets.append({"wallet_id": b["source_id"], "wallet": b["wallet_name"], "wallet_type": b["wallet_type"], "opening": opening,
                        "cash_in": money(b["credits"] - t_in), "cash_out": money(b["debits"] - t_out), "transfer_in": t_in, "transfer_out": t_out,
                        "closing": b["current_balance"], **({} if b["active"] else {"disabled": True})})
    live, off = [w for w in wallets if not w.get("disabled")], [w for w in wallets if w.get("disabled")]   # a disabled wallet is listed, never in a total
    summary = {**totals(rows), "transfers": money(sum(t["amount"] for t in transfers)), "transfer_count": len(transfers), "sites": len(segments),
               "opening": None if wanted or any(w["opening"] is None for w in live) else money(sum(w["opening"] for w in live)),
               "closing": None if wanted or any(w["closing"] is None for w in live) else money(sum(w["closing"] for w in live))}
    held = {"disabled_opening": money(sum(w["opening"] or 0 for w in off)), "disabled_closing": money(sum(w["closing"] or 0 for w in off))}
    if not wanted and any(held.values()):
        summary.update(held)
    return {"period": {"from": start, "to": end}, "summary": summary, "segments": segments, "transfers": transfers, "wallets": wallets,
            "scope": {"all_wallets": is_boss(user), "site_filter": sorted(wanted), "outside_wallets": is_boss(user),
                      "cheques": can_view(user, "finance.receipt"), "p2_bank": can_view(user, "finance.p2")}}
