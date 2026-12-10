"""R-BUG-271: the Net Profit drilldown adds up to the Net Profit card, the company's own Other Income (no site) being a company row.
Read only (ST7301 with company income, WA2606)."""
import asyncio
import os
import sys

sys.path.insert(0, "/app/backend/tests/loadtest")
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import maker_peek  # noqa: E402

db = maker_peek.sync
import httpx  # noqa: E402
from auth import create_access_token  # noqa: E402
from server import app  # noqa: E402


async def main():
    out = {}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t", timeout=180) as cl:
        for code in ("ST7301", "WA2606"):
            c = db.companies.find_one({"code": code})
            u = db.users.find_one({"company_id": c["id"], "is_owner": True})
            h = {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": c["id"], "pv": u.get("pin_version", 0)})}
            for kind in ("profit_net", "profit_gross"):
                d = (await cl.get("/api/simple-reports/kpi-drilldown", params={"type": kind}, headers=h)).json()
                card = d["grand_totals"][0]["value"]
                rows = round(sum(g["subtotals"]["profit"] for g in d["groups"]), 2)
                own = [r for g in d["groups"] if g["key"] == "company" for r in g["rows"] if "Company Other Income" in str(r.get("margin"))]
                out[f"{code} {kind}: card = rows / company income row"] = (card, rows, abs(card - rows) < 0.011, own[0]["other_income"] if own else None)
    return out


if __name__ == "__main__":
    for k, v in asyncio.run(main()).items():
        print(k, v)
