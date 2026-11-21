"""State shared by every app server copy (production runs 2+ replicas).

Redis is used when REDIS_URL is set (owner buys it later); otherwise MongoDB, which every copy already shares.
If Redis stops answering, each call falls back to MongoDB so logins and limits keep working.
"""
import logging
import os
import time
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from pymongo import ReturnDocument

from deps import raw_db

logger = logging.getLogger("erp.shared_state")
TRUSTED_PROXY_HOPS = int(os.environ.get("TRUSTED_PROXY_HOPS", "2"))


class MongoStore:
    name = "mongodb"

    async def ensure(self):
        await raw_db.shared_counters.create_index("expires_at", expireAfterSeconds=0, name="shared_counter_expiry")

    async def incr(self, key, ttl):
        expires = datetime.now(timezone.utc) + timedelta(seconds=ttl)
        doc = await raw_db.shared_counters.find_one_and_update(
            {"_id": key}, {"$inc": {"n": 1}, "$setOnInsert": {"expires_at": expires}},
            upsert=True, return_document=ReturnDocument.AFTER)
        return doc["n"]

    async def hold(self, key, ttl):
        expires = datetime.now(timezone.utc) + timedelta(seconds=ttl)
        await raw_db.shared_counters.update_one({"_id": key}, {"$set": {"expires_at": expires, "n": 1}}, upsert=True)

    async def remaining(self, key):
        doc = await raw_db.shared_counters.find_one({"_id": key}, {"expires_at": 1})
        if not doc:
            return 0
        left = (doc["expires_at"].replace(tzinfo=timezone.utc) - datetime.now(timezone.utc)).total_seconds()
        return max(0, int(left))


class RedisStore:
    name = "redis"

    def __init__(self, url):
        import redis.asyncio as aioredis
        self.client = aioredis.from_url(url, socket_timeout=2, socket_connect_timeout=2, health_check_interval=30)

    async def ensure(self):
        await self.client.ping()

    async def incr(self, key, ttl):
        async with self.client.pipeline(transaction=True) as pipe:
            count, _ = await pipe.incr(key).expire(key, ttl, nx=True).execute()
        return int(count)

    async def hold(self, key, ttl):
        await self.client.set(key, 1, ex=ttl)

    async def remaining(self, key):
        return max(0, int(await self.client.ttl(key)))

    async def cache_get(self, key):
        return await self.client.get("cache:" + key)

    async def cache_set(self, key, value, ttl):
        await self.client.set("cache:" + key, value, ex=ttl)


_mongo = MongoStore()
_redis = None
if os.environ.get("REDIS_URL"):
    try:
        _redis = RedisStore(os.environ["REDIS_URL"])
    except Exception:
        logger.exception("SHARED_STATE|redis client could not be created; using MongoDB")


async def _call(op, *args):
    if _redis:
        try:
            return await getattr(_redis, op)(*args)
        except Exception as exc:
            logger.warning("SHARED_STATE|redis %s failed (%s); MongoDB fallback", op, type(exc).__name__)
    return await getattr(_mongo, op)(*args)


async def ensure_ready():
    await _mongo.ensure()
    if _redis:
        try:
            await _redis.ensure()
            logger.info("SHARED_STATE|redis connected")
        except Exception as exc:
            logger.warning("SHARED_STATE|redis not reachable (%s); MongoDB fallback", type(exc).__name__)


def backend_name():
    return _redis.name if _redis else _mongo.name


def shared_cache():
    """Second-level report cache across servers: only with Redis (MongoDB gains nothing here)."""
    return _redis


def client_ip(request):
    """Real client address: the proxies (CDN + load balancer) append theirs at the right end of
    X-Forwarded-For, so anything a caller writes at the left end is ignored."""
    chain = [p.strip() for p in (request.headers.get("x-forwarded-for") or "").split(",") if p.strip()]
    if len(chain) > TRUSTED_PROXY_HOPS:
        return chain[-(TRUSTED_PROXY_HOPS + 1)]
    if chain:
        return chain[0]
    return request.client.host if request.client else "unknown"


async def hit_limit(key, max_hits, window, lockout):
    """Count one attempt; raise 429 once `max_hits` are used inside `window` seconds, then hold for `lockout`."""
    left = await _call("remaining", f"lock:{key}")
    if left:
        raise HTTPException(429, f"Too many attempts. Try again in {left}s", headers={"Retry-After": str(left)})
    count = await _call("incr", f"win:{key}:{int(time.time() // window)}", window * 2)
    if count > max_hits:
        await _call("hold", f"lock:{key}", lockout)
        raise HTTPException(429, f"Rate limit exceeded. Locked for {lockout}s", headers={"Retry-After": str(lockout)})
