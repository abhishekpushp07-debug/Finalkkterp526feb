"""Phase 68 journeys (test-side, snapshot + one fixture answer, read-only).
JRN-1020 Staff Salary & Advance: explanation behind "Yeh report kya batata hai", first figure ≤ 60 px below the header, tap
  shows the website text whole. JRN-1021 a long note after the first figure: 2 lines + "aur padho", opens in place.
JRN-1022/1023 fixture (the recorded Other Income answer with: a headline, a facts block of 8, tiles with pct 45 / -12 / 130,
  a "Biggest 5%" count and a money tile): one hero; 6 facts + "sab dekho" → 8; bars 45 % / capped with markers; none on the
  count or money; numbers unchanged. Light and dark pictures in reports-check/audit68/journeys/.
usage: VERIFY_SNAPSHOT=1 python3 scripts/verify/check68.py
"""
import asyncio
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from core import CORS, Session, snap  # noqa: E402
from fold68 import FOLD  # noqa: E402
from harness import norm  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

RES = []
SHOTS = os.path.join(os.path.dirname(__file__), "..", "..", "reports-check", "audit68", "journeys")
os.makedirs(SHOTS, exist_ok=True)


def say(k, ok, note=""):
    RES.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + k + (" — " + str(note)[:260] if note else ""), flush=True)


def fixture():
    body = json.loads(json.dumps(snap("owner", "/reports/register.other-income")[1]))
    facts = {"type": "facts", "title": "Facts", "items": [[f"Fact {i}", f"Value {i}"] for i in range(7)] + [["Checked %", "4.55%"]]}
    tiles = {"type": "tiles", "title": "Percents", "items": [
        {"label": "Achieved %", "value": 45, "kind": "pct"}, {"label": "Net Margin %", "value": -12, "kind": "pct"},
        {"label": "Bills as % of Net Receipt", "value": 130, "kind": "pct"}, {"label": "Biggest 5%", "value": 146, "kind": "count"},
        {"label": "Paid", "value": 1200.5, "kind": "money2"}]}
    head = {"type": "headline", "label": "Net profit", "value": 1234.5, "kind": "money2", "sub": "Website sub line"}
    body["blocks"] = [head, tiles, facts]
    body["entities"] = None
    return body


async def fold(s):
    return await s.page.evaluate("""() => { const v = e => e && e.checkVisibility();
      const h = Math.max(...[...document.querySelectorAll('[data-testid="back-button"],[data-testid="report-title"]')].filter(v).map(e => e.getBoundingClientRect().bottom));
      const f = [...document.querySelectorAll('[data-testid$="-value"],[data-testid$="-amount"]')].filter(v).map(e => e.getBoundingClientRect().top).filter(y => y > h).sort((a, b) => a - b)[0];
      return [Math.round(h), Math.round(f)]; }""")


async def staff(s, dark):
    since = len(s.got)
    await s.nav("/all-reports", 300)
    await s.nav("/report/quick.people.staff-advance", 3500)
    body = next(b for p, st, b in reversed(s.got[since:]) if p.split("?")[0] == "/reports/quick.people.staff-advance")
    lead = [b["text"] for b in body["blocks"][: next(i for i, b in enumerate(body["blocks"]) if b["type"] in ("tiles", "table", "headline", "facts"))] if b["type"] == "note"]
    h, f = await fold(s)
    px = (await s.page.evaluate(FOLD))["px"]
    hidden = True
    for t in lead:
        hidden = hidden and await s.page.locator('[data-testid="report-list"]:visible').first.get_by_text(t[:40], exact=False).count() == 0
    await s.page.screenshot(path=f"{SHOTS}/staff-advance{'.dark' if dark else ''}.png")
    await s.tap("report-about")
    await s.page.wait_for_timeout(400)
    shown = [await s.page.locator(f'[data-testid="report-about-text-{i}"]').first.inner_text() for i in range(len(lead) + (1 if body.get("tagline") else 0))]
    await s.page.screenshot(path=f"{SHOTS}/staff-advance.open{'.dark' if dark else ''}.png")
    whole = all(any(norm(t) == norm(x) for x in shown) for t in lead)
    say(f"JRN-1020 Staff Salary & Advance ({'dark' if dark else 'light'}): {len(lead)} notes hidden, {px} px of explanation text above the first figure, ⓘ shows them whole",
        lead and hidden and px <= 60 and whole, f"header {h} → first figure {f} (filter pill, table name and column names between)")


async def long_note(s):
    await s.nav("/all-reports", 300)
    await s.nav("/report/full.projects.site-performance", 3500)
    m = s.page.locator('[data-testid^="block-b-"][data-testid$="-more"]:visible').first
    for _ in range(20):
        if await m.count():
            break
        await s.page.mouse.move(195, 500)
        await s.page.mouse.wheel(0, 500)
        await s.page.wait_for_timeout(250)
    tid = (await m.get_attribute("data-testid"))[: -len("-more")]
    note = s.page.locator(f'[data-testid="{tid}"]').first
    h0 = (await note.bounding_box())["height"]
    await m.scroll_into_view_if_needed()
    await s.page.screenshot(path=f"{SHOTS}/long-note.png")
    await m.click()
    await s.page.wait_for_timeout(300)
    h1 = (await note.bounding_box())["height"]
    say("JRN-1021 a long note: 2 lines + aur padho, opens in place", 30 <= h0 <= 36 and h1 > h0 * 2 and not await s.page.locator(f'[data-testid="{tid}-more"]').count(), f"{h0:.0f} → {h1:.0f} px")


async def fixture_checks(s):
    await s.page.route("**/owner-app/v1/reports/register.other-income", lambda r: r.fulfill(status=200, headers=CORS, json=fixture()))
    await s.nav("/all-reports", 300)
    await s.nav("/report/register.other-income", 3000)
    hv = await s.page.locator('[data-testid="block-b-0-value"]').first.inner_text()
    say("JRN-1022 headline: one hero + label + sub", hv == "₹1,234.50" and await s.page.get_by_text("Website sub line").count() == 1, hv)
    n6 = await s.page.locator('[data-testid^="block-b-2-item-"][data-testid$="-value"]').count()
    await s.page.locator('[data-testid="block-b-2"]').first.scroll_into_view_if_needed()
    await s.page.screenshot(path=f"{SHOTS}/facts-bars.png")
    await s.tap("block-b-2-all")
    await s.page.wait_for_timeout(300)
    n8 = await s.page.locator('[data-testid^="block-b-2-item-"][data-testid$="-value"]').count()
    xs = await s.page.evaluate("""() => [...document.querySelectorAll('[data-testid^="block-b-2-item-"][data-testid$="-value"]')].map(e => Math.round(e.getBoundingClientRect().right))""")
    say("JRN-1022 facts: 6 + sab dekho → all 8, values on one right edge", n6 == 6 and n8 == 8 and len(set(xs)) == 1, f"{n6} → {n8} · right edges {sorted(set(xs))}")
    bars = await s.page.evaluate("""() => [0, 1, 2, 3, 4].map(i => { const t = document.querySelector(`[data-testid="block-b-1-tile-${i}-bar"]`); const v = document.querySelector(`[data-testid="block-b-1-tile-${i}-value"]`);
      if (!t) return [null, v && v.innerText]; const f = t.firstElementChild.getBoundingClientRect().width / t.getBoundingClientRect().width;
      return [Math.round(f * 100), v.innerText, !!document.querySelector(`[data-testid="block-b-1-tile-${i}-bar-over"]`), !!document.querySelector(`[data-testid="block-b-1-tile-${i}-bar-under"]`)]; })""")
    fact_bar = await s.page.locator('[data-testid="block-b-2-item-7-bar"]').count()
    ok = bars[0][:2] == [45, "45.0 %"] and bars[1][:2] == [0, "-12.0 %"] and bars[1][3] and bars[2][:2] == [100, "130.0 %"] and bars[2][2] and bars[3][0] is None and bars[4][0] is None
    say("JRN-1023 bars: 45 % filled; -12 and 130 capped with a marker; numbers unchanged; none on a count or money", ok and fact_bar == 1, bars)
    await s.page.unroute("**/owner-app/v1/reports/register.other-income")


async def main():
    async with async_playwright() as pw:
        for dark in (False, True):
            s = await Session("owner").start(pw)
            if dark:
                await s.page.emulate_media(color_scheme="dark")
            await s.enter()
            for step in ([staff] if dark else [staff, long_note, fixture_checks]):
                try:
                    await step(s, dark) if step is staff else await step(s)
                except Exception as e:  # noqa: BLE001
                    say(step.__name__, False, repr(e)[:240])
            say(f"no writes ({'dark' if dark else 'light'})", not [x for x in s.sent if x[0] not in ("GET", "OPTIONS")] and not s.blocked)
            await s.stop()
    print(f"{sum(RES)} pass / {len(RES)}")


asyncio.run(main())
