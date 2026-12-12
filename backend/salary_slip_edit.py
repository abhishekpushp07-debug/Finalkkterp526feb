"""Salary plan 11 Dec, Pocket 2: edit every line of a slip that is not fully paid, cancel one that has nothing paid, make a cancelled month again.
This month's Basic = monthly amount less leave (monthly amount / that month's calendar days x days absent), or rate x days on a daily-rate slip.
A cancelled slip is a final Rejected one (counts nowhere, stays in history) that the night job and Payroll Run never make again by themselves."""
import calendar
from typing import List, Literal, Optional

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field

from access_control.report_export import inr as _rs
from rejected_rule import REJECTED
from salary_options import RESERVED, _before_recovery
from supplier_settlement import money

MAX = 10_000_000
AMOUNT = {"ge": 0, "le": MAX, "allow_inf_nan": False}
FULLY_PAID = ("Yeh slip poori paid hai, isliye badli nahi jaati. Badlav agle mahine ki slip me adjustment line se kijiye, "
              "ya pehle payment reverse kijiye.")
CANCELLED = "Yeh slip cancel ho chuki hai, isliye badli nahi jaati. Zarurat ho to 'Make again' dabaiye."


def inr(value: float) -> str:
    return _rs(money(value)).replace("Rs ", "₹")


class NamedLine(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=40)
    effect: Literal["add", "cut"]
    amount: float = Field(gt=0, le=MAX, allow_inf_nan=False)


class SlipEdit(BaseModel):
    """None = leave as it is. hra / salary_tds / bonus / penalty 0 = take the line off. lines = every named add / cut line of the slip."""
    model_config = ConfigDict(extra="forbid")
    month_amount: Optional[float] = Field(None, **AMOUNT)
    absent_days: Optional[float] = Field(None, ge=0, le=31, allow_inf_nan=False)
    days: Optional[float] = Field(None, ge=0, le=31, allow_inf_nan=False)
    bonus: Optional[float] = Field(None, **AMOUNT)
    penalty: Optional[float] = Field(None, **AMOUNT)
    hra: Optional[float] = Field(None, **AMOUNT)
    salary_tds: Optional[float] = Field(None, **AMOUNT)
    lines: Optional[List[NamedLine]] = Field(None, max_length=30)
    reason: str = Field(min_length=3, max_length=500)


class SlipReason(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reason: str = Field(min_length=3, max_length=500)


def month_days(month: str) -> int:
    year, number = (int(part) for part in month.split("-"))
    return calendar.monthrange(year, number)[1]


def kind(row: dict) -> str | None:
    """basic / hra / bonus / penalty / other_add / ... ; slips made before codes are known by their line name."""
    return row.get("code") or {"basic": "basic", "hra": "hra", "bonus": "bonus", "penalty": "penalty"}.get(str(row.get("name", "")).strip().lower())


def fixed(name: str, code: str, amount: float) -> dict:
    return {"name": name, "code": code, "type": "fixed", "value": amount, "amount": money(amount)}


def daily_basic(rate: float, days: float) -> dict:
    """Basic of a daily-rate slip: rate x days, with the working shown on the slip."""
    if days * 2 != int(days * 2):
        raise HTTPException(400, "Din poore ya aadhe (0.5) me likhiye")
    return {**fixed("Basic", "basic", money(rate * days)), "value": rate, "month_amount": rate, "days": days,
            "working": f"{days:g} din × {inr(rate)}"}


def monthly_basic(amount: float, absent: float, total: int) -> dict:
    """Basic of a monthly slip: this month's amount less leave (amount / calendar days x days absent)."""
    if absent > total or absent * 2 != int(absent * 2):
        raise HTTPException(400, f"Chhutti ke din 0 se {total} tak, poore ya aadhe (0.5) me likhiye")
    cut = money(amount / total * absent)
    working = f"{inr(amount)} − ({inr(amount)} ÷ {total} din × {absent:g} din chhutti = {inr(cut)})" if absent else ""
    return {**fixed("Basic", "basic", money(amount - cut)), "value": amount, "month_amount": amount, "month_days": total,
            "absent_days": absent, "leave_cut": cut, "working": working}


def basic_row(slip: dict, req: SlipEdit) -> dict:
    old = next((r for r in slip.get("earnings") or [] if kind(r) == "basic"), {})
    total = month_days(slip["month"])
    amount = req.month_amount if req.month_amount is not None else old.get("month_amount", old.get("amount", slip.get("base_salary", 0)))
    if slip.get("salary_type") == "daily":
        if slip.get("haazri") and req.days is not None and req.days != old.get("days"):
            raise HTTPException(409, "Is slip ke din Haazri se aate hain. Haazri me badliye, phir slip par 'Haazri se dobara' dabaiye.")
        days = req.days if req.days is not None else old.get("days", total)
        if days > total:
            raise HTTPException(400, f"Din {total} se zyada nahi ho sakte")
        return daily_basic(amount, days)
    return monthly_basic(amount, req.absent_days if req.absent_days is not None else old.get("absent_days", 0), total)


def _percent(row: dict, basic: float) -> dict:
    """A percent-of-basic line (PF, ESI, HRA %) follows the new Basic."""
    if row.get("type") != "pct_of_basic" or kind(row) == "basic":
        return row
    return {**row, "amount": money(basic * (row.get("value") or 0) / 100)}


def _put(rows: list, code: str, row: dict | None, at: int | None = None, cut: bool = False) -> list:
    rows = [r for r in rows if kind(r) != code]
    if row is None or row["amount"] <= 0:
        return rows
    if cut:
        return _before_recovery(rows, row)
    return rows[:at] + [row] + rows[at:] if at is not None else rows + [row]


def _fixed_named(row: dict, code: str) -> bool:
    return kind(row) == code and row.get("type") != "pct_of_basic"


def named_lines(lines: List[NamedLine], kept: set) -> tuple[list, list]:
    seen, adds, cuts = set(kept), [], []
    for line in lines:
        name = " ".join(line.name.split())
        if name.lower() in RESERVED | {"bonus / incentive", "penalty / fine", "leave cut"} or name.lower() in seen:
            raise HTTPException(400, f"'{name}' naam ki line pehle se hai, doosra naam chuniye")
        seen.add(name.lower())
        (cuts if line.effect == "cut" else adds).append({**fixed(name, "other_cut" if line.effect == "cut" else "other_add", line.amount), "by_hand": True})
    return adds, cuts


def _maybe(value: float | None, name: str, code: str) -> dict | None:
    return fixed(name, code, value) if value else None


def edited_lines(slip: dict, req: SlipEdit) -> tuple[list, list, dict | None]:
    """(earnings, deductions, new Basic row or None) after the asked changes; advance recovery, PF / ESI settings and overtime stay."""
    earnings, deductions, basic = list(slip.get("earnings") or []), list(slip.get("deductions") or []), None
    if any(v is not None for v in (req.month_amount, req.absent_days, req.days)):
        basic = basic_row(slip, req)
        earnings = [basic] + [_percent(r, basic["amount"]) for r in earnings if kind(r) != "basic"]
        deductions = [_percent(r, basic["amount"]) for r in deductions]
    if req.hra is not None:
        earnings = _put(earnings, "hra", _maybe(req.hra, "HRA", "hra"), at=1)
    if req.bonus is not None:
        earnings = _put(earnings, "bonus", _maybe(req.bonus, "Bonus / Incentive", "bonus"))
    if req.penalty is not None:
        deductions = _put(deductions, "penalty", _maybe(req.penalty, "Penalty / Fine", "penalty"), cut=True)
    if req.salary_tds is not None:
        deductions = _put(deductions, "salary_tds", _maybe(req.salary_tds, "Salary TDS", "salary_tds"), cut=True)
    if req.lines is not None:   # percent-of-basic lines (e.g. a 10% allowance) are not named lines: they stay and follow Basic
        kept = {str(r.get("name", "")).strip().lower() for r in earnings + deductions if r.get("type") == "pct_of_basic"}
        adds, cuts = named_lines(req.lines, kept)
        earnings = [r for r in earnings if not _fixed_named(r, "other_add")] + adds
        deductions = [r for r in deductions if not _fixed_named(r, "other_cut")]
        for row in cuts:
            deductions = _before_recovery(deductions, row)
    if earnings == (slip.get("earnings") or []) and deductions == (slip.get("deductions") or []):
        raise HTTPException(400, "Kuch badla nahi: slip me yahi lines pehle se hain")
    return earnings, deductions, basic


CARRIED = {"bonus", "penalty", "other_add", "other_cut"}


def carried_lines(slip: dict, staff: dict | None = None) -> dict:
    """Make again keeps the old slip's own adjustments: Bonus, Penalty, Overtime and the named add / cut lines. Basic, HRA / Salary TDS /
    Others options, PF / ESI and advance recovery are made fresh (a fresh line of the same name wins). The Staff Master's own 'Others'
    line is an option, not an adjustment: unless the Owner typed it on the slip (`by_hand`), today's Staff Master amount is used."""
    option = str(staff.get("other_name") or "Others").strip().lower() if staff else None   # switched off since: still not carried

    def keep(row):
        named = kind(row) in CARRIED or str(row.get("name", "")).strip().lower() == "overtime"
        from_option = kind(row) in ("other_add", "other_cut") and not row.get("by_hand") and str(row.get("name", "")).strip().lower() == option
        return named and not from_option and row.get("type") != "pct_of_basic" and money(row.get("amount") or 0) > 0
    return {"earnings": [dict(r) for r in slip.get("earnings") or [] if keep(r)],
            "deductions": [dict(r) for r in slip.get("deductions") or [] if keep(r)]}


def carried_words(rows: list) -> str:
    return ", ".join(f"{r['name']} {inr(r['amount'])}" for r in rows)


def editable(slip: dict) -> None:
    if slip.get("cancelled"):
        raise HTTPException(409, CANCELLED)
    if slip.get("payment_status") == "paid" and money(slip.get("paid_amount") or 0) > 0:
        raise HTTPException(409, FULLY_PAID)


def net_floor(slip: dict, earnings: list, deductions: list) -> None:
    """On a partly paid slip the new net cannot go below what is already paid."""
    net = money(sum(r.get("amount", 0) for r in earnings) - sum(r.get("amount", 0) for r in deductions))
    paid = money(slip.get("paid_amount") or 0)
    if net < paid:
        raise HTTPException(409, f"Is slip par {inr(paid)} pehle hi diya ja chuka hai; nayi net salary {inr(net)} usse kam nahi ho sakti.")


def employer_after(slip: dict, basic: dict | None) -> dict | None:
    """The employer PF / ESI snapshot follows the new Basic (same configured rates as payroll). Plan 12 Dec A5: whether PF / ESI apply is
    remembered on the snapshot (or read from the slip's own PF / ESI lines), so a Basic of 0 for a while never switches them off."""
    snap = slip.get("employer_contributions")
    if not basic or not snap:
        return None
    pay, lines = basic["amount"], {str(r.get("name", "")).strip().lower() for r in slip.get("deductions") or []}
    pf, esi = (snap.get(f"{k}_on", bool(snap.get(k)) or k in lines) for k in ("pf", "esi"))
    return {"employer_contributions": {**snap, "pf": money(pay * .12) if pf else 0, "esi": money(pay * .0325) if esi else 0,
                                       "base": pay, "pf_on": pf, "esi_on": esi}}


def cancel_fields(slip: dict, user: dict, reason: str, now: str) -> dict:
    if slip.get("cancelled"):
        raise HTTPException(409, "Yeh slip pehle hi cancel hai")
    if slip.get("is_locked"):
        raise HTTPException(409, "Slip locked hai. Cancel se pehle unlock kijiye.")
    if money(slip.get("paid_amount") or 0) > 0:
        raise HTTPException(409, "Is slip par payment ho chuka hai, isliye cancel nahi hoti. Pehle payment reverse kijiye.")
    return {"cancelled": True, "cancelled_at": now, "cancelled_by": user["id"], "cancelled_by_name": user.get("name", ""),
            "cancel_reason": reason, "checked_status": REJECTED, "checker_comment": f"Cancelled: {reason}",
            "updated_at": now, "revision": slip.get("revision", 1) + 1}
