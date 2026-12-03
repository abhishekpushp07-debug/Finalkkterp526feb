"""Monthly Client Pack (owner rule 2026-12-03): in the first nights of a month, last month's PDF of the client's ticked reports for the
sites the Owner chose. It is read exactly like the client's own portal (same pipeline, same guard), kept in the file store, listed in the
portal, and one mail carries only a download link (no figures). The link works 30 days; Off / client closed / portal Off stop it at once."""
import asyncio
import logging
import re
import secrets
import uuid
from datetime import UTC, date, datetime, timedelta, timezone
from html import escape

from fastapi import HTTPException
from pydantic import BaseModel, Field

import owner_mail
from deps import raw_db
from documents.drivers import choose, driver
from owner_app import registry

from . import files, ready, views
from .door import base_url, digest, is_open
from .logo import image as logo_image
from .store import (
    LIVE,
    actor,
    client_of,
    clients,
    history,
    log,
    need_boss,
    now,
    portal_of,
    sessions,
    site_ids_of,
    switch,
)

logger = logging.getLogger(__name__)
packs = raw_db.client_portal_packs
IST = timezone(timedelta(hours=5, minutes=30))
NIGHTS, LINK_DAYS, LINK_OPENS, STUCK_MINUTES = 5, 30, 30, 15
SKIP = {"ledger"}   # one Individual at a time: the pack keeps the summaries
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$", re.IGNORECASE)
GONE = "Yeh link ab nahi chalta. Apne portal me 'Monthly packs' se download kijiye."
_running = set()


class PackBody(BaseModel):
    enabled: bool = False
    email: str = Field("", max_length=200)
    sites: list[str] = Field(default_factory=list, max_length=200)


def pack_of(client):
    p = (client.get("portal") or {}).get("pack") or {}
    return {"enabled": bool(p.get("enabled")), "email": p.get("email") or "", "sites": list(p.get("sites") or []), "base": p.get("base") or ""}


def last_month(today):
    end = today.replace(day=1) - timedelta(days=1)
    return end.strftime("%Y-%m"), end.replace(day=1).isoformat(), end.isoformat()


def month_words(month):
    return date.fromisoformat(f"{month}-01").strftime("%B %Y")


def view(row, owner=False):
    out = {"id": row["id"], "month": row["month"], "month_words": month_words(row["month"]), "status": row["status"],
           "made_at": row["made_at"].isoformat() if row.get("made_at") else None, "sites": row.get("sites") or [], "reports": row.get("reports") or [],
           "size": row.get("size") or 0}
    if owner:
        out.update({"error": row.get("error"), "skipped": row.get("skipped") or [], "by": row.get("by"), "mail": row.get("mail"), "opens": row.get("opens") or 0,
                    "summary": row.get("summary") or []})
    return out


async def set_pack(user, request, client_id, body):
    need_boss(user)
    cid, (uid, name) = user["company_id"], actor(user)
    client = await client_of(cid, client_id)
    email = body.email.strip().lower()
    if body.enabled and not EMAIL.match(email):
        raise HTTPException(400, "Sahi email likhiye")
    wrong = set(body.sites) - set(await site_ids_of(cid, client_id))
    if wrong:
        raise HTTPException(400, "Yeh site is client ki nahi hai")
    host = base_url(request).split("://", 1)[-1]
    await clients.update_one({"company_id": cid, "id": client_id}, {"$set": {"portal.pack": {
        "enabled": body.enabled, "email": email, "sites": sorted(set(body.sites)), "base": f"https://{host}", "updated_at": now()}}})
    await history(cid, client_id, "Monthly pack On" if body.enabled else "Monthly pack Off", uid, name, email=email or None)
    return {"message": f"{client['name']}: monthly pack {'On · ' + email if body.enabled else 'Off'}"}


def queries(spec, sites, start, end):
    keys = {f["key"] for f in spec["filters"]}
    base = {"date_from": start, "date_to": end} if {"date_from", "date_to"} <= keys else {}
    if "limit" in keys:
        base["limit"] = "500"
    if "site" in keys:
        return [{**base, "site": s} for s in sites]
    return [{**base, "sites": ",".join(sites)} if "sites" in keys else base]


def summary_of(pages):
    """The Owner's card: every page of the pack with its first few figures, exactly as printed (the page's own tiles)."""
    out = []
    for title, page in pages:
        first = next((b for b in page.get("blocks") or [] if b and b.get("type") == "tiles"), None)
        figures = [{"label": t["label"], "value": t.get("value"), "kind": t.get("kind") or "text"} for t in (first or {}).get("items", [])[:4]]
        out.append({"title": title, "figures": figures})
    return out


def heading(page):
    applied = page.get("applied") or {}
    where = next((w["text"] for w in applied.get("filters") or [] if w["key"] in ("site", "sites")), "")
    return " · ".join(x for x in (page["report"]["name"], where, (applied.get("period") or {}).get("text")) if x)


async def read_all(app, cid, client, sites, start, end):
    from .checker import client_reader
    request, user, sid = await client_reader(app, cid, client["id"])
    ticks, pages, skipped = portal_of(client)["reports"], [], []
    try:
        for rid in ready.tickable():
            if rid not in ticks or rid in SKIP:
                continue
            spec = registry.REPORTS[rid]
            for query in queries(spec, sites, start, end):
                try:
                    page = await views.read(request, user, rid, query, count=False)
                    pages.append((heading(page), page))
                except HTTPException as error:
                    skipped.append(f"{spec['name']}: {error.detail}")
    finally:
        await sessions.update_one({"id": sid}, {"$set": {"status": "closed", "closed_at": now()}})
    return pages, skipped


async def make(app, cid, client_id, month, start, end, by):
    """One pack: read, PDF, file store. Older packs of the same month stay, marked replaced (the newest is the one shown)."""
    client = await clients.find_one({"company_id": cid, "id": client_id, **LIVE}, {"_id": 0})
    if not client:
        raise HTTPException(404, "Client company nahi mili")
    mine = await site_ids_of(cid, client_id)
    sites = [s for s in pack_of(client)["sites"] if s in mine] or mine
    if not sites:
        raise HTTPException(400, "Client ki koi site nahi")
    row = {"id": str(uuid.uuid4()), "company_id": cid, "client_id": client_id, "month": month, "period": {"from": start, "to": end}, "status": "making",
           "made_at": now(), "by": by, "opens": 0}
    await packs.insert_one({**row})
    try:
        names = {s["id"]: s["name"] for s in await raw_db.sites.find({"company_id": cid, "id": {"$in": sites}}, {"_id": 0, "id": 1, "name": 1}).to_list(None)}
        pages, skipped = await read_all(app, cid, client, sites, start, end)
        if not pages:
            raise HTTPException(400, "Pack me koi report nahi ban saki" + (f" ({skipped[0]})" if skipped else ""))
        company = (await raw_db.companies.find_one({"id": cid}, {"_id": 0, "name": 1}) or {}).get("name") or ""
        cover = {"client": client.get("portal_name") or client["name"], "title": f"Monthly report pack · {month_words(month)}",
                 "lines": [f"Sites: {', '.join(names[s] for s in sites if s in names)}", f"Period: {start} to {end} (stock, dues aur Work Programme: aaj tak)",
                           f"Reports: {len(pages)}", f"Prepared by {company} · {datetime.now(IST).strftime('%d %b %Y %H:%M')} IST · Read only"]}
        body = files.pack(cover, pages, await logo_image(cid, client_id))
        store = await choose()
        if not store:
            raise HTTPException(503, "File storage abhi jawab nahi de raha")
        path = await driver(store).put(f"client-packs/{cid}/{client_id}/{row['id']}.pdf", body, "application/pdf")
        done = {"status": "ready", "driver": store, "path": path, "size": len(body), "sites": [names.get(s, "") for s in sites], "site_ids": sites,
                "reports": list(dict.fromkeys(p["report"]["name"] for _, p in pages)), "report_ids": list(dict.fromkeys(p["report"]["id"] for _, p in pages)),
                "skipped": skipped, "summary": summary_of(pages)}
        await packs.update_one({"id": row["id"]}, {"$set": done})
        await packs.update_many({"company_id": cid, "client_id": client_id, "month": month, "id": {"$ne": row["id"]}, "status": "ready"},
                                {"$set": {"replaced": True}})
        return {**row, **done}
    except Exception as error:
        await packs.update_one({"id": row["id"]}, {"$set": {"status": "failed", "error": str(getattr(error, "detail", "") or type(error).__name__)[:300]}})
        raise


async def mail(cid, client, row, again=False):
    """The link mail. The log row is the claim: a cron delivered twice never mails twice; a failed mail is tried the next night."""
    p = pack_of(client)
    if not p["enabled"] or not EMAIL.match(p["email"]) or not p["base"].startswith("https://"):
        return None
    token = secrets.token_urlsafe(32)
    await packs.update_one({"id": row["id"]}, {"$set": {"link_hash": digest(token), "link_until": now() + timedelta(days=LINK_DAYS)}})
    words, name = month_words(row["month"]), client.get("portal_name") or client["name"]
    lead = f"<b>{escape(words)}</b> ki aapki report pack taiyar hai: {escape(', '.join(row.get('sites') or []))} · {len(row.get('reports') or [])} reports."
    body = ('<p style="margin:0;font-size:14px;line-height:1.5">Is mail me koi figure nahi hai. Neeche ke button se PDF download kijiye; '
            f'link {LINK_DAYS} din chalega. Yahi pack aapke portal me <b>Monthly packs</b> me bhi hai.</p>')
    html = owner_mail.shell(name, "Monthly report pack", lead, body, f"{p['base']}/api/client-portal/pack/{token}", "PDF download kijiye")
    key = f"{client['id']}:{row['month']}:{row['id']}" + (f":{now().isoformat()}" if again else "")
    result = await owner_mail.deliver(cid, "client_pack", key, p["email"], f"{name}: {words} report pack", html)
    if result:
        await packs.update_one({"id": row["id"]}, {"$set": {"mail": {"to": p["email"], "at": now().isoformat(), **result}}})
    return result


async def one_client(app, cid, client, today):
    month, start, end = last_month(today)
    row = await packs.find_one({"company_id": cid, "client_id": client["id"], "month": month, "status": "ready", "replaced": {"$ne": True}}, {"_id": 0})
    if not row:
        row = await make(app, cid, client["id"], month, start, end, "Automatic")
    elif (row.get("mail") or {}).get("status") == "sent":
        return "already mailed"
    result = await mail(cid, client, row)
    return (result or {}).get("status") or "no mail"


async def run_night(run_id, app, today=None):
    today = today or datetime.now(IST).date()
    if today.day > NIGHTS:
        return {}
    done = {}
    for row in await switch.find({"enabled": True}, {"_id": 1}).to_list(None):
        for client in await clients.find({"company_id": row["_id"], "portal.enabled": True, "portal.pack.enabled": True, **LIVE}, {"_id": 0}).to_list(None):
            if not await is_open(row["_id"], client):
                continue
            try:
                done[client["id"]] = await one_client(app, row["_id"], client, today)
            except Exception as error:  # one client's failure must not stop the others; the next night tries again
                logger.exception("CLIENT_PACK %s", client["id"])
                done[client["id"]] = f"failed: {getattr(error, 'detail', type(error).__name__)}"
    return done


async def make_now(user, app, client_id):
    """Owner's "Make and send now": last month's pack, made in the background (a minute or two), then mailed when the pack is On."""
    need_boss(user)
    cid, (uid, name) = user["company_id"], actor(user)
    client = await client_of(cid, client_id)
    if not await site_ids_of(cid, client_id):
        raise HTTPException(400, "Client ki koi site nahi")
    month, start, end = last_month(datetime.now(IST).date())

    async def work():
        try:
            row = await make(app, cid, client_id, month, start, end, f"Owner · {name}")
            fresh = await clients.find_one({"company_id": cid, "id": client_id, **LIVE}, {"_id": 0})
            if fresh and await is_open(cid, fresh):
                await mail(cid, fresh, row, again=True)
        except Exception:
            logger.exception("CLIENT_PACK_NOW %s", client_id)
    task = asyncio.create_task(work())
    _running.add(task)
    task.add_done_callback(_running.discard)
    await history(cid, client_id, "Monthly pack banaya", uid, name, month=month)
    return {"message": f"{client['name']}: {month_words(month)} ka pack ban raha hai (1-2 minute). Ban kar list me dikhega" +
                       (" aur mail jayegi." if pack_of(client)["enabled"] else ".")}


async def owner_list(user, client_id):
    need_boss(user)
    client = await client_of(user["company_id"], client_id)
    await packs.update_many({"company_id": user["company_id"], "client_id": client_id, "status": "making", "made_at": {"$lt": now() - timedelta(minutes=STUCK_MINUTES)}},
                            {"$set": {"status": "failed", "error": "Banate waqt server ruk gaya. Dobara banaiye."}})   # a restart mid-way never leaves it "making"
    rows = await packs.find({"company_id": user["company_id"], "client_id": client_id}, {"_id": 0}).sort("made_at", -1).to_list(24)
    return {"packs": [{**view(r, owner=True), "replaced": bool(r.get("replaced")),
                       "visible": r["status"] == "ready" and not r.get("replaced") and pack_of(client)["enabled"] and await still_fine(client, r)} for r in rows]}


async def still_fine(client, row, person=None):
    """A pack is given out only while everything in it is still the client's: its sites, and its reports ticked and not stopped
    (and, for one person of the client, every report in it is one of that person's own)."""
    if "site_ids" not in row or (person is not None and not set(row.get("report_ids") or []) <= set(person)):
        return False
    p = portal_of(client)
    sites = set(await site_ids_of(client["company_id"], client["id"]))
    return set(row.get("site_ids") or []) <= sites and all(r in p["reports"] and ready.top_of(r) not in p["paused"] for r in row.get("report_ids") or [])


async def pack_on(user):
    client = await clients.find_one({"company_id": user["company_id"], "id": views.who(user)["client_id"], **LIVE}, {"_id": 0})
    return client if client and pack_of(client)["enabled"] else None


async def client_list(user):
    c = views.who(user)
    client = await pack_on(user)
    if not client:
        return {"packs": []}
    rows = await packs.find({"company_id": user["company_id"], "client_id": c["client_id"], "status": "ready", "replaced": {"$ne": True}},
                            {"_id": 0}).sort("month", -1).to_list(12)
    return {"packs": [view(r) for r in rows if await still_fine(client, r, c["ticks"])]}


async def _file(row):
    try:
        return await driver(row["driver"]).get(row["path"])
    except HTTPException:
        raise HTTPException(503, "File storage abhi jawab nahi de raha. Thodi der baad koshish kijiye") from None


def file_name(row):
    return f"Monthly_pack_{row['month']}.pdf"


async def owner_file(user, client_id, pack_id):
    need_boss(user)
    row = await packs.find_one({"company_id": user["company_id"], "client_id": client_id, "id": pack_id, "status": "ready"}, {"_id": 0})
    if not row:
        raise HTTPException(404, "Pack nahi mila")
    return await _file(row), file_name(row)


async def client_file(user, pack_id):
    c = views.who(user)
    row = await packs.find_one({"company_id": user["company_id"], "client_id": c["client_id"], "id": pack_id, "status": "ready", "replaced": {"$ne": True}}, {"_id": 0})
    client = await pack_on(user) if row else None
    if not client or not await still_fine(client, row, c["ticks"]):
        raise HTTPException(404, "Pack nahi mila")
    await views.pace(user)
    content = await _file(row)
    await views.note(user, "download", file="Monthly pack PDF", month=row["month"])
    return content, file_name(row)


async def link_file(token):
    """The mail's link: only while the link is fresh, the pack is On and the client's portal is open."""
    row = await packs.find_one({"link_hash": digest(token), "status": "ready", "replaced": {"$ne": True}}, {"_id": 0}) if token else None
    if not row or row["link_until"].replace(tzinfo=UTC) < now():
        raise HTTPException(404, GONE)
    cid = row["company_id"]
    client = await clients.find_one({"company_id": cid, "id": row["client_id"], **LIVE}, {"_id": 0})
    if not client or not pack_of(client)["enabled"] or not await is_open(cid, client) or not await still_fine(client, row):
        raise HTTPException(403, "Yeh pack abhi band hai.")
    if (row.get("opens") or 0) >= LINK_OPENS:
        raise HTTPException(429, GONE)
    content = await _file(row)   # a storage hiccup does not use up an open
    await packs.update_one({"id": row["id"]}, {"$inc": {"opens": 1}})
    await log.insert_one({"id": str(uuid.uuid4()), "company_id": cid, "client_id": row["client_id"], "session_id": None, "staff_name": "Email link",
                          "preview": False, "kind": "download", "file": "Monthly pack PDF", "month": row["month"], "at": now()})
    await history(cid, row["client_id"], "Download", "client-pack-link", "Client Portal · Email link", file="Monthly pack PDF", month=row["month"])
    return content, file_name(row)
