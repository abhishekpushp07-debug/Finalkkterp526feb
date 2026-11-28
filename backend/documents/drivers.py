"""Where entry photos live: Supabase when its keys are set and it answers, otherwise Emergent object storage.

Every stored file remembers its driver, so files saved before a switch stay readable.
"""
import base64
import json
import os
import asyncio
import time

import httpx
from fastapi import HTTPException

import object_storage

BUCKET = "sitepe-documents"
MAX_BYTES = 15 * 1024 * 1024
ALLOWED_TYPES = ["image/jpeg", "image/png", "image/webp", "image/gif", "application/pdf"]


def _raw_supabase():
    return (os.environ.get("SUPABASE_URL") or "").strip().rstrip("/"), (os.environ.get("SUPABASE_SERVICE_ROLE_KEY") or "").strip()


def supabase_key_problem():
    """A public (publishable / anon) key cannot write to a private bucket; say so instead of failing quietly."""
    url, key = _raw_supabase()
    if not (url and key):
        return None
    if key.startswith("sb_publishable_"):
        return "Supabase key is the public (publishable) key; the secret key (sb_secret_… or service_role) is needed"
    if key.startswith("eyJ"):
        try:
            part = key.split(".")[1]
            role = json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4))).get("role")
        except Exception:
            role = None
        if role != "service_role":
            return "Supabase key is the anon key; the service_role key is needed"
    return None


def supabase_config():
    url, key = _raw_supabase()
    return (url, key) if url and key and not supabase_key_problem() else None


def supabase_headers(key):
    # New sb_secret_ keys are not JWTs: they go only in the apikey header.
    return {"apikey": key} if key.startswith("sb_") else {"Authorization": f"Bearer {key}", "apikey": key}


_health = {}


_checking = set()


async def _check(name):
    try:
        await DRIVERS[name].health()
        ok = True
    except Exception:
        ok = False
    _health[name] = (time.monotonic(), ok)
    return ok


async def _recheck(name):
    try:
        await _check(name)
    finally:
        _checking.discard(name)


async def healthy(name):
    """Cached health: a good answer is trusted 5 min, a bad one is re-checked after 30 s.
    A good answer that has just gone old is still given at once and re-checked behind the screen,
    so nobody's page waits for the storage server (a failed save still marks it down straight away)."""
    at, ok = _health.get(name, (0.0, False))
    if time.monotonic() - at < (300 if ok else 30):
        return ok
    if not ok:
        return await _check(name)
    if name not in _checking:
        _checking.add(name)
        asyncio.get_running_loop().create_task(_recheck(name))
    return True


def mark_down(name):
    _health[name] = (time.monotonic(), False)


async def choose():
    """Owner rule: Supabase first when its keys are set and it answers; otherwise Emergent storage."""
    if supabase_config() and await healthy("supabase"):
        return "supabase"
    if os.environ.get("EMERGENT_LLM_KEY") and await healthy("emergent"):
        return "emergent"
    return None


MARKER = b"SitePe: this file was removed"


class EmergentDriver:
    name, label = "emergent", "Emergent secure storage"

    async def put(self, path, data, content_type):
        return (await object_storage.put_object(path, data, content_type))["path"]

    async def get(self, path):
        return await object_storage.get_object(path)

    async def health(self):
        await object_storage.session_key()

    async def erase(self, path):
        """The platform never deletes a file, so the file is written over with a small note and read back."""
        await object_storage.put_object(path, MARKER, "text/plain")
        if not await self.gone(path):
            raise HTTPException(503, "Emergent storage still holds the file")
        return "blanked"

    async def gone(self, path):
        try:
            return await self.get(path) == MARKER
        except HTTPException as error:
            if error.status_code == 404:
                return True
            raise


class SupabaseDriver:
    name, label = "supabase", "Supabase storage"
    bucket, types, max_bytes = BUCKET, ALLOWED_TYPES, MAX_BYTES
    bucket_ready = False

    async def _call(self, method, path, **kwargs):
        config = supabase_config()
        if not config:
            raise HTTPException(503, "Supabase storage keys are not set")
        url, key = config
        headers = {**supabase_headers(key), **kwargs.pop("headers", {})}
        try:
            async with httpx.AsyncClient(timeout=90) as client:
                response = await client.request(method, f"{url}/storage/v1{path}", headers=headers, **kwargs)
        except httpx.HTTPError:
            raise HTTPException(503, "Supabase storage is temporarily unavailable") from None
        if response.status_code in (401, 403):
            raise HTTPException(503, "Supabase rejected the storage keys")
        return response

    async def health(self):
        kind = type(self)
        if kind.bucket_ready:
            return
        found = await self._call("GET", f"/bucket/{self.bucket}")
        if found.status_code != 200:
            made = await self._call("POST", "/bucket", json={
                "id": self.bucket, "name": self.bucket, "public": False,
                "file_size_limit": self.max_bytes, "allowed_mime_types": self.types})
            if made.status_code not in (200, 201, 409):
                raise HTTPException(503, "Supabase photo bucket could not be prepared")
        kind.bucket_ready = True

    async def put(self, path, data, content_type):
        await self.health()
        response = await self._call("POST", f"/object/{self.bucket}/{path}", content=data, headers={
            "Content-Type": content_type, "x-upsert": "false", "cache-control": "max-age=31536000"})
        # Paths are unique per file id, so "already exists" only means an earlier try already stored it.
        # Supabase says so with 409, or with 400 and statusCode "409" in the answer.
        if response.status_code not in (200, 201, 409) and not (response.status_code == 400 and '"409"' in response.text):
            raise HTTPException(503, "Supabase could not save the file")
        return path

    async def get(self, path):
        response = await self._call("GET", f"/object/authenticated/{self.bucket}/{path}")
        if response.status_code in (400, 404):
            raise HTTPException(404, "File not found in storage")
        if response.status_code != 200:
            raise HTTPException(503, "Supabase could not read the file")
        return response.content

    @staticmethod
    def not_there(response):
        try:
            body = response.json()
        except ValueError:
            body = {}
        return response.status_code in (400, 404) and isinstance(body, dict) and (str(body.get("statusCode")) == "404" or body.get("error") == "not_found")

    async def gone(self, path):
        """Reads the file again. True only when Supabase itself says "not found"; any other answer is an error, never "gone"."""
        response = await self._call("GET", f"/object/authenticated/{self.bucket}/{path}", headers={"Range": "bytes=0-0"})
        if response.status_code in (200, 206):
            return False
        if self.not_there(response):
            return True
        raise HTTPException(503, "Supabase could not say whether the file is still there")

    async def info(self, path):
        """What the storage itself holds for this file: size and fingerprint (no bytes are read). None = it says "not there"."""
        response = await self._call("GET", f"/object/info/{self.bucket}/{path}")
        if response.status_code == 200:
            body = response.json()
            return {"size": int(body.get("size") or 0), "etag": str(body.get("etag") or "").strip('"')}
        if self.not_there(response):
            return None
        raise HTTPException(503, "Supabase could not say what it holds for this file")

    async def copy_to(self, path, shelf):
        """Copy inside Supabase to another private bucket: the bytes never come through this server."""
        await shelf.health()
        response = await self._call("POST", "/object/copy", json={
            "bucketId": self.bucket, "sourceKey": path, "destinationBucket": shelf.bucket, "destinationKey": path})
        # "already exists" (409, or 400 with statusCode "409") = an earlier try left its copy there; the caller checks what it holds
        if response.status_code not in (200, 409) and not (response.status_code == 400 and '"409"' in response.text):
            raise HTTPException(503, "Supabase could not copy the file")

    async def erase(self, path):
        """Real delete. "deleted" is answered only after the file was read again and Supabase said it is not there."""
        response = await self._call("DELETE", f"/object/{self.bucket}", json={"prefixes": [path]})
        if response.status_code != 200 or not await self.gone(path):
            raise HTTPException(503, "Supabase did not delete the file")
        return "deleted"


DRIVE_BUCKET = "sitepe-drive"
DRIVE_MAX_BYTES = 25 * 1024 * 1024
DRIVE_TYPES = ALLOWED_TYPES + ["application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "application/vnd.ms-excel", "text/csv",
                               "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "application/msword"]


class SupabaseDriveDriver(SupabaseDriver):
    """Company Drive files live in their own private bucket, because it also takes Excel and Word files."""
    name = "supabase_drive"
    bucket, types, max_bytes = DRIVE_BUCKET, DRIVE_TYPES, DRIVE_MAX_BYTES
    bucket_ready = False


class SupabaseArchiveDriver(SupabaseDriver):
    """The archive shelf: originals older than 120 days, in their own private bucket of the same account."""
    name, label = "supabase_archive", "Supabase archive"
    bucket = "sitepe-archive"
    bucket_ready = False


async def choose_drive():
    """Same owner rule as photos: Supabase first, otherwise Emergent storage."""
    if supabase_config() and await healthy("supabase_drive"):
        return "supabase_drive"
    if os.environ.get("EMERGENT_LLM_KEY") and await healthy("emergent"):
        return "emergent"
    return None


DRIVERS = {"emergent": EmergentDriver(), "supabase": SupabaseDriver(), "supabase_drive": SupabaseDriveDriver(),
           "supabase_archive": SupabaseArchiveDriver()}


def driver(name):
    if name not in DRIVERS:
        raise HTTPException(503, "Photo storage is not set up yet")
    return DRIVERS[name]
