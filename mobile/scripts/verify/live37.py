"""Phase 37 live journeys JRN-370…379 on the preview (guide 5.1.0). Test-side only; reads only (writes blocked by core).

usage: python3 scripts/verify/live37.py            → /tmp/verify/live37.json + reports-check/p37-*.png
"""
import asyncio
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))
from core import Session  # noqa: E402
from harness import HARVEST, ask, compare, expect, opens  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

SHOTS = "/app/mobile/reports-check"
OUT = {}
BASE = "full.financial.payments-analysis"


def reps(cat):
    return [r for g in cat["groups"] for r in g["reports"] if r.get("available")]


def say(k, ok, note):
    OUT[k] = {"result": "PASS" if ok else "FAIL", "note": note, "at": time.strftime("%H:%M:%S")}
    print(k, OUT[k]["result"], str(note)[:300], flush=True)
    json.dump(OUT, open(os.environ.get("LIVE_OUT", "/tmp/verify/live37.json"), "w"), indent=1, default=str)


async def ids_on(s, prefix, steps=40):
    got = set()
    for _ in range(steps):
        got |= set(await s.page.evaluate("(p) => [...document.querySelectorAll('[data-testid]')].map(e => e.dataset.testid).filter(t => t.startsWith(p))", prefix))
        await s.page.mouse.move(195, 500)
        await s.page.mouse.wheel(0, 600)
        await s.page.wait_for_timeout(250)
    return got


def line_ids(lines, cat):
    out = set()
    home = {f"home-{g['key']}-{r['n']}": r["report"] for g in cat["home"] for r in g["reports"]}
    for t in lines:
        k = t[len("all-reports-line-"):]
        k = re.sub(r"-also-\d+$", "", k)
        if k in home:
            out.add(home[k])
        elif k.startswith("more-"):
            g = next((g for g in cat["more"] if k.startswith(f"more-{g['key']}-")), None)
            out.add(k[len(f"more-{g['key']}-"):] if g else k)
    return out


async def chips(s):
    return await s.page.evaluate("() => [...document.querySelectorAll('[data-testid^=\"dikhao-chip-\"]')].map(e => [e.dataset.testid.slice(12), e.getAttribute('aria-selected'), e.innerText.trim()])")


async def last_ask(s, rid, mark):
    for _ in range(40):
        a = [x for x in s.got[mark:] if x[0].split("?")[0] == f"/reports/{rid}"]
        if a:
            return a[-1]
        await s.page.wait_for_timeout(500)
    return None


async def parity(s, body):
    hh = await s.page.evaluate(HARVEST, 10)
    e, _ = expect(body["blocks"], "b")
    e = [x for x in e if x[3].get("kind") != "tfoot" and x[0] in hh["got"]]
    n, bad = compare(e, hh["got"])
    return n, bad


async def owner(pw):
    s = await Session("owner").start(pw)
    await s.enter()
    _, ver, _ = s.api("/version")
    _, cat, _ = s.api("/catalog")
    have = {r["id"] for r in reps(cat)}
    base = next(r for r in reps(cat) if r["id"] == BASE)
    # JRN-379 Settings
    await s.nav("/profile", 2500)
    txt = await s.page.locator("body").inner_text()
    m = re.search(r"Guide [^\n]*", txt)
    say("JRN-379", "Guide 5.1.0" in txt and ver.get("guide_version") == "5.1.0", f"website {ver.get('guide_version')}; app line {m.group(0) if m else None}")
    # JRN-370 All Reports
    await s.nav("/all-reports", 2500)
    lines = await ids_on(s, "all-reports-line-")
    shown = line_ids(lines, cat)
    more = {t for t in lines if t.startswith("all-reports-line-more-")}
    leak = sorted(x for x in shown if x and x not in have)
    await s.page.screenshot(path=f"{SHOTS}/p37-all-reports.png")
    box = s.page.locator('[data-testid="all-reports-search"]')
    found = []
    if await box.count():
        await s.page.mouse.wheel(0, -20000)
        await box.first.fill("payment")
        await s.page.wait_for_timeout(1200)
        found = await s.page.evaluate("() => [...document.querySelectorAll('[data-testid^=\"all-reports-line-\"]')].map(e => e.innerText.toLowerCase())")
        await box.first.fill("")
    say("JRN-370", not leak and len(more) == sum(len([r for r in g["reports"] if r.get("available")]) for g in cat["more"]) and found and all("payment" in f for f in found),
        f"reports offered {len(shown - {None})} (catalog {len(have)}, top {len([r for r in reps(cat) if not r.get('level_of')])}); Aur reports lines {len(more)}; outside catalog {leak}; search 'payment' → {len(found)} lines")
    # JRN-371 chooser
    await s.nav("/all-reports", 400)
    mark = len(s.got)
    await s.nav(f"/report/{BASE}", 300)
    await last_ask(s, BASE, mark)
    await s.page.wait_for_timeout(2500)
    c = await chips(s)
    want = [base["name"], *[v["name"] for v in base.get("dikhao") or []]]
    await s.page.screenshot(path=f"{SHOTS}/p37-chooser.png")
    say("JRN-371", [x[2] for x in c] == want and c and c[0][1] == "true", f"chips {[x[2] for x in c]}")
    # JRN-372 carry: date range + site on the report, then a view with the same keys
    view = next((v for v in base.get("dikhao") or [] if {"site", "date_from", "date_to"} <= {f["key"] for f in v["filters"]}), None)
    _, sites, _ = s.api("/lists/sites?search=&limit=50")
    site = (sites.get("items") or [{}])[0].get("id") if isinstance(sites, dict) else None
    p = {"date_from": "2026-12-01", "date_to": "2026-12-16", "site": site}
    await s.nav("/all-reports", 400)
    mark = len(s.got)
    await s.nav(f"/report/{BASE}?p={json.dumps(p, separators=(',', ':'))}", 300)
    a0 = await last_ask(s, BASE, mark)
    await s.page.wait_for_timeout(2000)
    mark = len(s.got)
    await s.page.locator(f'[data-testid="dikhao-chip-{view["id"]}"]').first.click(force=True)
    a1 = await last_ask(s, view["id"], mark)
    await s.page.wait_for_timeout(2500)
    from urllib.parse import parse_qsl, urlsplit
    asked = dict(parse_qsl(urlsplit(a1[0]).query)) if a1 else {}
    n, bad = await parity(s, a1[2]) if a1 and a1[1] == 200 else (0, ["no answer"])
    c = await chips(s)
    say("JRN-372", a1 and a1[1] == 200 and asked == {k: v for k, v in p.items() if v} and not bad and any(x[0] == view["id"] and x[1] == "true" for x in c),
        f"base ask {a0[0] if a0 else None}; view ask {a1[0] if a1 else None}; values {n - len(bad)}/{n}; selected {[x[0] for x in c if x[1] == 'true']}")
    # JRN-373 level inside the view, then Back
    # a view (of any report) whose default answer has a level to open
    op, view, host = None, None, None
    for r in reps(cat):
        for v in r.get("dikhao") or []:
            _, va, _ = s.api(ask(v["id"], {}))
            op = next(iter(opens(va)), None) if isinstance(va, dict) else None
            if op:
                view, host = v, r
                break
        if op:
            break
    if op:
        await s.nav("/all-reports", 400)
        await s.nav(f"/report/{host['id']}", 3000)
        chip = s.page.locator(f'[data-testid="dikhao-chip-{view["id"]}"]').first
        await chip.wait_for(timeout=20000)
        mark = len(s.got)
        await chip.click(force=True)
        await last_ask(s, view["id"], mark)
        await s.page.wait_for_timeout(2500)
    if op:
        await s.page.mouse.move(195, 500)
        await s.page.mouse.wheel(0, 300)
        await s.page.wait_for_timeout(600)
        y0 = await s.page.evaluate("() => Math.max(...[...document.querySelectorAll('*')].map(e => e.scrollTop || 0))")
        loc = s.page.locator(f'[data-testid="{op[2]}"]').first
        await loc.scroll_into_view_if_needed()
        y0 = await s.page.evaluate("() => Math.max(...[...document.querySelectorAll('*')].map(e => e.scrollTop || 0))")
        await loc.click(force=True)
        await s.page.wait_for_timeout(3500)
        lvl = s.page.url
        mark = len(s.got)
        await s.page.go_back()
        await s.page.wait_for_timeout(2500)
        y1 = await s.page.evaluate("() => Math.max(...[...document.querySelectorAll('*')].map(e => e.scrollTop || 0))")
        c = await chips(s)
        refetch = [x[0] for x in s.got[mark:] if x[0].startswith("/reports/")]
        say("JRN-373", any(x[0] == view["id"] and x[1] == "true" for x in c) and abs(y1 - y0) < 40 and True,
            f"level {lvl[-70:]}; back: selected {[x[0] for x in c if x[1] == 'true']}; scroll {y0}→{y1}; asks after back {refetch[:2]}")
    else:
        say("JRN-373", False, "the chosen view has no open")
    # JRN-374 files + Report check follow the view (a view with files if there is one)
    fv = next((v for r in reps(cat) for v in (r.get("dikhao") or []) if v.get("files")), None)
    fr = next((r for r in reps(cat) if fv and fv in (r.get("dikhao") or [])), None)
    note = []
    ok74 = True
    for host, vw in ((fr, fv), (base, (base.get('dikhao') or [None])[0])):
        if not host:
            continue
        await s.nav("/all-reports", 400)
        await s.nav(f"/report/{host['id']}", 2500)
        chip = s.page.locator(f'[data-testid="dikhao-chip-{vw["id"]}"]').first
        try:
            await chip.wait_for(timeout=20000)
        except Exception:  # noqa: BLE001
            note.append(f"{host['id']}: chooser not drawn")
            ok74 = False
            continue
        await chip.click(force=True)
        await s.page.wait_for_timeout(3000)
        mark = len(s.sent)
        for _ in range(40):
            if await s.page.locator('[data-testid="report-check"]:visible').count():
                break
            await s.page.mouse.wheel(0, 900)
            await s.page.wait_for_timeout(250)
        files = await s.page.evaluate("() => [...document.querySelectorAll('[data-testid^=\"report-file-\"]')].map(e => e.dataset.testid)")
        if files:
            try:
                async with s.page.expect_download(timeout=60000) as dl:
                    await s.page.locator(f'[data-testid="{files[0]}"]').first.click(force=True)
                d = await dl.value
                note.append(f"{vw['id']} file {d.suggested_filename}")
            except Exception as e:  # noqa: BLE001
                note.append(f"{vw['id']} file error {str(e)[:60]}")
        try:
            await s.page.locator('[data-testid="report-check"]:visible').first.click(force=True, timeout=8000)
        except Exception:  # noqa: BLE001
            note.append(f"{vw['id']}: Report check button not reached")
        await s.page.wait_for_timeout(4000)
        sent = [x[1].split("?")[0] for x in s.sent[mark:]]
        chk = [x for x in sent if x.startswith("/check/")]
        fl = [x for x in sent if "/files/" in x]
        ok74 = ok74 and chk and all(x == f"/check/{vw['id']}" for x in chk) and all(x.startswith(f"/reports/{vw['id']}/files/") for x in fl)
        note.append(f"{vw['id']}: check {chk[:1]}, files {fl[:1]}")
        await s.page.keyboard.press("Escape")
    say("JRN-374", ok74, "; ".join(note))
    # JRN-375 no dikhao
    await s.nav("/all-reports", 400)
    await s.nav("/report/bank-book", 4000)
    n0 = await s.page.locator('[data-testid="dikhao"]').count()
    say("JRN-375", n0 == 0 and not (next(r for r in reps(cat) if r["id"] == "bank-book").get("dikhao")), f"chooser rows on Bank Book: {n0}")
    # JRN-378 Home, stories, grid, Checking, masters, Universal
    await s.nav("/home", 3000)
    grid = await ids_on(s, "grid-", 6)
    st_ids = await s.page.evaluate("() => [...document.querySelectorAll('[data-testid^=\"story-\"]')].map(e => e.dataset.testid)")
    g_leak = sorted(t[5:] for t in grid if t != "grid-all-reports" and t[5:] not in have)
    await s.nav("/checking", 3500)
    chk_ok = await s.page.locator('[data-testid="checking"]').count() > 0
    await s.nav("/master/item", 3500)
    m_ok = await s.page.locator('[data-testid^="master-row-"]').count() > 0
    await s.nav("/book/make", 3500)
    u_ok = await s.page.locator('[data-testid="book-maker"]').count() > 0
    say("JRN-378", not g_leak and chk_ok and m_ok and u_ok, f"grid {len(grid)} tiles, outside catalog {g_leak}; stories {len(st_ids)}; checking {chk_ok}; masters rows {m_ok}; universal {u_ok}")
    await s.sign_out()
    await s.stop()


async def roles(pw):
    for role in ("checker", "super"):
        s = await Session(role).start(pw)
        await s.enter()
        _, cat, _ = s.api("/catalog")
        have = {r["id"] for r in reps(cat)}
        await s.nav("/all-reports", 2500)
        shown = line_ids(await ids_on(s, "all-reports-line-", 25), cat)
        leak = sorted(x for x in shown if x and x not in have)
        withv = next((r for r in reps(cat) if r.get("dikhao")), None)
        cnote = "no report with views"
        cok = True
        if withv:
            await s.nav("/all-reports", 400)
            await s.nav(f"/report/{withv['id']}", 4500)
            c = await chips(s)
            cok = [x[0] for x in c] == [withv["id"], *[v["id"] for v in withv["dikhao"]]]
            cnote = f"{withv['id']} chips {[x[0] for x in c]}"
        hidden = "register.bills" if "register.bills" not in have else "outstanding.payables"
        st, ans, _ = s.api(ask(hidden, {}))
        await s.nav("/all-reports", 400)
        await s.nav(f"/report/{hidden}", 4500)
        line = await s.page.locator('[data-testid="report-error"]:visible').first.inner_text() if await s.page.locator('[data-testid="report-error"]:visible').count() else ""
        det = ans.get("detail") if isinstance(ans, dict) else None
        await s.page.screenshot(path=f"{SHOTS}/p37-{role}-hidden.png")
        say(f"JRN-376 {role}", not leak and cok and st == 403 and det and det in line, f"catalog {len(have)}; offered {len(shown - {None})}, outside {leak}; {cnote}; forced {hidden} → {st} '{det}', screen '{line[:60]}'")
        await s.sign_out()
        await s.stop()


async def check_all(pw):
    for role in ("owner", "super"):
        s = await Session(role).start(pw)
        await s.enter()
        await s.nav("/all-reports", 2500)
        btn = s.page.locator('[data-testid="all-reports-check-all"]')
        for _ in range(60):
            if await btn.count() and await btn.first.is_visible():
                break
            await s.page.mouse.move(195, 500)
            await s.page.mouse.wheel(0, 1500)
            await s.page.wait_for_timeout(200)
        if not await btn.count():
            say(f"JRN-377 {role}", False, "Check everything not reached")
            await s.stop()
            continue
        mark = len(s.got)
        await btn.first.click(force=True)
        for _ in range(240):
            got = [x for x in s.got[mark:] if x[0] == "/check"]
            if got:
                break
            await s.page.wait_for_timeout(500)
        await s.page.wait_for_timeout(2000)
        body = got[0][2] if got else {}
        rows = await s.page.locator('[data-testid^="check-all-report-"]').count()
        none = await s.page.locator('[data-testid="check-all-none"]').count()
        txt = await s.page.locator('[data-testid="check-all-sheet"]').inner_text()
        await s.page.screenshot(path=f"{SHOTS}/p37-check-all-{role}.png")
        if role == "owner":
            say("JRN-377 owner", got and got[0][1] == 200 and rows == len(body.get("reports") or []) and not none, f"/check {got[0][1] if got else None}: ok={body.get('ok')}, reports {len(body.get('reports') or [])}, rows drawn {rows}")
            # intercepted: nothing_to_check true
            await s.page.keyboard.press("Escape")
            await s.page.wait_for_timeout(800)
            await s.page.route("**/api/owner-app/v1/check", lambda r: r.fulfill(status=200, json={"ok": False, "reports": [], "nothing_to_check": True, "nothing_to_compare": [], "nothing_to_pick": []}))
            await btn.first.click(force=True)
            await s.page.wait_for_timeout(2500)
            t2 = await s.page.locator('[data-testid="check-all-sheet"]').inner_text()
            await s.page.screenshot(path=f"{SHOTS}/p37-check-all-none.png")
            say("JRN-377 intercepted", "Aapke liye abhi koi report nahi" in t2 and "OK nahi" not in t2, t2.replace(chr(10), " | ")[:120])
        else:
            say("JRN-377 supervisor", got and body.get("nothing_to_check") is True and none == 1 and "OK nahi" not in txt, f"/check nothing_to_check={body.get('nothing_to_check')}; screen: {txt.replace(chr(10), ' | ')[:100]}")
        await s.sign_out()
        await s.stop()


async def main():
    if "--check" in sys.argv:
        async with async_playwright() as pw:
            await check_all(pw)
        return
    async with async_playwright() as pw:
        if "--roles" not in sys.argv:
            await owner(pw)
        await roles(pw)


if __name__ == "__main__":
    asyncio.run(main())
