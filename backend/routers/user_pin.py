"""Sign-in PIN: make the first PIN at sign-in; the owner resets an employee's PIN with the owner's own PIN."""
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

import user_pin
from deps import raw_db, get_current_user, create_audit_log

router = APIRouter(prefix="/api/auth", tags=["Sign-in PIN"])


class CreatePin(BaseModel):
    company_code: str
    phone: str
    pin: str
    confirm_pin: str


class ResetPin(BaseModel):
    user_id: str
    owner_pin: str


def owner(user: dict = Depends(get_current_user)):
    if not user.get("is_owner"):
        raise HTTPException(403, "Only the Owner can reset a PIN")
    return user


@router.post("/pin/create")
async def create_pin(body: CreatePin, req: Request):
    """A person who has no PIN yet (old account, or PIN reset) makes one and is signed in."""
    from routers.auth import _check_rate_limit, login_person, session_reply
    await _check_rate_limit(req)
    company, person = await login_person(body.company_code, body.phone)
    version = await user_pin.create(person, body.pin, body.confirm_pin)
    return await session_reply(company, {**person, "pin_version": version})


@router.get("/pins")
async def pin_overview(user: dict = Depends(owner)):
    return {"people": await user_pin.overview(user)}


@router.post("/pin/reset")
async def reset_pin(body: ResetPin, user: dict = Depends(owner)):
    cid = user["company_id"]
    target = await raw_db.users.find_one({"company_id": cid, "id": body.user_id}, {"_id": 0, "id": 1, "name": 1, "company_id": 1, "is_owner": 1})
    if not target:
        raise HTTPException(404, "This person is not in your company")
    if target.get("is_owner"):
        raise HTTPException(409, "An Owner's PIN can only be reset from the SitePe CEO panel")
    await user_pin.check(user, body.owner_pin, wrong=403)
    await user_pin.reset(target, user["id"], "owner")
    await create_audit_log(cid, "user_pin", target["id"], "reset", user["id"], user.get("name", ""),
                           after_data={"person": target.get("name", ""), "event": "Sign-in PIN reset by the Owner"})
    return {"message": f"{target.get('name', 'This person')}'s PIN is reset. They will create a new PIN at the next sign-in."}
