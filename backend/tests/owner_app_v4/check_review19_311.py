"""R-BUG-311 in-process: a person with Other Income view but without Checking opens the register row read-only (route dependency swapped
for that person; the website's own page answers through the inner call). ST7301, read only."""
import asyncio
import sys

sys.path.insert(0, "/app/backend")
import httpx  # noqa: E402

import probe  # noqa: E402
from server import app  # noqa: E402
from deps import get_current_user  # noqa: E402

db = probe.db
cid = db.companies.find_one({"code": "ST7301"})["id"]
oi = db.other_income.find_one({"company_id": cid, "site_id": {"$nin": [None, ""]}, "checked_status": {"$ne": "rejected"}}, {"_id": 0, "id": 1})


async def main():
    owner = probe.headers("ST7301")
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://x") as c:
        me = db.users.find_one({"company_id": cid, "is_owner": True}, {"_id": 0, "pin_hash": 0})
        person = {**me, "is_owner": False, "is_super_admin": False, "permission_keys": ["operations.other_income.view"]}
        app.dependency_overrides[get_current_user] = lambda: person
        r = await c.get(f"/api/owner-app/v1/entries/other_income/{oi['id']}", headers=owner)
        app.dependency_overrides.clear()
    j = r.json()
    labels = [f["label"] for f in j.get("facts") or []]
    ok = r.status_code == 200 and j.get("read_only") is True and j.get("can_decide") is False and "Entry no" in labels and "Kul income" in labels
    print("PASS" if ok else "FAIL", r.status_code, labels, str(j)[:200] if not ok else "")
    return ok


sys.exit(0 if asyncio.run(main()) else 1)
