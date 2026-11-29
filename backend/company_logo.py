"""The company's own logo: one small picture, printed on papers the company gives out (the Salary Slip PDF).
Owner / Super Admin set or remove it. It lives in the photo storage; an old logo is kept, only marked not in use."""
import io
import uuid
from datetime import datetime, timezone

from fastapi import HTTPException
from PIL import Image, ImageOps, UnidentifiedImageError

from deps import create_audit_log, db
from documents.drivers import choose, driver

MAX_BYTES, EDGE = 3 * 1024 * 1024, 600
FIELDS = {"_id": 0, "id": 1, "width": 1, "height": 1, "size": 1, "updated_at": 1, "updated_by_name": 1}


def boss(user):
    if not (user.get("is_owner") or user.get("is_super_admin")):
        raise HTTPException(403, "Only the Owner or a Super Admin can change the company logo")


def as_png(data):
    """A JPG / PNG / WebP picture made into a PNG of at most 600 px a side (see-through parts stay)."""
    try:
        with Image.open(io.BytesIO(data)) as image:
            if image.format not in ("PNG", "JPEG", "WEBP"):
                raise HTTPException(400, "Use a JPG, PNG or WebP picture for the logo")
            image = ImageOps.exif_transpose(image).convert("RGBA")
            image.thumbnail((EDGE, EDGE))
            out = io.BytesIO()
            image.save(out, "PNG", optimize=True)
            return out.getvalue(), image.size
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise HTTPException(400, "This picture could not be opened. Use a JPG or PNG logo") from None


async def current(company_id, fields=None):
    return await db.company_logos.find_one({"company_id": company_id, "active": True}, fields or {"_id": 0})


async def info(company_id):
    return {"logo": await current(company_id, FIELDS)}


async def logo_bytes(company_id):
    """The logo as PNG bytes; None when there is no logo or the storage does not answer (the paper then carries the name only)."""
    row = await current(company_id)
    if not row:
        return None
    try:
        return await driver(row["driver"]).get(row["storage_path"])
    except HTTPException:
        return None


async def retire(company_id, now):
    return (await db.company_logos.update_many({"company_id": company_id, "active": True}, {"$set": {"active": False, "replaced_at": now}})).modified_count


async def save(user, data):
    boss(user)
    if not data:
        raise HTTPException(400, "Choose a picture for the logo")
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "The logo picture can be at most 3 MB")
    png, (width, height) = as_png(data)
    name = await choose()
    if not name:
        raise HTTPException(503, "Photo storage is not answering right now. Try again in a little while")
    cid, logo_id, now = user["company_id"], str(uuid.uuid4()), datetime.now(timezone.utc).isoformat()
    path = await driver(name).put(f"company-logos/{cid}/{logo_id}.png", png, "image/png")
    await retire(cid, now)
    row = {"id": logo_id, "company_id": cid, "driver": name, "storage_path": path, "width": width, "height": height, "size": len(png), "active": True,
           "updated_by": user["id"], "updated_by_name": user.get("name") or "", "updated_at": now}
    await db.company_logos.insert_one(dict(row))
    await create_audit_log(cid, "company_logo", logo_id, "create", user["id"], user.get("name") or "", after_data={k: row[k] for k in ("id", "width", "height", "size")})
    return {"message": "Company logo saved", **await info(cid)}


async def remove(user):
    boss(user)
    cid = user["company_id"]
    before = await current(cid, FIELDS)
    if not before:
        raise HTTPException(404, "There is no company logo to remove")
    await retire(cid, datetime.now(timezone.utc).isoformat())
    await create_audit_log(cid, "company_logo", before["id"], "remove", user["id"], user.get("name") or "", before_data=before)
    return {"message": "Company logo removed", "logo": None}
