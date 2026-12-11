"""Morning Control Email (owner plan 12): every day at 7:00 AM IST the Control Desk numbers go to up to 3 confirmed owner
addresses. Only counts and totals: no party name, no entry detail, no attachment. A green line when nothing is red, so a
mail that does not come is itself a signal. An address gets mails only after its own confirm link; every mail can stop itself."""
import hashlib
import secrets
from datetime import date, datetime, timezone
from html import escape

from fastapi import HTTPException

import owner_mail
from deps import raw_db

MAX_ADDRESSES = 3
LIVE = ["pending", "active"]
PUBLIC = {"_id": 0, "email": 1, "status": 1, "added_at": 1, "added_by_name": 1, "confirmed_at": 1, "stopped_at": 1, "stopped_by": 1}
TEST_GAP_SECONDS = 60


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def stamp():
    return datetime.now(timezone.utc).isoformat()


def today():
    return datetime.now(owner_mail.IST).date().isoformat()


async def ensure_indexes():
    await raw_db.morning_mail_recipients.create_index([("company_id", 1), ("status", 1)], name="morning_company_status")
    await raw_db.morning_mail_recipients.create_index("confirm_hash", name="morning_confirm", sparse=True)
    await raw_db.morning_mail_recipients.create_index("stop_hashes", name="morning_stop_links")


def link(base, path, token):
    return f"{base}{path}?t={token}"


async def state(cid):
    people = await raw_db.morning_mail_recipients.find({"company_id": cid, "status": {"$in": LIVE + ["stopped"]}}, PUBLIC).sort("added_at", 1).to_list(20)
    recent = await raw_db.owner_mail_log.find({"company_id": cid, "kind": {"$in": ["morning", "morning_confirm", "morning_test"]}},
                                              {"_id": 0, "kind": 1, "to": 1, "status": 1, "error": 1, "at": 1}).sort("at", -1).limit(10).to_list(10)
    last = next((m for m in recent if m["kind"] in ("morning", "morning_test")), None)
    paused = last["error"] if last and last.get("status") == "failed" and last.get("error") in owner_mail.PAUSED.values() else None
    return {"recipients": [p for p in people if p["status"] in LIVE] + [p for p in people if p["status"] == "stopped"][-5:],
            "max": MAX_ADDRESSES, "schedule": "Roz subah 7:00 baje (IST)", "recent": recent, "paused": paused}


async def add(user, email, app_url):
    cid, email = user["company_id"], email.strip().lower()
    if not app_url:
        raise HTTPException(400, "App ko uske apne address se kholkar pata jodiye (confirm link usi address par jayega)")
    rid = f"{cid}:{email}"
    old = await raw_db.morning_mail_recipients.find_one({"_id": rid}, {"_id": 0, "status": 1})
    if old and old["status"] in LIVE:
        raise HTTPException(409, "Yeh pata pehle se list me hai")
    if await raw_db.morning_mail_recipients.count_documents({"company_id": cid, "status": {"$in": LIVE}}) >= MAX_ADDRESSES:
        raise HTTPException(409, f"Zyada se zyada {MAX_ADDRESSES} pate rakh sakte hain; pehle koi pata hataiye")
    confirm = secrets.token_urlsafe(32)
    await raw_db.morning_mail_recipients.update_one({"_id": rid}, {"$set": {
        "company_id": cid, "email": email, "status": "pending", "confirm_hash": digest(confirm), "stop_hashes": [], "app_url": app_url,
        "added_by": user["id"], "added_by_name": user.get("name", ""), "added_at": stamp(), "confirmed_at": None, "stopped_at": None, "stopped_by": None}},
        upsert=True)
    company = await owner_mail.company_name(cid)
    body = (f'<p style="margin:0;font-size:14px;line-height:1.6">{escape(user.get("name") or "Owner")} ne yeh pata {escape(company)} ke '
            f'<b>roz subah 7 baje</b> ke Control email ke liye joda hai. Neeche ka button dabakar confirm kijiye; uske baad hi mail aayegi.</p>'
            f'<p style="margin:12px 0 0;font-size:12px;color:#64748b">Aapne nahi joda? Is mail ko chhod dijiye; bina confirm koi mail nahi aayegi.</p>')
    html = owner_mail.shell(company, "Subah ka Control email: confirm kijiye", "Ek baar confirm karna zaroori hai.", body,
                            link(app_url, "/morning-mail/confirm", confirm), "Haan, mujhe roz mail bhejo")
    result = await owner_mail.deliver(cid, "morning_confirm", f"{email}:{stamp()}", email, f"{company} · Subah ka Control email confirm kijiye", html)
    sent = bool(result and result["status"] == "sent")
    return {"message": f"Confirm link {email} par bheja gaya" if sent else f"Pata jud gaya, par confirm mail nahi gayi: {(result or {}).get('error') or 'dobara koshish kijiye'}",
            "sent": sent, **await state(cid)}


async def remove(user, email):
    cid = user["company_id"]
    done = await raw_db.morning_mail_recipients.update_one(
        {"_id": f"{cid}:{email.strip().lower()}", "status": {"$in": LIVE}},
        {"$set": {"status": "stopped", "stopped_at": stamp(), "stopped_by": user.get("name") or "owner"}, "$unset": {"confirm_hash": ""}})
    if not done.matched_count:
        raise HTTPException(404, "Yeh pata list me nahi hai")
    return {"message": "Pata hata diya; is par ab mail nahi jayegi", **await state(cid)}


async def by_link(field, token):
    if not token or len(token) > 200:
        raise HTTPException(404, "Link purana ya galat hai")
    doc = await raw_db.morning_mail_recipients.find_one({field: digest(token)}, {"_id": 1, "company_id": 1, "email": 1, "status": 1})
    if not doc:
        raise HTTPException(404, "Link purana ya galat hai")
    return doc


def masked(email):
    name, _, host = email.partition("@")
    return f"{name[:2]}***@{host}"


async def confirm(token):
    doc = await by_link("confirm_hash", token)
    if doc["status"] != "pending":
        raise HTTPException(409, "Yeh link pehle hi kaam me aa chuka hai")
    await raw_db.morning_mail_recipients.update_one({"_id": doc["_id"], "status": "pending"},
                                                     {"$set": {"status": "active", "confirmed_at": stamp()}})   # hash kept: a reused link says "already used"
    return {"message": "Confirm ho gaya. Kal subah 7 baje se roz mail aayegi.", "email": masked(doc["email"]),
            "company": await owner_mail.company_name(doc["company_id"])}


async def stop(token):
    doc = await by_link("stop_hashes", token)
    if doc["status"] in LIVE:
        await raw_db.morning_mail_recipients.update_one({"_id": doc["_id"]}, {"$set": {"status": "stopped", "stopped_at": stamp(), "stopped_by": "email link"},
                                                                             "$unset": {"confirm_hash": ""}})
    return {"message": "Subah ka email band ho gaya. Owner chahe to Control Desk se dobara jod sakte hain.", "email": masked(doc["email"])}


# ---------- the mail ----------
def fy_start(day):
    d = date.fromisoformat(day)
    return date(d.year if d.month >= 4 else d.year - 1, 4, 1).isoformat()


async def figures(cid, day):
    """The Control Desk's own numbers (Operations Summary, financial year so far), read as the company owner."""
    from control_dashboards import operations_summary
    from universal_book.monthly import owner_of
    owner = await owner_of(cid)
    if not owner:
        return None
    data = await operations_summary(owner, fy_start(day), day)
    inactive = await raw_db.sites.count_documents({"company_id": cid, "status": "inactive"})
    from photo_archive import mail_lines as archive_lines
    from site_photo_purge import mail_lines
    from salary_auto import mail_lines as salary_lines
    return {"summary": data["sections"]["summary"], "alerts": data["sections"]["alerts"], "inactive_sites": inactive,
            "photo_lines": await mail_lines(cid) + await archive_lines(cid) + await salary_lines(cid)}


def body_of(company, day, f, base):
    s, alerts = f["summary"], f["alerts"]
    reds, ambers = [a for a in alerts if a["severity"] == "high"], [a for a in alerts if a["severity"] == "medium"]
    cards = [("Waiting for a decision", f"{s.get('waiting_count', 0):,}", f"Oldest {s.get('oldest_waiting_days', 0):,} days"),
             ("Waiting for checker", f"{s.get('pending_count', 0):,}", f"₹{s.get('pending_amount', 0):,.2f}"),
             ("Waiting 30+ days", f"{s.get('over_30_count', 0):,}", "Sabse purani pehle"),
             ("Rejected, not corrected", f"{s.get('rejected_count', 0):,}", "Operator ke paas"),
             ("Exceptions", f"{s.get('exception_count', 0):,}", "Late · duplicate · reversed"),
             ("Checked this year", "—" if s.get("checked_pct") is None else f"{float(s['checked_pct']):.1f}%", f"{s.get('entry_count', 0):,} entries")]
    rows = [[escape(name), f"<b style=\"font-size:16px\">{escape(value)}</b>", f"<span style=\"color:#64748b\">{escape(sub)}</span>"] for name, value, sub in cards]
    html = owner_mail.table(["Control Desk", "Abhi", ""], rows)
    if reds:
        html += ('<p style="margin:20px 0 8px;font-size:13px;font-weight:700;color:#b91c1c">Aaj ke laal alert</p>'
                 + owner_mail.table(["Alert", "Ginti"], [[escape(a["alert"]), owner_mail.red(f"{a['count']:,}")] for a in reds]))
    else:
        html += ('<p style="margin:20px 0 0;padding:10px 14px;border-radius:10px;background:#ecfdf5;color:#047857;font-size:14px;font-weight:700">'
                 'Sab theek: aaj koi laal alert nahi hai.</p>')
    html += f'<p style="margin:12px 0 0;font-size:13px;color:#92400e">Amber alert: <b>{sum(a["count"] for a in ambers):,}</b></p>'
    if f["inactive_sites"]:
        html += f'<p style="margin:8px 0 0;font-size:13px;color:#475569">Inactive sites: <b>{f["inactive_sites"]:,}</b></p>'
    for text, red in f.get("photo_lines") or []:
        html += f'<p style="margin:4px 0 0;font-size:13px;color:{"#b91c1c" if red else "#475569"}">{escape(text)}</p>'
    lead = (f"{owner_mail.nice(day)} subah tak ki sthiti (financial year {owner_mail.nice(fy_start(day))} se). "
            + (owner_mail.red(f"{len(reds)} laal alert") + " par aaj dhyan dijiye." if reds else "Koi laal alert nahi."))
    return owner_mail.shell(company, "Subah ka Control email", lead, html + "{{STOP}}", f"{base}/reports", "Open Control Desk")


def with_stop(html, base, token):
    return html.replace("{{STOP}}", f'<p style="margin:20px 0 0;font-size:12px;color:#64748b">Yeh mail nahi chahiye? '
                                    f'<a href="{escape(link(base, "/morning-mail/stop", token), quote=True)}" style="color:#64748b">Yeh email band karo</a></p>')


async def send_company(cid, day, test=False):
    """One mail per confirmed address per day (the log row is the claim, so a repeated cron never mails twice)."""
    people = await raw_db.morning_mail_recipients.find({"company_id": cid, "status": "active"}, {"_id": 1, "email": 1, "app_url": 1}).to_list(MAX_ADDRESSES)
    if not people:
        return []
    f = await figures(cid, day)
    if not f:
        return []
    company = await owner_mail.company_name(cid)
    subject = f"{company} · Subah ka Control email · {owner_mail.nice(day)}"
    results = []
    for p in people:
        stop_token = secrets.token_urlsafe(32)   # each mail its own stop link; the last 60 mails' links all work
        await raw_db.morning_mail_recipients.update_one({"_id": p["_id"]}, {"$push": {"stop_hashes": {"$each": [digest(stop_token)], "$slice": -60}}})
        html = with_stop(body_of(company, day, f, p["app_url"]), p["app_url"], stop_token)
        key = f"test:{stamp()}:{p['email']}" if test else f"{day}:{p['email']}"
        results.append({"email": p["email"], **((await owner_mail.deliver(cid, "morning_test" if test else "morning", key, p["email"], subject, html)) or {"status": "already_sent"})})
    return results


async def send_test(user):
    cid = user["company_id"]
    since = datetime.fromtimestamp(datetime.now(timezone.utc).timestamp() - TEST_GAP_SECONDS, timezone.utc).isoformat()
    if await raw_db.owner_mail_log.find_one({"company_id": cid, "kind": "morning_test", "at": {"$gte": since}}, {"_id": 1}):
        raise HTTPException(429, "Test mail abhi bheji gayi hai. Ek minute baad dobara bhejiye.")
    results = await send_company(cid, today(), test=True)
    if not results:
        raise HTTPException(400, "Pehle koi pata jodiye aur us pate se confirm kijiye")
    sent = [r["email"] for r in results if r.get("status") == "sent"]
    if not sent:
        raise HTTPException(503, next((r.get("error") for r in results if r.get("error")), None) or "Test mail nahi gayi")
    return {"message": f"Test mail {', '.join(sent)} par bhej di gayi", **await state(cid)}


async def run_morning(run_id=None):
    """7:00 AM IST cron: every live company that has a confirmed address."""
    day = today()
    cids = await raw_db.morning_mail_recipients.distinct("company_id", {"status": "active"})
    live = await raw_db.companies.distinct("id", {"id": {"$in": cids}, "ceo_status": {"$nin": ["disabled", "archived"]}})
    import emergency_lock
    closed = await emergency_lock.locked_ids()   # Emergency Lock: no mail for a closed company
    for cid in (c for c in live if c not in closed):
        try:
            await send_company(cid, day)
        except Exception:
            owner_mail.logger.exception("MORNING_MAIL_FAILED company=%s", cid)
