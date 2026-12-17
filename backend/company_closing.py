"""Owner 2026-12-17 (Play Store): the company's closing day. The lock row (company_emergency, read by every signed-in request) carries the
day and the Owner's ask id (`close_ask`); the ask (account_closures) is the record the Owner can take back. The day is written first,
then the ask; a take-back marks the ask, clears only its own day, then closes the ask. Whatever stops half way is put right by `reconcile`:
on the Account page, at sign-in / phone open / CA link, and when a session meets a day that has come (R-BUG-559 / 575 / 591 / 595)."""
from datetime import UTC, datetime, timedelta

from fastapi import HTTPException

from deps import raw_db

asks, box = raw_db.account_closures, raw_db.company_emergency
IN_FLIGHT = timedelta(seconds=60)   # a day just written whose ask is still being saved is left alone
DAY = {"_id": 0, "closes_at": 1, "close_ask": 1, "close_set_at": 1}


def now() -> str:
    return datetime.now(UTC).isoformat()


def company_closed(row: dict | None) -> None:
    """The company's closing day has come (row = its lock row): no sign-in, no session."""
    if row and row.get("closes_at") and row["closes_at"] <= now():
        raise HTTPException(403, f"Yeh company {row['closes_at'][:10]} ko band ho chuki hai (Owner ne band karne ko kaha tha). "
                                 "Hisaab surakshit hai; dobara kholne ke liye SitePe se baat karein.")


async def set_day(cid: str, own: dict) -> None:
    await box.update_one({"_id": cid}, {"$set": {"closes_at": own["closes_at"], "close_ask": own["id"], "close_set_at": now()}}, upsert=True)


async def clear_day(cid: str, ask_id: str | None) -> None:
    """Only this ask's day goes; a newer ask's day stays (R-BUG-595)."""
    await box.update_one({"_id": cid, "close_ask": {"$in": [ask_id, None]}}, {"$unset": {"closes_at": "", "close_ask": "", "close_set_at": ""}})   # None: a day from before 5.4.2


async def reconcile(cid: str) -> dict:
    """The lock row's day and the Owner's open ask agree again; returns the lock row as it now is."""
    row = await box.find_one({"_id": cid}, DAY) or {}
    own = await asks.find_one({"company_id": cid, "kind": "company", "open": True}, {"_id": 0}) or {}
    if own.get("status") in ("cancelled", "declined", "approved"):   # decided, but its "open" mark stayed
        await asks.update_one({"id": own["id"]}, {"$unset": {"open": ""}})
    if own.get("status") == "cancelling":   # R-BUG-591: a take-back that stopped before its day was cleared
        await clear_day(cid, own["id"])
        await asks.update_one({"id": own["id"], "open": True}, {"$set": {"status": "cancelled"}, "$unset": {"open": ""}})
    elif own.get("status") == "closing" and (row.get("close_ask"), row.get("closes_at")) != (own["id"], own["closes_at"]):
        await set_day(cid, own)
        if not await asks.find_one({"id": own["id"], "status": "closing"}, {"_id": 1}):   # R-BUG-575: taken back meanwhile
            await clear_day(cid, own["id"])
    elif own.get("status") != "closing" and row.get("closes_at") and await stale(row):
        await clear_day(cid, row.get("close_ask"))
    return await box.find_one({"_id": cid}, DAY) or {}


async def stale(row: dict) -> bool:
    """A day with no closing ask behind it: its ask was taken back, or was never saved (and is not just being saved)."""
    behind = await asks.find_one({"id": row["close_ask"]}, {"_id": 0, "status": 1}) if row.get("close_ask") else None
    if behind is not None:
        return behind["status"] != "closing"
    return row.get("close_set_at", "") < (datetime.now(UTC) - IN_FLIGHT).isoformat()


async def closing_kept(cid: str | None, row: dict | None) -> None:
    """Sign-in, phone link / open, CA link: the day is put right first, then checked."""
    company_closed(await reconcile(cid) if cid else row)


async def closing_due(cid: str | None, row: dict | None) -> None:
    """Every signed-in request: refused once the day has come, after checking it against the ask (a take-back never locks anyone out)."""
    if row and row.get("closes_at") and row["closes_at"] <= now():
        company_closed(await reconcile(cid))
