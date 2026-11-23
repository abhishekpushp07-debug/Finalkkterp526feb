"""Phase 4 finger-scroll crawl: every screen, on a phone-sized touch browser, is dragged with REAL touch events (CDP
Input.dispatchTouchEvent). Programmatic scrollTo cannot see scroll locks, so it is only used to jump near the end.
    python finger_scroll.py iphone|android [filter]      -> /app/test_reports/finger_scroll_<device>.json
Read-only: it signs in as the NI0901 owner and only opens screens. Emulated touch in headless Chrome, not a real phone."""
import asyncio
import json
import sys
from pathlib import Path

from playwright.async_api import async_playwright

BASE = next(l.split("=", 1)[1].strip() for l in Path("/app/frontend/.env").read_text().splitlines() if l.startswith("REACT_APP_BACKEND_URL="))
DEVICES = {
    "iphone": dict(viewport={"width": 390, "height": 844}, device_scale_factor=3, is_mobile=True, has_touch=True,
                   user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1"),
    "android": dict(viewport={"width": 412, "height": 915}, device_scale_factor=2.625, is_mobile=True, has_touch=True,
                    user_agent="Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Mobile Safari/537.36"),
}
MENU = """/dashboard /challans /bills /payments /expenses /receipts /site-transfers /work-programme/reports/real-stock-status /other-income /budget
/other-expenses /outstanding/payables /outstanding/receivables /checking /drive /owner-alerts /ledgers /reports/hub /reports /reports/advanced
/reports/expenses /category-kharch-report /reports/inventory /reports/detailed /reports/site-transfers /reports/roznamcha /salary /loans
/loans/statements /advances /employee-tracking /audit-trail /inventory /admin/access-control /admin/audit-logs /settings/projects /settings/sites
/settings/inactive-sites /settings/parties /settings/items /settings/masters /settings/opening-balances /settings/banks /settings/users
/settings/designations /settings/backups /settings/storage /work-programme /work-programme/reports /work-programme/approvals
/work-programme/templates /roznamcha/wallets /roznamcha/transfer /roznamcha/expenses /pc /pc/new /pc/officers /pc/reports /insights/material-rates
/insights/low-stock /insights/stock-table /market-rates /p2 /reports/p2 /fd /bg /reports/fd-bg /company-report""".split()
FORMS = """/challans/new /bills/new /payments/new /expenses/new /receipts/new /site-transfers/new /p2/new /inventory/grn/new /inventory/consumption/new
/inventory/transfer/new /inventory/adjustment/new /inventory/stock /inventory/ledger /inventory/reports /inventory/stock-count /inventory/vehicle-fuel
/salary/staff /salary/payroll /salary/slips /salary/payments /salary/ledger /salary/reports /reports/loan-interest /reports/bank-book
/reports/site-cost /site-transfers/kpi /admin/company-reset""".split()
DETAILS = [("challans", "challans", "/challans/{id}"), ("bills", "bills", "/bills/{id}"), ("payments", "payments", "/payments/{id}"),
           ("expenses", "expenses", "/expenses/{id}"), ("challans", "challans", "/challans/{id}/edit"), ("bills", "bills", "/bills/{id}/edit")]

SNAP = """() => {
  const vh = innerHeight, vw = innerWidth, out = [];
  const root = document.scrollingElement;
  for (const el of [root, ...document.querySelectorAll('*')]) {
    if (!el) continue;
    const range = el.scrollHeight - el.clientHeight;
    if (range < 24) continue;
    const cs = getComputedStyle(el), isRoot = el === root;
    if (!isRoot && !/(auto|scroll)/.test(cs.overflowY)) continue;
    const r = el.getBoundingClientRect();
    const w = Math.min(r.right, vw) - Math.max(r.left, 0), h = Math.min(r.bottom, vh) - Math.max(r.top, 0);
    if (!isRoot && (w < vw * 0.5 || h < vh * 0.3)) continue;
    if (!el.dataset.fsid) el.dataset.fsid = String(Math.random()).slice(2, 10);
    out.push({id: el.dataset.fsid, tag: (el.tagName + (el.id ? '#' + el.id : '') + '.' + String(el.className && el.className.baseVal === undefined ? el.className : '').split(' ').slice(0, 3).join('.')).slice(0, 70),
      top: Math.round(el.scrollTop), range: Math.round(range), isRoot, overflowY: cs.overflowY});
  }
  return {panes: out, docW: document.documentElement.scrollWidth, vw, text: document.body.innerText.length,
          boundary: /Something went wrong/i.test(document.body.innerText), loader: !!document.querySelector('[data-testid="page-loader"]'),
          dialog: !!document.querySelector('[role="dialog"]')};
}"""


async def drag(cdp, x, y1, y2, steps=20):
    await cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y1}]})
    for i in range(1, steps + 1):
        await cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x, "y": y1 + (y2 - y1) * i / steps}]})
        await asyncio.sleep(0.012)
    await cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    await asyncio.sleep(0.55)


def moved(before, after, direction):
    tops = {p["id"]: p["top"] for p in before["panes"]}
    return [p for p in after["panes"] if p["id"] in tops and (p["top"] - tops[p["id"]]) * direction >= 8]


# Points of the screen where a finger lands on THIS pane itself (not on a smaller list inside it, not on a fixed bar or a dialog above it).
POINTS = """id => {
  const pane = document.querySelector(`[data-fsid='${id}']`), root = document.scrollingElement, out = [];
  if (!pane) return out;
  for (let fy = 0.1; fy <= 0.93; fy += 0.04) for (const fx of [0.5, 0.2, 0.8, 0.35, 0.65]) {
    const x = Math.round(innerWidth * fx), y = Math.round(innerHeight * fy);
    let el = document.elementFromPoint(x, y), owner = null, fixed = false;
    for (; el; el = el.parentElement) {
      const cs = getComputedStyle(el);
      if (el === pane) { owner = pane; break; }
      if (cs.position === 'fixed') { fixed = true; break; }
      if (/(auto|scroll)/.test(cs.overflowY) && el.scrollHeight - el.clientHeight > 4) { owner = el; break; }
      if (/(auto|scroll)/.test(cs.overflowX) && el.scrollWidth - el.clientWidth > 4 && cs.touchAction !== 'auto') { owner = el; break; }
    }
    if (!owner && !fixed && pane === root) owner = root;
    if (owner === pane) out.push([x, y]);
  }
  return out;
}"""
LOST = """() => {
  const vh = innerHeight, vw = innerWidth, lost = [];
  const reachable = el => { for (let p = el.parentElement; p; p = p.parentElement) { const cs = getComputedStyle(p);
      if (cs.position === 'fixed') return true;
      if (/(auto|scroll)/.test(cs.overflowY) && p.scrollHeight - p.clientHeight > 4) return true; }
    return document.scrollingElement.scrollHeight - vh > 4 && !/(hidden|clip)/.test(getComputedStyle(document.documentElement).overflowY + getComputedStyle(document.body).overflowY); };
  for (const el of document.querySelectorAll('body *')) {
    if (el.children.length || !(el.innerText || '').trim()) continue;
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || cs.position === 'fixed' || +cs.opacity === 0) continue;
    const r = el.getBoundingClientRect();
    if (r.width < 4 || r.height < 4 || r.left >= vw || r.right <= 0) continue;
    if (r.top > vh + 6 && !reachable(el)) lost.push((el.innerText || '').trim().slice(0, 24) + ' @' + Math.round(r.top));
  }
  return lost.slice(0, 5);
}"""


async def one_pane(page, cdp, vh, pane):
    """ok / LOCK / END-NOT-REACHED / NO-RETURN for one scroll pane, touched only where the finger really lands on it."""
    pid = pane["id"]

    async def state():
        return next((p for p in (await page.evaluate(SNAP))["panes"] if p["id"] == pid), None)

    async def push(direction):
        """One drag on a free point of the pane; True when the pane moved that way."""
        points = await page.evaluate(POINTS, pid)
        if not points:
            return None
        before = await state()
        tried = 0
        for x, y in sorted(points, key=lambda p: -p[1] * direction):
            reach = (y - vh * 0.05) if direction > 0 else (vh * 0.96 - y)
            if reach < vh * 0.18:
                continue
            tried += 1
            await drag(cdp, x, y, y - direction * min(vh * 0.45, reach))
            now = await state()
            if now is None or before is None:
                return None
            if (now["top"] - before["top"]) * direction >= 8:
                return True
            if tried >= 3:
                break
        return False

    start = await state()
    if start is None:
        return "pane-vanished"
    went = await push(1)
    if went is None:
        return "covered"          # nothing of this pane can be touched (a dialog or the whole content lies above it)
    if not went:
        return "LOCK"
    # jump near the end (not a test), then the finger must finish the way and come back
    await page.evaluate("id => { const el = document.querySelector(`[data-fsid='${id}']`); if (el) el.scrollTop = el.scrollHeight - el.clientHeight - 240; }", pid)
    await asyncio.sleep(0.2)
    for _ in range(6):
        now = await state()
        if now is None or now["top"] >= now["range"] - 3:
            break
        if not await push(1):
            break
    now = await state()
    if now is None:
        return "pane-vanished"
    if now["top"] < now["range"] - 3:
        return "END-NOT-REACHED"
    back = await push(-1)
    return "ok" if back or back is None else "NO-RETURN"


async def finger(page, cdp, size):
    """Returns (verdict, detail): the worst result over the large scroll panes of the screen."""
    vh = size["height"]
    first = await page.evaluate(SNAP)
    lost = await page.evaluate(LOST)
    first["lost"] = lost
    if not first["panes"]:
        return ("CUT-OFF" if lost else "fits"), first
    verdicts = {}
    for pane in sorted(first["panes"], key=lambda p: -p["range"]):
        if pane["isRoot"] and pane["overflowY"] in ("hidden", "clip"):
            continue
        verdicts[pane["tag"]] = (await one_pane(page, cdp, vh, pane), pane["range"])
    real = {k: v for k, v in verdicts.items() if v[0] not in ("covered", "pane-vanished")}
    bad = [f"{v[0]}" for v in real.values() if v[0] != "ok"]
    end = await page.evaluate(SNAP)
    end["lost"] = lost
    biggest = max(real.items(), key=lambda kv: kv[1][1]) if real else (None, (None, None))
    detail = {**end, "pane": biggest[0], "range": biggest[1][1], "per_pane": {k: v[0] for k, v in verdicts.items()}}
    if bad:
        return bad[0], detail
    if not real:
        # scrollable content exists but no point of it can be touched: something lies over the whole screen
        return ("COVERED" if any(v[0] == "covered" for v in verdicts.values()) else ("CUT-OFF" if lost else "fits")), detail
    return ("CUT-OFF" if lost else "ok"), detail


async def main(device, only):
    size = DEVICES[device]["viewport"]
    results = []
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox", "--headless=new"])
        context = await browser.new_context(**DEVICES[device])
        page = await context.new_page()
        cdp = await context.new_cdp_session(page)
        await cdp.send("Emulation.setTouchEmulationEnabled", {"enabled": True, "maxTouchPoints": 5})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)[:160]))
        bad_api = []
        page.on("response", lambda r: bad_api.append(f"{r.status} {r.url.split('/api/')[1][:70]}") if "/api/" in r.url and r.status >= 500 else None)

        # calibration: the gesture must scroll a plain tall page, otherwise nothing below means anything
        await page.goto("data:text/html,<meta name=viewport content='width=device-width,initial-scale=1'><body style='margin:0'><div style='height:3000px;background:linear-gradient(red,blue)'>x</div>")
        await drag(cdp, size["width"] / 2, size["height"] * 0.72, size["height"] * 0.25)
        cal = await page.evaluate("scrollY")
        print(f"calibration on a plain 3000px page: scrollY 0 -> {cal}", flush=True)
        if cal < 100:
            sys.exit("touch gesture does not scroll even a plain page; results would be meaningless")

        # /login and /signup/company without a session
        routes = [("public", "/login"), ("public", "/signup/company"), ("public", "/signup/employee")]
        await page.goto(BASE + "/login", wait_until="domcontentloaded")
        data = await page.evaluate("""async () => { const r = await fetch('/api/auth/login', {method:'POST', headers:{'Content-Type':'application/json'},
            body: JSON.stringify({company_code:'NI0901', phone:'9111100901'})}); return await r.json(); }""")
        token = data["token"]
        details = []
        for api, key, pattern in DETAILS:
            rows = await page.evaluate("""async ([api, token]) => { const r = await fetch(`/api/${api}?limit=1&page=1`, {headers:{Authorization:'Bearer ' + token}}); return await r.json(); }""", [api, token])
            rows = rows.get(key) or []
            if rows:
                details.append(pattern.format(id=rows[0]["id"]))
        routes += [("app", r) for r in MENU + FORMS + details]
        signed_in = False
        for kind, route in routes:
            if only and only not in route:
                continue
            if kind == "app" and not signed_in:
                await page.evaluate("t => localStorage.setItem('token', t)", token)
                signed_in = True
            errors.clear(); bad_api.clear()
            try:
                await page.goto(BASE + route, wait_until="domcontentloaded", timeout=30000)
                try:
                    await page.wait_for_load_state("networkidle", timeout=9000)
                except Exception:
                    pass
                await asyncio.sleep(0.6)
                verdict, detail = await finger(page, cdp, size)
            except Exception as error:
                verdict, detail = "CRASH", {"error": str(error)[:200], "panes": []}
            row = {"route": route, "device": device, "verdict": verdict, "landed": page.url.replace(BASE, ""), "h_overflow": detail.get("docW", 0) > detail.get("vw", 9999) + 2,
                   "doc_w": detail.get("docW"), "boundary": detail.get("boundary"), "loader": detail.get("loader"), "text": detail.get("text"),
                   "pane": detail.get("pane"), "range": detail.get("range"), "page_errors": list(errors), "api_5xx": list(bad_api),
                   "panes": [f"{p['tag']} top={p['top']} range={p['range']} {p['overflowY']}" for p in detail.get("panes", [])][:4],
                   "per_pane": detail.get("per_pane"), "cut_off": detail.get("lost")}
            results.append(row)
            flag = "" if verdict in ("ok", "fits") and not (row["h_overflow"] or row["boundary"] or row["loader"] or errors or bad_api) else "   <<<<<"
            print(f"{device:<8}{route:<46}{verdict:<16} range={str(row['range']):<6} w={row['doc_w']} {'H-OVERFLOW ' if row['h_overflow'] else ''}"
                  f"{'BOUNDARY ' if row['boundary'] else ''}{'LOADER ' if row['loader'] else ''}{errors[:1] or ''}{bad_api[:2] or ''}{row['cut_off'] or ''}{flag}", flush=True)
        await browser.close()
    Path(f"/app/test_reports/finger_scroll_{device}{'_' + only.strip('/').replace('/', '_') if only else ''}.json").write_text(json.dumps(results, indent=1))
    bad = [r for r in results if r["verdict"] not in ("ok", "fits") or r["h_overflow"] or r["boundary"] or r["loader"] or r["page_errors"] or r["api_5xx"]]
    print(f"\n{device}: {len(results)} screens, {len(results) - len(bad)} clean, {len(bad)} to look at")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else ""))
