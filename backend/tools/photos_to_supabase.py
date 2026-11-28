"""Old files of the built-in storage, per company. The owner's button on the Photo Storage screen does the same work.

python tools/photos_to_supabase.py               -> dry run: counts and bytes per company, nothing changes
python tools/photos_to_supabase.py apply CODE    -> copy + fingerprint check + switch for that company code
A file whose copy does not match is left exactly where it was. Safe to run again."""
import asyncio
import sys

from dotenv import load_dotenv

sys.path.insert(0, "/app/backend")
load_dotenv("/app/backend/.env")

from deps import raw_db  # noqa: E402
from documents import shelf  # noqa: E402
from documents.drivers import DRIVERS, supabase_config  # noqa: E402


async def main(args):
    companies = await raw_db.companies.find({}, {"_id": 0, "id": 1, "code": 1}).to_list(None)
    for company in companies:
        numbers = await shelf.register(company["id"])
        print(f"{company.get('code')}: register {numbers['files']} files · built-in {numbers['builtin_files']} files · {numbers['builtin_bytes'] / 1048576:.2f} MB")
    if args[:1] != ["apply"] or len(args) != 2:
        return
    if not supabase_config():
        sys.exit("Supabase keys are not set: nothing moved")
    await DRIVERS["supabase"].health()
    company = next((c for c in companies if c.get("code") == args[1]), None)
    if not company:
        sys.exit("Unknown company code")
    job = await shelf.start(company["id"], "move", {"id": "tool", "name": "photos_to_supabase tool"})
    await asyncio.gather(*shelf._tasks)
    done = await raw_db.storage_jobs.find_one({"id": job["id"]}, {"_id": 0})
    print({key: done.get(key) for key in ("status", "before", "moved", "left", "equal", "kept", "error")})


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1:]))
