"""Employee tracking: working time on the website per day and per screen, and who checked what.
Tracking rows are not business entries, so they bypass the save journal and the audit trail."""
import re
from datetime import datetime, timezone, timedelta, date, time
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from pymongo.errors import DuplicateKeyError

from deps import raw_db, get_current_user
from employee_activity import edit_counts, edit_list, photo_counts, photo_list

router = APIRouter(prefix="/api/employee-tracking", tags=["Employee Tracking"])

IST = timezone(timedelta(hours=5, minutes=30))
IDLE_MINUTES = 3                  # no click or typing for this long: the clock stops (owner rule)
DAY_TARGET_SECONDS = 7 * 3600     # less than this on a working day: red alert
MAX_BEAT_SECONDS = 90
MAX_RANGE_DAYS = 92
REPORT_VERSION = 3               # saved daily copies carry edits + photos (v3: personal screen settings are not edits)
ID_PART = re.compile(r"^([0-9a-f]{8}-[0-9a-f-]{20,}|\d+|(?=.*\d)[A-Za-z0-9_-]{16,})$")
_indexed = False


def screen_of(path: str) -> str:
    """/bills/3f2a.../edit -> /bills/:id/edit, so one screen is one line whatever record was open."""
    parts = [p for p in (path or "/").split("?")[0].split("#")[0].split("/") if p][:6]
    return "/" + "/".join(":id" if ID_PART.match(p) else p[:40] for p in parts)


# Screen path prefix -> main section (the same names the access screen uses). First match wins.
SECTION_RULES = (
    ("/dashboard", "Dashboard"), ("/challans", "Challans"), ("/bills", "Bills"), ("/payments", "Payments"), ("/outstanding/payables", "Payments"),
    ("/receipts", "Receipts & Income"), ("/other-income", "Receipts & Income"), ("/outstanding", "Receipts & Income"),
    ("/expenses", "Expenses & Daily Kharch"), ("/other-expenses", "Expenses & Daily Kharch"), ("/roznamcha", "Expenses & Daily Kharch"),
    ("/inventory", "Stock & Transfers"), ("/site-transfers", "Stock & Transfers"), ("/salary", "Salary & Advances"), ("/advances", "Salary & Advances"),
    ("/loans", "Loans"), ("/fd", "FD & BG"), ("/bg", "FD & BG"), ("/reports/fd-bg", "FD & BG"), ("/p2", "P2"), ("/pc", "PC (Govt Officers)"), ("/checking", "Checking"),
    ("/category-kharch-report", "Expenses & Daily Kharch"),
    ("/reports", "Reports & Insights"), ("/insights", "Reports & Insights"), ("/company-report", "Reports & Insights"), ("/ledgers", "Reports & Insights"),
    ("/market-rates", "Reports & Insights"), ("/audit-trail", "Reports & Insights"), ("/work-programme", "Work Programme"), ("/budget", "Budget"),
    ("/settings/masters", "Masters"), ("/settings/items", "Masters"), ("/settings/parties", "Masters"), ("/settings/opening-balances", "Masters"),
    ("/settings/sites", "Masters"), ("/settings/banks", "Masters"),
)


def section_of(screen: str) -> str:
    return next((name for prefix, name in SECTION_RULES if screen == prefix or screen.startswith(prefix + "/")), "Settings & Access")


def sections_of(screens):
    """Screen rows -> main sections, biggest first. Minutes are rounded only for display; seconds stay exact."""
    total = {}
    for row in screens:
        name = section_of(row["screen"])
        total[name] = total.get(name, 0) + row["seconds"]
    return [{"section": k, "seconds": v, "minutes": round(v / 60)} for k, v in sorted(total.items(), key=lambda kv: -kv[1])]


async def ensure_indexes():
    global _indexed
    if _indexed:
        return
    await raw_db.employee_day_time.create_index([("company_id", 1), ("user_id", 1), ("date", 1)], unique=True, name="employee_day")
    await raw_db.employee_day_time.create_index([("company_id", 1), ("date", 1)], name="employee_day_range")
    await raw_db.employee_screen_time.create_index([("company_id", 1), ("user_id", 1), ("date", 1), ("screen", 1)], unique=True, name="employee_screen")
    await raw_db.employee_screen_time.create_index([("company_id", 1), ("date", 1)], name="employee_screen_range")
    await raw_db.uploaded_files.create_index([("company_id", 1), ("uploaded_at", 1)], name="docs_uploaded_at")
    await raw_db.uploaded_files.create_index([("company_id", 1), ("deleted_at", 1)], name="docs_deleted_at", sparse=True)
    _indexed = True


class ScreenBeat(BaseModel):
    screen: str = Field(max_length=300)
    seconds: float = Field(ge=0, le=600, allow_inf_nan=False)


class Heartbeat(BaseModel):
    screens: list[ScreenBeat] = Field(min_length=1, max_length=20)


@router.post("/heartbeat")
async def heartbeat(req: Heartbeat, user: dict = Depends(get_current_user)):
    """The browser reports the working seconds it counted since its last report."""
    if user.get("is_ceo") or user.get("is_owner") or not user.get("company_id"):
        return {"counted": 0}
    await ensure_indexes()
    now = datetime.now(timezone.utc)
    stamp = now.timestamp()
    key = {"company_id": user["company_id"], "user_id": user["id"], "date": now.astimezone(IST).date().isoformat()}
    last = await raw_db.employee_day_time.find_one(key, {"_id": 0, "last_beat_ts": 1})
    reported = sum(s.seconds for s in req.screens)
    # Never more than the clock time since the last report: two open tabs cannot double a person's time.
    allowed = min(reported, MAX_BEAT_SECONDS, stamp - last["last_beat_ts"] + 2 if last else MAX_BEAT_SECONDS)
    if allowed < 1:
        return {"counted": 0}
    share = allowed / reported
    # Conditional on the stamp just read: two tabs reporting at the same instant are never both counted.
    guard = {**key, "last_beat_ts": last.get("last_beat_ts")} if last else {**key, "last_beat_ts": {"$exists": False}}
    try:
        done = await raw_db.employee_day_time.update_one(guard, {
            "$inc": {"seconds": allowed}, "$set": {"last_seen": now.isoformat(), "last_beat_ts": stamp},
            "$setOnInsert": {"first_seen": now.isoformat()}}, upsert=not last)
    except DuplicateKeyError:
        return {"counted": 0}
    if last and not done.modified_count:
        return {"counted": 0}
    for beat in req.screens:
        if beat.seconds > 0:
            await raw_db.employee_screen_time.update_one({**key, "screen": screen_of(beat.screen)},
                                                         {"$inc": {"seconds": beat.seconds * share}}, upsert=True)
    return {"counted": round(allowed)}


def parse_day(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        raise HTTPException(400, "Dates must be YYYY-MM-DD")


def utc_bounds(start: date, end: date):
    """UTC instants of the first and the after-last moment of an IST date range."""
    first = datetime.combine(start, time.min, IST).astimezone(timezone.utc).isoformat()
    after = datetime.combine(end + timedelta(days=1), time.min, IST).astimezone(timezone.utc).isoformat()
    return first, after


def ist_day(stamp: str) -> str:
    try:
        return datetime.fromisoformat(stamp).astimezone(IST).date().isoformat()
    except (TypeError, ValueError):
        return ""


async def checking_actions(company_id, start: date, end: date, user_id=None):
    """Every checking decision of the period: Checking screen (bills, challans, payments...) and Roznamcha."""
    first, after = utc_bounds(start, end)
    who = {"operator_id": user_id} if user_id else {}
    rows = await raw_db.verification_audit.find(
        {"company_id": company_id, **who, "created_at": {"$gte": first, "$lt": after}},
        {"_id": 0, "operator_id": 1, "module": 1, "entity_id": 1, "action": 1, "result": 1, "time_spent_seconds": 1, "comment": 1, "created_at": 1},
    ).sort("created_at", 1).to_list(50000)
    actions = [{"user_id": r.get("operator_id"), "module": r.get("module") or "", "entity_id": r.get("entity_id"),
                "action": r.get("action") or "", "result": r.get("result") or "", "seconds_spent": r.get("time_spent_seconds"),
                "comment": r.get("comment") or "", "at": r.get("created_at")} for r in rows]
    who = {"checked_by": user_id} if user_id else {"checked_by": {"$ne": None}}
    wallet = await raw_db.roznamcha_expenses.find(
        {"company_id": company_id, **who, "checked_at": {"$gte": first, "$lt": after}},
        {"_id": 0, "id": 1, "checked_by": 1, "checked_status": 1, "checked_at": 1, "amount": 1, "purpose": 1},
    ).sort("checked_at", 1).to_list(50000)
    actions += [{"user_id": r.get("checked_by"), "module": "roznamcha", "entity_id": r.get("id"), "action": r.get("checked_status") or "checked",
                 "result": "success", "seconds_spent": None, "comment": r.get("purpose") or "", "at": r.get("checked_at")} for r in wallet]
    return sorted(actions, key=lambda a: a["at"] or "")


def day_status(day: date, today: date, seconds: float) -> str:
    if day.weekday() == 6:
        return "sunday"
    if day == today:
        return "live"
    if seconds < 1:
        return "absent"
    return "short" if seconds < DAY_TARGET_SECONDS else "ok"


def period(date_from: str, date_to: str):
    start, end = parse_day(date_from), parse_day(date_to)
    if end < start:
        raise HTTPException(400, "From date cannot be after To date")
    if (end - start).days > MAX_RANGE_DAYS:
        raise HTTPException(400, f"Ek baar mein zyada se zyada {MAX_RANGE_DAYS} din dekhiye")
    today = datetime.now(IST).date()
    return start, min(end, today), today


async def tracked_rows(company_id, start: date, end: date, user_id=None):
    """Day times, screen times, checking / edit / photo counts of the period, keyed by (user, day); and the day tracking began."""
    await ensure_indexes()
    lo, hi = utc_bounds(start, end)
    edits, photos = await edit_counts(company_id, lo, hi, user_id), await photo_counts(company_id, lo, hi, user_id)
    first = await raw_db.employee_day_time.find({"company_id": company_id}, {"_id": 0, "date": 1}).sort("date", 1).limit(1).to_list(1)
    span = {"company_id": company_id, **({"user_id": user_id} if user_id else {}), "date": {"$gte": start.isoformat(), "$lte": end.isoformat()}}
    times = {(r["user_id"], r["date"]): r for r in await raw_db.employee_day_time.find(span, {"_id": 0}).to_list(200000)}
    screens = {}
    for row in await raw_db.employee_screen_time.find(span, {"_id": 0, "user_id": 1, "date": 1, "screen": 1, "seconds": 1}).to_list(500000):
        screens.setdefault((row["user_id"], row["date"]), []).append({"screen": row["screen"], "seconds": round(row["seconds"])})
    checks = {}
    for action in await checking_actions(company_id, start, end, user_id):
        by_module = checks.setdefault((action["user_id"], ist_day(action["at"])), {})
        by_module[action["module"]] = by_module.get(action["module"], 0) + 1
    return (first[0]["date"] if first else None), times, screens, {"checks": checks, "edits": edits, "photos": photos}


def person_report(person, designation, start, end, today, started, times, screens, counts):
    checks = counts["checks"]
    joined = ist_day(person.get("approved_at") or person.get("created_at") or "")
    begins = max(started or "9999", joined)   # no alert before tracking began or before the person joined
    days, total, counted = [], 0.0, 0.0
    tally = {"ok": 0, "short": 0, "absent": 0}
    day = end
    while day >= start and day.isoformat() >= begins:
        key = (person["id"], day.isoformat())
        row = times.get(key, {})
        seconds = round(row.get("seconds", 0))
        status = day_status(day, today, seconds)
        total += seconds
        if status in tally:
            tally[status] += 1
            counted += seconds
        day_checks = checks.get(key, {})
        days.append({"date": day.isoformat(), "weekday": day.strftime("%a"), "seconds": seconds, "status": status,
                     "alert": status in ("short", "absent"), "first_seen": row.get("first_seen"), "last_seen": row.get("last_seen"),
                     "screens": sorted(({**s, "section": section_of(s["screen"])} for s in screens.get(key, [])), key=lambda s: -s["seconds"]),
                     "sections": sections_of(screens.get(key, [])),
                     "checks": sum(day_checks.values()), "checks_by_module": day_checks,
                     "edits": counts["edits"].get(key, 0), "photos": counts["photos"].get(key, 0)})
        day -= timedelta(days=1)
    working = sum(tally.values())
    return {"user_id": person["id"], "name": person.get("name", ""), "phone": person.get("phone", ""), "designation": designation,
            "total_seconds": round(total), "working_days": working, "present_days": tally["ok"] + tally["short"],
            "absent_days": tally["absent"], "short_days": tally["short"], "alert_days": tally["short"] + tally["absent"],
            "avg_seconds": round(counted / working) if working else 0,
            "today_seconds": next((d["seconds"] for d in days if d["date"] == today.isoformat()), None),
            "checks": sum(d["checks"] for d in days), "edits": sum(d["edits"] for d in days),
            "photos": sum(d["photos"] for d in days), "days": days,
            "sections": _merge_sections(days)}


def _merge_sections(days):
    total = {}
    for d in days:
        for s in d["sections"]:
            total[s["section"]] = total.get(s["section"], 0) + s["seconds"]
    return [{"section": k, "seconds": v, "minutes": round(v / 60)} for k, v in sorted(total.items(), key=lambda kv: -kv[1])]


async def build_daily(company_id, day: date):
    """One day's report of every employee: first seen, last seen, total, minutes per main section, checks, red line."""
    today = datetime.now(IST).date()
    people = await raw_db.users.find({"company_id": company_id, "status": "approved", "is_owner": {"$ne": True}},
                                     {"_id": 0, "id": 1, "name": 1, "phone": 1, "designation_id": 1, "created_at": 1, "approved_at": 1}).sort("name", 1).to_list(5000)
    designations = {d["id"]: d.get("name", "") for d in await raw_db.designations.find({"company_id": company_id}, {"_id": 0, "id": 1, "name": 1}).to_list(1000)}
    started, times, screens, checks = await tracked_rows(company_id, day, day)
    rows = []
    for person in people:
        report = person_report(person, designations.get(person.get("designation_id"), ""), day, day, today, started, times, screens, checks)
        if report["days"]:
            rows.append({k: report[k] for k in ("user_id", "name", "phone", "designation")} | report["days"][0])
    rows.sort(key=lambda r: (not r["alert"], -r["seconds"], r["name"].lower()))
    return {"date": day.isoformat(), "weekday": day.strftime("%A"), "target_seconds": DAY_TARGET_SECONDS, "employees": rows,
            "version": REPORT_VERSION,
            "totals": {"employees": len(rows), "alerts": sum(r["alert"] for r in rows), "seconds": sum(r["seconds"] for r in rows),
                       "checks": sum(r["checks"] for r in rows), "edits": sum(r["edits"] for r in rows), "photos": sum(r["photos"] for r in rows)}}


async def save_daily(company_id, day: date):
    report = await build_daily(company_id, day)
    report["generated_at"] = datetime.now(timezone.utc).isoformat()
    await raw_db.employee_daily_reports.update_one({"company_id": company_id, "date": report["date"]}, {"$set": {**report, "company_id": company_id}}, upsert=True)
    return report


async def run_daily_reports(run_id=None):
    """Nightly: yesterday's report of every company is made and kept, without anyone opening a screen."""
    day = datetime.now(IST).date() - timedelta(days=1)
    for company_id in await raw_db.employee_day_time.distinct("company_id"):
        await save_daily(company_id, day)


@router.get("/daily")
async def daily_report(day: str, user: dict = Depends(get_current_user)):
    """Roz ki report. A past day opens from the saved copy (made at night); today is live."""
    on, today = parse_day(day), datetime.now(IST).date()
    if on > today:
        raise HTTPException(400, "Aane wale din ki report nahi hoti")
    if on == today:
        return {**await build_daily(user["company_id"], on), "live": True, "generated_at": None}
    saved = await raw_db.employee_daily_reports.find_one({"company_id": user["company_id"], "date": on.isoformat()}, {"_id": 0, "company_id": 0})
    if not saved or saved.get("version") != REPORT_VERSION:   # copies made before edits/photos were counted are rebuilt once
        saved = await save_daily(user["company_id"], on)
    return {**saved, "live": False}


@router.get("/me")
async def my_tracking(date_from: str, date_to: str, user: dict = Depends(get_current_user)):
    """Apna samay: the signed-in employee's own working time, day by day. Nobody else's."""
    start, end, today = period(date_from, date_to)
    tracked = bool(user.get("company_id")) and not user.get("is_owner") and not user.get("is_ceo")
    reply = {"date_from": start.isoformat(), "date_to": end.isoformat(), "today": today.isoformat(), "tracked": tracked,
             "target_seconds": DAY_TARGET_SECONDS, "idle_minutes": IDLE_MINUTES, "tracking_started_on": None, "employee": None}
    if not tracked:
        return reply
    company_id = user["company_id"]
    person = await raw_db.users.find_one({"company_id": company_id, "id": user["id"]},
                                         {"_id": 0, "id": 1, "name": 1, "phone": 1, "designation_id": 1, "created_at": 1, "approved_at": 1})
    if not person:
        return reply
    designation = await raw_db.designations.find_one({"company_id": company_id, "id": person.get("designation_id")}, {"_id": 0, "name": 1})
    started, times, screens, checks = await tracked_rows(company_id, start, end, user["id"])
    return {**reply, "tracking_started_on": started,
            "employee": person_report(person, (designation or {}).get("name", ""), start, end, today, started, times, screens, checks)}


@router.get("/summary")
async def tracking_summary(date_from: str, date_to: str, user: dict = Depends(get_current_user)):
    """Per employee, per day: working time, screens, checking decisions, and the under-7-hours alert."""
    company_id = user["company_id"]
    start, end, today = period(date_from, date_to)
    people = await raw_db.users.find(
        {"company_id": company_id, "status": "approved", "is_owner": {"$ne": True}},
        {"_id": 0, "id": 1, "name": 1, "phone": 1, "designation_id": 1, "created_at": 1, "approved_at": 1},
    ).sort("name", 1).to_list(5000)
    designations = {d["id"]: d.get("name", "") for d in await raw_db.designations.find(
        {"company_id": company_id}, {"_id": 0, "id": 1, "name": 1}).to_list(1000)}
    started, times, screens, checks = await tracked_rows(company_id, start, end)
    employees = [person_report(person, designations.get(person.get("designation_id"), ""), start, end, today, started, times, screens, checks)
                 for person in people]
    employees.sort(key=lambda e: (-e["alert_days"], e["name"].lower()))
    return {"date_from": start.isoformat(), "date_to": end.isoformat(), "today": today.isoformat(),
            "target_seconds": DAY_TARGET_SECONDS, "idle_minutes": IDLE_MINUTES, "tracking_started_on": started,
            "employees": employees,
            "totals": {"employees": len(employees), "alert_days": sum(e["alert_days"] for e in employees),
                       "absent_days": sum(e["absent_days"] for e in employees), "short_days": sum(e["short_days"] for e in employees),
                       "employees_with_alert": sum(1 for e in employees if e["alert_days"]),
                       "checks": sum(e["checks"] for e in employees), "edits": sum(e["edits"] for e in employees),
                       "photos": sum(e["photos"] for e in employees)}}


@router.get("/checks")
async def tracking_checks(user_id: str, day: str, user: dict = Depends(get_current_user)):
    """Kisne kya check kiya: every checking decision of one employee on one day."""
    on = parse_day(day)
    actions = await checking_actions(user["company_id"], on, on, user_id)
    return {"user_id": user_id, "date": on.isoformat(), "checks": actions}


@router.get("/activity")
async def tracking_activity(user_id: str, day: str, user: dict = Depends(get_current_user)):
    """Kisne kya badla aur kaunsi photo lagayi/hatayi: one employee, one day. Team viewers see anyone; others only themselves."""
    team = user.get("is_super_admin") or "admin.employee_tracking.view" in user.get("permission_keys", [])
    if user_id != user["id"] and not team:
        raise HTTPException(403, "Sirf apna kaam dekh sakte hain")
    on = parse_day(day)
    first, after = utc_bounds(on, on)
    edits = await edit_list(user["company_id"], first, after, user_id)
    photos = await photo_list(user["company_id"], first, after, user_id)
    return {"user_id": user_id, "date": on.isoformat(), "edits": edits, "photos": photos}
