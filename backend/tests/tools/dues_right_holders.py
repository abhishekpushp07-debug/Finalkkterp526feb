import asyncio, os, sys
sys.path.insert(0, '/app/backend'); os.chdir('/app/backend')
import server
from deps import raw_db
async def main():
    names = await raw_db.list_collection_names()
    for coll in [n for n in names if 'role' in n or 'grant' in n or 'permission' in n]:
        n = await raw_db[coll].count_documents({"$or": [{"permission_keys": {"$regex": "dues_advance_book"}}, {"permissions": {"$regex": "dues_advance_book"}}, {"key": {"$regex": "dues_advance_book"}}, {"permission": {"$regex": "dues_advance_book"}}]})
        print(coll, "docs carrying the new right:", n)
    n = await raw_db.users.count_documents({"$or": [{"direct_permission_keys": {"$regex": "dues_advance_book"}}, {"permission_keys": {"$regex": "dues_advance_book"}}]})
    print("users carrying it directly:", n)
asyncio.run(main())
