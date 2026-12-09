"""Plan 10 Dec pocket 5: Salary TDS Journal on the day the slip's salary is first paid (an unpaid slip has none), and the two rollback
switches (held Time Extension, Salary TDS). ST7301 test data: two salary payments on one TDS slip and one reversal (nothing deleted)."""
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

D1, D2 = "2026-12-03", "2026-12-08"


def cuts(m, slip):
    return sorted((v["date"], v["amount"]) for v in m.vouchers if v["entry_id"].startswith(f"tdscut-{slip}"))


async def main():
    import salary_tds
    import profit_rules
    out = {}
    c = db.companies.find_one({"code": "ST7301"})
    u = db.users.find_one({"company_id": c["id"], "is_owner": True})
    h = {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": c["id"], "pv": u.get("pin_version", 0)})}
    slip = db.salary_slips.find_one({"company_id": c["id"], "deductions.code": "salary_tds", "payment_status": "unpaid", "is_deleted": {"$ne": True},
                                     "salary_date": {"$lte": D1}, "balance": {"$gte": 1000}, "site_costs.1": {"$exists": True}}) \
        or db.salary_slips.find_one({"company_id": c["id"], "deductions.code": "salary_tds", "payment_status": "unpaid", "is_deleted": {"$ne": True},
                                     "salary_date": {"$lte": D1}, "balance": {"$gte": 1000}})
    sid, tds = slip["id"], salary_tds.slip_tds(slip)
    before = cuts(await maker_peek.maker(), sid)
    bank = db.bank_accounts.find_one({"company_id": c["id"], "status": "active"}, {"id": 1})["id"]
    pay = lambda day, amount: {"slip_id": sid, "amount": amount, "payment_date": day, "payment_mode": "bank", "bank_account_id": bank,  # noqa: E731
                               "remarks": f"Pocket 5 TDS first-pay test {uuid.uuid4().hex[:6]}"}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t", timeout=60) as cl:
        p1 = await cl.post("/api/salary-v2/payments", json=pay(D1, 300), headers={**h, "Idempotency-Key": str(uuid.uuid4())})
        after1 = cuts(await maker_peek.maker(), sid)
        p2 = await cl.post("/api/salary-v2/payments", json=pay(D2, 200), headers={**h, "Idempotency-Key": str(uuid.uuid4())})
        after2 = cuts(await maker_peek.maker(), sid)
        pid = (p1.json().get("payment") or {}).get("id") or db.salary_payments.find_one({"company_id": c["id"], "slip_id": sid, "payment_date": D1})["id"]
        rv = await cl.post(f"/api/salary-v2/payments/{pid}/reverse", json={"reversal_date": D2, "reason": "Pocket 5 test: galat tareekh"},
                           headers={**h, "Idempotency-Key": str(uuid.uuid4())})
        after3 = cuts(await maker_peek.maker(), sid)
    out["1 unpaid slip: no TDS Journal"] = (before, slip["payment_status"])
    out["2 first payment: Journal on that day, full TDS (site shares add up)"] = (p1.status_code, {d for d, _ in after1} == {D1},
                                                                                round(sum(a for _, a in after1), 2) == round(tds, 2), len(after1))
    out["3 second payment: same day, no second Journal"] = (p2.status_code, after2 == after1)
    out["4 first payment reversed, second still live: first day stays + opposite on the reversal day + new on the second's day (R-BUG-193)"] = (
        rv.status_code, set(after1) <= set(after3), len(after3) == 3 * len(after1), {d for d, _ in after3} == {D1, D2})
    os.environ["FLAG_SALARY_TDS_TALLY_V1"] = "DISABLED"
    try:
        m = await maker_peek.maker()
        off = (sum(1 for v in m.vouchers if v["entry_id"].startswith("tdscut-")), m.preview()["balanced"])
    finally:
        del os.environ["FLAG_SALARY_TDS_TALLY_V1"]
    on = sum(1 for v in (await maker_peek.maker()).vouchers if v["entry_id"].startswith("tdscut-"))
    out["5 Salary TDS switch: off = no Journal (file balanced), on = back"] = (off, on > 0)
    held = {"gross_amount": 10000, "retention_deduction": 500, "other_deduction": 800, "tds_deduction": 0, "gst_deduction": 0,
            "time_extension_charge": 800, "time_extension_basis": "held", "time_extension_held": 800}
    now = (profit_rules.govt_income(held), profit_rules.govt_cost(held))
    os.environ["FLAG_HELD_TIME_EXTENSION_V1"] = "DISABLED"
    try:
        old = (profit_rules.govt_income(held), profit_rules.govt_cost(held))
    finally:
        del os.environ["FLAG_HELD_TIME_EXTENSION_V1"]
    out["6 held Time Extension switch: on = held, off = penalty (income, kharcha)"] = (tuple(map(float, now)), tuple(map(float, old)))
    return out


if __name__ == "__main__":
    for k, v in asyncio.run(main()).items():
        print(k, v)
