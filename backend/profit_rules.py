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

from deps import db, get_payable_party_types
from financial_report_common import complete, scoped
from payment_mirrors import ADVANCE_MODULES, CASH_MIRROR_MODULES
from opening_contracts import opening_signed
from supplier_settlement import money, external_bill_query
from rejected_rule import counted, counting

CASH_IN = ("collection", "collection_reversal")


def staff_paid_rule():
    """Owner 2026-12-07 (Kharcha Pocket 4): staff kharcha is what was paid (salary, advance, Salary TDS deposited), never the
    salary earned. The flag OFF brings back earned salary + unadjusted advance."""
    from feature_flags import flag_enabled
    return flag_enabled("KHARCHA_STAFF_PAID_V27")


ADVANCE_LABEL = "Staff advance (diya − wapsi)" if staff_paid_rule() else "Advance (not yet adjusted)"
ADVANCE_STEPS = {"staff_advance": "Staff advance diya", "staff_advance_refund": "Staff advance wapas aaya (minus)",
                 "staff_advance_refund_reversal": "Staff advance wapsi ulti (plus)"}

# Owner rule 2026-11-23 — ek rupaya sirf ek tab me:
#   supplier (bill wali party) ka kharcha = bill; usko diya payment / advance (bank, cash, wallet) kabhi kharcha nahi;
#   kisi aur individual ko diya payment = Non-supplier payments, wallet se diya ho tab bhi (wallet row dobara nahi ginti);
#   wallet se sirf category wala kharch Other cost hai; staff / lender apne engine (salary / loan) se ginte hain; PC alag tab.
WALLET_SPEND = "wallet_spend"
OWN_ENGINE_TYPES = ["staff", "lender"]
COST_MIRROR_MODULES = [m for m in CASH_MIRROR_MODULES if m != WALLET_SPEND]
WALLET_KHARCH = {"party_id": {"$in": [None, ""]}}


def independent_payment_query(payable):
    """Mongo filter: payments that are kharcha on their own (Non-supplier payments)."""
    return {"party_type": {"$nin": payable}, "source_module": {"$nin": COST_MIRROR_MODULES},
            "cost_basis": {"$ne": "liability_settlement"}, "source_expense_id": {"$in": [None, ""]},
            "$nor": [{"source_module": WALLET_SPEND, "party_type": {"$in": OWN_ENGINE_TYPES}}]}


def is_wallet_kharch(w):
    return not w.get("party_id")


def wallet_move(w, payable):
    """Where a wallet spend to a party went under the new rule: supplier | staff | individual."""
    kind = w.get("party_type") or "other"
    return "supplier" if kind in payable else "staff" if kind in OWN_ENGINE_TYPES else "individual"


def pc_match(company_id, start=None, end=None, site_ids=None):
    """Owner choice 2026-11-23: a PC entry counts the moment it is saved; a rejected one drops out of every total."""
    q = {"company_id": company_id, "checked_status": {"$ne": "rejected"}}
    if site_ids:
        q["site_id"] = {"$in": list(site_ids)}
    if start or end:
        q["pc_date"] = {**({"$gte": start} if start else {}), **({"$lte": end} if end else {})}
    return q


async def pc_by_site(company_id, start=None, end=None, site_ids=None):
    """PC (govt officers) total per site; a reversal is a minus row, so it nets out by itself."""
    rows = await db.pc_entries.aggregate([{"$match": pc_match(company_id, start, end, site_ids)},
        {"$group": {"_id": "$site_id", "total": {"$sum": "$amount"}, "count": {"$sum": 1}}}]).to_list(None)
    return {r["_id"]: {"total": money(r["total"]), "count": r["count"]} for r in rows}


async def supplier_payments_by_site(company_id, payable, start=None, end=None, site_ids=None):
    """Showcase only: everything paid to bill-wali parties (bank, cash, wallet); reversals are minus rows."""
    q = {"company_id": company_id, "party_type": {"$in": payable}}
    if site_ids:
        q["site_id"] = {"$in": list(site_ids)}
    if start or end:
        q["payment_date"] = {**({"$gte": start} if start else {}), **({"$lte": end} if end else {})}
    rows = await db.payments.aggregate(counted([{"$match": q}, {"$group": {"_id": "$site_id", "total": {"$sum": "$amount"}, "count": {"$sum": 1}}}])).to_list(None)
    return {r["_id"]: {"total": money(r["total"]), "count": r["count"]} for r in rows}


def held_time_extension(values):
    """Owner 9 Dec: the Time Extension a department held back (comes back later, like retention); 0 = a penalty (kharcha)."""
    return values.get("time_extension_charge") or 0 if values.get("time_extension_basis") == "held" else 0


def held_rule():
    """Plan 10 Dec switch HELD_TIME_EXTENSION_V1: off = the old rule (every Time Extension a penalty). Saved receipts never change."""
    from feature_flags import flag_state
    return flag_state("HELD_TIME_EXTENSION_V1") == "ENABLED"


def held_part(doc):
    return (doc.get("time_extension_held") or 0) if held_rule() else 0


def govt_income(doc):
    if doc.get("source_opening_balance_id"):   # an opening b/f balance is carried over, never income on its date
        return money(0)
    if doc.get("record_type") in CASH_IN:   # 1K.2: an "Already earned" retention that comes back adds bank money, not income
        return money(0) if doc.get("earned_before") else money(doc.get("net_amount"))
    # A held Time Extension is like retention: not income now (it is income the day it comes back).
    return money((doc.get("gross_amount") or 0) - (doc.get("retention_deduction") or 0) - held_part(doc))


def govt_cost(doc):
    if doc.get("source_opening_balance_id"):
        return money(0)
    # ... and never kharcha (it sits inside other_deduction, so it comes off here).
    return money(sum(doc.get(k) or 0 for k in ("tds_deduction", "gst_deduction", "other_deduction")) - held_part(doc))


def _f(name):
    return {"$ifNull": [f"${name}", 0]}


_HELD = _f("time_extension_held") if held_rule() else 0   # the switch is read once at start (a rollback = env + restart)
GOVT_INCOME_EXPR = {"$cond": [{"$in": [{"$ifNull": ["$record_type", "original"]}, list(CASH_IN)]},
                              {"$cond": [{"$eq": ["$earned_before", True]}, 0, _f("net_amount")]},
                              {"$subtract": [{"$subtract": [_f("gross_amount"), _f("retention_deduction")]}, _HELD]}]}
GOVT_COST_EXPR = {"$subtract": [{"$add": [_f("tds_deduction"), _f("gst_deduction"), _f("other_deduction")]}, _HELD]}


def _row(doc, when, amount, source_type, ref, party_id, category, source_id=None):
    return {"source_id": source_id or doc["id"], "source_type": source_type, "date": when, "site_id": doc.get("site_id"), "party_id": party_id,
            "ref": ref or "", "amount": money(amount), "family": "advance", "category": category,
            "checked_status": doc.get("checked_status", "unchecked"), "basis": "Advance not yet adjusted against a bill / salary (as of today)"}


async def advance_rows(user, start=None, end=None, sites=None):
    """Kharcha advances (staff only; a supplier advance is never kharcha). Pocket 4: the advance money itself on its day — given plus,
    refund minus, a refund undone plus — read from its payment mirror (an opening advance has none: given before go-live, not today's
    kharcha). Old rule: only the part not yet adjusted."""
    scope = scoped(user, sites)
    bounds = {**({"$gte": start} if start else {}), **({"$lte": end} if end else {})}
    rows = []
    if staff_paid_rule():
        moves = await complete("payments", counting({**scope, "source_module": {"$in": sorted(ADVANCE_MODULES)}, **({"payment_date": bounds} if bounds else {})}))
        for p in moves:
            rows.append({**_row(p, p["payment_date"], p.get("amount") or 0, "staff_advance", p.get("payment_no"), p.get("party_id"),
                                ADVANCE_STEPS.get(p.get("source_module"), "Staff advance"), source_id=p.get("source_staff_advance_id") or p["id"]),
                         "basis": "Staff advance: diya usi din kharcha, wapas aaya usi din minus (salary se kata hissa salary payment me pehle se kam hai)"})
        return rows
    for a in await complete("staff_advances", counting({**scope, "advance_date": bounds} if bounds else scope)):
        left = money((a.get("amount") or 0) - (a.get("settled_amount") or 0))
        if left > 0:
            rows.append(_row(a, a["advance_date"], left, "staff_advance", a.get("advance_no"), a.get("staff_party_id"), "Staff advance"))
    return rows


async def supplier_advance_rows(user, start=None, end=None, sites=None):
    """Showcase only (Advance to Supplier): paid more than billed as of today, for the payments of the period."""
    scope = scoped(user, sites)
    bounds = {**({"$gte": start} if start else {}), **({"$lte": end} if end else {})}
    return [{**r, "family": "supplier_advance", "basis": "Supplier ko bill se zyada diya paisa (aaj tak) — kharcha nahi, sirf jaankari"}
            for r in await _party_advances(user, scope, bounds)]


async def _party_advances(user, scope, bounds):
    """Supplier / contractor: paid more than billed (as of today) = advance; the latest payments are the unadjusted part."""
    cid = user["company_id"]
    payable = await get_payable_party_types(cid)
    in_period = await complete("payments", counting({**scope, "party_type": {"$in": payable}, "amount": {"$gt": 0},
                                            **({"payment_date": bounds} if bounds else {})}), projection={"_id": 0, "id": 1, "party_id": 1})
    visible = {p["id"] for p in in_period}
    opening_parties = await complete("parties", {"company_id": cid, "party_type": {"$in": payable},
                                                 **({"opening_balance_date": bounds} if bounds else {})}, projection={"_id": 0, "id": 1})
    ids = list({p["party_id"] for p in in_period if p.get("party_id")} | {p["id"] for p in opening_parties})
    if not ids:
        return []
    base = {"company_id": cid, "party_id": {"$in": ids}}
    bills = await complete("bills", {**base, **external_bill_query()}, projection={"_id": 0, "party_id": 1, "grand_total": 1, "total_amount": 1})
    pays = await complete("payments", counting(base), projection={"_id": 0, "id": 1, "party_id": 1, "amount": 1, "payment_date": 1, "created_at": 1,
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
