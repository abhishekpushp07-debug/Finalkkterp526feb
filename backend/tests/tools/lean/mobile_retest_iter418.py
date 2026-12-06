# Read-only mobile retest (iteration 418): sideways scroll of [data-testid=app-main-content], off-screen/cut buttons, squeezed labels, small taps, wrapped header rows.
# Usage: python mobile_retest_iter418.py <owner|ceo> <w> <h> <route> [<route> ...]   (token file /tmp/mob/tok.json, never printed)
import json, sys, os
from playwright.sync_api import sync_playwright

BASE = [l.split("=", 1)[1].strip() for l in open("/app/frontend/.env") if l.startswith("REACT_APP_BACKEND_URL=")][0].rstrip("/")
TOK = json.load(open("/tmp/mob/tok.json"))
who, w, h = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
routes = sys.argv[4:]
SHOTS = "/tmp/mob/shots418"
os.makedirs(SHOTS, exist_ok=True)
IDS = ["new-fd-btn", "new-bg-btn", "run-payroll-btn", "wp-add-stage", "wp-save-grid", "add-party-type-btn", "add-income-btn"]
JS = r"""(ids) => { const vw = innerWidth; const shown = e => { const r = e.getBoundingClientRect(); const s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
 const nm = e => (e.getAttribute('data-testid') || e.getAttribute('aria-label') || (e.innerText || '').trim().slice(0, 28) || e.tagName).replace(/\s+/g, ' ');
 const m = document.querySelector('[data-testid=app-main-content]');
 const out = {dsw: document.documentElement.scrollWidth, vw, main: m ? `${m.scrollWidth}/${m.clientWidth}` : 'none', mainOver: m ? m.scrollWidth - m.clientWidth : -1,
   ids: {}, squeezed: [], offscreen: [], small: [], wide: [], inner: [], textOut: []};
 const mr = m ? m.getBoundingClientRect() : {left: 0, right: vw};
 for (const id of ids) { const e = document.querySelector(`[data-testid="${id}"]`); if (!e) continue; const r = e.getBoundingClientRect();
   out.ids[id] = `${Math.round(r.width)}x${Math.round(r.height)} need${e.scrollWidth} L${Math.round(r.left)} R${Math.round(r.right)} T${Math.round(r.top)}`; }
 for (const b of document.querySelectorAll('button,[role=button],a[href],input,select')) { if (!shown(b)) continue; const r = b.getBoundingClientRect();
   if (b.tagName !== 'INPUT' && b.tagName !== 'SELECT' && b.scrollWidth > b.clientWidth + 2 && getComputedStyle(b).overflowX === 'visible') out.squeezed.push(`${nm(b)} w${Math.round(r.width)} need${b.scrollWidth}`);
   let sc = null; for (let p = b.parentElement; p && p !== m && p !== document.body; p = p.parentElement) { if (/(auto|scroll|hidden)/.test(getComputedStyle(p).overflowX) && p.scrollWidth > p.clientWidth + 1) { sc = p; break; } }
   if (!sc && (r.right > vw + 1 || r.left < -1)) out.offscreen.push(`${nm(b)} L${Math.round(r.left)} R${Math.round(r.right)}`);
   if (b.tagName !== 'INPUT' && b.tagName !== 'SELECT' && !sc && (r.width < 32 || r.height < 32) && !b.closest('table') ) { const t = (b.innerText||'').trim(); if (!t || b.querySelector('svg')) out.small.push(`${nm(b)} ${Math.round(r.width)}x${Math.round(r.height)}`); } }
 // inner page-level blocks that scroll sideways (not tables / tab bars)
 if (m) for (const e of m.querySelectorAll('div,section,form,header')) { const s = getComputedStyle(e); if (!/(auto|scroll)/.test(s.overflowX)) continue; if (e.scrollWidth > e.clientWidth + 1 && !e.querySelector(':scope > table, :scope > div > table') && e.clientWidth > vw * 0.7) out.inner.push(`${(e.getAttribute('data-testid')||e.className||'div').toString().slice(0,50)} ${e.scrollWidth}/${e.clientWidth}`); }
 // elements whose right edge passes main's right edge but are not inside a scroll box
 if (m) for (const e of m.querySelectorAll('*')) { if (!shown(e) || e.closest('svg')) continue; const r = e.getBoundingClientRect(); if (r.right <= mr.right + 1) continue;
   let sc = false; for (let p = e.parentElement; p && p !== m; p = p.parentElement) { if (/(auto|scroll|hidden)/.test(getComputedStyle(p).overflowX)) { sc = true; break; } }
   if (!sc && e.children.length === 0) out.wide.push(`${nm(e).slice(0,30)} R${Math.round(r.right)}`); }
 out.wide = out.wide.slice(0, 8);
 return out; }"""
with sync_playwright() as p:
    b = p.chromium.launch()
    mob = w < 800
    ctx = b.new_context(viewport={"width": w, "height": h}, is_mobile=mob, has_touch=mob)
    ctx.add_init_script(f"window.localStorage.setItem('token', {json.dumps(TOK[who])});")
    blocked = []
    def guard(r):
        if r.request.method not in ("GET", "HEAD", "OPTIONS") and "/api/" in r.request.url:
            blocked.append(r.request.method + " " + r.request.url.split("/api/")[1][:40]); return r.abort()
        return r.continue_()
    ctx.route("**/*", guard)
    page = ctx.new_page()
    errs, bad = [], []
    page.on("pageerror", lambda e: errs.append(str(e)[:100]))
    page.on("response", lambda r: bad.append(f"{r.status} {r.url.split('/api/')[1][:40]}") if "/api/" in r.url and r.status >= 400 else None)
    for rt in routes:
        try:
            page.goto(f"{BASE}/{rt}", wait_until="domcontentloaded", timeout=40000)
            try: page.wait_for_load_state("networkidle", timeout=12000)
            except Exception: pass
            page.wait_for_timeout(1200)
            o = page.evaluate(JS, IDS)
            flag = "OK" if o["mainOver"] <= 0 and not o["offscreen"] else "SIDEWAYS"
            print(f"== {who} {w} /{rt} final={page.url.replace(BASE,'')[:40]} docSW {o['dsw']}/{o['vw']} main {o['main']} {flag}")
            for k in ("ids", "squeezed", "offscreen", "small", "inner", "wide"):
                if o.get(k): print("  ", k, o[k] if not isinstance(o[k], list) else o[k][:10])
            page.screenshot(path=f"{SHOTS}/{who}_{w}_{rt.replace('/', '_')[:40]}.jpg", quality=40, full_page=False, type="jpeg")
        except Exception as e:
            print(w, rt, "FAIL", str(e)[:150])
    print("blocked writes:", blocked, "pageerrors:", errs[:3], "failed calls:", sorted(set(bad))[:10])
    b.close()
