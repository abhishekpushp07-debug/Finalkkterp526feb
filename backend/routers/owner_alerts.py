"""Owner Alerts: the red-alert list (checked entry changed) and the owner's alert email settings."""
import asyncio
from datetime import datetime, timedelta, timezone
from typing import Optional
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, EmailStr

import owner_mail
import user_pin
from deps import db, get_current_user, raw_db

router = APIRouter(prefix="/api/owner-alerts", tags=["Owner Alerts"])
MAIL_LABELS = {"team_report": "Monday team report", "backup_week": "Hafte ka backup", "backup_failed": "Backup alert", "test": "Test mail",
               "monthly_book": "Monthly Universal Report"}
TEST_GAP_SECONDS = 60


class EmailSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: Optional[EmailStr] = None
    monday_report: bool = True
    backup_mail: bool = True
    monthly_book: Optional[bool] = None   # None = keep what is saved (an older screen does not send it)


def boss(user: dict = Depends(get_current_user)):
    if not (user.get("is_owner") or user.get("is_super_admin")):
        raise HTTPException(403, "Yeh hissa sirf owner ke liye hai")
    return user


@router.on_event("startup")
async def alert_indexes():
    await raw_db.owner_alerts.create_index([("company_id", 1), ("seen", 1), ("created_at", -1)], name="owner_alert_open")
    await raw_db.owner_alerts.create_index([("company_id", 1), ("user_id", 1), ("created_at", -1)], name="owner_alert_user")
    await raw_db.owner_mail_log.create_index([("company_id", 1), ("at", -1)], name="owner_mail_recent")
    await raw_db.owner_alert_settings.create_index([("company_id", 1)], unique=True, name="owner_alert_company")


async def decorate(company_id, rows):
    """Site and checker names for the list (ids only are kept on the row)."""
    site_ids, user_ids = list({r.get("site_id") for r in rows} - {None}), list({r.get("checked_by") for r in rows} - {None})
    sites = {s["id"]: s.get("name") for s in await raw_db.sites.find({"company_id": company_id, "id": {"$in": site_ids}}, {"_id": 0, "id": 1, "name": 1}).to_list(None)} if site_ids else {}
    users = {u["id"]: u.get("name") for u in await raw_db.users.find({"company_id": company_id, "id": {"$in": user_ids}}, {"_id": 0, "id": 1, "name": 1}).to_list(None)} if user_ids else {}
    for r in rows:
        r["site_name"], r["checked_by_name"] = sites.get(r.get("site_id")), users.get(r.get("checked_by"))
    return rows


@router.get("")
async def list_alerts(status: str = "open", limit: int = 100, user: dict = Depends(boss)):
    cid = user["company_id"]
    query = {"company_id": cid, **({"seen": False} if status == "open" else {})}
    rows = await raw_db.owner_alerts.find(query, {"_id": 0}).sort("created_at", -1).limit(max(1, min(limit, 300))).to_list(None)
    return {"alerts": await decorate(cid, rows), "open": await raw_db.owner_alerts.count_documents({"company_id": cid, "seen": False}),
            "total": await raw_db.owner_alerts.count_documents({"company_id": cid})}


async def backup_alert(company_id):
    """Last night's automatic backup failed, is partial or never came; it stays red until a good backup exists."""
    day = (datetime.now(owner_mail.IST) - timedelta(hours=3)).date().isoformat()   # the 2:00 AM run gets an hour before it counts as missing
    # Three small independent reads, taken together (this runs behind the banner of every screen); same decision as before.
    (status, record), good, company = await asyncio.gather(
        owner_mail.night_status(company_id, day),
        raw_db.backup_records.find_one({"company_id": company_id, "status": "ready", "day": {"$gte": day}}, {"_id": 1}),
        raw_db.companies.find_one({"id": company_id}, {"_id": 0, "created_at": 1}))
    if status == "ready" or good:
        return None
    company = company or {}
    if status is None and str(company.get("created_at") or "")[:10] >= day:
        return None   # the company did not exist yet that night
    return {"day": day, "status": status or "missing", "errors": [str(e) for e in (record or {}).get("errors", [])[:3]]}


@router.get("/summary")
async def alert_summary(user: dict = Depends(boss)):
    """Small and fast: the red banner on every screen reads only this."""
    from second_opinion_alert import second_opinion_alert
    query = {"company_id": user["company_id"], "seen": False}
    latest, count, backup, pin_locks, waiting = await asyncio.gather(
        raw_db.owner_alerts.find(query, {"_id": 0, "id": 1, "label": 1, "number": 1, "name": 1, "user_name": 1, "change": 1, "created_at": 1}).sort("created_at", -1).limit(3).to_list(3),
        raw_db.owner_alerts.count_documents(query),
        backup_alert(user["company_id"]),
        user_pin.lock_alerts(user["company_id"]),
        second_opinion_alert(user["company_id"]))
    return {"open": count, "latest": latest, "backup": backup, "pin_locks": pin_locks, "second_opinion": waiting}


@router.post("/pin-locks-seen")
async def pin_locks_seen(user: dict = Depends(boss)):
    return {"count": await user_pin.lock_alerts_seen(user["company_id"])}


def seen_by(user):
    return {"seen": True, "seen_at": datetime.now(timezone.utc).isoformat(), "seen_by": user["id"], "seen_by_name": user.get("name", "")}


@router.post("/seen-all")
async def mark_all_seen(user: dict = Depends(boss)):
    done = await raw_db.owner_alerts.update_many({"company_id": user["company_id"], "seen": False}, {"$set": seen_by(user)})
    return {"message": f"{done.modified_count} alert dekh liye gaye", "count": done.modified_count}


@router.post("/{alert_id}/seen")
async def mark_seen(alert_id: str, user: dict = Depends(boss)):
    done = await raw_db.owner_alerts.update_one({"company_id": user["company_id"], "id": alert_id}, {"$set": seen_by(user)})
    if not done.matched_count:
        raise HTTPException(404, "Alert nahi mila")
    return {"message": "Dekh liya"}


async def settings_of(company_id):
    row = await raw_db.owner_alert_settings.find_one({"company_id": company_id}, {"_id": 0}) or {}
    return {"company_id": company_id, "email": row.get("email"), "monday_report": row.get("monday_report", True), "backup_mail": row.get("backup_mail", True),
            "monthly_book": row.get("monthly_book", True), "app_url": row.get("app_url")}


def same_origin(request: Request):
    """The app's own address, taken from the owner's browser; a link in a mail can only ever point here."""
    origin = urlparse(request.headers.get("origin") or "")
    host = (request.headers.get("x-forwarded-host") or request.headers.get("host") or "").split(",")[0].strip()
    return f"https://{origin.netloc}" if origin.scheme == "https" and origin.netloc and origin.netloc == host else None


@router.get("/email")
async def email_settings(user: dict = Depends(boss)):
    cid = user["company_id"]
    mails = await raw_db.owner_mail_log.find({"company_id": cid}, {"_id": 0, "kind": 1, "to": 1, "subject": 1, "status": 1, "error": 1, "at": 1}).sort("at", -1).limit(8).to_list(8)
    for m in mails:
        m["label"] = MAIL_LABELS.get(m["kind"], m["kind"])
    settings = await settings_of(cid)
    return {"email": settings["email"], "monday_report": settings["monday_report"], "backup_mail": settings["backup_mail"], "monthly_book": settings["monthly_book"],
            "schedule": "Har Monday subah 8:00 baje (IST)", "recent": mails}


@router.put("/email")
async def save_email_settings(body: EmailSettings, request: Request, user: dict = Depends(boss)):
    cid = user["company_id"]
    fields = {"email": (body.email or "").strip().lower() or None, "monday_report": body.monday_report, "backup_mail": body.backup_mail,
              "updated_by": user["id"], "updated_at": datetime.now(timezone.utc).isoformat()}
    if body.monthly_book is not None:
        fields["monthly_book"] = body.monthly_book
    origin = same_origin(request)
    if origin:
        fields["app_url"] = origin
    await db.owner_alert_settings.update_one({"company_id": cid}, {"$set": fields, "$setOnInsert": {"id": f"{cid}:owner-alerts", "company_id": cid}}, upsert=True)
    return {"message": "Email setting save ho gayi" if fields["email"] else "Email hata di gayi; ab koi mail nahi jayegi", "email": fields["email"]}


@router.post("/email/test")
async def send_test_mail(request: Request, user: dict = Depends(boss)):
    cid = user["company_id"]
    settings = await settings_of(cid)
    if not settings["email"]:
        raise HTTPException(400, "Pehle email likhkar save kijiye")
    since = (datetime.now(timezone.utc) - timedelta(seconds=TEST_GAP_SECONDS)).isoformat()
    if await raw_db.owner_mail_log.find_one({"company_id": cid, "kind": "test", "at": {"$gte": since}}, {"_id": 1}):
        raise HTTPException(429, "Test mail abhi bheji gayi hai. Ek minute baad dobara bhejiye.")
    settings["app_url"] = settings["app_url"] or same_origin(request)
    result = await owner_mail.test_mail(settings, user.get("name", ""))
    if not result or result["status"] != "sent":
        raise HTTPException(503, (result or {}).get("error") or "Test mail nahi gayi")
    return {"message": f"Test mail {settings['email']} par bhej di gayi"}
