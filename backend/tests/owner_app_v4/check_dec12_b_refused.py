"""Plan 12 Dec B (R-BUG-320): a file that lost the last free place is erased from storage, not only hidden (ST7301 TEST row, in-process)."""
import asyncio
import sys
import uuid

sys.path.insert(0, "/app/backend")
import os  # noqa: E402

os.chdir("/app/backend")
from dotenv import load_dotenv  # noqa: E402

load_dotenv("/app/backend/.env")


async def main():
    from deps import db
    from documents.drivers import choose, driver
    from routers.documents import drop_refused
    company = await db.companies.find_one({"code": "ST7301"}, {"_id": 0, "id": 1})
    name = await choose()
    if not name:
        print("SKIP storage not ready")
        return 0
    store, fid = driver(name), str(uuid.uuid4())
    path = await store.put(f"test-dec12b/{fid}.png", b"TEST dec12b refused", "image/png")
    await db.uploaded_files.insert_one({"id": fid, "company_id": company["id"], "driver": name, "storage_path": path, "thumb_path": None,
                                        "is_deleted": False, "file_name": "test-dec12b-refused.png", "module": "challans", "entity_id": "test-dec12b"})
    before = await store.gone(path)
    await drop_refused({"company_id": company["id"]}, fid)
    row = await db.uploaded_files.find_one({"id": fid}, {"_id": 0, "is_deleted": 1, "erased_refused": 1})
    after = await store.gone(path)
    ok = before is False and after is True and row["is_deleted"] and row["erased_refused"]
    print("PASS" if ok else "FAIL", "refused file erased", name, before, after, row)
    return 0 if ok else 1

sys.exit(asyncio.run(main()))
