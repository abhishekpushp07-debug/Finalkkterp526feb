"""Company logo API. Anyone signed in to the company can see it; only the Owner / Super Admin change it (checked in company_logo). No new right."""
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import Response

import company_logo
from deps import get_current_user

router = APIRouter(prefix="/api/company/logo", tags=["Company logo"])


@router.get("")
async def logo_info(user: dict = Depends(get_current_user)):
    return await company_logo.info(user["company_id"])


@router.get("/image")
async def logo_image(user: dict = Depends(get_current_user)):
    data = await company_logo.logo_bytes(user["company_id"])
    if not data:
        raise HTTPException(404, "No company logo")
    return Response(content=data, media_type="image/png", headers={"Cache-Control": "no-store"})


@router.put("")
async def save_logo(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    return await company_logo.save(user, await file.read(company_logo.MAX_BYTES + 1))


@router.delete("")
async def remove_logo(user: dict = Depends(get_current_user)):
    return await company_logo.remove(user)
