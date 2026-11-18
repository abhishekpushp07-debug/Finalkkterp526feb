"""Owner's profit rulebook — the one place every profit / expense / status figure takes its rules from.

Kharcha = jo BANA: bill raised, salary earned, interest accrued. Payment is only a process and never changes kharcha.
Advance = kharcha on the day it is given, only the part not yet adjusted (as of today); once it is adjusted against a
bill / salary, the bill / salary counts instead (never both).
Govt receipt: income = gross − retention; TDS / GST / other deducted = kharcha on the receipt date (net effect = cheque).
Retention or a deduction refund becomes income on the day it actually comes; an income-tax adjustment / write-off changes
nothing (it was already kharcha / never income). P2 keeps its own logic.
"""
from collections import defaultdict
from datetime import datetime, timezone

from deps import get_payable_party_types
from financial_report_common import complete, scoped
from opening_contracts import opening_signed
from supplier_settlement import money, external_bill_query

CASH_IN = ("collection", "collection_reversal")
ADVANCE_LABEL = "Advance (not yet adjusted)"


def govt_income(doc):
    if doc.get("record_type") in CASH_IN:
        return money(doc.get("net_amount"))
    return money((doc.get("gross_amount") or 0) - (doc.get("retention_deduction") or 0))


def govt_cost(doc):
    return money(sum(doc.get(k) or 0 for k in ("tds_deduction", "gst_deduction", "other_deduction")))


def _f(name):
    return {"$ifNull": [f"${name}", 0]}


GOVT_INCOME_EXPR = {"$cond": [{"$in": [{"$ifNull": ["$record_type", "original"]}, list(CASH_IN)]}, _f("net_amount"),
                              {"$subtract": [_f("gross_amount"), _f("retention_deduction")]}]}
GOVT_COST_EXPR = {"$add": [_f("tds_deduction"), _f("gst_deduction"), _f("other_deduction")]}


def _row(doc, when, amount, source_type, ref, party_id, category, source_id=None):
    return {"source_id": source_id or doc["id"], "source_type": source_type, "date": when, "site_id": doc.get("site_id"), "party_id": party_id,
            "ref": ref or "", "amount": money(amount), "family": "advance", "category": category,
            "checked_status": doc.get("checked_status", "unchecked"), "basis": "Advance not yet adjusted against a bill / salary (as of today)"}


async def advance_rows(user, start=None, end=None, sites=None):
    scope = scoped(user, sites)
    bounds = {**({"$gte": start} if start else {}), **({"$lte": end} if end else {})}
    rows = []
    for a in await complete("staff_advances", {**scope, "advance_date": bounds} if bounds else scope):
        left = money((a.get("amount") or 0) - (a.get("settled_amount") or 0))
        if left > 0:
            rows.append(_row(a, a["advance_date"], left, "staff_advance", a.get("advance_no"), a.get("staff_party_id"), "Staff advance"))
    return rows + await _party_advances(user, scope, bounds)


async def _party_advances(user, scope, bounds):
    """Supplier / contractor: paid more than billed (as of today) = advance; the latest payments are the unadjusted part."""
    cid = user["company_id"]
    payable = await get_payable_party_types(cid)
    in_period = await complete("payments", {**scope, "party_type": {"$in": payable}, "amount": {"$gt": 0},
                                            **({"payment_date": bounds} if bounds else {})}, projection={"_id": 0, "id": 1, "party_id": 1})
    visible = {p["id"] for p in in_period}
    opening_parties = await complete("parties", {"company_id": cid, "party_type": {"$in": payable},
                                                 **({"opening_balance_date": bounds} if bounds else {})}, projection={"_id": 0, "id": 1})
    ids = list({p["party_id"] for p in in_period if p.get("party_id")} | {p["id"] for p in opening_parties})
    if not ids:
        return []
    base = {"company_id": cid, "party_id": {"$in": ids}}
    bills = await complete("bills", {**base, **external_bill_query()}, projection={"_id": 0, "party_id": 1, "grand_total": 1, "total_amount": 1})
    pays = await complete("payments", base, projection={"_id": 0, "id": 1, "party_id": 1, "amount": 1, "payment_date": 1, "created_at": 1,
                                                       "site_id": 1, "source_payment_id": 1, "payment_no": 1, "checked_status": 1})
    parties = {p["id"]: p for p in await complete("parties", {"company_id": cid, "id": {"$in": ids}})}
    billed, paid, net = defaultdict(float), defaultdict(float), defaultdict(float)
    for b in bills:
        billed[b["party_id"]] += b.get("grand_total", b.get("total_amount")) or 0
    for p in pays:
        paid[p["party_id"]] += p.get("amount") or 0
        net[p.get("source_payment_id") if (p.get("amount") or 0) < 0 and p.get("source_payment_id") else p["id"]] += p.get("amount") or 0
    today = datetime.now(timezone.utc).date().isoformat()
    site_ids = (scope.get("site_id") or {}).get("$in")
    rows = []
    for pid in ids:
        party = parties.get(pid) or {}
        opening = opening_signed(party, today)
        left = money(paid[pid] + max(-opening, 0) - billed[pid] - max(opening, 0))
        originals = sorted((p for p in pays if p["party_id"] == pid and (p.get("amount") or 0) > 0),
                           key=lambda p: (p["payment_date"], p.get("created_at") or ""), reverse=True)
        for p in originals:
            if left <= 0:
                break
            take = money(min(left, money(net[p["id"]])))
            if take <= 0:
                continue
            left = money(left - take)
            if p["id"] in visible:
                rows.append(_row(p, p["payment_date"], take, "payment", p.get("payment_no"), pid, f"{party.get('party_type', 'party').replace('_', ' ').title()} advance"))
        when = str(party.get("opening_balance_date") or "")[:10]
        in_bounds = when and (not bounds.get("$gte") or when >= bounds["$gte"]) and (not bounds.get("$lte") or when <= bounds["$lte"])
        if left > 0 and in_bounds and (not site_ids or party.get("assigned_site_id") in site_ids):
            rows.append({**_row({**party, "site_id": party.get("assigned_site_id")}, when, left, "opening", "Opening advance", pid,
                                "Opening advance", source_id=pid)})
    return rows
