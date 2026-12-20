"""Phase 66 JRN-981 (test-side, snapshot + a fixture answer, read-only): every website `open` kind from a card (tile), a row,
a chip (tab tile) and a facts-sheet field. The fixture is the recorded Other Income Register with one tile block, one tab
block and one table whose items carry: report + params (wallet-ledger), entry, checking entry, master row, and an unknown
kind (a website page path). Expected: report → GET /reports/wallet-ledger?<the open's params>; entry and checking →
/entry asking that entry's path; master → /master/unit; unknown → "Yeh rasta abhi phone par nahi hai", same screen.
usage: VERIFY_SNAPSHOT=1 python3 scripts/verify/check66b.py
"""
import asyncio
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from core import CORS, Session, snap  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

RES = []
OPENS = {
    "report": {"report": "wallet-ledger", "params": {"wallet": "w1", "date_from": "2026-12-01", "date_to": "2026-12-13"}, "title": "Wallet"},
    "entry": {"entry": {"module": "other-income", "id": "oi1"}, "path": "/entries/other-income/oi1", "title": "OI00078"},
    "checking": {"checking": {"module": "expenses", "id": "e1"}, "title": "EXP00002"},
    "master": {"master": {"key": "unit", "id": "u1"}, "title": "Bag"},
    "unknown": {"path": "/other-income/oi1"},
}
KINDS = list(OPENS)


def say(k, ok, note=""):
    RES.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + k + (" — " + str(note)[:240] if note else ""), flush=True)


def fixture():
    body = json.loads(json.dumps(snap("owner", "/reports/register.other-income")[1]))
    tiles = {"type": "tiles", "title": "Kinds", "items": [{"label": k, "value": i + 1, "kind": "count", "open": o} for i, (k, o) in enumerate(OPENS.items())]}
    tabs = {"type": "tiles", "title": "Tabs", "items": [{"label": f"tab {k}", "value": 1, "kind": "count", "on": False, "open": o} for k, o in OPENS.items()]}
    table = {"type": "table", "title": "Kinds table", "columns": [{"key": "k", "label": "kind", "kind": "text"}, {"key": "n", "label": "n", "kind": "count"}],
             "rows": [{"k": k, "n": i, "_open": o} for i, (k, o) in enumerate(OPENS.items())], "page": {"offset": 0, "limit": 100, "total": 5, "more": False}}
    body["blocks"] = [tiles, tabs, table]
    body["entities"] = None
    return body


def landed(kind, s, n, url0):
    asked = [p for _, p in s.sent[n:]]
    url = s.page.url
    if kind == "report":
        return any(p == "/reports/wallet-ledger?wallet=w1&date_from=2026-12-01&date_to=2026-12-13" for p in asked), asked[:3]
    if kind == "entry":
        return "/entry" in url and "/entries/other-income/oi1" in asked, url
    if kind == "checking":
        return "/entry" in url and "/entries/expenses/e1" in asked, url
    if kind == "master":
        return "/master/unit" in url, url
    return url == url0, url


async def check(s, how, kind, tid):
    await s.nav("/all-reports", 300)
    await s.nav("/report/register.other-income", 3000)
    el = s.page.locator(f'[data-testid="{tid}"]:visible').first
    await el.evaluate("e => e.scrollIntoView({block: 'center'})")
    url0, n = s.page.url, len(s.sent)
    if how == "facts-sheet field":
        b = await el.bounding_box()
        await s.page.mouse.move(b["x"] + 20, b["y"] + b["height"] / 2)
        await s.page.mouse.down()
        await s.page.wait_for_timeout(800)
        await s.page.mouse.up()
        await s.page.locator('[data-testid="facts-sheet-item-0"]').first.click()
    else:
        await el.click()
    await s.page.wait_for_timeout(1800)
    ok, where = landed(kind, s, n, url0)
    sheet = await s.page.locator('[data-testid="facts-sheet"]').count() > 0
    if kind == "unknown" and how != "facts-sheet field":  # no chevron, so the tap shows the facts sheet with the link line
        ok = ok and sheet
    elif kind == "unknown":
        ok = ok and await s.page.get_by_text("Yeh rasta abhi phone par nahi hai").count() > 0
    say(f"JRN-981 {how} · {kind}", ok, where)
    if await s.page.locator('[data-testid="facts-sheet"]').count():
        await s.page.keyboard.press("Escape")
        await s.page.wait_for_timeout(400)


async def main():
    body = fixture()
    async with async_playwright() as pw:
        s = await Session("owner").start(pw)
        await s.enter()
        await s.page.route("**/owner-app/v1/reports/register.other-income", lambda r: r.fulfill(status=200, headers=CORS, json=body))
        for i, k in enumerate(KINDS):
            await check(s, "card", k, f"block-b-0-tile-{i}")
            await check(s, "chip", k, f"block-b-1-tile-{i}")
            await check(s, "row", k, f"row-b-2-r{i}")
            if k != "unknown":  # an unknown row opens its facts sheet on tap; its link line is the field check
                await check(s, "facts-sheet field", k, f"row-b-2-r{i}")
        await check(s, "facts-sheet field", "unknown", "row-b-2-r4")
        say("no writes", not [x for x in s.sent if x[0] not in ("GET", "OPTIONS")] and not s.blocked, s.blocked)
        await s.stop()
    print(f"{sum(RES)} pass / {len(RES)}")


asyncio.run(main())
