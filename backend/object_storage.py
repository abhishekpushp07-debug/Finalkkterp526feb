"""Async managed storage client. Credentials stay server-side; no pod-local writes."""
import asyncio
import os

import httpx
from fastapi import HTTPException

_key = None
_lock = asyncio.Lock()


def storage_url():
    url = os.environ.get("INTEGRATION_PROXY_URL", "").strip()
    if not url:
        raise HTTPException(503, "Document storage is not configured")
    return url.rstrip("/") + "/objstore/api/v1/storage"


async def session_key(force=False):
    global _key
    async with _lock:
        if _key and not force:
            return _key
        secret = os.environ.get("EMERGENT_LLM_KEY")
        if not secret:
            raise HTTPException(503, "Document storage credentials are not configured")
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(storage_url() + "/init", json={"emergent_key": secret})
            response.raise_for_status()
            _key = response.json()["storage_key"]
        return _key


async def object_request(method, path, *, data=None, content_type=None):
    try:
        key = await session_key()
        async with httpx.AsyncClient(timeout=60) as client:
            for attempt in range(2):
                headers = {"X-Storage-Key": key}
                if content_type:
                    headers["Content-Type"] = content_type
                response = await client.request(method, storage_url() + "/objects/" + path,
                                                content=data, headers=headers)
                if response.status_code == 404 and attempt == 0:
                    key = await session_key(force=True)
                    continue
                if response.status_code == 404:
                    raise HTTPException(404, "Document not found in storage")
                response.raise_for_status()
                return response
    except httpx.HTTPError:
        raise HTTPException(503, "Document storage is temporarily unavailable") from None


async def put_object(path, data, content_type):
    return (await object_request("PUT", path, data=data, content_type=content_type)).json()


async def get_object(path):
    return (await object_request("GET", path)).content