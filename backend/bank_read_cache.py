"""Shared write fence for bank-book caching, including across API workers.

An unfinished write disables caching of its company's bank book (A39: per company; CEO / cron writers fence
every company; a write without a valid sign-in is refused before it runs and fences nothing) until it ends or its fence lapses. Cash-only expense creation cannot affect
bank balances and is the sole financial-write exemption. Direct maintenance
writers must use the fence or the authenticated cache-flush API afterwards.
"""
import asyncio
import json
import logging
import uuid
from datetime import datetime, timedelta, timezone

from cache import InMemoryTTLCache, cache_key
from deps import raw_db as db  # infra counter: no preimage/audit round trips around every write

logger = logging.getLogger(__name__)
bank_cache = InMemoryTTLCache(max_size=200)
VERSION_ID = "bank-book"
FENCE_TTL = 600  # no bank-changing request runs this long; a fence left by a dead worker lapses after it


def fence_id(company_id=None):
    # A39: a company's save fences only that company's bank book; CEO / cron writers keep the global fence.
    return f"{VERSION_ID}:{company_id}" if company_id else VERSION_ID


GLOBAL = ""
# Writes that never touch bank data: presence ping, screen error report, file chunks.
NO_BANK_PATHS = ("/api/auth/", "/api/employee-tracking/heartbeat", "/api/client-errors", "/api/documents/uploads/")


def writer_fence(scope):
    """Fence of a write, read from its token only (no DB): the writer's company id, GLOBAL, or None = no fence."""
    from auth import decode_access_token
    for name, value in scope.get("headers") or []:
        if name == b"authorization" and value[:7].lower() == b"bearer ":
            payload = decode_access_token(value[7:].decode("latin-1").strip())
            if payload:
                cid = payload.get("company_id")
                return GLOBAL if payload.get("is_ceo") or not isinstance(cid, str) or not cid else cid
            break
    # No valid sign-in: only the platform's cron jobs can write; every other such write is refused before it runs.
    return GLOBAL if scope["path"].startswith("/api/cron/") else None


async def ensure_indexes():
    await db.bank_write_fences.create_index([("scope", 1), ("until", 1)], name="fence_scope_until")
    await db.bank_write_fences.create_index("until", expireAfterSeconds=0, name="fence_ttl")


async def fence_write(begin, company_id=None, token=None):
    """Begin: an expiring fence row (a writer that dies cannot disable caching forever) + revision bump.
    End: revision bump first, then the fence row goes."""
    scope = fence_id(company_id)
    bump = db.report_versions.update_one({"_id": scope}, {"$inc": {"revision": 1}}, upsert=True)
    if begin:
        token = uuid.uuid4().hex
        until = datetime.now(timezone.utc) + timedelta(seconds=FENCE_TTL)
        await asyncio.gather(db.bank_write_fences.insert_one({"_id": token, "scope": scope, "until": until}), bump)
        return token
    await bump
    await db.bank_write_fences.delete_one({"_id": token})
    return None


async def cached_bank_book(company_id, bank_account_id, date_from, date_to, compute):
    scopes = [VERSION_ID, fence_id(company_id)]
    rows, fenced = await asyncio.gather(
        db.report_versions.find({"_id": {"$in": scopes}}, {"revision": 1}).to_list(2),
        db.bank_write_fences.find_one({"scope": {"$in": scopes}, "until": {"$gt": datetime.now(timezone.utc)}}, {"_id": 1}))
    if fenced:
        return await compute()
    found = {row["_id"]: row.get("revision", 0) for row in rows}
    key = cache_key("bank-book-v168-gross-cash-history", company_id, bank=bank_account_id,
                    start=date_from, end=date_to, revision=f"{found.get(scopes[0], 0)}.{found.get(scopes[1], 0)}")
    # Monotonically versioned keys prevent an overlapping old calculation from
    # being reused by any request beginning after a completed bank-changing write.
    return await bank_cache.get_or_compute(key, company_id, compute, ttl=60)


class BankWriteFenceMiddleware:
    """Pure ASGI: no extra response buffering or task group on GET requests."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if (scope["type"] != "http" or not scope.get("path", "").startswith("/api/")
                or scope.get("method") not in {"POST", "PUT", "PATCH", "DELETE"}
                or scope["path"].startswith(NO_BANK_PATHS)):
            return await self.app(scope, receive, send)
        company_id = writer_fence(scope)
        if company_id is None:
            return await self.app(scope, receive, send)

        if scope["method"] == "POST" and scope["path"] == "/api/expenses":
            # Inspect a bounded JSON body and replay the original ASGI messages.
            # Unknown/oversized/malformed bodies conservatively retain the fence.
            messages, body_size = [], 0
            while True:
                message = await receive()
                messages.append(message)
                body_size += len(message.get("body", b""))
                if body_size > 65536 or not message.get("more_body", False):
                    break
            original_receive = receive
            replay = iter(messages)

            async def receive():
                message = next(replay, None)
                return message if message is not None else await original_receive()

            if body_size <= 65536 and messages[-1]["type"] == "http.request":
                try:
                    body = json.loads(b"".join(m.get("body", b"") for m in messages))
                except (ValueError, UnicodeDecodeError):
                    body = None
                if isinstance(body, dict) and body.get("is_cash") is True and body.get("bank_account_id") is None:
                    return await self.app(scope, receive, send)

        token = await fence_write(True, company_id)
        finished = False

        async def finish():
            nonlocal finished
            if not finished:
                finished = True
                try:
                    await fence_write(False, company_id, token)
                except Exception:
                    # The durable pending marker remains: readers fall back to
                    # uncached source calculations rather than stale balances.
                    logger.exception("Bank write fence unfinished; caching remains disabled")

        async def fenced_send(message):
            if message["type"] == "http.response.start":
                await finish()
            await send(message)

        try:
            await self.app(scope, receive, fenced_send)
        finally:
            await finish()