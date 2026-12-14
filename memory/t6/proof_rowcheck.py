"""Row-check proof (read-only, in-process, ST7301 owner): the phone's lines are tampered on purpose and Check must notice.
SWAP 1<->4 = money of the 1st and 4th line swapped (totals stay the same: only the line check can catch it);
LINE 2 = the 2nd line changed (skipped by design: 1st, 4th, 7th … and last are checked); FOOTER = a footer total +1."""
import asyncio
import os
import sys

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
from dotenv import load_dotenv  # noqa: E402

load_dotenv("/app/backend/.env")
import httpx  # noqa: E402

import server  # noqa: E402
from auth import create_access_token  # noqa: E402
from deps import raw_db  # noqa: E402
from owner_app import registry, webshape  # noqa: E402

KEEP = ("expense.top-expenses", "full.financial.bills-analysis", "quick.company.money-summary", "inventory.transfers")
real = webshape.blocks


def money_key(block: dict, *rows: int) -> str | None:
    lines = block.get("rows") or []
    return next((c["key"] for c in block["columns"] if len(lines) > max(rows) and all(webshape.num(lines[i].get(c["key"])) and lines[i][c["key"]] for i in rows)
                 and lines[rows[0]][c["key"]] != lines[rows[1]][c["key"]]), None) if len(rows) > 1 else \
        next((c["key"] for c in block["columns"] if len(lines) > rows[0] and webshape.num(lines[rows[0]].get(c["key"])) and lines[rows[0]][c["key"]]), None)


def tamper(kind: str):
    def blocks(ask, data, salary_code=None):
        out = real(ask, data, salary_code)
        table = next((x for x in out if x and x.get("type") == "table" and len(x.get("rows") or []) >= 4), None)
        if not table:
            return out
        if kind == "swap" and (key := money_key(table, 0, 3)):
            a, b = table["rows"][0], table["rows"][3]
            a[key], b[key] = b[key], a[key]
        if kind == "line2" and (key := money_key(table, 1)):
            table["rows"][1][key] += 1000
        if kind == "footer" and table.get("total"):
            key = next((k for k, v in table["total"].items() if webshape.num(v)), None)
            if key:
                table["total"][key] += 1
        return out
    return blocks


async def run(label: str, fn) -> None:
    webshape.blocks = fn
    cid = (await raw_db.companies.find_one({"code": "ST7301"}, {"_id": 0, "id": 1}))["id"]
    u = await raw_db.users.find_one({"company_id": cid, "phone": "9111107301"}, {"_id": 0})
    h = {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": cid, "pv": u.get("pin_version", 0)})}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=600) as c:
        d = (await c.get("/api/owner-app/v1/check", headers=h)).json()
    print(label, "overall ok", d["ok"])
    for r in d["reports"]:
        bad = [x for x in r["checks"] if not x["ok"]]
        print("  ", r["report"]["id"], "ok", r["ok"], "| failing:", [(x["name"][:60], x["left"], x["right"], x["note"][:140]) for x in bad][:2])


async def main() -> None:
    registry.REPORTS = {k: v for k, v in registry.REPORTS.items() if k in KEEP}
    await run("UNTOUCHED", real)
    await run("SWAP 1<->4", tamper("swap"))
    await run("LINE 2", tamper("line2"))
    await run("FOOTER", tamper("footer"))


asyncio.run(main())
