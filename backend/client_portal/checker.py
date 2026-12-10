"""Client Portal Check: for every ticked report of a client, four looks.
1 the portal's numbers = the website's numbers for the client (to the paisa) · 2 no site outside the client's (transfer lines apart)
3 no name of our staff who is not the client's, no internal column · 4 (Owner only) where the client's numbers differ from our same-sites view.
2 or 3 failing stops the report for this client; 1 failing shows a red mark to the Owner. Runs every night, after a report change, or on a tap."""
import hashlib
import logging
import uuid
from datetime import timedelta
from pathlib import Path

from fastapi import HTTPException

import emergency_lock
from auth import create_access_token
from deps import raw_db
from owner_app import registry
from owner_app.inner import Reader

from . import guard, ready, views
from .door import DOOR, session_user
from .store import LIVE, clients, history, now, portal_of, sessions, switch

logger = logging.getLogger(__name__)
NO_TICKS = "Check nahi hua: is client ki koi report chuni nahi gayi. Pehle 'Reports' me kam se kam ek report On kijiye, phir Run check."
REASONS = ("Aam wajah: jis staff ki salary client ki site aur doosri site me bati hai uski slip client ki list me nahi; "
           "bina-site entry (opening, bina site advance) client ko nahi; Factory Cash Wallet ki entry client ko nahi; bahar ki site ka transfer.")


class Inner:
    """What the pipeline's reader needs from a request: the app and a sign-in."""

    def __init__(self, app, token):
        self.app, self.headers = app, {"authorization": f"Bearer {token}"}


async def client_reader(app, cid, client_id):
    sid = str(uuid.uuid4())
    await sessions.insert_one({"id": sid, "company_id": cid, "client_id": client_id, "key_id": None, "staff_name": "Check", "preview": True,
                               "status": "open", "created_at": now(), "last_seen": now(), "check": True})
    payload = {"cps": sid, "user_id": f"client:{client_id}", "company_id": cid, "ce": await emergency_lock.epoch(cid)}
    token = create_access_token(payload, timedelta(minutes=30))
    user = await session_user(payload, {"path": DOOR, "method": "GET"})
    return Inner(app, token), user, sid


async def owner_reader(app, cid):
    """Our own same-sites view, read as the company's Owner (inside the server only; the sign-in is never given out)."""
    from access_control.service import fetch_user_access, load_access
    owner = await raw_db.users.find_one({"company_id": cid, "is_owner": True, "status": "approved"}, {"_id": 0, "id": 1, "pin_version": 1})
    if not owner:
        return None, None
    person, rows = await fetch_user_access(raw_db, cid, owner["id"])
    person.update(await load_access(raw_db, person, rows))
    seal = await emergency_lock.epoch(cid)
    token = create_access_token({"user_id": owner["id"], "company_id": cid, "pv": owner.get("pin_version", 0), **({"ce": seal} if seal else {})},
                                timedelta(minutes=30))
    return Inner(app, token), person


def scoped(user, rid, query):
    keys = [f["key"] for f in registry.REPORTS[rid]["filters"]]
    return ready.fixed(rid, views.own_sites(user, dict(query), "sites") if "sites" in keys else dict(query))


def tile_values(section):
    return {t["label"]: t.get("value") for blk in section.get("blocks") or [] if blk and blk.get("type") == "tiles" for t in blk["items"]
            if isinstance(t.get("value"), (int, float))}


def strings(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for v in node.values():
            yield from strings(v)
    elif isinstance(node, list):
        for v in node:
            yield from strings(v)


async def numbers(request, user, rid):
    test = registry.CHECKS.get(rid)
    if not test:
        return {"ok": True, "lines": [], "tested": False}   # R-BUG-240: never shown as 'barabar' when nothing was compared
    reader = Reader(request)

    async def run(report_id, query):
        return (await registry.run(reader, user, report_id, scoped(user, report_id, query)))[0]
    lines = [c for c in await test(run, reader) if c]
    return {"ok": all(c["ok"] for c in lines), "lines": lines, "tested": bool(lines)}


async def looks(request, user, rid, lens):
    """2 and 3 on the report and the first page behind it, exactly as the client gets them."""
    pages, found_people, found_cols = [], [], []
    try:
        first = await views.read(request, user, rid, {}, count=False)
        pages.append(first)
        link = next((r.get("_open") for blk in first.get("blocks") or [] if blk and blk.get("type") == "table" for r in blk.get("rows") or [] if r.get("_open")), None)
        if link:
            pages.append(await views.read(request, user, link["report"], dict(link.get("params") or {}), count=False))
    except HTTPException as error:
        if error.status_code == 409:
            return {"sites_ok": False, "people_ok": True, "why": "Bahar ki site dikh rahi thi; report ruk gayi"}
        raise
    for page in pages:
        for text in strings(page):
            if lens.staff_re and lens.staff_re.search(text):
                found_people.append(text[:80])
        for blk in page.get("blocks") or []:
            if blk and blk.get("type") == "table":
                found_cols += [c["label"] for c in blk.get("columns") or [] if guard.hidden(c.get("key")) or guard.hidden(c.get("label"))]
    return {"sites_ok": True, "people_ok": not found_people and not found_cols, "why": (found_people + found_cols)[:3]}


async def differences(app, cid, user, request, rid):
    """4: the client's top tiles against our own same-sites view (Owner only)."""
    owner, person = await owner_reader(app, cid)
    if not owner or "sites" not in [f["key"] for f in registry.REPORTS[rid]["filters"]]:
        return []
    same = ready.fixed(rid, {"sites": ",".join(user["assigned_site_ids"])})
    mine = (await registry.run(Reader(request), user, rid, same))[0]
    ours = (await registry.run(Reader(owner), person, rid, same))[0]
    a, b = tile_values(mine), tile_values(ours)
    return [{"label": k, "client": a[k], "ours": b[k], "difference": round((a[k] or 0) - (b[k] or 0), 2)} for k in a if k in b and abs((a[k] or 0) - (b[k] or 0)) >= 0.01]


async def check_client(app, cid, client_id, by="Check"):
    client = await clients.find_one({"company_id": cid, "id": client_id, **LIVE}, {"_id": 0})
    if not client:
        raise HTTPException(404, "Client company nahi mili")
    ticks = [r for r in portal_of(client)["reports"] if r in ready.READY]
    if not ticks:   # R-BUG-235: nothing chosen is never a passed check
        result = {"at": now(), "by": by, "ok": False, "reports": [], "reasons": REASONS, "message": NO_TICKS}
        await raw_db.client_companies.update_one({"company_id": cid, "id": client_id}, {"$set": {"portal.check": result}})
        return result
    request, user, sid = await client_reader(app, cid, client_id)
    lens = await guard.lens_for(cid, client_id, user["assigned_site_ids"], ready.opened(ticks))
    out = []
    try:
        for rid in ticks:
            row = {"id": rid, "name": registry.REPORTS[rid]["name"], "error": None}
            try:
                row["numbers"] = await numbers(request, user, rid)
                row.update(await looks(request, user, rid, lens))
                row["differences"] = await differences(app, cid, user, request, rid)
            except HTTPException as error:
                row["error"] = str(error.detail)
            except Exception as error:
                logger.exception("CLIENT_PORTAL_CHECK %s %s", client_id, rid)
                row["error"] = f"Report nahi padhi ja saki: {type(error).__name__}"
            row["ok"] = not row["error"] and row.get("numbers", {}).get("ok", False) and row.get("sites_ok", False) and row.get("people_ok", False)
            if row.get("people_ok") is False:
                await views.pause(user, rid, f"Check: chhupi cheez dikh rahi thi: {row['why']}")
            out.append(row)
    finally:
        await sessions.update_one({"id": sid}, {"$set": {"status": "closed", "closed_at": now()}})
    result = {"at": now(), "by": by, "ok": all(r["ok"] for r in out), "reports": out, "reasons": REASONS}
    await raw_db.client_companies.update_one({"company_id": cid, "id": client_id}, {"$set": {"portal.check": result}})   # a Check is not a change
    if not result["ok"]:
        await history(cid, client_id, "Check me dikkat", "client-portal-check", "Client Portal Check", reports=[r["name"] for r in out if not r["ok"]])
    return result


async def check_all(app, by):
    for row in await switch.find({"enabled": True}, {"_id": 1}).to_list(None):
        for c in await clients.find({"company_id": row["_id"], "portal.enabled": True, **LIVE}, {"_id": 0, "id": 1}).to_list(None):
            try:
                await check_client(app, row["_id"], c["id"], by)
            except Exception:
                logger.exception("CLIENT_PORTAL_CHECK_ALL %s", c["id"])


def fingerprint():
    """The reports' own code: when the pipeline or a client shape changes, the clients' Check runs again by itself."""
    root = Path(__file__).resolve().parent.parent
    files = sorted([*(root / "owner_app").glob("*.py"), *(root / "client_portal").glob("*.py")])
    return hashlib.sha256(b"".join(f.read_bytes() for f in files)).hexdigest()


async def after_change(app):
    mark = fingerprint()
    was = await raw_db.client_portal_meta.find_one_and_update({"_id": "fingerprint"}, {"$set": {"value": mark, "at": now()}}, upsert=True)
    if (was or {}).get("value") != mark:   # one server copy wins the swap; the other sees the new mark and does nothing
        await check_all(app, "Report badla")


async def run_night(run_id, app):
    await check_all(app, "Raat ka Check")
