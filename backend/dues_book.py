"""Dues & Advance Book: where every individual stands, type -> individual -> site.

DUES = we have to pay. ADVANCE = they hold our money. SETTLED = square (to the rupee).
Every figure is the party's own ledger (universal_book.positions, the engine of the Ledgers screen and of the
Universal Book's "Dues and advances" chapter). Nothing is calculated here except sums; no bill or payment is listed.
"""
from fastapi import HTTPException

from control_sources import today_ist
from deps import db
from ledger_periods import validate_period
from supplier_settlement import money
from transaction_queries import site_scope
from universal_book import positions

BEGINNING = "1900-01-01"
WORD = {"DUE": "DUES", "ADVANCE": "ADVANCE", "SETTLED": "SETTLED"}
ORDER = {"DUES": 0, "ADVANCE": 1, "SETTLED": 2}
SHOW = {"all": None, "dues": "DUES", "advance": "ADVANCE"}
BASIS = {"billed": ["Bills", "Supplier ka bina-bill challan (peela)", "Opening baaki (dues)", "Staff ki salary jo bani", "Lender ka mool (loan liya)", "Lender ka byaaj"],
         "paid": ["Bank / cash / wallet se diya paisa", "Individual TDS ki entry", "Advance", "Salary se recovery", "Opening advance"]}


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
            **figures(entry["subtotal"], whole), "sites": sites}


async def type_labels(cid):
    rows = await db.party_types.find({"company_id": cid}, {"_id": 0, "code": 1, "label": 1}).sort("sort_order", 1).to_list(500)
    return {t["code"]: t.get("label") or t["code"] for t in rows}


def label_of(labels, code):
    return labels.get(code) or str(code or "other").replace("_", " ").title()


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


async def book(user, date_from=None, date_to=None, site_ids=None, party_types=None, party_ids=None, show="all", hide_settled=False, sort="amount"):
    end, whole = date_to or today_ist(), not date_from
    start = date_from or BEGINNING
    check(date_from, date_to, show, sort)
    chosen = ids(site_ids)
    allowed = site_scope(user, ",".join(chosen) if chosen else None).get("site_id", {}).get("$in")   # a site-limited person: only his sites, always
    data = await positions.collect(user, start, end, ",".join(allowed) if allowed else None, ids(party_types) or None, ids(party_ids) or None, False)
    lines = [party_line(e, whole) for e in data["parties"] if not e.get("ledger_error")]   # a ledger that could not be read is named in "unread", never shown as settled
    lines = [r for r in lines if (not SHOW[show] or r["status"] == SHOW[show]) and not (hide_settled and r["status"] == "SETTLED")]
    key = (lambda r: r["name"].lower()) if sort == "name" else (lambda r: (ORDER[r["status"]], -r["baaki"], r["name"].lower()))
    labels = await type_labels(user["company_id"])
    types = []
    for code in dict.fromkeys([*labels, *(r["type"] for r in lines)]):
        mine = sorted((r for r in lines if r["type"] == code), key=key)
        if mine:
            types.append({"type": code, "label": label_of(labels, code), "total": jod(mine), "parties": mine})
    return {"as_of": end, "period": {"from": None if whole else start, "to": end, "whole": whole},
            "first_line": "Chuni hui sites" if chosen else "Aapki sites" if allowed else "All sites",
            "filters": {"site_ids": chosen, "party_types": ids(party_types), "party_ids": ids(party_ids), "show": show, "hide_settled": hide_settled, "sort": sort},
            "summary": jod(lines), "types": types, "basis": BASIS,
            "notes": [w["reason"] for w in data["warnings"]][:20], "unread": data["incomplete"]}
