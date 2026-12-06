import json, sys
from playwright.sync_api import sync_playwright
import os
BASE = os.environ.get("BASE_OVERRIDE") or [l.split("=", 1)[1].strip() for l in open("/app/frontend/.env") if l.startswith("REACT_APP_BACKEND_URL=")][0].rstrip("/")
TOK = json.load(open("/tmp/mob/tok.json  # token file written by a helper (never printed); delete after run"))
who, w, h, mode = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]   # mode: now | old (min-width auto override)
routes = sys.argv[5:]
JS = r"""() => { const m=document.querySelector('main.app-main-content')||document.body; const out={msw:m.scrollWidth, mcw:m.clientWidth, dsw:document.documentElement.scrollWidth, squeezed:[]};
 for (const b of document.querySelectorAll('button,[role=button]')) { const r=b.getBoundingClientRect(); if (!r.width || getComputedStyle(b).visibility==='hidden') continue;
   if (b.scrollWidth > b.clientWidth + 2 && getComputedStyle(b).overflowX==='visible') out.squeezed.push(`${(b.getAttribute('data-testid')||b.innerText||'').slice(0,34).replace(/\n/g,' ')} w${Math.round(r.width)} need${b.scrollWidth} R${Math.round(r.right)}`); }
 out.n=out.squeezed.length; out.squeezed=out.squeezed.slice(0,5); return out; }"""
with sync_playwright() as p:
    b = p.chromium.launch()
    m = w < 800
    ctx = b.new_context(viewport={"width": w, "height": h}, is_mobile=m, has_touch=m)
    ctx.add_init_script(f"window.localStorage.setItem('token', {json.dumps(TOK[who])});")
    if mode == "old" or os.environ.get("OLDCSS"):
        ctx.add_init_script("document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='@media (max-width:768px){button,[role=button]{min-width:auto !important}}';document.head.appendChild(s);});")
    ctx.route("**/*", lambda r: r.abort() if (r.request.method not in ("GET", "HEAD", "OPTIONS") and "/api/" in r.request.url and "estimate" not in r.request.url) else r.continue_())
    page = ctx.new_page()
    for rt in routes:
        try:
            page.goto(f"{BASE}/{rt}", wait_until="domcontentloaded", timeout=40000)
            try: page.wait_for_load_state("networkidle", timeout=12000)
            except Exception: pass
            page.wait_for_timeout(900)
            o = page.evaluate(JS)
            if "security verification" in page.content(): print("CHALLENGE", rt); continue
            flag = "MAIN-SIDEWAYS" if o["msw"] > o["mcw"] + 1 else ""
            print(mode, w, rt, flag, f"main {o['msw']}/{o['mcw']} doc {o['dsw']}", "squeezed", o["n"], o["squeezed"])
        except Exception as e:
            print(mode, w, rt, "FAIL", str(e)[:120])
    b.close()
