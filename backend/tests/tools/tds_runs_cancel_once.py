"""One-time (2026-11-28): cancel (reverse, never delete) the leftover TEST payments of the Payment-TDS test runs on ST7301's
'TEST P15 TDS Supplier', keeping the newest Payment + TDS and Only TDS as examples to look at."""
import datetime, os, sys
import httpx
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.chdir(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import server  # noqa: E402
from auth import create_access_token  # noqa: E402
from deps import raw_db  # noqa: E402
from tests.inprocess_loop import LOOP  # noqa: E402

TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).date().isoformat()


async def heads():
    cid = (await raw_db.companies.find_one({"code": "ST7301"}, {"_id": 0, "id": 1}))["id"]
    owner = await raw_db.users.find_one({"company_id": cid, "phone": "9111107301"}, {"_id": 0})
    party = (await raw_db.parties.find_one({"company_id": cid, "name": "TEST P15 TDS Supplier"}, {"_id": 0, "id": 1}))["id"]
    left = await raw_db.payments.find({"company_id": cid, "party_id": party, "remarks": {"$regex": "^TEST P1[5-9]"}, "amount": {"$gt": 0},
                                       "status": {"$ne": "reversed"}, "is_deleted": {"$ne": True}},
                                      {"_id": 0, "id": 1, "payment_no": 1, "amount": 1, "payment_kind": 1, "remarks": 1, "created_at": 1}).sort("created_at", -1).to_list(1000)
    return cid, owner, left
cid, owner, left = LOOP.run_until_complete(heads())
keep = [next(p["id"] for p in left if p.get("payment_kind") == k and p["remarks"].startswith("TEST P18")) for k in ("payment_tds", "tds_only")]
client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=180)
h = {"Authorization": "Bearer " + create_access_token({"user_id": owner["id"], "company_id": cid, "pv": owner.get("pin_version", 0)})}
done = bad = 0
for p in left:
    if p["id"] in keep:
        print("kept as example", p["payment_no"], p["amount"], p.get("payment_kind"))
        continue
    r = LOOP.run_until_complete(client.post(f"/api/payments/{p['id']}/reverse", headers=h, json={"reversal_date": TODAY, "reason": "TEST cleanup: cancel old Payment-TDS test runs"}))
    done, bad = done + (r.status_code == 200), bad + (r.status_code != 200)
    if r.status_code != 200:
        print("could not cancel", p["payment_no"], p["amount"], r.status_code, r.text[:150])
print("cancelled", done, "failed", bad, "of", len(left) - len(keep))
LOOP.run_until_complete(client.aclose())
