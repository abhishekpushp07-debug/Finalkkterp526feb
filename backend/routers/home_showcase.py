"""Home showcase API: GET /api/home/showcase. Read-only; each figure checks the right of the page it comes from."""
from fastapi import APIRouter, Depends

from deps import get_current_user, raw_db
from home_showcase import figures

router = APIRouter(prefix="/api/home", tags=["Home showcase"])


@router.get("/showcase")
async def home_showcase(user: dict = Depends(get_current_user)):
    return await figures(user)


@router.get("/revision")
async def home_revision(user: dict = Depends(get_current_user)):
    """Pocket 5: the company's save counter only (no figures); an open Dashboard asks every few seconds and reloads when it moves."""
    row = await raw_db.business_read_versions.find_one({"_id": user["company_id"]}, {"_id": 0, "revision": 1})
    return {"revision": (row or {}).get("revision", 0)}
