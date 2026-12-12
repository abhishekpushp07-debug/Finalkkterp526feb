"""Platform cron webhooks (.emergent/crons.yml): nightly backups, monthly lender statements (+ monthly book), employee report,
Monday owner mail and the 8 PM haazri summary."""
import asyncio
import hmac
import json
import logging
import os

from fastapi import APIRouter, Header, HTTPException, Request

router = APIRouter(prefix="/api/cron", tags=["Cron"])
logger = logging.getLogger(__name__)
_running = set()


async def accept(request, authorization, webhook_id):
    secret = os.environ.get("WEBHOOK_CRON_SECRET")
    token = authorization[7:] if (authorization or "").lower().startswith("bearer ") else ""
    if not secret or not token or not hmac.compare_digest(token.encode(), secret.encode()):
        raise HTTPException(401, "Unauthorized")
    try:
        body = json.loads((await request.body()) or b"{}")
    except ValueError:
        raise HTTPException(400, "Invalid body") from None
    if not isinstance(body, dict):
        raise HTTPException(400, "Invalid body")
    return webhook_id or body.get("run_id") or body.get("schedule_id")


CRON_JOBS = {"BACKUP": "nightly-backup", "STATEMENTS": "lender-statements", "EMPLOYEE_DAILY": "employee-daily-report"}


async def start(job, run_id, name):
    """Step 17 audit: one run per firing on ANY server copy (claim row in Mongo), and every outcome is
    recorded in cron_runs so a failed or missing night shows up in the CEO alerts."""
    from datetime import datetime, timedelta, timezone
    from pymongo.errors import DuplicateKeyError
    from deps import raw_db
    day = (datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)).strftime("%Y-%m-%d")
    claim = f"{name}:{run_id}:{day}"
    now = lambda: datetime.now(timezone.utc).isoformat()
    # A server restart kills a running job without a word: its row would say "running" for ever. Older than 6 h = interrupted.
    await raw_db.cron_runs.update_many({"status": "running", "started_at": {"$lt": (datetime.now(timezone.utc) - timedelta(hours=6)).isoformat()}},
                                       {"$set": {"status": "interrupted", "finished_at": now(), "error": "server restarted before the job finished"}})
    try:
        await raw_db.cron_runs.insert_one({"_id": claim, "job": CRON_JOBS.get(name, name), "run_id": run_id, "day": day,
                                           "status": "running", "started_at": now()})
    except DuplicateKeyError:
        logger.info("CRON_%s_DUPLICATE run=%s (already claimed)", name, run_id)
        return

    async def run():
        try:
            await job(run_id)
            await raw_db.cron_runs.update_one({"_id": claim}, {"$set": {"status": "succeeded", "finished_at": now()}})
        except Exception as exc:
            logger.exception("CRON_%s_FAILED run=%s", name, run_id)
            await raw_db.cron_runs.update_one({"_id": claim}, {"$set": {"status": "failed", "finished_at": now(),
                                                                         "error": f"{type(exc).__name__}: {str(exc)[:300]}"}})
    task = asyncio.create_task(run())
    _running.add(task)
    task.add_done_callback(_running.discard)


@router.post("/daily-backup", status_code=202)
async def daily_backup(request: Request, authorization: str | None = Header(None), x_webhook_id: str | None = Header(None)):
    # Cron endpoints must ack 2xx immediately; enqueue/background the actual work.
    run_id = await accept(request, authorization, x_webhook_id)
    from backup_service import ist_day, run_daily

    async def job(run):
        await run_daily(run)
        from owner_mail import backup_check
        await backup_check(ist_day())   # a failed or partial night is mailed to the owner at once
    await start(job, run_id or f"backup:{ist_day()}", "BACKUP")
    return {"accepted": True}


@router.post("/lender-statements", status_code=202)
async def lender_statements(request: Request, authorization: str | None = Header(None), x_webhook_id: str | None = Header(None)):
    # Cron endpoints must ack 2xx immediately; enqueue/background the actual work.
    run_id = await accept(request, authorization, x_webhook_id)
    from routers.lender_statements import run_monthly
    from lender_statements import previous_month
    # The monthly book had its own 3:30 AM cron; that slot went to the 8 PM haazri summary (max 5 crons per app),
    # so it starts as soon as the statements are made (it reads them). It keeps its own claim and history row.
    from universal_book.monthly import run_monthly as run_book

    async def statements_then_book(run):
        try:
            await run_monthly(run)
        finally:
            await start(run_book, f"{run_id}:book" if run_id else "monthly-book", "monthly-book")
    await start(statements_then_book, run_id or f"statements:{previous_month()}", "STATEMENTS")
    # The employee report had its own 12:20 AM cron; that slot went to the 7 AM morning email (max 5 crons),
    # so this 2:30 AM call makes it too. Same "yesterday", same claim name, so the CEO alert still sees it.
    await start(employee_job, f"{run_id}:employee" if run_id else "employee-daily", "EMPLOYEE_DAILY")
    # Inactive sites' photos (7 days, then deleted): no cron slot is free (max 5), so the night's photo work starts here as well.
    from photo_archive import run_night as archive_night
    from site_photo_purge import run_night

    async def photo_night(run):
        try:
            await run_night(run)
        finally:
            try:
                await archive_night(run)   # 120-day archive: after the delete work, never beside it
            finally:
                from routers.documents import erase_refused_night
                await erase_refused_night()   # Phase 2 A4: refused upload files whose erase failed are tried again
    await start(photo_night, f"{run_id}:photos" if run_id else "photo-night", "photo-night")
    # Client Portal's nightly Check (owner plan 2026-12-03): no cron slot is free (max 5), so it starts here too.
    from client_portal.checker import run_night as client_night

    async def client_check(run):
        await client_night(run, request.app)
    await start(client_check, f"{run_id}:client-portal" if run_id else "client-portal-night", "client-portal-night")
    # Monthly Client Pack (owner rule 2026-12-03): no cron slot is free (max 5); nights 1-5 of a month, once per client and month.
    from client_portal.pack import run_night as pack_night

    async def client_packs(run):
        await pack_night(run, request.app)
    await start(client_packs, f"{run_id}:client-pack" if run_id else "client-pack-night", "client-pack-night")
    # Client Universal Book (owner rule 2026-12-03): its own PDF and mail, the same nights 1-5.
    from client_portal.book import run_night as book_night

    async def client_books(run):
        await book_night(run, request.app)
    await start(client_books, f"{run_id}:client-book" if run_id else "client-book-night", "client-book-night")
    # Kiraya / Fee agreements (owner plan 2026-12-07 M4b/M5b): each due month's 'dena hai'; no cron slot is free (max 5), so it starts here.
    from agreements import run_night as agreement_night
    await start(agreement_night, f"{run_id}:agreements" if run_id else "agreement-months", "agreement-months")
    # Monthly salary slips (owner plan 2026-12-11): the 1st night makes last month's missing slips; no cron slot is free (max 5).
    from salary_auto import run_night as salary_night
    await start(salary_night, f"{run_id}:salary-month" if run_id else "salary-month-night", "salary-month-night")
    return {"accepted": True}


async def employee_job(run):
    from routers.employee_tracking import run_daily_reports
    await run_daily_reports(run)
    from datetime import datetime, timedelta
    from backup_service import IST
    from owner_mail import backup_check
    # Yesterday's nightly backup never came (cron missed, server down): the owner is told as well.
    await backup_check((datetime.now(IST).date() - timedelta(days=1)).isoformat(), late=True)


@router.post("/employee-daily-report", status_code=202)
async def employee_daily_report(request: Request, authorization: str | None = Header(None), x_webhook_id: str | None = Header(None)):
    # Cron endpoints must ack 2xx immediately; enqueue/background the actual work.
    run_id = await accept(request, authorization, x_webhook_id)
    await start(employee_job, run_id or "employee-daily", "EMPLOYEE_DAILY")
    return {"accepted": True}


@router.post("/morning-mail", status_code=202)
async def morning_mail(request: Request, authorization: str | None = Header(None), x_webhook_id: str | None = Header(None)):
    # Cron endpoints must ack 2xx immediately; enqueue/background the actual work.
    run_id = await accept(request, authorization, x_webhook_id)
    from morning_mail import run_morning
    # Daily 7 AM IST Control Desk numbers to confirmed owner addresses. Kept out of CRON_JOBS (not a night job).
    await start(run_morning, run_id or "morning-mail", "morning-mail")
    # Morning catch-up (no cron slot free): a night job cut by a server restart (the book waits an hour in memory) is done now.
    # Both are once only: a company backed up today answers already_done, a month's book already mailed is not mailed again.
    from backup_service import run_daily
    from universal_book.monthly import run_monthly as run_book
    await start(run_daily, f"{run_id}:backup" if run_id else "backup-morning", "backup-catchup")
    await start(run_book, f"{run_id}:book" if run_id else "monthly-book-morning", "monthly-book")
    return {"accepted": True}


@router.post("/monday-owner-mail", status_code=202)
async def monday_owner_mail(request: Request, authorization: str | None = Header(None), x_webhook_id: str | None = Header(None)):
    # Cron endpoints must ack 2xx immediately; enqueue/background the actual work.
    run_id = await accept(request, authorization, x_webhook_id)
    from owner_mail import run_monday
    # Weekly job: kept out of CRON_JOBS, whose jobs the CEO alert expects every night.
    await start(run_monday, run_id or "monday-mail", "monday-owner-mail")
    return {"accepted": True}


@router.post("/haazri-evening", status_code=202)
async def haazri_evening(request: Request, authorization: str | None = Header(None), x_webhook_id: str | None = Header(None)):
    # Cron endpoints must ack 2xx immediately; enqueue/background the actual work.
    run_id = await accept(request, authorization, x_webhook_id)
    from haazri_summary import run_evening
    # Daily 8 PM IST: each site's haazri to its in-charge (app alert + email). Kept out of CRON_JOBS (not a night job).
    await start(run_evening, run_id or "haazri-evening", "haazri-evening")
    return {"accepted": True}


@router.post("/monthly-book", status_code=202)
async def monthly_book(request: Request, authorization: str | None = Header(None), x_webhook_id: str | None = Header(None)):
    # Cron endpoints must ack 2xx immediately; enqueue/background the actual work.
    run_id = await accept(request, authorization, x_webhook_id)
    from universal_book.monthly import run_monthly
    # Works on the first nights of a month only: kept out of CRON_JOBS, like the Monday mail.
    await start(run_monthly, run_id or "monthly-book", "monthly-book")
    return {"accepted": True}
