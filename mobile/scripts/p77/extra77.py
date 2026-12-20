"""Phase 77 REQ-1205 / JRN-1202 / JRN-1203 (test-side, read-only, live phone): 2 sites on 5 Site reports, the period
choices Month / Calendar Year / FY plus a custom range on 5 dated reports, every choice-first gate, As-on and Project Overview
panels. Each case goes through phone77.pair (asked params, answer = website's at that moment, first page drawn, chip).
usage: python3 scripts/p77/extra77.py  → /tmp/p77/extra.jsonl
"""
import asyncio
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from phone77 import Session, async_playwright, pair, panel  # noqa: E402
from web77 import get  # noqa: E402

SITES = ["full.projects.site-performance", "register.bills", "register.payments", "stock-ledger", "full.projects.cost-analysis"]
DATED = ["full.financial.bills-analysis", "full.projects.site-performance", "full.financial.cash-flow", "tax-summary", "full.parties.supplier-analysis"]
PRESETS = [{"period": "month"}, {"period": "year"}, {"period": "fy"}, {"date_from": "2026-12-01", "date_to": "2026-12-15"}]
PANELS = ["full.projects.overview", "full.projects.progress-tracking", "full.parties.credit-analysis", "salary.payment-status", "full.operations.document-aging"]


def cases(reps):
    two = ",".join(x["id"] for x in get("/lists/sites?search=&limit=50")["body"]["items"][:2])
    out = []
    for rid in SITES:
        key = next(f["key"] for f in reps[rid]["filters"] if f["key"] in ("site", "sites") and not f["hidden"])
        out.append(("2 sites", rid, {"key": key, "kind": "multi"}, {"value": two, "params": {key: two}}))
    for rid in DATED:
        for p in PRESETS:
            k = next(iter(p))
            out.append(("period " + (p.get("period") or "custom"), rid, {"key": k, "kind": "choice" if k == "period" else "date"}, {"value": p[k], "params": p}))
    return out


async def main():
    out = open("/tmp/p77/extra.jsonl", "a")
    async with async_playwright() as pw:
        s = await Session("owner").start(pw)
        s.allow = [r"/sign-out"]
        await s.enter()
        _, cat, _ = s.api("/catalog")
        mains = [r for g in cat["groups"] for r in g["reports"] if not r.get("level_of")]
        reps = {r["id"]: r for r in mains} | {v["id"]: v for r in mains for v in (r.get("dikhao") or [])}
        listed = {r["id"] for g in cat["groups"] for r in g["reports"]}
        for what, rid, f, t in cases(reps):
            row = {"case": what, **await pair(s, rid, f, t, listed)}
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
            out.flush()
            print(what, rid, row.get("match"), row.get("chip"), flush=True)
        for rid in PANELS:
            row = {"case": "panel", "report": rid, **await panel(s, reps[rid]), "want": [f["key"] for f in reps[rid]["filters"] if not f["hidden"]]}
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
            print("panel", rid, row.get("panel"), flush=True)
        print("WRITES", [x for x in s.sent if x[0] not in ("GET", "OPTIONS")], "BLOCKED", s.blocked, flush=True)
        await s.stop()


asyncio.run(main())
