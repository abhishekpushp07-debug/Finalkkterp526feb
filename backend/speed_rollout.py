"""Plan 10 Dec (owner): the after-save speed steps go on for all companies only after a quiet check proves the same paise.
Bundle = keep-ready reads (PREWARM_V1), one positions read (POSITIONS_FAST_V1), shared positions on Home (SHOWCASE_SHARE_V1),
the kept Dues Book (DUES_BOOK_CACHE_V1) and the shared figures store. Starts in SHADOW: the old way answers; 1 in 10 opens, only
when this server is idle, the same read is asked again the other way at the same save revision and compared exactly.
3 days + 200 checks + 0 difference = ENABLED by itself; checks go on the other way round. One difference = DISABLED at once
(every server reads the state every few seconds). The super admin changes it without a restart."""
import asyncio
import contextvars
import json
import logging
import random
import secrets
from datetime import datetime, timedelta, timezone

log = logging.getLogger(__name__)
BUNDLE = frozenset({"PREWARM_V1", "POSITIONS_FAST_V1", "SHOWCASE_SHARE_V1", "DUES_BOOK_CACHE_V1"})
STATES = ("DISABLED", "SHADOW", "CANARY", "ENABLED")
DOC, DEFAULT = "speed_after_save", "SHADOW"
NEED_DAYS, NEED_CHECKS, SAMPLE_ONE_IN, POLL_S, IDLE_WAIT_S = 3, 200, 10, 3, 20
OWN_COPIES = ("dues-book:v1", "showcase|")   # the kept copies the bundle itself makes (a new-way check may reuse only these)
PATHS = frozenset({"/api/home/showcase", "/api/dues-advance-book", "/api/simple-reports/company/detailed-analysis"})
CHECK_HEADER, CHILD_HEADER = b"x-sitepe-speed-check", b"x-sitepe-speed"
TOKEN = secrets.token_hex(16)   # only this server's own check reads carry it
state = {"value": DEFAULT, "by": "default", "loaded": False}
forced = contextvars.ContextVar("speed_forced", default=None)
checking = contextvars.ContextVar("speed_checking", default=False)   # R-BUG-217: a check read never reads or fills the kept copies
stats = {"sampled": 0, "same": 0, "different": 0, "skipped": 0}
meter = {"busy": lambda: 0}
_tasks = set()


def current():
    """The bundle state for this request: a check read's forced way first, else the saved switch."""
    return forced.get() or state["value"]


def gate(snapshot):
    """3 days since the first good check, 200 good checks, not one difference."""
    first = (snapshot or {}).get("first_same_at")
    days = (datetime.now(timezone.utc) - datetime.fromisoformat(first)).total_seconds() / 86400 if first else 0
    return {"days": round(days, 2), "checks": (snapshot or {}).get("same", 0), "differences": (snapshot or {}).get("different", 0),
            "passed": bool(first) and days >= NEED_DAYS and (snapshot or {}).get("same", 0) >= NEED_CHECKS and not (snapshot or {}).get("different")}


async def refresh(db):
    doc = await db.speed_switches.find_one({"_id": DOC}) or {}
    if doc.get("state") == "SHADOW" and gate(doc)["passed"]:
        won = await db.speed_switches.find_one_and_update(
            {"_id": DOC, "state": "SHADOW", "different": 0},
            {"$set": {"state": "ENABLED", "by": "auto: 3 din, 200 milaan, 0 paisa farak", "at": _now()}}, return_document=True)
        if won:
            log.warning("SPEED|bundle ENABLED by itself after %s checks", won.get("same"))
            doc = won
    state.update(value=doc.get("state") if doc.get("state") in STATES else DEFAULT, by=doc.get("by", "default"), loaded=True)
    return doc


async def run(db):
    import prewarm
    while True:
        try:
            await refresh(db)
            await prewarm.poll_revisions()
        except Exception:   # noqa: BLE001  a background helper must never disturb anything else
            log.exception("SPEED|poll failed")
        await asyncio.sleep(POLL_S)


async def set_state(db, value, who):
    """Super admin, no restart. ENABLED only once the quiet check has passed; SHADOW starts a fresh check."""
    doc = await db.speed_switches.find_one({"_id": DOC}) or {}
    if value == "ENABLED" and not gate(doc)["passed"]:
        return None
    change = {"state": value, "by": who, "at": _now()}
    if value == "SHADOW":
        change.update(same=0, different=0, first_same_at=None, last_difference=None)
    doc = await db.speed_switches.find_one_and_update({"_id": DOC}, {"$set": change}, upsert=True, return_document=True)
    state.update(value=value, by=who, loaded=True)
    log.warning("SPEED|bundle set %s by %s", value, who)
    return doc


def sample(scope, company):
    """1 in 10 opens of a watched read, only when this server has nothing else to answer."""
    if (scope.get("path") not in PATHS or not company or state["value"] == "DISABLED"
            or any(k == CHECK_HEADER for k, _ in scope.get("headers", [])) or meter["busy"]() > 0):
        return False
    return random.randrange(SAMPLE_ONE_IN) == 0


def capture(scope, send, company):
    """Keep this answer's bytes; once sent, ask the same read the other way in the background and compare."""
    from deps import raw_db
    from feature_flags import flag_mode
    served = flag_mode("SHOWCASE_SHARE_V1", company)
    auth = next((v for k, v in scope.get("headers", []) if k == b"authorization"), None)
    out = {"status": 0, "body": []}

    async def keeping(message):
        if message["type"] == "http.response.start":
            out["status"] = message["status"]
        elif message["type"] == "http.response.body":
            out["body"].append(message.get("body", b""))
            if not message.get("more_body") and out["status"] == 200 and auth:
                task = asyncio.ensure_future(_check(raw_db, company, scope["path"], scope.get("query_string", b"").decode(),
                                                    auth.decode(), b"".join(out["body"]), "old" if served == "new" else "new", rev))
                _tasks.add(task)
                task.add_done_callback(_tasks.discard)
        await send(message)

    rev = {}
    return keeping, rev


async def note_revision(db, company, rev):
    row = await db.business_read_versions.find_one({"_id": company}, {"revision": 1})
    rev["at_open"] = (row or {}).get("revision", 0)


async def _check(db, company, path, query, auth, served_body, way, rev):
    import httpx
    from server import app
    stats["sampled"] += 1
    quiet = 0
    for _ in range(IDLE_WAIT_S * 10):   # the check never competes with a real open: 1 s with nothing else running first
        quiet = quiet + 1 if meter["busy"]() == 0 else 0
        if quiet >= 10:
            break
        await asyncio.sleep(0.1)
    else:
        stats["skipped"] += 1
        return
    day = _today()
    try:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://speed-check", timeout=120) as client:
            answer = await client.get(path + (f"?{query}" if query else ""),
                                      headers={"Authorization": auth, CHECK_HEADER.decode(): f"{TOKEN}:{way}", "x-sitepe-prewarm": "1"})
    except Exception:   # noqa: BLE001
        stats["skipped"] += 1
        return
    row = await db.business_read_versions.find_one({"_id": company}, {"revision": 1})
    locked = await db.business_locks.find_one({"_id": company}, {"_id": 1})
    if answer.status_code != 200 or locked or (row or {}).get("revision", 0) != rev.get("at_open") or day != _today():
        stats["skipped"] += 1   # a save or midnight came in between: not the same moment, not counted
        return
    if json.loads(served_body) == answer.json():
        stats["same"] += 1
        await db.speed_switches.update_one({"_id": DOC}, {"$inc": {"same": 1}, "$setOnInsert": {"state": DEFAULT, "different": 0}}, upsert=True)
        await db.speed_switches.update_one({"_id": DOC, "first_same_at": None}, {"$set": {"first_same_at": _now()}})
        return
    stats["different"] += 1
    state.update(value="DISABLED", by="auto: farak mila")
    await db.speed_switches.update_one({"_id": DOC}, {"$inc": {"different": 1}, "$set": {
        "state": "DISABLED", "by": "auto: farak mila", "at": _now(),
        "last_difference": {"path": path, "company_id": company, "checked_way": way, "at": _now()}}}, upsert=True)
    log.error("SPEED|difference on %s (company %s, checked %s way): bundle DISABLED, old way back", path, company, way)


def child_headers(headers, company):
    """The helper process answers the way this server would for this company (a caller cannot set it)."""
    from feature_flags import flag_mode
    kept = [(k, v) for k, v in headers if k not in (CHILD_HEADER, CHECK_HEADER)]
    way = "ENABLED" if flag_mode("SHOWCASE_SHARE_V1", company) == "new" else "DISABLED"
    return kept + [(CHILD_HEADER, way.encode())]


def forced_from(scope, in_child):
    """A check read (this server's token) or a helper-process read: the state to answer with, else None."""
    for k, v in scope.get("headers", []):
        if k == CHECK_HEADER:
            token, _, way = v.decode().partition(":")
            if secrets.compare_digest(token, TOKEN):
                return "ENABLED" if way == "new" else "DISABLED"
        if k == CHILD_HEADER and in_child and v.decode() in STATES:
            return v.decode()
    return None


def check_way(scope):
    """'old' / 'new' for this server's own check read, else None."""
    for k, v in scope.get("headers", []):
        if k == CHECK_HEADER:
            token, _, way = v.decode().partition(":")
            return (way if way in ("old", "new") else None) if secrets.compare_digest(token, TOKEN) else None
    return None


async def snapshot(db):
    doc = await db.speed_switches.find_one({"_id": DOC}, {"_id": 0}) or {}
    return {"state": state["value"], "by": state["by"], "gate": gate(doc), "this_server": dict(stats),
            "last_difference": doc.get("last_difference"), "changed_at": doc.get("at"),
            "need": {"days": NEED_DAYS, "checks": NEED_CHECKS, "sample": f"1 in {SAMPLE_ONE_IN}, only when idle"}}


def _now():
    return datetime.now(timezone.utc).isoformat()


def _today():
    return (datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)).date().isoformat()

