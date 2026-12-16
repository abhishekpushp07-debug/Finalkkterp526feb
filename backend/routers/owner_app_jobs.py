"""5.4: the owner app's background jobs (owner_app/jobs.py): Check everything and Excel / PDF, started here and asked after until done.
Same sign-in and rights as the report door; a job is seen only by the person who started it."""
from fastapi import APIRouter, Depends, Request
from fastapi.responses import Response

from owner_app import jobs
from owner_app.inner import Reader
from routers.owner_app import person, stamp

router = APIRouter(prefix="/api/owner-app/v1/jobs", tags=["Owner app"])


@router.post("/check")
async def job_check(request: Request, user: dict = Depends(person)) -> dict:
    """Check everything in the background (all 75 phone reports and their forms this person may open)."""
    return {**stamp(), "job": await jobs.status(user, await jobs.start_check(Reader(request, memo=True), user))}


@router.post("/files/{report_id}/{fmt}")
async def job_file(report_id: str, fmt: str, request: Request, user: dict = Depends(person)) -> dict:
    """One report's Excel / PDF in the background, with the filters on screen as query (exactly as GET /reports/{id}/files/{fmt})."""
    return {**stamp(), "job": await jobs.status(user, await jobs.start_file(Reader(request), user, report_id, fmt, dict(request.query_params)))}


@router.get("/latest/{kind}")
async def job_latest(kind: str, user: dict = Depends(person)) -> dict:
    """The person's last background job of this kind (check / excel / pdf): the app finds it again after it was closed."""
    return {**stamp(), "job": await jobs.latest(user, kind)}


@router.get("/{job_id}")
async def job_status(job_id: str, user: dict = Depends(person)) -> dict:
    return {**stamp(), "job": await jobs.status(user, job_id)}


@router.get("/{job_id}/file")
async def job_file_bytes(job_id: str, user: dict = Depends(person)) -> Response:
    content, media, name = await jobs.file(user, job_id)
    return Response(content, media_type=media, headers={"Content-Disposition": name, "Cache-Control": "private, no-store"})
