"""The pipeline reads the website's own addresses inside the server, as the signed-in person: same guard, same rights, same number."""
import asyncio
import json

import httpx
from fastapi import HTTPException

from .phone import (
    INNER,  # a linked phone's session may read the website only through this pipeline
)

WAITS = (0.4, 0.8, 1.2)
BUSY = "Company data is being saved right now. Try again in a moment."
UNREAD = "This report could not be read"


def reason(response):
    try:
        detail = response.json().get("detail")
    except Exception:   # noqa: BLE001  an answer that is not JSON has no reason to read
        detail = None
    if isinstance(detail, dict):   # a website warning with its own words (e.g. the same challan number again)
        detail = detail.get("message") or detail.get("detail")
    if isinstance(detail, list):   # a wrong filter value, in the website's own words
        detail = "; ".join(str(d.get("msg", d)) if isinstance(d, dict) else str(d) for d in detail)
    return detail if isinstance(detail, str) and detail else f"the server answered {response.status_code}"


def fail(response, keep=()):
    status, why = response.status_code, reason(response)
    if status in keep:   # an answer the app must tell apart (not ready yet, too many at once)
        raise HTTPException(status, why)
    if status == 401:
        raise HTTPException(401, why)
    if status == 403:
        raise HTTPException(403, f"This report is not in your access: {why}")
    if status == 423:
        raise HTTPException(423, BUSY, headers={"Retry-After": "2"})
    raise HTTPException(400 if status in (400, 404, 409, 422) else 502, f"{UNREAD}: {why}" + ("" if status < 500 else ". Thodi der baad dobara kholiye."))


class Reader:
    def __init__(self, request, memo=False):
        self.app, self.auth, self.sources = request.app, request.headers.get("authorization", ""), []
        self._memo = {} if memo else None   # Report check: one website answer per address in this request, read once

    async def _call(self, method, path, params, body, extra=None):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=self.app), base_url="http://owner-app", timeout=180,
                                     headers={"Authorization": self.auth, "X-Client": "owner-app", "X-Owner-App-Inner": INNER, **(extra or {})}) as client:
            for wait in (*WAITS, None):
                data = {"content": bytes(body), "headers": {"Content-Type": "application/octet-stream"}} if isinstance(body, (bytes, bytearray)) else {"json": body}
                response = await client.request(method, path, params=params, **data)
                if wait is None or not (response.status_code == 423 or (method == "GET" and response.status_code >= 500 and wait == WAITS[0])):   # R-BUG-635: a read that broke once is asked again once
                    return response
                await asyncio.sleep(wait)

    async def raw(self, path, params=None, method="GET", body=None, extra=None):
        params = {k: v for k, v in (params or {}).items() if v not in (None, "", [])}
        self.sources.append({"method": method, "path": path, "params": params})
        if self._memo is None or method != "GET":
            # Its own task: the inner request keeps its own request context and cannot disturb this one.
            return await asyncio.ensure_future(self._call(method, path, params, body, extra))
        key = (path, json.dumps(params, sort_keys=True, default=str))
        if key not in self._memo:
            self._memo[key] = asyncio.ensure_future(self._call(method, path, params, body))
        return await asyncio.shield(self._memo[key])

    async def get(self, path, params=None, *, fresh: bool = False):   # fresh: read again past the memo (a job's reach while it runs, R-BUG-594 / 602)
        response = await (asyncio.ensure_future(self._call("GET", path, params or {}, None)) if fresh else self.raw(path, params))
        if response.status_code == 200:
            return response.json()
        fail(response)

    async def send(self, method, path, params=None, body=None, keep=(404, 409, 429)):
        """A pass-through address (Universal Report): the website's own answer, or its own refusal."""
        response = await self.raw(path, params, method, body)
        if response.status_code == 200:
            return response.json()
        fail(response, keep)

    async def file(self, path, params=None, keep=(404, 409)):
        """A file the website makes (PDF / Excel): its bytes, type and name, untouched."""
        response = await self.raw(path, params)
        if response.status_code != 200:
            fail(response, keep)
        return response.content, response.headers.get("content-type", "application/octet-stream"), response.headers.get("content-disposition", "")

    async def maybe(self, path, params=None):
        """A side block the website shows only with its own right: None when this person may not see it."""
        response = await self.raw(path, params)
        if response.status_code == 200:
            return response.json()
        if response.status_code == 403:
            return None
        fail(response)

    async def write(self, method, path, body, key=None, dry=None, app_values=None):
        """A save through the website's own address as this person (pipeline v4 Create / Checking): its own rules and refusals.
        key = the app's save key (sent again = the same one entry); dry = a one-time Jaanch token (the save runs and is undone);
        app_values = the app values' fingerprint, kept with the save's command in the same step (Phase 2 A3)."""
        extra = {"Idempotency-Key": key} if key else {}
        if dry:
            extra["X-Dry-Run"] = dry
        if app_values:
            extra["X-App-Values"] = app_values
        return await self.raw(path, None, method, body, extra)
