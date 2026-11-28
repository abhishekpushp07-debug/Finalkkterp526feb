"""Photo storage hisaab: how much room the company's photos, PDFs and Drive files take, month by month."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException

from deps import get_current_user, raw_db
from documents.service import storage_status
from employee_activity import ENTRY_LABELS

router = APIRouter(prefix="/api/storage", tags=["Storage usage"])
LABELS = {**ENTRY_LABELS, "drive": "Company Drive", "other": "Purani / bina entry ki files"}
DRIVERS = {"supabase": "Supabase", "supabase_drive": "Supabase (Drive)", "emergent": "Emergent storage", "supabase_archive": "Supabase (Archive)"}
KINDS = {"photo": "Photos", "pdf": "PDF", "excel": "Excel", "word": "Word", "other": "Other"}
SUMS = {"files": {"$sum": {"$cond": ["$gone", 0, 1]}}, "bytes": {"$sum": {"$cond": ["$gone", 0, "$size"]}},
        "removed_files": {"$sum": {"$cond": ["$gone", 1, 0]}}, "removed_bytes": {"$sum": {"$cond": ["$gone", "$size", 0]}}}
MONTH = {"$dateToString": {"format": "%Y-%m", "timezone": "+05:30", "onNull": "", "date": {"$dateFromString": {"dateString": "$uploaded_at", "onError": None, "onNull": None}}}}


def group(field):
    return [{"$group": {"_id": f"${field}", **SUMS}}]


def shelf_rows(found, name):
    """Working + Archive = everything in storage (removed files too), in total and site by site."""
    total, sites = {shelf: {"files": 0, "bytes": 0} for shelf in ("working", "archive")}, {}
    for r in found:
        shelf, key = r["_id"]["shelf"], r["_id"].get("site") or ""
        site = sites.setdefault(key, {"key": key, "name": name(key), "working_files": 0, "working_bytes": 0, "archive_files": 0, "archive_bytes": 0})
        for unit in ("files", "bytes"):
            total[shelf][unit] += r[unit]
            site[f"{shelf}_{unit}"] += r[unit]
    return {**total, "by_site": sorted(sites.values(), key=lambda s: -(s["working_bytes"] + s["archive_bytes"]))[:40]}


def rows(found, name=lambda key: key):
    out = [{"key": r["_id"] or "", "name": name(r["_id"]), **{k: r[k] for k in SUMS}} for r in found]
    return sorted(out, key=lambda r: -(r["bytes"] + r["removed_bytes"]))


@router.get("/usage")
async def storage_usage(user: dict = Depends(get_current_user)):
    if not (user.get("is_owner") or user.get("is_admin") or user.get("is_super_admin")):
        raise HTTPException(403, "Storage ka hisaab sirf owner aur admin dekh sakte hain")
    cid = user["company_id"]
    shape = {"size": {"$ifNull": ["$size", 0]}, "month": MONTH, "module": {"$ifNull": ["$module", "other"]}, "site": "$tags.site_id",
             "driver": {"$ifNull": ["$driver", "emergent"]}, "kind": {"$ifNull": ["$kind", "other"]}, "gone": {"$eq": ["$is_deleted", True]},
             "shelf": {"$cond": [{"$eq": ["$driver", "supabase_archive"]}, "archive", "working"]}}
    (found,) = await raw_db.uploaded_files.aggregate([{"$match": {"company_id": cid, "purged_at": {"$exists": False}}}, {"$project": shape}, {"$facet": {
        "month": group("month"), "module": group("module"), "site": group("site"), "driver": group("driver"), "kind": group("kind"),
        "shelf": [{"$group": {"_id": {"site": "$site", "shelf": "$shelf"}, "files": {"$sum": 1}, "bytes": {"$sum": "$size"}}}],
        "total": [{"$group": {"_id": None, **SUMS}}]}}], maxTimeMS=30000).to_list(1)
    sites = {s["id"]: s.get("name") for s in await raw_db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(5000)}
    total = (found["total"] or [{k: 0 for k in SUMS}])[0]
    site_name = lambda key: sites.get(key) or ("Company (koi site nahi)" if not key else "Site")
    from photo_archive import shelves
    months = sorted(rows(found["month"], lambda key: key or "Taarikh nahi"), key=lambda r: r["key"], reverse=True)
    return {"totals": {k: total[k] for k in SUMS} | {"stored_bytes": total["bytes"] + total["removed_bytes"]},
            "by_month": months, "by_module": rows(found["module"], lambda key: LABELS.get(key) or (key or "other").replace("_", " ").capitalize()),
            "by_site": rows(found["site"], site_name)[:40], "shelves": {**await shelves(cid), **shelf_rows(found["shelf"], site_name)},
            "by_driver": rows(found["driver"], lambda key: DRIVERS.get(key, key)), "by_kind": rows(found["kind"], lambda key: KINDS.get(key, key)),
            "storage": await storage_status(), "generated_at": datetime.now(timezone.utc).isoformat(),
            "notes": ["Hatayi gayi photos abhi storage me rakhi hain, taaki backup restore par wapas aa sakein.",
                      "Size asli file ka hai; chhoti preview photo (thumbnail) lagbhag 3-5% aur leti hai."]}
