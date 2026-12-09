"""Speed pocket 7c (switch PREWARM_V1): right after a save, the Home, Dues Book and Company Analysis reads that someone of that company
opened in the last 20 minutes are asked again in the background, through the app's own front door (same login checks, same rules,
a fresh copy for the new save revision). So the next open after a save is ready at once. Nothing is saved or changed; the save itself
is never slowed (it starts after the save has answered and the save lock is gone). Login tokens stay only in this server's memory."""
import asyncio
import logging
import time

log = logging.getLogger(__name__)
PATHS = frozenset({"/api/home/showcase", "/api/dues-advance-book", "/api/simple-reports/company/detailed-analysis"})
HEADER = b"x-sitepe-prewarm"
KEEP_S, MAX_PER_COMPANY, QUIET_S, LOCK_WAIT = 1200, 4, 0.05, 25
_seen: dict = {}      # company -> {(path, query, auth): last time it was opened}
_timers: dict = {}
_running: dict = {}   # company -> True while a round runs ("again" = one more round after it)
_known: dict = {}     # company -> the save revision last seen here (plan 10 Dec: a save on another server copy counts too)
stats = {"scheduled": 0, "rounds": 0, "asked": 0, "not_ok": 0}
_one = []   # one background round at a time on this server (all companies together): at most one extra read is ever running


def _gate():
    if not _one:
        _one.append(asyncio.Lock())
    return _one[0]


def is_replay(scope):
    return any(k == HEADER for k, _ in scope.get("headers", []))


def watch(scope, send, company):
    """The send of a GET worth keeping ready: a 200 answer is remembered (address, query, login) for 20 minutes."""
    if not company or scope.get("path") not in PATHS or is_replay(scope):
        return send
    auth = next((v for k, v in scope.get("headers", []) if k == b"authorization"), None)
    if not auth:
        return send

    async def remembering(message):
        if message["type"] == "http.response.start" and message["status"] == 200:
            rows = _seen.setdefault(company, {})
            rows[(scope["path"], scope.get("query_string", b"").decode(), auth.decode())] = time.time()
            if len(rows) > MAX_PER_COMPANY * 4:
                for key in sorted(rows, key=rows.get)[:len(rows) - MAX_PER_COMPANY * 4]:
                    rows.pop(key, None)
        await send(message)
    return remembering


async def poll_revisions():
    """Every few seconds (speed_rollout.run): one small read for the companies opened here lately; a new save revision
    made by any server copy gets the same background round as a save made here."""
    from deps import raw_db
    now = time.time()
    cids = [cid for cid, rows in _seen.items() if any(now - at < KEEP_S for at in rows.values())]
    if not cids:
        return
    revs = {r["_id"]: r.get("revision", 0) async for r in raw_db.business_read_versions.find({"_id": {"$in": cids}}, {"revision": 1})}
    locked = {r["_id"] async for r in raw_db.business_locks.find({"_id": {"$in": cids}}, {"_id": 1})}
    for cid in cids:
        rev = revs.get(cid, 0)
        if cid not in _known or cid in locked:
            _known.setdefault(cid, rev)
        elif rev != _known[cid]:
            _known[cid] = rev
            stats["seen_elsewhere"] = stats.get("seen_elsewhere", 0) + 1
            after_save(cid)


def after_save(cid):
    """Called once a save has committed and freed the company: a quiet moment later, one background round."""
    from feature_flags import flag_mode
    if not _seen.get(cid) or flag_mode("PREWARM_V1", cid) != "new":
        return
    if _running.get(cid):
        _running[cid] = "again"
        return
    old = _timers.pop(cid, None)
    if old:
        old.cancel()
    stats["scheduled"] += 1
    _timers[cid] = asyncio.get_running_loop().call_later(QUIET_S, lambda: asyncio.ensure_future(_round(cid)))


async def _round(cid):
    _timers.pop(cid, None)
    _running[cid] = True
    try:
        while True:
            async with _gate():
                await _ask_all(cid)
            if _running.get(cid) != "again":
                return
            _running[cid] = True
    except Exception:   # noqa: BLE001  a background helper must never disturb anything else
        log.exception("PREWARM|round failed company=%s", cid)
    finally:
        _running.pop(cid, None)


async def _ask_all(cid):
    import httpx
    from deps import raw_db
    from server import app
    for _ in range(LOCK_WAIT):   # another save still running: wait for it to finish (max 5 s)
        if not await raw_db.business_locks.find_one({"_id": cid}, {"_id": 1}):
            break
        await asyncio.sleep(0.2)
    else:
        return
    now = time.time()
    rows = {k: at for k, at in _seen.get(cid, {}).items() if now - at < KEEP_S}
    _seen[cid] = rows
    _known[cid] = ((await raw_db.business_read_versions.find_one({"_id": cid}, {"revision": 1})) or {}).get("revision", 0)
    stats["rounds"] += 1
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://prewarm", timeout=60) as client:
        for path, query, auth in sorted(rows, key=rows.get, reverse=True)[:MAX_PER_COMPANY]:
            try:
                answer = await client.get(path + (f"?{query}" if query else ""), headers={"Authorization": auth, HEADER.decode(): "1"})
                stats["asked"] += 1
                if answer.status_code != 200:
                    stats["not_ok"] += 1
                    if answer.status_code in (401, 403):   # login ended or right taken away: never asked again
                        rows.pop((path, query, auth), None)
            except Exception:   # noqa: BLE001
                stats["not_ok"] += 1
