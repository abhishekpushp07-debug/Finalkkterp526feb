"""Pocket 3: Salary TDS cases (CA / Tally only). ST7301 test data: payments on fresh TDS slips (nothing deleted).
A bank + cash in one period: one Journal (bank day), the cash part explained in Milaan (moves no figure);
B the replacement after a reversal: decided by THAT day's own batch for THIS slip's site (another site's file, or a file made after the
  reversal was entered, never moves it);
C a TDS change: before the Journal went to the CA it just carries the new amount; after, an opposite of the old + a new of the new on the
  change day (the sent Journal never changes);
D instalment paise: each instalment's site shares follow the slip's running paid total (staff ledger rule): 1 paisa + 1 paisa at 50/50 = 1 / 1."""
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

D1, D2, D3 = "2026-12-03", "2026-12-06", "2026-12-09"
LONG_AGO, LATER = "2000-01-01T00:00:00+00:00", "2999-01-01T00:00:00+00:00"


def pick(cid, skip):
    return db.salary_slips.find_one({"company_id": cid, "deductions.code": "salary_tds", "payment_status": "unpaid", "is_deleted": {"$ne": True},
                                     "financial_contract_version": 2, "salary_date": {"$lte": D1}, "balance": {"$gte": 1000}, "id": {"$nin": skip},
                                     "site_costs.1": {"$exists": False}})


async def events_with(cid, slip, batches):
    real = tally.sent_batches

    async def fake(_cid):
        return batches
    tally.sent_batches = fake
    try:
        ev, _, _ = await tally.tds_events(cid, "2026-04-01", "2027-03-31")
    finally:
        tally.sent_batches = real
    return [(d, s, v) for d, s, _, v in ev.get(slip, [])]


async def main():
    import salary_tds
    from payment_sources import running_payout_split
    out = {}
    c = db.companies.find_one({"code": "ST7301"})["id"]
    u = db.users.find_one({"company_id": c, "is_owner": True})
    h = {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": c, "pv": u.get("pin_version", 0)})}
    a = pick(c, [])
    b = pick(c, [a["id"]])
    k = pick(c, [a["id"], b["id"]])
    bank = db.bank_accounts.find_one({"company_id": c, "status": "active"}, {"id": 1})["id"]
    pay = lambda s, day, amount: {"slip_id": s["id"], "amount": amount, "payment_date": day, "payment_mode": "bank", "bank_account_id": bank,  # noqa: E731
                                  "remarks": f"P3 TDS {uuid.uuid4().hex[:6]}"}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t", timeout=60) as cl:
        post = lambda path, body: cl.post(path, json=body, headers={**h, "Idempotency-Key": str(uuid.uuid4())})  # noqa: E731

        # A: bank and cash on the same day
        await post("/api/salary-v2/payments", pay(a, D3, 300))
        cash = None
        for w in db.roznamcha_wallets.find({"company_id": c}, {"id": 1}).limit(12):
            cash = await post("/api/salary-v2/payments", {**pay(a, D3, 40), "payment_mode": "cash", "bank_account_id": None, "pay_from_wallet_id": w["id"]})
            if cash.status_code == 200:
                break
        maker_peek.ts.load = maker_peek.all_on
        try:
            milaan = await tally_match.build((await maker_peek.maker()).user, D3, D3)
        finally:
            maker_peek.ts.load = maker_peek.real_load
        line = next((r for r in milaan["lines"] if r["key"] == "salary_tds_cash_part"), None)
        ta = round(salary_tds.slip_tds(a), 2)
        out["A bank + cash same day: one Journal on the bank day / cash part line"] = (
            cash.status_code if cash else None, await events_with(c, a["id"], []) == [(D3, 1, ta)], bool(line) and line["count"] >= 1)

        # B: replacement after a reversal
        first = (await post("/api/salary-v2/payments", pay(b, D1, 300))).json()
        await post("/api/salary-v2/payments", pay(b, D2, 200))
        pid = (first.get("payment") or {}).get("id") or db.salary_payments.find_one({"company_id": c, "slip_id": b["id"], "payment_date": D1}, sort=[("created_at", 1)])["id"]
        rv = await post(f"/api/salary-v2/payments/{pid}/reverse", {"reversal_date": D3, "reason": "P3: galat payment"})
        tb = round(salary_tds.slip_tds(b), 2)
        own_day, moved = sorted([(D1, 1, tb), (D3, -1, tb), (D2, 1, tb)]), sorted([(D1, 1, tb), (D3, -1, tb), (D3, 1, tb)])
        other_site = {"date_from": D2, "date_to": D2, "site_ids": ["some-other-site"], "created_at": LONG_AGO}
        made_later = {"date_from": D2, "date_to": D2, "site_ids": None, "created_at": LATER}
        mine_before = {"date_from": D2, "date_to": D2, "site_ids": [b["site_id"]], "created_at": LONG_AGO}
        out["B another site's file / a file made after the reversal / this site's file before it"] = (
            rv.status_code, sorted(await events_with(c, b["id"], [other_site])) == own_day,
            sorted(await events_with(c, b["id"], [made_later])) == own_day, sorted(await events_with(c, b["id"], [mine_before])) == moved)

        # C: TDS changed after the payment
        await post("/api/salary-v2/payments", pay(k, D1, 300))
        old = round(salary_tds.slip_tds(k), 2)
        new = round(old + 7, 2)
        ch = await post(f"/api/salary-v2/slips/{k['id']}/correct-options", {"salary_tds": new, "reason": "P3: TDS sahi kiya"})
        day = db.salary_slips.find_one({"id": k["id"]})["tds_changes"][-1]["day"]
        sent = {"date_from": D1, "date_to": D1, "site_ids": None, "created_at": LONG_AGO}
        out["C not yet sent: the Journal carries the new amount"] = (ch.status_code, await events_with(c, k["id"], []) == [(D1, 1, new)])
        out["C already sent: the sent Journal stays, opposite + new on the change day"] = (
            await events_with(c, k["id"], [sent]) == [(D1, 1, old), (day, -1, old), (day, 1, new)])

    # D: running paise, like the staff ledger
    costs = [{"site_id": "A", "allocation_pct": 50}, {"site_id": "B", "allocation_pct": 50}]
    rows = [{"id": "p1", "amount": 0.01, "payment_date": D1, "created_at": "1", "site_costs": costs},
            {"id": "p2", "amount": 0.01, "payment_date": D2, "created_at": "2", "site_costs": costs}]
    run = running_payout_split(rows)
    per_site = {}
    for parts in run.values():
        for sid, v in parts:
            per_site[sid] = round(per_site.get(sid, 0) + v, 2)
    out["D 1 paisa + 1 paisa at 50/50: running shares 1 / 1 (old plain split gave 2 / 0)"] = (per_site, tally.site_shares(1, costs))
    return out


if __name__ == "__main__":
    for key, v in asyncio.run(main()).items():
        print(key, v)
