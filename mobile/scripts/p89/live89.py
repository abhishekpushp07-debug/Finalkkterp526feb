"""F-89 (test-side, live, reads only; core.Session blocks every non-GET): NC-25 "Shuru se – <to>" period text + NC-26 negative
Lender Statements tiles, in the app vs the website's own answer. usage: python3 scripts/p89/live89.py → /tmp/p89.json + shots
"""
import asyncio
import json
import os
import sys
from urllib.parse import quote

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "verify"))
from core import Session  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

SHOTS = os.path.join(os.path.dirname(__file__), "..", "..", "reports-check", "live89")
os.makedirs(SHOTS, exist_ok=True)
OUT = {}
START = {"date_from": "1900-01-01", "date_to": "2026-12-21"}


def body(got):
    return got[1] if isinstance(got, tuple) else got


async def page_of(s, rid, params, name):
    p = quote(json.dumps(params)) if params else ""
    await s.nav(f"/report/{rid}" + (f"?p={p}" if p else ""), 6000)
    await s.vis("report-period", 30000)
    loc = s.page.locator('[data-testid="report-period"]:visible').first
    text = await s.page.locator("body").inner_text()
    await s.page.screenshot(path=f"{SHOTS}/{name}.jpg", type="jpeg", quality=70)
    return {"period": (await loc.inner_text()) if await loc.count() else None, "has1900": "1900" in text, "text": text}


async def nc25(s):
    for rid, params in (("register.daily-kharch", START), ("bank-book", START), ("p2.commission-cost", START)):
        q = "&".join(f"{k}={v}" for k, v in params.items())
        api = body(s.api(f"/reports/{rid}?{q}")) or {}
        app = await page_of(s, rid, params, f"nc25-{rid}")
        OUT[rid] = {"api_period": (api.get("applied") or {}).get("period"), "app_period": app["period"], "app_has_1900": app["has1900"]}


async def nc26(s):
    api = body(s.api("/reports/lender-statements")) or {}
    tiles = next((b["items"] for b in api.get("blocks") or [] if b.get("type") == "tiles"), [])
    want = {t["label"]: t["value"] for t in tiles if t["label"] in ("Principal repaid", "Interest paid")}
    app = await page_of(s, "lender-statements", {}, "nc26-lender-statements")
    shown = {}
    for i in range(len(tiles)):
        lab = s.page.locator(f'[data-testid$="tile-{i}-label"]:visible').first
        val = s.page.locator(f'[data-testid$="tile-{i}-value"]:visible').first
        if await lab.count() and await val.count():
            shown[await lab.inner_text()] = [await val.inner_text(), await val.evaluate("e => getComputedStyle(e).color")]
    notes = [b.get("text") for b in api.get("blocks") or [] if b.get("type") in ("note", "text")]
    OUT["lender-statements"] = {"api": want, "app_tiles": shown, "notes": notes, "app_has_minus_note": "Minus = paid off" in app["text"], "period": app["period"]}


async def main():
    async with async_playwright() as pw:
        for role, step in (("owner", nc25), ("WA2606", nc26)):
            s = await Session(role).start(pw)
            await s.enter()
            try:
                await step(s)
            except Exception as e:  # noqa: BLE001
                OUT.setdefault("errors", []).append(f"{role}: {str(e)[:200]}")
            OUT.setdefault("writes", []).extend([w for w in s.sent if w[0] not in ("GET", "OPTIONS")])
            await s.stop()
    json.dump(OUT, open("/tmp/p89.json", "w"), indent=1, ensure_ascii=False)
    print(json.dumps(OUT, ensure_ascii=False)[:2500])


asyncio.run(main())
