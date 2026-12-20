"""Phase 64 JRN-940 / JRN-941 (test-side): the "+" sheet shows the masters rows and one muted "Entry — coming soon" row
(no entry-form rows; tapping it does nothing), and a direct /create/daily-kharch address shows "Entry coming soon" with no
request to /create/*. Runs on the recorded snapshot (VERIFY_SNAPSHOT=1) or live (read-only; every non-GET blocked).
usage: [VERIFY_SNAPSHOT=1] python3 scripts/verify/check64.py
"""
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from core import Session  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

RES = []


def say(k, ok, note=""):
    RES.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + k + (" — " + str(note)[:300] if note else ""), flush=True)


async def plus(s):
    v = lambda t: s.page.locator(f'[data-testid="{t}"]:visible')  # noqa: E731
    await s.nav("/home", 1500)
    await v("tab-plus").first.click()
    await v("plus-sheet").first.wait_for(timeout=20000)
    await v("plus-entry-soon").first.wait_for(timeout=20000)
    await s.page.locator('[data-testid^="plus-master-"]:visible').first.wait_for(timeout=20000)
    masters = await s.page.locator('[data-testid^="plus-master-"]').evaluate_all("es => es.filter(e => e.getClientRects().length).map(e => e.dataset.testid)")
    forms = await s.page.locator('[data-testid^="plus-entry-"]').evaluate_all("es => es.map(e => e.dataset.testid)")
    text = (await v("plus-entry-soon").first.inner_text()).strip()
    await s.page.wait_for_timeout(1200)
    await s.page.screenshot(path="/tmp/p64/jrn940-open.png")
    url, n = s.page.url, len(s.sent)
    await v("plus-entry-soon").first.click(force=True)
    await s.page.wait_for_timeout(1200)
    still = (await v("plus-sheet").count() > 0, s.page.url == url, s.sent[n:])
    still = bool(still[0] and still[1] and not still[2])
    await s.page.screenshot(path="/tmp/p64/jrn940.png")
    say("JRN-940 + sheet: masters rows + one muted 'Entry — coming soon'; tap does nothing",
        masters and forms == ["plus-entry-soon"] and text == "Entry — coming soon" and still, f"masters {len(masters)}; entry rows {forms}; text {text!r}; unchanged after tap {still}")
    return len(masters)


async def direct(s):
    n = len(s.sent)
    await s.nav("/create/daily-kharch", 2500)
    ok = await s.vis("create-soon", 15000)
    line = (await s.page.locator('[data-testid="create-soon-line"]:visible').first.inner_text()).strip() if ok else None
    calls = [p for _, p in s.sent[n:] if p.startswith("/create")]
    await s.page.screenshot(path="/tmp/p64/jrn941.png")
    say("JRN-941 /create/daily-kharch → 'Entry coming soon', no /create request", ok and line == "Entry coming soon" and not calls, f"line {line!r}; /create calls {calls}")


async def main():
    os.makedirs("/tmp/p64", exist_ok=True)
    async with async_playwright() as pw:
        s = await Session("owner").start(pw)
        await s.enter()
        await plus(s)
        await direct(s)
        writes = [x for x in s.sent if x[0] not in ("GET", "OPTIONS")]
        say("Q-941 no writes", not writes and not s.blocked, f"writes {writes} blocked {s.blocked}")
        await s.stop()
    print(f"{sum(RES)} pass / {len(RES)}")
    sys.exit(0 if all(RES) else 1)


asyncio.run(main())
