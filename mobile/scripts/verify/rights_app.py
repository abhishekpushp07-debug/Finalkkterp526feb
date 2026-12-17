"""Phase 22 pockets 1, 2, 5, 6, 7, 11 (app side, live): per ST7301 role the app offers only what the website allows.
Home grid / other books / story targets ⊆ catalog; Naye shown iff the catalog has Naye lines; the Universal maker only
when /universal/options answers 200; Masters list = masters with can.see; "+ add" on a master iff can.add; the plus
sheet = masters with can.add; a forced non-catalog report shows the website's own line; a rights change mid-session
(next answer 403) is followed. Expected values: /tmp/verify/rights_more.json (rights_more.py, same day).
usage: python3 scripts/verify/rights_app.py -> /tmp/verify/rights_app.json
"""
import asyncio
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))
from core import Session  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

WANT = json.load(open("/tmp/verify/rights_more.json"))
res = {}


async def ids(s, prefix):
    return await s.page.evaluate("(p) => [...new Set([...document.querySelectorAll('[data-testid^=\"' + p + '\"]')].map(e => e.dataset.testid))]", prefix)


async def run(pw, role, key):
    w = WANT[f"ST7301/{key}"]
    s = await Session(role).start(pw)
    await s.enter()
    await s.page.get_by_test_id("home").wait_for(timeout=40000)
    await s.page.wait_for_timeout(3500)
    _, cat, _ = s.api("/catalog")
    have = {x["id"] for g in cat.get("groups", []) for x in g.get("reports", [])}
    out = {}
    targets = [t.split("-", 1)[1] for t in await ids(s, "grid-") if t != "grid-all-reports"] + [t[len("other-book-"):] for t in await ids(s, "other-book-")]
    out["home_targets_outside_catalog"] = [t for t in targets if t not in have]
    out["naye_shown"] = await s.page.locator('[data-testid="naye"]').count() > 0
    out["naye_ok"] = out["naye_shown"] == (w["naye_lines"] > 0)
    out["books_open_ok"] = (await s.page.locator('[data-testid="books-open"]').count() > 0) == (w["universal"] == 200)
    await s.nav("/masters", 3000)
    shown = {t[len("masters-"):] for t in await ids(s, "masters-") if not t.endswith("-icon") and not t.startswith("masters-none") and t not in ("masters-error", "masters-sub", "masters-title")}
    see = {k for k, v in w["masters_can"].items() if "s" in v}
    out["masters_list_ok"] = shown == see
    out["masters_diff"] = [sorted(shown - see)[:6], sorted(see - shown)[:6]]
    bad = []
    for k in sorted(see):
        await s.nav(f"/master/{k}", 2200)
        if (await s.page.locator('[data-testid="master-add"]:visible').count() > 0) != ("a" in w["masters_can"][k]):
            bad.append(k)
    out["master_add_wrong"] = bad
    await s.nav("/home", 2500)
    await s.tap("tab-plus")
    await s.page.wait_for_timeout(1500)
    plus = {t[len("plus-master-"):] for t in await ids(s, "plus-master-")}
    add = {k for k, v in w["masters_can"].items() if "a" in v}
    out["plus_ok"] = plus == add and (bool(add) or await s.page.locator('[data-testid="plus-sheet-none"]').count() > 0)
    await s.page.keyboard.press("Escape")
    await s.page.wait_for_timeout(800)
    # Pocket 11 (owner): the website takes a right away mid-session -> the next answer is 403 and the app shows that line
    if role == "owner":
        async def gone(route):
            if route.request.method == "GET":
                return await route.fulfill(status=403, headers={"Access-Control-Allow-Origin": "*"}, json={"detail": "This report is not in your access."})
            await route.fallback()
        await s.page.route("**/reports/current-status*", gone)
        await s.nav("/report/current-status", 4000)
        t = await s.page.locator('[data-testid="report-error"]:visible').last.inner_text() if await s.page.locator('[data-testid="report-error"]:visible').count() else ""
        out["rights_change_followed"] = "not in your access" in t
        out["rights_change_line"] = t[:80] or await s.page.evaluate("() => document.body.innerText.slice(0, 200)")
        await s.page.unroute("**/reports/current-status*")
    # Pocket 2: a report outside the catalog, opened by address -> the website's own refusal line
    outside = next((i for i in open("/tmp/verify/all_ids.txt").read().split() if i not in have), "zz.not-a-report")
    await s.nav(f"/report/{outside}", 4000)
    line = await s.page.locator('[data-testid="report-error"]:visible').first.inner_text() if await s.page.locator('[data-testid="report-error"]:visible').count() else ""
    out["forced"] = {"id": outside, "line": line.strip()[:90], "ok": bool(line.strip()) and (outside.startswith("zz.") or "not in your access" in line)}
    await s.page.screenshot(path=f"/app/mobile/reports-check/p22-{key}-last.png")
    await s.sign_out()
    out["writes_blocked"] = s.blocked[:5]
    out["errors"] = s.errors[:5]
    await s.stop()
    res[key] = out
    print(key, json.dumps(out)[:400], flush=True)


async def main():
    async with async_playwright() as pw:
        for role, key in [x for x in (("owner", "owner"), ("checker", "checker"), ("super", "supervisor")) if not os.environ.get("ONLY") or x[1] == os.environ["ONLY"]]:
            await run(pw, role, key)
            time.sleep(7)
    json.dump(res, open("/tmp/verify/rights_app.json", "w"), indent=1)


asyncio.run(main())
