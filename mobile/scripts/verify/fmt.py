"""Test-side only (never shipped): the pipeline `kind` formats, written out again in Python so the harness can say what the
screen must show for every value (Owner App guide kinds: money2, money, count, qty, number, pct, date, datetime, month, text).
JS rounding is copied exactly: toFixed / Math.round round half away from zero on the exact binary value."""
from datetime import datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal
import re

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
IST = timezone(timedelta(hours=5, minutes=30))


def fixed(v: float, d: int) -> str:
    q = Decimal(abs(v)).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP)
    s = f"{q:.{d}f}"
    return ("-" if v < 0 and float(q) != 0 else "") + s


def indian(v: float, d: int = 0) -> str:
    whole, _, part = fixed(abs(v), d).partition(".")
    last3, rest = whole[-3:], whole[:-3]
    rest = re.sub(r"\B(?=(\d{2})+(?!\d))", ",", rest)
    grouped = f"{rest},{last3}" if rest else last3
    return ("-" if v < 0 else "") + grouped + (f".{part}" if part else "")


def rupee(v: float, d: int) -> str:
    return ("-" if v < 0 else "") + "₹" + indian(abs(v), d)


def qty(v: float) -> str:
    whole, _, part = indian(v, 3).partition(".")
    kept = part.rstrip("0")
    return f"{whole}.{kept}" if kept else whole


def js_round(v: float) -> float:
    return float(Decimal(v).quantize(Decimal(1), rounding=ROUND_HALF_UP))


ISO = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}):(\d{2})(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})?)?(?![\d-])")


def de_iso(text):
    """src/format.ts deIso (Phase 76): an ISO date inside website text shown as a date, words unchanged."""
    return ISO.sub(lambda m: f"{m[3]} {MONTHS[int(m[2]) - 1]} {m[1]}" + (f", {m[4]}:{m[5]}" if m[4] else ""), text)


def cap(label):
    """src/format.ts cap (Phase 76): a capital first letter, words unchanged."""
    return label[:1].upper() + label[1:] if label else label


def show(value, kind) -> str:
    if value is None:
        return "—"
    if kind == "date":
        m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", str(value))
        return f"{m[3]} {MONTHS[int(m[2]) - 1]} {m[1]}" if m else str(value)
    if kind == "datetime":
        try:
            at = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        except ValueError:
            return str(value)
        if at.tzinfo is None:
            at = at.replace(tzinfo=IST)
        at = at.astimezone(IST)
        return f"{at.day:02d} {MONTHS[at.month - 1]} {at.year}, {at.hour:02d}:{at.minute:02d}"
    if kind == "month":
        m = re.match(r"^(\d{4})-(\d{2})", str(value))
        return f"{MONTHS[int(m[2]) - 1]} {m[1]}" if m else str(value)
    if isinstance(value, bool):
        return "true" if value else "false"
    if kind and kind != "text" and isinstance(value, (int, float)):
        if kind == "money2":
            return rupee(value, 2)
        if kind == "money":
            return rupee((1 if value > 0 else -1 if value < 0 else 0) * js_round(abs(value)), 0)
        if kind == "count":
            return indian(value)
        if kind in ("qty", "number"):
            return qty(value)
        if kind == "pct":
            return f"{fixed(value, 1)} %"
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return de_iso(value) if isinstance(value, str) else str(value)


def num(v) -> str:
    """Report check line value (CheckSheet): numbers 0 or 2 decimals, Indian grouping."""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return indian(v, 0 if float(v).is_integer() else 2)
    return show(v, "text")


if __name__ == "__main__":
    assert show(1234567.5, "money2") == "₹12,34,567.50"
    assert show(-1234567.5, "money") == "-₹12,34,568"
    assert show(0.25, "pct") == "0.3 %"
    assert show(12.5, "qty") == "12.5" and show(1000, "count") == "1,000"
    assert show("2026-04-01", "date") == "01 Apr 2026" and show(None, "money") == "—"
    print("fmt ok")
