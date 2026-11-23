"""Phase 4: after a drawer, dialog or picker is opened and closed, the finger must still scroll the screen (no scroll lock left behind),
and a dialog taller than the phone must scroll inside itself. Real touch events, read-only (nothing is saved).
    python finger_scroll_modals.py iphone|android      -> /app/test_reports/finger_scroll_modals_<device>.json"""
import asyncio
import json
import sys
from pathlib import Path

from playwright.async_api import async_playwright

from finger_scroll import BASE, DEVICES, drag, finger

DIALOGS = [("/settings/banks", "[data-testid=new-bank-btn]"), ("/settings/parties", "[data-testid=new-party-btn]"),
           ("/settings/items", "[data-testid=new-item-btn]"), ("/loans", "[data-testid=new-loan-btn]"), ("/advances", "[data-testid=new-advance-btn]"),
           ("/expenses", "[data-testid=new-expense-btn]")]
PICKERS = [("/bills", "[role=combobox]"), ("/challans", "[role=combobox]"), ("/bills/new", "[role=combobox]"), ("/challans/new", "[role=combobox]"),
           ("/payments/new", "[role=combobox]"), ("/reports", "[role=combobox]"), ("/ledgers", "[role=combobox]")]
DIALOG_SNAP = """() => {
  const d = [...document.querySelectorAll('[role="dialog"]')].pop();
  if (!d) return null;
  const r = d.getBoundingClientRect(), panes = [];
  for (const el of [d, ...d.querySelectorAll('*')]) {
    const range = el.scrollHeight - el.clientHeight;
    if (range < 24 || !/(auto|scroll)/.test(getComputedStyle(el).overflowY)) continue;
    if (!el.dataset.fsid) el.dataset.fsid = String(Math.random()).slice(2, 10);
    const b = el.getBoundingClientRect();
    panes.push({id: el.dataset.fsid, top: Math.round(el.scrollTop), range: Math.round(range), x: b.left + b.width / 2, y: b.top + b.height / 2, h: b.height});
  }
  return {top: Math.round(r.top), bottom: Math.round(r.bottom), vh: innerHeight, panes};
}"""
BODY = "() => ({pe: document.body.style.pointerEvents, of: getComputedStyle(document.body).overflow, lock: document.body.hasAttribute('data-scroll-locked')})"


async def open_page(page, route):
    await page.goto(BASE + route, wait_until="domcontentloaded", timeout=30000)
    try:
        await page.wait_for_load_state("networkidle", timeout=9000)
    except Exception:
        pass
    await asyncio.sleep(0.6)


async def close_all(page):
    for _ in range(3):
        if not await page.evaluate("() => !!document.querySelector('[role=\"dialog\"], [role=\"listbox\"], [data-radix-popper-content-wrapper]')"):
            return True
        await page.keyboard.press("Escape")
        await asyncio.sleep(0.5)
    return not await page.evaluate("() => !!document.querySelector('[role=\"dialog\"], [role=\"listbox\"], [data-radix-popper-content-wrapper]')")


async def main(device):
    size = DEVICES[device]["viewport"]
    vw, vh = size["width"], size["height"]
    out = []

    def note(route, what, verdict, extra=""):
        out.append({"route": route, "device": device, "step": what, "verdict": verdict, "detail": extra})
        print(f"{device:<8}{route:<20}{what:<34}{verdict:<18}{extra}{'' if verdict in ('ok', 'fits', 'dialog fits', 'navigates') else '   <<<<<'}", flush=True)

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox", "--headless=new"])
        context = await browser.new_context(**DEVICES[device])
        page = await context.new_page()
        cdp = await context.new_cdp_session(page)
        await cdp.send("Emulation.setTouchEmulationEnabled", {"enabled": True, "maxTouchPoints": 5})
        await page.goto(BASE + "/login", wait_until="domcontentloaded")
        token = (await page.evaluate("""async () => { const r = await fetch('/api/auth/login', {method:'POST', headers:{'Content-Type':'application/json'},
            body: JSON.stringify({company_code:'NI0901', phone:'9111100901'})}); return await r.json(); }"""))["token"]
        await page.evaluate("t => localStorage.setItem('token', t)", token)

        # 1. side drawer: scrolls inside itself, and the screen scrolls again after it is closed
        for route in ("/dashboard", "/bills", "/checking"):
            await open_page(page, route)
            await page.tap("[data-testid=mobile-menu-btn]")
            await asyncio.sleep(0.6)
            box = await page.evaluate("""() => { const s = document.querySelector('[data-testid="app-sidebar"]'); const r = s.getBoundingClientRect();
                const panes = [s, ...s.querySelectorAll('*')].filter(e => e.scrollHeight - e.clientHeight > 24 && /(auto|scroll)/.test(getComputedStyle(e).overflowY));
                panes.forEach(e => e.dataset.drawer = '1'); return {x: r.left + r.width / 2, visible: r.right > 50 && r.left >= -5, n: panes.length}; }""")
            tops = "() => [...document.querySelectorAll('[data-drawer]')].map(e => Math.round(e.scrollTop))"
            before = await page.evaluate(tops)
            await drag(cdp, box["x"], vh * 0.75, vh * 0.3)
            after = await page.evaluate(tops)
            note(route, "drawer scrolls inside", "ok" if any(b - a >= 8 for a, b in zip(before, after)) else ("fits" if not box["n"] else "LOCK"), f"visible={box['visible']} {before}->{after}")
            await page.tap("[data-testid=mobile-menu-overlay]", position={"x": vw - 12, "y": vh / 2}) if await page.query_selector("[data-testid=mobile-menu-overlay]") else await page.tap("[data-testid=mobile-menu-close-button]")
            await asyncio.sleep(0.6)
            verdict, _ = await finger(page, cdp, size)
            note(route, "screen scrolls after drawer", verdict, json.dumps(await page.evaluate(BODY)))

        # 2. dialogs
        for route, button in DIALOGS:
            await open_page(page, route)
            if not await page.query_selector(button):
                note(route, f"open {button}", "button not found")
                continue
            await page.tap(button)
            await asyncio.sleep(0.9)
            if not page.url.endswith(route):
                verdict, _ = await finger(page, cdp, size)
                note(route, "new form page", "navigates" if verdict in ("ok", "fits") else verdict, page.url.replace(BASE, ""))
                continue
            d = await page.evaluate(DIALOG_SNAP)
            if not d:
                note(route, "dialog", "no dialog opened")
                continue
            if d["panes"]:
                pane = max(d["panes"], key=lambda p: p["h"])
                await drag(cdp, pane["x"], min(vh * 0.78, pane["y"] + pane["h"] * 0.3), max(vh * 0.2, pane["y"] - pane["h"] * 0.3))
                d2 = await page.evaluate(DIALOG_SNAP)
                now = next((p for p in (d2 or {}).get("panes", []) if p["id"] == pane["id"]), None)
                note(route, "dialog scrolls inside", "ok" if now and now["top"] - pane["top"] >= 8 else "LOCK", f"range={pane['range']} top {pane['top']}->{now and now['top']}")
            else:
                cut = d["top"] < -2 or d["bottom"] > d["vh"] + 2
                note(route, "dialog", "CUT OFF" if cut else "dialog fits", f"top={d['top']} bottom={d['bottom']} vh={d['vh']}")
            closed = await close_all(page)
            verdict, _ = await finger(page, cdp, size)
            note(route, "screen scrolls after dialog", verdict if closed else "DIALOG WOULD NOT CLOSE", json.dumps(await page.evaluate(BODY)))

        # 3. pickers / dropdowns
        for route, selector in PICKERS:
            await open_page(page, route)
            boxes = await page.query_selector_all(selector)
            if not boxes:
                note(route, "picker", "none on screen")
                continue
            opened = 0
            for box in boxes[:3]:
                try:
                    await box.scroll_into_view_if_needed(timeout=2000)
                    await box.tap(timeout=3000)
                    await asyncio.sleep(0.5)
                    opened += 1
                    await close_all(page)
                except Exception:
                    await close_all(page)
            await page.evaluate("() => { const m = document.querySelector('[data-testid=\"app-main-content\"]'); if (m) m.scrollTop = 0; scrollTo(0, 0); }")
            verdict, _ = await finger(page, cdp, size)
            note(route, f"screen scrolls after {opened} picker(s)", verdict, json.dumps(await page.evaluate(BODY)))
        await browser.close()
    Path(f"/app/test_reports/finger_scroll_modals_{device}.json").write_text(json.dumps(out, indent=1))
    bad = [r for r in out if r["verdict"] not in ("ok", "fits", "dialog fits", "navigates")]
    print(f"\n{device}: {len(out)} checks, {len(bad)} to look at")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
