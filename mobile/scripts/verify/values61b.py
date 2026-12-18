"""Phase 61b (test-side, read-only, LIVE preview): compare drawn values with the website's answer for the 7 Site + To
reports and 5 that got Site back. Each report is checked twice: with Site = one site (S1 Site) and with Site = all
(no site). The answer used is the exact one the app asked for; every value of its first page must be on screen.
Uses one quick-PIN sign-in as the ST7301 Owner. Writes /tmp/p61/values61b.json.
"""
import asyncio
import json
import os
import sys
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(__file__))
from core import Session  # noqa: E402
from harness import HARVEST, compare, expect, norm  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

IDS = ["full.operations.approval-workflow", "full.operations.document-aging", "full.projects.overview",
       "full.projects.material-consumption-vs-budget", "full.parties.credit-analysis", "full.projects.progress-tracking",
       "full.projects.daily-progress",
       "full.projects.site-performance", "full.projects.cost-analysis", "full.parties.supplier-analysis",
       "full.financial.bank-reconciliation", "full.parties.labour-contractor-analysis"]
IDS = sys.argv[1:] or IDS
OUT = {}


async def one(s, rid, p):
    await s.nav("/home", 1200)
    mark = len(s.sent), len(s.got)
    await s.nav(f"/report/{rid}" + (f"?p={quote(json.dumps(p, separators=(',', ':')))}" if p else ""), 1500)
    asked = None
    for _ in range(120):
        asked = next((x for _, x in s.sent[mark[0]:] if x.startswith(f"/reports/{rid}")), None)
        if asked:
            break
        await asyncio.sleep(0.25)
    st, body = await s.answer(asked, mark[1]) if asked else (None, None)
    if st != 200:
        return {"asked": asked, "status": st, "values": 0, "bad": ["no answer"]}
    await s.page.wait_for_timeout(1500)
    h = await s.page.evaluate(HARVEST, 300)
    exp, skipped = expect(body["blocks"], "b")
    n, bad = compare(exp, h["got"])
    n += 1
    if norm(h["got"].get("report-title")) != norm(body.get("title") or body["report"]["name"]):
        bad.append({"tid": "report-title", "want": body.get("title"), "got": h["got"].get("report-title")})
    return {"asked": asked, "status": st, "values": n, "bad": bad[:5], "differ": len(bad), "skipped": skipped,
            "applied_site": (body.get("applied") or {}).get("site")}


async def main():
    async with async_playwright() as pw:
        s = Session("owner")
        await s.start(pw)
        await s.enter()
        sites = s.api("/lists/sites?limit=50")[1]["items"]
        sid = next(x["id"] for x in sites if x["name"] == "S1 Site")
        T = D = 0
        for rid in IDS:
            for label, p in (("one-site", {"site": [sid]}), ("all-sites", {})):
                r = await one(s, rid, p)
                OUT[f"{rid} {label}"] = r
                T += r["values"]
                D += r.get("differ", 1)
                print(("PASS " if r.get("differ") == 0 else "FAIL ") + f"{rid} {label}: {r['values']} values, {r.get('differ')} differ; asked {r['asked']}"
                      + (f"; {r['bad'][:2]}" if r.get("differ") else ""), flush=True)
                json.dump(OUT, open("/tmp/p61/values61b.json", "w"), indent=1, default=str)
        print(f"TOTAL {T} values compared, {D} differ")
        await s.stop()


asyncio.run(main())
