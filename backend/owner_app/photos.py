"""Pipeline v4 Pocket 7 (4.1: Pocket 2): photos of an app entry, through the website's own photo store (/api/documents: the same files, rights,
duplicate check and storage the website shows). Adding follows the website rule: the Create (or Edit) right of that entry type, any entry of
it on the person's sites. Without the type's View right a person sees only the photo count and the photos he added himself.
The phone compresses each photo first; it sends it in parts (chunk_size from the start answer).
App rule: one entry holds at most 10 photos (held to the last photo by the website store, even when two phones upload together)."""
from fastapi import HTTPException

from deps import db, raw_db
from documents.drivers import driver
from documents.service import MODULES, can as photo_right, files_of, load_entity, storage_status

from .create import TYPES
from .inner import fail

MOST = 10
PART_MOST = 1024 * 1024   # one part is never bigger than the website's chunk_size (512 KB)
TYPES_OK = ("image/jpeg", "image/png", "image/webp")


def module_of(kind: str) -> str:
    form = TYPES.get(kind)
    if not form:
        raise HTTPException(404, "Photos go only on the 7 Create entry types")
    return form["module"]


def known(module: str) -> None:
    if module not in MODULES:
        raise HTTPException(400, "Photos cannot be attached to this kind of entry")


def shown(files: list, base: str) -> list[dict]:
    return [{"id": f["id"], "name": f.get("original_name") or f.get("filename"), "size": f.get("size"), "type": f.get("content_type"),
             "added_at": f.get("uploaded_at") or f.get("created_at"), "by": f.get("uploaded_by_name"),
             "thumb": f"{base}/{f['id']}/thumb", "original": f"{base}/{f['id']}/original"} for f in files]


async def own(user: dict, module: str, entry_id: str) -> tuple[list, str | None]:
    """Without the View right: the entry's files under the website's add rule (create / edit right, site access); note = why no new photo."""
    try:
        return files_of(await load_entity(module, entry_id, user, "add")), None
    except HTTPException as stop:
        if stop.status_code != 409:   # 409 = inactive site: checked after the person's right and site, so the count may still show
            raise
        entity = await db[MODULES[module]["collection"]].find_one({"id": entry_id, "company_id": user["company_id"]}, {"_id": 0, "attachments": 1})
        return files_of(entity or {}), stop.detail


async def listing(reader, user: dict, module: str, entry_id: str, base: str) -> dict:
    """The entry's photos; `thumb` / `original` = door addresses of each photo's small / full picture. `all` = False: only the count + own photos."""
    known(module)
    if not photo_right(user, module, "view"):
        files, note = await own(user, module, entry_id)
        ready = (await storage_status())["ready"]
        return {"module": module, "entry_id": entry_id, "count": len(files), "most": MOST, "all": False,
                "can_add": ready and not note and len(files) < MOST, "storage_ready": ready,
                "note": note or (None if len(files) < MOST else f"Is entry par {MOST} photo ho chuki hain"),
                "photos": shown([f for f in files if f.get("uploaded_by") == user["id"]], base)}
    data = await reader.get(f"/api/documents/entries/{module}/{entry_id}")
    files = [f for f in data.get("files") or [] if f.get("id") and not f.get("gone")]
    return {"module": module, "entry_id": entry_id, "count": len(files), "most": MOST, "all": True,
            "can_add": bool(data.get("can_add")) and len(files) < MOST, "storage_ready": bool((data.get("storage") or {}).get("ready")),
            "note": data.get("site_note") or (None if len(files) < MOST else f"Is entry par {MOST} photo ho chuki hain"), "photos": shown(files, base)}


async def start(reader, kind: str, entry_id: str, body: dict) -> dict:
    module = module_of(kind)
    if not isinstance(body, dict) or body.get("content_type") not in TYPES_OK:
        raise HTTPException(400, "Sirf photo (JPG, PNG, WebP), phone par chhoti karke")
    pick = {**{k: body.get(k) for k in ("file_name", "size", "content_type", "sha256")}, "most": MOST}
    response = await reader.raw(f"/api/documents/entries/{module}/{entry_id}/uploads", None, "POST", pick)
    if response.status_code != 200:
        fail(response, (400, 403, 404, 409, 413))
    return response.json()


async def part(reader, upload_id: str, index: int, data: bytes) -> dict:
    response = await reader.raw(f"/api/documents/uploads/{upload_id}/chunks/{index}", None, "PUT", data)
    if response.status_code != 200:
        fail(response, (400, 404, 409, 413))
    return response.json()


async def finish(reader, upload_id: str) -> dict:
    response = await reader.raw(f"/api/documents/uploads/{upload_id}/complete", None, "POST", None)
    if response.status_code != 200:
        fail(response, (400, 403, 404, 409))
    out = response.json()
    f = out.get("file") or {}
    return {"duplicate": bool(out.get("duplicate")), "photo": {"id": f.get("id"), "name": f.get("original_name"), "size": f.get("size")}}


async def own_file(user: dict, module: str, entry_id: str, file_id: str, variant: str) -> tuple[bytes, str, str]:
    """A photo this person added himself, for a person without the View right (the same stored file the website shows)."""
    from site_photo_purge import gone_notes
    files, _ = await own(user, module, entry_id)
    if not any(f["id"] == file_id and f.get("uploaded_by") == user["id"] for f in files):
        raise HTTPException(404, "File not found on this entry")
    if await gone_notes(user["company_id"], [file_id]):
        raise HTTPException(410, "This photo is no longer kept")
    meta = await raw_db.uploaded_files.find_one({"id": file_id, "company_id": user["company_id"], "is_deleted": {"$ne": True}}, {"_id": 0})
    if not meta:
        raise HTTPException(404, "File not found")
    thumb = variant == "thumb" and meta.get("thumb_path")
    data = await driver((meta.get("thumb_driver") if thumb else None) or meta["driver"]).get(meta["thumb_path"] if thumb else meta["storage_path"])
    return data, "image/webp" if thumb else meta["content_type"], ""


async def content(reader, user: dict, module: str, entry_id: str, file_id: str, variant: str) -> tuple[bytes, str, str]:
    if variant not in ("thumb", "original"):
        raise HTTPException(400, "thumb ya original")
    known(module)
    if not photo_right(user, module, "view"):
        return await own_file(user, module, entry_id, file_id, variant)
    return await reader.file(f"/api/documents/files/{file_id}/{variant}", {"module": module, "entity_id": entry_id}, (403, 404, 410))
