"""The company closing day's writes on the lock row (company_emergency), used by company_closing.reconcile and account_close.
The row carries the day, the Owner's ask id (`close_ask`) and the ask itself (`close_req`, R-BUG-605); a fix-up writes the day only while
the row still names what it read, so it never writes over a newer ask (R-BUG-595)."""
from datetime import UTC, datetime

from pymongo.errors import DuplicateKeyError

from deps import create_audit_log, raw_db

asks, box = raw_db.account_closures, raw_db.company_emergency
ANY = object()


def now() -> str:
    return datetime.now(UTC).isoformat()


async def set_day(cid: str, own: dict, held: object = ANY) -> bool:
    """This ask's day, with the ask itself. `held`: only while the row still names that ask. True = written."""
    day = {"$set": {"closes_at": own["closes_at"], "close_ask": own["id"], "close_set_at": now(), "close_req": {k: v for k, v in own.items() if k != "open"}}}
    try:
        done = await box.update_one({"_id": cid} if held is ANY else {"_id": cid, "close_ask": held}, day, upsert=True)
    except DuplicateKeyError:   # the row names another ask now
        return False
    return bool(done.matched_count or done.upserted_id)


async def clear_day(cid: str, ask_id: str | None) -> None:
    """Only this ask's day goes; a newer ask's day stays (R-BUG-595)."""
    await box.update_one({"_id": cid, "close_ask": {"$in": [ask_id, None]}},   # None: a day from before 5.4.2
                         {"$unset": {"closes_at": "", "close_ask": "", "close_set_at": "", "close_req": ""}})


async def save_stopped(cid: str, req: dict) -> None:
    """R-BUG-605: the Owner's ask that stopped after its day is saved now (and logged), so it stands and the Owner can take it back."""
    try:
        await asks.insert_one({**req, "open": True, "saved_late_at": now()})
    except DuplicateKeyError:   # another open ask of the Owner was there first: this day is not its
        if not await asks.find_one({"id": req["id"]}, {"_id": 1}):
            await clear_day(cid, req["id"])
        return
    await create_audit_log(cid, "account_close", req["id"], "ask", req["user_id"], req.get("user_name", ""), before_data={"status": None},
                           after_data={"event": f"Company band karne ko kaha: {req['closes_at'][:10]} ko band hogi (beech me ruki maang poori ki)",
                                       "via": req.get("asked_via"), "status": "closing", "closes_at": req["closes_at"]})
