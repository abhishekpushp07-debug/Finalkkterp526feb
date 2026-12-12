"""Pipeline v4 Pocket 7 (4.1: Pocket 2): photos of an app entry, through the website's own photo store (/api/documents: the same files, rights,
duplicate check and storage the website shows). Adding follows the website rule: the Create (or Edit) right of that entry type, any entry of
it on the person's sites. Without the type's View right a person sees only the photo count and the photos he added himself.
The phone compresses each photo first; it sends it in parts (chunk_size from the start answer).
App rule: one entry holds at most 10 photos (held to the last photo by the website store, even when two phones upload together)."""
from datetime import UTC, datetime, timedelta

from fastapi import HTTPException

from deps import db, raw_db
from documents.drivers import driver
from documents.service import MODULES, files_of, has, load_entity, storage_status

from .create import TYPES
from .inner import fail

MOST = 10
PART_MOST = 1024 * 1024   # one part is never bigger than the website's chunk_size (512 KB)
TYPES_OK = ("image/jpeg", "image/png", "image/webp")


def module_of(kind: str) -> str:
    form = TYPES.get(kind)
    if not form:
        raise HTTPException(404, "Photos go only on the app's Create entry types")
    return form["module"]


def known(module: str) -> None:
    if module not in MODULES:
        raise HTTPException(400, "Photos cannot be attached to this kind of entry")


def photos_of(files: list) -> list:
    """R-BUG-321: the 10 is a photo limit; an entry's PDFs are listed apart and never use a photo place."""
    return [f for f in files if f.get("kind") != "pdf"]


async def sees_all(user: dict, module: str, entry_id: str, base: str) -> bool:
    """R-BUG-314: the entry type's own View right = every photo. The Checking right alone = every photo only while this entry waits in
    Checking and is opened through the Checking door, after this person opened its review (R-BUG-347: his own review clock on it);
    otherwise only the count and one's own photos."""
    cfg = MODULES[module]
    if user.get("is_owner") or has(user, f"{cfg['perm']}.view") or (cfg["private"] and has(user, f"{cfg['perm']}.approve")):
        return True
    if cfg["private"] or not base.startswith("/checking/") or not has(user, "workflow.checking.view"):
        return False
    row = await db[cfg["collection"]].find_one({"id": entry_id, "company_id": user["company_id"]},
                                               {"_id": 0, "checked_status": 1, "opened_by": 1, "last_opened_at": 1, "first_opened_at": 1})
    return bool(row) and (row.get("checked_status") or "unchecked") in ("unchecked", "flagged") and row.get("opened_by") == user["id"] \
        and recent(row.get("last_opened_at") or row.get("first_opened_at"))


REVIEW_WINDOW = timedelta(minutes=30)   # Phase 2 A2: a checker sees the photos for at most 30 minutes after he last opened the review


def recent(stamp) -> bool:
    try:
        at = datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))
    except ValueError:
        return False
    return datetime.now(UTC) - (at if at.tzinfo else at.replace(tzinfo=UTC)) <= REVIEW_WINDOW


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
    if not await sees_all(user, module, entry_id, base):
        files, note = await own(user, module, entry_id)
        ready, pics = (await storage_status())["ready"], photos_of(files)
        return {"module": module, "entry_id": entry_id, "count": len(pics), "pdfs": len(files) - len(pics), "most": MOST, "all": False,
                "can_add": ready and not note and len(pics) < MOST, "storage_ready": ready,
                "note": note or (None if len(pics) < MOST else f"Is entry par {MOST} photo ho chuki hain"),
                "photos": shown([f for f in files if f.get("uploaded_by") == user["id"]], base)}
    data = await reader.get(f"/api/documents/entries/{module}/{entry_id}")
    files = [f for f in data.get("files") or [] if f.get("id") and not f.get("gone")]
    pics = photos_of(files)
    return {"module": module, "entry_id": entry_id, "count": len(pics), "pdfs": len(files) - len(pics), "most": MOST, "all": True,
            "can_add": bool(data.get("can_add")) and len(pics) < MOST, "storage_ready": bool((data.get("storage") or {}).get("ready")),
            "note": data.get("site_note") or (None if len(pics) < MOST else f"Is entry par {MOST} photo ho chuki hain"), "photos": shown(files, base)}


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


async def content(reader, user: dict, module: str, entry_id: str, file_id: str, variant: str, base: str) -> tuple[bytes, str, str]:
    if variant not in ("thumb", "original"):
        raise HTTPException(400, "thumb ya original")
    known(module)
    if not await sees_all(user, module, entry_id, base):
        return await own_file(user, module, entry_id, file_id, variant)
    return await reader.file(f"/api/documents/files/{file_id}/{variant}", {"module": module, "entity_id": entry_id}, (403, 404, 410))
