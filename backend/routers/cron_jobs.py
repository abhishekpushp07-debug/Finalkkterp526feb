"""Platform cron webhooks (.emergent/crons.yml): nightly backups and monthly lender statements."""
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


def start(job, run_id, name):
    async def run():
        try:
            await job(run_id)
        except Exception:
            logger.exception("CRON_%s_FAILED run=%s", name, run_id)
    task = asyncio.create_task(run())
    _running.add(task)
    task.add_done_callback(_running.discard)


@router.post("/daily-backup", status_code=202)
async def daily_backup(request: Request, authorization: str | None = Header(None), x_webhook_id: str | None = Header(None)):
    # Cron endpoints must ack 2xx immediately; enqueue/background the actual work.
    run_id = await accept(request, authorization, x_webhook_id)
    from backup_service import ist_day, run_daily
    start(run_daily, run_id or f"backup:{ist_day()}", "BACKUP")
    return {"accepted": True}


@router.post("/lender-statements", status_code=202)
async def lender_statements(request: Request, authorization: str | None = Header(None), x_webhook_id: str | None = Header(None)):
    # Cron endpoints must ack 2xx immediately; enqueue/background the actual work.
    run_id = await accept(request, authorization, x_webhook_id)
    from routers.lender_statements import run_monthly
    from lender_statements import previous_month
    start(run_monthly, run_id or f"statements:{previous_month()}", "STATEMENTS")
    return {"accepted": True}


@router.post("/employee-daily-report", status_code=202)
async def employee_daily_report(request: Request, authorization: str | None = Header(None), x_webhook_id: str | None = Header(None)):
    # Cron endpoints must ack 2xx immediately; enqueue/background the actual work.
    run_id = await accept(request, authorization, x_webhook_id)
    from routers.employee_tracking import run_daily_reports
    start(run_daily_reports, run_id or "employee-daily", "EMPLOYEE_DAILY")
    return {"accepted": True}
