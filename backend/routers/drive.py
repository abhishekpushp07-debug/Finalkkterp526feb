"""Company Drive: built-in folders per site and section, own sub-folders, resumable upload, private viewing.
Files use the same storage pipeline as entry photos (Supabase first, Emergent storage fallback) and the same file register.
Who may see, add, rename or delete comes from Role Access (operations.drive.* and operations.drive_remove.delete); every action keeps its doer's name."""
import asyncio
import hashlib
import os
import re
import uuid
from datetime import timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from pymongo import ReturnDocument

import drive_service as svc
from deps import db, get_current_user, raw_db
from documents.drivers import DRIVE_MAX_BYTES, choose_drive, driver, mark_down
from documents.images import preview
from documents.service import CHUNK_BYTES, thumbs
from routers.documents import UploadStart, assemble, disposition, now, own_session, put_pair

router = APIRouter(prefix="/api/drive", tags=["Company Drive"])
FILE_FIELDS = {"_id": 0, "id": 1, "original_name": 1, "kind": 1, "content_type": 1, "size": 1, "has_thumb": 1, "uploaded_by": 1,
               "uploaded_by_name": 1, "uploaded_at": 1, "folder_id": 1, "entity_id": 1, "updated_by_name": 1, "updated_at": 1,
               "checked_status": 1, "checked_by": 1, "checked_at": 1}
LIVE = {"module": "drive", "is_deleted": {"$ne": True}}
MAX_MB = DRIVE_MAX_BYTES // (1024 * 1024)
EVENT_FIELDS = {"_id": 0, "id": 1, "created_at": 1, "user_name": 1, "action": 1, "module_name": 1, "record_id": 1,
                **{f"{side}.{f}": 1 for side in ("old_values", "new_values") for f in ("original_name", "name", "entity_id", "root", "is_deleted", "checked_status")}}
IST_OFFSET = timedelta(hours=5, minutes=30)


class FolderBody(BaseModel):
    root: str = Field(max_length=80)
    parent_id: Optional[str] = None
    name: str = Field(min_length=1, max_length=80)


class NameBody(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class DriveUpload(UploadStart):
    root: str = Field(max_length=80)
    folder_id: Optional[str] = None


@router.on_event("startup")
async def drive_indexes():
    await raw_db.drive_folders.create_index([("company_id", 1), ("root", 1), ("parent_id", 1), ("name_key", 1)], name="drive_folder_place")
    await raw_db.drive_folders.create_index([("company_id", 1), ("id", 1)], name="drive_folder_id")
    await raw_db.uploaded_files.create_index([("company_id", 1), ("module", 1), ("entity_id", 1), ("folder_id", 1)], name="docs_drive_folder")


async def checker_names(cid, files):
    ids = list({f.get("checked_by") for f in files} - {None})
    return {u["id"]: u.get("name") for u in await raw_db.users.find({"company_id": cid, "id": {"$in": ids}}, {"_id": 0, "id": 1, "name": 1}).to_list(None)} if ids else {}


def public_file(row, checkers=None):
    name = row.get("original_name")
    return {"id": row["id"], "name": name, "original_name": name, "kind": row.get("kind"), "content_type": row.get("content_type"), "size": row.get("size", 0),
            "has_thumb": bool(row.get("has_thumb")), "uploaded_by_name": row.get("uploaded_by_name"), "uploaded_at": row.get("uploaded_at"),
            "renamed_by_name": row.get("updated_by_name"), "renamed_at": row.get("updated_at"), "root": row.get("entity_id"), "folder_id": row.get("folder_id"),
            "checked_status": row.get("checked_status") or "unchecked", "checked_by_name": (checkers or {}).get(row.get("checked_by")), "checked_at": row.get("checked_at")}


def public_folder(row, files=0):
    return {"id": row["id"], "name": row["name"], "files": files, "created_by_name": row.get("created_by_name"), "created_at": row.get("created_at")}


@router.get("/home")
async def drive_home(user: dict = Depends(get_current_user)):
    """The company card and every built-in folder this person may open, with how much each holds."""
    cid = user["company_id"]
    used = {r["_id"]: r for r in await raw_db.uploaded_files.aggregate([{"$match": {"company_id": cid, **LIVE}}, {"$group": {
        "_id": "$entity_id", "files": {"$sum": 1}, "bytes": {"$sum": {"$ifNull": ["$size", 0]}}}}]).to_list(None)}

    def row(key, name, **extra):
        return {"key": key, "name": name, "files": used.get(key, {}).get("files", 0), "bytes": used.get(key, {}).get("bytes", 0), **extra}
    sections = [row(key, name) for key, (name, _) in svc.SECTIONS.items() if svc.can_section(user, key)]
    sites = [row(f"site:{s['id']}", s["name"], code=s.get("code"), status=s.get("status") or "active") for s in await svc.visible_sites(user)]
    name = await choose_drive()
    company = await raw_db.companies.find_one({"id": cid}, {"_id": 0, "name": 1, "code": 1}) or {}
    shown = sections + sites
    return {"company": company, "sections": sections, "sites": sites, "accepted": list(svc.EXTENSIONS), "max_mb": MAX_MB, "can": svc.rights(user),
            "totals": {"folders": len(shown), "files": sum(r["files"] for r in shown), "bytes": sum(r["bytes"] for r in shown)},
            "storage": {"ready": bool(name), "label": driver(name).label if name else None}}


@router.get("/browse")
async def browse(root: str, folder_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    base = await svc.open_root(user, root)
    folder = await svc.folder_of(cid, root, folder_id) if folder_id else None
    folders = await raw_db.drive_folders.find({"company_id": cid, "root": root, "parent_id": folder_id, "is_deleted": {"$ne": True}}, {"_id": 0}).sort("name_key", 1).to_list(2000)
    inside = {r["_id"]: r["n"] for r in await raw_db.uploaded_files.aggregate([
        {"$match": {"company_id": cid, **LIVE, "entity_id": root, "folder_id": {"$in": [f["id"] for f in folders]}}},
        {"$group": {"_id": "$folder_id", "n": {"$sum": 1}}}]).to_list(None)} if folders else {}
    files = await raw_db.uploaded_files.find({"company_id": cid, **LIVE, "entity_id": root, "folder_id": folder_id}, FILE_FIELDS).sort("uploaded_at", -1).to_list(3000)
    checkers = await checker_names(cid, files)
    can = {name: allowed and not base["read_only"] for name, allowed in svc.rights(user).items()}
    return {"root": base, "crumbs": await svc.crumbs(cid, folder), "folders": [public_folder(f, inside.get(f["id"], 0)) for f in folders],
            "files": [public_file(f, checkers) for f in files], "can": can, "can_add": can["add"], "max_mb": MAX_MB, "accepted": list(svc.EXTENSIONS)}


@router.get("/search")
async def search(q: str, user: dict = Depends(get_current_user)):
    """Files by name, only inside the folders this person may open."""
    text = q.strip()
    if len(text) < 2:
        raise HTTPException(400, "Kam se kam 2 akshar likhiye")
    cid = user["company_id"]
    names = await svc.open_roots(user)
    found = await raw_db.uploaded_files.find({"company_id": cid, **LIVE, "entity_id": {"$in": list(names)},
                                              "original_name": {"$regex": re.escape(text), "$options": "i"}}, FILE_FIELDS).sort("uploaded_at", -1).limit(60).to_list(60)
    folder_ids = list({f.get("folder_id") for f in found} - {None})
    folders = {f["id"]: f["name"] for f in await raw_db.drive_folders.find({"company_id": cid, "id": {"$in": folder_ids}}, {"_id": 0, "id": 1, "name": 1}).to_list(None)} if folder_ids else {}
    checkers = await checker_names(cid, found)
    return {"files": [public_file(f, checkers) | {"root_name": names[f["entity_id"]], "folder_name": folders.get(f.get("folder_id"))} for f in found],
            "can": svc.rights(user)}


def event_kind(event, new, old):
    if event["action"] == "created":
        return "added"
    if event["action"] == "deleted" or (new.get("is_deleted") and not old.get("is_deleted")):
        return "removed"
    if new.get("name") != old.get("name") or new.get("original_name") != old.get("original_name"):
        return "renamed"
    status = new.get("checked_status")
    return status if status != old.get("checked_status") and status in ("checked", "rejected", "flagged") else None


@router.get("/activity")
async def activity(root: Optional[str] = None, limit: int = 150, user: dict = Depends(get_current_user)):
    """Drive ki history: kisne kaunsi file daali, naam badla, hatayi ya check ki. Read from the same audit trail as Global History."""
    cid = user["company_id"]
    names = await svc.open_roots(user)
    if root and root not in names:
        raise HTTPException(403, "Yeh folder aapke liye khula nahi hai")
    drive_file = {"module_name": "uploaded_files", "$or": [{"new_values.module": "drive"}, {"old_values.module": "drive"}]}
    events = await raw_db.audit_logs.find({"company_id": cid, "audit_version": 2, "$or": [{"module_name": "drive_folders"}, drive_file]},
                                          EVENT_FIELDS).sort("created_at", -1).limit(2000).to_list(2000)
    rows, limit = [], max(1, min(limit, 500))
    for event in events:
        new, old = event.get("new_values") or {}, event.get("old_values") or {}
        folder = event["module_name"] == "drive_folders"
        place_key, name_key = ("root", "name") if folder else ("entity_id", "original_name")
        place, what = new.get(place_key) or old.get(place_key), event_kind(event, new, old)
        if not what or place not in names or (root and place != root):
            continue
        rows.append({"id": event["id"], "at": event["created_at"], "by": event.get("user_name") or "", "what": what, "kind": "folder" if folder else "file",
                     "name": new.get(name_key) or old.get(name_key), "old_name": old.get(name_key) if what == "renamed" else None,
                     "root": place, "root_name": names[place], "record_id": event.get("record_id")})
        if len(rows) >= limit:
            break
    return {"events": rows, "history_module": {"file": "uploaded_files", "folder": "drive_folders"}}


async def name_free(cid, root, parent_id, name, skip=None):
    same = await raw_db.drive_folders.find_one({"company_id": cid, "root": root, "parent_id": parent_id, "name_key": name.lower(), "is_deleted": {"$ne": True}}, {"_id": 0, "id": 1})
    if same and same["id"] != skip:
        raise HTTPException(409, f"'{name}' naam ka folder yahan pehle se hai")


@router.post("/folders")
async def create_folder(body: FolderBody, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    base = await svc.open_root(user, body.root, write=True)
    if body.parent_id and len(await svc.crumbs(cid, await svc.folder_of(cid, body.root, body.parent_id))) >= svc.MAX_DEPTH:
        raise HTTPException(409, "Folder ke andar itne gehre folder nahi ban sakte")
    name = svc.clean_name(body.name)
    await name_free(cid, body.root, body.parent_id, name)
    doc = {"id": str(uuid.uuid4()), "company_id": cid, "root": body.root, "parent_id": body.parent_id, "name": name, "name_key": name.lower(),
           "site_id": base["site_id"], "created_by": user["id"], "created_by_name": user.get("name"), "created_at": now().isoformat(), "is_deleted": False}
    await db.drive_folders.insert_one(dict(doc))
    return {"message": f"Folder '{name}' ban gaya", "folder": public_folder(doc)}


async def own_folder(folder_id, user):
    folder = await raw_db.drive_folders.find_one({"company_id": user["company_id"], "id": folder_id, "is_deleted": {"$ne": True}}, {"_id": 0})
    if not folder:
        raise HTTPException(404, "Folder nahi mila")
    await svc.open_root(user, folder["root"], write=True)
    return folder


def doer(user, prefix):
    return {f"{prefix}_by": user["id"], f"{prefix}_by_name": user.get("name"), f"{prefix}_at": now().isoformat()}


@router.put("/folders/{folder_id}")
async def rename_folder(folder_id: str, body: NameBody, user: dict = Depends(get_current_user)):
    folder = await own_folder(folder_id, user)
    name = svc.clean_name(body.name)[:80]
    await name_free(user["company_id"], folder["root"], folder.get("parent_id"), name, skip=folder_id)
    await db.drive_folders.update_one({"company_id": user["company_id"], "id": folder_id}, {"$set": {"name": name, "name_key": name.lower(), **doer(user, "updated")}})
    return {"message": "Folder ka naam badal gaya", "name": name}


@router.delete("/folders/{folder_id}")
async def remove_folder(folder_id: str, user: dict = Depends(get_current_user)):
    folder, cid = await own_folder(folder_id, user), user["company_id"]
    holds = (await raw_db.drive_folders.count_documents({"company_id": cid, "parent_id": folder_id, "is_deleted": {"$ne": True}}, limit=1)
             or await raw_db.uploaded_files.count_documents({"company_id": cid, **LIVE, "folder_id": folder_id}, limit=1))
    if holds:
        raise HTTPException(409, "Folder khali nahi hai. Pehle iske andar ki files aur folder hataiye.")
    await db.drive_folders.update_one({"company_id": cid, "id": folder_id}, {"$set": {"is_deleted": True, **doer(user, "deleted")}})
    return {"message": f"Folder '{folder['name']}' hata diya gaya"}


async def same_file(cid, root, folder_id, sha256):
    return await raw_db.uploaded_files.find_one({"company_id": cid, **LIVE, "entity_id": root, "folder_id": folder_id, "sha256": sha256}, FILE_FIELDS)


@router.post("/uploads")
async def start_upload(body: DriveUpload, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    await svc.open_root(user, body.root, write=True)
    if body.folder_id:
        await svc.folder_of(cid, body.root, body.folder_id)
    svc.extension(body.file_name)
    if body.size > DRIVE_MAX_BYTES:
        raise HTTPException(413, f"Ek file zyada se zyada {MAX_MB} MB ki ho sakti hai")
    if not await choose_drive():
        raise HTTPException(503, "File storage abhi taiyar nahi hai")
    same = await same_file(cid, body.root, body.folder_id, body.sha256) if body.sha256 else None
    if same:
        return {"duplicate": True, "file": public_file(same)}
    session = {"id": str(uuid.uuid4()), "company_id": cid, "user_id": user["id"], "module": "drive", "entity_id": body.root, "folder_id": body.folder_id,
               "file_name": body.file_name.strip()[:200], "size": body.size, "sha256": body.sha256, "chunk_size": CHUNK_BYTES,
               "total_chunks": -(-body.size // CHUNK_BYTES), "status": "open", "created_at": now().isoformat(), "expires_at": now() + timedelta(hours=24)}
    await raw_db.upload_sessions.insert_one(dict(session))
    return {"duplicate": False, "upload_id": session["id"], "chunk_size": CHUNK_BYTES, "total_chunks": session["total_chunks"]}


async def store(user, session, base, data, sha256):
    content_type, ext, kind = svc.drive_sniff(data, session["file_name"])
    thumb, width, height = await asyncio.to_thread(preview, data) if kind == "photo" else (None, None, None)
    file_id, stamp, cid = str(uuid.uuid4()), now(), user["company_id"]
    place = f"sitepe/{cid}/drive/{base['key'].replace(':', '-')}/{stamp:%Y/%m}/{file_id}"
    folder = await svc.folder_of(cid, base["key"], session["folder_id"]) if session.get("folder_id") else None
    name = await choose_drive()
    if not name:
        raise HTTPException(503, "File storage abhi taiyar nahi hai")
    try:
        path, thumb_path = await put_pair(name, place, ext, data, content_type, thumb)
    except HTTPException as error:
        # Supabase first; if it fails mid-save the file still lands safely in Emergent storage.
        if name != "supabase_drive" or error.status_code != 503 or not os.environ.get("EMERGENT_LLM_KEY"):
            raise
        mark_down("supabase_drive")
        name = "emergent"
        path, thumb_path = await put_pair(name, place, ext, data, content_type, thumb)
    original = session["file_name"]
    if not original.lower().endswith(f".{ext}") and not (ext == "jpg" and original.lower().endswith(".jpeg")):
        original = f"{original.rsplit('.', 1)[0]}.{ext}"
    # created_* / site_id / upload_date / checked_status: the same face every entry shows to Checking and History.
    row = {"id": file_id, "filename": f"{file_id}.{ext}", "original_name": original, "kind": kind, "content_type": content_type, "size": len(data),
           "sha256": sha256, "has_thumb": bool(thumb), "width": width, "height": height, "path": f"/uploads/{cid}/{file_id}.{ext}",
           "uploaded_by": user["id"], "uploaded_by_name": user.get("name"), "uploaded_at": stamp.isoformat(), "company_id": cid, "module": "drive",
           "entity_id": base["key"], "folder_id": session.get("folder_id"), "driver": name, "storage_path": path, "thumb_path": thumb_path,
           "tags": {"party_id": None, "party_name": None, "site_id": base["site_id"], "site_name": base["name"] if base["site_id"] else None, "entry_date": None},
           "created_by": user["id"], "created_by_name": user.get("name"), "created_at": stamp.isoformat(), "site_id": base["site_id"],
           "upload_date": (stamp + IST_OFFSET).strftime("%Y-%m-%d"), "checked_status": "unchecked",
           "folder_path": " / ".join([base["name"], *[c["name"] for c in await svc.crumbs(cid, folder)]]), "is_deleted": False}
    await db.uploaded_files.insert_one(dict(row))
    return row


@router.post("/uploads/{upload_id}/complete")
async def complete_upload(upload_id: str, user: dict = Depends(get_current_user)):
    session = await raw_db.upload_sessions.find_one_and_update(
        {"id": upload_id, "company_id": user["company_id"], "user_id": user["id"], "module": "drive", "status": "open"},
        {"$set": {"status": "finishing"}}, projection={"_id": 0}, return_document=ReturnDocument.AFTER)
    if not session:
        done = await own_session(upload_id, user, module="drive")
        if done.get("result"):
            return done["result"]
        raise HTTPException(409, "Yeh upload pehle se poora ho raha hai")
    try:
        base = await svc.open_root(user, session["entity_id"], write=True)
        data = await assemble(session)
        sha256 = hashlib.sha256(data).hexdigest()
        if session.get("sha256") and session["sha256"] != sha256:
            raise HTTPException(400, "Upload ke dauran file badal gayi. Dobara koshish kijiye.")
        same = await same_file(user["company_id"], session["entity_id"], session.get("folder_id"), sha256)
        result = {"duplicate": bool(same), "file": public_file(same or await store(user, session, base, data, sha256))}
    except Exception:
        await raw_db.upload_sessions.update_one({"id": upload_id, "status": "finishing"}, {"$set": {"status": "open"}})
        raise
    await raw_db.upload_sessions.update_one({"id": upload_id}, {"$set": {"status": "done", "result": result}})
    await raw_db.upload_chunks.delete_many({"upload_id": upload_id})
    return result


async def file_of(file_id, user, write=False):
    meta = await raw_db.uploaded_files.find_one({"id": file_id, "company_id": user["company_id"], **LIVE}, {"_id": 0})
    if not meta:
        raise HTTPException(404, "File nahi mili")
    await svc.open_root(user, meta["entity_id"], write=write)
    return meta


@router.get("/files/{file_id}/{variant}")
async def file_content(file_id: str, variant: str, request: Request, download: bool = False, user: dict = Depends(get_current_user)):
    if variant not in ("thumb", "original"):
        raise HTTPException(400, "Unknown file view")
    meta = await file_of(file_id, user)
    thumb = variant == "thumb" and meta.get("thumb_path")
    path = meta["thumb_path"] if thumb else meta["storage_path"]
    etag = f'"{meta["sha256"][:32]}-{"t" if thumb else "o"}"'
    headers = {"Cache-Control": "private, max-age=86400, immutable", "ETag": etag, "X-Content-Type-Options": "nosniff"}
    if request.headers.get("if-none-match") == etag:
        return Response(status_code=304, headers=headers)
    data = thumbs.get(path) if thumb else None
    if data is None:
        data = await driver(meta["driver"]).get(path)
        if thumb:
            thumbs.put(path, data)
    inline = not download and meta.get("kind") in ("photo", "pdf")
    headers["Content-Disposition"] = disposition("inline" if inline else "attachment", meta["original_name"])
    return Response(data, media_type="image/webp" if thumb else meta["content_type"], headers=headers)


@router.put("/files/{file_id}")
async def rename_file(file_id: str, body: NameBody, user: dict = Depends(get_current_user)):
    meta = await file_of(file_id, user, write=True)
    ext = meta["filename"].rsplit(".", 1)[-1]
    name = svc.clean_name(body.name)
    stem = name.rsplit(".", 1)[0] if name.lower().endswith(f".{ext}") or (ext == "jpg" and name.lower().endswith(".jpeg")) else name
    name = f"{stem}.{ext}"
    if name == meta["original_name"]:
        return {"message": "Naam wahi hai", "name": name}
    changes = {"original_name": name, **doer(user, "updated")}
    if meta.get("checked_status") in ("checked", "rejected", "flagged"):
        # A changed file goes back to Checking, like any changed entry (the owner gets a red alert when it was checked).
        changes.update({"checked_status": "unchecked", "checked_by": None, "checked_at": None, "first_opened_at": None, "opened_by": None})
    await db.uploaded_files.update_one({"id": file_id, "company_id": user["company_id"]}, {"$set": changes})
    return {"message": "File ka naam badal gaya", "name": name}


@router.delete("/files/{file_id}")
async def remove_file(file_id: str, user: dict = Depends(get_current_user)):
    meta = await file_of(file_id, user, write=True)
    # Soft delete, like entry photos: the stored object stays so a backup restore can bring the file back.
    await db.uploaded_files.update_one({"id": file_id, "company_id": user["company_id"]}, {"$set": {"is_deleted": True, **doer(user, "deleted")}})
    return {"message": f"'{meta['original_name']}' hata di gayi"}
