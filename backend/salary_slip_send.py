"""Salary Phase 2 (plan 12 Dec, B3): slips to staff on WhatsApp, one tap each, free. A tap makes a private link to that one slip's PDF (no login,
30 days) and opens WhatsApp on the staff member's number with a ready message; the person presses Send. A new link replaces the old one; a
cancelled slip's link stops. No WhatsApp account or paid service is used."""
import hashlib
import secrets
import uuid
from datetime import UTC, date, datetime, timedelta

from fastapi import HTTPException

from access_control.salary_scope import assert_salary_record, salary_scope
from deps import create_audit_log, db, raw_db
from supplier_settlement import money

LINK_DAYS, LINK_OPENS = 30, 60
GONE = "Yeh slip link ab nahi chalta (30 din poore, nayi link aa gayi, ya slip cancel hui). Office se nayi link maangiye."
PATH = "/api/salary-slip-link/"


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def now() -> datetime:
    return datetime.now(UTC)


def label(month: str) -> str:
    return date.fromisoformat(month + "-01").strftime("%b %Y")


def phone_of(*values) -> str:
    """WhatsApp number with the country code (India 91) or "" when none."""
    for value in values:
        digits = "".join(ch for ch in str(value or "") if ch.isdigit())
        if len(digits) == 11 and digits.startswith("0"):
            digits = digits[1:]
        if len(digits) == 10:
            return "91" + digits
        if len(digits) == 12 and digits.startswith("91"):
            return digits
    return ""


async def send_list(user: dict, month: str) -> dict:
    cid = user["company_id"]
    slips = await db.salary_slips.find({"company_id": cid, "month": month, "cancelled": {"$ne": True}, "checked_status": {"$ne": "rejected"},
                                        **salary_scope(user)}, {"_id": 0, "id": 1, "staff_id": 1, "staff_name": 1, "net_salary": 1, "checked_status": 1}
                                       ).sort("staff_name", 1).to_list(2000)
    staff = {s["id"]: s for s in await db.salary_staff.find({"company_id": cid, "id": {"$in": [s["staff_id"] for s in slips]}},
                                                            {"_id": 0, "id": 1, "phone": 1, "masters_party_id": 1}).to_list(2000)}
    parties = {p["id"]: p for p in await db.parties.find({"company_id": cid, "id": {"$in": [s.get("masters_party_id") for s in staff.values() if s.get("masters_party_id")]}},
                                                         {"_id": 0, "id": 1, "phone": 1, "mobile": 1}).to_list(2000)}
    sent = {}
    async for link in db.salary_slip_links.find({"company_id": cid, "slip_id": {"$in": [s["id"] for s in slips]}, "revoked_at": None},
                                               {"_id": 0, "slip_id": 1, "sent_at": 1, "sent_by_name": 1, "until": 1, "opens": 1}):
        sent[link["slip_id"]] = link
    rows, no_phone = [], []
    for s in slips:
        st = staff.get(s["staff_id"]) or {}
        party = parties.get(st.get("masters_party_id")) or {}
        phone = phone_of(st.get("phone"), party.get("phone"), party.get("mobile"))
        link = sent.get(s["id"])
        row = {"slip_id": s["id"], "staff_name": s["staff_name"], "net": money(s.get("net_salary") or 0), "checked": s.get("checked_status") == "checked",
               "phone": phone, "sent_at": (link or {}).get("sent_at"), "sent_by": (link or {}).get("sent_by_name"), "opens": (link or {}).get("opens", 0),
               "link_live": bool(link and _until(link) > now())}
        (rows if phone else no_phone).append(row)
    return {"month": month, "label": label(month), "rows": rows, "no_phone": no_phone}


def _until(link: dict) -> datetime:
    until = link["until"]
    return (datetime.fromisoformat(until) if isinstance(until, str) else until).replace(tzinfo=UTC)


async def make_link(user: dict, slip_id: str) -> dict:
    """The tap: a fresh private link (the old one stops) and the ready WhatsApp message."""
    cid = user["company_id"]
    slip = await db.salary_slips.find_one({"id": slip_id, "company_id": cid}, {"_id": 0})
    if not slip:
        raise HTTPException(404, "Slip nahi mili")
    assert_salary_record(user, slip)
    if slip.get("cancelled") or slip.get("checked_status") == "rejected":
        raise HTTPException(409, "Cancel / rejected slip nahi bheji jaati")
    stamp = now()
    await db.salary_slip_links.update_many({"company_id": cid, "slip_id": slip_id, "revoked_at": None}, {"$set": {"revoked_at": stamp.isoformat()}})
    token = secrets.token_urlsafe(32)
    link = {"id": str(uuid.uuid4()), "company_id": cid, "slip_id": slip_id, "staff_id": slip["staff_id"], "month": slip["month"],
            "token_hash": digest(token), "until": (stamp + timedelta(days=LINK_DAYS)).isoformat(), "opens": 0, "revoked_at": None,
            "sent_at": stamp.isoformat(), "sent_by": user["id"], "sent_by_name": user.get("name", "")}
    await db.salary_slip_links.insert_one(link)
    await create_audit_log(cid, "salary_slip", slip_id, "share_link", user["id"], user.get("name", ""),
                           after_data={"staff": slip["staff_name"], "month": slip["month"], "until": link["until"], "how": "WhatsApp (one tap)"})
    company = await db.companies.find_one({"id": cid}, {"_id": 0, "name": 1}) or {}
    first = (slip["staff_name"] or "").split(" ")[0]
    text = (f"Namaste {first} ji, {label(slip['month'])} ki salary slip.\nNet pay: ₹{money(slip.get('net_salary') or 0):,.2f}\n"
            f"Slip PDF ({LINK_DAYS} din tak khulegi):")
    return {"path": PATH + token, "text": text, "sign": company.get("name") or "", "until": link["until"], "sent_at": link["sent_at"]}


async def open_link(token: str) -> tuple[dict, dict]:
    """No sign-in: the long random link is the key. Only while fresh, not replaced, the slip live and the company not under Emergency Lock."""
    from emergency_lock import is_locked
    link = await raw_db.salary_slip_links.find_one({"token_hash": digest(token or "")}, {"_id": 0}) if token and len(token) < 100 else None
    if not link or link.get("revoked_at") or _until(link) < now() or (link.get("opens") or 0) >= LINK_OPENS:
        raise HTTPException(404, GONE)
    if await is_locked(link["company_id"]):
        raise HTTPException(404, GONE)
    slip = await raw_db.salary_slips.find_one({"id": link["slip_id"], "company_id": link["company_id"]}, {"_id": 0})
    if not slip or slip.get("cancelled") or slip.get("checked_status") == "rejected":
        raise HTTPException(404, GONE)
    await raw_db.salary_slip_links.update_one({"id": link["id"]}, {"$inc": {"opens": 1}, "$set": {"last_open": now().isoformat()}})
    return link, slip
