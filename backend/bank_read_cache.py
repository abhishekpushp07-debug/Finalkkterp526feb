"""Shared write fence for bank-book caching, including across API workers.

An unfinished write disables caching. Cash-only expense creation cannot affect
bank balances and is the sole financial-write exemption. Direct maintenance
writers must use the fence or the authenticated cache-flush API afterwards.
"""
import json
import logging

from cache import InMemoryTTLCache, cache_key
from deps import raw_db as db  # infra counter: no preimage/audit round trips around every write

logger = logging.getLogger(__name__)
bank_cache = InMemoryTTLCache(max_size=200)
VERSION_ID = "bank-book"


async def fence_write(begin):
    await db.report_versions.update_one(
        {"_id": VERSION_ID},
        {"$inc": {"revision": 1, "pending": 1 if begin else -1}},
        upsert=True,
    )


async def cached_bank_book(company_id, bank_account_id, date_from, date_to, compute):
    version = await db.report_versions.find_one({"_id": VERSION_ID}, {"_id": 0}) or {}
    if version.get("pending", 0) != 0:
        return await compute()
    key = cache_key("bank-book-v168-gross-cash-history", company_id, bank=bank_account_id,
                    start=date_from, end=date_to, revision=version.get("revision", 0))
    # Monotonically versioned keys prevent an overlapping old calculation from
    # being reused by any request beginning after a completed bank-changing write.
    return await bank_cache.get_or_compute(key, company_id, compute, ttl=60)


class BankWriteFenceMiddleware:
    """Pure ASGI: no extra response buffering or task group on GET requests."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if (scope["type"] != "http" or not scope.get("path", "").startswith("/api/")
                or scope.get("method") not in {"POST", "PUT", "PATCH", "DELETE"}):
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

        await fence_write(True)
        finished = False

        async def finish():
            nonlocal finished
            if not finished:
                finished = True
                try:
                    await fence_write(False)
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