"""Phase 77 REQ-1204 badge (test-side, read-only, live phone): the Filters badge counts what the owner changed in the panel
(a link's own params are the screen's starting point, so phone77's link opens show no badge). For a sample of reports,
type / toggle one filter in the panel, Apply, and check: badge = 1, the chip = the website's "Label: text", the asked
params, and the answer = the website's at that moment.
usage: N=24 python3 scripts/p77/badge77.py  → /tmp/p77/badge.jsonl
"""
import asyncio
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from phone77 import Session, async_playwright, asked, chip_text, data, now, query, want_chip  # noqa: E402


def sample(n):
    lines = [json.loads(x) for fn in sorted(glob.glob("/tmp/p77/web-ST7301-*.jsonl")) for x in open(fn)]
    out, seen = [], set()
    for kind in ("flag", "number", "text") * n:
        for ln in lines:
            f = next((f for f in ln["filters"] if f["kind"] == kind and f["tried"] and not f["tried"][0]["same"] and not f["gate"]), None)
            if f and ln["key"] not in seen and ln["key"].startswith("main:"):
                seen.add(ln["key"])
                out.append((ln["key"][5:], f))
                break
    return out[:n]


async def one(s, rid, f):
    since = len(s.got)
    await s.nav("/all-reports", 250)
    await s.nav(f"/report/{rid}", 400)
    await asked(s, rid, since, 30)
    await s.tap("report-filters")
    await s.vis("filter-panel", 6000)
    v = f["tried"][0]["value"]
    if f["kind"] == "flag":
        await s.tap(f"filter-{f['key']}")
    else:
        await s.page.locator(f'[data-testid="filter-{f["key"]}"]:visible').first.fill(str(v))
    since = len(s.got)
    await s.tap("filter-apply")
    got, st, body = await asked(s, rid, since, 40)
    await s.page.wait_for_timeout(800)
    badge = s.page.locator('[data-testid="report-filters-badge"]:visible')
    badge = (await badge.first.inner_text()).strip() if await badge.count() else None
    web = now(f"/reports/{rid}?{query(got or {})}")
    chip, want = await chip_text(s, f["key"]), want_chip(body, f["key"])
    return {"report": rid, "key": f["key"], "kind": f["kind"], "value": v, "asked": got, "status": st, "badge": badge,
            "badge_ok": badge == "1", "chip": chip, "chip_ok": want is None or chip == want, "asked_ok": (got or {}).get(f["key"]) == str(v),
            "same_as_web": st == 200 and data({"body": body}) == data(web)}


async def main():
    out = open("/tmp/p77/badge.jsonl", "a")
    async with async_playwright() as pw:
        s = await Session("owner").start(pw)
        s.allow = [r"/sign-out"]
        await s.enter()
        for rid, f in sample(int(os.environ.get("N", "24"))):
            try:
                row = await one(s, rid, f)
            except Exception as e:  # noqa: BLE001
                row = {"report": rid, "key": f["key"], "error": str(e)[:160]}
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
            out.flush()
            print(rid, f["key"], row.get("badge"), row.get("chip_ok"), row.get("asked_ok"), row.get("same_as_web"), row.get("error", ""), flush=True)
        if os.environ.get("SIGNOUT") == "1":
            await s.sign_out()
        print("WRITES", [x for x in s.sent if x[0] not in ("GET", "OPTIONS")], "BLOCKED", s.blocked, flush=True)
        await s.stop()


asyncio.run(main())
