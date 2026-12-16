"""Phase 38 live journeys JRN-380…387 (guide 5.2.0). Test-side only; reads only (writes blocked by core).
usage: python3 scripts/verify/live38.py   → /tmp/verify/live38.json + reports-check/p38-*.png
"""
import asyncio
import re
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from core import Session  # noqa: E402
from live37 import OUT, SHOTS, chips, ids_on, last_ask, line_ids, parity, reps  # noqa: E402,F401
import live37  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

live37.OUT.clear()


def say(k, ok, note):
    live37.say(k, ok, note)
    json.dump(live37.OUT, open("/tmp/verify/live38.json", "w"), indent=1, default=str)


async def ids(s, prefix):
    return await s.page.evaluate("(p) => [...document.querySelectorAll('[data-testid]')].map(e => e.dataset.testid).filter(t => t.startsWith(p))", prefix)


async def owner(pw):
    s = await Session("owner").start(pw)
    await s.enter()
    _, cat, _ = s.api("/catalog")
    have = {r["id"] for r in reps(cat)}
    naye = cat.get("naye") or {}
    await s.nav("/home", 3500)
    # JRN-381 stories row
    row = await ids(s, "story-")
    row = [t for t in row if not t.startswith(("story-count", "story-name", "story-head", "story-card", "story-page", "stories")) and not t.endswith("-new")]
    await s.page.locator('[data-testid="story-important"]').first.click(force=True)
    await s.page.wait_for_timeout(3000)
    cards = await s.page.evaluate("() => [...document.querySelectorAll('[data-testid=\"story-page-important\"] [data-testid^=\"story-card-\"]')].map(e => e.dataset.testid.slice(11)).filter(t => !t.endsWith('-needs'))")
    want = [line["report"] for g in naye["groups"] if g["key"] == naye["story"]["group"] for line in g["reports"]]
    await s.page.screenshot(path=f"{SHOTS}/p38-live-important-story.png")
    say("JRN-381", len(row) > 1 and row[1] == "story-important" and row[0] == "story-wallet" and cards[: len(want)] == want, f"row {row[:4]}; story cards {cards[:8]} want {want}")
    await s.page.go_back()
    await s.page.wait_for_timeout(2500)
    # JRN-380 Naye section
    await s.page.locator('[data-testid="naye"]').first.scroll_into_view_if_needed()
    groups = await ids(s, "naye-group-")
    cardsh = await ids(s, "naye-card-")
    lines = await ids(s, "naye-line-")
    await s.page.screenshot(path=f"{SHOTS}/p38-live-naye.png")
    wg = [g["key"] for g in naye["groups"]]
    wc = [line["report"] for line in naye["groups"][0]["reports"]]
    wl = [line["report"] for g in naye["groups"][1:] for line in g["reports"]]
    leak = [t for t in cardsh + lines if t.split("-", 2)[2] not in have]
    say("JRN-380", [g[len("naye-group-"):] for g in groups] == wg and [c[len("naye-card-"):] for c in cardsh] == wc and [x[len("naye-line-"):] for x in lines] == wl and not leak,
        f"groups {wg}; cards {len(cardsh)}/{len(wc)}; lines {len(lines)}/{len(wl)}; outside catalog {leak}")
    # JRN-382 Site Performance + Project Overview
    sp = next(r for r in reps(cat) if r["id"] == "full.projects.site-performance")
    view = (sp.get("dikhao") or [None])[0]
    mark = len(s.got)
    await s.page.locator('[data-testid="naye-card-full.projects.site-performance"]').first.click(force=True)
    await last_ask(s, sp["id"], mark)
    await s.page.wait_for_timeout(2500)
    c = await chips(s)
    mark = len(s.got)
    await s.page.locator(f'[data-testid="dikhao-chip-{view["id"]}"]').first.click(force=True)
    a1 = await last_ask(s, view["id"], mark)
    await s.page.wait_for_timeout(2500)
    n, bad = await parity(s, a1[2]) if a1 and a1[1] == 200 else (0, ["no answer"])
    await s.page.screenshot(path=f"{SHOTS}/p38-live-site-performance-view.png")
    say("JRN-382", [x[0] for x in c] == [sp["id"], view["id"]] and a1 and not bad, f"chips {[x[2] for x in c]}; {view['id']} values {n - len(bad)}/{n} {bad[:2]}")
    # JRN-383 Aur reports report with dikhao
    mr = next(r for g in cat["more"] for r in g["reports"] if r.get("dikhao"))
    await s.nav("/all-reports", 400)
    await s.nav(f"/report/{mr['id']}", 4500)
    c = await chips(s)
    say("JRN-383", [x[0] for x in c] == [mr["id"], *[v["id"] for v in mr["dikhao"]]], f"{mr['id']} chips {[x[2] for x in c]}")
    # JRN-386 Settings (+ an intercepted newer minor)
    await s.nav("/profile", 2500)
    g1 = await s.page.locator('[data-testid="settings-guide"]').inner_text()
    dot1 = await s.page.locator('[data-testid="settings-guide-newer"]').count()

    async def newer(route):
        r = await route.fetch()
        j = await r.json()
        j["guide_version"] = "5.3.0"
        await route.fulfill(status=200, json=j)
    s3 = await Session("owner").start(pw)
    await s3.page.route("**/api/owner-app/v1/version", newer)
    await s3.enter()
    await s3.nav("/profile", 3500)
    g2 = await s3.page.locator('[data-testid="settings-guide"]').inner_text()
    dot2 = await s3.page.locator('[data-testid="settings-guide-newer"]').count()
    await s3.page.screenshot(path=f"{SHOTS}/p38-live-settings-newer.png")
    await s3.nav("/home", 3000)
    works = await s3.page.locator('[data-testid^="grid-"]').count() > 0
    await s3.stop()
    say("JRN-386", "5.2.0" in g1 and dot1 == 0 and "5.3.0" in g2 and dot2 == 1 and works, f"'{g1}' dot {dot1}; newer: '{g2}' dot {dot2}; Home works {works}")
    # JRN-384 a form_of line (intercepted naye)
    fv = view["id"]

    async def form(route):
        r = await route.fetch()
        j = await r.json()
        j["naye"]["groups"][1]["reports"].insert(0, {"report": fv, "name": view["name"], "form_of": sp["id"]})
        await route.fulfill(status=200, json=j)
    s2 = await Session("owner").start(pw)
    await s2.page.route("**/api/owner-app/v1/catalog", form)
    await s2.enter()
    await s2.nav("/home", 3500)
    ln = s2.page.locator(f'[data-testid="naye-line-{fv}"]').first
    await ln.scroll_into_view_if_needed()
    mark = len(s2.got)
    await ln.click(force=True)
    a = await last_ask(s2, fv, mark)
    await s2.page.wait_for_timeout(2500)
    c = await chips(s2)
    say("JRN-384", a and a[1] == 200 and f"/report/{fv}" in s2.page.url and not c, f"opened {s2.page.url[-50:]}; asked {a[0] if a else None}; chooser {c}")
    await s2.stop()
    # JRN-387 regression: Home grid / Checking / masters / Universal
    await s.nav("/home", 3000)
    grid = await ids_on(s, "grid-", 6)
    g_leak = sorted(t[5:] for t in grid if t != "grid-all-reports" and t[5:] not in have)
    await s.nav("/all-reports", 2500)
    home_lines = {re.sub(r"-also-\d+$", "", t) for t in await ids_on(s, "all-reports-line-home-", 30)}
    await s.nav("/checking", 3500)
    chk_ok = await s.page.locator('[data-testid="checking"]').count() > 0
    await s.nav("/master/item", 3500)
    m_ok = await s.page.locator('[data-testid^="master-row-"]').count() > 0
    await s.nav("/book/make", 3500)
    u_ok = await s.page.locator('[data-testid="book-maker"]').count() > 0
    say("JRN-387", not g_leak and chk_ok and m_ok and u_ok and len(home_lines) == sum(len([r for r in g["reports"] if r.get("available")]) for g in cat["home"]),
        f"grid {sorted(t[5:] for t in grid)}; outside {g_leak}; Home lines {len(home_lines)}; checking {chk_ok}; masters {m_ok}; universal {u_ok}")
    await s.sign_out()
    await s.stop()


async def supervisor(pw):
    s = await Session("super").start(pw)
    await s.enter()
    await s.nav("/home", 3500)
    nn = await s.page.locator('[data-testid="naye"]').count()
    st = await s.page.locator('[data-testid="story-important"]').count()
    await s.nav("/all-reports", 3500)
    none = await s.page.locator('[data-testid="all-reports-none"]').inner_text() if await s.page.locator('[data-testid="all-reports-none"]').count() else ""
    await s.page.screenshot(path=f"{SHOTS}/p38-live-supervisor-all-reports.png")
    say("JRN-385", nn == 0 and st == 0 and "Aapke liye abhi koi report nahi" in none, f"naye {nn}, important story {st}, All Reports '{none}'")
    await s.sign_out()
    await s.stop()


async def main():
    async with async_playwright() as pw:
        await owner(pw)
        if "--owner" not in sys.argv:
            await supervisor(pw)


asyncio.run(main())
