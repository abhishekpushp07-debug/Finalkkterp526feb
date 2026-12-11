"""Salary plan 11 Dec, Pocket 3: last month's slip for every active staff member who has none yet. Made on the 1st night inside the 2:30 AM
night job (no new schedule, no cost) or by the Salary home "Abhi banaiye" button. A month is made once per staff member: an existing slip
of that month (a cancelled one too) is never made again by itself, and a unique key stops two doors making the same slip."""
from datetime import date, datetime, timedelta

from fastapi import HTTPException
from pymongo.errors import DuplicateKeyError

from backup_service import IST
from deps import db, raw_db
from payroll_recoveries import period_end

FIRST_NIGHT_MONTH = "2027-01"   # Live: the first automatic run is 1 Feb 2027 (January); earlier months only by the button
BUTTON_LIMIT = 100              # same batch size as Payroll Run; the button says how many are left
SYSTEM = {"id": "system", "name": "Apne aap (monthly salary)", "is_owner": True, "assigned_site_ids": []}


def previous_month(day: date) -> str:
    return (day.replace(day=1) - timedelta(days=1)).strftime("%Y-%m")


def label(month: str) -> str:
    return date.fromisoformat(month + "-01").strftime("%b %Y")


def ist_today() -> date:
    return datetime.now(IST).date()


def _joined_by(staff: dict, end: str) -> bool:
    """Joined on or before the month's last day (joining date, else the day the staff record was made)."""
    joined = staff.get("joining_date")
    if not joined and staff.get("created_at"):
        joined = datetime.fromisoformat(staff["created_at"].replace("Z", "+00:00")).astimezone(IST).date().isoformat()
    return not joined or joined[:10] <= end


def checked_month(month: str | None) -> str:
    month = month or previous_month(ist_today())
    period_end(month)   # YYYY-MM or 400
    if month > previous_month(ist_today()):
        raise HTTPException(400, "Sirf beete hue mahine ki slips banti hain")
    return month


async def missing_staff(cid: str, month: str, scope: dict | None = None) -> list:
    have = set(await db.salary_slips.distinct("staff_id", {"company_id": cid, "month": month}))
    rows = await db.salary_staff.find({"company_id": cid, "record_type": "staff_master", "status": "active", **(scope or {})},
                                      {"_id": 0}).sort("name", 1).to_list(5000)
    end = period_end(month)
    return [s for s in rows if s["id"] not in have and _joined_by(s, end)]


async def make_missing(user: dict, month: str, scope: dict | None = None, limit: int = BUTTON_LIMIT) -> dict:
    """Makes the missing slips (unchecked); one staff member's problem never stops the rest."""
    from access_control.salary_scope import validate_staff_allocations
    from routers.salary_v2 import make_slip
    staff = await missing_staff(user["company_id"], month, scope)
    made, failed = 0, []
    for s in staff[:limit]:
        try:
            await validate_staff_allocations(user, s.get("site_allocations", []))
            await make_slip(user, s, month, {}, {"auto_month": month})
            made += 1
        except DuplicateKeyError:
            continue    # the other door made it a moment ago
        except HTTPException as error:
            failed.append({"staff": s["name"], "reason": str(error.detail)[:200]})
    return {"month": month, "label": label(month), "made": made, "failed": failed, "left": max(0, len(staff) - limit)}


async def run_night(run_id: str | None = None, day: date | None = None) -> int:
    """On the 1st night only: every company's last-month slips, once (the run row keeps the count for the morning mail)."""
    day = day or ist_today()
    month = previous_month(day)
    if day.day != 1 or month < FIRST_NIGHT_MONTH:
        return 0
    total = 0
    async for company in raw_db.companies.find({}, {"_id": 0, "id": 1}):
        key = f"{company['id']}:{month}"
        if await raw_db.salary_auto_runs.find_one({"_id": key}, {"_id": 1}):
            continue
        try:
            result = await make_missing({**SYSTEM, "company_id": company["id"]}, month, limit=5000)
        except Exception as error:  # one company's failure never stops the others
            result = {"made": 0, "failed": [{"staff": "-", "reason": f"{type(error).__name__}: {str(error)[:200]}"}]}
        total += result["made"]
        await raw_db.salary_auto_runs.update_one({"_id": key}, {"$set": {"company_id": company["id"], "month": month, "day": day.isoformat(),
                                                                         "run_id": run_id, "made": result["made"], "failed": result["failed"],
                                                                         "at": datetime.now(IST).isoformat()}}, upsert=True)
    return total


async def mail_lines(cid: str, day: date | None = None) -> list:
    """Morning mail of the 1st: one line with the count the night made (and one red line if some could not be made)."""
    day = day or ist_today()
    month = previous_month(day)
    run = await raw_db.salary_auto_runs.find_one({"_id": f"{cid}:{month}", "day": day.isoformat()}, {"_id": 0, "made": 1, "failed": 1})
    if not run:
        return []
    short = label(month).split()[0]
    lines = [(f"{short} ki {run['made']} slips bani (Salary Slips me, Checking ke liye unchecked).", False)] if run.get("made") else []
    if run.get("failed"):
        lines.append((f"{short} ki {len(run['failed'])} slips nahi ban saki: Salary page par 'Abhi banaiye' dabaiye.", True))
    return lines
