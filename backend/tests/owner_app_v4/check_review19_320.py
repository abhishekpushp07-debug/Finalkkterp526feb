"""Review 19 R-BUG-320: a refused photo whose erase failed is written down and erased at the next try (ST7301 TEST row, in-process)."""
import asyncio
import os
import sys
import uuid

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
from dotenv import load_dotenv  # noqa: E402

load_dotenv("/app/backend/.env")


async def main():
    from fastapi import HTTPException

    import routers.documents as docs
    from deps import db
    from documents.drivers import choose, driver
    company = await db.companies.find_one({"code": "ST7301"}, {"_id": 0, "id": 1})
    name = await choose()
    if not name:
        print("SKIP storage not ready")
        return 0
    store, fid = driver(name), str(uuid.uuid4())
    path = await store.put(f"test-r320/{fid}.png", b"TEST r320 refused", "image/png")
    await db.uploaded_files.insert_one({"id": fid, "company_id": company["id"], "driver": name, "storage_path": path, "thumb_path": None,
                                        "is_deleted": False, "file_name": "test-r320-refused.png", "module": "challans", "entity_id": "test-r320"})
    real = docs.driver

    class Down:
        async def erase(self, _):
            raise HTTPException(503, "TEST store down")
    docs.driver = lambda _name: Down()
    try:
        await docs.drop_refused({"company_id": company["id"]}, fid)
    finally:
        docs.driver = real
    row = await db.uploaded_files.find_one({"id": fid}, {"_id": 0, "is_deleted": 1, "erase_pending": 1})
    first = row["is_deleted"] and row.get("erase_pending") == [path] and await store.gone(path) is False
    print("PASS" if first else "FAIL", "store down: hidden, path written down, file still there", row)
    await docs.erase_left({"company_id": company["id"]})
    row = await db.uploaded_files.find_one({"id": fid}, {"_id": 0, "erase_pending": 1})
    second = "erase_pending" not in row and await store.gone(path) is True
    print("PASS" if second else "FAIL", "next try: erased, nothing pending", row)
    return 0 if first and second else 1

sys.exit(asyncio.run(main()))
