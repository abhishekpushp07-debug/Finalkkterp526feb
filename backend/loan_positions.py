"""Value-dated loan interest: pure calculation over bounded, source-linked events."""
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
from bisect import bisect_right
import asyncio

from dateutil.relativedelta import relativedelta
from fastapi import HTTPException

from deps import db
from loan_calculations import day_fraction, ist_today, period_end, outstanding_at, rounded

MAX_EVENTS = 5000
MAX_PERIODS = 602


async def loan_sources(loan, without=None):
    from rejected_rule import counting
    base = {"company_id": loan["company_id"], "loan_id": loan["id"]}
    scope = counting({**base, **({"id": {"$ne": without}} if without else {})})
    # Six independent reads of the same loan: one concurrent round trip (same filters, sorts and limits).
    payments_read = (db.loan_payments_v2.find(scope, {"_id": 0}).sort([("date", 1), ("created_at", 1), ("id", 1)]).limit(MAX_EVENTS + 1).to_list(MAX_EVENTS + 1)
                     if loan.get("interest_openings") else
                     db.loan_payments_v2.aggregate([
                         {"$match": scope}, {"$group": {"_id": {"date": "$date", "target": {"$ifNull": ["$linked_schedule_id", ""]}},
                             "allocation_interest": {"$sum": "$allocation_interest"}, "allocation_principal": {"$sum": "$allocation_principal"}, "amount_total": {"$sum": "$amount_total"}}},
                         {"$project": {"_id": 0, "date": "$_id.date", "linked_schedule_id": "$_id.target", "allocation_interest": 1, "allocation_principal": 1, "amount_total": 1}},
                         {"$sort": {"date": 1}}, {"$limit": MAX_EVENTS + 1},
                     ], maxTimeMS=10000).to_list(MAX_EVENTS + 1))
    draws, payments, rates, overrides, schedules = await asyncio.gather(
        db.loan_disbursements_v2.aggregate([
            {"$match": scope}, {"$group": {"_id": "$date", "amount": {"$sum": "$amount"}}},
            {"$project": {"_id": 0, "date": "$_id", "amount": 1}}, {"$sort": {"date": 1}}, {"$limit": MAX_EVENTS + 1},
        ], maxTimeMS=10000).to_list(MAX_EVENTS + 1),
        payments_read,
        db.loan_rate_events.find(scope, {"_id": 0}).sort([("effective_date", 1), ("id", 1)]).limit(MAX_EVENTS + 1).to_list(MAX_EVENTS + 1),
        db.loan_interest_overrides.find(base, {"_id": 0}).sort([("effective_date", 1), ("id", 1)]).limit(MAX_EVENTS + 1).to_list(MAX_EVENTS + 1),
        db.loan_schedule_v2.find(base, {"_id": 0, "id": 1, "period_start_date": 1, "period_end_date": 1}).sort("period_start_date", 1).limit(MAX_PERIODS).to_list(MAX_PERIODS))
    for row in draws:
        row["amount"] = float(rounded(row["amount"]))
    for row in payments:
        for field in ("amount_total", "allocation_principal", "allocation_interest"):
            row[field] = float(rounded(row[field]))
    if any(len(rows) > MAX_EVENTS for rows in (draws, payments, rates, overrides)) or len(schedules) == MAX_PERIODS:
        raise HTTPException(409, "Loan source history exceeds the supported review batch; no totals were truncated")
    return {"draws": draws, "payments": payments, "rates": rates, "overrides": overrides, "schedules": schedules}


def principal_events(loan, sources):
    draws = list(sources["draws"])
    if loan.get("principal_basis") == "opening_balance":
        if "opening_events" in loan:
            draws.extend({"date": e["effective_date"], "amount": e["amount"]} for e in loan["opening_events"])
        else:
            draws.append({"date": loan["start_date"], "amount": loan["principal_amount"]})
    elif loan.get("interest_contract_version") != 2 and not draws:
        draws.append({"date": loan["start_date"], "amount": loan["principal_amount"]})
    return draws


def validate_timeline(loan, sources):
    principal_delta, cash_delta = defaultdict(Decimal), defaultdict(lambda: defaultdict(Decimal))
    for entry in loan.get("interest_openings", []):
        if entry["kind"] == "loan_interest_credit":
            cash_delta[""][entry["effective_date"]] += Decimal(str(entry["amount"]))
    for row in principal_events(loan, sources):
        principal_delta[row["date"]] += Decimal(str(row["amount"]))
    for row in sources["payments"]:
        principal_delta[row["date"]] -= Decimal(str(row.get("allocation_principal", 0)))
        cash_delta[row.get("linked_schedule_id") or ""][row["date"]] += Decimal(str(row.get("allocation_interest", 0)))
    balance = Decimal(0)
    for when in sorted(principal_delta):
        balance += principal_delta[when]
        if balance < 0:
            raise HTTPException(409, f"Principal would become negative on {when}; later repayments must remain funded")
        if loan.get("interest_contract_version") == 2 and balance > Decimal(str(loan["principal_amount"])):
            raise HTTPException(409, f"Outstanding principal would exceed the approved amount on {when}")
    for pool in cash_delta.values():
        balance = Decimal(0)
        for when in sorted(pool):
            balance += pool[when]
            if balance < 0:
                raise HTTPException(409, f"Interest refunds/reversals exceed the cash paid to this pool on {when}")


def raw_interest(loan, sources, start, end):
    if end < start:
        return Decimal(0)
    until = end + timedelta(days=1)
    boundaries = {start, until}
    draws = principal_events(loan, sources)
    for row in draws + sources["payments"]:
        changed = date.fromisoformat(row["date"])
        if start < changed < until:
            boundaries.add(changed)
    for row in sources["rates"]:
        changed = date.fromisoformat(row["effective_date"])
        if start < changed < until:
            boundaries.add(changed)
    ordered, total = sorted(boundaries), Decimal(0)
    for left, right in zip(ordered, ordered[1:]):
        rate = Decimal(str(loan["interest_rate"]))
        for change in sources["rates"]:
            if change["effective_date"] <= left.isoformat():
                rate = Decimal(str(change["interest_rate"]))
        principal = outstanding_at(left, draws, sources["payments"], 0)
        total += principal * rate / 100 * day_fraction(left, right, loan["day_count_convention"])
    return total


def period_rows(loan, sources, as_of):
    start = date.fromisoformat(loan["start_date"])
    planned = (start + relativedelta(months=loan["tenure_months"]) - timedelta(days=1)) if loan.get("tenure_months") else max(start, as_of) + timedelta(days=400)
    horizon = max(planned, as_of)
    known = {row["period_start_date"]: row for row in sources["schedules"]}
    rows = []
    ps = start
    close_date = date.fromisoformat(loan["closed_date"]) if loan.get("closed_date") else None
    timeline = InterestTimeline(loan, sources)
    while ps <= horizon:
        if len(rows) >= MAX_PERIODS - 1:
            raise HTTPException(409, "Loan schedule exceeds 601 periods; no partial total returned")
        pe = period_end(ps, loan["interest_frequency"])
        schedule = known.get(ps.isoformat(), {})
        schedule_id = schedule.get("id", f"{loan['id']}:{ps.isoformat()}")
        effective_end = min(pe, close_date) if close_date else pe
        forecast = rounded(timeline.interest(ps, effective_end))
        earned = rounded(timeline.interest(ps, min(effective_end, as_of)))
        override = None
        for change in sources["overrides"]:
            if change["schedule_id"] == schedule_id and change["effective_date"] <= as_of.isoformat():
                override = change
        final = rounded(override["amount"]) if override else forecast
        if override and pe <= as_of:
            earned = final
        rows.append({"id": schedule_id, "loan_id": loan["id"], "company_id": loan["company_id"],
            "period_start_date": ps.isoformat(), "period_end_date": pe.isoformat(), "due_date": pe.isoformat(),
            "interest_due_system": float(forecast), "interest_due_override": float(final) if override else None,
            "interest_due_final": float(final), "interest_accrued": float(earned), "principal_due": 0,
            "is_materialized": bool(schedule), "override_event_id": (override or {}).get("id")})
        ps = pe + timedelta(days=1)
    return rows


def calculate_position(loan, sources, as_of):
    if isinstance(as_of, str):
        as_of = date.fromisoformat(as_of)
    if loan.get("interest_openings"):
        from opening_loan_pools import position_with_openings
        validate_timeline(loan, sources)
        return position_with_openings(loan, sources, as_of, calculate_position)
    validate_timeline(loan, sources)
    rows = period_rows(loan, sources, as_of)
    pools = defaultdict(Decimal)
    for payment in sources["payments"]:
        if payment["date"] <= as_of.isoformat():
            pools[payment.get("linked_schedule_id") or ""] += Decimal(str(payment.get("allocation_interest", 0)))
    free = pools.get("", Decimal(0))
    accrued = covered = due_unpaid = applied_due = target_prepaid = Decimal(0)
    pool_positions = []
    schedule_ids = {row["id"] for row in rows}
    if any(key and key not in schedule_ids and value for key, value in pools.items()):
        raise HTTPException(409, "Interest cash references a missing schedule; reconcile source identity")
    for row in rows:
        earned = Decimal(str(row["interest_accrued"]))
        target = pools.get(row["id"], Decimal(0))
        earmarked = min(target, earned)
        unrestricted = min(free, earned - earmarked)
        free -= unrestricted
        paid = earmarked + unrestricted
        prepaid = target - earmarked
        matured = row["due_date"] <= as_of.isoformat()
        row.update({"interest_paid": float(paid) if matured else 0,
            "interest_earned_covered": float(paid), "interest_unpaid_accrued": float(earned - paid),
            "targeted_prepaid": float(prepaid),
            "status": "UPCOMING" if not matured else "PAID" if paid == earned else "PARTIAL" if paid else "DUE"})
        accrued += earned
        covered += paid
        target_prepaid += prepaid
        if target:
            pool_positions.append({"linked_schedule_id": row["id"], "cash_interest": float(target), "prepaid_credit": float(prepaid)})
        if matured:
            applied_due += paid
            due_unpaid += earned - paid
    pool_positions.insert(0, {"linked_schedule_id": None, "cash_interest": float(pools.get("", 0)), "prepaid_credit": float(free)})
    draws = principal_events(loan, sources)
    drawn = sum((Decimal(str(row["amount"])) for row in draws if row["date"] <= as_of.isoformat()), Decimal(0))
    repaid = sum((Decimal(str(row.get("allocation_principal", 0))) for row in sources["payments"] if row["date"] <= as_of.isoformat()), Decimal(0))
    cash = sum(pools.values(), Decimal(0))
    current_rate = loan["interest_rate"]
    for row in sources["rates"]:
        if row["effective_date"] <= as_of.isoformat():
            current_rate = row["interest_rate"]
    stats = {"principal_disbursed": float(rounded(drawn)), "principal_outstanding": float(rounded(drawn - repaid)),
        "interest_accrued_total": float(rounded(accrued)), "interest_earned_covered": float(rounded(covered)),
        "interest_accrued_unpaid": float(rounded(accrued - covered)), "interest_due_unpaid": float(rounded(due_unpaid)),
        "interest_paid_total": float(rounded(cash)), "interest_allocated_total": float(rounded(applied_due)),
        "interest_unapplied_total": float(rounded(cash - applied_due)), "prepaid_interest": float(rounded(free + target_prepaid)),
        "effective_interest_rate": current_rate,
        "next_due_date": next((r["due_date"] for r in rows if r["due_date"] >= as_of.isoformat() and r["interest_due_final"] > 0), None)}
    return {"as_of": as_of.isoformat(), "loan_id": loan["id"], "stats": stats, "schedule": rows,
        "interest_pools": pool_positions,
        "basis": "Value-dated earned interest; targeted pools stay targeted, free cash covers oldest earned periods; principal and prepaid cash are not cost"}


async def loan_position(loan, as_of=None):
    return calculate_position(loan, await loan_sources(loan), as_of or ist_today())


class InterestTimeline:
    """Build event balances once; each period scans only its own changed segments."""
    def __init__(self, loan, sources):
        changes = defaultdict(Decimal)
        for row in principal_events(loan, sources):
            changes[date.fromisoformat(row["date"])] += Decimal(str(row["amount"]))
        for row in sources["payments"]:
            if row.get("allocation_principal"):
                changes[date.fromisoformat(row["date"])] -= Decimal(str(row["allocation_principal"]))
        rates = {date.fromisoformat(row["effective_date"]): Decimal(str(row["interest_rate"])) for row in sources["rates"]}
        self.dates = sorted({date.fromisoformat(loan["start_date"]), *changes, *rates})
        balance, rate = Decimal(0), Decimal(str(loan["interest_rate"]))
        self.values, self.convention = [], loan["day_count_convention"]
        for when in self.dates:
            balance += changes[when]
            rate = rates.get(when, rate)
            self.values.append(balance * rate / 100)

    def interest(self, start, end):
        if end < start:
            return Decimal(0)
        until = end + timedelta(days=1)
        idx = bisect_right(self.dates, start) - 1
        left, total = start, Decimal(0)
        while left < until:
            right = min(until, self.dates[idx + 1]) if idx + 1 < len(self.dates) else until
            if idx >= 0:
                total += self.values[idx] * day_fraction(left, right, self.convention)
            left, idx = right, idx + 1
        return total


async def sources_for_loans(loans):
    """Five indexed reads per bounded page, not five per loan."""
    if not loans:
        return {}
    query = {"company_id": loans[0]["company_id"], "loan_id": {"$in": [l["id"] for l in loans]}}
    result = {l["id"]: {"draws": [], "payments": [], "rates": [], "overrides": [], "schedules": []} for l in loans}
    specs = [("loan_disbursements_v2", "draws", "date"), ("loan_payments_v2", "payments", "date"),
             ("loan_rate_events", "rates", "effective_date"), ("loan_interest_overrides", "overrides", "effective_date"),
             ("loan_schedule_v2", "schedules", "period_start_date")]
    def read(collection, key, field):
        projection = {"_id": 0, "id": 1, "loan_id": 1, field: 1}
        for name in {"draws": ["amount", "event_type"], "payments": ["amount_total", "allocation_principal", "allocation_interest", "linked_schedule_id", "event_type", "reverses_payment_id", "created_at"],
                     "rates": ["interest_rate"], "overrides": ["amount", "schedule_id"], "schedules": ["period_end_date"]}[key]:
            projection[name] = 1
        from rejected_rule import counting_for
        return db[collection].find(counting_for(collection, query), projection).sort([(field, 1), ("id", 1)]).limit(MAX_EVENTS + 1).to_list(MAX_EVENTS + 1)
    # Five independent collections: one concurrent round trip.
    fetched = await asyncio.gather(*(read(*spec) for spec in specs))
    for (collection, key, field), rows in zip(specs, fetched):
        if len(rows) > MAX_EVENTS:
            raise HTTPException(409, "Loan page history exceeds the calculation batch; request a smaller page")
        for row in rows:
            result[row["loan_id"]][key].append(row)
    return result