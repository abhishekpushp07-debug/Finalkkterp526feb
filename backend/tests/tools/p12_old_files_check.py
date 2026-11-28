"""Pocket 12, a check that is separate from the app's own: old files of the built-in storage, before and after the move.

python tests/tools/p12_old_files_check.py before   -> reads every old file from the built-in storage and writes down its size and fingerprint
python tests/tools/p12_old_files_check.py after    -> reads the same files from where the register now points and compares
Reads only. Run from /app/backend."""
import asyncio
import hashlib
import json
import sys

import httpx
from dotenv import load_dotenv

sys.path.insert(0, "/app/backend")
load_dotenv("/app/backend/.env")

from deps import raw_db  # noqa: E402
from documents import shelf  # noqa: E402
from documents.drivers import DRIVERS  # noqa: E402

NOTE = "/app/test_reports/pocket12/old_files_before.json"


def mark(data):
    return hashlib.sha256(data).hexdigest()


async def before():
    codes = {c["id"]: c.get("code") for c in await raw_db.companies.find({}, {"_id": 0, "id": 1, "code": 1}).to_list(None)}
    files = []
    async for row in raw_db.uploaded_files.find(shelf.OLD):
        data = await DRIVERS["emergent"].get(row["storage_path"])
        small = await DRIVERS["emergent"].get(row["thumb_path"]) if row.get("thumb_path") else None
        files.append({"company": codes.get(row["company_id"]), "company_id": row["company_id"], "id": row["id"], "name": row.get("original_name"),
                      "module": row.get("module"), "entity_id": row.get("entity_id"), "removed": bool(row.get("is_deleted")),
                      "path": row["storage_path"], "thumb_path": row.get("thumb_path"), "size": row.get("size"), "row_sha": row.get("sha256"),
                      "read_bytes": len(data), "read_sha": mark(data), "thumb_sha": mark(small) if small else None})
        print(files[-1]["company"], files[-1]["name"], files[-1]["read_bytes"], "removed" if files[-1]["removed"] else "in use",
              "fingerprint ok" if files[-1]["read_sha"] == files[-1]["row_sha"] else "FINGERPRINT DIFFERS")
    registers = {codes.get(cid): await shelf.register(cid) for cid in codes}
    json.dump({"files": files, "registers": registers}, open(NOTE, "w"), indent=1)
    print(f"{len(files)} old files · {sum(f['read_bytes'] for f in files)} bytes · written to {NOTE}")


async def opened_in_app(item):
    """An in-use photo must still open through the app's own address, as its company's owner."""
    import server
    from auth import create_access_token
    owner = await raw_db.users.find_one({"company_id": item["company_id"], "is_owner": True}, {"_id": 0})
    token = create_access_token({"user_id": owner["id"], "company_id": item["company_id"], "pv": owner.get("pin_version", 0)})
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=120) as client:
        got = await client.get(f"/api/documents/files/{item['id']}/original", params={"module": item["module"], "entity_id": item["entity_id"]},
                               headers={"Authorization": f"Bearer {token}"})
    return got.status_code == 200 and mark(got.content) == item["read_sha"]


async def after():
    note, fails = json.load(open(NOTE)), []

    def check(ok, text):
        print("PASS" if ok else "FAIL", text)
        if not ok:
            fails.append(text)
    total = 0
    for item in note["files"]:
        row = await raw_db.uploaded_files.find_one({"id": item["id"], "company_id": item["company_id"]})
        label = f"{item['company']} {item['name']} ({item['id'][:8]})"
        check(row["driver"] in ("supabase", "supabase_drive"), f"{label}: register points at Supabase ({row['driver']})")
        data = await DRIVERS[row["driver"]].get(row["storage_path"])
        total += len(data)
        check(len(data) == item["read_bytes"] and mark(data) == item["read_sha"], f"{label}: same {len(data)} bytes and fingerprint from Supabase")
        if item["thumb_sha"]:
            check(mark(await DRIVERS[row["driver"]].get(row["thumb_path"])) == item["thumb_sha"], f"{label}: preview is the same")
        check(mark(await DRIVERS["emergent"].get(item["path"])) == item["read_sha"], f"{label}: the old copy in the built-in storage was not touched")
        check(bool(row.get("is_deleted")) == item["removed"] and row.get("size") == item["size"], f"{label}: removed / size as before")
        if not item["removed"] and item["module"] != "drive":
            check(await opened_in_app(item), f"{label}: opens in the app with the same bytes")
    check(total == sum(f["read_bytes"] for f in note["files"]), f"{len(note['files'])} files · {total} bytes before = after")
    codes = {c.get("code"): c["id"] for c in await raw_db.companies.find({}, {"_id": 0, "id": 1, "code": 1}).to_list(None)}
    for code, was in note["registers"].items():
        now = await shelf.register(codes[code])
        check((now["files"], now["bytes"]) == (was["files"], was["bytes"]), f"{code}: register {now['files']} files · {now['bytes']} bytes, as before")
        if was["builtin_files"]:
            check(now["builtin_files"] == 0, f"{code}: built-in storage holds 0 files of the register (was {was['builtin_files']})")
    json.dump({"fails": fails, "files": len(note["files"]), "bytes": total}, open(NOTE.replace("before", "after"), "w"), indent=1)
    print("DONE fails:", fails)


if __name__ == "__main__":
    asyncio.run(before() if sys.argv[1:] == ["before"] else after())
