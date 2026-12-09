"""Plan 10 Dec pocket 5 (read only): the same money rule gives the same number on every screen, for every company.
Company Analysis / Dashboard insights (one engine) vs Total Expense report vs Net Profit report vs Dues & Advance Book vs Jama Book vs Party ledger.
Prints company codes and amounts only (no names / phones)."""
import asyncio
import os
import sys

sys.path.insert(0, "/app/backend/tests/loadtest")
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import fixture  # noqa: E402

db = fixture.mongo()
import httpx  # noqa: E402
from auth import create_access_token  # noqa: E402
from server import app  # noqa: E402

from control_sources import today_ist  # noqa: E402

TODAY = today_ist()   # Dues (Analysis) is always 'beginning to today', so the period ends today
PERIODS = (("2026-04-01", TODAY), (TODAY[:8] + "01", TODAY))


def r2(v):
    return round(float(v or 0), 2)


def closing(ledger):
    for key in ("closing_balance", "closing", "balance"):
        for box in (ledger, ledger.get("summary") or {}, ledger.get("totals") or {}):
            if isinstance(box.get(key), (int, float)):
                return box[key]
    return None


async def one(cl, h, start, end):
    q = {"date_from": start, "date_to": end}
    da = (await cl.get("/api/simple-reports/company/detailed-analysis", params={**q, "include_office": "true"}, headers=h)).json()
    k = {x.get("drilldown_type"): x for x in da["kpis"] if x.get("drilldown_type")}
    te = (await cl.get("/api/detailed-reports/total-expense", params=q, headers=h)).json()["summary"]
    np_ = (await cl.get("/api/simple-reports/company/net-profit", params=q, headers=h)).json()["sections"]["summary"]
    book = (await cl.get("/api/dues-advance-book", params=q, headers=h)).json()
    jama = (await cl.get("/api/simple-reports/company/partb-drilldown", params={"field": "jama_outstanding", **q}, headers=h)).json()
    rows = sorted((p for t in book["types"] for p in t["parties"]), key=lambda p: -abs(p.get("balance") or 0))[:3]
    ledgers = []
    for p in rows:
        lg = (await cl.get(f"/api/ledgers/{p['id']}", params={"from_date": start, "to_date": end, "page_size": 1}, headers=h)).json()
        ledgers.append((r2(-(p.get("balance") or 0)), r2(closing(lg)) if closing(lg) is not None else None))   # book: minus = we owe; ledger: plus = we owe
    return {
        "kharcha (Analysis = Total Expense = Net Profit)": (r2(k["cost_total_expense"]["value"]), r2(te["total_expense"]), r2(np_["total_cost"])),
        "munafa (Analysis = Net Profit)": (r2(k["profit_net"]["value"]), r2(np_["net_profit"])),
        "dues (Analysis = Dues Book)": (r2(k["total_party_dues"]["value"]), r2(book["summary"]["dues"])),
        "jama (Dues Book = Jama Book)": (r2(book["summary"].get("jama")), r2(sum(x.get("amount") or 0 for x in jama.get("rows", [])))),
        "party balance (Dues Book = Ledger)": ledgers,
        "Checking split (checked + unchecked = kharcha)": (r2(te["total_expense"]), r2((te.get("checked_amount") or 0) + (te.get("unchecked_amount") or 0))),
    }


def same(v):
    if isinstance(v, list):
        return all(a == b for a, b in v if b is not None)
    return len(set(v)) == 1


async def main():
    bad = []
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t", timeout=180) as cl:
        for c in db.companies.find({"is_deleted": {"$ne": True}}, {"id": 1, "code": 1}).sort("code", 1):
            u = db.users.find_one({"company_id": c["id"], "is_owner": True})
            if not u:
                continue
            h = {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": c["id"], "pv": u.get("pin_version", 0)})}
            for start, end in PERIODS:
                try:
                    got = await one(cl, h, start, end)
                except Exception as error:   # noqa: BLE001
                    print(c["code"], start, end, "ERROR", type(error).__name__, str(error)[:120])
                    bad.append((c["code"], start, "error"))
                    continue
                for name, v in got.items():
                    ok = same(v)
                    if not ok:
                        bad.append((c["code"], start, name))
                    print(c["code"], start, end, "OK " if ok else "DIFF", name, v)
    print("DIFFERENCES", len(bad), bad)


if __name__ == "__main__":
    asyncio.run(main())
