"""Dues & Advance Book: where every individual stands, type -> individual -> site.

DUES = we have to pay. ADVANCE = they hold our money. SETTLED = square (to the rupee).
Every figure is the party's own ledger (universal_book.positions, the engine of the Ledgers screen and of the
Universal Book's "Dues and advances" chapter). Nothing is calculated here except sums; no bill or payment is listed.
"""
import json
import logging
from collections import defaultdict

from fastapi import HTTPException

from control_sources import today_ist
from deps import db
from ledger_periods import validate_period
from supplier_settlement import money
from transaction_queries import site_scope
from universal_book import positions

log = logging.getLogger(__name__)
BEGINNING = "1900-01-01"
WORD = {"DUE": "DUES", "ADVANCE": "ADVANCE", "SETTLED": "SETTLED"}
ORDER = {"DUES": 0, "ADVANCE": 1, "SETTLED": 2}
SHOW = {"all": None, "dues": "DUES", "advance": "ADVANCE"}
BASIS = {"billed": ["Bills", "Supplier ka bina-bill challan (peela)", "Opening baaki (dues)", "Staff ki salary jo bani", "Lender ka mool (loan liya)", "Lender ka byaaj"],
         "paid": ["Bank / cash / wallet se diya paisa", "Individual TDS ki entry", "Advance", "Salary se recovery", "Opening advance"],
         "info": ["Jama (wapas lena hai): Payment hua ka woh hissa jo unke paas jama pada hai (security, EMD, kiraye ka jama) aur tareekh tak wapas nahi aaya",
                  "Lender ka baaki alag: mool baaki + byaaj baaki + doosra (opening / doosri payment)",
                  "Yeh dono sirf jaankari hain; Baaki, Dues aur Advance inse nahi badalte"]}


def ids(value):
    return [v.strip() for v in (value or "").split(",") if v.strip()]


def figures(pos, whole):
    """One ledger position in the book's five columns. balance: minus = DUES, plus = ADVANCE.
    From the beginning nothing lies "before": an undated opening is then part of Bill bana (a due) or Payment hua (an advance)."""
    before, billed, paid = pos["before_balance"], pos["bill_total"], pos["pay_total"]
    if whole:
        billed, paid, before = money(billed + max(-before, 0)), money(paid + max(before, 0)), 0.0
    return {"before": before, "billed": billed, "paid": paid, "balance": pos["balance"], "baaki": abs(pos["balance"]), "status": WORD[pos["balance_remarks"]],
            "challan": money((pos.get("bill_parts") or {}).get("challans", 0))}     # Kharcha Pocket 2: part of Bill bana, shown yellow


def jod(lines):
    """The sum of individuals: dues and advance stay two figures, they are never netted against each other."""
    of = lambda word: [r for r in lines if r["status"] == word]  # noqa: E731
    add = lambda rows, key: money(sum(r[key] for r in rows))  # noqa: E731
    return {"count": len(lines), "before": add(lines, "before"), "billed": add(lines, "billed"), "paid": add(lines, "paid"), "challan": money(sum(r.get("challan", 0) for r in lines)),
            "dues": add(of("DUES"), "baaki"), "advance": add(of("ADVANCE"), "baaki"),
            "dues_count": len(of("DUES")), "advance_count": len(of("ADVANCE")), "settled_count": len(of("SETTLED"))}


def party_line(entry, whole):
    party = entry["party"]
    sites = [{"site_id": r["site_id"], "site_name": r["site_name"] if r["site_id"] else "Site tay nahi", **figures(r, whole)} for r in entry["rows"]]
    return {"id": party["id"], "name": party["name"], "type": party.get("party_type") or "other", "phone": party.get("phone") or "",
            **figures(entry["subtotal"], whole), "sites": sites,
            "last_at": max(entry.get("last_bill") or "", entry.get("last_paid") or "")}   # Recent First on screen only


async def type_labels(cid):
    rows = await db.party_types.find({"company_id": cid}, {"_id": 0, "code": 1, "label": 1}).sort("sort_order", 1).to_list(500)
    return {t["code"]: t.get("label") or t["code"] for t in rows}


def label_of(labels, code):
    return labels.get(code) or str(code or "other").replace("_", " ").title()


async def side_lines(user, lines, end, allowed):
    """Phase 2.7c, sirf jaankari (the balance stays the ledger's): each line's Jama still to come back on `end`, and a lender's
    baaki split into mool, byaaj and doosra — the Total Party Dues split, from the lender's own statement."""
    import party_dues_card
    from jama_book import jama_rows
    held = defaultdict(float)
    for r in await jama_rows(user["company_id"], allowed or await db.sites.distinct("id", {"company_id": user["company_id"]}), end):
        held[(r["party_id"], r["site_id"])] += r["amount"]
    lenders = [p["id"] for p in lines if p["type"] == "lender"]
    effects = await party_dues_card.lender_effects(user, lenders, end, ",".join(allowed) if allowed else None) if lenders else {}
    split = lambda line, principal, interest: party_dues_card.loan_split({"status": line["balance"]}, principal, interest)  # noqa: E731
    for p in lines:
        for s in p["sites"]:
            s["jama"] = money(held[(p["id"], s["site_id"])])
        p["jama"] = money(sum(s["jama"] for s in p["sites"]))
        sums = effects.get(p["id"])
        if sums is not None:
            for s in p["sites"]:
                s.update(split(s, *sums.get(s["site_id"], (0.0, 0.0))))
            p.update(split(p, sum(v[0] for v in sums.values()), sum(v[1] for v in sums.values())))


def side_total(lines):
    """Jama of everyone shown; a lender split only of the lenders we owe (their split adds up to their dues)."""
    out = {"jama": money(sum(r.get("jama", 0) for r in lines))}
    if any("principal_due" in r for r in lines):
        owed = [r for r in lines if r["status"] == "DUES" and "principal_due" in r]
        out.update({key: money(sum(r[key] for r in owed)) for key in ("principal_due", "interest_due", "other_due")})
    return out


def total_of(lines):
    return {**jod(lines), **side_total(lines)}


async def options(user):
    """The filter lists: types, individuals and the sites this person may see."""
    cid = user["company_id"]
    allowed = site_scope(user).get("site_id", {}).get("$in")
    labels = await type_labels(cid)
    parties = await db.parties.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1, "party_type": 1}).sort("name", 1).to_list(None)
    sites = await db.sites.find({"company_id": cid, **({"id": {"$in": allowed}} if allowed else {})}, {"_id": 0, "id": 1, "name": 1, "status": 1}).sort("name", 1).to_list(None)
    used = {}
    for p in parties:
        used[p.get("party_type") or "other"] = used.get(p.get("party_type") or "other", 0) + 1
    return {"party_types": [{"id": code, "name": label_of(labels, code), "count": used[code]} for code in dict.fromkeys([*labels, *used]) if used.get(code)],
            "parties": [{"id": p["id"], "name": p["name"], "type": p.get("party_type") or "other"} for p in parties],
            "sites": [{"id": s["id"], "name": s["name"], "inactive": s.get("status") == "inactive"} for s in sites], "site_limited": bool(allowed)}


def check(date_from=None, date_to=None, show="all", sort="amount", **_):
    """Refuses a filter the book cannot read, before any figure is touched."""
    validate_period(date_from or BEGINNING, date_to or today_ist())
    if show not in SHOW or sort not in ("amount", "name"):
        raise HTTPException(400, "Unknown filter value")


SHADOW = {"compared": 0, "mismatch": 0}


async def book(user, date_from=None, date_to=None, site_ids=None, party_types=None, party_ids=None, show="all", hide_settled=False, sort="amount"):
    """Speed pocket 6a (switch DUES_BOOK_CACHE_V1): the same answer kept for 3 minutes per person and filters. The key carries the company's
    save revision, so any save anywhere makes a fresh one; SHADOW = answer fresh and compare with the kept copy."""
    from cache import cache_key, report_cache
    from feature_flags import flag_mode
    args = dict(date_from=date_from, date_to=date_to, site_ids=site_ids, party_types=party_types, party_ids=party_ids, show=show, hide_settled=hide_settled, sort=sort)
    mode = flag_mode("DUES_BOOK_CACHE_V1", user["company_id"])
    if mode == "old":
        return await fresh_book(user, **args)
    scope = [sorted(user.get("assigned_site_ids") or []), bool(user.get("is_owner")), bool(user.get("is_admin")), sorted(user.get("permission_keys") or [])]
    key = cache_key("dues-book:v1", user["company_id"], actor=user.get("id"), scope=scope, today=today_ist(), **args)   # a changed right = a new copy
    if mode == "new":
        return await report_cache.get_or_compute(key, user["company_id"], lambda: fresh_book(user, **args), ttl=180)
    kept, value = await report_cache.get(key), await fresh_book(user, **args)
    if kept is None:
        await report_cache.set(key, value, ttl=180)
    else:
        SHADOW["compared"] += 1
        if json.dumps(kept, sort_keys=True, default=str) != json.dumps(value, sort_keys=True, default=str):
            SHADOW["mismatch"] += 1
            log.warning("DUES_BOOK_CACHE|shadow mismatch company=%s (%s of %s)", user["company_id"], SHADOW["mismatch"], SHADOW["compared"])
    return value


async def fresh_book(user, date_from=None, date_to=None, site_ids=None, party_types=None, party_ids=None, show="all", hide_settled=False, sort="amount"):
    end, whole = date_to or today_ist(), not date_from
    start = date_from or BEGINNING
    check(date_from, date_to, show, sort)
    chosen = ids(site_ids)
    allowed = site_scope(user, ",".join(chosen) if chosen else None).get("site_id", {}).get("$in")   # a site-limited person: only his sites, always
    data = await positions.collect(user, start, end, ",".join(allowed) if allowed else None, ids(party_types) or None, ids(party_ids) or None, False)
    lines = [party_line(e, whole) for e in data["parties"] if not e.get("ledger_error")]   # a ledger that could not be read is named in "unread", never shown as settled
    lines = [r for r in lines if (not SHOW[show] or r["status"] == SHOW[show]) and not (hide_settled and r["status"] == "SETTLED")]
    await side_lines(user, lines, end, allowed)
    key = (lambda r: r["name"].lower()) if sort == "name" else (lambda r: (ORDER[r["status"]], -r["baaki"], r["name"].lower()))
    labels = await type_labels(user["company_id"])
    types = []
    for code in dict.fromkeys([*labels, *(r["type"] for r in lines)]):
        mine = sorted((r for r in lines if r["type"] == code), key=key)
        if mine:
            types.append({"type": code, "label": label_of(labels, code), "total": total_of(mine), "parties": mine})
    return {"as_of": end, "period": {"from": None if whole else start, "to": end, "whole": whole},
            "first_line": "Chuni hui sites" if chosen else "Aapki sites" if allowed else "All sites",
            "filters": {"site_ids": chosen, "party_types": ids(party_types), "party_ids": ids(party_ids), "show": show, "hide_settled": hide_settled, "sort": sort},
            "summary": total_of(lines), "types": types, "basis": BASIS,
            "notes": [w["reason"] for w in data["warnings"]][:20], "unread": data["incomplete"]}
