"""Private tenant-scoped documents: durable storage with MongoDB metadata."""
from datetime import datetime, timezone
from pathlib import Path
import mimetypes
import re
import uuid

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response

from deps import db, get_current_user, UPLOAD_DIR
from object_storage import put_object
from transaction_queries import assert_site_access

router = APIRouter(prefix="/api", tags=["Uploads"])
MODULES = {"challans": "challan", "bills": "bill", "payments": "payment", "expenses": "expense"}
EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".csv", ".txt"}
MAX_BYTES = 10 * 1024 * 1024


async def entity_access(module, entity_id, user, *, write=False):
    if module not in MODULES:
        raise HTTPException(400, "Invalid attachment module")
    prefix = MODULES[module]
    permissions = user.get("permissions", [])
    required = [f"{prefix}_create", f"{prefix}_edit"] if write else [f"{prefix}_view"]
    if not (user.get("is_owner") or user.get("is_admin") or any(p in permissions for p in required)):
        raise HTTPException(403, "Attachment access is not permitted")
    entity = await db[module].find_one({"id": entity_id, "company_id": user["company_id"]}, {"_id": 0})
    if not entity:
        raise HTTPException(404, "Entity not found")
    assert_site_access(user, entity["site_id"])
    if write:
        from documents.service import photo_block
        note = await photo_block(module, entity, user["company_id"])
        if note:
            raise HTTPException(409, note)
    return entity


async def save_file(file, user, *, module=None, entity_id=None):
    ext = Path(file.filename or "").suffix.lower()
    if ext not in EXTENSIONS:
        raise HTTPException(400, "Unsupported document type")
    data = await file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "Maximum attachment size is 10 MB")
    if not data:
        raise HTTPException(400, "Empty documents are not allowed")
    filename = f"{uuid.uuid4()}{ext}"
    content_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"
    stored = await put_object(f"sitepe/uploads/{user['company_id']}/{filename}", data, content_type)
    attachment = {"filename": filename, "original_name": Path(file.filename).name,
                  "path": f"/uploads/{user['company_id']}/{filename}", "size": len(data),
                  "uploaded_by": user["id"], "uploaded_at": datetime.now(timezone.utc).isoformat()}
    # Insert a separate dictionary: Motor adds _id, which must not leak in responses.
    await db.uploaded_files.insert_one({**attachment, "id": str(uuid.uuid4()), "company_id": user["company_id"],
                                       "storage_path": stored["path"], "content_type": content_type,
                                       "module": module, "entity_id": entity_id, "is_deleted": False})
    return attachment


@router.post("/upload")
async def upload_file(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    return await save_file(file, user)


@router.post("/{module}/{entity_id}/attachments")
async def add_attachment(module: str, entity_id: str, file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    await entity_access(module, entity_id, user, write=True)
    attachment = await save_file(file, user, module=module, entity_id=entity_id)
    await db[module].update_one({"id": entity_id, "company_id": user["company_id"]}, {"$push": {"attachments": attachment}})
    return {"message": "Attachment added", "attachment": attachment}


@router.delete("/{module}/{entity_id}/attachments/{filename}")
async def remove_attachment(module: str, entity_id: str, filename: str, user: dict = Depends(get_current_user)):
    await entity_access(module, entity_id, user, write=True)
    await db[module].update_one({"id": entity_id, "company_id": user["company_id"]}, {"$pull": {"attachments": {"filename": filename}}})
    # Managed storage has no physical delete API; deny future reads via metadata.
    await db.uploaded_files.update_one({"company_id": user["company_id"], "filename": filename,
                                       "module": module, "entity_id": entity_id}, {"$set": {"is_deleted": True}})
    return {"message": "Attachment removed"}


@router.get("/files/{company_id}/{filename}")
async def serve_file(company_id: str, filename: str, user: dict = Depends(get_current_user)):
    if company_id != user["company_id"]:
        raise HTTPException(404, "File not found")
    if not re.fullmatch(r"[a-zA-Z0-9_-]+\.[a-zA-Z0-9]+", filename):
        raise HTTPException(400, "Invalid filename")
    record = await db.uploaded_files.find_one({"company_id": company_id, "filename": filename}, {"_id": 0})
    from site_photo_purge import gone_notes
    gone = await gone_notes(company_id, [(record or {}).get("id"), f"name:{filename}"])
    if gone:
        raise HTTPException(410, next(iter(gone.values()))["text"])
    if record:
        if record.get("is_deleted"):
            raise HTTPException(404, "File not found")
        if record.get("entity_id"):
            entity = await entity_access(record["module"], record["entity_id"], user)
            if not any(isinstance(a, dict) and a.get("filename") == filename for a in entity.get("attachments", [])):
                raise HTTPException(404, "Attachment removed")
        elif record.get("uploaded_by") != user["id"] and not (user.get("is_owner") or user.get("is_admin")):
            raise HTTPException(403, "File access is not permitted")
        from documents.drivers import driver
        data = await driver(record.get("driver") or "emergent").get(record["storage_path"])
        return Response(data, media_type=record["content_type"], headers={
            "Content-Disposition": f'attachment; filename="{filename}"', "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, no-store"})
    # Read-only compatibility for legacy documents; never save new uploads here.
    for module in MODULES:
        entity = await db[module].find_one({"company_id": company_id, "attachments.filename": filename}, {"_id": 0, "id": 1})
        if entity:
            await entity_access(module, entity["id"], user)
            path = UPLOAD_DIR / company_id / filename
            if path.is_file():
                return FileResponse(path, filename=filename, headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "private, no-store"})
    raise HTTPException(404, "File not found")