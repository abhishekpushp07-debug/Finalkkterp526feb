"""Where entry photos live: Supabase when its keys are set, otherwise Emergent object storage.

Every stored file remembers its driver, so files saved before a switch stay readable.
"""
import os

import httpx
from fastapi import HTTPException

import object_storage

BUCKET = "sitepe-documents"
MAX_BYTES = 15 * 1024 * 1024
ALLOWED_TYPES = ["image/jpeg", "image/png", "image/webp", "image/gif", "application/pdf"]


def supabase_config():
    url = (os.environ.get("SUPABASE_URL") or "").strip().rstrip("/")
    key = (os.environ.get("SUPABASE_SERVICE_ROLE_KEY") or "").strip()
    return (url, key) if url and key else None


def active_name():
    if supabase_config():
        return "supabase"
    return "emergent" if os.environ.get("EMERGENT_LLM_KEY") else None


class EmergentDriver:
    name, label = "emergent", "Emergent secure storage"

    async def put(self, path, data, content_type):
        return (await object_storage.put_object(path, data, content_type))["path"]

    async def get(self, path):
        return await object_storage.get_object(path)

    async def health(self):
        await object_storage.session_key()


class SupabaseDriver:
    name, label = "supabase", "Supabase storage"
    bucket_ready = False

    async def _call(self, method, path, **kwargs):
        config = supabase_config()
        if not config:
            raise HTTPException(503, "Supabase storage keys are not set")
        url, key = config
        headers = {"Authorization": f"Bearer {key}", "apikey": key, **kwargs.pop("headers", {})}
        try:
            async with httpx.AsyncClient(timeout=90) as client:
                response = await client.request(method, f"{url}/storage/v1{path}", headers=headers, **kwargs)
        except httpx.HTTPError:
            raise HTTPException(503, "Supabase storage is temporarily unavailable") from None
        if response.status_code in (401, 403):
            raise HTTPException(503, "Supabase rejected the storage keys")
        return response

    async def health(self):
        if SupabaseDriver.bucket_ready:
            return
        found = await self._call("GET", f"/bucket/{BUCKET}")
        if found.status_code != 200:
            made = await self._call("POST", "/bucket", json={
                "id": BUCKET, "name": BUCKET, "public": False,
                "file_size_limit": MAX_BYTES, "allowed_mime_types": ALLOWED_TYPES})
            if made.status_code not in (200, 201, 409):
                raise HTTPException(503, "Supabase photo bucket could not be prepared")
        SupabaseDriver.bucket_ready = True

    async def put(self, path, data, content_type):
        await self.health()
        response = await self._call("POST", f"/object/{BUCKET}/{path}", content=data, headers={
            "Content-Type": content_type, "x-upsert": "false", "cache-control": "max-age=31536000"})
        # Paths are unique per file id, so a 409 only means an earlier retry already stored it.
        if response.status_code not in (200, 201, 409):
            raise HTTPException(503, "Supabase could not save the file")
        return path

    async def get(self, path):
        response = await self._call("GET", f"/object/authenticated/{BUCKET}/{path}")
        if response.status_code in (400, 404):
            raise HTTPException(404, "File not found in storage")
        if response.status_code != 200:
            raise HTTPException(503, "Supabase could not read the file")
        return response.content


DRIVERS = {"emergent": EmergentDriver(), "supabase": SupabaseDriver()}


def driver(name):
    if name not in DRIVERS:
        raise HTTPException(503, "Photo storage is not set up yet")
    return DRIVERS[name]
