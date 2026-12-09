"""Speed pocket 7c: PREWARM_V1. After a save the screens opened lately are ready at once (Home, Dues Book, Company Analysis), with exactly
the answer a fresh calculation gives; the save itself is not slower; switch off = nothing asked. ST7301 test data: small EMD jama."""
import asyncio
import json
import os
import sys
import time
import uuid

sys.path.insert(0, "/app/backend/tests/loadtest")
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import fixture  # noqa: E402

db = fixture.mongo()
import httpx  # noqa: E402
import prewarm  # noqa: E402
from auth import create_access_token  # noqa: E402
from server import app  # noqa: E402

PARTY, SITE = "76c77928-249b-4ba4-a48e-7c01b85643dc", "19d839b6-160b-4059-a39b-fbf5d0488528"
SCREENS = [("/api/home/showcase", {}), ("/api/dues-advance-book", {}),
           ("/api/simple-reports/company/detailed-analysis", {"date_from": "2026-04-01", "date_to": "2026-12-09", "include_office": "true"})]


def text(v):
    return json.dumps(v, sort_keys=True, default=str)


async def opens(cl, h):
    out = []
    for path, params in SCREENS:
        t0 = time.perf_counter()
        r = await cl.get(path, params=params, headers=h)
        out.append((r.status_code, round((time.perf_counter() - t0) * 1000), r.json()))
    return out


async def save(cl, h, bank, amount):
    body = {"payment_date": "2026-12-06", "payment_type": "supplier", "site_id": SITE, "party_id": PARTY, "party_type": "government", "bank_account_id": bank,
            "amount": amount, "reference_no": f"EMD-P7C-{uuid.uuid4().hex[:6]}", "remarks": "Pocket 7c prewarm test", "payment_purpose": "deposit",
            "deposit_kind": "emd", "expected_return_date": "2027-02-28"}
    t0 = time.perf_counter()
    r = await cl.post("/api/payments", json=body, headers={**h, "Idempotency-Key": str(uuid.uuid4())})
    return r.status_code, round((time.perf_counter() - t0) * 1000)


async def main():
    out = {}
    c = db.companies.find_one({"code": "ST7301"})
    u = db.users.find_one({"company_id": c["id"], "is_owner": True})
    h = {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": c["id"], "pv": u.get("pin_version", 0)})}
    bank = db.bank_accounts.find_one({"company_id": c["id"], "status": "active"}, {"id": 1})["id"]
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t", timeout=120) as cl:
        os.environ["FLAG_PREWARM_V1"] = "DISABLED"
        await opens(cl, h)
        s_off = await save(cl, h, bank, 101)
        await asyncio.sleep(1.5)
        cold = await opens(cl, h)
        os.environ["FLAG_PREWARM_V1"] = "ENABLED"
        await opens(cl, h)   # remembered
        before = dict(prewarm.stats)
        s_on = await save(cl, h, bank, 102)
        await asyncio.sleep(3.0)   # the background round
        ready = await opens(cl, h)
        out["1 a round ran after the save: asked 3, all 200"] = (prewarm.stats["rounds"] - before["rounds"], prewarm.stats["asked"] - before["asked"],
                                                               prewarm.stats["not_ok"] - before["not_ok"])
        out["2 after-save open: switch off vs on (ms)"] = ([x[1] for x in cold], [x[1] for x in ready])
        os.environ["FLAG_DUES_BOOK_CACHE_V1"] = "DISABLED"
        os.environ["FLAG_PREWARM_V1"] = "DISABLED"
        fresh = []
        for path, params in SCREENS:   # a fresh calculation (no kept copy) of the same moment
            fresh.append((await cl.get(path, params={**params, "_": str(uuid.uuid4())} if path.endswith("analysis") else params, headers=h)).json())
        del os.environ["FLAG_DUES_BOOK_CACHE_V1"]
        a, b = ready[1][2], fresh[1]
        out["3 ready copy = fresh calculation (Dues Book, Home dues, Analysis profit)"] = (
            text(a) == text(b), ready[0][2].get("dues") == fresh[0].get("dues"),
            next(k["value"] for k in ready[2][2]["kpis"] if k.get("drilldown_type") == "profit_net") ==
            next(k["value"] for k in fresh[2]["kpis"] if k.get("drilldown_type") == "profit_net"))
        out["4 the save is not slower (ms off, on)"] = (s_off, s_on)
        before = dict(prewarm.stats)
        await save(cl, h, bank, 103)
        await asyncio.sleep(1.5)
        out["5 switch off: nothing asked"] = prewarm.stats["asked"] - before["asked"]
        del os.environ["FLAG_PREWARM_V1"]
    return out


if __name__ == "__main__":
    for k, v in asyncio.run(main()).items():
        print(k, v)
