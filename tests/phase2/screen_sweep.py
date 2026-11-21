"""Step 18 screen sweep: every app route on desktop 1920x800 and phone 390x844 as the FU1750 owner (read-only visits).
Records blank screens, crash boundaries, stuck loaders, JS errors, failed API calls, phone overflow and load time.
Run in background: nohup python3 tests/phase2/screen_sweep.py > test_reports/phase2/screen_sweep.log 2>&1 &"""
import asyncio
import json
import re
import time

import requests
from dotenv import dotenv_values
from playwright.async_api import async_playwright
from pymongo import MongoClient

FRONT = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
env = dotenv_values("/app/backend/.env")
DB = MongoClient(env["MONGO_URL"])[env["DB_NAME"]]
CID = DB.companies.find_one({"code": "FU1750"})["id"]
SKIP = {"/login", "/signup/company", "/signup/employee", "/ceo", "*", "companies", "company/:companyId", "broadcasts", "alerts", "support"}
DEDUPE_CEO = {"reports"}  # first "reports" in the list belongs to the CEO block


def first(collection, query=None, field="id"):
    doc = DB[collection].find_one({"company_id": CID, **(query or {})}, {"_id": 0, field: 1})
    return (doc or {}).get(field)


def routes():
    text = open("/app/frontend/src/App.js").read()
    paths, seen = [], set()
    for p in re.findall(r'path="([^"]*)"', text):
        if p in SKIP or p in seen:
            continue
        seen.add(p)
        paths.append(p)
    ids = {
        "challans/:id": first("challans"), "bills/:id": first("bills"), "payments/:id": first("payments"),
        "expenses/:id": first("expenses"), "receipts/:id": first("govt_receipts"), "site-transfers/:id": first("site_transfers_v2"),
        "roznamcha/ledger/:walletId": first("roznamcha_wallets"), "p2/:dealId": first("p2_deals"),
        "inventory/ledger/:itemId": first("items"),
        "inventory/consumptions/:id/return": first("stock_transactions", {"txn_type": "consumption"}),
        "work-programme/stage/:stageId": first("wp_stage"),
    }
    site = first("sites")
    out = []
    for p in paths:
        if p == "/":
            continue
        if ":siteId" in p:
            p2 = p.replace(":siteId", site or "")
        elif ":" in p:
            base = p.replace("/edit", "") if p.endswith("/edit") else p
            key = next((k for k in ids if p.startswith(k.split(":")[0]) and p.count("/") >= k.count("/")), None)
            value = ids.get(base) or ids.get(p) or (ids.get(key) if key else None)
            if not value:
                out.append({"path": p, "skipped": "no record"})
                continue
            p2 = re.sub(r":[A-Za-z]+", value, p)
        else:
            p2 = p
        out.append({"path": p, "url": "/" + p2.lstrip("/")})
    return out


async def visit(browser, token, item, viewport, label):
    ctx = await browser.new_context(viewport=viewport)
    await ctx.add_init_script(f"window.localStorage.setItem('token', '{token}')")
    page = await ctx.new_page()
    errors, failed = [], []
    page.on("pageerror", lambda e: errors.append(str(e)[:160]))
    page.on("console", lambda m: errors.append(m.text[:160]) if m.type == "error" and "Download the React DevTools" not in m.text else None)
    page.on("response", lambda r: failed.append(f"{r.status} {r.url.split('/api/')[-1][:70]}") if "/api/" in r.url and r.status >= 500 else None)
    started = time.monotonic()
    row = {"path": item["path"], "url": item["url"], "viewport": label}
    try:
        await page.goto(FRONT + item["url"], wait_until="domcontentloaded", timeout=30000)
        try:
            await page.wait_for_load_state("networkidle", timeout=15000)
        except Exception:
            row["network_busy"] = True
        await page.wait_for_timeout(600)
        row["ms"] = int((time.monotonic() - started) * 1000)
        state = await page.evaluate("""() => {
          const main = document.querySelector('main') || document.body;
          const text = (main.innerText || '').trim();
          return {
            text: text.length,
            crash: /Something went wrong|Unexpected Application Error|ChunkLoadError/i.test(document.body.innerText),
            loading: /^(Loading|Loading…|Loading\\.\\.\\.)$/i.test(text) || (!!document.querySelector('[data-testid$="-loading"]') && text.length < 60),
            login: !!document.querySelector('[data-testid="login-form"]'),
            notFound: !!document.querySelector('[data-testid="unknown-route-page"]'),
            overflow: document.documentElement.scrollWidth > window.innerWidth + 1,
            offenders: [...document.querySelectorAll('body *')].filter(e => e.getBoundingClientRect().right > window.innerWidth + 1 && getComputedStyle(e).position !== 'fixed').slice(0, 3).map(e => (e.getAttribute('data-testid') || e.className || e.tagName).toString().slice(0, 60)),
          };
        }""")
        row.update(state)
    except Exception as e:
        row["nav_error"] = str(e)[:160]
    row["js_errors"] = errors[:4]
    row["api_5xx"] = failed[:4]
    row["ok"] = not (row.get("nav_error") or row.get("crash") or row.get("login") or row.get("text", 0) < 20 or failed
                     or (label == "mobile" and row.get("overflow") and row.get("offenders")))
    await ctx.close()
    return row


async def main():
    login = requests.post(FRONT + "/api/auth/login", json={"company_code": "FU1750", "phone": "9017532522"}).json()
    token = login["token"]
    items = routes()
    todo = [(i, vp, label) for i in items if "url" in i for vp, label in (({"width": 1920, "height": 800}, "desktop"), ({"width": 390, "height": 844}, "mobile"))]
    results, sem = [], asyncio.Semaphore(int(__import__("os").environ.get("SWEEP_PARALLEL", "2")))
    async with async_playwright() as p:
        browser = await p.chromium.launch()

        async def run(job):
            async with sem:
                r = await visit(browser, token, *job)
                results.append(r)
                print(("OK  " if r["ok"] else "BAD ") + f"{r['viewport']:7} {r.get('ms', '-'):>6} {r['url']}", flush=True)
        await asyncio.gather(*(run(j) for j in todo))
        await browser.close()
    skipped = [i for i in items if "skipped" in i]
    bad = [r for r in results if not r["ok"]]
    slow = sorted((r for r in results if r.get("ms")), key=lambda r: -r["ms"])[:15]
    report = {"at": time.strftime("%Y-%m-%d %H:%M"), "screens": len({r["path"] for r in results}), "visits": len(results),
              "ok": len(results) - len(bad), "bad": bad, "skipped": skipped, "slowest": [{k: r[k] for k in ("url", "viewport", "ms")} for r in slow],
              "results": sorted(results, key=lambda r: (r["path"], r["viewport"]))}
    json.dump(report, open("/app/test_reports/phase2/step18_screens.json", "w"), indent=1)
    print(f"RESULT {report['ok']}/{report['visits']} ok · skipped {len(skipped)}")


if __name__ == "__main__":
    asyncio.run(main())
