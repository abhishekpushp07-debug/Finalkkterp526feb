"""Lean mobile screen audit (read-only: opens pages, clicks nothing). Phones: small Android 360x780 and iPhone 390x844.
Per page: sideways scroll (page wider than the phone, with the widest culprits), small tap targets (< 32 px tall or < 24 px wide,
visible), cut totals (a money/number text clipped by its box), tiny text (< 10 px), page errors, failed API calls (>= 500).
Signs in as the company Owner through a token in localStorage (never printed). Results: /root/sal/mobile/<label>.json
usage: python3 mobile_audit.py CODE|CODE:limited|CEO LABEL [route ...]"""
import json
import os
import re
import sys
import time

from playwright.sync_api import sync_playwright

sys.path.insert(0, "/app/backend/tests/tools/lean")
from perm_people import database, people, session  # noqa: E402

BASE = "http://localhost:3000"
PHONES = {"android360": {"width": 360, "height": 780}, "iphone390": {"width": 390, "height": 844}}
SKIP = re.compile(r"^(\*|ca/|morning-mail|ceo|companies|company/|broadcasts|alerts|support)")
PUBLIC = ["login", "signup/company", "signup/employee"]
WRITES_ON_OPEN = re.compile(r"/edit$|:id|:dealId|/return$")   # entry pages record opens: left out (new-entry forms write nothing on open)

PROBE = r"""() => {
  const vw = window.innerWidth, out = {width: document.documentElement.scrollWidth, vw, wide: [], small: [], cut: [], tiny: 0};
  const shown = e => { const r = e.getBoundingClientRect(); const s = getComputedStyle(e);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && r.bottom > 0 && r.top < 20000; };
  const name = e => (e.getAttribute('data-testid') || e.getAttribute('aria-label') || (e.innerText || e.value || '').trim().slice(0, 30) || e.tagName).replace(/\s+/g, ' ');
  const main = document.querySelector('[data-testid=app-main-content]');   // the page area scrolls on its own (document width stays = phone)
  const edge = main ? Math.min(vw, main.getBoundingClientRect().right) : vw;
  out.mainSide = main ? Math.max(0, main.scrollWidth - main.clientWidth) : 0;
  const scrolls = e => { for (let p = e.parentElement; p && p !== document.body && p !== main; p = p.parentElement) {   // a deliberate inner scroller:
    const s = getComputedStyle(p);                                                                               // a table/grid box or a one-row strip
    if (!/(auto|scroll)/.test(s.overflowX) || p.getBoundingClientRect().right > edge + 1) continue;
    const t = e.closest('table, [role=grid]');
    return !!(t && p.contains(t)) || (s.display.includes('flex') && s.flexWrap === 'nowrap' && s.flexDirection.startsWith('row')); } return false; };
  const ellipsis = e => [e, ...e.querySelectorAll('*')].some(x => getComputedStyle(x).textOverflow === 'ellipsis');
  const pinned = (start, top) => { for (let p = start; p && p !== top; p = p.parentElement) if (getComputedStyle(p).position === 'absolute') return true; return false; };
  const textOut = e => { const r = e.getBoundingClientRect(), w = document.createTreeWalker(e, NodeFilter.SHOW_TEXT);   // visible label text outside its button
    for (let n = w.nextNode(); n; n = w.nextNode()) { if (!n.textContent.trim() || n.parentElement.closest('[aria-hidden=true]') || pinned(n.parentElement, e)) continue;
      const g = document.createRange(); g.selectNodeContents(n);
      for (const q of g.getClientRects()) { const o = Math.max(q.right - r.right, r.left - q.left); if (o > 1) return Math.round(o); } }
    for (const x of e.querySelectorAll('svg, img, div, span')) { const q = x.getBoundingClientRect();   // icons / bars pushed out too
      if (q.width > 0 && !pinned(x, e) && !x.parentElement.closest('svg')) { const o = Math.max(q.right - r.right, r.left - q.left); if (o > 1) return Math.round(o); } } return 0; };
  for (const e of document.body.querySelectorAll('*')) {
    const r0 = e.getBoundingClientRect(), txt = [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
    const r = {left: r0.left, width: r0.width, right: txt && getComputedStyle(e).overflowX === 'visible' ? Math.max(r0.right, r0.left + e.scrollWidth) : r0.right};   // long text spilling out of its box
    if (r.right <= edge + 1 || r.left >= vw - 1 || r.width <= 0 || !shown(e)) continue;   // wholly off-screen drawers are hidden, not cut
    const meaningful = e.matches('button, a[href], input, select, textarea, [role=button]') || [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
    if (meaningful && !scrolls(e)) out.wide.push({el: name(e), tag: e.tagName, right: Math.round(r.right), w: Math.round(r.width)});
  }
  out.wide = out.wide.sort((a, b) => a.w - b.w).slice(0, 6);
  for (const e of document.querySelectorAll('button, a[href], [role=button], [role=combobox], [role=checkbox], [role=switch], [role=tab], select, input:not([type=hidden]), textarea')) {
    if (!shown(e) || e.closest('[aria-hidden=true]')) continue;
    const r = ((e.matches('input[type=checkbox], input[type=radio]') && e.closest('label')) || e).getBoundingClientRect();
    if (r.height < 32 || r.width < 32) out.small.push({el: name(e), tag: e.tagName, h: Math.round(r.height), w: Math.round(r.width)});
    const o = e.matches('button, a[href], [role=button], [role=tab]') && (e.innerText || '').trim() && !ellipsis(e) ? textOut(e) : 0;
    if (o) (out.squeezed = out.squeezed || []).push({el: name(e), w: Math.round(r.width), outBy: o});   // label runs out of its button
  }
  for (const e of document.querySelectorAll('body *')) {
    if (e.children.length || !shown(e) || e.closest('.sr-only')) continue;
    const t = (e.textContent || '').trim();
    if (!t) continue;
    const s = getComputedStyle(e);
    if (parseFloat(s.fontSize) < 10) out.tiny++;
    if (/\u20b9\s?-?[\d,]+/.test(t) && parseFloat(s.fontSize) < 11) { out.tinyMoney = (out.tinyMoney || 0) + 1;
      if ((out.tinyMoneyAt || []).length < 4) (out.tinyMoneyAt = out.tinyMoneyAt || []).push(`${name(e)} ${s.fontSize}`); }
    if ((/\u20b9/.test(t) || /^[-+\s\d,.()%]+$/.test(t)) && /\d/.test(t) && e.scrollWidth > e.clientWidth + 1 && /(hidden|clip)/.test(s.overflow + s.overflowX))
      out.cut.push({el: name(e), text: t.slice(0, 24)});
  }
  out.smallCount = out.small.length;
  const kinds = {};
  for (const x of out.small) { const k = `${x.el.replace(/_?r_[a-z0-9]+_|[0-9a-f]{6,}[-0-9a-f_]*|\d+/g, '#').slice(0, 40)} ${x.tag} ${x.h}x${x.w}`; kinds[k] = (kinds[k] || 0) + 1; }
  out.smallKinds = kinds; out.small = out.small.slice(0, 8); out.cut = out.cut.slice(0, 6); if (out.squeezed) out.squeezed = out.squeezed.slice(0, 6);
  return out;
}"""


CEO_ROUTES = ["ceo", "ceo/companies", "ceo/company/:companyId", "ceo/broadcasts", "ceo/alerts", "ceo/support", "ceo/reports"]


def ceo_token():
    import requests
    from dotenv import load_dotenv
    load_dotenv("/app/backend/.env")
    r = requests.post("http://localhost:8001/api/auth/login", json={"company_code": os.environ["CEO_CODE"], "phone": os.environ["CEO_PHONE"], "pin": ""}, timeout=60)
    r.raise_for_status()
    return r.json()["token"]


def routes():
    src = open("/app/frontend/src/App.js").read()
    found = []
    for path in re.findall(r'path="([^"]*)"', src):
        path = path.lstrip("/")
        if path and not SKIP.match(path) and path not in PUBLIC and not WRITES_ON_OPEN.search(path) and path not in found:
            found.append(path)
    return found


def fill(db, cid, path):
    if ":" not in path:
        return path
    pick = {":walletId": ("wallets", {}), ":itemId": ("items", {}), ":siteId": ("sites", {}), ":stageId": ("work_stages", {})}
    for token, (coll, q) in pick.items():
        if token in path:
            d = db[coll].find_one({"company_id": cid, **q}, {"_id": 0, "id": 1})
            if not d:
                return None
            path = path.replace(token, d["id"])
    return None if ":" in path else path


def main(argv):
    code, label, only = argv[0], argv[1], argv[2:]
    db = database()
    if code == "CEO":   # the platform console: env sign-in (no PIN), its own screens
        token, first = ceo_token(), db.companies.find_one({}, {"_id": 0, "id": 1})["id"]
        todo = [(r, r.replace(":companyId", first)) for r in (only or CEO_ROUTES)]
    else:
        limited = code.endswith(":limited")   # a site-limited person's own screens
        code = code.split(":")[0]
        company, owner = (people(db, [code], limited_only=True) if limited else people(db, [code], owners=True))[0]
        token = session(company, owner).headers["Authorization"].split(" ", 1)[1]
        todo = [(r, fill(db, company["id"], r)) for r in (only or routes())]
    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for phone, size in PHONES.items():
            for public in ([] if only or code == "CEO" or argv[0].endswith(":limited") else PUBLIC):
                results.append(visit(browser, size, phone, public, public, None))
            for route, path in todo:
                if path is None:
                    results.append({"route": route, "phone": phone, "skipped": "no sample id"})
                    continue
                results.append(visit(browser, size, phone, route, path, token))
        browser.close()
    os.makedirs("/root/sal/mobile", exist_ok=True)
    json.dump(results, open(f"/root/sal/mobile/{label}.json", "w"), indent=1)
    bad = [r for r in results if r.get("wide") or r.get("mainSide") or r.get("cut") or r.get("errors") or r.get("api_5xx") or r.get("blank") or r.get("signed_out") or r.get("fail") or r.get("writes") or r.get("squeezed")]
    print(f"pages {len(results)} sideways {sum(1 for r in results if r.get('wide') or r.get('mainSide'))} cut {sum(1 for r in results if r.get('cut'))} "
          f"errors {sum(1 for r in results if r.get('errors'))} api5xx {sum(1 for r in results if r.get('api_5xx'))} "
          f"blank {sum(1 for r in results if r.get('blank'))} small_taps {sum(r.get('smallCount', 0) for r in results)} "
          f"writes {sum(1 for r in results if r.get('writes'))} squeezed {sum(len(r.get('squeezed') or []) for r in results)} tiny_money {sum(r.get('tinyMoney', 0) for r in results)}")
    for r in bad[:40]:
        print(" ", r["phone"], r["route"], "width", r.get("width"), "main+", r.get("mainSide"), "wide", [w["el"] for w in r.get("wide", [])][:3], "cut", r.get("cut", [])[:2],
              "errors", r.get("errors", [])[:1], "5xx", r.get("api_5xx", [])[:2], "writes", r.get("writes", [])[:2], "squeezed", r.get("squeezed", [])[:3], "blank" if r.get("blank") else "")
    return 0


def visit(browser, size, phone, route, path, token):
    ctx = browser.new_context(viewport=size, device_scale_factor=2, is_mobile=True, has_touch=True)
    if token:
        ctx.add_init_script(f"window.localStorage.setItem('token', {json.dumps(token)});")
    page = ctx.new_page()
    errors, api = [], []
    page.on("pageerror", lambda e: errors.append(str(e)[:160]))
    page.on("response", lambda r: api.append(f"{r.status} {r.url.split('/api/')[-1][:60]}") if "/api/" in r.url and r.status >= 500 else None)
    writes = []
    page.on("request", lambda q: writes.append(f"{q.method} {q.url.split('/api/')[-1][:60]}") if "/api/" in q.url and q.method not in ("GET", "HEAD", "OPTIONS") else None)
    t0 = time.time()
    try:
        page.goto(f"{BASE}/{path}", wait_until="domcontentloaded", timeout=30000)
        try:
            page.wait_for_load_state("networkidle", timeout=15000)
        except Exception:
            pass
        page.wait_for_timeout(800)
        out = page.evaluate(PROBE)
        out["blank"] = page.evaluate("() => (document.body.innerText || '').trim().length < 20")
        out["final"] = page.url.replace(BASE, "")
        out["signed_out"] = bool(token) and out["final"].startswith("/login")
    except Exception as e:
        out = {"fail": str(e)[:160]}
    ctx.close()
    return {"route": route, "phone": phone, "secs": round(time.time() - t0, 1), "errors": errors[:3], "api_5xx": api[:4], "writes": writes[:4], **out}


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
