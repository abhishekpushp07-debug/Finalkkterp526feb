"""Pipeline v4 Pocket 7: photos of an app entry, through the website's own photo store (/api/documents: the same files, rights, duplicate
check and storage the website shows). The phone compresses each photo first; it sends it in parts (chunk_size from the start answer).
App rule: one entry holds at most 10 photos from the app; only photos (JPG / PNG / WebP)."""
from fastapi import HTTPException

from .create import TYPES
from .inner import fail

MOST = 10
PART_MOST = 1024 * 1024   # one part is never bigger than the website's chunk_size (512 KB)
TYPES_OK = ("image/jpeg", "image/png", "image/webp")


def module_of(kind):
    form = TYPES.get(kind)
    if not form:
        raise HTTPException(404, "Photos go only on the 7 Create entry types")
    return form["module"]


async def listing(reader, module, entry_id, base):
    """The entry's photos on the website; `thumb` / `original` = door addresses of each photo's small / full picture."""
    data = await reader.get(f"/api/documents/entries/{module}/{entry_id}")
    files = [f for f in data.get("files") or [] if f.get("id") and not f.get("gone")]
    return {"module": module, "entry_id": entry_id, "count": len(files), "most": MOST,
            "can_add": bool(data.get("can_add")) and len(files) < MOST, "storage_ready": bool((data.get("storage") or {}).get("ready")),
            "note": data.get("site_note") or (None if len(files) < MOST else f"Is entry par {MOST} photo ho chuki hain"),
            "photos": [{"id": f["id"], "name": f.get("original_name") or f.get("filename"), "size": f.get("size"), "type": f.get("content_type"),
                        "added_at": f.get("uploaded_at") or f.get("created_at"), "by": f.get("uploaded_by_name"),
                        "thumb": f"{base}/{f['id']}/thumb", "original": f"{base}/{f['id']}/original"}
                       for f in files]}


async def start(reader, kind, entry_id, body):
    module = module_of(kind)
    if not isinstance(body, dict) or body.get("content_type") not in TYPES_OK:
        raise HTTPException(400, "Sirf photo (JPG, PNG, WebP), phone par chhoti karke")
    now = await listing(reader, module, entry_id, "")
    if now["count"] >= MOST:
        raise HTTPException(409, f"Ek entry par app se {MOST} photo tak")
    pick = {k: body.get(k) for k in ("file_name", "size", "content_type", "sha256")}
    response = await reader.raw(f"/api/documents/entries/{module}/{entry_id}/uploads", None, "POST", pick)
    if response.status_code != 200:
        fail(response, (400, 403, 404, 409, 413))
    return response.json()


async def part(reader, upload_id, index, data):
    response = await reader.raw(f"/api/documents/uploads/{upload_id}/chunks/{index}", None, "PUT", data)
    if response.status_code != 200:
        fail(response, (400, 404, 409, 413))
    return response.json()


async def finish(reader, upload_id):
    response = await reader.raw(f"/api/documents/uploads/{upload_id}/complete", None, "POST", None)
    if response.status_code != 200:
        fail(response, (400, 403, 404, 409))
    out = response.json()
    f = out.get("file") or {}
    return {"duplicate": bool(out.get("duplicate")), "photo": {"id": f.get("id"), "name": f.get("original_name"), "size": f.get("size")}}


async def content(reader, module, entry_id, file_id, variant):
    if variant not in ("thumb", "original"):
        raise HTTPException(400, "thumb ya original")
    return await reader.file(f"/api/documents/files/{file_id}/{variant}", {"module": module, "entity_id": entry_id}, (403, 404, 410))
