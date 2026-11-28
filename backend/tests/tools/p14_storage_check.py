"""Pocket 14, a check separate from the app's own: does the storage hold what the file register says? Reads only.

For every file the register points at Supabase (working or archive) the storage itself is asked about the original and
the small preview. Usage (from /app/backend): python tests/tools/p14_storage_check.py"""
import asyncio
import sys
from collections import Counter

from dotenv import load_dotenv

sys.path.insert(0, "/app/backend")
load_dotenv("/app/backend/.env")

from deps import raw_db  # noqa: E402
from documents.drivers import DRIVERS  # noqa: E402

WORK, SHELF = DRIVERS["supabase"], DRIVERS["supabase_archive"]


async def one(row, codes, gate):
    async with gate:
        path, thumb = row["storage_path"], row.get("thumb_path")
        in_work, in_shelf = not await WORK.gone(path), not await SHELF.gone(path)
        small = (not await WORK.gone(thumb)) if thumb else None
        kept = await raw_db.photo_archive_register.find_one({"company_id": row["company_id"], "file_id": row.get("id")}, {"_id": 0, "working": 1})
        cert = await raw_db.photo_purge_register.count_documents({"company_id": row["company_id"], "file_id": row.get("id")})
    wrong = []
    if row.get("purged_at"):
        if in_work or in_shelf:
            wrong.append("marked deleted for ever, but the original is still in storage")
        if small:
            wrong.append("marked deleted for ever, but the small preview is still in storage")
        if not cert:
            wrong.append("marked deleted for ever, but has no line in the delete register")
    elif row["driver"] == "supabase_archive":
        if not in_shelf:
            wrong.append("points at the archive, but the archive does not hold it")
        if not kept:
            wrong.append("points at the archive, but has no line in the archive register")
        if in_work and (kept or {}).get("working") != "left":
            wrong.append("a working copy is still there and the archive register does not know it")
        if thumb and not small:
            wrong.append("small preview missing")
    else:
        if not in_work:
            wrong.append("working storage does not hold it" + (" (photo was removed by a user)" if row.get("is_deleted") else ""))
        if in_shelf and not row.get("archive_try"):
            wrong.append("a copy sits in the archive without a mark on the file")
        if thumb and not small and in_work:
            wrong.append("small preview missing")
    return codes.get(row["company_id"]), row.get("original_name") or row.get("filename"), row.get("id"), wrong


async def main():
    codes = {c["id"]: c.get("code") for c in await raw_db.companies.find({}, {"_id": 0, "id": 1, "code": 1}).to_list(None)}
    rows = await raw_db.uploaded_files.find({"driver": {"$in": ["supabase", "supabase_archive"]}, "storage_path": {"$type": "string"}}).to_list(None)
    gate = asyncio.Semaphore(8)
    results = await asyncio.gather(*(one(row, codes, gate) for row in rows))
    bad = [r for r in results if r[3]]
    tally = Counter((code, text) for code, _, _, wrong in bad for text in wrong)
    print(f"{len(rows)} files asked · {len(rows) - len(bad)} as the register says · {len(bad)} differ")
    for (code, text), count in sorted(tally.items(), key=lambda kv: (str(kv[0][0]), kv[0][1])):
        print(f"  {code}: {count} x {text}")
    for code, name, fid, wrong in sorted(bad, key=lambda r: (str(r[0]), str(r[1]))):
        print(f"    {code} | {name} | {str(fid)[:8]} | {'; '.join(wrong)}")
    print("not TEST:", [(c, n) for c, n, _, _ in bad if not str(n).upper().startswith("TEST")])


asyncio.run(main())
