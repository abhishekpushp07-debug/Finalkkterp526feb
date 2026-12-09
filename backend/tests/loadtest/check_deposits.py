"""Plan 9 Dec pocket 6: Jama (EMD / Security) — given, wapas, zabt, zabt hataya — business books + Tally.
One real EMD on ST7301 (test data; nothing hard-deleted: the jama ends fully zabt, a test entry)."""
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
import maker_peek  # noqa: E402
from auth import create_access_token  # noqa: E402
from server import app  # noqa: E402

DAY = "2026-12-09"
PARTY = "76c77928-249b-4ba4-a48e-7c01b85643dc"   # TEST t1i435-97396 Nagar Nigam (government, ST7301)


def token(code, owner=True):
    cid = db.companies.find_one({"code": code})["id"]
    u = db.users.find_one({"company_id": cid, "is_owner": True})
    return cid, {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": cid, "pv": u.get("pin_version", 0)})}


def key():
    return {"Idempotency-Key": str(uuid.uuid4())}


async def expense(c, h):
    r = (await c.get("/api/detailed-reports/total-expense", params={"date_from": DAY, "date_to": DAY}, headers=h)).json()
    return r["summary"]["total_expense"]


async def jama(pid):
    from jama_book import jama_rows
    cid = db.companies.find_one({"code": "ST7301"})["id"]
    found = [r for r in await jama_rows(cid, db.sites.distinct("id", {"company_id": cid}), DAY) if r["source_id"] == pid]
    return (found[0]["amount"], found[0]["forfeited"]) if found else "gone"


def vouchers(m, ids):
    return {v["entry_id"]: (v["type"], maker_peek.names(m, v)) for v in m.vouchers if v["entry_id"] in ids}


async def life():
    out = {}
    cid, owner = token("ST7301")
    _, other = token("WA2606")
    site = "19d839b6-160b-4059-a39b-fbf5d0488528"
    bank = db.bank_accounts.find_one({"company_id": cid, "status": "active"}, {"id": 1})["id"]
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t", timeout=60) as c:
        e0 = await expense(c, owner)
        body = {"payment_date": DAY, "payment_type": "supplier", "site_id": site, "party_id": PARTY, "party_type": "government", "bank_account_id": bank,
                "amount": 10000, "reference_no": f"EMD-P6-{uuid.uuid4().hex[:6]}", "remarks": "Pocket 6 EMD test", "payment_purpose": "deposit", "deposit_kind": "emd",
                "expected_return_date": "2027-01-31"}
        r = await c.post("/api/payments", json=body, headers={**owner, **key()})
        pid = (r.json().get("payment") or r.json())["id"]
        e1 = await expense(c, owner)
        out["1 EMD given: saved, kharcha +10000"] = (r.status_code, round(e1 - e0, 2))
        rf = await c.post(f"/api/payments/{pid}/deposit-refund", json={"refund_date": DAY, "amount": 3000, "bank_account_id": bank, "remarks": "P6 wapas"}, headers={**owner, **key()})
        e2 = await expense(c, owner)
        out["2 wapas 3000: kharcha -3000, baaki 7000"] = (rf.status_code, round(e2 - e1, 2), rf.json()["position"]["left"])
        z = await c.post(f"/api/payments/{pid}/deposit-forfeit", json={"forfeit_date": DAY, "amount": 2000, "reason": "Department ne EMD zabt kiya"}, headers={**owner, **key()})
        e3 = await expense(c, owner)
        out["3 zabt 2000: kharcha same, baaki 5000, jama book"] = (z.status_code, round(e3 - e2, 2), z.json()["position"]["left"], await jama(pid))
        over = await c.post(f"/api/payments/{pid}/deposit-forfeit", json={"forfeit_date": DAY, "amount": 5001, "reason": "x"}, headers={**owner, **key()})
        early = await c.post(f"/api/payments/{pid}/deposit-forfeit", json={"forfeit_date": "2026-12-01", "amount": 1, "reason": "x"}, headers={**owner, **key()})
        blank = await c.post(f"/api/payments/{pid}/deposit-forfeit", json={"forfeit_date": DAY, "amount": 1, "reason": "  "}, headers={**owner, **key()})
        rev = await c.post(f"/api/payments/{pid}/reverse", json={"reason": "test reverse", "reversal_date": DAY}, headers={**owner, **key()})
        leak = await c.post(f"/api/payments/{pid}/deposit-forfeit", json={"forfeit_date": DAY, "amount": 1, "reason": "x"}, headers={**other, **key()})
        out["4 refused: over / before jama / no reason / reverse / other company"] = (over.status_code, early.status_code, blank.status_code, rev.status_code, leak.status_code)
        m = await maker_peek.maker()
        ids = {pid, rf.json()["refund"]["id"], z.json()["forfeit"]["id"]}
        out["5 Tally: given / wapas / zabt"] = sorted(vouchers(m, ids).values())
        out["5b Tally balanced"] = m.preview()["balanced"]
        u = await c.post(f"/api/payments/{pid}/deposit-forfeit/{z.json()['forfeit']['id']}/undo", json={"reason": "galti se likha"}, headers={**owner, **key()})
        again = await c.post(f"/api/payments/{pid}/deposit-forfeit/{z.json()['forfeit']['id']}/undo", json={"reason": "dobara"}, headers={**owner, **key()})
        m2 = await maker_peek.maker()
        out["6 zabt hataya: baaki 7000, undo twice 404, Tally zabt gone"] = (u.status_code, u.json()["position"]["left"], again.status_code,
                                                                          z.json()["forfeit"]["id"] in {v["entry_id"] for v in m2.vouchers})
        full = await c.post(f"/api/payments/{pid}/deposit-forfeit", json={"forfeit_date": DAY, "amount": 7000, "reason": "Poora zabt"}, headers={**owner, **key()})
        late = await c.post(f"/api/payments/{pid}/deposit-refund", json={"refund_date": DAY, "amount": 1, "bank_account_id": bank}, headers={**owner, **key()})
        e4 = await expense(c, owner)
        out["7 poora zabt: baaki 0, jama book gone, wapsi refused, kharcha = 7000 net"] = (full.status_code, full.json()["position"]["left"], await jama(pid),
                                                                                        late.status_code, round(e4 - e0, 2))
        from ca_book import tally_settings as ts
        real = ts.load

        async def per_party(cid_):
            return {**(await real(cid_)), "deposit_per_party": True}
        ts.load = per_party
        try:
            maker_peek.real_load = per_party
            m3 = await maker_peek.maker()
        finally:
            ts.load = real
            maker_peek.real_load = real
        out["8 switch on: per-department jama ledger"] = sorted({n for _, names in vouchers(m3, {pid}).values() for n, _ in names})
    return out


if __name__ == "__main__":
    for k, v in asyncio.run(life()).items():
        print(k, v)
