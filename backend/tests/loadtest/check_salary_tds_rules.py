"""Plan 10 Dec, Salary TDS rules (CA Tally file only; business books unchanged). ST7301 test data: salary payments on three TDS slips and one
reversal (nothing deleted). 1 a sent day never changes, 2 reversal = opposite Journal on the reversal day, 3 next live In Audit payment = new
Journal on its day, 4 cash-only = no Journal + Milaan line, 5 multi-site payment shared like the slip cost (site CA sees only own share)."""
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


def pick(cid, multi, skip=()):
    q = {"company_id": cid, "deductions.code": "salary_tds", "payment_status": "unpaid", "is_deleted": {"$ne": True}, "financial_contract_version": 2,
         "salary_date": {"$lte": D1}, "balance": {"$gte": 1000}, "id": {"$nin": list(skip)}, "site_costs.1": {"$exists": multi}}
    return db.salary_slips.find_one(q)


async def site_user(user, sites):
    return {**user, "is_owner": False, "is_admin": False, "assigned_site_ids": sites}


async def main():
    import salary_tds
    out = {}
    c = db.companies.find_one({"code": "ST7301"})
    u = db.users.find_one({"company_id": c["id"], "is_owner": True})
    h = {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": c["id"], "pv": u.get("pin_version", 0)})}
    a = pick(c["id"], False)
    b = pick(c["id"], False, [a["id"]])
    m3 = pick(c["id"], True)
    bank = db.bank_accounts.find_one({"company_id": c["id"], "status": "active"}, {"id": 1})["id"]
    wallet = None

    def pay(slip, day, amount, mode="bank"):
        body = {"slip_id": slip["id"], "amount": amount, "payment_date": day, "payment_mode": mode, "remarks": f"TDS rules test {uuid.uuid4().hex[:6]}"}
        return {**body, "bank_account_id": bank} if mode == "bank" else {**body, **({"pay_from_wallet_id": wallet["id"]} if wallet else {})}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t", timeout=60) as cl:
        post = lambda path, body: cl.post(path, json=body, headers={**h, "Idempotency-Key": str(uuid.uuid4())})  # noqa: E731
        p1 = await post("/api/salary-v2/payments", pay(a, D1, 300))
        day1_before = cuts(await maker_peek.maker(start=D1, end=D1), a["id"])
        pid = (p1.json().get("payment") or {}).get("id") or db.salary_payments.find_one({"company_id": c["id"], "slip_id": a["id"], "payment_date": D1})["id"]
        rv = await post(f"/api/salary-v2/payments/{pid}/reverse", {"reversal_date": D2, "reason": "TDS rules test: galat payment"})
        p3 = await post("/api/salary-v2/payments", pay(a, D3, 250))
        day1_after = cuts(await maker_peek.maker(start=D1, end=D1), a["id"])
        whole = cuts(await maker_peek.maker(), a["id"])
        for w in db.roznamcha_wallets.find({"company_id": c["id"]}, {"id": 1}).limit(12):   # a wallet holding enough cash
            pb = await post("/api/salary-v2/payments", {**pay(b, D3, 40, "cash"), "pay_from_wallet_id": w["id"]})
            if pb.status_code == 200:
                break
        out["cash payment answer"] = (pb.status_code, str(pb.json().get("detail", ""))[:120])
        pm = await post("/api/salary-v2/payments", pay(m3, D1, 777.77))
    tds_a, tds_b = salary_tds.slip_tds(a), salary_tds.slip_tds(b)
    out["1 the sent day (first payment) never changes after a later reversal"] = (p1.status_code, day1_before == day1_after, day1_before == [(D1, round(tds_a, 2))])
    out["2+3 reversal = opposite Journal that day; next live payment = new Journal on its day"] = (rv.status_code, p3.status_code,
                                                                                                   whole == sorted([(D1, round(tds_a, 2)), (D2, -round(tds_a, 2)), (D3, round(tds_a, 2))]))
    m = await maker_peek.maker()
    user = await maker_peek.get_current_user(maker_peek.HTTPAuthorizationCredentials(scheme="Bearer", credentials=h["Authorization"][7:]))
    maker_peek.ts.load = maker_peek.all_on
    try:
        milaan = await tally_match.build(user, "2025-04-01", "2026-12-31")
    finally:
        maker_peek.ts.load = maker_peek.real_load
    line = next((x for x in milaan["lines"] if x["key"] == "salary_tds_outside"), None)
    out["4 cash-only slip: no Journal; Milaan line 'payment Audit me nahi' (moves nothing)"] = (pb.status_code, cuts(m, b["id"]) == [],
                                                                                              bool(line) and line["count"] >= 1 and line["kharcha_effect"] == 0 and line["amount"] >= tds_b)
    main_id = db.salary_payments.find_one({"company_id": c["id"], "slip_id": m3["id"], "payment_date": D1})["source_payment_id"]
    pay_rows = [v for v in m.vouchers if v["entry_id"].startswith(main_id)]
    shares = tally.site_shares(tally.paise(777.77), m3["site_costs"])
    sites = [s for s, _ in shares]
    out["5a multi-site payment split like the slip cost, paisa-exact"] = (pm.status_code, sorted(v["site_id"] for v in pay_rows) == sorted(sites),
                                                                          sum(tally.paise(v["amount"]) for v in pay_rows) == 77777)
    second = [s for s in sites if s != db.payments.find_one({"company_id": c["id"], "id": main_id})["site_id"]][0]
    maker_peek.ts.load = maker_peek.all_on
    try:
        mine = await tally.Maker(await site_user(user, [second]), "2025-04-01", "2026-12-31").load()
    finally:
        maker_peek.ts.load = maker_peek.real_load
    got = [v for v in mine.vouchers if v["entry_id"].startswith(main_id)]
    want = dict(shares)[second]
    out["5b site CA of the second site: only its share of the payment (with bank) and of the TDS"] = (
        [(v["site_id"], tally.paise(v["amount"])) for v in got] == [(second, want)],
        all(v["site_id"] == second for v in mine.vouchers if v["entry_id"].startswith(f"tdscut-{m3['id']}")), mine.preview()["balanced"])
    return out


if __name__ == "__main__":
    for k, v in asyncio.run(main()).items():
        print(k, v)
