"""Phase 2 A4 + A7 (ST7301 TEST row, in-process; the night job itself is never started): the night photo run's step tries refused files again,
skips a company under Emergency Lock, and finds them through their own small index."""
import asyncio
import os
import sys
import uuid

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
from dotenv import load_dotenv  # noqa: E402

load_dotenv("/app/backend/.env")
BAD = []


def ok(cond, label):
    print("PASS" if cond else "FAIL", label)
    cond or BAD.append(label)


async def main():
    from fastapi import HTTPException

    import emergency_lock
    import routers.documents as docs
    from deps import raw_db
    from documents.drivers import choose, driver
    cid = (await raw_db.companies.find_one({"code": "ST7301"}, {"_id": 0, "id": 1}))["id"]
    name = await choose()
    store, fid = driver(name), str(uuid.uuid4())
    path = await store.put(f"test-p2a4/{fid}.png", b"TEST p2 a4 refused", "image/png")
    await raw_db.uploaded_files.insert_one({"id": fid, "company_id": cid, "driver": name, "storage_path": path, "thumb_path": None, "is_deleted": False,
                                            "file_name": "test-p2a4-refused.png", "module": "challans", "entity_id": "test-p2a4"})
    real = docs.driver

    class Down:
        async def erase(self, _):
            raise HTTPException(503, "TEST store down")
    docs.driver = lambda _name: Down()
    try:
        await docs.drop_refused({"company_id": cid}, fid)
    finally:
        docs.driver = real
    ok((await raw_db.uploaded_files.find_one({"id": fid}))["erase_pending"] == [path], "store down: path written down")

    seen, real_company, real_locked = [], docs.erase_company_left, emergency_lock.locked_ids

    async def record(store_, company_id, most):
        seen.append(company_id)
    docs.erase_company_left = record
    try:
        await docs.erase_refused_night()
        ok(cid in seen, "the night step picks every company with refused files left (ST7301 here)")
        seen.clear()

        async def locked():
            return {cid}
        emergency_lock.locked_ids = locked
        await docs.erase_refused_night()
        ok(cid not in seen, "a company under Emergency Lock waits")
    finally:
        docs.erase_company_left, emergency_lock.locked_ids = real_company, real_locked
    await docs.erase_company_left(raw_db, cid, 500)   # the night step's own work, for ST7301 only
    row = await raw_db.uploaded_files.find_one({"id": fid}, {"_id": 0, "erase_pending": 1})
    ok("erase_pending" not in row and await store.gone(path) is True, "the night step's try: erased, nothing pending")
    plan = await raw_db.command("explain", {"find": "uploaded_files", "filter": {"company_id": cid, **docs.PENDING}}, verbosity="queryPlanner")
    ok("docs_erase_pending" in str(plan["queryPlanner"]["winningPlan"]), "found through its own index (docs_erase_pending)")
    print("BAD", len(BAD), BAD)

asyncio.run(main())
sys.exit(1 if BAD else 0)
