# Read-only mobile retest (iteration 417): squeezed text buttons, tap-32 icon sizes, overflow, tab scroll, broadcast tiles.
# Usage: python mobile_retest_iter417.py <owner|ceo> <w> <h> <route> [<route> ...]   (token file /tmp/mob/tok.json, never printed)
import json, sys, os
from playwright.sync_api import sync_playwright

BASE = [l.split("=", 1)[1].strip() for l in open("/app/frontend/.env") if l.startswith("REACT_APP_BACKEND_URL=")][0].rstrip("/")
TOK = json.load(open("/tmp/mob/tok.json"))
who, w, h = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
routes = sys.argv[4:]
SHOTS = "/tmp/mob/shots417"
os.makedirs(SHOTS, exist_ok=True)
IDS = ["new-fd-btn", "new-bg-btn", "budget-tab-month", "budget-tab-range", "budget-tab-special", "run-payroll-btn", "wp-add-stage"]
JS = r"""(ids) => { const vw = innerWidth; const shown = e => { const r = e.getBoundingClientRect(); const s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
 const nm = e => (e.getAttribute('data-testid') || e.getAttribute('aria-label') || (e.innerText || '').trim().slice(0, 28) || e.tagName).replace(/\s+/g, ' ');
 const out = {dsw: document.documentElement.scrollWidth, vw, ids: {}, squeezed: [], offscreen: [], tap32: [], smallIcons: [], tabs: null, tiles: null, wpSave: null};
 for (const id of ids) { const e = document.querySelector(`[data-testid="${id}"]`); if (!e) continue; const r = e.getBoundingClientRect();
   out.ids[id] = `${Math.round(r.width)}x${Math.round(r.height)} need${e.scrollWidth} L${Math.round(r.left)} R${Math.round(r.right)}`; }
 for (const b of document.querySelectorAll('button,[role=button],a[href]')) { if (!shown(b)) continue; const r = b.getBoundingClientRect();
   if (b.scrollWidth > b.clientWidth + 2 && getComputedStyle(b).overflowX === 'visible') out.squeezed.push(`${nm(b)} w${Math.round(r.width)} need${b.scrollWidth}`);
   let sc = false; for (let p = b.parentElement; p && p !== document.body; p = p.parentElement) if (/(auto|scroll|hidden)/.test(getComputedStyle(p).overflowX)) { sc = true; break; }
   if (!sc && (r.right > vw + 1 || r.left < -1)) out.offscreen.push(`${nm(b)} L${Math.round(r.left)} R${Math.round(r.right)}`);
   const txt = (b.innerText || '').trim(); if (b.tagName === 'BUTTON' && !txt && b.querySelector('svg') && (r.width < 32 || r.height < 32)) out.smallIcons.push(`${nm(b)} ${Math.round(r.width)}x${Math.round(r.height)}`); }
 const t32 = {}; for (const e of document.querySelectorAll('.tap-32')) { if (!shown(e)) continue; const r = e.getBoundingClientRect(); const k = `${nm(e)} ${Math.round(r.width)}x${Math.round(r.height)}`; t32[k] = (t32[k] || 0) + 1; }
 out.tap32 = Object.entries(t32).slice(0, 8).map(([k, v]) => `${k} x${v}`);
 const hearts = [...document.querySelectorAll('[data-testid^="attach-heart"],[data-testid*="heart"]')].filter(shown).slice(0, 30);
 const hs = {}; for (const e of hearts) { const r = e.getBoundingClientRect(); const k = `${Math.round(r.width)}x${Math.round(r.height)}`; hs[k] = (hs[k] || 0) + 1; } out.hearts = hs;
 out.heartLefts = [...new Set(hearts.map(e => Math.round(e.getBoundingClientRect().left)))].slice(0, 6);
 const tabBtn = [...document.querySelectorAll('button')].find(b => (b.innerText || '').trim().toLowerCase() === 'overview');
 const ann = [...document.querySelectorAll('button')].find(b => /Announcement/.test(b.innerText || '') && shown(b));
 if (ann) { const g = ann.parentElement; out.tiles = [...g.children].map(c => { const r = c.getBoundingClientRect(); return `${(c.innerText||'').replace(/\s+/g,' ').trim()}:${Math.round(r.width)}/${c.scrollWidth} T${Math.round(r.top)}`; });
   const card = g.closest('div[style*="border-radius: 14px"]'); if (card) { const cr = card.getBoundingClientRect(); out.tiles.push(`card L${Math.round(cr.left)} R${Math.round(cr.right)}`); } }
 if (tabBtn) { const bar = tabBtn.parentElement; const tb = [...bar.children].map(c => { const r = c.getBoundingClientRect(); return `${nm(c)}:${Math.round(r.width)}/${c.scrollWidth}`; });
   out.tabs = {bar: `${bar.scrollWidth}/${bar.clientWidth} ox=${getComputedStyle(bar).overflowX}`, tb}; }
 const save = [...document.querySelectorAll('button')].find(b => /^Save/.test((b.innerText || '').trim()) && shown(b));
 const add = document.querySelector('[data-testid="wp-add-stage"]');
 if (save && add) { const a = add.getBoundingClientRect(), s = save.getBoundingClientRect(); out.wpSave = `add R${Math.round(a.right)} T${Math.round(a.top)} save L${Math.round(s.left)} T${Math.round(s.top)} overlap=${a.right > s.left + 1 && Math.abs(a.top - s.top) < 20}`; }
 return out; }"""
with sync_playwright() as p:
    b = p.chromium.launch()
    m = w < 800
    ctx = b.new_context(viewport={"width": w, "height": h}, is_mobile=m, has_touch=m)
    ctx.add_init_script(f"window.localStorage.setItem('token', {json.dumps(TOK[who])});")
    blocked = []
    def guard(r):
        if r.request.method not in ("GET", "HEAD", "OPTIONS") and "/api/" in r.request.url:
            blocked.append(r.request.method + " " + r.request.url.split("/api/")[1][:40]); return r.abort()
        return r.continue_()
    ctx.route("**/*", guard)
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)[:100]))
    for rt in routes:
        try:
            page.goto(f"{BASE}/{rt}", wait_until="domcontentloaded", timeout=40000)
            try: page.wait_for_load_state("networkidle", timeout=12000)
            except Exception: pass
            page.wait_for_timeout(1200)
            o = page.evaluate(JS, IDS)
            print(f"== {who} {w} /{rt} docSW {o['dsw']}/{o['vw']}")
            for k in ("ids", "squeezed", "offscreen", "smallIcons", "tap32", "hearts", "heartLefts", "tabs", "tiles", "wpSave"):
                if o.get(k): print("  ", k, o[k] if not isinstance(o[k], list) else o[k][:10])
            page.screenshot(path=f"{SHOTS}/{who}_{w}_{rt.replace('/', '_')[:40]}.jpg", quality=40, full_page=False, type="jpeg")
        except Exception as e:
            print(w, rt, "FAIL", str(e)[:150])
    print("blocked writes:", blocked, "pageerrors:", errs[:3])
    b.close()
