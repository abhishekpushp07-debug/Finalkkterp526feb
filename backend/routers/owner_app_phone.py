"""Owner app "धर्म", Phase 3: the Owner's two Settings pages (Android app, Security) and the app's own link / open / unlink calls."""
import asyncio

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field

import emergency_lock
from deps import get_current_user
from owner_app import GUIDE_VERSION, PIPELINE, guide_zip, phone

router = APIRouter(prefix="/api", tags=["Owner app: phones and Emergency Lock"])


class Approve(BaseModel):
    user_id: str = Field(min_length=1, max_length=80)


class Codes(BaseModel):
    pin: str = Field(max_length=4)
    lock_code: str = Field(max_length=6)
    confirm_lock_code: str = Field(max_length=6)
    open_code: str = Field(max_length=10)
    confirm_open_code: str = Field(max_length=10)
    current_open_code: str | None = Field(default=None, max_length=10)


class ChecksOnly(BaseModel):
    checks_only: bool


class LinkCode(BaseModel):
    code: str = Field(max_length=8)
    device_name: str | None = Field(None, max_length=40)   # 5.0: the phone's own name, shown in Global History next to "App se"


class OpenPhone(BaseModel):
    device_key: str = Field(max_length=200)
    pin: str = Field(max_length=4)


class DeviceKey(BaseModel):
    device_key: str = Field(max_length=200)


def stamp():
    return {"pipeline": PIPELINE, "guide_version": GUIDE_VERSION}


# ── website, Owner only ──

@router.get("/owner-app-links")
async def linked_phones(user: dict = Depends(get_current_user)):
    return {**stamp(), **await phone.overview(user)}   # R-BUG-583: Settings -> Android app shows the guide version


@router.post("/owner-app-links")
async def approve_phone(body: Approve, user: dict = Depends(get_current_user)):
    return await phone.approve(user, body.user_id)


@router.get("/owner-app-links/guide")
async def app_guide(user: dict = Depends(get_current_user)):
    """The App Agent guide as one .zip (START-HERE.md on top), for the Owner to hand over."""
    phone.owner_only(user)
    return Response(await asyncio.to_thread(guide_zip.guide_zip), media_type="application/zip",
                    headers={"Content-Disposition": f'attachment; filename="{guide_zip.FOLDER}.zip"'})


@router.post("/owner-app-links/jaanch")
async def jaanch_mode(body: ChecksOnly, user: dict = Depends(get_current_user)):
    return await phone.set_checks_only(user, body.checks_only)


@router.post("/owner-app-links/unlink-all")
async def unlink_all_phones(user: dict = Depends(get_current_user)):
    return await phone.unlink_all(user)


@router.post("/owner-app-links/{link_id}/unlink")
async def unlink_phone(link_id: str, user: dict = Depends(get_current_user)):
    return await phone.unlink(user, link_id)


@router.get("/security/emergency")
async def emergency_view(user: dict = Depends(get_current_user)):
    return await emergency_lock.view(user)


@router.post("/security/emergency/codes")
async def emergency_codes(body: Codes, user: dict = Depends(get_current_user)):
    return await emergency_lock.set_codes(user, body.model_dump())


@router.get("/auth/alive")
async def website_alive(request: Request):
    return await emergency_lock.alive(request)


# ── the app ──

@router.post("/owner-app/v1/phone/link")
async def app_link(body: LinkCode, request: Request):
    return {**stamp(), **await phone.link(body.code.strip(), request, body.device_name)}


@router.post("/owner-app/v1/phone/open")
async def app_open(body: OpenPhone, request: Request):
    return {**stamp(), **await phone.open_phone(body.device_key, body.pin, request)}


@router.post("/owner-app/v1/phone/unlink")
async def app_unlink(body: DeviceKey, request: Request):
    return {**stamp(), **await phone.unlink_self(body.device_key, request)}


@router.get("/owner-app/v1/alive")
async def app_alive(request: Request):
    return {**stamp(), **await emergency_lock.alive(request)}
