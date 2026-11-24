"""Mahine ka score: one number out of 100 per employee, made only from what the tracker and Checking already record."""
from datetime import date, datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException

from deps import get_current_user, raw_db
from routers.employee_tracking import DAY_TARGET_SECONDS, IST, person_report, tracked_rows, utc_bounds

router = APIRouter(prefix="/api/employee-tracking", tags=["Employee Score"])
CHANGE_PENALTY, MAX_PENALTY = 2, 10
RULE = [
    {"key": "time", "label": "Samay", "max": 40, "how": "Kaam ke din ka average samay ÷ 7 ghante (7 ghante ya zyada = poore 40)"},
    {"key": "attendance", "label": "Haziri", "max": 20, "how": "Jitne kaam ke din app par kaam kiya ÷ kul kaam ke din (Sunday chhutti)"},
    {"key": "accuracy", "label": "Sahi kaam", "max": 30, "how": "Checking me jitni entries reject / flag hui, utne number kate (galti ÷ kul entries aur checks)"},
    {"key": "fixing", "label": "Galti sudhaar", "max": 10, "how": "Pakdi gayi galtiyon me se kitni sudhaari (koi galti nahi = poore 10)"},
    {"key": "penalty", "label": "Checked entry badli", "max": -MAX_PENALTY, "how": f"Check ho chuki entry badalne par har baar -{CHANGE_PENALTY} (zyada se zyada -{MAX_PENALTY})"},
]
GRADES = ((85, "Bahut badhiya", "green"), (70, "Accha", "teal"), (50, "Theek-thaak", "amber"), (0, "Kamzor", "red"))


def score_of(report, checked_changes=0):
    facts = {k: report[k] for k in ("working_days", "present_days", "absent_days", "short_days", "avg_seconds", "total_seconds", "entries_made",
                                    "entries_changed", "checks", "errors_found", "errors_fixed", "break_seconds")} | {"checked_changes": checked_changes}
    working = report["working_days"]
    if not working:
        return {"score": None, "grade": None, "tone": "slate", "parts": {}, "facts": facts, "note": "Is mahine abhi koi poora kaam ka din nahi hua"}
    work, found = report["entries_made"] + report["entries_changed"] + report["checks"], report["errors_found"]
    parts = {"time": round(40 * min(1, report["avg_seconds"] / DAY_TARGET_SECONDS), 1), "attendance": round(20 * report["present_days"] / working, 1),
             "penalty": -min(MAX_PENALTY, CHANGE_PENALTY * checked_changes)}
    note = None
    if work or found:
        parts["accuracy"] = round(30 * (1 - min(1, found / max(work, 1))), 1)
        parts["fixing"] = round(10 * min(1, report["errors_fixed"] / found), 1) if found else 10.0
        total = parts["time"] + parts["attendance"] + parts["accuracy"] + parts["fixing"]
    else:
        # No entry and no check in the month: only time and attendance can be judged, scaled to 100.
        parts["accuracy"] = parts["fixing"] = None
        total = (parts["time"] + parts["attendance"]) / 60 * 100
        note = "Koi entry ya check nahi: score sirf samay aur haziri se bana"
    score = max(0, min(100, round(total + parts["penalty"])))
    _, grade, tone = next(g for g in GRADES if score >= g[0])
    return {"score": score, "grade": grade, "tone": tone, "parts": parts, "facts": facts, "note": note}


async def team_scores(company_id, start: date, end: date, today: date, user_id=None):
    people = await raw_db.users.find({"company_id": company_id, "status": "approved", "is_owner": {"$ne": True}, "ca_only": {"$ne": True}, **({"id": user_id} if user_id else {})},
                                     {"_id": 0, "id": 1, "name": 1, "phone": 1, "designation_id": 1, "created_at": 1, "approved_at": 1}).sort("name", 1).to_list(5000)
    if not people:
        return []
    designations = {d["id"]: d.get("name", "") for d in await raw_db.designations.find({"company_id": company_id}, {"_id": 0, "id": 1, "name": 1}).to_list(1000)}
    started, times, screens, counts = await tracked_rows(company_id, start, end, user_id)
    first, after = utc_bounds(start, end)
    changed = {r["_id"]: r["n"] for r in await raw_db.owner_alerts.aggregate([
        {"$match": {"company_id": company_id, "created_at": {"$gte": first, "$lt": after}}}, {"$group": {"_id": "$user_id", "n": {"$sum": 1}}}]).to_list(None)}
    rows = []
    for person in people:
        report = person_report(person, designations.get(person.get("designation_id"), ""), start, end, today, started, times, screens, counts)
        rows.append({"user_id": person["id"], "name": person.get("name", ""), "phone": person.get("phone", ""), "designation": report["designation"],
                     **score_of(report, changed.get(person["id"], 0))})
    return rows


@router.get("/score")
async def month_score(month: str, user: dict = Depends(get_current_user)):
    """Owner rule 2026-11-23: every signed-in person sees everyone's score."""
    try:
        first = date.fromisoformat(f"{month}-01")
    except ValueError:
        raise HTTPException(400, "Mahina YYYY-MM me dijiye") from None
    today = datetime.now(IST).date()
    if first > today:
        raise HTTPException(400, "Aane wale mahine ka score nahi hota")
    end = min((first.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1), today)
    rows = await team_scores(user["company_id"], first, end, today)
    rows.sort(key=lambda r: (r["score"] is None, -(r["score"] or 0), r["name"].lower()))
    scored = [r["score"] for r in rows if r["score"] is not None]
    return {"month": month, "date_from": first.isoformat(), "date_to": end.isoformat(), "team": True, "me": user["id"], "rule": RULE, "employees": rows,
            "average": round(sum(scored) / len(scored)) if scored else None}


WEEKS_SHOWN = 12


@router.get("/weekly-report")
async def weekly_report(week: Optional[str] = None, user: dict = Depends(get_current_user)):
    """The Monday team report inside the app: the same rows the Monday mail carries, for any of the last weeks (Monday to Sunday)."""
    today = datetime.now(IST).date()
    this_monday = today - timedelta(days=today.weekday())
    try:
        start = date.fromisoformat(week) if week else this_monday - timedelta(days=7)
    except ValueError:
        raise HTTPException(400, "Hafta YYYY-MM-DD (Monday) me dijiye") from None
    if start.weekday() != 0 or start > this_monday:
        raise HTTPException(400, "Hafta Monday se shuru hota hai aur aane wala nahi ho sakta")
    cid, running = user["company_id"], start == this_monday
    end = min(start + timedelta(days=6), today)
    rows = await team_scores(cid, start, end, today)
    rows.sort(key=lambda r: (r["score"] is None, r["score"] or 0, r["name"].lower()))   # jinhe dhyan chahiye woh sabse upar, mail jaisa
    facts = [r["facts"] for r in rows]
    mail = await raw_db.owner_mail_log.find_one({"_id": f"team_report:{cid}:{start.isoformat()}"}, {"_id": 0, "to": 1, "status": 1, "error": 1, "at": 1})
    settings = await raw_db.owner_alert_settings.find_one({"company_id": cid}, {"_id": 0, "email": 1, "monday_report": 1}) or {}
    weeks = [{"start": (this_monday - timedelta(days=7 * i)).isoformat(), "end": (this_monday - timedelta(days=7 * i - 6)).isoformat(), "running": i == 0}
             for i in range(WEEKS_SHOWN + 1)]
    return {"week_start": start.isoformat(), "week_end": end.isoformat(), "running": running, "weeks": weeks, "employees": rows,
            "totals": {"employees": len(rows), "alert_days": sum(f["short_days"] + f["absent_days"] for f in facts),
                       "errors_found": sum(f["errors_found"] for f in facts), "errors_fixed": sum(f["errors_fixed"] for f in facts),
                       "checked_changes": sum(f["checked_changes"] for f in facts), "entries": sum(f["entries_made"] + f["entries_changed"] for f in facts)},
            "mail": mail, "email": settings.get("email"), "mail_on": settings.get("monday_report", True), "schedule": "Har Monday subah 8:00 baje (IST)"}
