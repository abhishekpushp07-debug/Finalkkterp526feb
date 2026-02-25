"""File Upload router: Upload, Attachments, File Serve"""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from pathlib import Path
from datetime import datetime, timezone
import uuid, shutil

from deps import db, get_current_user, UPLOAD_DIR

router = APIRouter(prefix="/api", tags=["Uploads"])

@router.post("/upload")
async def upload_file(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    company_folder = UPLOAD_DIR / user["company_id"]
    company_folder.mkdir(exist_ok=True)
    ext = Path(file.filename).suffix
    filename = f"{uuid.uuid4()}{ext}"
    file_path = company_folder / filename
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    return {"filename": filename, "original_name": file.filename, "path": f"/uploads/{user['company_id']}/{filename}", "size": file_path.stat().st_size}

@router.post("/{module}/{entity_id}/attachments")
async def add_attachment(module: str, entity_id: str, file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    module_map = {"challans": db.challans, "bills": db.bills, "payments": db.payments, "expenses": db.expenses}
    collection = module_map.get(module)
    if collection is None: raise HTTPException(status_code=400, detail="Invalid module for attachments")
    entity = await collection.find_one({"id": entity_id, "company_id": user["company_id"]}, {"_id": 0})
    if not entity: raise HTTPException(status_code=404, detail="Entity not found")
    company_folder = UPLOAD_DIR / user["company_id"]
    company_folder.mkdir(exist_ok=True)
    ext = Path(file.filename).suffix
    filename = f"{uuid.uuid4()}{ext}"
    file_path = company_folder / filename
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    attachment = {"filename": filename, "original_name": file.filename, "path": f"/uploads/{user['company_id']}/{filename}", "size": file_path.stat().st_size, "uploaded_by": user["id"], "uploaded_at": datetime.now(timezone.utc).isoformat()}
    await collection.update_one({"id": entity_id}, {"$push": {"attachments": attachment}})
    return {"message": "Attachment added", "attachment": attachment}

@router.delete("/{module}/{entity_id}/attachments/{filename}")
async def remove_attachment(module: str, entity_id: str, filename: str, user: dict = Depends(get_current_user)):
    module_map = {"challans": db.challans, "bills": db.bills, "payments": db.payments, "expenses": db.expenses}
    collection = module_map.get(module)
    if collection is None: raise HTTPException(status_code=400, detail="Invalid module")
    await collection.update_one({"id": entity_id, "company_id": user["company_id"]}, {"$pull": {"attachments": {"filename": filename}}})
    file_path = UPLOAD_DIR / user["company_id"] / filename
    if file_path.exists(): file_path.unlink()
    return {"message": "Attachment removed"}

@router.get("/files/{company_id}/{filename}")
async def serve_file(company_id: str, filename: str):
    """Serve uploaded file. FF_FILES_AUTH_HARDEN adds proper Content-Type + Content-Disposition headers."""
    from starlette.responses import FileResponse, JSONResponse
    from feature_flags import flag_enabled

    file_path = UPLOAD_DIR / company_id / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")

    if flag_enabled("FF_FILES_AUTH_HARDEN"):
        # Determine Content-Type from extension
        ext = file_path.suffix.lower()
        mime_map = {
            ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png",
            ".gif": "image/gif",  ".webp": "image/webp",
            ".pdf": "application/pdf",
            ".doc": "application/msword",
            ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            ".xls": "application/vnd.ms-excel",
            ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        }
        content_type = mime_map.get(ext, "application/octet-stream")
        is_image = ext in {".jpg", ".jpeg", ".png", ".gif", ".webp"}
        disposition = "inline" if is_image else f'attachment; filename="{filename}"'
        return FileResponse(file_path, media_type=content_type,
                            headers={"Content-Disposition": disposition})

    # Default: unchanged behavior (no auth required, no explicit headers)
    return FileResponse(file_path)
