"""Batch2 · Sites step · read-only inventory of FU1750 site-level native sources + current Q06/E02 output."""
import asyncio
import json
import sys
from collections import Counter, defaultdict

sys.path.insert(0, '/app/backend/tests')
sys.path.insert(0, '/app/tests/batch2')
from auth_session_helper import login_session, BASE_URL  # noqa: E402
from dbq import db  # noqa: E402

COLLS = {"bills": "bill_date", "payments": "payment_date", "expenses": "expense_date", "govt_receipts": "receipt_date",
         "other_income": "income_date", "roznamcha_expenses": "entry_date", "loans_v2": "start_date", "p2_deals": "deal_date",
         "fd_master": "start_date", "bg_master": "issue_date", "staff_advances": "advance_date", "opening_balances": "effective_date",
         "salary_slips": "month", "fd_cash_movements": "movement_date", "bg_expenses": "expense_date", "challans": "challan_date"}


async def inventory():
    c = await db.companies.find_one({"code": "FU1750"}, {"_id": 0, "id": 1})
    cid = c["id"]
    sites = await db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1, "status": 1}).to_list(None)
    names = {s["id"]: s["name"] for s in sites}
    out = {"sites": sites}
    for coll, field in COLLS.items():
        rows = await db[coll].find({"company_id": cid}, {"_id": 0}).to_list(None)
        by = Counter(names.get(r.get("site_id"), r.get("site_id") or "NO_SITE") for r in rows)
        dates = sorted(str(r.get(field) or "") for r in rows if r.get(field))
        out[coll] = {"count": len(rows), "by_site": dict(by), "first": dates[0] if dates else None, "last": dates[-1] if dates else None,
                     "keys": sorted({k for r in rows[:50] for k in r})[:60]}
    return cid, out


if __name__ == "__main__":
    cid, inv = asyncio.run(inventory())
    print(json.dumps(inv, indent=1, default=str)[:9000])
    s = login_session("FU1750", "9017532522")
    for name, ep in (("Q06", "/api/simple-reports/sites/money-snapshot"), ("E02", "/api/expense-reports/by-site")):
        r = s.get(f"{BASE_URL}{ep}", params={"date_from": "2026-01-01", "date_to": "2026-11-14"}, timeout=120)
        j = r.json()
        print(name, r.status_code, json.dumps({k: (v if k not in ("sections",) else {kk: (vv if not isinstance(vv, list) else f"list{len(vv)}") for kk, vv in v.items()}) for k, v in j.items() if k not in ("data", "by_site")}, default=str)[:2500])
        if name == "E02":
            print(json.dumps(j.get("by_site"), default=str)[:2000])
