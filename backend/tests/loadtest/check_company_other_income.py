"""Plan 10 Dec round 2, Company Other Income (owner: 'seedha company ka other income'). ST7301 test data: one company-level income (bank)
and one 'Staff ne salary lautayi' (nothing deleted). 1 saved with no site; 2 company profit up by exactly the amount, no site changes;
3 a site-limited person can neither add nor open it, and does not see it; 4 Tally: bank -> 'Other Income' ledger, file balanced; 5 in Checking."""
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
PARAMS = {"date_from": "2026-04-01", "date_to": "2026-12-31", "include_office": "true"}


def token(u):
    return {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": u["company_id"], "pv": u.get("pin_version", 0)})}


def figures(da):
    net = next(k["value"] for k in da["kpis"] if k.get("drilldown_type") == "profit_net")
    return net, da["grand_totals"]["total_other_income"], round(sum(r.get("income_from_source") or 0 for r in da["site_table"]), 2)


async def main():
    out = {}
    c = db.companies.find_one({"code": "ST7301"})
    owner = token(db.users.find_one({"company_id": c["id"], "is_owner": True}))
    limited = db.users.find_one({"company_id": c["id"], "assigned_site_ids.0": {"$exists": True}, "is_owner": {"$ne": True}, "is_active": {"$ne": False}})
    bank = db.bank_accounts.find_one({"company_id": c["id"], "status": "active"}, {"id": 1})["id"]
    key = lambda h: {**h, "Idempotency-Key": str(uuid.uuid4())}  # noqa: E731
    body = {"site_id": "", "income_source": "Scrap Sale", "received_from": "TEST company OI", "income_date": DAY, "payment_mode": "bank",
            "cash_amount": 0, "bank_amount": 500, "bank_account_id": bank, "reference_no": f"COI-{uuid.uuid4().hex[:5]}", "remarks": "Company other income test"}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t", timeout=120) as cl:
        da = lambda: cl.get("/api/simple-reports/company/detailed-analysis", params={**PARAMS, "_": uuid.uuid4().hex}, headers=owner)  # noqa: E731
        before = figures((await da()).json())
        r = await cl.post("/api/other-income/entries", json=body, headers=key(owner))
        entry = r.json().get("entry") or {}
        back = await cl.post("/api/other-income/entries", json={**body, "income_source": "Staff ne salary lautayi", "bank_amount": 250,
                                                                "received_from": "TEST staff", "reference_no": f"COI-{uuid.uuid4().hex[:5]}"}, headers=key(owner))
        after = figures((await da()).json())
        out["1 saved with no site"] = (r.status_code, entry.get("site_id"), entry.get("site_name"), back.status_code)
        out["2 company profit + other income up by exactly 750; site figures unchanged"] = (round(after[0] - before[0], 2), round(after[1] - before[1], 2), after[2] == before[2])
        if limited:
            lh = token(limited)
            add = await cl.post("/api/other-income/entries", json=body, headers=key(lh))
            see = await cl.get(f"/api/other-income/entries/{entry['id']}", headers=lh)
            lst = (await cl.get("/api/other-income/entries", params={"auto_sync_fd": "false", "limit": 200}, headers=lh)).json().get("entries", [])
            out["3 site-limited: add refused, open refused, not in the list"] = (add.status_code, see.status_code, all(e.get("site_id") for e in lst))
        else:
            out["3 site-limited"] = "no site-limited user in ST7301"
    m = await maker_peek.maker(start=DAY, end=DAY)
    v = next((x for x in m.vouchers if x["entry_id"] == entry.get("id")), None)
    out["4 Tally: bank -> 'Other Income' ledger, balanced"] = (v and sorted(m.ledgers[k]["name"] for k, _ in v["pairs"]), m.preview()["balanced"])
    doc = db.other_income.find_one({"company_id": c["id"], "id": entry.get("id")}, {"_id": 0, "checked_status": 1})
    out["5 goes to Checking"] = doc and doc.get("checked_status")
    return out


if __name__ == "__main__":
    for k, v in asyncio.run(main()).items():
        print(k, v)
