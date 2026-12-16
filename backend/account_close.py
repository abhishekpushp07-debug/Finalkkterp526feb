"""Owner 2026-12-17 (Play Store): closing an account, and signing out everywhere. Nothing is deleted: entries, books and history stay.
Staff: asks with own PIN -> the Owner approves with the Owner's PIN -> the account is closed (no sign-in; every session and linked phone stops).
Owner: asks with own PIN + company code -> the whole company closes CLOSE_DAYS days later (sign-in and every session refused); the Owner can
take it back till then. No timer runs: the closing day sits on the company's lock row, which every signed-in request already reads.
Each change goes in steps that can be done again (R-BUG-558 / 559): a half-done step is finished by the next look (`settle`) or the next tap."""
import uuid
from datetime import UTC, datetime, timedelta

from fastapi import HTTPException
from pymongo.errors import DuplicateKeyError

from deps import create_audit_log, raw_db

CLOSE_DAYS = 30
asks, box = raw_db.account_closures, raw_db.company_emergency
HIDE = {"_id": 0, "open": 0}
made = []


def now() -> str:
    return datetime.now(UTC).isoformat()


def company_closed(row: dict | None) -> None:
    """The company's closing day has come (row = its lock row): no sign-in, no session."""
    if row and row.get("closes_at") and row["closes_at"] <= now():
        raise HTTPException(403, f"Yeh company {row['closes_at'][:10]} ko band ho chuki hai (Owner ne band karne ko kaha tha). "
                                 "Hisaab surakshit hai; dobara kholne ke liye SitePe se baat karein.")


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
        made.append(True)


async def settle(own: dict | None) -> None:
    """Finishes a step that stopped half way: a decided ask is closed; a company's closing ask has its day on the lock row; a take-back clears it."""
    if own and own["status"] in ("cancelled", "declined", "approved"):   # decided, but its "open" mark stayed
        await asks.update_one({"id": own["id"]}, {"$unset": {"open": ""}})
    if not own or own["kind"] != "company":
        return
    if own["status"] == "closing":
        await box.update_one({"_id": own["company_id"]}, {"$set": {"closes_at": own["closes_at"]}}, upsert=True)
    elif own["status"] == "cancelling":
        await box.update_one({"_id": own["company_id"], "closes_at": own["closes_at"]}, {"$unset": {"closes_at": ""}})
        await asks.update_one({"id": own["id"], "open": True}, {"$set": {"status": "cancelled"}, "$unset": {"open": ""}})


async def mine(user: dict) -> dict:
    """This person's open ask (if any), and the company with its closing day."""
    query = {"company_id": user["company_id"], "user_id": user["id"], "open": True}
    await settle(await asks.find_one(query, {"_id": 0}))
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
    closes = (datetime.now(UTC) + timedelta(days=CLOSE_DAYS)).isoformat() if owner else None
    row = {"id": str(uuid.uuid4()), "company_id": cid, "user_id": user["id"], "user_name": user.get("name", ""), "kind": "company" if owner else "staff",
           "status": "closing" if owner else "waiting", "reason": " ".join((reason or "").split())[:300], "asked_at": now(), "asked_via": via,
           "closes_at": closes, "open": True}
    try:
        await asks.insert_one(dict(row))
    except DuplicateKeyError:
        return await mine(user)
    await settle(row)   # the Owner's: the closing day on the lock row
    event = f"Company band karne ko kaha: {closes[:10]} ko band hogi" if owner else "Account band karne ki maang (Owner ki manzoori ke liye)"
    await create_audit_log(cid, "account_close", row["id"], "ask", user["id"], user.get("name", ""), before_data={"status": None},
                           after_data={"event": event, "via": via, "status": row["status"], "closes_at": closes})
    return await mine(user)


async def cancel(user: dict) -> dict:
    """The person takes back the own open ask; the Owner's also takes back the company's closing day. Nothing open: the same answer (R-BUG-550)."""
    cid = user["company_id"]
    row = await asks.find_one_and_update({"company_id": cid, "user_id": user["id"], "open": True}, {"$set": {
        "status": "cancelling" if user.get("is_owner") else "cancelled", "decided_at": now(), "decided_by": user["id"]}},
        projection={"_id": 0})
    if row and row["kind"] != "company":
        await asks.update_one({"id": row["id"]}, {"$unset": {"open": ""}})
    elif row:
        await settle({**row, "status": "cancelling"})
    if row:
        await create_audit_log(cid, "account_close", row["id"], "cancel", user["id"], user.get("name", ""), before_data={"status": row["status"]},
                               after_data={"event": "Band karne ki maang wapas li", "status": "cancelled"})
    return await mine(user)


def verdict(word: str) -> bool:
    if word not in ("approve", "decline"):
        raise HTTPException(404, "Not Found")
    return word == "approve"


def keep_closed(target: dict) -> None:
    """R-BUG-560: an account closed with the Owner's approval stays closed (user management cannot approve / reject / change it)."""
    if target.get("status") == "closed":
        raise HTTPException(409, "Yeh account band ho chuka hai (Owner ki manzoori se); ise badla ya dobara khola nahi ja sakta.")


async def session_current(payload: dict) -> None:
    """R-BUG-569: the minute heartbeat also stops a session ended by Sign out everywhere, a new PIN or a closed account."""
    if payload.get("cps"):
        return
    user = await raw_db.users.find_one({"company_id": payload.get("company_id"), "id": payload.get("user_id")}, {"_id": 0, "pin_version": 1, "status": 1})
    if not user or user.get("status") != "approved" or int(payload.get("pv") or 0) != int(user.get("pin_version") or 0):
        raise HTTPException(401, "Aap sign out ho chuke hain ya PIN badla hai. Dobara sign in kijiye.")


def owner_only(user: dict) -> dict:
    if not user.get("is_owner"):
        raise HTTPException(403, "Sirf Owner staff ke account band karne ki maang dekh aur manzoor kar sakte hain.")
    return user


async def waiting(user: dict) -> dict:
    """The staff asks waiting for this Owner, oldest first (one stopped half way while being approved too: approving again finishes it)."""
    rows = await asks.find({"company_id": owner_only(user)["company_id"], "kind": "staff", "open": True}, HIDE).sort("asked_at", 1).to_list(200)
    return {"asks": rows}


async def close_person(cid: str, uid: str, owner: dict) -> str:
    """The account closes (each write can be done again): no sign-in, every session and linked phone stops, the PIN goes. Returns its old status."""
    before = await raw_db.users.find_one_and_update({"company_id": cid, "id": uid, "is_owner": {"$ne": True}},
                                                    {"$set": {"status": "closed", "closed_at": now(), "closed_by": owner["id"]}, "$inc": {"pin_version": 1}},
                                                    projection={"_id": 0, "status": 1})
    await raw_db.owner_app_links.update_many({"company_id": cid, "user_id": uid, "status": {"$in": ["waiting", "linked"]}}, {"$set": {
        "status": "unlinked", "unlinked_at": now(), "unlinked_via": "account_closed", "code_print": None, "device_print": None}})
    await raw_db.user_pins.update_one({"company_id": cid, "user_id": uid}, {"$set": {"pin_hash": None, "closed_at": now()}})
    return (before or {}).get("status") or ""


async def decide(user: dict, ask_id: str, approve: bool, pin: str) -> dict:
    """The Owner (own PIN) approves: the account closes first, then the ask is marked (a stop half way is finished by approving again). Or declines."""
    cid = owner_only(user)["company_id"]
    import user_pin
    await user_pin.check(user, pin, wrong=403)
    row = await asks.find_one_and_update({"company_id": cid, "id": ask_id, "kind": "staff", "open": True},
                                         {"$set": {"status": "approving" if approve else "declined", "decided_at": now(), "decided_by": user["id"]}},
                                         projection={"_id": 0})
    if not row:
        raise HTTPException(404, "Yeh maang ab khuli nahi hai.")
    before = await close_person(cid, row["user_id"], user) if approve else None
    await asks.update_one({"id": row["id"]}, {"$set": {"status": "approved" if approve else "declined"}, "$unset": {"open": ""}})
    event = f"{row['user_name']} ka account band kiya (maang manzoor)" if approve else f"{row['user_name']} ki account band karne ki maang mana ki"
    await create_audit_log(cid, "account_close", row["id"], "approve" if approve else "decline", user["id"], user.get("name", ""),
                           before_data={"ask": row["status"], **({"account": before} if approve else {})},
                           after_data={"event": event, "ask": "approved" if approve else "declined", **({"account": "closed"} if approve else {})})
    return await waiting(user)
