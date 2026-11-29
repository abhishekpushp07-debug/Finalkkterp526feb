"""Per-staff salary options: payroll adds HRA, Salary TDS and Others only where the owner ticked them."""
from decimal import Decimal, InvalidOperation
from typing import Literal, Optional

from fastapi import HTTPException
from pydantic import BaseModel, Field

from supplier_settlement import money

RESERVED = {"basic", "hra", "bonus", "overtime", "pf", "esi", "salary tds", "tds", "penalty", "advance recovery"}
OPTIONS = (("hra", "HRA"), ("salary_tds", "Salary TDS"), ("other", "Others"))
Kind = Optional[Literal["fixed", "pct_of_basic"]]


class SalaryOptions(BaseModel):
    hra_enabled: Optional[bool] = None
    hra_type: Kind = None
    hra_value: Optional[float] = None
    salary_tds_enabled: Optional[bool] = None
    salary_tds_type: Kind = None
    salary_tds_value: Optional[float] = None
    other_enabled: Optional[bool] = None
    other_type: Kind = None
    other_value: Optional[float] = None
    other_name: Optional[str] = None
    other_effect: Optional[Literal["add", "cut"]] = None


FIELDS = tuple(SalaryOptions.model_fields)


def _amount(label, kind, value, ticked):
    try:
        amount = Decimal(str(value or 0))
    except InvalidOperation:
        amount = Decimal("NaN")
    if not ticked:
        return float(amount) if amount.is_finite() and amount >= 0 else 0
    if not amount.is_finite() or amount <= 0:
        raise HTTPException(400, f"{label}: enter an amount above 0")
    if amount != amount.quantize(Decimal("0.01")):
        raise HTTPException(400, f"{label}: use at most two decimal places")
    if kind == "pct_of_basic" and amount > 100:
        raise HTTPException(400, f"{label}: percent cannot be more than 100")
    return float(amount)


def checked_options(staff):
    """The option fields of a staff record, cleaned; a ticked option without a usable amount or name is refused."""
    out = {}
    for key, label in OPTIONS:
        ticked = bool(staff.get(f"{key}_enabled"))
        kind = staff.get(f"{key}_type") or "fixed"
        out.update({f"{key}_enabled": ticked, f"{key}_type": kind,
            f"{key}_value": _amount(label, kind, staff.get(f"{key}_value"), ticked)})
    name = " ".join(str(staff.get("other_name") or "").split())
    if out["other_enabled"]:
        if not name or len(name) > 40:
            raise HTTPException(400, "Others: give it a name (up to 40 letters)")
        if name.lower() in RESERVED:
            raise HTTPException(400, f"Others: '{name}' is already a salary line, choose another name")
    out.update({"other_name": name[:40], "other_effect": "cut" if staff.get("other_effect") == "cut" else "add"})
    return out


def option_rows(staff, base):
    """(earnings, deductions) lines of the ticked options for one payroll slip."""
    def row(key, name, code):
        kind, value = staff.get(f"{key}_type") or "fixed", staff.get(f"{key}_value") or 0
        amount = money(base * value / 100) if kind == "pct_of_basic" else money(value)
        return {"name": name, "code": code, "type": kind, "value": value, "amount": amount}
    earnings, deductions = [], []
    if staff.get("hra_enabled"):
        earnings.append(row("hra", "HRA", "hra"))
    if staff.get("salary_tds_enabled"):
        deductions.append(row("salary_tds", "Salary TDS", "salary_tds"))
    if staff.get("other_enabled"):
        cut = staff.get("other_effect") == "cut"
        (deductions if cut else earnings).append(row("other", staff.get("other_name") or "Others", "other_cut" if cut else "other_add"))
    return [r for r in earnings if r["amount"] > 0], [r for r in deductions if r["amount"] > 0]


def slip_option_amounts(slip):
    """HRA, Salary TDS and Others of a saved slip; a slip made before the options keeps its HRA line by name."""
    out = {"hra": 0.0, "other_add": 0.0, "salary_tds": 0.0, "other_cut": 0.0}
    for row in (slip.get("earnings") or []) + (slip.get("deductions") or []):
        code = row.get("code") or ("hra" if row.get("name") == "HRA" else None)
        if code in out:
            out[code] = money(out[code] + (row.get("amount") or 0))
    return out


class SlipOptionCorrection(BaseModel):
    """None = leave the line as it is; 0 = take the line off; above 0 = the new fixed rupee amount."""
    hra: Optional[float] = Field(default=None, ge=0, allow_inf_nan=False)
    salary_tds: Optional[float] = Field(default=None, ge=0, allow_inf_nan=False)
    other_amount: Optional[float] = Field(default=None, ge=0, allow_inf_nan=False)
    other_name: Optional[str] = Field(default=None, max_length=40)
    other_effect: Optional[Literal["add", "cut"]] = None
    reason: str = Field(min_length=3, max_length=500)


def _code(row):
    return row.get("code") or ("hra" if row.get("name") == "HRA" else None)


def _before_recovery(rows, row):
    at = next((i for i, r in enumerate(rows) if r.get("code") == "advance_recovery" or str(r.get("name", "")).lower() == "advance recovery"), len(rows))
    return rows[:at] + [row] + rows[at:]


def corrected_lines(slip, req):
    """(earnings, deductions) of the slip with only its HRA / Salary TDS / Others lines changed as asked."""
    earnings, deductions = list(slip.get("earnings") or []), list(slip.get("deductions") or [])
    fixed = lambda name, code, amount: {"name": name, "code": code, "type": "fixed", "value": amount, "amount": amount}
    if req.hra is not None:
        earnings = [r for r in earnings if _code(r) != "hra"]
        if req.hra > 0:
            at = 1 if earnings and earnings[0].get("name") == "Basic" else 0
            earnings.insert(at, fixed("HRA", "hra", req.hra))
    if req.salary_tds is not None:
        deductions = [r for r in deductions if _code(r) != "salary_tds"]
        if req.salary_tds > 0:
            deductions = _before_recovery(deductions, fixed("Salary TDS", "salary_tds", req.salary_tds))
    if req.other_amount is not None:
        old = next((r for r in earnings + deductions if _code(r) in ("other_add", "other_cut")), None)
        earnings = [r for r in earnings if _code(r) != "other_add"]
        deductions = [r for r in deductions if _code(r) != "other_cut"]
        if req.other_amount > 0:
            name = " ".join(str(req.other_name or (old or {}).get("name") or "").split())
            if not name:
                raise HTTPException(400, "Others: give it a name (up to 40 letters)")
            if name.lower() in RESERVED:
                raise HTTPException(400, f"Others: '{name}' is already a salary line, choose another name")
            cut = (req.other_effect or ("cut" if (old or {}).get("code") == "other_cut" else "add")) == "cut"
            if cut:
                deductions = _before_recovery(deductions, fixed(name, "other_cut", req.other_amount))
            else:
                earnings.append(fixed(name, "other_add", req.other_amount))
    if earnings == (slip.get("earnings") or []) and deductions == (slip.get("deductions") or []):
        raise HTTPException(400, "Nothing to correct: the slip already has these lines")
    return earnings, deductions
