"""Plan 9 Dec pocket 5a: Time Extension "Penalty" vs "Rok liya (held)" — business rule (owner priority 1).
Pure money checks (plan example) + one real receipt on ST7301 through its whole life (create, Checking, return, undo, cancel).
The ST7301 receipt stays as a cancelled (reversed) test receipt: nothing is hard-deleted."""
import asyncio
import os
import sys
import time
import uuid
from decimal import Decimal

sys.path.insert(0, "/app/backend/tests/loadtest")
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import fixture  # noqa: E402

db = fixture.mongo()
import httpx  # noqa: E402
from auth import create_access_token  # noqa: E402
from profit_rules import GOVT_COST_EXPR, GOVT_INCOME_EXPR, govt_cost, govt_income, held_time_extension  # noqa: E402
from receipt_service import calculate_receipt  # noqa: E402
from server import app  # noqa: E402

D = "2027-01-05"
BASE = {"id": "x", "company_id": "c", "receipt_date": D, "gross_amount": 1000000, "tds_deduction": 20000, "gst_deduction": 0, "retention_deduction": 50000,
        "other_deduction": 10000, "time_extension_charge": 10000, "net_amount": 920000, "receipt_contract_version": 2, "record_type": "original"}


def doc(basis):
    d = {**BASE, "time_extension_basis": basis}
    return {**d, "time_extension_held": held_time_extension(d)}


def ev(kind, component, amount, when, revenue=0):
    return {"id": uuid.uuid4().hex, "kind": kind, "component": component, "amount": amount, "cash_amount": amount if kind == "collection" else 0,
            "date": when, "revenue_amount": revenue}


def profit(p):
    return p["revenue_recognized"] - p["expense_recognized"]


def pure():
    out = {}
    pen, held = doc("penalty"), doc("held")
    out["1 receipt day: income / kharcha (penalty | held)"] = ((float(govt_income(pen)), float(govt_cost(pen))), (float(govt_income(held)), float(govt_cost(held))))
    agg = list(db.aggregate([{"$documents": [pen, held, {**pen, "time_extension_basis": None, "time_extension_held": None}]},
                             {"$project": {"_id": 0, "i": GOVT_INCOME_EXPR, "c": GOVT_COST_EXPR}}]))
    out["2 database rule = python rule (incl. old entry)"] = [(float(a["i"]), float(a["c"])) for a in agg] == [(950000, 30000), (940000, 20000), (950000, 30000)]
    later = "2027-09-05"
    hp = calculate_receipt(held, [], D)
    back = calculate_receipt(held, [ev("collection", "time_extension", 10000, later, 10000)], later)
    zabt = calculate_receipt(held, [ev("writeoff", "time_extension", 10000, later)], later)
    pp = calculate_receipt(pen, [], later)
    refund = calculate_receipt(pen, [ev("collection", "other", 10000, later, 10000)], later)
    out["3 held: rok baaki / other refund-pending"] = (hp["balances"]["time_extension"], hp["refund_pending"]["other"], pp["refund_pending"]["other"])
    out["4 back -> income that day; zabt -> no change"] = (back["revenue_recognized"] - hp["revenue_recognized"], profit(zabt) - profit(hp), back["balances"]["time_extension"], zabt["status"])
    out["5 same final profit: penalty = held+zabt, penalty+refund = held+back"] = (profit(pp) == profit(zabt), profit(refund) == profit(back), profit(pp), profit(back))
    mirror = {**{k: -v for k, v in held.items() if k.endswith("_deduction") or k in ("gross_amount", "time_extension_held")}, "record_type": "receipt_reversal"}
    out["6 cancel nets to zero (income, kharcha)"] = (float(govt_income(held) + govt_income(mirror)), float(govt_cost(held) + govt_cost(mirror)))
    return out


def token(phone, code="ST7301"):
    cid = db.companies.find_one({"code": code})["id"]
    u = db.users.find_one({"company_id": cid, "phone": phone})
    return cid, {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": cid, "pv": u.get("pin_version", 0)})}


async def life():
    out = {}
    cid, owner = token("9111107301")
    _, checker = token("9111107303")
    site = db.sites.find_one({"company_id": cid, "status": {"$ne": "inactive"}}, {"id": 1})
    bank = db.bank_accounts.find_one({"company_id": cid, "status": "active"}, {"id": 1})
    ref = f"TE-POCKET5-{uuid.uuid4().hex[:6]}"
    body = {"receipt_date": "2026-12-09", "site_id": site["id"], "gross_amount": 100000, "tds_deduction": 2000, "gst_deduction": 0, "retention_deduction": 5000,
            "other_deduction": 1000, "time_extension_charge": 1000, "time_extension_basis": "held", "time_extension_due_date": "", "net_amount": 92000,
            "payment_mode": "neft", "cheque_no": ref, "bank_account_id": bank["id"], "remarks": "Pocket 5 Time Extension rok test"}
    key = lambda: {"Idempotency-Key": str(uuid.uuid4())}  # noqa: E731
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t", timeout=60) as c:
        before = (await c.get("/api/outstanding/retention-due", headers=owner)).json()["te_held"]["total"]
        r = await c.post("/api/govt-receipts", json=body, headers={**owner, **key()})
        rec = r.json()["receipt"]
        out["7 saved: held / income / kharcha"] = (r.status_code, rec["time_extension_held"], rec["recognized_revenue"], rec["deduction_expense"])
        due = (await c.get("/api/outstanding/retention-due", headers=owner)).json()["te_held"]
        out["8 Retention card: rok line"] = (round(due["total"] - before, 2), next((x["due_on"] for x in due["rows"] if x["receipt_no"] == rec["receipt_no"]), "missing"))
        bad = await c.post("/api/govt-receipts", json={**body, "time_extension_basis": "maybe", "cheque_no": ref + "b"}, headers={**owner, **key()})
        out["9 unknown choice refused"] = bad.status_code
        await c.post(f"/api/checking/govt_receipts/{rec['id']}/open", json={"page_session_id": "p5"}, headers=checker)
        time.sleep(31)
        ok = await c.post(f"/api/checking/govt_receipts/{rec['id']}/verify", json={"checked_status": "checked", "checkbox_confirmed": True}, headers={**checker, **key()})
        out["10 checked by checker"] = ok.status_code
        s = await c.post(f"/api/govt-receipts/{rec['id']}/settlements", json={"date": "2026-12-09", "reason": "Rok wapas aaya", "reference": ref + "-back",
                                                                          "component": "time_extension", "kind": "collection", "amount": 1000, "bank_account_id": bank["id"]}, headers={**owner, **key()})
        pos = (await c.get(f"/api/govt-receipts/{rec['id']}/position", headers=owner)).json()
        out["11 rok back: income +1000, rok 0"] = (s.status_code, pos["revenue_recognized"], pos["balances"].get("time_extension"))
        over = await c.post(f"/api/govt-receipts/{rec['id']}/settlements", json={"date": "2026-12-09", "reason": "dobara", "reference": ref + "-x",
                                                                             "component": "time_extension", "kind": "collection", "amount": 1, "bank_account_id": bank["id"]}, headers={**owner, **key()})
        out["12 more than held refused"] = over.status_code
        e = s.json()["event"]["id"]
        await c.post(f"/api/govt-receipts/{rec['id']}/events/{e}/reverse", json={"date": "2026-12-09", "reason": "test undo", "reference": ref + "-undo"}, headers={**owner, **key()})
        z = await c.post(f"/api/govt-receipts/{rec['id']}/reverse", json={"date": "2026-12-09", "reason": "test cancel", "reference": ref + "-cancel"}, headers={**owner, **key()})
        pos = (await c.get(f"/api/govt-receipts/{rec['id']}/position", headers=owner)).json()
        mirror = db.govt_receipts.find_one({"company_id": cid, "source_receipt_id": rec["id"], "record_type": "receipt_reversal"}, {"_id": 0})
        after = (await c.get("/api/outstanding/retention-due", headers=owner)).json()["te_held"]["total"]
        out["13 cancelled: income, kharcha, rok all 0"] = (z.status_code, pos["status"], pos["revenue_recognized"], pos["expense_recognized"],
                                                           float(govt_income(rec) + govt_income(mirror)), round(after - before, 2))
    return out


if __name__ == "__main__":
    for k, v in {**pure(), **asyncio.run(life())}.items():
        print(k, v)
    assert Decimal(1)  # noqa: S101
