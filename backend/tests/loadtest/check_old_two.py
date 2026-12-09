"""Plan 10 Dec, pocket 6: the two old checks that needed deleted test companies (XX0000 bank fence, LO2600 Dashboard vs source), now on
ST7301 (writes: one bank payment edited + reversed, one cash expense; nothing deleted) and WA2606 (read only).
1 bank payment: Bank Book moves at once on create / edit / reverse; 2 a cash expense never moves the bank;
3 Dashboard pack = source totals for all sites, one site and two sites (both companies); 4 the pack after a save is fresh at once."""
import asyncio
import os
import sys
import uuid

sys.path.insert(0, "/app/backend/tests/loadtest")
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import fixture  # noqa: E402

db = fixture.mongo()
import httpx  # noqa: E402
from auth import create_access_token  # noqa: E402
from rejected_rule import counting  # noqa: E402
from server import app  # noqa: E402

FD, TD = "2025-12-10", "2026-12-10"


def owner(code):
    c = db.companies.find_one({"code": code})
    u = db.users.find_one({"company_id": c["id"], "is_owner": True})
    return c, {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": c["id"], "pv": u.get("pin_version", 0)})}


def source(cid, sites):
    from rejected_rule import counted
    from supplier_settlement import external_bill_query
    q = lambda f: {"company_id": cid, f: {"$gte": FD, "$lte": TD}, **({"site_id": {"$in": sites}} if sites else {})}  # noqa: E731
    total = lambda coll, query, field: round(sum((d.get(field) if d.get(field) is not None else d.get("total_amount")) or 0 for d in db[coll].find(query, {field: 1, "total_amount": 1})), 2)  # noqa: E731
    bills = {**q("bill_date"), **external_bill_query()}
    rc = list(db.govt_receipts.aggregate(counted([{"$match": q("receipt_date")}, {"$group": {"_id": None, "t": {"$sum": "$net_amount"}}}])))
    return {"bills": (db.bills.count_documents(bills), total("bills", bills, "grand_total")),
            "payments": (db.payments.count_documents(counting(q("payment_date"))), total("payments", counting(q("payment_date")), "amount")),
            "expenses": (db.expenses.count_documents(counting(q("expense_date"))), total("expenses", counting(q("expense_date")), "amount")),
            "receipts": round(rc[0]["t"], 2) if rc else 0}


def pack_view(p):
    return {"bills": (p["bills"]["total"], round(p["bills"]["total_amount"], 2)), "payments": (p["payments"]["total"], round(p["payments"]["total_amount"], 2)),
            "expenses": (p["expenses"]["total"], round(p["expenses"]["total_amount"], 2)), "receipts": round(p["receipts"]["total_amount"], 2)}


async def main():
    out = {}
    c, h = owner("ST7301")
    key = lambda: {**h, "Idempotency-Key": str(uuid.uuid4())}  # noqa: E731
    bank = db.bank_accounts.find_one({"company_id": c["id"], "status": "active"}, {"id": 1})["id"]
    pay = db.payments.find_one({"company_id": c["id"], "payment_type": "supplier", "party_type": "supplier", "is_deleted": {"$ne": True}, "site_id": {"$ne": None}}, sort=[("created_at", -1)])
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t", timeout=120) as cl:
        async def closing():
            r = await cl.get("/api/reports/bank-book", params={"bank_account_id": bank, "from_date": "2020-01-01", "to_date": "2026-12-31"}, headers=h)
            return round(next(b["closing_balance"] for b in r.json()["banks"] if b.get("bank_id") == bank), 2)

        async def pack(sites=None, hh=h):
            return (await cl.get("/api/kpi/pack", params={"from_date": FD, "to_date": TD, **({"site_ids": ",".join(sites)} if sites else {})}, headers=hh)).json()
        b0, p0 = await closing(), await pack()
        body = {"payment_date": "2026-12-09", "payment_type": "supplier", "site_id": pay["site_id"], "party_id": pay["party_id"], "party_type": "supplier",
                "bank_account_id": bank, "amount": 37, "reference_no": f"OLD2-{uuid.uuid4().hex[:6]}", "remarks": "Old check moved to ST7301"}
        made = (await cl.post("/api/payments", json=body, headers=key())).json()
        pid = (made.get("payment") or made)["id"]
        b1, p1 = await closing(), await pack()
        e = await cl.put(f"/api/payments/{pid}", json={**body, "amount": 41}, headers=key())
        b2 = await closing()
        r = await cl.post(f"/api/payments/{pid}/reverse", json={"reason": "Old check moved: reverse", "reversal_date": "2026-12-09"}, headers=key())
        b3 = await closing()
        out["1 bank payment: Bank Book moves at once (create −37, edit −41, reverse back)"] = (round(b0 - b1, 2), e.status_code, round(b0 - b2, 2), r.status_code, round(b3 - b0, 2))
        w, wh = owner("WA2606")   # ST7301 keeps no Daily Kharch wallet: the cash expense check runs in WA2606 (also a test company)
        wbank = db.bank_accounts.find_one({"company_id": w["id"], "status": "active"}, {"id": 1})["id"]
        old = db.expenses.find_one({"company_id": w["id"], "wallet_id": {"$nin": [None, ""]}, "kharch_category_id": {"$nin": [None, ""]}}, sort=[("created_at", -1)])

        async def wclosing():
            r = await cl.get("/api/reports/bank-book", params={"bank_account_id": wbank, "from_date": "2020-01-01", "to_date": "2026-12-31"}, headers=wh)
            return round(next(b["closing_balance"] for b in r.json()["banks"] if b.get("bank_id") == wbank), 2)
        before = await wclosing()
        x = await cl.post("/api/expenses", json={"expense_date": "2026-12-09", "site_id": old["site_id"], "amount": 3, "is_cash": True, "wallet_id": old["wallet_id"],
                                                  "paid_to": "TEST old check", "kharch_category_id": old["kharch_category_id"], "remarks": "Old check moved: cash kharch"},
                          headers={**wh, "Idempotency-Key": str(uuid.uuid4())})
        out["2 a cash expense never moves the bank"] = (x.status_code, round(await wclosing() - before, 2), str(x.json().get("detail", ""))[:80] if x.status_code != 200 else "")
        out["4 pack right after a save: fresh at once"] = (p1["payments"]["total"] - p0["payments"]["total"], round(p1["payments"]["total_amount"] - p0["payments"]["total_amount"], 2))
        for code in ("ST7301", "WA2606"):
            cc, hh = owner(code)
            sites = [s["id"] for s in db.sites.find({"company_id": cc["id"]}, {"id": 1}).limit(2)]
            out[f"3 {code} pack = source (all, one site, two sites)"] = [pack_view(await pack(s, hh)) == source(cc["id"], s) for s in (None, sites[:1], sites[:2])]
    return out


if __name__ == "__main__":
    for k, v in asyncio.run(main()).items():
        print(k, v)
