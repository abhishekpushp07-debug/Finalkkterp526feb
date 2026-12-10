"""Pocket 2: a new receipt's GST way + % = the site's last SAVED receipt (ST7301 test writes; nothing deleted).
1 a later-dated 18% inside receipt, then a backdated 7.5% added receipt saved after it -> 7.5% added (save time wins);
2 a site with no GST receipt -> nothing (the form starts clean and says so);
3 a site-limited person asking for a site that is not his -> refused."""
import asyncio
import os
import sys
import uuid

sys.path.insert(0, "/app/backend/tests/loadtest")
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import maker_peek  # noqa: E402

db = maker_peek.sync
import httpx  # noqa: E402
from auth import create_access_token  # noqa: E402
from server import app  # noqa: E402


def bearer(u):
    return {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": u["company_id"], "pv": u.get("pin_version", 0)})}


async def main():
    out = {}
    c = db.companies.find_one({"code": "ST7301"})["id"]
    h = bearer(db.users.find_one({"company_id": c, "is_owner": True}))
    staff = db.users.find_one({"company_id": c, "name": "S1 Site Supervisor"})
    site = db.sites.find_one({"company_id": c, "name": "TEST P14 Photo Site"}) or db.sites.find_one({"company_id": c, "name": "Lock Test Site"})
    bank = db.bank_accounts.find_one({"company_id": c, "status": "active"}, {"id": 1})["id"]
    ref = f"P2-{uuid.uuid4().hex[:6]}"
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t", timeout=60) as cl:
        def receipt(day, gross, gst, mode, rate, n):
            return {"receipt_date": day, "site_id": site["id"], "gross_amount": gross, "tds_deduction": 0, "gst_deduction": 0, "retention_deduction": 0,
                    "other_deduction": 0, "net_amount": gross, "payment_mode": "neft", "cheque_no": f"{ref}{n}", "bank_account_id": bank,
                    "ra_bill_gst": gst, "ra_gst_mode": mode, "ra_gst_rate": rate, "remarks": "pocket 2 test"}
        r1 = await cl.post("/api/govt-receipts", json=receipt("2026-12-09", 11800, 1800, "inside", 18, "a"), headers={**h, "Idempotency-Key": str(uuid.uuid4())})
        r2 = await cl.post("/api/govt-receipts", json=receipt("2026-11-01", 10750, 750, "added", 7.5, "b"), headers={**h, "Idempotency-Key": str(uuid.uuid4())})
        last = (await cl.get("/api/govt-receipts/last-gst", params={"site_id": site["id"]}, headers=h)).json()
        out["1 saved 18% (9 Dec) then 7.5% (dated 1 Nov) -> last saved wins"] = (r1.status_code, r2.status_code, last)
        empty = db.sites.find_one({"company_id": c, "id": {"$nin": db.govt_receipts.distinct("site_id", {"company_id": c, "ra_gst_rate": {"$gt": 0}})}})
        out["2 site without a GST receipt"] = (await cl.get("/api/govt-receipts/last-gst", params={"site_id": empty["id"]}, headers=h)).json() if empty else "no such site"
        other = next(s for s in db.sites.find({"company_id": c}) if s["id"] not in (staff.get("assigned_site_ids") or []))
        out["3 site-limited person, other site"] = (await cl.get("/api/govt-receipts/last-gst", params={"site_id": other["id"]}, headers=bearer(staff))).status_code
    return out


if __name__ == "__main__":
    for k, v in asyncio.run(main()).items():
        print(k, v)
