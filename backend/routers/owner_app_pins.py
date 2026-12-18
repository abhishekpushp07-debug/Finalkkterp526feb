"""5.6: the person's own report pins on the phone's Home (owner_app/pins.py). Same sign-in as the report door; a person sees and changes
only the own pins, and can pin only what the own rights open."""
from typing import Annotated

from fastapi import APIRouter, Body, Depends

from owner_app import pins
from routers.owner_app import person, stamp

router = APIRouter(prefix="/api/owner-app/v1/pins", tags=["Owner app"])
Person = Annotated[dict, Depends(person)]


@router.get("")
async def pins_get(user: Person) -> dict:
    """The person's pins this person may open today, as catalog rows (also in GET /catalog as `pinned`)."""
    return {**stamp(), **await pins.pinned(user)}


@router.put("")
async def pins_put(body: Annotated[dict, Body()], user: Person) -> dict:
    """The new pin list in Home order: {"pins": [report ids]}; at most 8."""
    return {**stamp(), **await pins.save(user, body.get("pins"))}
