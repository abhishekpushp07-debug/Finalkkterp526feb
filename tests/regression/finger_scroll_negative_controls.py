import asyncio, sys
sys.path.insert(0, "/app/tests/regression")
from playwright.async_api import async_playwright
from finger_scroll import BASE, DEVICES, finger
async def main():
    size = DEVICES["iphone"]["viewport"]
    async with async_playwright() as pw:
        b = await pw.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox", "--headless=new"])
        ctx = await b.new_context(**DEVICES["iphone"]); page = await ctx.new_page(); cdp = await ctx.new_cdp_session(page)
        await cdp.send("Emulation.setTouchEmulationEnabled", {"enabled": True, "maxTouchPoints": 5})
        await page.goto(BASE + "/login", wait_until="domcontentloaded")
        tok = await page.evaluate("""async () => (await (await fetch('/api/auth/login', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({company_code:'NI0901', phone:'9111100901'})})).json()).token""")
        await page.evaluate("t => localStorage.setItem('token', t)", tok)
        for label, css in (("normal", ""), ("touch-action:none on main", "main{touch-action:none !important}"), ("overflow hidden on main (content cut off)", "main{overflow:hidden !important}"),
                           ("a full-screen invisible layer eats the touches", "body::after{content:'';position:fixed;inset:0;z-index:99999;touch-action:none}")):
            await page.goto(BASE + "/bills", wait_until="domcontentloaded")
            try: await page.wait_for_load_state("networkidle", timeout=9000)
            except Exception: pass
            await asyncio.sleep(0.6)
            if css.startswith("main{overflow"): await page.evaluate("document.querySelector('main').style.setProperty('overflow', 'hidden', 'important')")
            elif css: await page.add_style_tag(content=css)
            verdict, d = await finger(page, cdp, size)
            print(f"negative control [{label}] -> {verdict}  {d.get('per_pane')} cut_off={d.get('lost')}")
        await b.close()
asyncio.run(main())
