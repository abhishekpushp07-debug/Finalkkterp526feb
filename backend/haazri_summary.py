"""Evening Haazri Summary (owner 2026-11-26): at 8 PM IST each site's day goes to its in-charge — an app alert to the chosen
employee, and an email to the site contact (and to the employee when their profile has an email). The site phone number is kept
for a later WhatsApp / SMS step; nothing goes to a phone yet. Rupee amounts are never mailed: only people, work and what is missing."""
import asyncio
import re
from datetime import datetime, timezone
from html import escape

from fastapi import HTTPException

from deps import db, raw_db, create_audit_log
from labour_register import clean, site_ids_of, today
from labour_reports import RECENT_DAYS, site_day

EMAIL = re.compile(r"^[^@\s]{1,64}@[^@\s]+\.[a-z]{2,}$", re.I)
PUBLIC = {"_id": 0, "history": 0}


def is_owner(user):
    return bool(user.get("is_owner") or user.get("is_super_admin"))


def owner_only(user):
    if not is_owner(user):
        raise HTTPException(403, "Sirf owner haazri summary ke log badal sakte hain")


async def active_sites(user):
    q = {"company_id": user["company_id"], "status": "active"}
    scope = site_ids_of(user)
    if scope:
        q["id"] = {"$in": scope}
    return await db.sites.find(q, {"_id": 0, "id": 1, "name": 1}).sort("name", 1).to_list(500)


def can_see_site(person, site_id):
    assigned = person.get("assigned_site_ids") or []
    return not assigned or site_id in assigned   # no assigned site = all sites (owner rule A07)


async def employees(company_id):
    return await db.users.find({"company_id": company_id, "status": "approved"},
                               {"_id": 0, "id": 1, "name": 1, "phone": 1, "email": 1, "assigned_site_ids": 1, "is_owner": 1}).sort("name", 1).to_list(1000)


async def contacts(user):
    cid = user["company_id"]
    sites, people, docs = await asyncio.gather(active_sites(user), employees(cid),
                                               db.site_haazri_contacts.find({"company_id": cid}, PUBLIC).to_list(500))
    by_site = {d["site_id"]: d for d in docs}
    return {"sites": [{"site_id": s["id"], "site_name": s["name"], "contact": by_site.get(s["id"]) or {}} for s in sites],
            "employees": [{"id": p["id"], "name": p.get("name") or "", "phone": p.get("phone") or "", "has_email": bool(p.get("email")),
                           "site_ids": p.get("assigned_site_ids") or [], "is_owner": bool(p.get("is_owner"))} for p in people],
            "can_change": is_owner(user), "send_time": "20:00", "timezone": "Asia/Kolkata"}


async def save_contact(user, body):
    owner_only(user)
    cid = user["company_id"]
    site = await db.sites.find_one({"company_id": cid, "id": body.site_id, "status": "active"}, {"_id": 0, "id": 1, "name": 1})
    if not site:
        raise HTTPException(400, "Chalu site chuniye")
    person = None
    if body.employee_user_id:
        person = await db.users.find_one({"company_id": cid, "id": body.employee_user_id, "status": "approved"},
                                         {"_id": 0, "id": 1, "name": 1, "company_id": 1, "assigned_site_ids": 1, "is_owner": 1,
                                          "designation_id": 1, "rbac_version": 1, "access_revision": 1})
        if not person:
            raise HTTPException(400, "Employee chalu (approved) hona chahiye")
        if not can_see_site(person, site["id"]):
            raise HTTPException(400, f"{person['name']} ko {site['name']} ka access nahi hai; pehle Users me site dijiye")
        from access_control.service import load_access
        if "operations.labour_register.view" not in (await load_access(db, person))["permission_keys"]:
            raise HTTPException(400, f"{person['name']} ko Labour Register dekhne ka right nahi hai, to alert nahi dikhega; pehle Role Access me dijiye")
    phone = re.sub(r"\D", "", body.contact_phone or "")
    if phone and not re.fullmatch(r"(91)?[6-9]\d{9}", phone):
        raise HTTPException(400, "Phone 10 ank ka mobile number ho")
    email = (body.contact_email or "").strip().lower()
    if email and not EMAIL.match(email):
        raise HTTPException(400, "Email sahi nahi hai")
    if body.enabled and not (person or email):
        raise HTTPException(400, "Chalu karne ke liye employee ya email me se kam se kam ek dijiye")
    now = datetime.now(timezone.utc).isoformat()
    fields = {"employee_user_id": person["id"] if person else None, "employee_name": person["name"] if person else "",
              "contact_name": clean(body.contact_name, 80, "Naam"), "contact_phone": phone[-10:] if phone else "", "contact_email": email,
              "enabled": bool(body.enabled), "site_name": site["name"], "updated_at": now, "updated_by": user["id"],
              "updated_by_name": user.get("name", "")}
    before = await db.site_haazri_contacts.find_one({"company_id": cid, "site_id": site["id"]}, PUBLIC)
    await db.site_haazri_contacts.update_one(
        {"company_id": cid, "site_id": site["id"]},
        {"$set": fields, "$setOnInsert": {"created_at": now},
         "$push": {"history": {"$each": [{**fields, "at": now}], "$slice": -50}}}, upsert=True)
    after = await db.site_haazri_contacts.find_one({"company_id": cid, "site_id": site["id"]}, PUBLIC)
    await create_audit_log(cid, "site_haazri_contact", site["id"], "update" if before else "create", user["id"], user.get("name", ""),
                           before_data=before, after_data=after)
    return after


async def today_all(user):
    """Live: every chalu site of the user, today's people and missing contractors (for the settings screen)."""
    day, cid = today(), user["company_id"]
    sites = await active_sites(user)
    gate = asyncio.Semaphore(8)

    async def one(s):
        async with gate:
            return {"site_name": s["name"], **await site_day(cid, s["id"], day)}
    return {"day": day, "sites": await asyncio.gather(*[one(s) for s in sites])}


async def my_alert(user):
    """The app alert: shown to the chosen employee once the 8 PM summary for today exists; the figures are live, so a filled entry shows at once."""
    day, cid = today(), user["company_id"]
    sent = await db.haazri_daily.find({"company_id": cid, "day": day, "alert_user_ids": user["id"]}, {"_id": 0, "site_id": 1, "site_name": 1}).to_list(20)
    if not sent:
        return {"alert": None}
    # Still the in-charge and still switched on (the owner may change it after 8 PM).
    still = set(await db.site_haazri_contacts.distinct("site_id", {"company_id": cid, "enabled": True, "employee_user_id": user["id"],
                                                                   "site_id": {"$in": [s["site_id"] for s in sent]}}))
    scope = site_ids_of(user)
    sites = list({s["site_id"]: s for s in sent if s["site_id"] in still and (not scope or s["site_id"] in scope)}.values())
    lines = await asyncio.gather(*[site_day(cid, s["site_id"], day) for s in sites])
    return {"alert": {"day": day, "sites": [{"site_name": s["site_name"], **line} for s, line in zip(sites, lines)]}} if sites else {"alert": None}


# ── 8 PM run ──────────────────────────────────────────────────────────────────

def fmt(n):
    return f"{n:,.4f}".rstrip("0").rstrip(".")


def mail_html(company, site_name, day, s, link):
    from owner_mail import nice, red, shell, table
    rows = [[f"<b>{escape(c['party_name'])}</b>", fmt(c["headcount"]) + (f" (+{fmt(c['overtime'])} OT)" if c["overtime"] else ""),
             escape(", ".join(f"{b['service']} {fmt(b['headcount'])}" for b in c["by_service"]) or "—"),
             escape(", ".join(f"{w['service']} {fmt(w['quantity'])} {w['unit']}".strip() for w in c["work"]) or "—")] for c in s["contractors"]]
    body = table(["Contractor", "Log", "Haazri", "Kaam"], rows) if rows else '<p style="margin:0;font-size:14px">Aaj koi entry nahi aayi.</p>'
    if s["missing"]:
        body += (f'<p style="margin:16px 0 6px;font-size:14px">{red("Inki aaj entry nahi aayi")} (pichhle {RECENT_DAYS} din me aaye the):</p><ul style="font-size:14px;line-height:1.6">'
                 + "".join(f"<li>{escape(m['party_name'])} · aakhri entry {nice(m['last_date'])}</li>" for m in s["missing"]) + "</ul>")
    lead = (f"{nice(day)} · <b>{escape(site_name)}</b>: {len(s['contractors'])} contractor, <b>{fmt(s['headcount'])} log</b> "
            f"({fmt(s['man_days'])} man-din). Jo entry baaki hai, aaj hi Labour Register me bhar dijiye.")
    return shell(company, "Aaj ki haazri", lead, body, link, "Labour Register kholiye" if link else "")


async def send_company(cid, day, docs, manual=False):
    from owner_mail import company_name, deliver, nice
    settings = await raw_db.owner_alert_settings.find_one({"company_id": cid}, {"_id": 0, "app_url": 1}) or {}
    link = f"{settings['app_url']}/labour-register" if (settings.get("app_url") or "").startswith("https://") else None
    company, people = await company_name(cid), {p["id"]: p for p in await employees(cid)}
    active = set(await raw_db.sites.distinct("id", {"company_id": cid, "status": "active", "id": {"$in": [d["site_id"] for d in docs]}}))
    sent = []
    for doc in (d for d in docs if d["site_id"] in active):
        s = await site_day(cid, doc["site_id"], day)
        person = people.get(doc.get("employee_user_id"))
        to = [e for e in dict.fromkeys([doc.get("contact_email"), (person or {}).get("email")]) if e]
        results = []
        for email in to:
            key = f"{doc['site_id']}:{day}:{email}" + (f":{datetime.now(timezone.utc).isoformat()}" if manual else "")
            r = await deliver(cid, "haazri_test" if manual else "haazri", key, email, f"Aaj ki haazri: {doc.get('site_name') or 'Site'} · {nice(day)}",
                              mail_html(company, doc.get("site_name") or "Site", day, s, link))
            results.append({"email": email, "status": (r or {}).get("status", "already_sent"), "error": (r or {}).get("error")})
        record = {"company_id": cid, "site_id": doc["site_id"], "site_name": doc.get("site_name") or "", "day": day,
                  "alert_user_ids": [person["id"]] if person else [], "headcount": s["headcount"], "contractors": len(s["contractors"]),
                  "missing": len(s["missing"]), "emails": results, "sent_at": datetime.now(timezone.utc).isoformat(), "manual": manual}
        # A test send keeps its own record, so the 8 PM run's record (and its audit) is never overwritten.
        await raw_db.haazri_daily.update_one({"_id": f"{cid}:{doc['site_id']}:{day}" + (":test" if manual else "")}, {"$set": record}, upsert=True)
        sent.append(record)
    return sent


async def run_evening(run_id=None):
    """8 PM IST cron: every company, every site whose summary is chalu. One record per site per day; a mail goes once."""
    day = today()
    docs = await raw_db.site_haazri_contacts.find({"enabled": True}, PUBLIC).to_list(None)
    live = set(await raw_db.companies.distinct("id", {"id": {"$in": list({d["company_id"] for d in docs})},
                                                      "ceo_status": {"$nin": ["disabled", "archived"]}}))
    import emergency_lock
    live -= await emergency_lock.locked_ids()   # Emergency Lock: no summary or alert for a closed company
    by_company = {}
    for d in docs:
        if d["company_id"] in live:
            by_company.setdefault(d["company_id"], []).append(d)
    gate = asyncio.Semaphore(4)

    async def one(cid, rows):
        async with gate:
            return await send_company(cid, day, rows)
    done = await asyncio.gather(*[one(cid, rows) for cid, rows in by_company.items()])
    return {"day": day, "companies": len(by_company), "sites": sum(len(d) for d in done)}


async def send_now(user, site_id=None):
    """Owner: send today's summary right now (a test send; the 8 PM mail still goes)."""
    owner_only(user)
    q = {"company_id": user["company_id"], "enabled": True, **({"site_id": site_id} if site_id else {})}
    docs = await db.site_haazri_contacts.find(q, PUBLIC).to_list(500)
    if not docs:
        raise HTTPException(400, "Kisi chalu site par summary set nahi hai")
    return {"day": today(), "sent": await send_company(user["company_id"], today(), docs, manual=True)}


async def ensure_indexes():
    await db.site_haazri_contacts.create_index([("company_id", 1), ("site_id", 1)], unique=True, name="haazri_contact_site")
    await db.site_haazri_contacts.create_index([("enabled", 1), ("company_id", 1)], name="haazri_contact_enabled")
    await raw_db.haazri_daily.create_index([("company_id", 1), ("day", 1), ("alert_user_ids", 1)], name="haazri_alert_lookup")
