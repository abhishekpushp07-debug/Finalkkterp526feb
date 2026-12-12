"""Salary plan 11 Dec, Pocket 3: last month's slip for every active staff member who has none yet. Made on the 1st night inside the 2:30 AM
night job (no new schedule, no cost) or by the Salary home "Abhi banaiye" button. A month is made once per staff member: an existing slip
of that month (a cancelled one too) is never made again by itself. Plan 12 Dec A1: the night run saves like the button, as company saves of
100 slips each, so the night, the button and Payroll Run wait for each other and never make two slips of one month."""
from datetime import date, datetime, timedelta

from fastapi import HTTPException
from pymongo.errors import DuplicateKeyError

from backup_service import IST
from deps import db, raw_db
from payroll_recoveries import period_end
from supplier_settlement import money

FIRST_NIGHT_MONTH = "2027-01"   # Live: the first automatic run is 1 Feb 2027 (January); earlier months only by the button
BUTTON_LIMIT = 100              # same batch size as Payroll Run; the button says how many are left
SYSTEM = {"id": "system", "name": "Apne aap (monthly salary)", "is_owner": True, "assigned_site_ids": []}
NIGHTS = 3                      # a night that could not finish (a long save held the company, the server stopped) is tried on the next 2 nights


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


async def auto_recovery(cid: str, s: dict, month: str, carry: dict | None = None) -> dict:
    """Plan 12 Dec A3: the staff's saved monthly advance recovery, never more than the advance still pending from advances given on or before
    the month end, nor the slip's own net. Without a saved amount nothing is recovered."""
    want = money(s.get("advance_recovery_monthly") or 0)
    if not want or not s.get("masters_party_id"):
        return {}
    from rejected_rule import counting
    from routers.salary_v2 import slip_lines
    rows = await db.staff_advances.find(counting({"company_id": cid, "staff_party_id": s["masters_party_id"], "financial_contract_version": 2,
                                                  "advance_date": {"$lte": period_end(month)}, "remaining_amount": {"$gt": 0}}),
                                        {"_id": 0, "remaining_amount": 1}).to_list(200)
    haazri = None
    if s.get("salary_type") == "daily":
        from salary_haazri import for_slip
        haazri = await for_slip(cid, s["id"], month)
    earnings, deductions = slip_lines(s, month, {}, haazri, carry)
    net = sum(r["amount"] for r in earnings) - sum(r["amount"] for r in deductions)
    take = money(min(want, sum(r["remaining_amount"] for r in rows), max(net, 0)))
    return {"advance_recovery": take} if take > 0 else {}


async def make_missing(user: dict, month: str, scope: dict | None = None, limit: int = BUTTON_LIMIT, skip: tuple = ()) -> dict:
    """Makes the missing slips (unchecked); one staff member's problem never stops the rest (`skip`: those that already failed tonight)."""
    from access_control.salary_scope import validate_staff_allocations
    from routers.salary_v2 import make_slip
    from salary_haazri import split_missing
    ready, no_haazri = await split_missing(user["company_id"], month, await missing_staff(user["company_id"], month, scope))
    staff = [s for s in ready if s["id"] not in skip]   # plan 12 Dec B1: a Daily staff member with no haazri gets no slip
    made, failed = 0, []
    for s in staff[:limit]:
        try:
            await validate_staff_allocations(user, s.get("site_allocations", []))
            await make_slip(user, s, month, await auto_recovery(user["company_id"], s, month), {"auto_month": month})
            made += 1
        except DuplicateKeyError:
            continue    # the other door made it a moment ago
        except HTTPException as error:
            failed.append({"staff": s["name"], "staff_id": s["id"], "reason": str(error.detail)[:200]})
    return {"month": month, "label": label(month), "made": made, "failed": failed, "left": max(0, len(staff) - limit),
            "no_haazri": [s["name"] for s in no_haazri]}


async def _batch(user: dict, month: str, skip: list) -> dict:
    return await make_missing(user, month, skip=tuple(skip))


async def night_company(cid: str, month: str, day: str) -> dict:
    """One company's missing slips, 100 per company save (the button's own size, well inside one save's limit)."""
    from business_commands.service import system_save
    made, failed, user = 0, [], {**SYSTEM, "company_id": cid}
    try:
        for n in range(60):
            result = await system_save(raw_db, user, "/api/salary-v2/auto/make", f"salary-auto:{cid}:{month}:{day}:{n}", _batch,
                                       month=month, skip=sorted(f["staff_id"] for f in failed))
            made, failed = made + result["made"], failed + result["failed"]
            if not result["left"] or not (result["made"] or result["failed"]):
                return {"made": made, "failed": failed, "done": True}
    except Exception as error:  # one company's failure never stops the others; the next night tries again
        failed.append({"staff": "-", "reason": f"{type(error).__name__}: {str(getattr(error, 'detail', error))[:200]}"})
    return {"made": made, "failed": failed, "done": False}


async def run_night(run_id: str | None = None, day: date | None = None) -> int:
    """Nights 1-3 of a month: every company's last-month slips, once (the run row keeps the count for the morning mail)."""
    day = day or ist_today()
    month = previous_month(day)
    if day.day > NIGHTS or month < FIRST_NIGHT_MONTH:
        return 0
    total = 0
    async for company in raw_db.companies.find({}, {"_id": 0, "id": 1}):
        key = f"{company['id']}:{month}"
        before = await raw_db.salary_auto_runs.find_one({"_id": key}, {"_id": 0, "done": 1, "made": 1})
        if before and before.get("done") is not False:
            continue
        result = await night_company(company["id"], month, day.isoformat())
        total += result["made"]
        await raw_db.salary_auto_runs.update_one({"_id": key}, {"$set": {"company_id": company["id"], "month": month, "day": day.isoformat(),
                                                                         "run_id": run_id, "made": (before or {}).get("made", 0) + result["made"],
                                                                         "failed": result["failed"], "done": result["done"],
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
