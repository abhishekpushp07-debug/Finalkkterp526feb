"""F-62-3 (test-side, LIVE preview, read-only).
  1. WA2606 Owner: Category Kharch's category picker lists the website's choices; two picked (Food + Labour Work WK) →
     the ask carries both, and the drawn values = the website's answer.
  2. FU1750 site_a_viewer (read-only): a Full Report for a site outside their rights → the website's 403 line, calm.
  3. A transient break: the website's answer held as 502 once (test-side) → the app asks once more and draws; twice →
     "Thodi der baad dobara kholiye".
Log: /tmp/p62/live623.json
"""
import asyncio
import json
import os
import sys
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(__file__))
from core import Session  # noqa: E402
from harness import HARVEST, compare, expect  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

OUT = {}
SHOTS = os.path.join(os.path.dirname(__file__), "..", "..", "reports-check")
RANGE = {"date_from": "2020-01-01", "date_to": "2026-12-18"}


def say(k, ok, note=""):
    OUT[k] = {"ok": bool(ok), "note": str(note)[:600]}
    print(("PASS " if ok else "FAIL ") + k + (" — " + str(note)[:260] if note else ""), flush=True)
    json.dump(OUT, open("/tmp/p62/live623.json", "w"), indent=1, default=str)


async def asked_of(s, n0, prefix, t=40):
    for _ in range(t * 4):
        hit = [p for m, p in s.sent[n0:] if m == "GET" and p.startswith(prefix)]
        if hit:
            return hit[-1]
        await asyncio.sleep(0.25)
    return None


async def kharch(pw):
    s = Session("WA2606")
    await s.start(pw)
    await s.enter()
    n0 = len(s.sent)
    await s.nav("/report/category-kharch?p=" + quote(json.dumps(RANGE)), 3000)
    first = await asked_of(s, n0, "/reports/category-kharch")
    st, ans = await s.answer(first, 0)
    choices = ans["applied"]["choices"]["categories"]
    await s.vis("report-filters", 30000)
    await s.tap("report-filters")
    await s.vis("filter-panel", 8000)
    await s.tap("filter-categories")
    await s.vis("multi-picker", 15000)
    await s.page.wait_for_timeout(1000)
    items = await s.page.evaluate("() => [...document.querySelectorAll('[data-testid^=\"multi-picker-item-\"]')].filter(e => e.checkVisibility()).map(e => [e.dataset.testid.slice(18), e.innerText.trim()])")
    say("kharch-picker-lists-choices", sorted(i for i, _ in items) == sorted(c["id"] for c in choices) and all(n in t for (_, t), n in zip(sorted(items), [c["name"] for c in sorted(choices, key=lambda c: c["id"])])),
        f"picker {items}; website {[(c['id'], c['name']) for c in choices]}")
    pick = [c["id"] for c in choices if c["name"] in ("Food", "Labour Work WK")]
    for cid in pick:
        await s.page.locator(f'[data-testid="multi-picker-item-{cid}"]:visible').first.click(force=True)
    await s.tap("multi-picker-done")
    n0 = len(s.sent)
    await s.tap("filter-apply")
    asked = await asked_of(s, n0, "/reports/category-kharch")
    st, body = await s.answer(asked, 0)
    await s.page.wait_for_timeout(2500)
    h = await s.page.evaluate(HARVEST, 300)
    exp, _ = expect(body["blocks"], "b")
    n, bad = compare(exp, h["got"])
    rows = [r["category"] for r in body["blocks"][1]["rows"]]
    say("kharch-two-categories", st == 200 and sorted(rows) == ["Food", "Labour Work WK"] and not bad,
        f"asked {asked}; website rows {rows}; {n} values, {len(bad)} differ {bad[:2]}")
    await s.page.screenshot(path=f"{SHOTS}/f623-kharch-categories.png")
    OUT["_values"] = {"n": n, "differ": len(bad)}
    # 3. one passing break: the app asks once more by itself (the 502 is made here, test-side; the website is not touched)
    hits = {"n": 0}

    async def once(route):
        hits["n"] += 1
        if hits["n"] <= hold["n"]:
            return await route.fulfill(status=502, content_type="text/html", body="bad gateway")
        await route.fallback()

    hold = {"n": 1}
    await s.page.route("**/api/owner-app/v1/reports/category-kharch*", once)
    await s.nav("/home", 1500)
    await s.nav("/report/category-kharch?p=" + quote(json.dumps({**RANGE, "date_from": "2021-01-01"})), 1000)
    await s.page.wait_for_timeout(4000)
    ok = await s.vis("report-list", 20000) and not await s.page.get_by_text("Thodi der baad dobara kholiye").count()
    say("break-once-asked-again", ok and hits["n"] == 2, f"asks {hits['n']}, drawn {ok}")
    hits["n"], hold["n"] = 0, 9
    await s.nav("/home", 1500)
    await s.nav("/report/category-kharch?p=" + quote(json.dumps({**RANGE, "date_from": "2022-01-01"})), 1000)
    try:
        await s.page.locator("text=Thodi der baad dobara kholiye >> visible=true").first.wait_for(timeout=20000)
        seen = True
    except Exception:  # noqa: BLE001
        seen = False
    await s.page.wait_for_timeout(1500)
    say("break-twice-guide-line", seen and hits["n"] == 2, f"asks {hits['n']} (no loop)")
    await s.page.screenshot(path=f"{SHOTS}/f623-break-line.png")
    await s.stop()


async def viewer(pw):
    s = Session("FU1750-viewer")
    await s.start(pw)
    await s.enter()
    cat = s.api("/catalog")[1]
    has = any(r["id"] == "full.financial.bills-analysis" for g in cat["groups"] for r in g["reports"])
    sites = s.api("/lists/sites?limit=50")[1].get("items", [])
    own = next((x["id"] for x in sites if x["name"] == "Full175 Site A"), None)
    office = "043c81f8-38ac-4a8a-b99a-c4312b2f4244"  # "Full175 Office", read from the FU1750 Owner's site list (GET)
    n0 = len(s.sent)
    await s.nav("/report/full.financial.bills-analysis?p=" + quote(json.dumps({"site": office})), 3000)
    asked = await asked_of(s, n0, "/reports/full.financial.bills-analysis")
    st, body = await s.answer(asked, 0) if asked else (None, None)
    await s.page.wait_for_timeout(2500)
    shown = await s.page.get_by_text("You don't have access to this site").count()
    say("site-403-website-line", has and st == 403 and shown > 0 and not await s.page.locator('[data-testid^="row-"]:visible').count(),
        f"catalog lists it {has}; own sites {[x['name'] for x in sites]}; asked {asked} → {st} {body}; line on screen {shown}")
    await s.page.screenshot(path=f"{SHOTS}/f623-site-403.png")
    if own:
        n0 = len(s.sent)
        await s.nav("/home", 1200)
        await s.nav("/report/full.financial.bills-analysis?p=" + quote(json.dumps({"site": own})), 3000)
        a2 = await asked_of(s, n0, "/reports/full.financial.bills-analysis")
        st2, _ = await s.answer(a2, 0) if a2 else (None, None)
        say("site-own-opens", st2 == 200 and await s.vis("report-list", 20000), f"asked {a2} → {st2}")
    await s.stop()


async def main():
    os.makedirs("/tmp/p62", exist_ok=True)
    async with async_playwright() as pw:
        for k, fn in (("kharch", kharch), ("viewer", viewer)):
            if sys.argv[1:] and k not in sys.argv[1:]:
                continue
            try:
                await fn(pw)
            except Exception as e:  # noqa: BLE001
                say(f"{k}-error", False, str(e)[:300])
            await asyncio.sleep(8)
    print(sum(v.get("ok", False) for k, v in OUT.items() if not k.startswith("_")), "pass /", len([k for k in OUT if not k.startswith("_")]))


asyncio.run(main())
