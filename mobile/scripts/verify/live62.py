"""Phase 62 (test-side, LIVE preview): guide 5.6.0 in the app.

Sessions (quick-PIN sign-ins, about 8 s apart):
  1. ST7301 Owner: Settings (5.6.0, no dot); multi-site on Site Performance through the filter panel (site=a,b, total
     sites 2, drawn values = the website's answer); a one-site link and a drill-down from it; D-31 carry of the multi
     value to the Project Overview roop; pins (pin → state only after the website's PUT answer, Home "Pinned" first,
     the 8 limit's website line, unpin).
  2. WA2606 Owner: the Category Kharch reverse line opens its own entry; the "Asli entry" pill opens the original; Back
     returns to the reverse; no pill on the original.
  3. ST7301 Checker and 4. TE3200 Owner: pin + unpin from the app.
Writes: only PUT /pins, only for ST7301 Owner / Checker and TE3200 Owner. Every one ends back at its first state
(scripts/verify/pins62-before.json). Log: /tmp/p62/live62.json, pins log /tmp/p62/pins-log.json.
"""
import asyncio
import json
import os
import subprocess
import sys
import time
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "offline-checks"))
import record as R  # noqa: E402
from core import Session  # noqa: E402
from harness import HARVEST, compare, expect, norm  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

OUT, PINLOG = {}, []
SHOTS = os.path.join(os.path.dirname(__file__), "..", "..", "reports-check")
BEFORE = json.load(open(os.path.join(os.path.dirname(__file__), "pins62-before.json")))
SP, OV = "full.projects.site-performance", "full.projects.overview"
TOTAL = {"v": 0, "d": 0}


def say(k, ok, note=""):
    OUT[k] = {"ok": bool(ok), "note": str(note)[:600]}
    print(("PASS " if ok else "FAIL ") + k + (" — " + str(note)[:240] if note else ""), flush=True)
    json.dump(OUT, open("/tmp/p62/live62.json", "w"), indent=1, default=str)


def curl(co, role, method, path, body=None):
    args = ["curl", "-s", "-X", method, "-w", "\n%{http_code}", "-H", "Authorization: Bearer " + R.token(co, role)]
    if body is not None:
        args += ["-H", "Content-Type: application/json", "-d", json.dumps(body)]
    out = subprocess.run(args + [R.API + path], capture_output=True).stdout
    b, _, c = out.rpartition(b"\n")
    try:
        j = json.loads(b)
    except Exception:  # noqa: BLE001
        j = b[:200].decode()
    if method != "GET" or path == "/pins":
        PINLOG.append({"t": time.strftime("%H:%M:%S"), "who": f"{co}/{role}", "via": "curl", "m": method, "body": body, "status": c.decode(),
                       "pins": [r["id"] for r in j.get("reports", [])] if isinstance(j, dict) and "reports" in j else j})
        json.dump(PINLOG, open("/tmp/p62/pins-log.json", "w"), indent=1)
    return c.decode(), j


async def values(s, asked, label):
    """Every value of the answer the app asked for (its first page) must be on screen; adds to the running total."""
    since = max(0, len(s.got) - 40)
    st, body = await s.answer(asked, since)
    if st != 200:
        say(f"values-{label}", False, f"{asked} -> {st}")
        return None
    await s.page.wait_for_timeout(1500)
    h = await s.page.evaluate(HARVEST, 300)
    exp, _ = expect(body["blocks"], "b")
    n, bad = compare(exp, h["got"])
    n += 1
    if norm(h["got"].get("report-title")) != norm(body.get("title") or body["report"]["name"]):
        bad.append({"tid": "report-title"})
    TOTAL["v"] += n
    TOTAL["d"] += len(bad)
    say(f"values-{label}", not bad, f"{n} values, {len(bad)} differ; {asked}" + (f"; {bad[:2]}" if bad else ""))
    return body


async def asked_of(s, n0, rid, t=40):
    for _ in range(t * 4):
        hit = [p for m, p in s.sent[n0:] if m == "GET" and p.startswith(f"/reports/{rid}")]
        if hit:
            return hit[-1]
        await asyncio.sleep(0.25)
    return None


async def pressed(s, tid="report-pin"):
    return await s.page.locator(f'[data-testid="{tid}"]:visible').first.get_attribute("aria-pressed")


async def pin_tap(s, co, role, rid, hold=2.5):
    """Tap the title-bar pin with the website's answer held back `hold` s: nothing may flip before it arrives."""
    puts = []

    async def slow(route):
        await asyncio.sleep(hold)
        await route.fallback()

    async def onresp(rs):
        if rs.url.endswith("/v1/pins") and rs.request.method == "PUT":
            try:
                b = await rs.json()
            except Exception:  # noqa: BLE001
                b = None
            puts.append((rs.status, b, rs.request.post_data))

    await s.page.route("**/api/owner-app/v1/pins", slow)
    s.page.on("response", onresp)
    was = await pressed(s)
    await s.tap("report-pin")
    await s.page.wait_for_timeout(800)
    mid_busy = await s.vis("report-pin-busy", 500)
    mid = await pressed(s) if not mid_busy else was
    for _ in range(60):
        if puts:
            break
        await asyncio.sleep(0.25)
    await s.page.wait_for_timeout(900)
    after = await pressed(s)
    toast = (await s.page.locator('[data-testid="toast-line"]:visible').first.inner_text()).strip() if await s.vis("toast-line", 1500) else ""
    await s.page.unroute("**/api/owner-app/v1/pins", slow)
    s.page.remove_listener("response", onresp)
    st, body, sent = puts[0] if puts else (None, None, None)
    PINLOG.append({"t": time.strftime("%H:%M:%S"), "who": f"{co}/{role}", "via": "app", "report": rid, "sent": sent, "status": st,
                   "pins": [r["id"] for r in (body or {}).get("reports", [])] if isinstance(body, dict) and "reports" in body else body,
                   "pressed": [was, "busy" if mid_busy else mid, after], "toast": toast})
    json.dump(PINLOG, open("/tmp/p62/pins-log.json", "w"), indent=1)
    return {"was": was, "mid_busy": mid_busy, "mid": mid, "after": after, "status": st, "body": body, "sent": sent, "toast": toast}


async def owner(pw):
    s = Session("owner")
    await s.start(pw)
    s.allow.append(r"/pins")
    await s.enter()
    cat = s.api("/catalog")[1]
    # 1. Settings
    await s.nav("/profile", 2000)
    g = (await s.page.locator('[data-testid="settings-guide"]:visible').first.inner_text()).strip()
    say("settings-guide-5.6.0", g.startswith("Guide 5.6.0 ") and not await s.vis("settings-guide-newer", 1500), g)
    # 2. multi-site through the panel
    sites = s.api("/lists/sites?limit=50")[1]["items"]
    a = next(x["id"] for x in sites if x["name"] == "S1 Site")
    b = next(x["id"] for x in sites if x["name"] == "Lock Test Site")
    await s.nav(f"/report/{SP}", 2500)
    await s.vis("report-filters", 30000)
    await s.tap("report-filters")
    await s.vis("filter-panel", 8000)
    await s.tap("filter-site")
    await s.vis("multi-picker", 15000)
    for x in (a, b):
        await s.vis(f"multi-picker-item-{x}", 15000)
        await s.tap(f"multi-picker-item-{x}")
    await s.tap("multi-picker-done")
    await s.page.wait_for_timeout(500)
    n0 = len(s.sent)
    await s.tap("filter-apply")
    asked = await asked_of(s, n0, SP)
    say("multi-site-ask", asked == f"/reports/{SP}?site={a},{b}", f"asked {asked}")
    await s.page.wait_for_timeout(2500)
    body = await values(s, asked, "site-performance-2-sites")
    tiles = [i for blk in (body or {}).get("blocks", []) if blk["type"] == "tiles" for i in blk["items"]]
    kitni = next((t["value"] for t in tiles if t["label"] == "total sites"), None)
    shown = (await s.page.locator('[data-testid="tiles-b-0"]:visible, [data-testid^="tile-b-0"]:visible').first.inner_text()) if await s.vis("tile-b-0-0", 3000) or await s.vis("tiles-b-0", 1000) else ""
    chip = " | ".join([t.strip() for t in await s.page.locator('[data-testid^="report-filter-"]:visible').all_inner_texts()])
    applied = next((f for f in (body or {}).get("applied", {}).get("filters", []) if f["key"] == "site"), {})
    say("multi-site-kitni-sites", kitni == 2, f"total sites tile = {kitni}; on screen {shown.strip()[:80]!r}; chips {chip!r}; website text {applied.get('text')!r}")
    await s.page.screenshot(path=f"{SHOTS}/p62-multi-site.png")
    # 2c. D-31 carries the multi value to the roop
    n0 = len(s.sent)
    await s.tap(f"dikhao-chip-{OV}")
    ov = await asked_of(s, n0, OV)
    say("carry-multi-site", ov == f"/reports/{OV}?site={a},{b}", f"asked {ov}")
    await values(s, ov, "overview-2-sites")
    await s.tap("back-button")
    await s.page.wait_for_timeout(800)
    # 2b. a one-site link, and a drill-down from it
    await s.nav("/home", 1200)
    n0 = len(s.sent)
    await s.nav(f"/report/{SP}?p=" + quote(json.dumps({"site": a})), 2000)
    one = await asked_of(s, n0, SP)
    say("one-site-link", one == f"/reports/{SP}?site={a}", f"asked {one}")
    ob = await values(s, one, "site-performance-1-site")
    # Full Reports have no row opens; the drill-down is checked on Current Status with one site (its `sites` box)
    await s.nav("/home", 1200)
    n0 = len(s.sent)
    await s.nav("/report/current-status?p=" + quote(json.dumps({"sites": a})), 2000)
    cs = await asked_of(s, n0, "current-status")
    say("one-site-link-current-status", cs == f"/reports/current-status?sites={a}", f"asked {cs}")
    ob = await values(s, cs, "current-status-1-site")
    opens = [(bi, ri, r["_open"]) for bi, blk in enumerate((ob or {}).get("blocks", [])) if blk.get("type") == "table"
             for ri, r in enumerate(blk.get("rows", [])) if isinstance(r.get("_open"), dict) and "report" in r["_open"]]
    if opens:
        bi, ri, op = opens[0]
        n0 = len(s.sent)
        await s.page.locator(f'[data-testid="row-b-{bi}-r{ri}"]:visible').first.click(force=True)
        got = await asked_of(s, n0, op["report"])
        want_keys = all(f"{k}=" in (got or "") for k in op.get("params", {}))
        say("one-site-drill", got is not None and want_keys, f"open {op} → asked {got}")
        if got:
            await values(s, got, "drill-from-1-site")
        await s.tap("back-button")
    else:
        say("one-site-drill", False, "no row with a report open in the one-site answer")
    if os.environ.get("SKIP_PINS") == "1":
        await s.stop()
        return
    # 4. pins
    ids = [r["id"] for gr in cat["groups"] for r in gr["reports"] if r.get("available") and not r.get("level_of")]
    st, p0 = curl("ST7301", "owner", "GET", "/pins")
    await s.nav("/home", 2500)
    say("pins-owner-empty-home", not await s.vis("pinned", 2000), f"website pins {[r['id'] for r in p0['reports']]}")
    await s.nav(f"/report/{ids[0]}", 3000)
    await s.vis("report-pin", 20000)
    r1 = await pin_tap(s, "ST7301", "owner", ids[0])
    say("pin-not-optimistic", r1["was"] == "false" and (r1["mid_busy"] or r1["mid"] == "false") and r1["after"] == "true" and r1["status"] == 200,
        f"pressed {r1['was']} → {'busy' if r1['mid_busy'] else r1['mid']} (answer held 2.5 s) → {r1['after']}; PUT {r1['sent']} {r1['status']}")
    await s.tap("back-button")
    await s.nav("/home", 2500)
    order = await s.page.evaluate("() => ['pinned','stories','grid-all-reports'].map(t => { const e=[...document.querySelectorAll(`[data-testid='${t}']`)].find(x=>x.checkVisibility()); return e ? Math.round(e.getBoundingClientRect().top) : null })")
    say("home-pinned-first", await s.vis(f"pinned-line-{ids[0]}", 5000) and order[0] is not None and all(o is None or order[0] < o for o in order[1:]), f"tops pinned/stories/all {order}")
    await s.page.screenshot(path=f"{SHOTS}/p62-home-pinned.png")
    n0 = len(s.sent)
    await s.tap(f"pinned-line-{ids[0]}")
    say("pinned-line-opens", await asked_of(s, n0, ids[0], 20) is not None, ids[0])
    # the 8 limit: 8 pins set by the website (curl), the app's fresh catalog, a 9th tap → the website's line, no flip
    eight = ids[:8]
    curl("ST7301", "owner", "PUT", "/pins", {"pins": eight})
    await s.page.reload()
    await s.page.wait_for_timeout(1500)
    await s.enter()
    await s.nav(f"/report/{ids[8]}", 3000)
    await s.vis("report-pin", 20000)
    r9 = await pin_tap(s, "ST7301", "owner", ids[8], hold=0.5)
    say("pin-limit-website-line", r9["status"] == 400 and r9["after"] == "false" and r9["toast"] == (r9["body"] or {}).get("detail"),
        f"PUT {r9['sent']} → {r9['status']} {r9['body']}; toast {r9['toast']!r}; pressed {r9['was']}→{r9['after']}")
    await s.page.screenshot(path=f"{SHOTS}/p62-pin-limit.png")
    await s.tap("back-button")
    await s.nav("/home", 2500)
    lines = await s.page.locator('[data-testid^="pinned-line-"]:visible').count()
    say("home-pinned-8", lines == 8, f"{lines} lines")
    # unpin from the title bar
    await s.nav(f"/report/{ids[0]}", 3000)
    await s.vis("report-pin", 20000)
    ru = await pin_tap(s, "ST7301", "owner", ids[0], hold=1.5)
    say("unpin-after-answer", ru["was"] == "true" and (ru["mid_busy"] or ru["mid"] == "true") and ru["after"] == "false" and ids[0] not in [r["id"] for r in ru["body"]["reports"]],
        f"pressed {ru['was']} → {'busy' if ru['mid_busy'] else ru['mid']} → {ru['after']}; website now {[r['id'] for r in ru['body']['reports']]}")
    # restore
    curl("ST7301", "owner", "PUT", "/pins", {"pins": [r["id"] for r in BEFORE["ST7301/owner"]["body"]["reports"]]})
    st, p1 = curl("ST7301", "owner", "GET", "/pins")
    say("pins-owner-restored", [r["id"] for r in p1["reports"]] == [r["id"] for r in BEFORE["ST7301/owner"]["body"]["reports"]], f"{[r['id'] for r in p1['reports']]}")
    print("blocked writes", s.blocked)
    await s.stop()


async def find_row(s, text):
    """Scroll the (virtualised) list until a row with this text is on screen; returns its centre to tap."""
    js = """(t) => { const e = [...document.querySelectorAll('[data-testid^="row-"]')].filter(x => x.checkVisibility() && x.innerText.includes(t))
        .map(x => [x, x.getBoundingClientRect()]).filter(([, r]) => r.top > 80 && r.bottom < innerHeight - 20).sort((a, b) => a[1].height - b[1].height)[0];
        return e ? [e[0].dataset.testid, e[1].left + e[1].width / 2, e[1].top + e[1].height / 2] : null }"""
    for _ in range(120):
        hit = await s.page.evaluate(js, text)
        if hit:
            return hit
        await s.page.mouse.move(195, 600)
        await s.page.mouse.wheel(0, 400)
        await s.page.wait_for_timeout(200)
    return None


async def facts_no(s):
    t = await s.page.locator('[data-testid="entry-facts"]:visible').first.inner_text()
    return next((w for w in t.split() if w.startswith(("REV", "EXP"))), t[:40])


async def wa(pw):
    s = Session("WA2606")
    await s.start(pw)
    await s.enter()
    await s.nav("/report/category-kharch?p=" + quote(json.dumps({"date_from": "2020-01-01", "date_to": "2026-12-18"})), 3000)
    await s.vis("report", 30000)
    await s.page.wait_for_timeout(3000)
    row = await find_row(s, "REV00040")
    n0 = len(s.sent)
    await s.page.mouse.click(row[1], row[2])
    await s.vis("entry-facts", 20000)
    rev = [p for m, p in s.sent[n0:] if p.startswith("/entries/")]
    no = await facts_no(s)
    say("reverse-opens-own", rev[:1] == ["/entries/expenses/6c7d14f9-366d-5275-860e-4f86a8bc06e4"] and no.startswith("REV00040"), f"asked {rev[:1]}; entry {no}")
    pill = (await s.page.locator('[data-testid="entry-original"]:visible').first.inner_text()).strip() if await s.vis("entry-original", 8000) else ""
    say("asli-entry-pill", pill == "Asli entry", f"pill {pill!r}")
    await s.page.screenshot(path=f"{SHOTS}/p62-asli-entry.png")
    n0 = len(s.sent)
    await s.tap("entry-original")
    await s.page.wait_for_timeout(3000)
    org = [p for m, p in s.sent[n0:] if p.startswith("/entries/")]
    no2 = await facts_no(s)
    say("asli-entry-opens-original", org[:1] == ["/entries/expenses/a67e23f3-c572-4b9b-ad13-404cda584e29"] and no2.startswith("EXP00039") and not await s.vis("entry-original", 1500),
        f"asked {org[:1]}; entry {no2}; pill on the original: {await s.vis('entry-original', 500)}")
    await s.tap("back-button")
    await s.page.wait_for_timeout(1500)
    no3 = await facts_no(s)
    say("back-to-reverse", no3.startswith("REV00040") and await s.vis("entry-original", 3000), f"entry {no3}")
    await s.stop()


async def staff(pw, role, co):
    s = Session(role if co == "ST7301" else co)
    await s.start(pw)
    s.allow.append(r"/pins")
    await s.enter()
    cat = s.api("/catalog")[1]
    rid = next(r["id"] for gr in cat["groups"] for r in gr["reports"] if r.get("available") and not r.get("level_of"))
    who = f"{co}/{'checker' if role == 'checker' else 'owner'}"
    await s.nav(f"/report/{rid}", 3000)
    await s.vis("report-pin", 20000)
    r1 = await pin_tap(s, co, who.split("/")[1], rid, hold=1.5)
    await s.tap("back-button")
    await s.nav("/home", 2500)
    home = await s.vis(f"pinned-line-{rid}", 5000)
    await s.nav(f"/report/{rid}", 3000)
    await s.vis("report-pin", 20000)
    r2 = await pin_tap(s, co, who.split("/")[1], rid, hold=1.0)
    await s.tap("back-button")
    await s.nav("/home", 2500)
    gone = not await s.vis("pinned", 2000)
    say(f"pins-{who}", r1["after"] == "true" and r1["status"] == 200 and home and r2["after"] == "false" and gone,
        f"{rid}: pin {r1['was']}→{r1['after']} ({r1['status']}), Home line {home}; unpin {r2['was']}→{r2['after']} ({r2['status']}), section gone {gone}")
    want = [r["id"] for r in BEFORE[who]["body"]["reports"]]
    st, now = curl(co, who.split("/")[1], "GET", "/pins")
    if [r["id"] for r in now["reports"]] != want:
        curl(co, who.split("/")[1], "PUT", "/pins", {"pins": want})
        st, now = curl(co, who.split("/")[1], "GET", "/pins")
    say(f"pins-{who}-restored", [r["id"] for r in now["reports"]] == want, f"{[r['id'] for r in now['reports']]}")
    await s.stop()


async def main():
    os.makedirs("/tmp/p62", exist_ok=True)
    only = sys.argv[1:] or ["owner", "wa", "checker", "te"]
    async with async_playwright() as pw:
        for k in only:
            try:
                if k == "owner":
                    await owner(pw)
                elif k == "wa":
                    await wa(pw)
                elif k == "checker":
                    await staff(pw, "checker", "ST7301")
                elif k == "te":
                    await staff(pw, "owner", "TE3200")
            except Exception as e:  # noqa: BLE001
                say(f"{k}-error", False, str(e)[:300])
            await asyncio.sleep(8)
    # whatever happened above: every test user's pins back to the first state
    for who, b in BEFORE.items():
        co, role = who.split("/")
        want = [r["id"] for r in b["body"]["reports"]]
        st, now = curl(co, role, "GET", "/pins")
        if not isinstance(now, dict) or [r["id"] for r in now.get("reports", [])] != want:
            curl(co, role, "PUT", "/pins", {"pins": want})
    print(f"VALUES {TOTAL['v']} compared, {TOTAL['d']} differ")
    print(sum(v["ok"] for v in OUT.values()), "pass /", len(OUT))


asyncio.run(main())
