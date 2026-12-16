"""Owner 2026-12-17 (Play Store): Sign out everywhere, and closing an account, the same on the website and in the app (account_close.py).
Website: /api/auth/sign-out-all and /api/account/close... ; app ("धर्म"): /api/owner-app/v1/sign-out and /api/owner-app/v1/account/close... ."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

import account_close
from deps import get_current_user
from routers.owner_app import person, stamp

router = APIRouter(prefix="/api", tags=["Account"])
APP = "/owner-app/v1"


class CloseAsk(BaseModel):
    pin: str = Field(max_length=4)
    reason: str = Field("", max_length=300)
    company_code: str = Field("", max_length=12)   # the Owner's ask only: the company's own code, typed to confirm (R-BUG-546)


class OwnerPin(BaseModel):
    pin: str = Field(max_length=4)


@router.post("/auth/sign-out-all")
async def sign_out_everywhere(user: dict = Depends(get_current_user)) -> dict:
    return await account_close.sign_out_all(user)


@router.get("/account/close")
async def close_state(user: dict = Depends(person)) -> dict:
    return await account_close.mine(user)


@router.post("/account/close")
async def close_ask(body: CloseAsk, user: dict = Depends(person)) -> dict:
    return await account_close.ask(user, body.pin, body.reason, "website", body.company_code)


@router.post("/account/close/cancel")
async def close_cancel(user: dict = Depends(person)) -> dict:
    return await account_close.cancel(user)


@router.get("/account/close/requests")
async def close_requests(user: dict = Depends(person)) -> dict:
    return await account_close.waiting(user)


@router.post("/account/close/requests/{ask_id}/{verdict}")
async def close_decide(ask_id: str, verdict: str, body: OwnerPin, user: dict = Depends(person)) -> dict:
    return await account_close.decide(user, ask_id, account_close.verdict(verdict), body.pin)


@router.post(f"{APP}/sign-out")
async def app_sign_out(user: dict = Depends(person)) -> dict:
    return {**stamp(), **await account_close.sign_out_all(user)}


@router.get(f"{APP}/account/close")
async def app_close_state(user: dict = Depends(person)) -> dict:
    return {**stamp(), **await account_close.mine(user)}


@router.post(f"{APP}/account/close")
async def app_close_ask(body: CloseAsk, user: dict = Depends(person)) -> dict:
    return {**stamp(), **await account_close.ask(user, body.pin, body.reason, "app", body.company_code)}


@router.post(f"{APP}/account/close/cancel")
async def app_close_cancel(user: dict = Depends(person)) -> dict:
    return {**stamp(), **await account_close.cancel(user)}


@router.get(f"{APP}/account/close/requests")
async def app_close_requests(user: dict = Depends(person)) -> dict:
    return {**stamp(), **await account_close.waiting(user)}


@router.post(f"{APP}/account/close/requests/{{ask_id}}/{{verdict}}")
async def app_close_decide(ask_id: str, verdict: str, body: OwnerPin, user: dict = Depends(person)) -> dict:
    return {**stamp(), **await account_close.decide(user, ask_id, account_close.verdict(verdict), body.pin)}
