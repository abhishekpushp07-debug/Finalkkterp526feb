"""Phase 4: tap a real row / tile on every list and confirm a detail screen or popup with data opens, then come back. Read-only (nothing is saved).
    python row_taps.py desktop|iphone      -> /app/test_reports/row_taps_<device>.json"""
import asyncio
import json
import sys
from pathlib import Path

from playwright.async_api import async_playwright

from finger_scroll import BASE, DEVICES

DESKTOP = dict(viewport={"width": 1920, "height": 800})
ROW = "table tbody tr:not(:has(td[colspan]))"
# The first row-like (or card-like) thing a finger can press in the content: pointer cursor, visible, below the page header.
MARK = """kind => {
  document.querySelectorAll('[data-rowtap]').forEach(e => e.removeAttribute('data-rowtap'));
  const host = [...document.querySelectorAll('[role="dialog"]')].filter(d => d.getBoundingClientRect().height > innerHeight * 0.6).pop() || document.querySelector('main') || document.body;
  const hw = host.getBoundingClientRect().width, found = [];
  for (const el of host.querySelectorAll('*')) {
    const cs = getComputedStyle(el);
    if (cs.cursor !== 'pointer' || cs.visibility === 'hidden' || cs.display === 'none') continue;
    if (/^(INPUT|SELECT|TEXTAREA|LABEL|OPTION|SUMMARY)$/.test(el.tagName) || el.closest('[role="combobox"], [data-testid*="filter"], [data-testid*="banner"], [data-testid*="alert-banner"], nav, header, thead')) continue;
    const r = el.getBoundingClientRect();
    if (r.height < 28 || r.top < 120) continue;
    const ok = kind === 'card' ? (r.width >= 140 && r.width <= Math.max(hw * 0.62, 380) && r.height >= 56 && r.height <= 420) : (r.width >= hw * 0.55 && r.height <= 420);
    if (!ok) continue;
    if (found.some(f => f.contains(el))) continue;       // keep the outermost pressable thing
    found.push(el);
  }
  found.forEach((el, i) => el.setAttribute('data-rowtap', String(i)));
  return found.length;
}"""
N, F = "NI0901:9111100901", "FU1750:9017532522"
# who, route, what, selectors tried in order (first visible one is tapped); "@row"/"@card" = the generic finder above
TAPS = [
    (N, "/challans", "open challan", ['[data-testid^="view-challan-"]']),
    (N, "/bills", "open bill", ['[data-testid^="view-bill-"]']),
    (N, "/payments", "open payment", ["@row", 'main [data-testid*="-navigate-"]', 'main [data-testid^="view-payment-"]', 'main button:has(svg.lucide-eye)', 'main a[href^="/payments/"]']),
    (N, "/expenses", "open expense", ["@row", 'main [data-testid^="edit-expense-"]', 'main button:has(svg.lucide-eye)']),
    (F, "/receipts", "open govt receipt", ['[data-testid^="receipt-row-"]', "@row"]),
    (N, "/site-transfers", "open site transfer", ['[data-testid^="view-transfer-"]', '[data-testid^="transfer-row-"]']),
    (N, "/loans", "open loan", ['text=View Details']),
    (F, "/fd", "FD action / row", ['main [data-testid^="close-fd-"]', 'main button:has(svg.lucide-eye)', 'main button:has-text("View")', 'main button:has-text("Close")', "@row", "@card"]),
    (F, "/bg", "BG add charge", ['main [data-testid^="add-charge-"]', "@row", "@card"]),
    (F, "/other-income", "other income reports", ['[data-testid="income-reports-btn"]'] + ['main [data-testid^="edit-"]', 'main button:has(svg.lucide-pencil)', 'main button:has(svg.lucide-square-pen)', 'main button:has(svg.lucide-eye)', "@row", "@card"]),
    (F, "/advances", "advance history", ['main button:has-text("History")', 'main button:has(svg.lucide-history)', 'main button:has(svg.lucide-eye)', "@row", "@card"]),
    (F, "/p2", "open P2 deal", ["@row", 'main a[href^="/p2/"]', 'main button:has(svg.lucide-eye)', "@card"]),
    (N, "/settings/parties", "edit party", ['main [data-testid^="edit-"]', 'main button:has(svg.lucide-pencil)', 'main button:has(svg.lucide-square-pen)', 'main button:has(svg.lucide-eye)', "@row", "@card"]),
    (N, "/settings/sites", "edit site", ['main [data-testid^="edit-"]', 'main button:has(svg.lucide-pencil)', 'main button:has(svg.lucide-square-pen)', 'main button:has(svg.lucide-eye)', "@row", "@card"]),
    (N, "/settings/items", "edit item", ['main [data-testid^="edit-"]', 'main button:has(svg.lucide-pencil)', 'main button:has(svg.lucide-square-pen)', 'main button:has(svg.lucide-eye)', "@row", "@card"]),
    (N, "/settings/banks", "edit bank", ['main [data-testid^="edit-"]', 'main button:has(svg.lucide-pencil)', 'main button:has(svg.lucide-square-pen)', 'main button:has(svg.lucide-eye)', "@row", "@card"]),
    (F, "/inventory/stock", "stock item ledger", ['[data-testid^="view-ledger-"]', '[data-testid^="stock-row-"]']),
    (N, "/drive", "open Drive folder", ["@card", "@row"]),
    ("WA2606:9111102606", "/roznamcha/wallets", "open wallet", ['main button:has-text("Ledger")', 'main a[href*="/roznamcha/ledger/"]', "@card", "@row"]),
    (N, "/checking", "Verify popup", ['main button:has-text("Verify")']),
    (N, "/employee-tracking", "open employee", ["@row", "@card"]),
    (N, "/audit-trail", "expand audit row", ['[data-testid^="expand-log-"]', '[data-testid^="audit-log-"]']),
    (N, "/admin/audit-logs", "history row", ["@row", "@card", 'main button:has(svg.lucide-chevron-down)', 'main button:has(svg.lucide-eye)']),
    (N, "/work-programme", "open WP site", ['[data-testid^="wp-mobile-row-"]', '[data-testid^="wp-row-"]', "@row", "@card"]),
    (N, "/salary", "open salary section", ["@card", "@row"]),
    (N, "/reports", "open a report", ["@card", "@row"]),
    (N, "/reports/hub", "open a hub report", ["@card", "@row"]),
    (N, "/dashboard", "tile kpi-challans", ['[data-testid="kpi-challans"]']),
    (N, "/dashboard", "tile kpi-bills", ['[data-testid="kpi-bills"]']),
    (N, "/dashboard", "tile kpi-payments", ['[data-testid="kpi-payments"]']),
    (N, "/dashboard", "tile kpi-receipts", ['[data-testid="kpi-receipts"]']),
    (N, "/dashboard", "tile kpi-company-report", ['[data-testid="kpi-company-report"]']),
    (N, "/dashboard", "tile company-insights-btn", ['[data-testid="company-insights-btn"]']),
    (N, "/dashboard", "tile home-low-stock-card", ['[data-testid="home-low-stock-card"]']),
    (N, "/company-report", "site card figure", ["@card", "@row"]),
]
STATE = """() => ({url: location.pathname + location.search, text: document.body.innerText.length,
  dialog: [...document.querySelectorAll('[role="dialog"], [data-testid="drill-panel"], [data-testid$="-panel"], [data-testid$="-dialog"], [data-testid$="-modal"]')].filter(e => e.getBoundingClientRect().height > 40).length,
  boundary: !!document.querySelector('[data-testid="error-boundary-title"]'), unknown: !!document.querySelector('[data-testid="unknown-route-page"]'),
  loader: !!document.querySelector('[data-testid="page-loader"]'), head: (document.querySelector('main h1, main h2, [role="dialog"] h2, [role="dialog"] h1') || {}).innerText || ''})"""


async def settle(page, ms=900):
    try:
        await page.wait_for_load_state("networkidle", timeout=8000)
    except Exception:
        pass
    await asyncio.sleep(ms / 1000)


async def main(device):
    out = []
    mobile = device != "desktop"
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox", "--headless=new"])
        context = await browser.new_context(**(DEVICES[device] if mobile else DESKTOP))
        page = await context.new_page()
        errors, bad_api = [], []
        page.on("pageerror", lambda e: errors.append(str(e)[:140]))
        page.on("response", lambda r: bad_api.append(f"{r.status} {r.request.method} {r.url.split('/api/')[1][:60]}") if "/api/" in r.url and (r.status >= 500 or r.status == 404) else None)
        await page.goto(BASE + "/login", wait_until="domcontentloaded")
        tokens, current = {}, [None]

        async def sign_in(who):
            if who not in tokens:
                code, phone = who.split(":")
                tokens[who] = (await page.evaluate("""async ([code, phone]) => (await (await fetch('/api/auth/login', {method:'POST', headers:{'Content-Type':'application/json'},
                    body: JSON.stringify({company_code: code, phone})})).json())""", [code, phone]))["token"]
            if current[0] != who:
                await page.evaluate("t => localStorage.setItem('token', t)", tokens[who])
                current[0] = who

        async def tap(who, route, what, selectors, nth=0):
            await sign_in(who)
            errors.clear(); bad_api.clear()
            await page.goto(BASE + route, wait_until="domcontentloaded")
            await settle(page)
            before = await page.evaluate(STATE)
            used = None
            for selector in selectors:
                if selector.startswith("@"):
                    if not await page.evaluate(MARK, selector[1:]):
                        continue
                    selector, label = f'[data-rowtap="{nth}"]', selector
                else:
                    label = selector
                item = page.locator(selector).first
                if not await item.count() or not await item.is_visible():
                    continue
                used = label
                try:
                    await item.scroll_into_view_if_needed(timeout=2000)
                    box = await item.bounding_box()
                    spot = {"x": min(box["width"] * 0.3, 160), "y": box["height"] / 2} if label.startswith("@") else None
                    await (item.tap(timeout=4000, position=spot) if mobile else item.click(timeout=4000, position=spot))
                except Exception as error:
                    used = f"{label} (tap failed: {str(error)[:60]})"
                break
            if not used:
                verdict, after = "no row on screen", before
            else:
                await settle(page, 1100)
                after = await page.evaluate(STATE)
                opened = after["url"] != before["url"] or after["dialog"] > before["dialog"] or abs(after["text"] - before["text"]) > 20
                verdict = "BOUNDARY" if after["boundary"] else "404 SCREEN" if after["unknown"] else "STUCK LOADER" if after["loader"] else "opened" if opened else "nothing happened"
            row = {"device": device, "company": who[:6], "route": route, "step": what, "verdict": verdict, "selector": used, "landed": after["url"], "dialog": after["dialog"],
                   "text": after["text"], "heading": after["head"][:50], "page_errors": list(errors), "api_errors": list(bad_api)}
            out.append(row)
            flag = "" if verdict == "opened" and not errors and not bad_api else "   <<<<<"
            print(f"{device:<8}{who[:6]} {route:<22}{what:<22}{verdict:<17}-> {after['url'][:40]:<40} dlg={after['dialog']} [{after['head'][:26]}] {used[:12] if used else ''} {errors[:1] or ''}{bad_api[:2] or ''}{flag}", flush=True)
            if verdict != "opened":
                await page.screenshot(path=f"/app/test_reports/rowtap_{device}_{route.strip('/').replace('/', '_')}.png")
            return row

        for who, route, what, selectors in TAPS:
            await tap(who, route, what, selectors)
        await browser.close()
    Path(f"/app/test_reports/row_taps_{device}.json").write_text(json.dumps(out, indent=1))
    bad = [r for r in out if r["verdict"] != "opened" or r["page_errors"] or r["api_errors"]]
    print(f"\n{device}: {len(out)} taps, {len(out) - len(bad)} opened cleanly, {len(bad)} to look at")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
