"""Copies every photo kept in Emergent storage to Supabase, checks the fingerprint, then points the photo at Supabase.

python tools/photos_to_supabase.py          -> dry run (counts and bytes)
python tools/photos_to_supabase.py apply    -> copy + verify + switch, one file at a time
A file whose copy does not match is left exactly where it was. Safe to run again."""
import asyncio
import hashlib
import sys
from datetime import datetime, timezone

from dotenv import load_dotenv

sys.path.insert(0, "/app/backend")
load_dotenv("/app/backend/.env")

from deps import raw_db  # noqa: E402
from documents.drivers import DRIVERS, supabase_config  # noqa: E402

QUERY = {"is_deleted": {"$ne": True}, "storage_path": {"$exists": True}, "driver": {"$in": [None, "emergent"]}}


async def copy_one(row):
    source, target = DRIVERS["emergent"], DRIVERS["supabase"]
    data = await source.get(row["storage_path"])
    if row.get("sha256") and hashlib.sha256(data).hexdigest() != row["sha256"]:
        return "source fingerprint differs"
    path = await target.put(row["storage_path"], data, row.get("content_type") or "application/octet-stream")
    if hashlib.sha256(await target.get(path)).hexdigest() != hashlib.sha256(data).hexdigest():
        return "copy fingerprint differs"
    thumb = None
    if row.get("thumb_path"):
        small = await source.get(row["thumb_path"])
        thumb = await target.put(row["thumb_path"], small, "image/webp")
    await raw_db.uploaded_files.update_one({"_id": row["_id"], "driver": row.get("driver")}, {"$set": {
        "driver": "supabase", "storage_path": path, "thumb_path": thumb or row.get("thumb_path"),
        "moved_from": {"driver": row.get("driver") or "emergent", "path": row["storage_path"],
                       "at": datetime.now(timezone.utc).isoformat()}}})
    return None


async def main(apply):
    rows = await raw_db.uploaded_files.find(QUERY, {"_id": 1, "driver": 1, "storage_path": 1, "thumb_path": 1, "sha256": 1,
                                                    "content_type": 1, "size": 1}).to_list(None)
    print(f"photos in Emergent storage: {len(rows)} · {sum(r.get('size') or 0 for r in rows) / 1048576:.1f} MB")
    if not apply:
        return
    if not supabase_config():
        sys.exit("Supabase keys are not set: nothing moved")
    await DRIVERS["supabase"].health()
    moved, kept = 0, []
    for row in rows:
        try:
            problem = await copy_one(row)
        except Exception as error:  # one bad file must not stop the rest
            problem = str(getattr(error, "detail", error))
        if problem:
            kept.append((str(row["_id"]), problem))
        else:
            moved += 1
    print(f"moved: {moved} · left in place: {len(kept)}")
    for item in kept[:50]:
        print("  kept", *item)
    print("still in Emergent storage:", await raw_db.uploaded_files.count_documents(QUERY))


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1:] == ["apply"]))
