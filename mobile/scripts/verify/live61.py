"""Phase 61 pockets 2–5 live (preview, guide 5.5.1), in the app, reads only (core blocks writes).
  WA2606 Owner: Category Kharch (Apr 2020 → today): a Daily Kharch line → its entry; a reversal (REV…) line → the original
  entry (as the website's `_open`); a Wallet Spend line (Har entry and Payment tables) → wallet-ledger of that day.
  ST7301 Owner: the 4 renamed roop chips + the "… ka roop" line; the 13 Full Reports' filter panels and chips; Settings.
usage: python3 scripts/verify/live61.py → /tmp/p61/live.json + reports-check/p61-*.png
"""
import asyncio
import json
import os
import sys
from urllib.parse import quote, urlencode

sys.path.insert(0, os.path.dirname(__file__))
from core import Session  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

OUT = {}
SHOTS = os.path.join(os.path.dirname(__file__), "..", "..", "reports-check")
# Phase 61b: the website's corrected 5.5.1 list (18-CHANGES-5.5.md §6, correction of 2026-12-18): Site is back in every
# Full Report; only these 7 lose From/Period (Project Overview keeps only Site). The other 6 of the 13 keep all four boxes.
FOUR = ["period", "site", "date_from", "date_to"]
SEVEN = {"full.operations.approval-workflow": ["site", "date_to"], "full.operations.document-aging": ["site", "date_to"],
         "full.projects.overview": ["site"], "full.projects.material-consumption-vs-budget": ["site", "date_to"],
         "full.parties.credit-analysis": ["site", "date_to"], "full.projects.progress-tracking": ["site", "date_to"],
         "full.projects.daily-progress": ["site", "date_to"]}
F13 = {rid: {"old": FOUR, "new": SEVEN.get(rid, FOUR), "dropped": [k for k in FOUR if k not in SEVEN.get(rid, FOUR)]}
       for rid in ["full.operations.approval-workflow", "full.operations.document-aging", "full.projects.site-performance",
                   "full.projects.overview", "full.financial.bank-reconciliation", "full.projects.cost-analysis",
                   "full.projects.material-consumption-vs-budget", "full.parties.supplier-analysis",
                   "full.parties.credit-analysis", "full.parties.subcontractor-analysis",
                   "full.parties.labour-contractor-analysis", "full.projects.progress-tracking", "full.projects.daily-progress"]}
RENAMED = {"inventory.movement": "full.inventory.movement-summary", "inventory.consumption": "full.inventory.consumption-analysis",
           "inventory.dead-stock": "full.inventory.dead-stock", "audit-trail": "full.operations.audit-trail"}
RANGE = {"date_from": "2020-01-01", "date_to": "2026-12-18"}


def say(k, ok, note=""):
    OUT[k] = {"ok": bool(ok), "note": str(note)[:400]}
    print(("PASS " if ok else "FAIL ") + k + (" — " + str(note)[:200] if note else ""), flush=True)
    json.dump(OUT, open("/tmp/p61/live.json", "w"), indent=1)


async def ids(s, prefix):
    return await s.page.evaluate("(p) => [...document.querySelectorAll('[data-testid]')].filter(e => e.checkVisibility()).map(e => e.dataset.testid).filter(t => t.startsWith(p))", prefix)


async def find_row(s, text):
    """Scroll the report until a row with this text shows; returns its locator."""
    loc = s.page.locator('[data-testid^="row-"]:visible', has_text=text).first
    for _ in range(80):
        if await loc.count():
            await loc.scroll_into_view_if_needed()
            return loc
        await s.page.mouse.move(195, 600)
        await s.page.mouse.wheel(0, 500)
        await s.page.wait_for_timeout(150)
    return None


async def kharch(pw):
    s = Session("WA2606")
    await s.start(pw)
    await s.enter()
    ck = s.api(f"/reports/category-kharch?{urlencode(RANGE)}")[1]
    tabs = {b["page"]["table"]: b for b in ck["blocks"] if b.get("type") == "table"}
    ent = tabs["entries"]["rows"]
    cases = [
        ("daily", next(r for r in ent if r["source"] == "Daily Kharch" and not r["ref"].startswith("REV"))),
        ("reversal", next(r for r in ent if r["ref"].startswith("REV"))),
        ("wallet-entries", next(r for r in ent if r["source"] == "Wallet Spend")),
        ("wallet-payments", tabs["payments"]["rows"][0] if tabs.get("payments", {}).get("rows") else None),
    ]
    for name, row in cases:
        if not row:
            say(f"kharch-{name}", False, "no such line in the answer")
            continue
        await s.nav("/report/category-kharch?p=" + quote(json.dumps(RANGE)), 2500)
        await s.page.locator('[data-testid^="row-"]:visible').first.wait_for(timeout=40000)
        loc = await find_row(s, row["ref"])
        if not loc:
            say(f"kharch-{name}", False, f"row {row['ref']} not found")
            continue
        n0 = len(s.sent)
        await loc.click()
        await s.page.wait_for_timeout(3500)
        asked = [p for _, p in s.sent[n0:]]
        o = row["_open"]
        if "entry" in o:
            ok = await s.vis("entry", 15000)
            body = (await s.page.locator('[data-testid="entry"]:visible').first.inner_text()) if ok else ""
            want = s.api(o["path"])[1]
            no = next((f["value"] for f in want.get("facts", []) if f["label"] == "Entry no"), "")
            hit = any(p.startswith(o["path"]) for p in asked)
            say(f"kharch-{name}", ok and hit and no in body, f"{row['ref']} → {o['path']} (entry {no}); asked {hit}; shown {no in body}")
            await s.page.screenshot(path=f"{SHOTS}/p61-kharch-{name}.png")
        else:
            q = "/reports/wallet-ledger?"
            hit = [p for p in asked if p.startswith(q)]
            await s.page.locator('[data-testid^="row-"]:visible').first.wait_for(timeout=30000)
            title = await s.page.locator('[data-testid="report-title"]:visible').first.inner_text() if await s.page.locator('[data-testid="report-title"]:visible').count() else ""
            want = s.api(f"/reports/wallet-ledger?{urlencode(o['params'])}")[1]
            days = sorted({r.get("date") for b in want["blocks"] if b.get("type") == "table" for r in b["rows"]})
            sent_ok = bool(hit) and all(f"{k}={quote(str(v))}" in hit[0] or f"{k}={v}" in hit[0] for k, v in o["params"].items())
            say(f"kharch-{name}", sent_ok and days == [row["date"]], f"{row['ref']} → {hit[:1]}; title {title!r}; ledger days {days}")
            await s.page.screenshot(path=f"{SHOTS}/p61-kharch-{name}.png")
        await s.tap("back-button")
        await s.page.wait_for_timeout(1200)
    # a category line (no `_open`) stays a plain row: no chevron press opens anything
    await s.nav("/report/category-kharch?p=" + quote(json.dumps(RANGE)), 2500)
    await s.page.locator('[data-testid^="row-"]:visible').first.wait_for(timeout=40000)
    cat_row = tabs["categories"]["rows"][0]
    loc = await find_row(s, cat_row["category"])
    n0 = len(s.sent)
    if loc:
        await loc.click()
        await s.page.wait_for_timeout(2000)
    say("kharch-category-plain", loc is not None and not [p for _, p in s.sent[n0:] if "/reports/" in p or "/entries/" in p], f"{cat_row['category']}: asked {[p for _, p in s.sent[n0:]]}")
    await s.stop()


async def owner(pw):
    s = Session("owner")
    await s.start(pw)
    await s.enter()
    cat = s.api("/catalog")[1]
    idx = {r["id"]: r for g in cat["groups"] for r in g["reports"]}
    # 3. the 4 renamed roop: chip names = the website's names; choosing the roop shows "<report> ka roop"
    for base, roop in RENAMED.items():
        views = {v["id"]: v for v in idx[base].get("dikhao") or []}
        await s.nav(f"/report/{base}", 2500)
        await s.vis("dikhao", 30000)
        label = await s.page.locator(f'[data-testid="dikhao-chip-{roop}"]:visible').first.inner_text()
        await s.tap(f"dikhao-chip-{roop}")
        await s.page.wait_for_timeout(2500)
        cap = await s.page.locator('[data-testid="dikhao-form-of"]:visible').first.inner_text() if await s.vis("dikhao-form-of", 8000) else ""
        want = f"{idx[base]['name']} ka roop"
        say(f"roop-{roop}", label.strip() == views[roop]["name"] and cap.strip() == want and views[roop].get("form_of") == base, f"chip {label.strip()!r} (website {views[roop]['name']!r}); line {cap.strip()!r}; form_of {views[roop].get('form_of')}")
        await s.page.screenshot(path=f"{SHOTS}/p61-roop-{roop}.png")
        await s.tap("back-button")
        await s.page.wait_for_timeout(800)
    # 4. the 13 Full Reports: the panel lists exactly the catalog's boxes; the chips only keys the catalog lists
    for rid, f in F13.items():
        await s.nav(f"/report/{rid}", 2500)
        await s.page.wait_for_timeout(2500)
        rows, chips = [], await ids(s, "report-filter-")
        if f["new"]:
            if await s.vis("report-filters", 30000):
                await s.tap("report-filters")
                await s.vis("filter-panel", 8000)
                rows = sorted(t.replace("filter-row-", "") for t in await ids(s, "filter-row-"))
                await s.tap("filter-cancel")
                await s.page.wait_for_timeout(600)
        else:
            rows = ["(pill)"] if await s.vis("report-filters", 3000) else []
        chip_keys = sorted(c.replace("report-filter-", "") for c in chips)
        stale = [k for k in chip_keys if k not in f["new"]]
        say(f"filters-{rid}", rows == sorted(f["new"]) and not stale, f"panel {rows} catalog {sorted(f['new'])} (dropped {f['dropped']}); chips {chip_keys}")
        await s.tap("back-button")
        await s.page.wait_for_timeout(600)
    # D-31 carry from a 5.5.0-wide view to its roop with fewer boxes: Site Performance (Period, From, To) → Project Overview (none)
    await s.nav("/report/full.projects.site-performance?p=" + quote(json.dumps({"date_from": "2026-04-01", "date_to": "2026-12-18"})), 2500)
    await s.vis("dikhao", 30000)
    n0 = len(s.sent)
    await s.tap("dikhao-chip-full.projects.overview")
    await s.page.wait_for_timeout(3000)
    asked = [p for _, p in s.sent[n0:] if p.startswith("/reports/full.projects.overview")]
    say("carry-site-performance→overview", asked and "date_" not in asked[0] and not await ids(s, "report-filter-"), f"asked {asked[:1]}")
    await s.tap("back-button")
    # 5. Settings: the guide line
    await s.nav("/profile", 2000)
    g = await s.page.locator('[data-testid="settings-guide"]:visible').first.inner_text()
    # Phase 61b: the line shows the website's guide (5.6.0 since 2026-12-18) and the info dot when it is newer than the app's
    srv = s.api("/version")[1].get("guide_version", "")
    say("settings-guide", f"Guide {srv} " in g and await s.vis("settings-guide-newer", 1500) == (srv != "5.5.1"), f"{g.strip()} (server {srv})")
    await s.stop()


async def main():
    os.makedirs("/tmp/p61", exist_ok=True)
    async with async_playwright() as pw:
        await kharch(pw)
        await owner(pw)
    print(sum(v["ok"] for v in OUT.values()), "pass /", len(OUT))


asyncio.run(main())
