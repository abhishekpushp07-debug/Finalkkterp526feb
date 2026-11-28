"""Employee tracking: working time on the website per day and per screen, and who checked what.
Tracking rows are not business entries, so they bypass the save journal and the audit trail."""
import asyncio
import re
from datetime import datetime, timezone, timedelta, date, time
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from pymongo.errors import DuplicateKeyError

from deps import raw_db, get_current_user
from employee_activity import edit_list, mistake_counts, open_mistakes, open_pending, photo_counts, photo_list, save_counts

router = APIRouter(prefix="/api/employee-tracking", tags=["Employee Tracking"])

IST = timezone(timedelta(hours=5, minutes=30))
IDLE_MINUTES = 3                  # no click or typing for this long: the clock stops (owner rule)
DAY_TARGET_SECONDS = 7 * 3600     # less than this on a working day: red alert
MAX_BEAT_SECONDS = 90
MAX_RANGE_DAYS = 366              # one full financial year at a time
DETAIL_RANGE_DAYS = 92            # a longer period comes without each day's screen list; a day's screens are read when that day is opened
IDLE_SECONDS = IDLE_MINUTES * 60
BREAK_MINUTES = 5                 # an inactive spell longer than this is a break (owner rule 2026-11-22)
BREAK_SECONDS = BREAK_MINUTES * 60
NEW_SPAN_BACKFILL = 300           # a new stretch of work cannot begin earlier than this before its first report
MAX_SPANS = 400
REPORT_VERSION = 5               # v5: break = inactive over 5 minutes, sites worked on, first / last entry time, waiting in Checking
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
    ("/settings/sites", "Masters"), ("/settings/banks", "Masters"), ("/drive", "Company Drive"),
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


class SpanBeat(BaseModel):
    start_ago: float = Field(ge=0, le=90000, allow_inf_nan=False)
    end_ago: float = Field(ge=0, le=90000, allow_inf_nan=False)


class Heartbeat(BaseModel):
    screens: list[ScreenBeat] = Field(min_length=1, max_length=20)
    spans: list[SpanBeat] = Field(default_factory=list, max_length=20)


def join_spans(old, fresh, stamp, day_start):
    """The day's stretches of continuous work, [start, end] in epoch seconds.
    A reported stretch joins the last one unless 3 idle minutes or more lie between them: that gap is a break."""
    spans = [list(s) for s in old or []]
    for beat in sorted(fresh, key=lambda b: -b.start_ago):
        start, end = max(day_start, stamp - beat.start_ago), min(stamp, stamp - beat.end_ago)
        if spans and start - spans[-1][1] < IDLE_SECONDS:
            spans[-1][1] = max(spans[-1][1], end)
            continue
        start = max(start, stamp - NEW_SPAN_BACKFILL)
        if end >= start:
            spans.append([start, end])
    return [[round(a), round(b)] for a, b in spans[-MAX_SPANS:]]


@router.post("/heartbeat")
async def heartbeat(req: Heartbeat, user: dict = Depends(get_current_user)):
    """The browser reports the working seconds it counted since its last report."""
    if user.get("is_ceo") or user.get("is_owner") or not user.get("company_id"):
        return {"counted": 0}
    await ensure_indexes()
    now = datetime.now(timezone.utc)
    stamp = now.timestamp()
    key = {"company_id": user["company_id"], "user_id": user["id"], "date": now.astimezone(IST).date().isoformat()}
    last = await raw_db.employee_day_time.find_one(key, {"_id": 0, "last_beat_ts": 1, "spans": 1})
    reported = sum(s.seconds for s in req.screens)
    # Never more than the clock time since the last report: two open tabs cannot double a person's time.
    allowed = min(reported, MAX_BEAT_SECONDS, stamp - last["last_beat_ts"] + 2 if last else MAX_BEAT_SECONDS)
    if allowed < 1:
        return {"counted": 0}
    share = allowed / reported
    # Conditional on the stamp just read: two tabs reporting at the same instant are never both counted.
    guard = {**key, "last_beat_ts": last.get("last_beat_ts")} if last else {**key, "last_beat_ts": {"$exists": False}}
    # A browser that sends no stretches (an old open tab) still gives one: the seconds it just reported.
    day_start = datetime.combine(now.astimezone(IST).date(), time.min, IST).timestamp()
    spans = join_spans((last or {}).get("spans"), req.spans or [SpanBeat(start_ago=allowed, end_ago=0)], stamp, day_start)
    try:
        done = await raw_db.employee_day_time.update_one(guard, {
            "$inc": {"seconds": allowed}, "$set": {"last_seen": now.isoformat(), "last_beat_ts": stamp, "spans": spans},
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
    wallet_who = {"checked_by": user_id} if user_id else {"checked_by": {"$ne": None}}
    rows, wallet = await asyncio.gather(
        raw_db.verification_audit.find(
            {"company_id": company_id, **who, "created_at": {"$gte": first, "$lt": after}},
            {"_id": 0, "operator_id": 1, "module": 1, "entity_id": 1, "action": 1, "result": 1, "time_spent_seconds": 1, "comment": 1, "created_at": 1},
        ).sort("created_at", 1).to_list(50000),
        raw_db.roznamcha_expenses.find(
            {"company_id": company_id, **wallet_who, "checked_at": {"$gte": first, "$lt": after}},
            {"_id": 0, "id": 1, "checked_by": 1, "checked_status": 1, "checked_at": 1, "amount": 1, "purpose": 1},
        ).sort("checked_at", 1).to_list(50000))
    actions = [{"user_id": r.get("operator_id"), "module": r.get("module") or "", "entity_id": r.get("entity_id"),
                "action": r.get("action") or "", "result": r.get("result") or "", "seconds_spent": r.get("time_spent_seconds"),
                "comment": r.get("comment") or "", "at": r.get("created_at")} for r in rows]
    actions += [{"user_id": r.get("checked_by"), "module": "roznamcha", "entity_id": r.get("id"), "action": r.get("checked_status") or "checked",
                 "result": "success", "seconds_spent": None, "comment": r.get("purpose") or "", "at": r.get("checked_at")} for r in wallet]
    return sorted(actions, key=lambda a: a["at"] or "")


def day_timeline(row, live: bool, detail: bool):
    """Inactive spells of a day: every gap of 3 idle minutes or more between two stretches of work. A spell over 5 minutes is a break."""
    spans, seconds = row.get("spans"), round(row.get("seconds", 0))
    if not spans:
        # Days before stretches were recorded: only the total gap between first and last seen is known.
        gap = 0
        if row.get("first_seen") and row.get("last_seen"):
            gap = max(0, round((datetime.fromisoformat(row["last_seen"]) - datetime.fromisoformat(row["first_seen"])).total_seconds()) - seconds)
        return {"timeline": False, "idle_count": 0, "idle_seconds": gap, "break_count": 0, "break_seconds": 0, "longest_break_seconds": 0,
                "longest_session_seconds": 0, "idle_now_seconds": 0, "on_break_now": False}
    gaps = [b[0] - a[1] for a, b in zip(spans, spans[1:])]
    breaks = [gap for gap in gaps if gap > BREAK_SECONDS]
    since = datetime.now(timezone.utc).timestamp() - spans[-1][1] if live else 0
    return {"timeline": True, "idle_count": len(gaps), "idle_seconds": sum(gaps), "break_count": len(breaks), "break_seconds": sum(breaks),
            "longest_break_seconds": max(breaks, default=0), "longest_session_seconds": max(e - s for s, e in spans),
            "idle_now_seconds": round(since) if since >= IDLE_SECONDS else 0, "on_break_now": since > BREAK_SECONDS,
            **({"spans": spans} if detail else {})}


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


def stretches(start: date, end: date):
    """A long period as back-to-back stretches of at most a quarter, so no single read grows with the length of the period."""
    while start <= end:
        stop = min(end, start + timedelta(days=DETAIL_RANGE_DAYS - 1))
        yield start, stop
        start = stop + timedelta(days=1)


async def _stretch_rows(company_id, start: date, end: date, user_id, with_screens):
    lo, hi = utc_bounds(start, end)
    span = {"company_id": company_id, **({"user_id": user_id} if user_id else {}), "date": {"$gte": start.isoformat(), "$lte": end.isoformat()}}
    # None of these lists needs another one: all are read together (was one after another).
    return await asyncio.gather(
        save_counts(company_id, lo, hi, user_id), photo_counts(company_id, lo, hi, user_id), mistake_counts(company_id, lo, hi, user_id),
        raw_db.employee_day_time.find(span, {"_id": 0}).to_list(200000),
        raw_db.employee_screen_time.find(span, {"_id": 0, "user_id": 1, "date": 1, "screen": 1, "seconds": 1}).to_list(500000) if with_screens else _nothing(),
        checking_actions(company_id, start, end, user_id))


async def _nothing():
    return []


async def tracked_rows(company_id, start: date, end: date, user_id=None, with_screens=True):
    """Day times, screen times, checking / edit / photo counts of the period, keyed by (user, day); and the day tracking began."""
    await ensure_indexes()
    first, site_rows, *parts = await asyncio.gather(
        raw_db.employee_day_time.find({"company_id": company_id}, {"_id": 0, "date": 1}).sort("date", 1).limit(1).to_list(1),
        raw_db.sites.find({"company_id": company_id}, {"_id": 0, "id": 1, "name": 1}).to_list(5000),
        *(_stretch_rows(company_id, a, b, user_id, with_screens) for a, b in stretches(start, end)))
    saves, photos, mistakes, time_rows, screen_rows, actions = {}, {}, {}, [], [], []
    for part_saves, part_photos, part_mistakes, part_times, part_screens, part_actions in parts:   # stretches never share a day
        saves.update(part_saves)
        photos.update(part_photos)
        mistakes.update(part_mistakes)
        time_rows += part_times
        screen_rows += part_screens
        actions += part_actions
    times = {(r["user_id"], r["date"]): r for r in time_rows}
    screens = {}
    for row in screen_rows:
        screens.setdefault((row["user_id"], row["date"]), []).append({"screen": row["screen"], "seconds": round(row["seconds"])})
    checks = {}
    for action in actions:
        if action["result"] == "blocked":   # a refused try is listed in the day's checks, never counted as a check
            continue
        by_module = checks.setdefault((action["user_id"], ist_day(action["at"])), {})
        by_module[action["module"]] = by_module.get(action["module"], 0) + 1
    sites = {s["id"]: s.get("name") or "" for s in site_rows}
    return (first[0]["date"] if first else None), times, screens, {"checks": checks, "saves": saves, "photos": photos, "mistakes": mistakes, "sites": sites}


SUMMED = ("checks", "edits", "photos", "entries_made", "entries_changed", "masters_changed", "errors_found", "errors_fixed", "idle_count", "idle_seconds",
          "break_count", "break_seconds")


def person_report(person, designation, start, end, today, started, times, screens, counts, detail=False, lean=False):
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
        day_checks, saves, mistakes = checks.get(key, {}), counts["saves"].get(key, {}), counts["mistakes"].get(key, {})
        days.append({"date": day.isoformat(), "weekday": day.strftime("%a"), "seconds": seconds, "status": status,
                     "alert": status in ("short", "absent"), "first_seen": row.get("first_seen"), "last_seen": row.get("last_seen"),
                     "screens": None if lean else sorted(({**s, "section": section_of(s["screen"])} for s in screens.get(key, [])), key=lambda s: -s["seconds"]),
                     "sections": sections_of(screens.get(key, [])),
                     "checks": sum(day_checks.values()), "checks_by_module": day_checks,
                     "edits": saves.get("edits", 0), "photos": counts["photos"].get(key, 0),
                     "entries_made": saves.get("made", 0), "entries_changed": saves.get("changed", 0), "masters_changed": saves.get("masters", 0),
                     "entries_by_type": [{"label": k, "count": v} for k, v in sorted(saves.get("by_type", {}).items(), key=lambda kv: -kv[1])],
                     "errors_found": mistakes.get("found", 0), "errors_fixed": mistakes.get("fixed", 0),
                     "first_entry_at": saves.get("first_entry_at"), "last_entry_at": saves.get("last_entry_at"),
                     "sites_worked": [{"site_id": k, "name": counts["sites"].get(k) or "Site", "count": v}
                                      for k, v in sorted(saves.get("sites", {}).items(), key=lambda kv: -kv[1])],
                     **day_timeline(row, day == today, detail)})
        day -= timedelta(days=1)
    working = sum(tally.values())
    return {"user_id": person["id"], "name": person.get("name", ""), "phone": person.get("phone", ""), "designation": designation,
            "total_seconds": round(total), "working_days": working, "present_days": tally["ok"] + tally["short"],
            "absent_days": tally["absent"], "short_days": tally["short"], "alert_days": tally["short"] + tally["absent"],
            "avg_seconds": round(counted / working) if working else 0,
            "today_seconds": next((d["seconds"] for d in days if d["date"] == today.isoformat()), None),
            **{field: sum(d[field] for d in days) for field in SUMMED}, "entries_by_type": _merge_types(days), "days": days,
            "sections": _merge_sections(days), "sites_worked": _merge_sites(days)}


def _merge_types(days):
    total = {}
    for d in days:
        for t in d["entries_by_type"]:
            total[t["label"]] = total.get(t["label"], 0) + t["count"]
    return [{"label": k, "count": v} for k, v in sorted(total.items(), key=lambda kv: -kv[1])]


def _merge_sites(days):
    total = {}
    for d in days:
        for site in d["sites_worked"]:
            row = total.setdefault(site["site_id"], {**site, "count": 0})
            row["count"] += site["count"]
    return sorted(total.values(), key=lambda r: -r["count"])


def _merge_sections(days):
    total = {}
    for d in days:
        for s in d["sections"]:
            total[s["section"]] = total.get(s["section"], 0) + s["seconds"]
    return [{"section": k, "seconds": v, "minutes": round(v / 60)} for k, v in sorted(total.items(), key=lambda kv: -kv[1])]


async def build_daily(company_id, day: date):
    """One day's report of every employee: time, minutes per main section, entry counts, checking mistakes, inactive spells and breaks, red line."""
    today = datetime.now(IST).date()
    people, designation_rows, (started, times, screens, checks), waiting, pending = await asyncio.gather(
        raw_db.users.find({"company_id": company_id, "status": "approved", "is_owner": {"$ne": True}, "ca_only": {"$ne": True}},
                          {"_id": 0, "id": 1, "name": 1, "phone": 1, "designation_id": 1, "created_at": 1, "approved_at": 1}).sort("name", 1).to_list(5000),
        raw_db.designations.find({"company_id": company_id}, {"_id": 0, "id": 1, "name": 1}).to_list(1000),
        tracked_rows(company_id, day, day), open_mistakes(company_id), open_pending(company_id))
    designations = {d["id"]: d.get("name", "") for d in designation_rows}
    rows = []
    for person in people:
        report = person_report(person, designations.get(person.get("designation_id"), ""), day, day, today, started, times, screens, checks, detail=True)
        if report["days"]:
            rows.append({k: report[k] for k in ("user_id", "name", "phone", "designation")} | report["days"][0]
                        | {"errors_open": waiting.get(person["id"], 0), "checking_pending": pending.get(person["id"], 0)})
    rows.sort(key=lambda r: (not r["alert"], -r["seconds"], r["name"].lower()))
    return {"date": day.isoformat(), "weekday": day.strftime("%A"), "target_seconds": DAY_TARGET_SECONDS, "employees": rows,
            "version": REPORT_VERSION, "idle_minutes": IDLE_MINUTES, "break_minutes": BREAK_MINUTES,
            "totals": {"employees": len(rows), "alerts": sum(r["alert"] for r in rows), "seconds": sum(r["seconds"] for r in rows),
                       **{field: sum(r[field] for r in rows) for field in SUMMED}, "errors_open": sum(r["errors_open"] for r in rows),
                       "checking_pending": sum(r["checking_pending"] for r in rows)}}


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
    lean = (end - start).days > DETAIL_RANGE_DAYS
    tracked = bool(user.get("company_id")) and not user.get("is_owner") and not user.get("is_ceo")
    reply = {"date_from": start.isoformat(), "date_to": end.isoformat(), "today": today.isoformat(), "tracked": tracked, "lean": lean,
             "target_seconds": DAY_TARGET_SECONDS, "idle_minutes": IDLE_MINUTES, "break_minutes": BREAK_MINUTES, "tracking_started_on": None, "employee": None}
    if not tracked:
        return reply
    company_id = user["company_id"]
    person = await raw_db.users.find_one({"company_id": company_id, "id": user["id"]},
                                         {"_id": 0, "id": 1, "name": 1, "phone": 1, "designation_id": 1, "created_at": 1, "approved_at": 1})
    if not person:
        return reply
    designation, (started, times, screens, checks) = await asyncio.gather(
        raw_db.designations.find_one({"company_id": company_id, "id": person.get("designation_id")}, {"_id": 0, "name": 1}),
        tracked_rows(company_id, start, end, user["id"], with_screens=not lean))
    return {**reply, "tracking_started_on": started,
            "employee": person_report(person, (designation or {}).get("name", ""), start, end, today, started, times, screens, checks, lean=lean)}


@router.get("/summary")
async def tracking_summary(date_from: str, date_to: str, user_id: Optional[str] = None, days: Optional[bool] = None,
                           user: dict = Depends(get_current_user)):
    """Per employee, per day: working time, screens, checking decisions, and the under-7-hours alert. `user_id` = that one employee only.
    A long period for the whole team comes as totals only; the days of an employee are read when asked for (`user_id`, or `days=true` for an export)."""
    company_id = user["company_id"]
    start, end, today = period(date_from, date_to)
    lean = (end - start).days > DETAIL_RANGE_DAYS
    people, designation_rows, (started, times, screens, checks) = await asyncio.gather(
        raw_db.users.find(
            {"company_id": company_id, "status": "approved", "is_owner": {"$ne": True}, "ca_only": {"$ne": True}, **({"id": user_id} if user_id else {})},
            {"_id": 0, "id": 1, "name": 1, "phone": 1, "designation_id": 1, "created_at": 1, "approved_at": 1},
        ).sort("name", 1).to_list(5000),
        raw_db.designations.find({"company_id": company_id}, {"_id": 0, "id": 1, "name": 1}).to_list(1000),
        tracked_rows(company_id, start, end, user_id, with_screens=not lean))
    designations = {d["id"]: d.get("name", "") for d in designation_rows}
    employees = [person_report(person, designations.get(person.get("designation_id"), ""), start, end, today, started, times, screens, checks, lean=lean)
                 for person in people]
    employees.sort(key=lambda e: (-e["alert_days"], e["name"].lower()))
    with_days = days if days is not None else bool(user_id) or not lean
    return {"date_from": start.isoformat(), "date_to": end.isoformat(), "today": today.isoformat(), "lean": lean,
            "target_seconds": DAY_TARGET_SECONDS, "idle_minutes": IDLE_MINUTES, "break_minutes": BREAK_MINUTES, "tracking_started_on": started,
            "employees": employees if with_days else [{k: v for k, v in e.items() if k != "days"} for e in employees],
            "totals": {"employees": len(employees), "alert_days": sum(e["alert_days"] for e in employees),
                       "absent_days": sum(e["absent_days"] for e in employees), "short_days": sum(e["short_days"] for e in employees),
                       "employees_with_alert": sum(1 for e in employees if e["alert_days"]),
                       **{field: sum(e[field] for e in employees) for field in SUMMED}}}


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


@router.get("/timeline")
async def tracking_timeline(user_id: str, day: str, user: dict = Depends(get_current_user)):
    """Ek employee ke ek din ke kaam ke hisse aur break. Team viewers see anyone; others only themselves."""
    team = user.get("is_super_admin") or "admin.employee_tracking.view" in user.get("permission_keys", [])
    if user_id != user["id"] and not team:
        raise HTTPException(403, "Sirf apna samay dekh sakte hain")
    on = parse_day(day)
    row = await raw_db.employee_day_time.find_one({"company_id": user["company_id"], "user_id": user_id, "date": on.isoformat()}, {"_id": 0}) or {}
    return {"user_id": user_id, "date": on.isoformat(), "seconds": round(row.get("seconds", 0)),
            **day_timeline(row, on == datetime.now(IST).date(), True)}
