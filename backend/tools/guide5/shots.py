"""Guide 5.0 screenshots: each book page's website screen on a phone (390 wide) and a laptop, as the test company ST7301's Owner.
Run after collect: python -m guide5.shots  (writes docs/owner-app/guide-5/shots/<slug>-phone.jpg / -laptop.jpg)."""
import asyncio
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, "/app/backend/tests/owner_app_v4")
import probe  # noqa: E402

ROOT = Path("/app/docs/owner-app/guide-5")
SHOTS = ROOT / "shots"
CHROME = "/pw-browsers/chromium_headless_shell-1255/chrome-headless-shell-linux-arm64/chrome-headless-shell"
SITE = "http://localhost:3000"   # the built website; every /api call (same-origin or the preview address) is answered by this server, not the internet
PREVIEW = next(line.split("=", 1)[1].strip() for line in Path("/app/frontend/.env").read_text().splitlines() if line.startswith("REACT_APP_BACKEND_URL="))
API_CALL = re.compile(r"^(" + re.escape(SITE) + "|" + re.escape(PREVIEW) + r")/api/")
BROKEN = ("Something went wrong", "Performing security verification", "An unexpected error occurred")
URL_OF = {"company-insights": "/dashboard?insights=1", "checking": "/checking", "checking-flow": "/checking", "register.salary": "/salary/reports",
          "register.labour": "/labour-register", "register.fee": "/fee-register", "register.kiraya": "/kiraya-register", "register.trip": "/trip-register",
          "stock-ledger": "/inventory/ledger", "tax-summary": "/reports/advanced", "salary-tds-pending": "/reports/tds-register", "p2.receipts": "/reports/p2",
          "pc.register": "/pc/reports", "total-party-dues": "/dashboard", "lender-statements": "/loans/statements",
          "wallet-ledger": "/roznamcha/wallets", "staff-ledger": "/salary/ledger", "family-salary": "/salary/reports"}
MASTER_URL = {"unit": "/settings/masters?tab=units", "item-category": "/settings/masters?tab=item-categories", "service": "/settings/masters?tab=services",
              "kharch-category": "/settings/masters?tab=expense-categories", "vehicle": "/settings/masters?tab=vehicles", "labour-category": "/settings/masters?tab=labour",
              "equipment": "/settings/masters?tab=equipment", "hsn-code": "/settings/masters?tab=hsn", "bg-purpose": "/settings/masters?tab=bg-purposes",
              "site-work": "/settings/masters?tab=site-works", "client-company": "/settings/masters?tab=client-companies", "item": "/settings/items",
              "party": "/settings/parties", "project": "/settings/projects", "site": "/settings/sites", "bank-account": "/settings/banks", "site-party": "/settings/parties"}
CARDS = {"company-insights": None, "company-insights.drill.profit_net": ("profit_dues", "Net Profit (All Income"),
         "total-party-dues": ("profit_dues", "Total Dues (All Party Types)"), "company-insights.suppliers": ("revenue_cost", "Concurrent Supplier Report"),
         "company-insights.parties": ("revenue_cost", "Concurrent Party (Except Suppliers)"),
         "company-insights.site-suppliers": ("revenue_cost", "Concurrent Site Report (Site-wise)"),
         "company-insights.site-parties": ("revenue_cost", "Concurrent Party Report (Site-wise)"),
         "company-insights.loans": ("finance_reports", "Loan Aggregate Report"), "company-insights.expenses": ("revenue_cost", "Aggregate All Expense Report")}
CLICK = {"register.bills": "Bills", "register.payments": "Payments", "register.govt-receipts": "Govt Receipts", "register.daily-kharch": "Other Expenses",
         "register.other-income": "Other Income", "register.challans": "Challans", "register.site-transfers": "Site Transfers",
         "register.other-expenses": "Other Expenses", "register.roznamcha": "Roznamcha / Wallet", "register.salary-payments": "Salary Payments",
         "register.p2-deals": "P2 Deals", "register.loans": "Loans", "register.fd-bg": "FD / BG", "register.inventory-transactions": "Inventory Transactions"}   # the card the Owner taps on the hub
FRONT = {"front-home": "/dashboard", "front-android": "/settings/android-app", "front-history": "/admin/audit-logs", "front-checking": "/checking"}

MASK = r"""() => {   // phone / account numbers on screen keep only their last 4 before the picture is taken
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); let n;
  while ((n = w.nextNode())) { const t = n.nodeValue, r = t.replace(/\b\d{9,18}\b/g, m => '••••' + m.slice(-4)); if (r !== t) n.nodeValue = r; }
  document.querySelectorAll('input').forEach(i => { if (/^\d{9,18}$/.test(i.value)) i.value = '••••' + i.value.slice(-4); });
}"""


def url_for(page):
    for key in (page.get("slug"), page["report"]):
        if key in URL_OF:
            return URL_OF[key]
    found = re.search(r"(/[a-z0-9][a-z0-9\-/]*)", (page.get("spec") or {}).get("website") or "")
    return found.group(1).rstrip("/") if found else "/dashboard"


def targets():
    rows = json.loads((ROOT / "data" / "reports.json").read_text())
    out = [(p["slug"], url_for(p)) for p in rows]
    from .render import PENDING
    out += [(f"pending-{k}", u.replace("/ledger/:walletId", "/wallets")) for k, _, u in PENDING]
    out += [(f"master-{k}", u) for k, u in MASTER_URL.items()] + list(FRONT.items())
    seen, uniq = set(), []
    for slug, url in out:
        if slug not in seen:
            seen.add(slug)
            uniq.append((slug, url))
    return uniq


async def close_alerts(page):
    close = page.locator('button[aria-label="Alert band karo"]')   # the Owner's own X on the red alert strips (this tab only)
    for _ in range(6):
        if not await close.count():
            return
        await close.first.click(timeout=3000)
        await page.wait_for_timeout(250)


async def open_card(page, card):
    """Open Company Insights (/dashboard?insights=1), its tab, and tap the card the Owner taps, so the picture is that report."""
    if "insights=1" not in page.url:
        await page.goto(SITE + "/dashboard?insights=1", wait_until="domcontentloaded", timeout=60000)
        await settle(page)
    if not card:
        return True
    tab, name = card
    await page.locator(f'[data-testid="tab-{tab}"]').first.click(timeout=8000)
    await page.wait_for_timeout(1500)
    found = page.get_by_text(name).locator("visible=true")   # the card's label carries a count, e.g. "(133 suppliers)"
    if not await found.count():
        print("NO CARD", name, flush=True)
        return False
    await found.first.scroll_into_view_if_needed(timeout=5000)
    await found.first.click(timeout=5000)
    await settle(page)
    return True


async def settle(page):
    """Wait until the screen has its figures (no grey loading blocks), at most ~14 s."""
    await page.wait_for_timeout(2500)
    for _ in range(23):
        if not await page.evaluate("document.querySelectorAll('.animate-pulse, .animate-spin, [data-loading=true]').length"):
            break
        await page.wait_for_timeout(500)
    await page.wait_for_timeout(700)


async def local_api(route):
    """Send the page's API call to this server's own backend (the same website server the preview uses)."""
    path = API_CALL.sub("", route.request.url)
    response = await route.fetch(url=f"http://127.0.0.1:8001/api/{path}")
    await route.fulfill(response=response)


async def broken(page):
    text = await page.evaluate("document.body.innerText")
    return next((b for b in BROKEN if b in text), None)


async def shoot(browser, token, jobs, size, tag):
    ctx = await browser.new_context(viewport=size, device_scale_factor=1.5 if tag == "phone" else 1, is_mobile=tag == "phone", has_touch=tag == "phone")
    await ctx.route(API_CALL, local_api)
    page = await ctx.new_page()
    await page.goto(SITE + "/login", wait_until="domcontentloaded", timeout=60000)
    await page.evaluate(f"localStorage.setItem('token', '{token}')")
    await page.goto(SITE + "/dashboard", wait_until="domcontentloaded", timeout=60000)
    await page.wait_for_timeout(9000)   # the red alert strips come a little late: the Owner closes them once for this tab
    for _ in range(3):
        await close_alerts(page)
        await page.wait_for_timeout(1500)
    done = 0
    for slug, url in jobs:
        target = SHOTS / f"{slug}-{tag}.jpg"
        if target.exists():
            continue
        try:
            await page.goto(SITE + url, wait_until="domcontentloaded", timeout=60000)
            await settle(page)
            if await broken(page):   # once more; a screen that still breaks gets no picture, so the guide download refuses
                await page.reload(wait_until="domcontentloaded", timeout=60000)
                await settle(page)
            await page.keyboard.press("Escape")
            await close_alerts(page)
            if slug in CARDS:
                await open_card(page, CARDS[slug])
            if slug in CLICK:
                await page.locator("main").get_by_text(CLICK[slug], exact=True).locator("visible=true").first.click(timeout=8000)
                await settle(page)
            if slug not in CARDS:   # a card opens a sheet over the page: leave it as the Owner sees it
                await page.evaluate("window.scrollTo(0, 0); document.querySelector('main')?.scrollTo(0, 0)")
            if why := await broken(page):
                raise RuntimeError(f"screen broken: {why}")
            await page.evaluate(MASK)
            await page.screenshot(path=str(target), type="jpeg", quality=60, full_page=False)
            done += 1
            print(tag, slug, url, flush=True)
        except Exception as error:   # noqa: BLE001  one screen that will not open is listed, the rest go on
            print("FAIL", tag, slug, url, str(error)[:120], flush=True)
    await ctx.close()
    return done


async def main():
    from playwright.async_api import async_playwright
    SHOTS.mkdir(parents=True, exist_ok=True)
    token = probe.headers("ST7301")["Authorization"].split()[1]
    jobs = targets()
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path=CHROME)
        made = await asyncio.gather(shoot(browser, token, jobs, {"width": 390, "height": 844}, "phone"),
                                    shoot(browser, token, jobs, {"width": 1366, "height": 800}, "laptop"))
        await browser.close()
    (ROOT / "data" / "shots.json").write_text(json.dumps([{"slug": s, "url": u} for s, u in jobs], indent=1))
    print("made", made, "of", len(jobs) * 2)


if __name__ == "__main__":
    asyncio.run(main())
