"""Owner 2026-12-17 (Play Store): closing an account, and signing out everywhere. Nothing is deleted: entries, books and history stay.
Staff: asks with own PIN -> the Owner approves with the Owner's PIN -> the account is closed (no sign-in; every session and linked phone stops).
Owner: asks with own PIN + company code -> the whole company closes CLOSE_DAYS days later (sign-in and every session refused); the Owner can
take it back till then. No timer runs: the closing day sits on the company's lock row, which every signed-in request already reads
(company_closing.py: the day first, then the ask; `reconcile` puts right any step that stopped half way).
The staff side (the Owner's approval, a closed account staying closed) is account_staff.py."""
import uuid
from datetime import UTC, datetime, timedelta

from fastapi import HTTPException
from pymongo.errors import DuplicateKeyError

from company_closing import asks, box, clear_day, now, reconcile, set_day
from deps import create_audit_log, raw_db

CLOSE_DAYS = 30
HIDE = {"_id": 0, "open": 0}
made = []


async def company_card(company_id: str) -> dict:
    """The company's name and code, and its closing day while the Owner's ask stands (/version, the Account page)."""
    company = await raw_db.companies.find_one({"id": company_id}, {"_id": 0, "name": 1, "code": 1}) or {}
    row = await box.find_one({"_id": company_id}, {"_id": 0, "closes_at": 1}) or {}
    return {"name": company.get("name") or "", "code": company.get("code") or "", "closes_at": row.get("closes_at")}


async def ceo_version() -> int:
    """R-BUG-554: the SitePe CEO's session number (it goes into each CEO token; Sign out everywhere raises it)."""
    row = await raw_db.ceo_sessions.find_one({"_id": "ceo"}, {"_id": 0, "version": 1})
    return int((row or {}).get("version") or 0)


async def ceo_current(payload: dict) -> None:
    if int(payload.get("cv") or 0) != await ceo_version():
        raise HTTPException(401, "Aap sign out ho chuke hain. Dobara sign in kijiye.")


async def sign_out_all(user: dict) -> dict:
    """Every session of this person stops (website and every phone): the session number inside each token no longer matches.
    A linked phone stays linked; it opens again only with the person's PIN."""
    if user.get("is_ceo"):
        await raw_db.ceo_sessions.update_one({"_id": "ceo"}, {"$inc": {"version": 1}}, upsert=True)
        return {"signed_out": True}
    if not user.get("company_id"):
        return {"signed_out": True}
    await raw_db.users.update_one({"id": user["id"], "company_id": user["company_id"]}, {"$inc": {"pin_version": 1}})
    await create_audit_log(user["company_id"], "auth", user["id"], "sign_out_all", user["id"], user.get("name", ""),
                           after_data={"event": "Sign out: har session band (website + har phone)"})
    return {"signed_out": True}


async def indexes() -> None:
    if not made:
        await asks.create_index([("company_id", 1), ("user_id", 1)], unique=True, partialFilterExpression={"open": True}, name="one_open_close_ask")
        await asks.create_index([("company_id", 1), ("kind", 1), ("open", 1), ("asked_at", 1)], name="close_asks_waiting")   # R-BUG-568
        await asks.create_index("id", name="close_ask_id")   # R-BUG-596
        made.append(True)


async def settle(own: dict | None) -> None:
    """A decided ask whose "open" mark stayed is closed (the company's day is company_closing.reconcile)."""
    if own and own["status"] in ("cancelled", "declined", "approved"):
        await asks.update_one({"id": own["id"]}, {"$unset": {"open": ""}})


async def mine(user: dict) -> dict:
    """This person's open ask (if any), and the company with its closing day."""
    query = {"company_id": user["company_id"], "user_id": user["id"], "open": True}
    await settle(await asks.find_one(query, {"_id": 0}))
    await reconcile(user["company_id"])
    own = await asks.find_one(query, HIDE)
    return {"ask": own, "owner": bool(user.get("is_owner")), "close_days": CLOSE_DAYS, "company": await company_card(user["company_id"])}


async def ask(user: dict, pin: str, reason: str, via: str, code: str = "") -> dict:
    """Staff: an ask for the Owner. Owner: the company closes CLOSE_DAYS days from now (its code typed too, R-BUG-546). Asking again keeps the one open ask."""
    await indexes()
    import user_pin   # not at the top: emergency_lock imports this module, and user_pin needs the sign-in module (the server's secret)
    await user_pin.check(user, pin, wrong=403)
    cid, owner = user["company_id"], bool(user.get("is_owner"))
    if owner and (code or "").strip().upper() != (await company_card(cid))["code"].upper():
        raise HTTPException(400, "Company code galat hai. Pakka karne ke liye apni company ka code likhiye.")
    if await asks.find_one({"company_id": cid, "user_id": user["id"], "open": True}, {"_id": 1}):   # asking again keeps the one open ask
        return await mine(user)
    closes = (datetime.now(UTC) + timedelta(days=CLOSE_DAYS)).isoformat() if owner else None
    row = {"id": str(uuid.uuid4()), "company_id": cid, "user_id": user["id"], "user_name": user.get("name", ""), "kind": "company" if owner else "staff",
           "status": "closing" if owner else "waiting", "reason": " ".join((reason or "").split())[:300], "asked_at": now(), "asked_via": via,
           "closes_at": closes, "open": True}
    if owner:
        await set_day(cid, row)   # R-BUG-559: the day first, so no ask is ever without it
    try:
        await asks.insert_one(dict(row))
    except DuplicateKeyError:   # a second tap at the same moment: its day goes, the first ask stands (unless this very ask was saved by a fix-up)
        if owner and not await asks.find_one({"id": row["id"]}, {"_id": 1}):
            await clear_day(cid, row["id"])
        return await mine(user)
    event = f"Company band karne ko kaha: {closes[:10]} ko band hogi" if owner else "Account band karne ki maang (Owner ki manzoori ke liye)"
    await create_audit_log(cid, "account_close", row["id"], "ask", user["id"], user.get("name", ""), before_data={"status": None},
                           after_data={"event": event, "via": via, "status": row["status"], "closes_at": closes})
    return await mine(user)


async def cancel(user: dict) -> dict:
    """The person takes back the own open ask; the Owner's also takes back the company's closing day. Nothing open: the same answer (R-BUG-550).
    A staff ask goes back only while it waits (R-BUG-587): once the Owner has started approving it, the approval wins and this says so."""
    cid, owner = user["company_id"], bool(user.get("is_owner"))
    mark = {"company_id": cid, "user_id": user["id"], "open": True}
    row = await asks.find_one_and_update({**mark, "status": {"$in": ["closing", "cancelling"]} if owner else "waiting"}, {"$set": {
        "status": "cancelling" if owner else "cancelled", "decided_at": now(), "decided_by": user["id"]}}, projection={"_id": 0})
    if not row and not owner and await asks.find_one({**mark, "status": "approving"}, {"_id": 1}):
        raise HTTPException(409, "Owner aapki maang manzoor kar chuke hain, account band ho raha hai; ab ise wapas nahi liya ja sakta.")
    if row and row["kind"] != "company":
        await asks.update_one({"id": row["id"]}, {"$unset": {"open": ""}})
    elif row:   # the company's: its own day goes, then the ask closes (a stop between: company_closing.reconcile)
        await clear_day(cid, row["id"])
        await asks.update_one({"id": row["id"], "open": True}, {"$set": {"status": "cancelled"}, "$unset": {"open": ""}})
    if row:
        await create_audit_log(cid, "account_close", row["id"], "cancel", user["id"], user.get("name", ""), before_data={"status": row["status"]},
                               after_data={"event": "Band karne ki maang wapas li", "status": "cancelled"})
    return await mine(user)


async def session_current(payload: dict) -> None:
    """R-BUG-569: the minute heartbeat also stops a session ended by Sign out everywhere, a new PIN or a closed account."""
    if payload.get("cps"):
        return
    user = await raw_db.users.find_one({"company_id": payload.get("company_id"), "id": payload.get("user_id")}, {"_id": 0, "pin_version": 1, "status": 1})
    if not user or user.get("status") != "approved" or int(payload.get("pv") or 0) != int(user.get("pin_version") or 0):
        raise HTTPException(401, "Aap sign out ho chuke hain ya PIN badla hai. Dobara sign in kijiye.")
