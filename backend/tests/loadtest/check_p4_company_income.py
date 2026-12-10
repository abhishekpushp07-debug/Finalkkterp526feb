"""Pocket 4: Company Other Income. ST7301 test data: one company-level cash income (nothing deleted).
1 Company Analysis drilldown lists it (site 'Company'); 2 Dashboard showcase has the company income line; 3 Milaan: cash Other Income line;
4 Edit from the list goes back to Checking; 5 a checker with only the Checking right sees it (read-only), a site-limited checker does not."""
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

DAY = "2026-12-09"


def token(u):
    return {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": u["company_id"], "pv": u.get("pin_version", 0)})}


async def main():
    import checking_types
    out = {}
    c = db.companies.find_one({"code": "ST7301"})
    owner_doc = db.users.find_one({"company_id": c["id"], "is_owner": True})
    owner = token(owner_doc)
    key = lambda h: {**h, "Idempotency-Key": str(uuid.uuid4())}  # noqa: E731
    ref = f"P4-{uuid.uuid4().hex[:5]}"
    body = {"site_id": "", "income_source": "Scrap Sale", "received_from": "TEST P4 company OI", "income_date": DAY, "payment_mode": "cash",
            "cash_amount": 123.45, "bank_amount": 0, "reference_no": ref, "remarks": "Pocket 4 test"}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t", timeout=180) as cl:
        r = await cl.post("/api/other-income/entries", json=body, headers=key(owner))
        eid = (r.json().get("entry") or {}).get("id")
        dd = (await cl.get("/api/simple-reports/kpi-drilldown", params={"type": "income_total", "date_from": DAY, "date_to": DAY}, headers=owner)).json()
        rows = [x for g in dd.get("groups", []) for x in g["rows"] if x.get("description") == "Pocket 4 test" or x.get("amount") == 123.45]
        out["1 drilldown has the company entry"] = (r.status_code, bool(rows), rows[0]["site"] if rows else None)
        sc = (await cl.get("/api/home/showcase", headers=owner)).json()
        out["2 showcase company_income line"] = (sc.get("company_income") or {}).get("value")
        mi = await cl.get("/api/ca-book/milaan", params={"date_from": DAY, "date_to": DAY}, headers=owner)
        line = next((x for x in mi.json().get("lines", []) if x["key"] == "other_income_cash"), None) if mi.status_code == 200 else None
        out["3 Milaan cash Other Income line"] = (mi.status_code, line and line["label"], line and line["count"], line and line["amount"])
        ed = await cl.put(f"/api/other-income/entries/{eid}", json={"remarks": "Pocket 4 test", "received_from": "TEST P4 edited", "cash_amount": 123.45}, headers=key(owner))
        doc = db.other_income.find_one({"id": eid}, {"_id": 0, "received_from": 1, "checked_status": 1, "total_amount": 1})
        out["4 edit -> back to Checking"] = (ed.status_code, doc)
    checker = {**owner_doc, "is_owner": False, "is_admin": False, "is_super_admin": False, "legacy_access": False,
               "permission_keys": ["workflow.checking.view"], "assigned_site_ids": []}
    site = db.sites.find_one({"company_id": c["id"]}, {"id": 1})["id"]
    narrow = {**checker, "assigned_site_ids": [site]}
    whole = [d["id"] for d in await checking_types.fetch(checker, "other_income", extra={"id": eid})]
    limited = [d["id"] for d in await checking_types.fetch(narrow, "other_income", extra={"id": eid})]
    try:
        await checking_types.load(narrow, "other_income", eid)
        opened = "opened"
    except Exception as why:   # noqa: BLE001
        opened = getattr(why, "status_code", str(why))
    out["5 checker (Checking right only) sees it; site-limited does not, open 403"] = ("other_income" in checking_types.allowed(checker), whole == [eid], limited, opened)
    return out


if __name__ == "__main__":
    for k, v in asyncio.run(main()).items():
        print(k, v)
