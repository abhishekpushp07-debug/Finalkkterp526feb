"""Salary Phase 2 (plan 12 Dec, B1): haazri of "Daily" staff. One box per day: P (present), A (absent), H (Aadha din = half the daily rate).
A month's pay = (P + 0.5 x H) x daily rate. Every change keeps its own history line (who, when, from what to what).
Once that month's slip has any payment, the month is closed: the slip is cancelled first (as for any paid slip change)."""
import calendar
import uuid
from datetime import datetime, timezone

from fastapi import HTTPException

from access_control.salary_scope import salary_scope
from control_sources import today_ist
from deps import create_audit_log, db
from supplier_settlement import money

MARKS = {"P": "Present", "A": "Absent", "H": "Aadha din"}
PAY = {"P": 1.0, "H": 0.5, "A": 0.0}
CLOSED = "Is mahine ki slip ka payment ho chuka hai, isliye haazri band hai. Badalni ho to pehle slip cancel kariye."


def month_of(month: str) -> tuple[int, int, int]:
    try:
        year, number = (int(part) for part in month.split("-"))
        days = calendar.monthrange(year, number)[1]
    except (ValueError, calendar.IllegalMonthError):
        raise HTTPException(400, "Mahina YYYY-MM me likhiye") from None
    if not 2000 <= year <= 2100 or len(month) != 7:
        raise HTTPException(400, "Mahina YYYY-MM me likhiye")
    return year, number, days


def tally(marks: dict, rate: float) -> dict:
    """P, A and Aadha counts of a month, its paid days and its pay (the slip's Basic)."""
    count = {k: sum(1 for v in (marks or {}).values() if v == k) for k in MARKS}
    days = count["P"] + 0.5 * count["H"]
    return {"p": count["P"], "a": count["A"], "h": count["H"], "marked": sum(count.values()), "days": days, "pay": money(days * (rate or 0))}


async def live_slip(cid: str, staff_id: str, month: str) -> dict | None:
    return await db.salary_slips.find_one({"company_id": cid, "staff_id": staff_id, "month": month, "cancelled": {"$ne": True}},
                                          {"_id": 0, "id": 1, "paid_amount": 1, "payment_status": 1, "haazri": 1, "checked_status": 1})


def closed(slip: dict | None) -> bool:
    return bool(slip and (slip.get("paid_amount") or 0) > 0)


async def marks_of(cid: str, staff_id: str, month: str) -> dict:
    doc = await db.salary_haazri.find_one({"company_id": cid, "staff_id": staff_id, "month": month}, {"_id": 0, "marks": 1})
    return (doc or {}).get("marks") or {}


async def for_slip(cid: str, staff_id: str, month: str) -> dict | None:
    """What a Daily staff member's slip is made from (None = no box marked: no slip, "haazri missing")."""
    marks = await marks_of(cid, staff_id, month)
    if not marks:
        return None
    t = tally(marks, 0)
    return {"p": t["p"], "a": t["a"], "h": t["h"], "days": t["days"]}


async def split_missing(cid: str, month: str, rows: list) -> tuple[list, list]:
    """(staff whose slip can be made, Daily staff with no haazri marked that month)."""
    daily = [s["id"] for s in rows if s.get("salary_type") == "daily"]
    have = set(await db.salary_haazri.distinct("staff_id", {"company_id": cid, "month": month, "staff_id": {"$in": daily},
                                                            "marks": {"$exists": True, "$ne": {}}})) if daily else set()
    return ([s for s in rows if s.get("salary_type") != "daily" or s["id"] in have],
            [s for s in rows if s.get("salary_type") == "daily" and s["id"] not in have])


async def mark_changed(cid: str, slips: list) -> list:
    """Read time only (the slip itself never changes by itself): a slip made from haazri whose P / Aadha count is no longer the same
    shows "haazri badli" with today's count."""
    made = [s for s in slips if s.get("haazri") and not s.get("cancelled")]
    if made:
        docs = await db.salary_haazri.find({"company_id": cid, "$or": [{"staff_id": s["staff_id"], "month": s["month"]} for s in made]},
                                           {"_id": 0, "staff_id": 1, "month": 1, "marks": 1}).to_list(len(made))
        now = {(d["staff_id"], d["month"]): tally(d.get("marks"), 0) for d in docs}
        for s in made:
            t = now.get((s["staff_id"], s["month"])) or tally({}, 0)
            if (t["p"], t["h"]) != (s["haazri"].get("p"), s["haazri"].get("h")):
                s["haazri_changed"] = {"p": t["p"], "a": t["a"], "h": t["h"], "days": t["days"]}
    return slips


CHANGED = "Haazri badli hai — pehle slip 'Make again' kijiye, phir pay hogi"


async def assert_same(cid: str, slip: dict) -> None:
    """A Daily slip is paid only for the haazri it was made from."""
    if slip.get("haazri") and (await mark_changed(cid, [dict(slip)]))[0].get("haazri_changed"):
        raise HTTPException(409, CHANGED)


async def grid(user: dict, month: str, site_id: str | None = None) -> dict:
    """The month on screen: one row per active Daily staff member (in this person's salary sites), one box per day."""
    year, number, days = month_of(month)
    cid = user["company_id"]
    today = today_ist()
    staff = await db.salary_staff.find({"company_id": cid, "record_type": "staff_master", "salary_type": "daily", "status": "active",
                                        **salary_scope(user, site_id, field="site_allocations")},
                                       {"_id": 0, "id": 1, "name": 1, "designation": 1, "base_salary": 1, "joining_date": 1}).sort("name", 1).to_list(500)
    ids = [s["id"] for s in staff]
    saved = {d["staff_id"]: d.get("marks") or {} for d in await db.salary_haazri.find({"company_id": cid, "month": month, "staff_id": {"$in": ids}},
                                                                                      {"_id": 0, "staff_id": 1, "marks": 1}).to_list(500)}
    slips = {s["staff_id"]: s for s in await db.salary_slips.find({"company_id": cid, "month": month, "staff_id": {"$in": ids}, "cancelled": {"$ne": True}},
                                                                   {"_id": 0, "staff_id": 1, "id": 1, "paid_amount": 1, "payment_status": 1}).to_list(500)}
    rows = []
    for s in staff:
        marks, slip = saved.get(s["id"], {}), slips.get(s["id"])
        rows.append({"id": s["id"], "name": s["name"], "designation": s.get("designation") or "", "rate": s.get("base_salary") or 0,
                     "joining_date": s.get("joining_date") or None, "marks": marks, **tally(marks, s.get("base_salary")),
                     "slip": {"id": slip["id"], "payment_status": slip.get("payment_status")} if slip else None, "locked": closed(slip)})
    this_month = today[:7] == month
    return {"month": month, "days": days, "first_weekday": calendar.weekday(year, number, 1), "today": int(today[8:]) if this_month else None,
            "last_day": days if today[:7] > month else (int(today[8:]) if this_month else 0), "marks": MARKS, "staff": rows,
            "total_pay": money(sum(r["pay"] for r in rows))}


async def mark(user: dict, staff_id: str, month: str, day: int, value: str) -> dict:
    """One box: P / A / H, or "" to clear it. Never a day after today; never a closed (paid) month."""
    _, _, days = month_of(month)
    value = (value or "").upper()
    if value and value not in MARKS:
        raise HTTPException(400, "Haazri P, A ya H (Aadha din) me")
    if not 1 <= day <= days:
        raise HTTPException(400, f"{month} me din 1 se {days} tak")
    if f"{month}-{day:02d}" > today_ist():
        raise HTTPException(400, "Aage ki tareekh ki haazri abhi nahi lagti")
    cid = user["company_id"]
    staff = await db.salary_staff.find_one({"company_id": cid, "id": staff_id, "record_type": "staff_master",
                                            **salary_scope(user, field="site_allocations")}, {"_id": 0, "id": 1, "name": 1, "salary_type": 1, "base_salary": 1})
    if not staff:
        raise HTTPException(404, "Staff nahi mila (ya aapki site ka nahi)")
    if staff.get("salary_type") != "daily":
        raise HTTPException(400, "Haazri sirf Daily staff ki lagti hai")
    slip = await live_slip(cid, staff_id, month)
    if closed(slip):
        raise HTTPException(409, CLOSED)
    from salary_bank_files import held
    if slip and (await held(cid, [slip["id"]])):
        raise HTTPException(409, "Is mahine ki slip bank file me hai — wait. File par 'Bank ne pay kiya', 'Fail' ya 'Cancel file' ke baad haazri badlegi.")
    key = str(day)
    now = datetime.now(timezone.utc).isoformat()
    before = (await marks_of(cid, staff_id, month)).get(key)
    if (before or "") == value:
        return {"staff_id": staff_id, "month": month, "day": day, "mark": value or None, "changed": False}
    change = {"$set": {f"marks.{key}": value}} if value else {"$unset": {f"marks.{key}": ""}}
    change.setdefault("$set", {}).update({"updated_at": now, "updated_by": user["id"], "updated_by_name": user.get("name", "")})
    change["$setOnInsert"] = {"id": str(uuid.uuid4()), "company_id": cid, "staff_id": staff_id, "staff_name": staff["name"], "month": month, "created_at": now}
    await db.salary_haazri.update_one({"company_id": cid, "staff_id": staff_id, "month": month}, change, upsert=True)
    doc = await db.salary_haazri.find_one({"company_id": cid, "staff_id": staff_id, "month": month}, {"_id": 0, "id": 1, "marks": 1})
    await create_audit_log(cid, "salary_haazri", doc["id"], "update", user["id"], user.get("name", ""),
                           before_data={"staff": staff["name"], "date": f"{month}-{day:02d}", "mark": before or None},
                           after_data={"staff": staff["name"], "date": f"{month}-{day:02d}", "mark": value or None})
    return {"staff_id": staff_id, "month": month, "day": day, "mark": value or None, "changed": True, **tally(doc.get("marks"), staff.get("base_salary"))}


async def history(user: dict, staff_id: str, month: str) -> dict:
    """Every change of one staff member's month, newest first: who, when, from what to what."""
    month_of(month)
    cid = user["company_id"]
    staff = await db.salary_staff.find_one({"company_id": cid, "id": staff_id, **salary_scope(user, field="site_allocations")}, {"_id": 0, "id": 1, "name": 1})
    if not staff:
        raise HTTPException(404, "Staff nahi mila (ya aapki site ka nahi)")
    doc = await db.salary_haazri.find_one({"company_id": cid, "staff_id": staff_id, "month": month}, {"_id": 0, "id": 1})
    if not doc:
        return {"staff": staff["name"], "month": month, "changes": []}
    rows = await db.audit_logs.find({"company_id": cid, "entity_type": "salary_haazri", "entity_id": doc["id"]},
                                    {"_id": 0, "user_name": 1, "created_at": 1, "timestamp": 1, "before_data": 1, "after_data": 1}).sort("created_at", -1).to_list(500)
    return {"staff": staff["name"], "month": month,
            "changes": [{"by": r.get("user_name"), "at": r.get("created_at") or r.get("timestamp"), "date": (r.get("after_data") or {}).get("date"),
                         "from": (r.get("before_data") or {}).get("mark"), "to": (r.get("after_data") or {}).get("mark")} for r in rows]}
