"""Salary TDS: the "Salary TDS" line a slip got from the Salary options, what of it is deposited with the Govt and what is still to deposit.
One reader for the TDS Register, the deposit box, payables and the CA books. Nothing is saved here.
Cut on the last day of the salary month. Deposits and their cancels live in salary_tds_deposits (a cancel is its own minus entry)."""
import calendar
import re

from fastapi import HTTPException

from access_control.salary_scope import salary_scope
from deps import db
from rejected_rule import counting
from salary_options import slip_option_amounts
from supplier_settlement import money
from transaction_queries import site_scope

MONTH = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
SLIP_FIELDS = {"_id": 0, "id": 1, "month": 1, "staff_id": 1, "staff_name": 1, "designation": 1, "party_id": 1, "site_id": 1, "base_salary": 1,
               "gross": 1, "net_salary": 1, "earnings": 1, "deductions": 1, "checked_status": 1}
DEPOSIT_FIELDS = {"_id": 0, "id": 1, "deposit_no": 1, "deposit_date": 1, "bank_account_id": 1, "reference": 1, "amount": 1, "lines": 1, "event_type": 1,
                  "reverses_deposit_id": 1, "cancelled_by_id": 1, "remarks": 1, "reason": 1, "checked_status": 1, "created_at": 1, "created_by": 1}


def month_end(month):
    return f"{month}-{calendar.monthrange(int(month[:4]), int(month[5:7]))[1]:02d}"


def month_label(month):
    return f"{calendar.month_abbr[int(month[5:7])]} {month[:4]}"


def slip_tds(slip):
    return slip_option_amounts(slip)["salary_tds"]


def who_key(row):
    """A staff member's Individual; an old staff record without one still gets its own line."""
    return row.get("party_id") or f"staff:{row.get('staff_id')}"


def slip_query(user, site_ids=None):
    """Slips with a Salary TDS line this person may see. A site filter matches the slip's main site; a site-limited person sees only whole slips of their sites."""
    return {"company_id": user["company_id"], "is_deleted": {"$ne": True}, "deductions.code": "salary_tds",
            **site_scope(user, ",".join(site_ids) if site_ids else None), **salary_scope(user)}


async def positions(user, end, site_ids=None):
    """Every visible slip whose Salary TDS was cut on or before `end`, with its deposits and cancels up to `end`.
    Returns (lines, deposits): a line carries tds, deposited, due and its events; a deposit carries only its visible lines."""
    slips = await db.salary_slips.find(counting({**slip_query(user, site_ids), "month": {"$lte": end[:7]}}), SLIP_FIELDS).sort([("month", 1), ("staff_name", 1)]).to_list(20000)
    lines = {}
    for s in slips:
        tds = slip_tds(s) if MONTH.match(s.get("month") or "") else 0
        if tds > 0 and month_end(s["month"]) <= end:
            lines[s["id"]] = {"id": s["id"], "month": s["month"], "date": month_end(s["month"]), "staff_id": s.get("staff_id"), "staff_name": s.get("staff_name") or "",
                              "designation": s.get("designation") or "", "party_id": who_key(s), "site_id": s.get("site_id"), "base": money(s.get("base_salary") or 0),
                              "gross": money(s.get("gross") or 0), "net": money(s.get("net_salary") or 0), "tds": tds, "deposited": 0.0, "events": [],
                              "checked": s.get("checked_status") == "checked", "checking": s.get("checked_status") or "unchecked"}
    if not lines:
        return [], []
    found = await db.salary_tds_deposits.find(counting({"company_id": user["company_id"], "is_deleted": {"$ne": True}, "deposit_date": {"$lte": end},
                                                        "lines.slip_id": {"$in": list(lines)}}), DEPOSIT_FIELDS).sort([("deposit_date", 1), ("created_at", 1)]).to_list(20000)
    undone = {d["reverses_deposit_id"] for d in found if d.get("reverses_deposit_id")}
    deposits = []
    for d in found:
        mine = [x for x in d.get("lines") or [] if x.get("slip_id") in lines]
        cancel = bool(d.get("reverses_deposit_id"))
        for x in mine:
            line = lines[x["slip_id"]]
            line["deposited"] = money(line["deposited"] + x["amount"])
            line["events"].append({"deposit_id": d["id"], "deposit_no": d.get("deposit_no") or "", "date": d["deposit_date"], "ref": d.get("reference") or "",
                                   "bank_account_id": d.get("bank_account_id"), "amount": money(x["amount"]), "cancel": cancel, "undone": d["id"] in undone})
        deposits.append({**{k: v for k, v in d.items() if k != "lines"}, "lines": mine, "cancel": cancel, "undone": d["id"] in undone,
                         "amount": money(sum(x["amount"] for x in mine)), "whole": len(mine) == len(d.get("lines") or [])})
    for line in lines.values():
        line["due"] = money(line["tds"] - line["deposited"])
    return list(lines.values()), deposits


async def refuse_second_tds(company_id, slip_id, tds_fields):
    """A slip that already carries Salary TDS never takes Payment + Individual TDS on its payment: the TDS would be cut twice."""
    if not slip_id or not tds_fields:
        return
    slip = await db.salary_slips.find_one({"company_id": company_id, "id": slip_id}, {"_id": 0, "earnings": 1, "deductions": 1})
    if slip and slip_tds(slip) > 0:
        raise HTTPException(409, "Salary TDS is already cut on this slip, so its payment cannot be Payment + Individual TDS. "
                                 "Save it as Payment; the Salary TDS is deposited from 'Deposit Salary TDS'.")


def day_words(day):
    return f"{day[8:10]} {calendar.month_abbr[int(day[5:7])]} {day[:4]}"


async def deposit_marks(company_id, slip_ids, end=None):
    """{slip id: the live deposit that holds its Salary TDS line on `end`}. A cancelled deposit holds nothing; no date = as of now."""
    ids = [i for i in dict.fromkeys(slip_ids) if i]
    if not ids:
        return {}
    found = await db.salary_tds_deposits.find(counting({"company_id": company_id, "is_deleted": {"$ne": True}, "lines.slip_id": {"$in": ids},
                                                        **({"deposit_date": {"$lte": end}} if end else {})}), DEPOSIT_FIELDS).sort([("deposit_date", 1), ("created_at", 1)]).to_list(20000)
    undone, wanted, out = {d["reverses_deposit_id"] for d in found if d.get("reverses_deposit_id")}, set(ids), {}
    for d in found:
        if d.get("reverses_deposit_id") or d["id"] in undone:
            continue
        for x in d.get("lines") or []:
            if x.get("slip_id") in wanted:
                out[x["slip_id"]] = {"deposit_id": d["id"], "no": d.get("deposit_no") or "", "ref": d.get("reference") or "", "date": d["deposit_date"],
                                     "amount": money(x.get("amount") or 0)}
    return out


def mark_text(tds, mark):
    """Words for a slip's Salary TDS line: '' when the slip has none."""
    if not tds:
        return ""
    return f"Deposited (challan {mark['ref']}, {day_words(mark['date'])})" if mark else "To deposit"


async def mark_slips(company_id, slips, end=None):
    """Each slip that carries Salary TDS is told whether that line is deposited (challan, date) or still to deposit."""
    with_tds = {s["id"]: slip_tds(s) for s in slips if s.get("id")}
    marks = await deposit_marks(company_id, [i for i, tds in with_tds.items() if tds > 0], end)
    for s in slips:
        tds = with_tds.get(s.get("id")) or 0
        if tds > 0:
            mark = marks.get(s["id"])
            s["salary_tds_deposit"] = {"status": "Deposited" if mark else "To deposit", "amount": tds, "text": mark_text(tds, mark),
                                       **({k: mark[k] for k in ("no", "ref", "date")} if mark else {})}
    return slips


def wanted_sites(site_ids):
    from financial_report_common import requested_sites
    wanted = requested_sites(site_ids)
    return list(wanted) if isinstance(wanted, (list, tuple, set)) else [s.strip() for s in (wanted or "").split(",") if s.strip()]


async def payable(user, end, site_ids=None):
    """Salary TDS still to deposit on `end`: one line per site (the slip's main site, as in the TDS Register). Owed to the Govt, never to the staff member."""
    lines, _ = await positions(user, end, wanted_sites(site_ids) or None)
    sites = {}
    for x in lines:
        if x["due"] > 0:
            g = sites.setdefault(x["site_id"], {"amount": 0.0, "slips": 0})
            g["amount"], g["slips"] = g["amount"] + x["due"], g["slips"] + 1
    return [{"source_id": f"salary_tds:{site or 'none'}", "source_type": "salary_tds", "site_id": site, "amount": money(g["amount"]), "slips": g["slips"]}
            for site, g in sites.items()]


async def period_figures(user, start, end, site_ids=None):
    """The four Salary TDS numbers of a period: to deposit before it, cut in it, deposited in it (a cancel is a minus) and still to deposit at its end."""
    lines, _ = await positions(user, end, wanted_sites(site_ids) or None)
    before = lambda day: bool(start) and day < start  # noqa: E731
    return {"salary_tds_opening_due": money(sum(x["tds"] - sum(e["amount"] for e in x["events"] if before(e["date"])) for x in lines if before(x["date"]))),
            "salary_tds_period_cut": money(sum(x["tds"] for x in lines if not before(x["date"]))),
            "salary_tds_period_deposited": money(sum(e["amount"] for x in lines for e in x["events"] if not before(e["date"]))),
            "salary_tds_due": money(sum(x["due"] for x in lines))}


def status_of(tds, deposited):
    return "Deposited" if money(tds - deposited) == 0 else "To deposit" if deposited == 0 else "Part deposited"
