"""Loan calendar and value-date accrual, independent of persistence and HTTP."""
from calendar import monthrange
from datetime import date, datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from zoneinfo import ZoneInfo

from dateutil.relativedelta import relativedelta

IST = ZoneInfo("Asia/Kolkata")


def ist_today():
    """The owner's calendar day (India), not the server's UTC day."""
    return datetime.now(IST).date()


def period_end(start: date, frequency: str) -> date:
    if frequency == "YEARLY":
        anniversary = start + relativedelta(years=1)
        if start.month == 2 and start.day == 29:
            return anniversary
        return anniversary - timedelta(days=1)
    months = {"MONTHLY": 1, "QUARTERLY": 3, "HALF_YEARLY": 6}[frequency]
    return start.replace(day=1) + relativedelta(months=months) - timedelta(days=1)


def rounded(value):
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def day_fraction(start: date, end_exclusive: date, convention: str) -> Decimal:
    if convention == "30/360":
        # US/NASD 30/360. End is exclusive, matching actual-day accrual segments.
        d1, d2 = start.day, end_exclusive.day
        feb1 = start.month == 2 and d1 == monthrange(start.year, 2)[1]
        feb2 = end_exclusive.month == 2 and d2 == monthrange(end_exclusive.year, 2)[1]
        if feb1:
            d1 = 30
        if feb1 and feb2:
            d2 = 30
        if d1 == 31:
            d1 = 30
        if d2 == 31 and d1 >= 30:
            d2 = 30
        days = 360 * (end_exclusive.year - start.year) + 30 * (end_exclusive.month - start.month) + d2 - d1
        return Decimal(days) / Decimal(360)
    denominator = Decimal(360 if convention == "ACTUAL/360" else 365)
    return Decimal((end_exclusive - start).days) / denominator


def outstanding_at(on_date, disbursements, payments, principal):
    # Explicit drawdowns replace the implicit initial principal; no fallback when
    # the first drawdown is later than the date being valued.
    drawn = sum((Decimal(str(d["amount"])) for d in disbursements if date.fromisoformat(d["date"]) <= on_date), Decimal(0)) if disbursements else Decimal(str(principal))
    repaid = sum((Decimal(str(p.get("allocation_principal") or 0)) for p in payments if date.fromisoformat(p["date"]) <= on_date), Decimal(0))
    return max(Decimal(0), drawn - repaid)


def period_interest(start, end, principal, rate, convention, disbursements=(), payments=()):
    end_exclusive = end + timedelta(days=1)
    changes = {start, end_exclusive}
    for event in [*disbursements, *payments]:
        changed = date.fromisoformat(event["date"])
        if start < changed < end_exclusive:
            changes.add(changed)
    boundaries = sorted(changes)
    accrued = Decimal(0)
    for left, right in zip(boundaries, boundaries[1:]):
        balance = outstanding_at(left, disbursements, payments, principal)
        accrued += balance * Decimal(str(rate)) / Decimal(100) * day_fraction(left, right, convention)
    return float(rounded(accrued))