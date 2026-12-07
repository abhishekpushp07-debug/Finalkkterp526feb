"""Current Status comparisons (#33-#36). Custom formula kept: Status = Paid - Bill.

Bill/Paid are built from each party's own ledger rows (same engine as the Ledgers screen),
so a party's Balance till end date always equals its ledger closing (with the sign flipped).
"""
import asyncio
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

from fastapi import HTTPException

from deps import db
from ledger_periods import validate_period
from supplier_settlement import money
from transaction_queries import site_scope

OWN_ENGINE = {"staff", "lender"}  # every other party is a dated bills-and-payments (trade) statement
BILL_SIDE = {"bill": "bills", "challan_unbilled": "challans", "opening_supplier": "opening", "opening_salary_arrears": "opening",
             "salary_due": "salary", "loan_drawdown": "loan", "loan_drawdown_reversal": "loan",
             "opening_loan_principal": "loan", "loan_received": "loan",
             "interest_accrual": "interest", "opening_loan_interest_due": "interest"}
PAID_SIDE = {"payment": "cash", "payment_reversal": "cash", "salary_payment": "cash", "salary_payment_reversal": "cash",
             "salary": "cash", "loan_payment": "cash", "loan_payment_reversal": "cash", "loan_interest_refund": "cash",
             "withholding": "tds", "payment_tds": "tds", "payment_tds_reversal": "tds", "salary_tds": "tds", "salary_tds_reversal": "tds", "advance": "advance", "opening_staff_advance": "advance",
             "advance_refund": "advance", "advance_refund_reversal": "advance",
             "advance_recovery": "advance", "advance_recovery_reversal": "advance",
             "salary_recovery": "recovery", "salary_recovery_reversal": "recovery",
             "opening_loan_interest_prepaid": "opening_advance", "opening_loan_interest_credit": "opening_advance"}
BASIS = ("Status = Paid - Bill (same custom formula). Bill = bills + supplier's un-billed challan (yellow) + opening due + salary earned + loan received + interest. "
         "Paid = cash/bank paid + Individual TDS you entered + advance + salary recovery + opening advance. Every amount is the party's own "
         "ledger row. Period Status covers only the selected dates; Balance till end date also carries everything before the start date "
         "and equals the party ledger closing. Positive = ADVANCE, negative = DUE (rounded to the rupee).")


def period_of(date_from=None, date_to=None):
    now = datetime.now(timezone.utc)
    start = date_from or f"{now.year if now.month >= 4 else now.year - 1}-04-01"
    end = date_to or now.date().isoformat()
    validate_period(start, end)
    return start, end


def remark(value):
    rupees = round(value or 0)
    return "ADVANCE" if rupees > 0 else "DUE" if rupees < 0 else "SETTLED"


def classify(kind, signed):
    if kind in BILL_SIDE:
        return "bill", BILL_SIDE[kind]
    if kind in PAID_SIDE:
        return "paid", PAID_SIDE[kind]
    if kind.startswith("opening"):
        return ("bill", "opening") if signed > 0 else ("paid", "opening_advance")
    return ("bill", "other") if signed > 0 else ("paid", "other")


def new_cell():
    return {"bill": defaultdict(float), "paid": defaultdict(float), "before": 0.0}


def add_rows(cells, pid, rows, start, end, before_only=False):
    for row in rows:
        signed = money(row["debit"] - row["credit"])
        if not signed or row["date"] > end:
            continue
        cell = cells[(pid, row.get("site_id"))]
        if before_only or row["date"] < start:
            cell["before"] += signed
            continue
        side, bucket = classify(row["type"], signed)
        cell[side][bucket] += signed if side == "bill" else -signed


def position(cell):
    bill = {k: money(v) for k, v in cell["bill"].items() if money(v)}
    paid = {k: money(v) for k, v in cell["paid"].items() if money(v)}
    bill_total, pay_total = money(sum(bill.values())), money(sum(paid.values()))
    status, before = money(pay_total - bill_total), money(-cell["before"])
    balance = money(before + status)
    return {"bill_total": bill_total, "pay_total": pay_total, "status": status, "remarks": remark(status),
            "bill_parts": bill, "pay_parts": paid, "before_balance": before, "balance": balance,
            "balance_remarks": remark(balance)}


def combine(positions):
    cell = new_cell()
    for pos in positions:
        for key, value in pos["bill_parts"].items():
            cell["bill"][key] += value
        for key, value in pos["pay_parts"].items():
            cell["paid"][key] += value
        cell["before"] -= pos["before_balance"]
    return position(cell)


def empty(cell):
    return not money(cell["before"]) and not any(money(v) for v in [*cell["bill"].values(), *cell["paid"].values()])


async def trade_cells(user, parties, cells, start, end, site_ids, warnings):
    from supplier_report_sources import supplier_sources
    from trade_ledger import trade_rows
    if not parties:
        return
    src = await supplier_sources(user, None, end, site_ids, party_ids=[p["id"] for p in parties],
                                 party_types=sorted({p["party_type"] for p in parties}), with_challans=True)
    owner = {b["id"]: b["party_id"] for b in src["bills"]}
    split = {key: defaultdict(list) for key in ("bills", "payments", "releases", "remittances")}
    for key in ("bills", "payments"):
        for item in src[key]:
            split[key][item["party_id"]].append(item)
    for key in ("releases", "remittances"):
        for item in src[key]:
            split[key][owner[item["bill_id"]]].append(item)
    for party in parties:
        pid = party["id"]
        rows, carry, warns = trade_rows(party, {**src, **{key: split[key][pid] for key in split}})
        add_rows(cells, pid, rows, start, end)
        if carry:
            cells[(pid, party.get("assigned_site_id"))]["before"] += carry
        warnings += warns


async def staff_sources_of(user, parties, end, site_ids):
    """Every staff party's ledger sources in one read per source (the Universal Report's way): {party id: sources or its refusal}."""
    from staff_ledger import staff_sources_many
    staff = [p["id"] for p in parties if p.get("party_type") == "staff"]
    if not staff:
        return {}
    try:
        return await staff_sources_many(user, staff, end, site_ids)
    except HTTPException as error:
        if error.status_code == 403:
            raise
        return dict.fromkeys(staff, error)


async def ledger_cells(user, party, cells, start, end, site_ids, warnings, staff_src=None):
    from routers.transactions import get_party_ledger
    from staff_ledger import sources_until, staff_statement

    def whole(ledger):
        if not ledger.get("entries_complete", True):
            raise HTTPException(409, f"{party['name']} has more than 10000 ledger rows; narrow the site filter")
        return ledger

    async def fetch(first, last):
        return whole(await get_party_ledger(party["id"], first, last, site_ids, False, user, 1, 10000))

    pid, previous = party["id"], (date.fromisoformat(start) - timedelta(days=1)).isoformat()
    if staff_src is None:
        period, prior = await asyncio.gather(fetch(start, end), fetch(None, previous))
    elif isinstance(staff_src, HTTPException):
        raise staff_src
    else:   # staff: the Ledgers screen's own statement (staff_statement), from sources already read for every staff party
        period = whole(staff_statement(user, party, start, end, site_ids, staff_src, limit=10000))
        prior = whole(staff_statement(user, party, None, previous, site_ids, sources_until(staff_src, previous), limit=10000))
    add_rows(cells, pid, period["entries"], start, end)
    add_rows(cells, pid, prior["entries"], start, previous, before_only=True)
    carry = money(prior["summary"]["opening_balance"])
    if carry:
        cells[(pid, party.get("assigned_site_id"))]["before"] += carry
    carried = money(carry + sum(r["debit"] - r["credit"] for r in prior["entries"]))
    if abs(carried - money(period["summary"]["opening_balance"])) >= 1:
        warnings.append({"source_id": pid, "reason": f"{party['name']}: carried balance {carried} differs from ledger opening {period['summary']['opening_balance']}"})
    warnings += period.get("missing_history", [])


async def comparison(user, date_from=None, date_to=None, site_ids=None, include=None, exclude=None, keep_empty=False):
    start, end = period_of(date_from, date_to)
    requested = None if not site_ids or site_ids.strip().lower() == "all" else site_ids
    scope_ids = site_scope(user, requested).get("site_id", {}).get("$in", [])
    query = {"company_id": user["company_id"]}
    if include is not None:
        query["party_type"] = {"$in": list(include)}
    elif exclude:
        query["party_type"] = {"$nin": list(exclude)}
    parties = await db.parties.find(query, {"_id": 0}).sort("name", 1).to_list(None)
    sites = {s["id"]: s for s in await db.sites.find({"company_id": user["company_id"]},
                                                      {"_id": 0, "id": 1, "name": 1, "status": 1}).to_list(None)}
    cells, warnings, gate, failed = defaultdict(new_cell), [], asyncio.Semaphore(8), {}
    staff_src = await staff_sources_of(user, parties, end, requested)

    async def one(party):
        async with gate:
            try:
                await ledger_cells(user, party, cells, start, end, requested, warnings, staff_src.get(party["id"]))
            except HTTPException as error:
                if error.status_code == 403:
                    raise
                failed[party["id"]] = str(error.detail)

    await trade_cells(user, [p for p in parties if p.get("party_type") not in OWN_ENGINE], cells, start, end, requested, warnings)
    await asyncio.gather(*(one(p) for p in parties if p.get("party_type") in OWN_ENGINE))
    by_party = defaultdict(list)
    for (pid, sid), cell in cells.items():
        if pid not in failed and not empty(cell):
            by_party[pid].append({"site_id": sid, "site_name": (sites.get(sid) or {}).get("name", "Unassigned"), **position(cell)})
    out = []
    for party in parties:
        rows = sorted(by_party.get(party["id"], []), key=lambda r: r["site_name"])
        if party["id"] in failed:
            out.append({"party": party, "rows": [], "subtotal": combine([]), "ledger_error": failed[party["id"]]})
        elif rows or (keep_empty and not (scope_ids or requested)):
            out.append({"party": party, "rows": rows, "subtotal": combine(rows)})
    visible = [sites[s] for s in scope_ids if s in sites] if scope_ids else list(sites.values())
    unique = list({(w["source_id"], w["reason"]): w for w in warnings}.values())
    return {"period": {"from": start, "to": end}, "parties": out, "grand_total": combine([p["subtotal"] for p in out]),
            "all_sites": [{"id": s["id"], "name": s["name"], "status": s.get("status")} for s in sorted(visible, key=lambda s: s["name"])],
            "basis": BASIS, "warnings": unique,
            "incomplete_parties": [{"party_id": p["id"], "party_name": p["name"], "reason": failed[p["id"]]} for p in parties if p["id"] in failed]}
