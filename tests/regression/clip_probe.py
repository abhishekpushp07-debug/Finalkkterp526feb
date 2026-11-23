"""For screens where the finger crawl found nothing to scroll: is anything cut off below the screen with no way to reach it?
    python clip_probe.py iphone|android /route [/route ...]"""
import asyncio
import sys

from playwright.async_api import async_playwright

from finger_scroll import BASE, DEVICES, finger

PROBE = """() => {
  const vh = innerHeight, vw = innerWidth;
  const scrollers = [], lost = [];
  const canScroll = el => { for (let p = el.parentElement; p; p = p.parentElement) { const cs = getComputedStyle(p);
      if (/(auto|scroll)/.test(cs.overflowY) && p.scrollHeight - p.clientHeight > 4) return true; } return document.scrollingElement.scrollHeight - vh > 4 && !/(hidden|clip)/.test(getComputedStyle(document.documentElement).overflowY + getComputedStyle(document.body).overflowY); };
  for (const el of document.querySelectorAll('body *')) {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || cs.position === 'fixed') continue;
    const r = el.getBoundingClientRect();
    if (!r.width || !r.height) continue;
    const range = el.scrollHeight - el.clientHeight;
    if (range > 8 && /(auto|scroll)/.test(cs.overflowY)) scrollers.push(`${el.tagName}.${String(el.className).slice(0, 40)} range=${range} box=${Math.round(r.width)}x${Math.round(r.height)}@${Math.round(r.top)}`);
    if (r.bottom > vh + 6 && r.left < vw && el.children.length === 0 && (el.innerText || '').trim() && !canScroll(el)) lost.push(`${(el.innerText || '').trim().slice(0, 30)} @${Math.round(r.bottom)}`);
  }
  return {vh, text: document.body.innerText.length, url: location.pathname + location.search, scrollers: scrollers.slice(0, 6), lost: lost.slice(0, 6), lostCount: lost.length,
          rootRange: document.scrollingElement.scrollHeight - vh};
}"""


async def main(device, routes):
    size = DEVICES[device]["viewport"]
    async with async_playwright() as pw:
        b = await pw.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox", "--headless=new"])
        ctx = await b.new_context(**DEVICES[device])
        page = await ctx.new_page()
        cdp = await ctx.new_cdp_session(page)
        await cdp.send("Emulation.setTouchEmulationEnabled", {"enabled": True, "maxTouchPoints": 5})
        await page.goto(BASE + "/login", wait_until="domcontentloaded")
        if not all(r.startswith("/signup") or r == "/login" for r in routes):
            tok = await page.evaluate("""async () => (await (await fetch('/api/auth/login', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({company_code:'NI0901', phone:'9111100901'})})).json()).token""")
            await page.evaluate("t => localStorage.setItem('token', t)", tok)
        for route in routes:
            await page.goto(BASE + route, wait_until="domcontentloaded")
            try:
                await page.wait_for_load_state("networkidle", timeout=9000)
            except Exception:
                pass
            await asyncio.sleep(0.8)
            p = await page.evaluate(PROBE)
            verdict, _ = await finger(page, cdp, size)
            print(f"{device} {route:<30} finger={verdict:<16} landed={p['url']:<28} text={p['text']:<6} rootRange={p['rootRange']} cut-off-items={p['lostCount']} {p['lost'][:3]}")
            for s in p["scrollers"]:
                print(f"      scroller: {s}")
            await page.screenshot(path=f"/app/test_reports/clip_{device}_{route.strip('/').replace('/', '_')}.png")
        await b.close()

asyncio.run(main(sys.argv[1], sys.argv[2:]))
