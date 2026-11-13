"""Perf probe (GET-only): cold load + page timings, API waterfall and JS weight, desktop and throttled mobile.

usage: python3 perf_probe.py <label>   -> /app/test_reports/perf/<label>.json
"""
import asyncio
import json
import os
import sys
import time

from playwright.async_api import async_playwright

BASE = open('/app/frontend/.env').read().split('REACT_APP_BACKEND_URL=')[1].split()[0]
CODE, PHONE = os.environ.get("PERF_CODE", "FU1750"), os.environ.get("PERF_PHONE", "9017532522")
import glob
EXE = glob.glob("/pw-browsers/chromium_headless_shell-*/*/chrome-headless-shell")[0]
PAGES = [("dashboard", "/dashboard"), ("current_status", "/company-report"), ("insights", "/dashboard?insights=1"),
         ("reports", "/reports"), ("bills", "/bills"), ("payments", "/payments"), ("challans", "/challans"),
         ("bill_new", "/bills/new"), ("payment_new", "/payments/new"), ("ledgers", "/ledgers")]
PROFILES = {
    "desktop": {"viewport": {"width": 1920, "height": 800}, "cpu": 1, "net": None},
    # mid-range Android on Indian 4G
    "mobile": {"viewport": {"width": 390, "height": 844}, "cpu": 4, "net": {"offline": False, "latency": 120, "downloadThroughput": 1_200_000, "uploadThroughput": 400_000}},
}

RES_JS = """() => performance.getEntriesByType('resource').map(e => ({n: e.name.replace(location.origin, ''), t: e.initiatorType,
  d: Math.round(e.duration), s: e.transferSize, b: e.encodedBodySize, st: Math.round(e.startTime)}))"""


async def settle(page, budget=25):
    """Wait until no request in flight for 500ms (cap budget seconds)."""
    t0 = time.perf_counter()
    try:
        await page.wait_for_load_state("networkidle", timeout=budget * 1000)
    except Exception:
        pass
    return round((time.perf_counter() - t0) * 1000)


async def measure(profile_name, prof):
    out = {"profile": profile_name, "pages": {}}
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path=EXE)
        ctx = await browser.new_context(viewport=prof["viewport"], is_mobile=profile_name == "mobile", has_touch=profile_name == "mobile")
        page = await ctx.new_page()
        cdp = await ctx.new_cdp_session(page)
        await cdp.send("Network.enable")
        await cdp.send("Network.setCacheDisabled", {"cacheDisabled": True})
        if prof["cpu"] > 1:
            await cdp.send("Emulation.setCPUThrottlingRate", {"rate": prof["cpu"]})
        if prof["net"]:
            await cdp.send("Network.emulateNetworkConditions", prof["net"])
        t0 = time.perf_counter()
        await page.goto(f"{BASE}/login", wait_until="domcontentloaded")
        await page.wait_for_selector("[data-testid=login-company-code]", timeout=60000)
        login_visible = round((time.perf_counter() - t0) * 1000)
        res = await page.evaluate(RES_JS)
        out["login"] = {"form_visible_ms": login_visible, "js_kb": round(sum(r["s"] for r in res if r["n"].endswith(".js")) / 1024),
                        "css_kb": round(sum(r["s"] for r in res if ".css" in r["n"] or "fonts" in r["n"]) / 1024), "requests": len(res),
                        "files": sorted([(r["n"][-60:], r["s"], r["d"]) for r in res], key=lambda x: -x[1])[:8]}
        await page.fill("[data-testid=login-company-code]", CODE)
        await page.fill("[data-testid=login-phone]", PHONE)
        await cdp.send("Network.setCacheDisabled", {"cacheDisabled": False})
        t0 = time.perf_counter()
        await page.click("button[type=submit]")
        await page.wait_for_url("**/dashboard**", timeout=60000)
        idle = await settle(page)
        out["login_to_dashboard_idle_ms"] = round((time.perf_counter() - t0) * 1000)
        for name, path in PAGES:
            t0 = time.perf_counter()
            await page.goto(f"{BASE}{path}", wait_until="load", timeout=90000)
            await settle(page, 40)
            elapsed = round((time.perf_counter() - t0) * 1000)
            res = await page.evaluate(RES_JS)
            api = [r for r in res if "/api/" in r["n"]]
            out["pages"][name] = {
                "idle_ms": elapsed - 500 if elapsed > 500 else elapsed,
                "api_calls": len(api), "api_sum_ms": sum(r["d"] for r in api),
                "api_slowest": sorted([(r["n"].split("?")[0][-70:], r["d"], r["b"], r["st"]) for r in api], key=lambda x: -x[1]),
                "js_kb_loaded": round(sum(r["s"] for r in res if r["n"].endswith(".js")) / 1024),
                "dom_nodes": await page.evaluate("document.getElementsByTagName('*').length"),
                "testid_nodes": await page.evaluate("document.querySelectorAll('[data-testid]').length"),
            }
            print(profile_name, name, out["pages"][name]["idle_ms"], "ms api", len(api), "slowest", out["pages"][name]["api_slowest"][:2])
        await browser.close()
    return out


async def main():
    label = sys.argv[1] if len(sys.argv) > 1 else "baseline"
    which = sys.argv[2:] or list(PROFILES)
    results = {}
    for name in which:
        results[name] = await measure(name, PROFILES[name])
        print(name, "login", results[name]["login"]["form_visible_ms"], "ms js", results[name]["login"]["js_kb"], "KB; login->dashboard", results[name]["login_to_dashboard_idle_ms"])
    os.makedirs('/app/test_reports/perf', exist_ok=True)
    json.dump(results, open(f'/app/test_reports/perf/{label}.json', 'w'), indent=1)


if __name__ == "__main__":
    asyncio.run(main())
