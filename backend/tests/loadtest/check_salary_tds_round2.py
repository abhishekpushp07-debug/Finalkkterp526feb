"""Plan 10 Dec round 2, Salary TDS (Section 192). ST7301 test data: salary payments on fresh TDS slips (nothing deleted).
1 a later-entered payment dated earlier never moves the booked Journal; 2 bank then cash: the cash period shows 'payment Audit me nahi';
3 first of two reversed, the other's day already with the CA: the new Journal goes on the reversal day; 4 the paisa split equals payroll's."""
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
from ca_book import tally, tally_match  # noqa: E402
from server import app  # noqa: E402

D1, D2, D3 = "2026-12-02", "2026-12-05", "2026-12-08"


def cuts(m, slip):
    return sorted((v["date"], round(sum(float(x) for k, x in v["pairs"] if k == "salary"), 2)) for v in m.vouchers if v["entry_id"].startswith(f"tdscut-{slip}"))


def pick(cid, skip):
    return db.salary_slips.find_one({"company_id": cid, "deductions.code": "salary_tds", "payment_status": "unpaid", "is_deleted": {"$ne": True},
                                     "financial_contract_version": 2, "salary_date": {"$lte": D1}, "balance": {"$gte": 1000}, "id": {"$nin": skip},
                                     "site_costs.1": {"$exists": False}})


async def main():
    import salary_tds
    out = {}
    c = db.companies.find_one({"code": "ST7301"})
    u = db.users.find_one({"company_id": c["id"], "is_owner": True})
    h = {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": c["id"], "pv": u.get("pin_version", 0)})}
    x = pick(c["id"], [])
    y = pick(c["id"], [x["id"]])
    z = pick(c["id"], [x["id"], y["id"]])
    bank = db.bank_accounts.find_one({"company_id": c["id"], "status": "active"}, {"id": 1})["id"]
    pay = lambda s, day, amount: {"slip_id": s["id"], "amount": amount, "payment_date": day, "payment_mode": "bank", "bank_account_id": bank,  # noqa: E731
                                  "remarks": f"TDS round 2 {uuid.uuid4().hex[:6]}"}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t", timeout=60) as cl:
        post = lambda path, body: cl.post(path, json=body, headers={**h, "Idempotency-Key": str(uuid.uuid4())})  # noqa: E731
        await post("/api/salary-v2/payments", pay(x, D2, 300))
        first = cuts(await maker_peek.maker(), x["id"])
        late = await post("/api/salary-v2/payments", pay(x, D1, 200))   # entered later, dated earlier
        out["1 later-entered payment dated earlier: Journal stays on its day"] = (late.status_code, first == [(D2, round(salary_tds.slip_tds(x), 2))],
                                                                                 cuts(await maker_peek.maker(), x["id"]) == first)
        await post("/api/salary-v2/payments", pay(y, D1, 300))
        cash = None
        for w in db.roznamcha_wallets.find({"company_id": c["id"]}, {"id": 1}).limit(12):
            cash = await post("/api/salary-v2/payments", {**pay(y, D3, 40), "payment_mode": "cash", "bank_account_id": None, "pay_from_wallet_id": w["id"]})
            if cash.status_code == 200:
                break
        maker_peek.ts.load = maker_peek.all_on
        try:
            milaan = await tally_match.build(maker_peek.user_of(h) if hasattr(maker_peek, "user_of") else (await maker_peek.maker()).user, D3, D3)
        finally:
            maker_peek.ts.load = maker_peek.real_load
        line = next((r for r in milaan["lines"] if r["key"] == "salary_tds_outside"), None)
        out["2 bank on D1 then cash on D3: the D3 Milaan shows 'payment Audit me nahi'"] = (cash.status_code, bool(line) and line["count"] >= 1)
        a = (await post("/api/salary-v2/payments", pay(z, D1, 300))).json()
        await post("/api/salary-v2/payments", pay(z, D1, 200))
        real = tally.sent_batches

        async def sent(_cid):   # as if a file up to D2 (all sites) went to the CA long before
            return [{"date_from": "2000-01-01", "date_to": D2, "site_ids": None, "created_at": "2000-01-01T00:00:00+00:00"}]
        tally.sent_batches = sent
        try:
            pid = (a.get("payment") or {}).get("id") or db.salary_payments.find_one({"company_id": c["id"], "slip_id": z["id"], "payment_date": D1}, sort=[("created_at", 1)])["id"]
            rv = await post(f"/api/salary-v2/payments/{pid}/reverse", {"reversal_date": D3, "reason": "TDS round 2: galat payment"})
            got = cuts(await maker_peek.maker(), z["id"])
        finally:
            tally.sent_batches = real
        t = round(salary_tds.slip_tds(z), 2)
        out["3 first of two reversed, other's day already sent: opposite + new both on the reversal day"] = (rv.status_code, got == sorted([(D1, t), (D3, -t), (D3, t)]))
    costs = [{"site_id": "a", "allocation_pct": 60}, {"site_id": "b", "allocation_pct": 39}, {"site_id": "c", "allocation_pct": 1}]
    out["4 paisa split = payroll (₹100.02 at 60/39/1)"] = tally.site_shares(10002, costs)
    return out


if __name__ == "__main__":
    for k, v in asyncio.run(main()).items():
        print(k, v)
