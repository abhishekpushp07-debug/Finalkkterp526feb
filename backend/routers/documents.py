"""Entry photos and documents: resumable chunked upload, private viewing, safe removal."""
import asyncio
import hashlib
import os
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional
from urllib.parse import quote

from bson import Binary
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from pymongo import ReturnDocument

from deps import db, get_current_user, raw_db
from documents.drivers import ALLOWED_TYPES, MAX_BYTES, choose, driver, mark_down
from documents.images import preview, sniff
from documents.reach import wallet_allows
from documents.service import (CHUNK_BYTES, MODULES, PER_ENTRY, can, files_of, load_entity, locked_for,
                               photo_block, site_of, storage_status, tags_for, thumbs)

router = APIRouter(prefix="/api/documents", tags=["Documents"])


class UploadStart(BaseModel):
    file_name: str = Field(min_length=1, max_length=200)
    size: int = Field(gt=0)
    content_type: str
    sha256: Optional[str] = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    most: Optional[int] = Field(default=None, ge=1, le=PER_ENTRY)   # a smaller limit for this entry (the phone app: 10), held to the last file


def now():
    return datetime.now(timezone.utc)


def held(files: list, phone: bool) -> list:
    """R-BUG-321: the phone's own limit (`most`) counts photos only; PDFs are counted apart (the website's limit counts every file)."""
    return [f for f in files if f.get("kind") != "pdf"] if phone else files


def room(files: list, most: int, phone: bool) -> bool:
    return len(held(files, phone)) < most and len(files) < PER_ENTRY


def room_filter(most: int, phone: bool) -> dict:
    """The same rule as one atomic database test (two phones uploading together never pass the limit)."""
    if not phone:
        return {f"attachments.{most - 1}": {"$exists": False}}
    photos = {"$filter": {"input": {"$ifNull": ["$attachments", []]}, "cond": {"$ne": ["$$this.kind", "pdf"]}}}
    return {f"attachments.{PER_ENTRY - 1}": {"$exists": False}, "$expr": {"$lt": [{"$size": photos}, most]}}


async def erase_paths(file_id, name, paths) -> list:
    """The paths that could not be erased now (each one is tried; a failure never stops the next)."""
    left = []
    for path in paths:
        try:
            await driver(name).erase(path)
        except HTTPException:
            import logging
            logging.getLogger(__name__).warning("REFUSED_FILE_NOT_ERASED file=%s", file_id)
            left.append(path)
    return left


async def drop_refused(user, file_id):
    """R-BUG-320: a file that lost the last free place is erased from storage too, never left behind: a path the store could not erase
    now is written down (erase_pending) and tried again at this company's next finished upload."""
    meta = await db.uploaded_files.find_one_and_update({"id": file_id, "company_id": user["company_id"]}, {"$set": {"is_deleted": True, "erased_refused": True}},
                                                       projection={"_id": 0, "driver": 1, "storage_path": 1, "thumb_path": 1})
    left = await erase_paths(file_id, (meta or {}).get("driver"), [p for p in ((meta or {}).get("storage_path"), (meta or {}).get("thumb_path")) if p])
    if left:
        await db.uploaded_files.update_one({"id": file_id, "company_id": user["company_id"]}, {"$set": {"erase_pending": left}})


PENDING = {"erased_refused": True, "erase_pending": {"$exists": True}}   # erase_pending is never kept empty (an empty list is removed)


async def erase_left(user, most=5):
    """R-BUG-320: a few refused files whose erase failed earlier are tried again (never stops the upload that called it)."""
    await erase_company_left(db, user["company_id"], most)


async def erase_company_left(store, company_id, most):
    rows = await store.uploaded_files.find({"company_id": company_id, **PENDING},
                                           {"_id": 0, "id": 1, "driver": 1, "erase_pending": 1}).limit(most).to_list(most)
    for row in rows:
        left = await erase_paths(row["id"], row.get("driver"), row["erase_pending"])
        await store.uploaded_files.update_one({"id": row["id"], "company_id": company_id},
                                              {"$set": {"erase_pending": left}} if left else {"$unset": {"erase_pending": ""}})


async def erase_refused_night(most=500):
    """Phase 2 A4: the night photo run tries again every refused file whose erase failed earlier (a company under Emergency Lock waits).
    Started only by the 2:30 AM job, never by hand."""
    import emergency_lock
    closed = await emergency_lock.locked_ids()
    for company_id in await raw_db.uploaded_files.distinct("company_id", PENDING):
        if company_id not in closed:
            await erase_company_left(raw_db, company_id, most)


@router.on_event("startup")
async def document_indexes():
    await raw_db.uploaded_files.create_index([("company_id", 1), ("id", 1)], name="docs_identity")
    await raw_db.uploaded_files.create_index([("company_id", 1), ("module", 1), ("entity_id", 1)], name="docs_entity")
    await raw_db.uploaded_files.create_index([("company_id", 1), ("sha256", 1)], name="docs_fingerprint")
    await raw_db.uploaded_files.create_index([("company_id", 1), ("uploaded_at", -1)], name="docs_recent")
    await raw_db.uploaded_files.create_index([("company_id", 1), ("tags.site_id", 1), ("is_deleted", 1)], name="docs_site_tag")
    await raw_db.uploaded_files.create_index([("company_id", 1), ("tags.party_id", 1)], name="docs_party_tag")
    # Phase 2 A7: the refused files still to erase (a handful at most) are found without reading the company's other files
    await raw_db.uploaded_files.create_index([("company_id", 1), ("erased_refused", 1)], name="docs_erase_pending",
                                             partialFilterExpression={"erase_pending": {"$exists": True}})
    await raw_db.upload_sessions.create_index([("id", 1)], unique=True, name="upload_session_id")
    await raw_db.upload_sessions.create_index([("expires_at", 1)], expireAfterSeconds=0, name="upload_session_ttl")
    await raw_db.upload_chunks.create_index([("upload_id", 1), ("index", 1)], name="upload_chunk_order")
    await raw_db.upload_chunks.create_index([("expires_at", 1)], expireAfterSeconds=0, name="upload_chunk_ttl")


@router.get("/status")
async def document_status(user: dict = Depends(get_current_user)):
    return await storage_status()


@router.get("/entries/{module}/{entity_id}")
async def list_documents(module: str, entity_id: str, user: dict = Depends(get_current_user)):
    entity = await load_entity(module, entity_id, user, "view")
    files = files_of(entity)
    legacy = [{"filename": a, "original_name": a, "legacy": True} if isinstance(a, str) else {**a, "legacy": True}
              for a in entity.get("attachments") or [] if not (isinstance(a, dict) and a.get("id"))]
    storage = await storage_status()
    locked = locked_for(entity, user)
    site_note = await photo_block(module, entity, user["company_id"])
    from site_photo_purge import due_of, gone_notes
    key = lambda f: f.get("id") or f"name:{f.get('filename')}"
    notes = await gone_notes(user["company_id"], [key(f) for f in files + legacy])
    from photo_archive import on_shelf
    shelved = await on_shelf(user["company_id"], [f["id"] for f in files], [f.get("filename") for f in legacy])
    files, legacy = ([{**f, "gone": notes[key(f)]} if key(f) in notes else {**f, "archived": True} if key(f) in shelved else f
                      for f in group] for group in (files, legacy))
    return {"module": module, "entity_id": entity_id, "files": files + legacy, "count": len(files) + len(legacy) - len(notes),
            "gone_count": len(notes), "purge_due": await due_of(user["company_id"], site_of(module, entity)),
            "checked": entity.get("checked_status") == "checked", "locked": locked, "site_note": site_note,
            "can_add": storage["ready"] and can(user, module, "add") and len(files) < PER_ENTRY and not site_note and await wallet_allows(user, module, entity, "add"),
            "can_remove": can(user, module, "remove") and not locked and await wallet_allows(user, module, entity, "remove"),
            "lock_note": "This entry is checked. Only the owner can remove its photos." if locked else None,
            "storage": storage}


@router.post("/entries/{module}/{entity_id}/uploads")
async def start_upload(module: str, entity_id: str, body: UploadStart, user: dict = Depends(get_current_user)):
    if not (await storage_status())["ready"]:
        raise HTTPException(503, "Photo storage is not set up yet")
    entity = await load_entity(module, entity_id, user, "add")
    if body.content_type not in ALLOWED_TYPES:
        raise HTTPException(400, "Only photos (JPG, PNG, WebP, GIF) and PDF files can be attached")
    if body.size > MAX_BYTES:
        raise HTTPException(413, f"Each file can be at most {MAX_BYTES // (1024 * 1024)} MB")
    files = files_of(entity)
    if body.sha256:
        same = next((f for f in files if f.get("sha256") == body.sha256), None)
        if same:
            return {"duplicate": True, "file": same}
    most = body.most or PER_ENTRY
    if not room(files, most, bool(body.most)):
        raise HTTPException(409, f"An entry can hold at most {most} {'photos' if body.most else 'files'}")
    session = {"id": str(uuid.uuid4()), "company_id": user["company_id"], "user_id": user["id"], "module": module, "most": most, "phone": bool(body.most),
               "entity_id": entity_id, "file_name": body.file_name.strip()[:200], "size": body.size,
               "sha256": body.sha256, "chunk_size": CHUNK_BYTES, "total_chunks": -(-body.size // CHUNK_BYTES),
               "status": "open", "created_at": now().isoformat(), "expires_at": now() + timedelta(hours=24)}
    await raw_db.upload_sessions.insert_one(dict(session))
    return {"duplicate": False, "upload_id": session["id"], "chunk_size": CHUNK_BYTES, "total_chunks": session["total_chunks"]}


async def own_session(upload_id, user, **extra):
    session = await raw_db.upload_sessions.find_one({"id": upload_id, "company_id": user["company_id"], "user_id": user["id"], **extra}, {"_id": 0})
    if not session:
        raise HTTPException(404, "Upload not found or expired — please add the file again")
    return session


@router.put("/uploads/{upload_id}/chunks/{index}")
async def put_chunk(upload_id: str, index: int, request: Request, user: dict = Depends(get_current_user)):
    session = await own_session(upload_id, user)
    if session["status"] != "open":
        raise HTTPException(409, "This upload is already finishing")
    total, size = session["total_chunks"], session["chunk_size"]
    if not 0 <= index < total:
        raise HTTPException(400, "Unknown file part")
    expected = size if index < total - 1 else session["size"] - size * (total - 1)
    if int(request.headers.get("content-length") or 0) > expected:
        raise HTTPException(413, "File part is larger than expected")
    data = bytearray()
    async for piece in request.stream():
        data.extend(piece)
        if len(data) > expected:
            raise HTTPException(413, "File part is larger than expected")
    if len(data) != expected:
        raise HTTPException(400, "File part arrived incomplete — retrying")
    data = bytes(data)
    await raw_db.upload_chunks.update_one({"_id": f"{upload_id}:{index}"}, {"$set": {
        "upload_id": upload_id, "index": index, "data": Binary(data), "expires_at": session["expires_at"]}}, upsert=True)
    await raw_db.upload_sessions.update_one({"id": upload_id}, {"$addToSet": {"received": index}})
    return {"received": index, "total": total}


async def assemble(session):
    chunks = await raw_db.upload_chunks.find({"upload_id": session["id"]}).sort("index", 1).to_list(session["total_chunks"] + 1)
    if [c["index"] for c in chunks] != list(range(session["total_chunks"])):
        raise HTTPException(400, "Some parts of the file are missing — please retry")
    data = b"".join(bytes(c["data"]) for c in chunks)
    if len(data) != session["size"]:
        raise HTTPException(400, "File size does not match — please retry")
    return data


async def put_pair(name, base, ext, data, content_type, thumb):
    storage = driver(name)
    path = await storage.put(f"{base}.{ext}", data, content_type)
    thumb_path = await storage.put(f"{base}_t.webp", thumb, "image/webp") if thumb else None
    return path, thumb_path


async def store(user, session, data, sha256, tags):
    content_type, ext = sniff(data)
    photo = content_type.startswith("image/")
    thumb, width, height = await asyncio.to_thread(preview, data) if photo else (None, None, None)
    file_id, stamp = str(uuid.uuid4()), now()
    base = f"sitepe/{user['company_id']}/{tags['site_id'] or 'company'}/{session['module']}/{stamp:%Y/%m}/{file_id}"
    name = await choose()
    if not name:
        raise HTTPException(503, "Photo storage is not set up yet")
    try:
        path, thumb_path = await put_pair(name, base, ext, data, content_type, thumb)
    except HTTPException as error:
        # Supabase first; if it fails mid-save the photo still lands safely in Emergent storage.
        if name != "supabase" or error.status_code != 503 or not os.environ.get("EMERGENT_LLM_KEY"):
            raise
        mark_down("supabase")
        name = "emergent"
        path, thumb_path = await put_pair(name, base, ext, data, content_type, thumb)
    original = session["file_name"]
    if not original.lower().endswith(f".{ext}") and not (ext == "jpg" and original.lower().endswith(".jpeg")):
        original = f"{original.rsplit('.', 1)[0]}.{ext}"
    ref = {"id": file_id, "filename": f"{file_id}.{ext}", "original_name": original, "kind": "photo" if photo else "pdf",
           "content_type": content_type, "size": len(data), "sha256": sha256, "has_thumb": bool(thumb),
           "width": width, "height": height, "path": f"/uploads/{user['company_id']}/{file_id}.{ext}",
           "uploaded_by": user["id"], "uploaded_by_name": user.get("name"), "uploaded_at": stamp.isoformat()}
    await db.uploaded_files.insert_one({**ref, "company_id": user["company_id"], "module": session["module"],
                                        "entity_id": session["entity_id"], "driver": name, "storage_path": path,
                                        "thumb_path": thumb_path, "tags": tags, "is_deleted": False})
    return ref


@router.post("/uploads/{upload_id}/complete")
async def complete_upload(upload_id: str, user: dict = Depends(get_current_user)):
    session = await raw_db.upload_sessions.find_one_and_update(
        {"id": upload_id, "company_id": user["company_id"], "user_id": user["id"], "status": "open"},
        {"$set": {"status": "finishing"}}, projection={"_id": 0}, return_document=ReturnDocument.AFTER)
    if not session:
        done = await own_session(upload_id, user)
        if done.get("result"):
            return done["result"]
        raise HTTPException(409, "This upload is already finishing")
    try:
        entity = await load_entity(session["module"], session["entity_id"], user, "add")
        data = await assemble(session)
        sha256 = hashlib.sha256(data).hexdigest()
        if session.get("sha256") and session["sha256"] != sha256:
            raise HTTPException(400, "File changed during upload — please retry")
        same = next((f for f in files_of(entity) if f.get("sha256") == sha256), None)
        collection, most, phone = MODULES[session["module"]]["collection"], session.get("most") or PER_ENTRY, bool(session.get("phone"))
        if same:
            result = {"duplicate": True, "file": same}
        elif not room(files_of(entity), most, phone):   # full already: nothing is stored
            raise HTTPException(409, f"An entry can hold at most {most} {'photos' if phone else 'files'}")
        else:
            ref = await store(user, session, data, sha256, await tags_for(session["module"], entity, user["company_id"]))
            # One atomic step: only attach if there is room and no file with the same fingerprint arrived meanwhile.
            pushed = await db[collection].update_one(
                {"id": session["entity_id"], "company_id": user["company_id"], **room_filter(most, phone), "attachments.sha256": {"$ne": sha256}},
                {"$push": {"attachments": ref}})
            if pushed.matched_count:
                result = {"duplicate": False, "file": ref}
            else:
                await drop_refused(user, ref["id"])
                latest = await load_entity(session["module"], session["entity_id"], user, "add")
                same = next((f for f in files_of(latest) if f.get("sha256") == sha256), None)
                if not same:
                    raise HTTPException(409, f"An entry can hold at most {most} {'photos' if phone else 'files'}")
                result = {"duplicate": True, "file": same}
    except Exception:
        await raw_db.upload_sessions.update_one({"id": upload_id, "status": "finishing"}, {"$set": {"status": "open"}})
        raise
    await raw_db.upload_sessions.update_one({"id": upload_id}, {"$set": {"status": "done", "result": result}})
    await raw_db.upload_chunks.delete_many({"upload_id": upload_id})
    await erase_left(user)
    return result


@router.delete("/uploads/{upload_id}")
async def cancel_upload(upload_id: str, user: dict = Depends(get_current_user)):
    await own_session(upload_id, user)
    await raw_db.upload_sessions.update_one({"id": upload_id, "status": "open"}, {"$set": {"status": "cancelled"}})
    await raw_db.upload_chunks.delete_many({"upload_id": upload_id})
    return {"message": "Upload cancelled"}


def disposition(kind, name):
    safe = "".join(ch if ch.isascii() and ch not in '"\\' else "_" for ch in name)
    return f"{kind}; filename=\"{safe}\"; filename*=UTF-8''{quote(name)}"


@router.get("/files/{file_id}/{variant}")
async def file_content(file_id: str, variant: str, module: str, entity_id: str, request: Request,
                       download: bool = False, user: dict = Depends(get_current_user)):
    if variant not in ("thumb", "original"):
        raise HTTPException(400, "Unknown file view")
    entity = await load_entity(module, entity_id, user, "view")
    if not any(f["id"] == file_id for f in files_of(entity)):
        raise HTTPException(404, "File not found on this entry")
    from site_photo_purge import gone_notes
    gone = await gone_notes(user["company_id"], [file_id])
    if gone:
        raise HTTPException(410, gone[file_id]["text"])
    meta = await raw_db.uploaded_files.find_one({"id": file_id, "company_id": user["company_id"], "is_deleted": {"$ne": True}}, {"_id": 0})
    if not meta:
        raise HTTPException(404, "File not found")
    thumb = variant == "thumb" and meta.get("thumb_path")
    path = meta["thumb_path"] if thumb else meta["storage_path"]
    etag = f'"{meta["sha256"][:32]}-{"t" if thumb else "o"}"'
    headers = {"Cache-Control": "private, max-age=86400, immutable", "ETag": etag, "X-Content-Type-Options": "nosniff"}
    if request.headers.get("if-none-match") == etag:
        return Response(status_code=304, headers=headers)
    data = thumbs.get(path) if thumb else None
    if data is None:
        data = await driver((meta.get("thumb_driver") if thumb else None) or meta["driver"]).get(path)
        if thumb:
            thumbs.put(path, data)
    headers["Content-Disposition"] = disposition("attachment" if download else "inline", meta["original_name"])
    return Response(data, media_type="image/webp" if thumb else meta["content_type"], headers=headers)


@router.delete("/entries/{module}/{entity_id}/files/{file_id}")
async def remove_document(module: str, entity_id: str, file_id: str, user: dict = Depends(get_current_user)):
    entity = await load_entity(module, entity_id, user, "remove")
    if locked_for(entity, user):
        raise HTTPException(403, "This entry is checked. Only the owner can remove its photos.")
    if not any(f["id"] == file_id for f in files_of(entity)):
        raise HTTPException(404, "File not found on this entry")
    cid = user["company_id"]
    await db[MODULES[module]["collection"]].update_one({"id": entity_id, "company_id": cid}, {"$pull": {"attachments": {"id": file_id}}})
    shared = module == "challans" and await raw_db.bills.count_documents({"company_id": cid, "attachments.id": file_id}, limit=1)
    if not shared:
        # Soft delete: the stored object is kept so a backup restore can bring the photo back.
        await db.uploaded_files.update_one({"id": file_id, "company_id": cid, "entity_id": entity_id}, {"$set": {
            "is_deleted": True, "deleted_at": now().isoformat(), "deleted_by": user["id"], "deleted_by_name": user.get("name")}})
    return {"message": "Photo removed"}
