"""Party positions for the book: billed, paid, due or advance, by site.

Same engine and same maths as current_status_comparisons.comparison (the tests hold the two equal party by party),
so a party's balance here is its ledger closing. On top, it keeps what a party page needs and the screens do not
show: month-wise billed / paid and the last bill / payment dates. No ledger row is ever listed.
"""
import asyncio
import logging
from collections import defaultdict
from contextvars import ContextVar
from datetime import date, timedelta

from fastapi import HTTPException

from current_status_comparisons import BASIS, OWN_ENGINE, add_rows, classify, combine, empty, new_cell, position
from deps import db
from supplier_settlement import money


def new_info():
    return {"months": defaultdict(lambda: [0.0, 0.0]), "last_bill": "", "last_paid": "", "bills": 0, "payments": 0, "largest_bill": 0.0}


def note_rows(info, rows, start, end):
    for row in rows:
        signed = money(row["debit"] - row["credit"])
        if not signed or row["date"] > end:
            continue
        side, bucket = classify(row["type"], signed)
        amount = signed if side == "bill" else -signed
        if side == "bill" and amount > 0:
            info["last_bill"] = max(info["last_bill"], row["date"])
        if side == "paid" and bucket == "cash" and amount > 0:
            info["last_paid"] = max(info["last_paid"], row["date"])
        if row["date"] < start:
            continue
        info["months"][row["date"][:7]][0 if side == "bill" else 1] += amount
        if side == "bill" and bucket == "bills":
            info["bills"] += 1
            info["largest_bill"] = max(info["largest_bill"], amount)
        if side == "paid" and bucket == "cash" and amount > 0:
            info["payments"] += 1


SHARED = ContextVar("positions_shared", default=None)
FAST = {"compared": 0, "mismatch": 0}
log = logging.getLogger(__name__)


async def collect(user, start, end, site_ids=None, party_types=None, party_ids=None, keep_empty=False):
    """Speed pocket 6b: inside one screen request (Home showcase) the same positions asked twice are read once."""
    memo = SHARED.get()
    if memo is None:
        return await fresh_collect(user, start, end, site_ids, party_types, party_ids, keep_empty)
    key = (user.get("id"), start, end, site_ids or None, tuple(party_types or ()), tuple(party_ids or ()), keep_empty)
    if key not in memo:
        memo[key] = asyncio.ensure_future(fresh_collect(user, start, end, site_ids, party_types, party_ids, keep_empty))
    return await memo[key]


async def fresh_collect(user, start, end, site_ids=None, party_types=None, party_ids=None, keep_empty=False):
    from routers.transactions import get_party_ledger
    from supplier_report_sources import supplier_sources
    from trade_ledger import trade_rows

    requested = site_ids or None
    query = {"company_id": user["company_id"]}
    if party_types:
        query["party_type"] = {"$in": list(party_types)}
    if party_ids:
        query["id"] = {"$in": list(party_ids)}
    parties = await db.parties.find(query, {"_id": 0}).sort("name", 1).to_list(None)
    sites = {s["id"]: s for s in await db.sites.find({"company_id": user["company_id"]}, {"_id": 0, "id": 1, "name": 1, "status": 1}).to_list(None)}
    cells, info, warnings, failed = defaultdict(new_cell), defaultdict(new_info), [], {}

    trade = [p for p in parties if p.get("party_type") not in OWN_ENGINE]
    if trade:
        src = await supplier_sources(user, None, end, requested, party_ids=[p["id"] for p in trade],
                                     party_types=sorted({p["party_type"] for p in trade if p.get("party_type")}), with_challans=True)
        owner = {b["id"]: b["party_id"] for b in src["bills"]}
        split = {key: defaultdict(list) for key in ("bills", "payments", "releases", "remittances")}
        for key in ("bills", "payments"):
            for item in src[key]:
                split[key][item["party_id"]].append(item)
        for key in ("releases", "remittances"):
            for item in src[key]:
                split[key][owner[item["bill_id"]]].append(item)
        for party in trade:
            pid = party["id"]
            rows, carry, warns = trade_rows(party, {**src, **{key: split[key][pid] for key in split}})
            add_rows(cells, pid, rows, start, end)
            note_rows(info[pid], rows, start, end)
            if carry:
                cells[(pid, party.get("assigned_site_id"))]["before"] += carry
            warnings += warns

    gate, previous = asyncio.Semaphore(8), (date.fromisoformat(start) - timedelta(days=1)).isoformat()
    from feature_flags import flag_mode
    mode, beginning = flag_mode("POSITIONS_FAST_V1", user["company_id"]), start <= "1900-01-01"

    def whole(party, ledger):
        if not ledger.get("entries_complete", True):
            raise HTTPException(409, f"{party['name']} has more than 10000 ledger rows; narrow the site filter")
        return ledger

    async def fetch(party, first, last):
        return whole(party, await get_party_ledger(party["id"], first, last, requested, False, user, 1, 10000))

    # Staff: every staff party's sources in one read per source; each statement is the Ledgers screen's own (staff_statement).
    staff = [p for p in parties if p.get("party_type") == "staff"]
    staff_src = {}
    if staff:
        from staff_ledger import sources_until, staff_sources_many, staff_statement
        try:
            staff_src = await staff_sources_many(user, [p["id"] for p in staff], end, requested)
        except HTTPException as error:
            if error.status_code == 403:
                raise
            staff_src = {p["id"]: error for p in staff}

    async def staff_pair(party):
        src = staff_src[party["id"]]
        if isinstance(src, HTTPException):
            raise src
        return (whole(party, staff_statement(user, party, start, end, requested, src, limit=10000)),
                whole(party, staff_statement(user, party, None, previous, requested, sources_until(src, previous), limit=10000)))

    async def from_beginning(party):
        """Speed pocket 7a (POSITIONS_FAST_V1): from the very beginning there is nothing before the period, so the 'before' statement is
        not read again; its opening is the period's own opening (SHADOW reads both and compares)."""
        period = await fetch(party, start, end)
        if mode == "new":
            return period, {"entries": [], "summary": {"opening_balance": period["summary"]["opening_balance"]}}
        prior = await fetch(party, None, previous)
        if prior["entries"] or money(prior["summary"]["opening_balance"]) != money(period["summary"]["opening_balance"]):
            FAST["mismatch"] += 1
            log.warning("POSITIONS_FAST|shadow mismatch party=%s", party["id"])
        FAST["compared"] += 1
        return period, prior

    async def one(party):
        async with gate:
            try:
                period, prior = (await staff_pair(party) if party.get("party_type") == "staff"
                                 else await from_beginning(party) if beginning and mode != "old"
                                 else await asyncio.gather(fetch(party, start, end), fetch(party, None, previous)))
            except HTTPException as error:
                if error.status_code == 403:
                    raise
                failed[party["id"]] = str(error.detail)
                return
            pid = party["id"]
            add_rows(cells, pid, period["entries"], start, end)
            add_rows(cells, pid, prior["entries"], start, previous, before_only=True)
            note_rows(info[pid], [*prior["entries"], *period["entries"]], start, end)
            carry = money(prior["summary"]["opening_balance"])
            if carry:
                cells[(pid, party.get("assigned_site_id"))]["before"] += carry
            carried = money(carry + sum(r["debit"] - r["credit"] for r in prior["entries"]))
            if abs(carried - money(period["summary"]["opening_balance"])) >= 1:
                warnings.append({"source_id": pid, "reason": f"{party['name']}: carried balance {carried} differs from ledger opening {period['summary']['opening_balance']}"})
            warnings.extend(period.get("missing_history", []))

    await asyncio.gather(*(one(p) for p in parties if p.get("party_type") in OWN_ENGINE))

    by_party = defaultdict(list)
    for (pid, sid), cell in cells.items():
        if pid not in failed and not empty(cell):
            by_party[pid].append({"site_id": sid, "site_name": (sites.get(sid) or {}).get("name", "Unassigned"), **position(cell)})
    out = []
    for party in parties:
        pid, rows = party["id"], sorted(by_party.get(party["id"], []), key=lambda r: r["site_name"])
        if pid in failed:
            out.append({"party": party, "rows": [], "subtotal": combine([]), "ledger_error": failed[pid], **summary_of(info[pid])})
        elif rows or (keep_empty and not requested):
            out.append({"party": party, "rows": rows, "subtotal": combine(rows), "ledger_error": None, **summary_of(info[pid])})
    unique = list({(w["source_id"], w["reason"]): w for w in warnings}.values())
    return {"period": {"from": start, "to": end}, "parties": out, "grand_total": combine([p["subtotal"] for p in out]),
            "basis": BASIS, "warnings": unique, "incomplete": [{"party_name": p["name"], "reason": failed[p["id"]]} for p in parties if p["id"] in failed]}


def summary_of(info):
    return {"months": [{"month": m, "bill": money(v[0]), "paid": money(v[1])} for m, v in sorted(info["months"].items())],
            "last_bill": info["last_bill"], "last_paid": info["last_paid"], "bills": info["bills"], "payments": info["payments"],
            "largest_bill": money(info["largest_bill"])}


def idle_days(entry, end):
    """Days since the party was last paid (None = never paid)."""
    return (date.fromisoformat(end) - date.fromisoformat(entry["last_paid"])).days if entry["last_paid"] else None


def narrowed(data, state, end):
    """Position / due-above / not-paid-since filters of the builder, applied to the finished positions."""
    def keep(entry):
        balance, remark = entry["subtotal"]["balance"], entry["subtotal"]["balance_remarks"]
        if state.positions and remark not in state.positions:
            return False
        if state.due_above and not (remark == "DUE" and -balance >= state.due_above):
            return False
        if state.unpaid_days:
            days = idle_days(entry, end)
            return remark == "DUE" and (days is None or days >= state.unpaid_days)
        return True
    parties = [p for p in data["parties"] if keep(p)]
    return {**data, "parties": parties, "grand_total": combine([p["subtotal"] for p in parties])}
