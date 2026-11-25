"""The monthly book: in the first nights of a month, the financial year so far (up to the month just ended) is prepared for every
company whose Owner keeps an alert email with the monthly book switched on. The book is kept for three months and its link is mailed;
the mail carries no figures. A night that fails is tried again the next night."""
import logging
from datetime import date, datetime, timedelta

import owner_mail
from access_control.service import fetch_user_access, load_access
from deps import raw_db

from . import store, usual
from .book import IST, KEYS
from .filters import BookState

logger = logging.getLogger("universal_book")
NIGHTS = 5   # a missed 1st is caught on the following nights; after the 5th the month is left alone


def span_of(today):
    """1 April of the financial year to the last day of the month just ended."""
    end = today.replace(day=1) - timedelta(days=1)
    return date(end.year if end.month >= 4 else end.year - 1, 4, 1).isoformat(), end.isoformat()


async def owner_of(company_id):
    """The company's Owner with the same access a signed-in Owner has; the book is read with it."""
    row = await raw_db.users.find_one({"company_id": company_id, "is_owner": True, "status": "approved"}, {"_id": 0, "id": 1})
    if not row:
        return None
    user, rows = await fetch_user_access(raw_db, company_id, row["id"])
    user.update(await load_access(raw_db, user, rows))
    return {**user, "name": "Automatic monthly book"}


async def one(settings, today):
    cid = settings["company_id"]
    start, end = span_of(today)
    job = await store.monthly_book(cid, end[:7])
    if not job:
        user = await owner_of(cid)
        if not user:
            return "no owner"
        order = (await usual.read(cid, KEYS))["order"]   # the company's own usual chapter order, when one is saved
        job = await store.keep_monthly(user, BookState(date_from=start, date_to=end, compare="month", order=order), end[:7])
        if job["status"] != "done":
            raise RuntimeError(job.get("error") or "the book was not prepared")
    result = await owner_mail.book_mail(settings, job)
    if result and result["status"] != "sent":
        raise RuntimeError(result.get("error") or "the mail was not sent")
    return "mailed" if result else "already mailed"


async def run_monthly(run_id=None, today=None):
    today = today or datetime.now(IST).date()
    if today.day > NIGHTS:
        return {}
    done = {}
    for settings in await owner_mail.owners("monthly_book"):
        try:
            done[settings["company_id"]] = await one(settings, today)
        except Exception as error:  # one company's failure must not stop the others
            logger.exception("monthly book failed for %s", settings["company_id"])
            done[settings["company_id"]] = f"failed: {error}"
    failed = [cid for cid, result in done.items() if result.startswith("failed")]
    if failed:
        raise RuntimeError(f"Monthly book failed for {len(failed)} of {len(done)} companies")
    return done
