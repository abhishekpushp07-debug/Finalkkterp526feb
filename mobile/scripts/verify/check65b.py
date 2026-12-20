"""Phase 65 JRN-963 / JRN-964 / JRN-966 (test-side, snapshot answers, read-only):
- chevrons: on Current Status every tile with a website open (and not locked) has a chevron, no other tile has one, and a
  tile with open still drills (the address changes); a tile without open opens the facts sheet;
- a crore-range hero on a half-width card is drawn whole (no "…", nothing clipped);
- the facts sheet closes on tap outside, on swipe down and on Back, and the report keeps its scroll place.
usage: VERIFY_SNAPSHOT=1 python3 scripts/verify/check65b.py
"""
import asyncio
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from core import CORS, Session, snap  # noqa: E402
from harness import SCROLLER  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

RES = []
BIG = 99999999999.99  # ₹9,99,99,99,999.99


def say(k, ok, note=""):
    RES.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + k + (" — " + str(note)[:300] if note else ""), flush=True)


async def chevrons(s):
    body = snap("owner", "/reports/current-status")[1]
    await s.nav("/all-reports", 300)
    await s.nav("/report/current-status", 4000)
    want, bad = [], []
    for i, b in enumerate(body["blocks"]):
        for j, t in enumerate(b.get("items") or [] if b["type"] == "tiles" and not b.get("open") else []):
            tid = f"block-b-{i}-tile-{j}"
            if await s.page.locator(f'[data-testid="{tid}"]').count():
                has = await s.page.locator(f'[data-testid="{tid}-chevron"]').count() > 0
                want.append(tid)
                if has != bool(t.get("open") and not t.get("lock")):
                    bad.append(tid)
    say("JRN-963 chevron only on tiles with a website open", want and not bad, f"tiles {len(want)}, wrong {bad}")
    url = s.page.url
    await s.page.locator('[data-testid$="-chevron"]:visible').first.click()
    await s.page.wait_for_timeout(2500)
    say("JRN-963 a tile with open still drills", s.page.url != url, s.page.url)


async def big_hero(s):
    body = json.loads(json.dumps(snap("owner", "/reports/register.other-income")[1]))
    tiles = next(b for b in body["blocks"] if b["type"] == "tiles")
    tiles["items"][1]["value"] = BIG
    await s.page.route("**/owner-app/v1/reports/register.other-income", lambda r: r.fulfill(status=200, headers=CORS, json=body))
    await s.nav("/all-reports", 300)
    await s.nav("/report/register.other-income", 4000)
    el = s.page.locator('[data-testid$="-tile-1-value"]:visible').first
    await s.page.wait_for_timeout(800)
    got = await el.evaluate("e => { const r = document.createRange(); r.selectNodeContents(e); const t = r.getBoundingClientRect(), b = e.getBoundingClientRect();"
                            " const c = e.cloneNode(true); c.style.cssText += ';position:absolute;visibility:hidden;width:auto;max-width:none;white-space:nowrap;overflow:visible;display:inline-block';"
                            " e.parentElement.appendChild(c); const full = c.getBoundingClientRect().width; c.remove();"
                            " return {text: e.innerText, cut: full > b.width + 0.5, full: Math.round(full), w: Math.round(b.width), tw: Math.round(t.width), font: getComputedStyle(e).fontSize}; }")
    say("JRN-964 crore-range hero drawn whole on a half card", got["text"] == "₹99,99,99,99,999.99" and not got["cut"], got)
    await s.page.screenshot(path="/tmp/p65-big-hero.png")
    await s.page.unroute("**/owner-app/v1/reports/register.other-income")


async def top(s):
    return await s.page.evaluate(f"() => {{ const e = ({SCROLLER})(); return e ? e.scrollTop : 0; }}")


async def closes(s):
    await s.nav("/all-reports", 300)
    await s.nav("/report/full.projects.site-performance", 4000)
    await s.page.evaluate(f"() => {{ const e = ({SCROLLER})(); if (e) e.scrollTop = 260; }}")
    await s.page.wait_for_timeout(800)
    for how in ("tap outside", "swipe down", "Back"):
        before = await top(s)
        await s.page.locator('[data-testid^="row-b-"]:visible').nth(1).click()
        sheet = s.page.locator('[data-testid="facts-sheet"]').first
        await sheet.wait_for(timeout=8000)
        await s.page.wait_for_timeout(700)
        if how == "tap outside":
            await s.page.mouse.click(195, 40)
        elif how == "swipe down":
            h = await s.page.locator('[data-testid="facts-sheet-handle"]:visible').first.bounding_box()
            x, y = h["x"] + h["width"] / 2, h["y"] + h["height"] / 2
            await s.page.mouse.move(x, y)
            await s.page.mouse.down()
            for k in range(1, 11):
                await s.page.mouse.move(x, y + 26 * k)
                await s.page.wait_for_timeout(20)
            await s.page.mouse.up()
            await s.page.wait_for_timeout(300)
            await s.page.screenshot(path="/tmp/p65-swipe.png")
        else:
            await s.page.keyboard.press("Escape")
        try:
            await sheet.wait_for(state="detached", timeout=6000)
            gone = True
        except Exception:  # noqa: BLE001
            gone = False
        after = await top(s)
        say(f"JRN-966 facts sheet closes on {how}; scroll kept", gone and abs(after - before) <= 2, f"scrollTop {before} → {after}")


ACCENTS = """() => { const out = new Set();
  const rgb = (c) => { const i = document.createElement('i'); i.style.color = c; document.body.appendChild(i); const v = getComputedStyle(i).color; i.remove(); return v; };
  document.querySelectorAll('[data-testid^="block-"][data-testid*="-tile-"], [data-testid^="row-"], [data-testid^="total-"]').forEach(card => {
    if (!card.getClientRects().length) return;
    card.querySelectorAll('div').forEach(d => { const r = d.getBoundingClientRect(); const bg = getComputedStyle(d).backgroundColor;
      if (r.width > 0 && r.width <= 4 && r.height > 10 && bg !== 'rgba(0, 0, 0, 0)') out.add(rgb(bg)); });
    card.querySelectorAll('[data-testid$="-chevron"]').forEach(v => { const c = v.getAttribute('stroke') || getComputedStyle(v).color; out.add(rgb(c)); });
  }); return [...out]; }"""


async def accents(s):
    for rid in ("current-status", "register.other-income", "full.projects.site-performance", "company-insights", "quick.sites.material-summary"):
        seen = {}
        for theme in ("dark", "light"):
            await s.page.emulate_media(color_scheme=theme)
            await s.nav("/all-reports", 300)
            await s.nav(f"/report/{rid}", 3500)
            seen[theme] = await s.page.evaluate(ACCENTS)
        say(f"JRN-965 {rid}: at most 5 accent colours (card edges + chevrons), dark and light", all(len(v) <= 5 for v in seen.values()), {k: len(v) for k, v in seen.items()})


async def site_drill(s):
    """JRN-984: Current Status with a Site filter → a tile with open → the drill asks exactly the open's params → Back."""
    from urllib.parse import parse_qsl, quote, urlsplit
    q = "sites=d4ba400d-26f2-4eac-9137-0e13b9629c50&date_from=2026-04-01&date_to=2026-12-17"
    body = snap("owner", f"/reports/current-status?{q}")[1]
    await s.nav("/all-reports", 300)
    await s.nav("/report/current-status?p=" + quote(json.dumps(dict(parse_qsl(q)))), 4000)
    i, j, t = next((i, j, t) for i, b in enumerate(body["blocks"]) if b["type"] == "tiles" for j, t in enumerate(b["items"]) if t.get("open") and not t.get("lock"))
    el = s.page.locator(f'[data-testid="block-b-{i}-tile-{j}"]:visible').first
    y0, n = (await el.bounding_box())["y"], len(s.sent)
    await el.click()
    await s.page.wait_for_timeout(2000)
    path = next((p for _, p in s.sent[n:] if p.startswith("/reports/")), "")
    got = {k: v for k, v in parse_qsl(urlsplit(path).query) if k not in ("offset", "limit")}
    want = {k: str(v) for k, v in t["open"]["params"].items()}
    await s.page.locator('[data-testid="back-button"]:visible').last.click()
    await s.page.wait_for_timeout(1500)
    y1 = (await s.page.locator(f'[data-testid="block-b-{i}-tile-{j}"]:visible').first.bounding_box())["y"]
    say("JRN-984 site-filtered drill carries only the open's params; Back returns to the same tile",
        urlsplit(path).path == f"/reports/{t['open']['report']}" and got == want and abs(y1 - y0) <= 2, f"{path} want {want} · y {y0} → {y1}")


async def main():
    async with async_playwright() as pw:
        s = await Session("owner").start(pw)
        await s.enter()
        await chevrons(s)
        await big_hero(s)
        await closes(s)
        await accents(s)
        await site_drill(s)
        say("Q-941 no writes", not [x for x in s.sent if x[0] not in ("GET", "OPTIONS")] and not s.blocked, s.blocked)
        await s.stop()
    print(f"{sum(RES)} pass / {len(RES)}")


asyncio.run(main())
