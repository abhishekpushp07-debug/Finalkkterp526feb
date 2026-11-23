"""Shared pieces for the finger-scroll regression crawl (read-only). Run through the browser tool:
    exec(open('/app/tests/regression/crawl_common.py').read())
then call the helpers with the tool's `page`. Results are appended to a JSON file after every route."""
import json
import os
import time

BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
ROUTES = """/dashboard /challans /challans/new /bills /bills/new /payments /payments/new /expenses /expenses/new /receipts /receipts/new /inventory/vehicle-fuel /checking /ledgers /reports /reports/hub /reports/advanced /reports/expenses /reports/inventory /reports/detailed /reports/site-transfers /reports/old /reports/loan-interest /reports/bank-book /reports/site-cost /site-transfers /site-transfers/new /site-transfers/kpi /outstanding/payables /outstanding/receivables /roznamcha/wallets /roznamcha/transfer /roznamcha/expenses /reports/roznamcha /insights/material-rates /insights/low-stock /insights/stock-table /p2 /p2/new /fd /bg /reports/fd-bg /reports/p2 /salary /salary/staff /salary/payroll /salary/slips /salary/payments /salary/ledger /salary/reports /salary/old /other-income /other-expenses /company-report /budget /market-rates /loans /loans/statements /advances /audit-trail /employee-tracking /drive /owner-alerts /pc /pc/new /pc/officers /pc/reports /category-kharch-report /inventory /inventory/stock /inventory/ledger /inventory/reports /inventory/grn/new /inventory/consumption/new /inventory/transfer/new /inventory/adjustment/new /inventory/stock-count /admin/access-control /admin/audit-logs /admin/company-reset /settings/projects /settings/sites /settings/inactive-sites /settings/parties /settings/items /settings/banks /settings/opening-balances /settings/users /settings/designations /settings/masters /settings/backups /settings/storage /settings/seed-center /settings/ci-pipeline /work-programme /work-programme/reports /work-programme/reports/real-stock-status /work-programme/approvals /work-programme/templates""".split()

PREP = """() => { if (!document.getElementById('rg-sb')) { const s = document.createElement('style'); s.id = 'rg-sb'; s.textContent = '* { scroll-behavior: auto !important; }'; document.head.appendChild(s); } }"""
MARK = """() => { window.__b = [...document.querySelectorAll('body *')].filter(e => e.scrollHeight > e.clientHeight + 1 || e.scrollWidth > e.clientWidth + 1).map(e => [e, e.scrollTop, e.scrollLeft]); window.__w = scrollY; }"""
DIFF = """() => ({win: Math.round(scrollY - window.__w), els: window.__b.filter(([e, t, l]) => Math.abs(e.scrollTop - t) > 2 || Math.abs(e.scrollLeft - l) > 2).map(([e, t, l]) => ({name: (e.dataset.testid || e.getAttribute('role') || (e.tagName + '.' + (e.className || '').toString().slice(0, 24))), dy: Math.round(e.scrollTop - t), dx: Math.round(e.scrollLeft - l)}))})"""
STATE = """() => { const o = document.querySelector('[data-scroll-owner]'); const txt = (document.body.innerText || '');
  const dlg = [...document.querySelectorAll('[role="dialog"], [data-testid="current-status-modal"]')].filter(e => { const r = e.getBoundingClientRect(); return r.width > 50 && r.height > 50 && getComputedStyle(e).visibility !== 'hidden'; }).map(e => e.dataset.testid || e.getAttribute('aria-label') || 'dialog');
  return {path: location.pathname, crashed: /Something went wrong|An unexpected error occurred/.test(txt), denied: /Access not assigned/.test(txt), len: o ? (o.innerText || '').trim().length : txt.trim().length, hasOwner: !!o,
    range: o ? o.scrollHeight - o.clientHeight : document.documentElement.scrollHeight - innerHeight, side: document.documentElement.scrollWidth - innerWidth, dialogs: dlg}; }"""
COVER = """() => { const o = document.querySelector('[data-scroll-owner]'); if (!o) return null; o.scrollTop = o.scrollHeight; const or_ = o.getBoundingClientRect();
  const fixed = [...document.querySelectorAll('body *')].filter(e => { const s = getComputedStyle(e); if (s.position !== 'fixed' || s.display === 'none' || s.visibility === 'hidden' || s.pointerEvents === 'none') return false; const r = e.getBoundingClientRect(); return r.width > 20 && r.height > 20 && r.width < innerWidth * 0.9 && r.bottom > innerHeight - 200 && !e.closest('[data-testid="app-sidebar"]'); });
  const out = [];
  for (const f of fixed) { const fr = f.getBoundingClientRect();
    for (const e of o.querySelectorAll('button, a, input, select, textarea, [role="button"], [role="combobox"], [role="tab"]')) { const r = e.getBoundingClientRect(); if (r.width < 4 || r.height < 4) continue;
      const ix = Math.min(r.right, fr.right) - Math.max(r.left, fr.left), iy = Math.min(r.bottom, fr.bottom) - Math.max(r.top, fr.top);
      if (ix > 6 && iy > 6) { const cx = Math.max(r.left, fr.left) + ix / 2, cy = Math.max(r.top, fr.top) + iy / 2; const top = document.elementFromPoint(cx, cy);
        if (top && (f === top || f.contains(top))) out.push({control: (e.dataset.testid || e.innerText || e.getAttribute('aria-label') || e.tagName).toString().trim().slice(0, 40), hiddenBy: (f.dataset.testid || f.tagName), px: Math.round(ix) + 'x' + Math.round(iy), share: Math.round(100 * ix * iy / (r.width * r.height))}); } } }
  return {top: Math.round(o.scrollTop), covered: out.slice(0, 4), ownerBottom: Math.round(or_.bottom)}; }"""
WIDE = """() => { const o = document.querySelector('[data-scroll-owner]') || document.body; const c = [...o.querySelectorAll('*')].filter(e => { const s = getComputedStyle(e); if (!['auto', 'scroll'].includes(s.overflowX) || e.scrollWidth <= e.clientWidth + 30) return false; const r = e.getBoundingClientRect(); return r.width > 150 && r.height > 60 && r.top < innerHeight - 140 && r.bottom > 200; })[0];
  if (!c) return null; const r = c.getBoundingClientRect(); return {name: (c.dataset.testid || c.tagName + '.' + (c.className || '').toString().slice(0, 24)), x: Math.round(Math.max(40, Math.min(350, r.left + r.width / 2))), y: Math.round(Math.max(Math.max(r.top, 140) + 30, Math.min(innerHeight - 160, r.top + r.height / 2))), rangeX: c.scrollWidth - c.clientWidth}; }"""


def load(path):
    return json.load(open(path)) if os.path.exists(path) else []


def save(path, rows):
    json.dump(rows, open(path, "w"), indent=0)


async def make_finger(page):
    cdp = await page.context.new_cdp_session(page)
    await cdp.send("Emulation.setTouchEmulationEnabled", {"enabled": True, "maxTouchPoints": 5})

    async def drag(x0, y0, dx, dy, n=14):
        await cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x0, "y": y0}]})
        for i in range(1, n + 1):
            await cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x0 + dx * i / n, "y": y0 + dy * i / n}]})
            await page.wait_for_timeout(16)
        await cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})

    async def finger(x0, y0, dx, dy, wait=450):
        await page.evaluate(PREP)
        await page.evaluate(MARK)
        await drag(x0, y0, dx, dy)
        await page.wait_for_timeout(wait)
        return await page.evaluate(DIFF)

    return finger


async def calibrate(page, finger):
    await page.goto("about:blank")
    await page.set_content("<html><body style='margin:0'><div style='height:3000px'>tall</div></body></html>")
    return (await finger(195, 620, 0, -400))["win"]


async def sign_in(page, token, route="/dashboard"):
    await page.goto(BASE + "/login", wait_until="domcontentloaded")
    await page.evaluate("t => localStorage.setItem('token', t)", token)
    await page.goto(BASE + route, wait_until="networkidle")


async def go(page, route, hard=False, max_ms=7000):
    if hard:
        await page.goto(BASE + route, wait_until="domcontentloaded")
    else:
        await page.evaluate("r => { history.pushState({}, '', r); dispatchEvent(new PopStateEvent('popstate')); }", route)
    await page.wait_for_timeout(500)
    last, same, t0 = -1, 0, time.time()
    while (time.time() - t0) * 1000 < max_ms:
        st = await page.evaluate(STATE)
        busy = await page.evaluate("() => !!document.querySelector('.animate-spin, .animate-pulse, [data-testid*=\"loading\"], [data-testid*=\"skeleton\"]')")
        same = same + 1 if (st["len"] == last and not busy and st["len"] > 0) else 0
        last = st["len"]
        if same >= 3:
            break
        await page.wait_for_timeout(250)
    st = await page.evaluate(STATE)
    st["settle_ms"] = round((time.time() - t0) * 1000) + 500
    return st
