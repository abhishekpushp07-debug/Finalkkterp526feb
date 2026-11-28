"""Photo Storage screen, the owner's block: bring old files to Supabase, and the delete test on a throwaway file."""
from fastapi import APIRouter, Depends, HTTPException

from deps import get_current_user, raw_db
from documents import shelf
from documents.drivers import healthy, supabase_config, supabase_key_problem

router = APIRouter(prefix="/api/storage", tags=["Storage shelves"])


def owner_only(user):
    if not user.get("is_owner"):
        raise HTTPException(403, "Yeh kaam sirf company owner kar sakta hai")


@router.on_event("startup")
async def shelf_indexes():
    await raw_db.storage_jobs.create_index([("company_id", 1), ("kind", 1), ("started_at", -1)], name="storage_jobs_recent")
    await raw_db.storage_jobs.create_index([("company_id", 1), ("kind", 1)], unique=True, name="storage_jobs_one_running",
                                           partialFilterExpression={"status": "running"})
    from photo_archive import ensure_indexes
    await ensure_indexes()


async def supabase_ready():
    return bool(supabase_config()) and await healthy("supabase")


@router.get("/foundation")
async def foundation(user: dict = Depends(get_current_user)):
    owner_only(user)
    cid = user["company_id"]
    return {"supabase": {"connected": bool(supabase_config()), "answers": await supabase_ready(), "problem": supabase_key_problem()},
            "register": await shelf.register(cid),
            "move": await shelf.latest(cid, "move"), "delete_test": await shelf.latest(cid, "delete_test")}


@router.post("/jobs/{kind}")
async def start_job(kind: str, user: dict = Depends(get_current_user)):
    owner_only(user)
    if kind not in shelf.KINDS:
        raise HTTPException(404, "Unknown job")
    cid = user["company_id"]
    if kind == "move":
        if not await supabase_ready():
            raise HTTPException(409, "Supabase juda nahi hai ya jawab nahi de raha. Purani files jahan hain wahin rahengi.")
        if not (await shelf.register(cid))["builtin_files"]:
            raise HTTPException(409, "Built-in storage me koi purani file nahi hai.")
    return {"job": await shelf.start(cid, kind, user)}
