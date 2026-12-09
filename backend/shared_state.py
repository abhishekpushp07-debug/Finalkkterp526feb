"""State shared by every app server copy (production runs 2+ replicas).

Redis is used when REDIS_URL (or the saved Upstash REST address + token) is set and it answers fast enough;
otherwise MongoDB, which every copy already shares. If Redis stops answering, each call falls back to MongoDB
so logins and limits keep working.
"""
import hashlib
import logging
import os
import statistics
import time
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from pymongo import ReturnDocument

from deps import raw_db

logger = logging.getLogger("erp.shared_state")
TRUSTED_PROXY_HOPS = int(os.environ.get("TRUSTED_PROXY_HOPS", "2"))
# A Redis farther than this costs more on every login / cache miss than it saves: MongoDB is kept instead.
REDIS_MAX_RTT_MS = float(os.environ.get("REDIS_MAX_RTT_MS", "30"))
# Preview and Live share one Upstash database: every key carries this server's own database, so the two never mix.
NAMESPACE = hashlib.sha256(f"{os.environ.get('MONGO_URL')}|{os.environ.get('DB_NAME')}".encode()).hexdigest()[:10]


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
        self.rtt_ms = self.rtt_p95 = None

    async def ensure(self):
        await self.client.ping()
        times = []
        for _ in range(10):
            started = time.perf_counter()
            await self.client.ping()
            times.append((time.perf_counter() - started) * 1000)
        self.rtt_ms, self.rtt_p95 = round(statistics.median(times), 1), round(sorted(times)[8], 1)

    async def incr(self, key, ttl):
        key = f"{NAMESPACE}:{key}"
        async with self.client.pipeline(transaction=True) as pipe:
            count, _ = await pipe.incr(key).expire(key, ttl, nx=True).execute()
        return int(count)

    async def hold(self, key, ttl):
        await self.client.set(f"{NAMESPACE}:{key}", 1, ex=ttl)

    async def remaining(self, key):
        return max(0, int(await self.client.ttl(f"{NAMESPACE}:{key}")))

    async def cache_get(self, key):
        return await self.client.get(f"{NAMESPACE}:cache:{key}")

    async def cache_set(self, key, value, ttl):
        await self.client.set(f"{NAMESPACE}:cache:{key}", value, ex=ttl)


def _redis_url():
    """REDIS_URL, else the Upstash database from its saved REST address + token (same host, TLS on 6379)."""
    if os.environ.get("REDIS_URL"):
        return os.environ["REDIS_URL"]
    rest, token = os.environ.get("UPSTASH_REDIS_REST_URL"), os.environ.get("UPSTASH_REDIS_REST_TOKEN")
    if not (rest and token):
        return None
    from urllib.parse import quote, urlparse
    return f"rediss://default:{quote(token, safe='')}@{urlparse(rest).hostname}:6379"


_mongo = MongoStore()
_redis = None
_near = False   # plan 10 Dec: each server measures the store at start; used only when it answers within REDIS_MAX_RTT_MS
_note = "no redis set"
from feature_flags import flag_state  # noqa: E402

_state_on = flag_state("SHARED_REDIS_V1") == "ENABLED"   # login limits / holds: the owner's switch, off by default
if _redis_url():
    try:
        _redis = RedisStore(_redis_url())   # always measured (deploy log); used only near + switched on
        _note = "redis set"
    except Exception as exc:
        logger.warning("SHARED_STATE|redis client could not be created (%s); using MongoDB", type(exc).__name__)


async def _call(op, *args):
    if _redis and _near and _state_on:
        try:
            return await getattr(_redis, op)(*args)
        except Exception as exc:
            logger.warning("SHARED_STATE|redis %s failed (%s); MongoDB fallback", op, type(exc).__name__)
    return await getattr(_mongo, op)(*args)


async def ensure_ready():
    global _near, _note
    await _mongo.ensure()
    if not _redis:
        return
    try:
        await _redis.ensure()
    except Exception as exc:
        _note = f"redis not reachable ({type(exc).__name__})"
        logger.warning("SHARED_STATE|store probe: not reachable (%s); MongoDB / this server's memory kept", type(exc).__name__)
        return
    _near = _redis.rtt_p95 <= REDIS_MAX_RTT_MS
    _note = f"redis median {_redis.rtt_ms:.0f} ms, p95 {_redis.rtt_p95:.0f} ms ({'within' if _near else 'over'} the {REDIS_MAX_RTT_MS:.0f} ms gate)"
    logger.warning("SHARED_STATE|store probe: %s -> %s", _note, "usable through the speed rollout" if _near else "not used")


def backend_name():
    return _redis.name if (_redis and _near and _state_on) else _mongo.name


def status():
    """Which store this server uses and why, for the metrics page and the deploy log."""
    return {"store": backend_name(), "note": _note}


def shared_cache():
    """Second-level figures cache across servers: only a near store, and only where the speed bundle is on for this company."""
    if not (_redis and _near):
        return None
    from business_commands.context import request_context
    from feature_flags import flag_mode
    company = (request_context.get() or {}).get("company_id")
    return _redis if company and flag_mode("SHOWCASE_SHARE_V1", company) == "new" else None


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
