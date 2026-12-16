"""Owner 2026-12-17 (Play Store): closing an account, and signing out everywhere. Nothing is deleted: entries, books and history stay.
Staff: asks with own PIN -> the Owner approves with the Owner's PIN -> the account is closed (no sign-in; every session and linked phone stops).
Owner: asks with own PIN -> the whole company closes CLOSE_DAYS days later (sign-in and every session refused); the Owner can take it back till then.
No timer runs: the closing day sits on the company's lock row, which every signed-in request already reads (emergency_lock.session_gate)."""
import uuid
from datetime import UTC, datetime, timedelta

from fastapi import HTTPException
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

import user_pin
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


async def refuse_closed(company_id: str) -> None:
    company_closed(await box.find_one({"_id": company_id}, {"_id": 0, "closes_at": 1}))


async def company_card(company_id: str) -> dict:
    """The company's name and code, and its closing day while the Owner's ask stands (/version, the Account page)."""
    company = await raw_db.companies.find_one({"id": company_id}, {"_id": 0, "name": 1, "code": 1}) or {}
    row = await box.find_one({"_id": company_id}, {"_id": 0, "closes_at": 1}) or {}
    return {"name": company.get("name") or "", "code": company.get("code") or "", "closes_at": row.get("closes_at")}


async def sign_out_all(user: dict) -> dict:
    """Every session of this person stops (website and every phone): the session number inside each token no longer matches.
    A linked phone stays linked; it opens again only with the person's PIN."""
    if user.get("is_ceo") or not user.get("company_id"):
        return {"signed_out": True}
    await raw_db.users.update_one({"id": user["id"], "company_id": user["company_id"]}, {"$inc": {"pin_version": 1}})
    await create_audit_log(user["company_id"], "auth", user["id"], "sign_out_all", user["id"], user.get("name", ""),
                           after_data={"event": "Sign out: har session band (website + har phone)"})
    return {"signed_out": True}


async def mine(user: dict) -> dict:
    """This person's open ask (if any), and the company with its closing day."""
    own = await asks.find_one({"company_id": user["company_id"], "user_id": user["id"], "open": True}, HIDE)
    return {"ask": own, "owner": bool(user.get("is_owner")), "close_days": CLOSE_DAYS, "company": await company_card(user["company_id"])}


async def ask(user: dict, pin: str, reason: str, via: str) -> dict:
    """Staff: an ask for the Owner. Owner: the company closes CLOSE_DAYS days from now. Asking again keeps the one open ask."""
    if not made:
        await asks.create_index([("company_id", 1), ("user_id", 1)], unique=True, partialFilterExpression={"open": True}, name="one_open_close_ask")
        made.append(True)
    await user_pin.check(user, pin, wrong=403)
    cid, owner = user["company_id"], bool(user.get("is_owner"))
    closes = (datetime.now(UTC) + timedelta(days=CLOSE_DAYS)).isoformat() if owner else None
    row = {"id": str(uuid.uuid4()), "company_id": cid, "user_id": user["id"], "user_name": user.get("name", ""), "kind": "company" if owner else "staff",
           "status": "closing" if owner else "waiting", "reason": " ".join((reason or "").split())[:300], "asked_at": now(), "asked_via": via,
           "closes_at": closes, "open": True}
    try:
        await asks.insert_one(dict(row))
    except DuplicateKeyError:
        return await mine(user)
    if owner:
        await box.update_one({"_id": cid}, {"$set": {"closes_at": closes}}, upsert=True)
    event = f"Company band karne ko kaha: {closes[:10]} ko band hogi" if owner else "Account band karne ki maang (Owner ki manzoori ke liye)"
    await create_audit_log(cid, "account_close", row["id"], "ask", user["id"], user.get("name", ""), after_data={"event": event, "via": via})
    return await mine(user)


async def cancel(user: dict) -> dict:
    """The person takes back the own open ask; the Owner's also takes back the company's closing day."""
    cid = user["company_id"]
    row = await asks.find_one_and_update({"company_id": cid, "user_id": user["id"], "open": True},
                                         {"$set": {"status": "cancelled", "decided_at": now(), "decided_by": user["id"]}, "$unset": {"open": ""}})
    if not row:
        raise HTTPException(404, "Koi khuli maang nahi hai.")
    if row["kind"] == "company":
        await box.update_one({"_id": cid}, {"$unset": {"closes_at": ""}})
    await create_audit_log(cid, "account_close", row["id"], "cancel", user["id"], user.get("name", ""), after_data={"event": "Band karne ki maang wapas li"})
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
    """The staff asks waiting for this Owner, oldest first."""
    rows = await asks.find({"company_id": owner_only(user)["company_id"], "kind": "staff", "open": True}, HIDE).sort("asked_at", 1).to_list(200)
    return {"asks": rows}


async def decide(user: dict, ask_id: str, approve: bool, pin: str) -> dict:
    """The Owner (own PIN) approves: the staff account closes now (no sign-in; sessions and linked phones stop). Or declines it."""
    cid = owner_only(user)["company_id"]
    await user_pin.check(user, pin, wrong=403)
    row = await asks.find_one_and_update({"company_id": cid, "id": ask_id, "kind": "staff", "open": True},
                                         {"$set": {"status": "approved" if approve else "declined", "decided_at": now(), "decided_by": user["id"]},
                                          "$unset": {"open": ""}}, return_document=ReturnDocument.AFTER)
    if not row:
        raise HTTPException(404, "Yeh maang ab khuli nahi hai.")
    if approve:
        await raw_db.users.update_one({"company_id": cid, "id": row["user_id"], "is_owner": {"$ne": True}},
                                      {"$set": {"status": "closed", "closed_at": now(), "closed_by": user["id"]}, "$inc": {"pin_version": 1}})
        await raw_db.owner_app_links.update_many({"company_id": cid, "user_id": row["user_id"], "status": {"$in": ["waiting", "linked"]}}, {"$set": {
            "status": "unlinked", "unlinked_at": now(), "unlinked_via": "account_closed", "code_print": None, "device_print": None}})
        await raw_db.user_pins.update_one({"company_id": cid, "user_id": row["user_id"]}, {"$set": {"pin_hash": None, "closed_at": now()}})   # the PIN goes
    event = f"{row['user_name']} ka account band kiya (maang manzoor)" if approve else f"{row['user_name']} ki account band karne ki maang mana ki"
    await create_audit_log(cid, "account_close", row["id"], "approve" if approve else "decline", user["id"], user.get("name", ""), after_data={"event": event})
    return await waiting(user)
