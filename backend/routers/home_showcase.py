"""Home showcase API: GET /api/home/showcase. Read-only; each figure checks the right of the page it comes from."""
from fastapi import APIRouter, Depends

from deps import get_current_user
from home_showcase import figures

router = APIRouter(prefix="/api/home", tags=["Home showcase"])


@router.get("/showcase")
async def home_showcase(user: dict = Depends(get_current_user)):
    return await figures(user)
