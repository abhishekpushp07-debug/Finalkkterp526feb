"""Speed Phase 2 guard (2026-12-06): the saved Upstash database works as the shared store, Preview and Live keys
never mix, and a Redis too far away is not used (MongoDB kept). Needs UPSTASH_REDIS_REST_URL / _TOKEN; values never printed."""
import json
import os
import subprocess
import sys

import pytest

pytestmark = pytest.mark.skipif(not (os.environ.get("UPSTASH_REDIS_REST_URL") and os.environ.get("UPSTASH_REDIS_REST_TOKEN")),
                                reason="Upstash keys not set")

PROBE = r"""
import asyncio, json, os, uuid, sys
sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv
load_dotenv("/app/backend/.env")
import shared_state as s
async def main():
    await s.ensure_ready()
    out = {"status": s.status(), "ns": s.NAMESPACE}
    if s.backend_name() == "redis":
        key = f"guard-{uuid.uuid4().hex[:8]}"
        out["incr"] = [await s._call("incr", f"win:{key}", 30), await s._call("incr", f"win:{key}", 30)]
        await s._call("hold", f"lock:{key}", 30)
        out["left"] = await s._call("remaining", f"lock:{key}")
        await s._redis.cache_set(key, "x1", 30)
        out["cache"] = (await s._redis.cache_get(key) or b"").decode()
        raw = s._redis.client
        out["stored_as"] = sorted(k.decode().replace(key, "KEY") for k in await raw.keys(f"*{key}*"))
        out["bare_key_absent"] = not await raw.exists(f"lock:{key}")
        await raw.delete(*[f"{s.NAMESPACE}:win:{key}", f"{s.NAMESPACE}:lock:{key}", f"{s.NAMESPACE}:cache:{key}"])
        await raw.aclose()
    print(json.dumps(out))
asyncio.run(main())
"""


def run(**env):
    proc = subprocess.run([sys.executable, "-c", PROBE], capture_output=True, text=True, timeout=60, env={**os.environ, **env})
    assert proc.returncode == 0, proc.stderr[-400:]
    return json.loads(proc.stdout.strip().splitlines()[-1])


def test_upstash_works_as_shared_store_with_own_keys():
    out = run(REDIS_MAX_RTT_MS="5000")
    assert out["status"]["store"] == "redis", out["status"]
    assert out["incr"] == [1, 2] and 0 < out["left"] <= 30 and out["cache"] == "x1"
    ns = out["ns"]
    assert out["stored_as"] == sorted([f"{ns}:cache:KEY", f"{ns}:lock:KEY", f"{ns}:win:KEY"]) and out["bare_key_absent"]


def namespace(mongo_url):
    code = "import sys; sys.path.insert(0, '/app/backend'); import shared_state; print(shared_state.NAMESPACE)"
    proc = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60, env={**os.environ, "MONGO_URL": mongo_url})
    assert proc.returncode == 0, proc.stderr[-400:]
    return proc.stdout.strip().splitlines()[-1]


def test_preview_and_live_keys_never_mix():
    a, b = namespace("mongodb://preview-db:27017"), namespace("mongodb://live-db:27017")
    assert a != b and len(a) == len(b) == 10


def test_far_redis_is_not_used():
    out = run(REDIS_MAX_RTT_MS="0")
    assert out["status"]["store"] == "mongodb" and out["status"]["note"].startswith("redis too far"), out["status"]
