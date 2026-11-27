"""Morning Control Email settings (owner / super admin) and the two links inside its mails (confirm, stop; no sign-in)."""
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, EmailStr, Field

import morning_mail
from routers.owner_alerts import boss, same_origin

router = APIRouter(prefix="/api/morning-mail", tags=["Morning email"])


class Address(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: EmailStr


class LinkToken(BaseModel):
    model_config = ConfigDict(extra="forbid")
    token: str = Field(min_length=20, max_length=200)


@router.on_event("startup")
async def morning_indexes():
    await morning_mail.ensure_indexes()


@router.get("")
async def settings(user: dict = Depends(boss)):
    return await morning_mail.state(user["company_id"])


@router.post("/recipients")
async def add_recipient(body: Address, request: Request, user: dict = Depends(boss)):
    return await morning_mail.add(user, body.email, same_origin(request))


@router.post("/recipients/remove")
async def remove_recipient(body: Address, user: dict = Depends(boss)):
    return await morning_mail.remove(user, body.email)


@router.post("/test")
async def test_mail(user: dict = Depends(boss)):
    return await morning_mail.send_test(user)


@router.post("/confirm")
async def confirm(body: LinkToken):
    return await morning_mail.confirm(body.token)


@router.post("/stop")
async def stop(body: LinkToken):
    return await morning_mail.stop(body.token)
