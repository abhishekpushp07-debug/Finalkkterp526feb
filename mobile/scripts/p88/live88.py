"""F-88 (test-side, live preview, ST7301 Owner in the app): phases 82–87 on live answers. Writes blocked by core.Session except
the entry `open` review clock (no entry data, CHECKING.md) and the file jobs asked for (POST /jobs/files/…). No decision is sent.
usage: python3 scripts/p88/live88.py → /tmp/p88/live.json + reports-check/live88/*.jpg
"""
import asyncio
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "verify"))
from core import Session  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

SHOTS = os.path.join(os.path.dirname(__file__), "..", "..", "reports-check", "live88")
os.makedirs(SHOTS, exist_ok=True)
os.makedirs("/tmp/p88", exist_ok=True)
OUT = {}
MIME = {"excel": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "pdf": "application/pdf"}


async def shot(s, name):
    await s.page.screenshot(path=f"{SHOTS}/{name}.jpg", type="jpeg", quality=70)


async def text(s, tid):
    loc = s.page.locator(f'[data-testid="{tid}"]:visible').first
    return (await loc.inner_text()) if await loc.count() else None


def hero_tile(body):
    tiles = next((b["items"] for b in (body or {}).get("blocks") or [] if b.get("type") == "tiles"), [])
    hint = next((t for t in tiles if t.get("hero")), None)
    return hint or next((t for t in tiles if t.get("kind") in ("money", "money2")), None), (body or {}).get("as_of")


async def home(s):
    ok = await s.vis("home-hero", 30000)
    st, body = 200, s.api("/reports/current-status")
    tile, as_of = hero_tile(body if isinstance(body, dict) else (body[1] if isinstance(body, tuple) else None))
    OUT["home"] = {"hero": ok, "label": await text(s, "home-hero-label"), "value": await text(s, "home-hero-value"), "from": await text(s, "home-hero-from"),
                   "website_tile": tile and {k: tile.get(k) for k in ("label", "value", "kind", "hero")}, "website_as_of": as_of}
    await shot(s, "home-light")


async def checking(s):
    await s.tap("tab-checking")
    OUT["checking"] = {"list": await s.vis("checking-card-0", 40000)}
    OUT["checking"]["card0"] = (await text(s, "checking-card-0") or "")[:200]
    await shot(s, "checking-light")
    await s.tap("checking-card-0")
    OUT["checking"]["sheet"] = await s.vis("entry-sheet-amount", 30000)
    await s.page.wait_for_timeout(2500)
    OUT["checking"]["sheet_text"] = (await text(s, "entry-sheet-scroll") or "")[:300]
    OUT["checking"]["bar"] = await s.vis("decision-check", 3000)
    await shot(s, "checking-detail-light")
    await s.page.keyboard.press("Escape")
    await s.page.wait_for_timeout(800)


async def files(s, rid):
    got = []
    s.page.on("response", lambda r: got.append((r.url.split("/v1", 1)[-1][:120], r.status, r.headers.get("content-type"), r.headers.get("content-disposition"))) if "/file" in r.url else None)
    await s.nav(f"/report/{rid}", 6000)
    for f in ("excel", "pdf"):
        if not await s.vis(f"report-file-{f}", 20000):
            OUT.setdefault("files", {})[f] = "no button"
            continue
        dl = None
        try:
            async with s.page.expect_download(timeout=150000) as d:
                await s.tap(f"report-file-{f}")
            dl = (await d.value).suggested_filename
        except Exception as e:  # noqa: BLE001
            dl = f"no download ({str(e)[:60]})"
        OUT.setdefault("files", {})[f] = {"download": dl, "want_mime": MIME[f]}
    OUT["file_answers"] = [g for g in got if g[1] == 200 and g[3]]


async def madad_dark(s):
    await s.nav("/help", 3000)
    OUT["madad"] = {"page": await s.vis("help", 15000), "cards": await s.page.locator('[data-testid^="help-card-"][data-testid$="-title"]:visible').count()}
    await shot(s, "madad-light")
    await s.page.emulate_media(color_scheme="dark")
    await s.nav("/home", 3000)
    await shot(s, "home-dark")
    await s.tap("tab-checking")
    await s.page.wait_for_timeout(3000)
    await shot(s, "checking-dark")
    await s.page.emulate_media(color_scheme="light")


async def strips(s):
    await s.ctx.set_offline(True)
    await s.page.wait_for_timeout(4000)
    OUT["offline"] = {"strip": await text(s, "offline-strip-line")}
    await shot(s, "offline-strip")
    await s.ctx.set_offline(False)
    await s.page.wait_for_timeout(6000)
    OUT["offline"]["after"] = await s.vis("offline-strip", 0)

    async def slow(route):
        await asyncio.sleep(9)
        await route.fallback()
    await s.page.route("**/reports/full.financial.bank-reconciliation*", slow)
    await s.nav("/report/full.financial.bank-reconciliation", 7500)
    OUT["slow"] = {"line": await text(s, "report-skeleton-slow")}
    await shot(s, "slow-line")
    await s.page.wait_for_timeout(8000)
    OUT["slow"]["answered"] = not await s.vis("report-skeleton-slow", 0)


async def main():
    async with async_playwright() as pw:
        s = await Session("owner").start(pw)
        s.allow = [r"/checking/[^/]+/[^/]+/open", r"/jobs/files/.+"]
        await s.enter()
        for step in (() if "--files" in sys.argv else (home, checking, madad_dark, strips)):
            try:
                await step(s)
            except Exception as e:  # noqa: BLE001
                OUT.setdefault("errors", []).append(f"{step.__name__}: {str(e)[:160]}")
        try:
            await files(s, next((a for a in sys.argv[1:] if not a.startswith("--")), "pc.summary"))
        except Exception as e:  # noqa: BLE001
            OUT.setdefault("errors", []).append(f"files: {str(e)[:160]}")
        OUT["writes"] = [w for w in s.sent if w[0] not in ("GET", "OPTIONS")]
        OUT["blocked"] = s.blocked
        await s.stop()
    json.dump(OUT, open("/tmp/p88/live-files.json" if "--files" in sys.argv else "/tmp/p88/live.json", "w"), indent=1, ensure_ascii=False)
    print(json.dumps(OUT, ensure_ascii=False)[:3000])


asyncio.run(main())
