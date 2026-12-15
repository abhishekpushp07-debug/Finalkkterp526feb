"""Read-only: time the books and the owner's named heavy reports with real filters (in-process). argv: company phone."""
import asyncio
import json
import os
import sys
import time

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
from dotenv import load_dotenv  # noqa: E402

load_dotenv("/app/backend/.env")
import httpx  # noqa: E402

import server  # noqa: E402
from auth import create_access_token  # noqa: E402
from deps import raw_db  # noqa: E402

FY = {"date_from": "2026-04-01", "date_to": "2026-12-31"}
FY2 = {"from_date": "2026-04-01", "to_date": "2026-12-31"}


async def paths(cid: str) -> list:
    bank = await raw_db.bank_accounts.find_one({"company_id": cid}, {"_id": 0, "id": 1})
    wallet = await raw_db.roznamcha_wallets.find_one({"company_id": cid}, {"_id": 0, "id": 1})
    staff = await raw_db.staff.find_one({"company_id": cid}, {"_id": 0, "id": 1}) or {}
    site = await raw_db.sites.find_one({"company_id": cid}, {"_id": 0, "id": 1})
    return [
        ("audit-book", "/api/audit-book", FY), ("ca-book master", "/api/ca-book/reports", FY),
        ("cash-day-book", "/api/reports/cash-day-book", FY), ("bank-book", "/api/source-reports/bank-book", {**FY2, "bank_account_id": bank["id"]}),
        ("dues-advance-book", "/api/dues-advance-book", {}), ("tds-register", "/api/reports/tds-register", FY),
        ("site-cost book", "/api/source-reports/site-cost", {**FY2, "site_id": site["id"]}),
        ("wallet ledger", f"/api/roznamcha/ledger/{wallet['id']}", {}), ("staff ledger", f"/api/salary-v2/ledger/{staff.get('id', 'x')}", {}),
        ("bills register", "/api/detailed-reports/bills", {}), ("payments register", "/api/detailed-reports/payments", {}),
        ("receipts register", "/api/detailed-reports/receipts", {}), ("challans register", "/api/detailed-reports/challans", {}),
        ("roznamcha register", "/api/detailed-reports/roznamcha", {}), ("p2 deals register", "/api/detailed-reports/p2-deals", {}),
        ("labour contractor-report", "/api/labour-register/contractor-report", {}), ("labour entries", "/api/labour-register/entries", {}),
        ("labour month", "/api/labour-register/month", {}), ("subcontract report", "/api/labour-register/subcontracts/report", {}),
        ("p2 deal-summary", "/api/p2-reports/deal-summary", {}), ("p2 pending", "/api/p2-reports/pending", {}),
        ("p2 receipts", "/api/p2-reports/receipts", {}), ("p2 commission", "/api/p2-reports/commission-cost", {}),
        ("p2 party-statement", "/api/p2-reports/party-statement", {}),
        ("wallet balances", "/api/roznamcha-reports/wallet-balances", {}), ("wallet site-expenses", "/api/roznamcha-reports/site-expenses", {}),
        ("wallet pending", "/api/roznamcha-reports/pending-expenses", {}), ("wallet transfers", "/api/roznamcha-reports/transfers-summary", {}),
        ("current status", "/api/dashboard/company-report/current_status_v1", {}), ("insights detailed", "/api/simple-reports/company/detailed-analysis", {}),
        ("total party dues", "/api/simple-reports/company/total-party-dues", {}), ("site trade dues", "/api/simple-reports/sites/due-snapshot", {"date_to": "2026-12-31"}),
        ("money summary", "/api/simple-reports/company/money-summary", FY), ("sites money snapshot", "/api/simple-reports/sites/money-snapshot", {}),
        ("outstanding payables", "/api/outstanding/payables", {}), ("checking pending", "/api/checking/pending", {}),
        ("inventory valuation", "/api/inventory-reports/valuation", {}), ("real stock", "/api/wp-reports/real-stock-status", {}),
        ("universal options", "/api/universal-report/options", {}), ("dashboard widgets", "/api/dashboard/stats", {}),
    ]


async def main() -> None:
    code, phone = sys.argv[1], sys.argv[2]
    cid = (await raw_db.companies.find_one({"code": code}, {"_id": 0, "id": 1}))["id"]
    u = await raw_db.users.find_one({"company_id": cid, "phone": phone}, {"_id": 0})
    h = {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": cid, "pv": u.get("pin_version", 0)})}
    out = []
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=300) as c:
        for label, path, params in await paths(cid):
            best = None
            for _ in range(2):
                start = time.monotonic()
                r = await c.get(path, headers=h, params=params)
                ms = round((time.monotonic() - start) * 1000)
                best = ms if best is None else min(best, ms)
            out.append({"label": label, "path": path, "ms": best, "status": r.status_code, "kb": round(len(r.content) / 1024)})
            print(f"{best:>6} {r.status_code} {out[-1]['kb']:>6}KB {label}", flush=True)
    json.dump(out, open(f"/tmp/judge_books_{code}.json", "w"), indent=1)


asyncio.run(main())
