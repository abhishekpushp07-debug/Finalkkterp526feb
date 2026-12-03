"""Client Universal Book (owner rule 2026-12-03): the Universal Report book of last month, only from the client's sites, as its own PDF and
its own mail (a link, no figures), and in the portal. Chapters (owner's choice): Current Status and site pages, stock and item pages,
Work Programme, purchases, dues, register and party pages; Definitions and Data checks always.
The book is read by the client's own site-limited reader, then narrowed: no Insights, budget or whole-company figure, no lender / bank /
government, no phone / GSTIN, a party's figures only from the client's sites; every page then goes through the portal's guard."""
import asyncio
import logging
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from html import escape

from fastapi import HTTPException
from pydantic import BaseModel

import owner_mail
from current_status_comparisons import combine
from deps import raw_db
from documents.drivers import choose, driver
from universal_book import book as ub
from universal_book.filters import BookState
from universal_book.pdf import render
from universal_book.sources import Ctx

from . import guard, views
from .door import digest, is_open
from .pack import (
    EMAIL,
    GONE,
    IST,
    LINK_DAYS,
    LINK_OPENS,
    NIGHTS,
    STUCK_MINUTES,
    last_month,
    month_words,
    pack_of,
)
from .people import client_types
from .store import (
    LIVE,
    actor,
    client_of,
    clients,
    history,
    log,
    need_boss,
    now,
    sessions,
    site_ids_of,
    switch,
)

logger = logging.getLogger(__name__)
books = raw_db.client_portal_books
CHAPTERS = ["status", "sites", "stock", "items", "wp", "purchases", "dues", "register", "parties", "definitions", "checks"]
NEEDS = {"current-status", "real-stock-status", "work-programme", "total-party-dues"}   # a person with a role sees the book only with all of these
PARTY_KEEPS = ("id", "name", "party_type")
NOT_HERE = {"Budget, Spent, Special Expense", "Company Insights card"}
COMPANY_ONLY = {"P2 Receivables", "BG Amount", "Interest Accrued"}   # the portal's Current Status leaves these out too (ready.COMPANY_ONLY_TILES)
_running = set()


class BookBody(BaseModel):
    enabled: bool = False


def book_of(client):
    return {"enabled": bool(((client.get("portal") or {}).get("book") or {}).get("enabled"))}


async def nothing(value):
    return value


class ClientCtx(Ctx):
    """The book's reader for one client: the same engines, narrowed to what a client may read."""

    def __init__(self, user, state, own):
        super().__init__(user, state)
        self.own = set(own)

    def analysis(self, span=None):   # Company Insights is a whole-company page: not in a client's book
        return self.once("no-analysis", lambda: nothing({"kpis": [], "grand_totals": {}, "profit_components": {}}))

    def budget(self, span=None):     # our own plan, not the client's (owner left Budget out)
        return self.once("no-budget", lambda: nothing({"totals": {"total_budget": 0, "total_auto_spent": 0, "total_special_expense": 0, "total_budget_left": 0}}))

    def budget_months(self):
        return self.once("no-budget-months", lambda: nothing({"heads": {}, "from": self.start, "whole": True}))

    def natives(self):               # "whole company" payables / receivables
        return self.once("no-natives", lambda: nothing({"sections": {}, "basis": ""}))

    def positions(self, span=None):
        """A party's figures only from the client's sites (an opening kept on another site or on none stays out); no phone / GSTIN."""
        async def load():
            data = await Ctx.positions(self, span)
            out = []
            for p in data["parties"]:
                rows = [r for r in p["rows"] if r["site_id"] in self.own]
                if rows:
                    out.append({**p, "party": {k: p["party"].get(k) for k in PARTY_KEEPS}, "rows": rows, "subtotal": combine(rows)})
            return {**data, "parties": out, "grand_total": combine([p["subtotal"] for p in out]), "warnings": [],
                    "incomplete": [{"party_name": "Ek individual", "reason": i["reason"]} for i in data["incomplete"]]}
        return self.once(("client-positions", span), load)


def tidy(blocks, key):
    """What the guard leaves, made tidy for a client: our own money's tiles out (as on the portal's Current Status), a table whose every
    column the guard took out removed, and words of chapters this book does not have."""
    out = []
    for x in blocks:
        if x.get("type") == "table" and not x.get("columns"):
            continue
        if x.get("type") == "tiles":
            x = {**x, "items": [t for t in x["items"] if t.get("label") not in COMPANY_ONLY]}
        if x.get("type") == "facts" and key == "definitions":
            x = {**x, "items": [i for i in x["items"] if i[0] not in NOT_HERE]}
        out.append(x)
    return out


async def read_book(cid, client, sites, start, end, user):
    """The guarded book (a page with a site outside the client's stops the whole book)."""
    state = BookState(site_ids=sites, party_types=await client_types(cid) or ["-"], date_from=start, date_to=end, sections=CHAPTERS)
    ctx = ClientCtx(user, state, sites)
    ub.check(state, await ctx.masters())
    built = await ub.build(user, state, ctx)
    lens = await guard.lens_for(cid, client["id"], sites, set())
    clean, leaks = guard.scrub(built, lens)
    if leaks:
        raise HTTPException(409, f"Privacy check ne book roki: {leaks[0]}")
    for section in clean["sections"]:
        section["blocks"] = tidy(section["blocks"], section["key"])
        for page in section["entities"]:
            page["blocks"] = tidy(page["blocks"], section["key"])
    clean["meta"].update({"title": "Universal Report", "company": client.get("portal_name") or client["name"], "address": "",
                          "generated_by": built["meta"]["company"]})
    return clean


async def make(app, cid, client_id, month, start, end, by):
    from .checker import client_reader
    client = await clients.find_one({"company_id": cid, "id": client_id, **LIVE}, {"_id": 0})
    if not client:
        raise HTTPException(404, "Client company nahi mili")
    mine = await site_ids_of(cid, client_id)
    sites = [s for s in pack_of(client)["sites"] if s in mine] or mine
    if not sites:
        raise HTTPException(400, "Client ki koi site nahi")
    row = {"id": str(uuid.uuid4()), "company_id": cid, "client_id": client_id, "month": month, "period": {"from": start, "to": end}, "status": "making",
           "made_at": now(), "by": by, "opens": 0}
    await books.insert_one({**row})
    try:
        _, user, sid = await client_reader(app, cid, client_id)
        try:
            built = await read_book(cid, client, sites, start, end, user)
        finally:
            await sessions.update_one({"id": sid}, {"$set": {"status": "closed", "closed_at": now()}})
        body, pages = render(built)
        store = await choose()
        if not store:
            raise HTTPException(503, "File storage abhi jawab nahi de raha")
        path = await driver(store).put(f"client-books/{cid}/{client_id}/{row['id']}.pdf", body, "application/pdf")
        names = {s["id"]: s["name"] for s in await raw_db.sites.find({"company_id": cid, "id": {"$in": sites}}, {"_id": 0, "id": 1, "name": 1}).to_list(None)}
        checks = built["meta"].get("checks") or {}
        done = {"status": "ready", "driver": store, "path": path, "size": len(body), "pages": pages, "site_ids": sites, "sites": [names.get(s, "") for s in sites],
                "chapters": [s["title"] for s in built["sections"]], "failed": built["meta"].get("failed") or [], "checks": checks}
        await books.update_one({"id": row["id"]}, {"$set": done})
        await books.update_many({"company_id": cid, "client_id": client_id, "month": month, "id": {"$ne": row["id"]}, "status": "ready"}, {"$set": {"replaced": True}})
        return {**row, **done}
    except Exception as error:
        await books.update_one({"id": row["id"]}, {"$set": {"status": "failed", "error": str(getattr(error, "detail", "") or type(error).__name__)[:300]}})
        raise


async def mail(cid, client, row, again=False):
    p = pack_of(client)
    if not book_of(client)["enabled"] or not EMAIL.match(p["email"]) or not p["base"].startswith("https://"):
        return None
    token = secrets.token_urlsafe(32)
    await books.update_one({"id": row["id"]}, {"$set": {"link_hash": digest(token), "link_until": now() + timedelta(days=LINK_DAYS)}})
    words, name = month_words(row["month"]), client.get("portal_name") or client["name"]
    lead = f"<b>{escape(words)}</b> ki aapki Universal Report book taiyar hai: {escape(', '.join(row.get('sites') or []))} · {row.get('pages') or 0} pages."
    body = ('<p style="margin:0;font-size:14px;line-height:1.5">Is mail me koi figure nahi hai. Neeche ke button se book (PDF) download kijiye; '
            f'link {LINK_DAYS} din chalega. Yahi book aapke portal me <b>Universal Book</b> me bhi hai.</p>')
    html = owner_mail.shell(name, "Universal Report book", lead, body, f"{p['base']}/api/client-portal/book/{token}", "Book download kijiye")
    key = f"{client['id']}:{row['month']}:{row['id']}" + (f":{now().isoformat()}" if again else "")
    result = await owner_mail.deliver(cid, "client_book", key, p["email"], f"{name}: {words} Universal Report", html)
    if result:
        await books.update_one({"id": row["id"]}, {"$set": {"mail": {"to": p["email"], "at": now().isoformat(), **result}}})
    return result


async def set_book(user, client_id, body):
    need_boss(user)
    cid, (uid, name) = user["company_id"], actor(user)
    client = await client_of(cid, client_id)
    if body.enabled and not EMAIL.match(pack_of(client)["email"]):
        raise HTTPException(400, "Pehle Monthly pack me client ka email likh kar Save kijiye")
    await clients.update_one({"company_id": cid, "id": client_id}, {"$set": {"portal.book": {"enabled": body.enabled, "updated_at": now()}}})
    await history(cid, client_id, "Universal Book On" if body.enabled else "Universal Book Off", uid, name)
    return {"message": f"{client['name']}: Universal Book {'On' if body.enabled else 'Off'}"}


async def run_night(run_id, app, today=None):
    today = today or datetime.now(IST).date()
    if today.day > NIGHTS:
        return {}
    month, start, end = last_month(today)
    done = {}
    for row in await switch.find({"enabled": True}, {"_id": 1}).to_list(None):
        for client in await clients.find({"company_id": row["_id"], "portal.enabled": True, "portal.book.enabled": True, **LIVE}, {"_id": 0}).to_list(None):
            if not await is_open(row["_id"], client):
                continue
            try:
                have = await books.find_one({"company_id": row["_id"], "client_id": client["id"], "month": month, "status": "ready", "replaced": {"$ne": True}}, {"_id": 0})
                if have and (have.get("mail") or {}).get("status") == "sent":
                    done[client["id"]] = "already mailed"
                    continue
                have = have or await make(app, row["_id"], client["id"], month, start, end, "Automatic")
                done[client["id"]] = ((await mail(row["_id"], client, have)) or {}).get("status") or "no mail"
            except Exception as error:  # one client's failure must not stop the others; the next night tries again
                logger.exception("CLIENT_BOOK %s", client["id"])
                done[client["id"]] = f"failed: {getattr(error, 'detail', type(error).__name__)}"
    return done


async def make_now(user, app, client_id):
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
            logger.exception("CLIENT_BOOK_NOW %s", client_id)
    task = asyncio.create_task(work())
    _running.add(task)
    task.add_done_callback(_running.discard)
    await history(cid, client_id, "Universal Book banayi", uid, name, month=month)
    return {"message": f"{client['name']}: {month_words(month)} ki Universal Book ban rahi hai (2-3 minute). Ban kar list me dikhegi" +
                       (" aur mail jayegi." if book_of(client)["enabled"] else ".")}


def view(row, owner=False):
    out = {"id": row["id"], "month": row["month"], "month_words": month_words(row["month"]), "status": row["status"],
           "made_at": row["made_at"].isoformat() if row.get("made_at") else None, "sites": row.get("sites") or [], "pages": row.get("pages") or 0,
           "chapters": row.get("chapters") or [], "size": row.get("size") or 0}
    if owner:
        out.update({"error": row.get("error"), "by": row.get("by"), "mail": row.get("mail"), "opens": row.get("opens") or 0, "checks": row.get("checks") or {},
                    "failed": row.get("failed") or [], "replaced": bool(row.get("replaced"))})
    return out


async def owner_list(user, client_id):
    need_boss(user)
    await client_of(user["company_id"], client_id)
    await books.update_many({"company_id": user["company_id"], "client_id": client_id, "status": "making", "made_at": {"$lt": now() - timedelta(minutes=STUCK_MINUTES)}},
                            {"$set": {"status": "failed", "error": "Banate waqt server ruk gaya. Dobara banaiye."}})
    rows = await books.find({"company_id": user["company_id"], "client_id": client_id}, {"_id": 0}).sort("made_at", -1).to_list(24)
    return {"books": [view(r, owner=True) for r in rows]}


async def still_fine(client, row, person=None):
    """Given out only while the book is On and its sites are still the client's (and, for a person with a role, all of NEEDS are theirs)."""
    if not book_of(client)["enabled"] or (person is not None and person.get("restricted") and not NEEDS <= set(person["ticks"])):
        return False
    return set(row.get("site_ids") or ["-"]) <= set(await site_ids_of(client["company_id"], client["id"]))


async def mine(user):
    return await clients.find_one({"company_id": user["company_id"], "id": views.who(user)["client_id"], **LIVE}, {"_id": 0})


async def client_list(user):
    c, client = views.who(user), await mine(user)
    if not client:
        return {"books": []}
    rows = await books.find({"company_id": user["company_id"], "client_id": c["client_id"], "status": "ready", "replaced": {"$ne": True}}, {"_id": 0}).sort("month", -1).to_list(12)
    return {"books": [view(r) for r in rows if await still_fine(client, r, c)]}


async def _file(row):
    try:
        return await driver(row["driver"]).get(row["path"])
    except HTTPException:
        raise HTTPException(503, "File storage abhi jawab nahi de raha. Thodi der baad koshish kijiye") from None


def file_name(row):
    return f"Universal_Report_{row['month']}.pdf"


async def owner_file(user, client_id, book_id):
    need_boss(user)
    row = await books.find_one({"company_id": user["company_id"], "client_id": client_id, "id": book_id, "status": "ready"}, {"_id": 0})
    if not row:
        raise HTTPException(404, "Book nahi mili")
    return await _file(row), file_name(row)


async def client_file(user, book_id):
    c, client = views.who(user), await mine(user)
    row = await books.find_one({"company_id": user["company_id"], "client_id": c["client_id"], "id": book_id, "status": "ready", "replaced": {"$ne": True}}, {"_id": 0})
    if not row or not client or not await still_fine(client, row, c):
        raise HTTPException(404, "Book nahi mili")
    await views.pace(user)
    content = await _file(row)
    await views.note(user, "download", file="Universal Report PDF", month=row["month"])
    return content, file_name(row)


async def link_file(token):
    row = await books.find_one({"link_hash": digest(token), "status": "ready", "replaced": {"$ne": True}}, {"_id": 0}) if token else None
    if not row or row["link_until"].replace(tzinfo=UTC) < now():
        raise HTTPException(404, GONE)
    cid = row["company_id"]
    client = await clients.find_one({"company_id": cid, "id": row["client_id"], **LIVE}, {"_id": 0})
    if not client or not await is_open(cid, client) or not await still_fine(client, row):
        raise HTTPException(403, "Yeh book abhi band hai.")
    if (row.get("opens") or 0) >= LINK_OPENS:
        raise HTTPException(429, GONE)
    content = await _file(row)
    await books.update_one({"id": row["id"]}, {"$inc": {"opens": 1}})
    await log.insert_one({"id": str(uuid.uuid4()), "company_id": cid, "client_id": row["client_id"], "session_id": None, "staff_name": "Email link", "role": "",
                          "preview": False, "kind": "download", "file": "Universal Report PDF", "month": row["month"], "at": now()})
    await history(cid, row["client_id"], "Download", "client-book-link", "Client Portal · Email link", file="Universal Report PDF", month=row["month"])
    return content, file_name(row)
