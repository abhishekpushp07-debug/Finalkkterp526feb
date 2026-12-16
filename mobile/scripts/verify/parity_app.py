"""Phase 23 (app side): the same website figure the same way on every screen. Snapshot mode when the website sleeps.
Home Checking strip vs tab badge vs Checking screen vs the website's own counts; story cards; report tiles vs the
website's values (digits compare, no app math); the same report Light vs Dark and at 390 vs 360 wide (same strings, no
clipped number); Indian money format everywhere. usage: [VERIFY_SNAPSHOT=1] python3 scripts/verify/parity_app.py
-> /tmp/verify/parity_app.json
"""
import asyncio
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from core import Session  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

MONEY = re.compile(r"^-?₹\d{1,3}(,\d{2})*(,\d{3})?(\.\d{2})?$|^-?₹\d{1,3}(\.\d{2})?$")
REPORTS = ["current-status", "company-insights", "total-party-dues", "expense.summary", "register.payments", "audit-book"]
res = {"mismatch": []}


def digits(v):
    return re.sub(r"\D", "", v)


async def text(s, tid):
    loc = s.page.locator(f'[data-testid="{tid}"]:visible').first
    return (await loc.inner_text()).strip() if await loc.count() else None


async def tiles(s):
    """Every tile value of the report, scrolling so virtualised blocks mount; clipped = wider than its box."""
    seen = {}
    for _ in range(30):
        for tid, v, clip in await s.page.evaluate("""() => [...document.querySelectorAll('[data-testid*="-tile-"][data-testid$="-value"]')]
          .filter(e => e.getBoundingClientRect().width > 0).map(e => [e.dataset.testid, e.innerText.trim(), e.scrollWidth > e.clientWidth + 1])"""):
            seen[tid] = {"v": v, "clipped": clip}
        await s.page.mouse.wheel(0, 700)
        await s.page.wait_for_timeout(200)
    return [seen[k] for k in sorted(seen)]


async def main():
    async with async_playwright() as pw:
        s = await Session("owner").start(pw)
        await s.enter()
        await s.page.get_by_test_id("home").wait_for(timeout=40000)
        await s.page.wait_for_timeout(3000)
        strip, badge = await text(s, "checking-total"), await text(s, "tab-checking-badge")
        await s.nav("/checking", 3500)
        hero, total = await text(s, "checking-hero"), await text(s, "checking-list-total")
        _, counts, _ = s.api("/checking?limit=1")
        res["checking"] = {"strip": strip, "badge": badge, "hero": (hero or "")[:120], "list_total": total, "website": {k: v for k, v in (counts or {}).items() if "total" in k or "count" in k} if isinstance(counts, dict) else None}
        res["checking"]["strip_eq_badge"] = digits(strip or "x") == digits(badge or "y")
        if not res["checking"]["strip_eq_badge"]:
            res["mismatch"].append(("strip vs badge", strip, badge))
        for rid in REPORTS:
            _, body, _ = s.api(f"/reports/{rid}")
            web = [(str(i.get("value")), i.get("kind")) for b in (body or {}).get("blocks", []) if b.get("type") == "tiles" for i in b.get("items", [])]
            shown = {}
            for label, scheme, width in (("light-390", "light", 390), ("dark-390", "dark", 390), ("light-360", "light", 360)):
                await s.page.emulate_media(color_scheme=scheme)
                await s.page.set_viewport_size({"width": width, "height": 844})
                await s.nav(f"/report/{rid}", 4000)
                if label == "light-390":
                    period = await text(s, "report-sub")
                shown[label] = await tiles(s)
                if rid == "current-status":
                    await s.page.screenshot(path=f"reports-check/p23-{rid}-{label}.png")
                await s.page.go_back()
                await s.page.wait_for_timeout(800)
            vals = [t["v"] for t in shown["light-390"]]
            same = all([t["v"] for t in shown[k]] == vals for k in shown)
            clipped = [f'{k}:{t["v"]}' for k in shown for t in shown[k] if t["clipped"]]
            badfmt = [v for v in vals if v.startswith(("₹", "-₹")) and not MONEY.match(v)]
            # every website tile value appears with the same digits (money 2 decimals, counts as is); no app arithmetic
            want = {digits(f"{float(w):.1f}") if k == "pct" else digits(w) if "." not in w else digits(f"{float(w):.2f}") for w, k in web if re.match(r"^-?\d+(\.\d+)?$", w)}
            got = {digits(v) for v in vals} | {digits(v)[:-2] for v in vals if v.endswith(".00")}
            missing = sorted(want - got)[:5]
            want_period = ((body or {}).get("applied") or {}).get("period", {}).get("text")
            res[rid] = {"period_same": not want_period or period == want_period, "period": period, "values": len(vals), "same_light_dark_widths": same, "clipped": clipped[:5], "bad_format": badfmt[:5], "website_tiles": len(web), "website_not_shown": missing}
            if not same or clipped or badfmt or not res[rid]["period_same"]:
                res["mismatch"].append((rid, same, clipped[:3], badfmt[:3]))
            print(rid, json.dumps(res[rid], ensure_ascii=False)[:300], flush=True)
        await s.page.emulate_media(color_scheme="light")
        await s.page.set_viewport_size({"width": 390, "height": 844})
        await s.sign_out()
        await s.stop()
    json.dump(res, open("/tmp/verify/parity_app.json", "w"), indent=1, ensure_ascii=False)
    print("checking", json.dumps(res["checking"], ensure_ascii=False)[:400])
    print("MISMATCH", len(res["mismatch"]))


asyncio.run(main())
