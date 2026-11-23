"""Mobile clip pass (read-only): finds text or controls cut off by the left or right edge of the phone screen on every route.
Things inside a sideways-scrollable box (wide tables, chip rows) are not counted. Resumable."""
OUT = "/tmp/reg_clip.json"
CLIP = """() => { const W = innerWidth; const out = []; const seen = new Set();
  const inScroller = e => { let p = e.parentElement; while (p && p !== document.body && !p.hasAttribute('data-scroll-owner')) { const s = getComputedStyle(p); if (['auto', 'scroll'].includes(s.overflowX) && p.scrollWidth > p.clientWidth + 2) return true; p = p.parentElement; } return false; };
  const root = document.querySelector('[data-scroll-owner]') || document.body;
  for (const e of root.querySelectorAll('h1, h2, h3, p, span, label, button, a, input, select, textarea, td, th, [role="button"], [role="combobox"]')) {
    const r = e.getBoundingClientRect(); if (r.width < 6 || r.height < 6 || r.bottom < 60 || r.top > innerHeight) continue;
    const s = getComputedStyle(e); if (s.visibility === 'hidden' || s.display === 'none' || +s.opacity === 0) continue;
    const left = r.left < -2, right = r.right > W + 2; if (!left && !right) continue;
    if (e.closest('[data-testid="app-sidebar"], [data-testid="mobile-menu-overlay"], [data-testid="support-widget-panel"]')) continue;
    if (inScroller(e)) continue;
    const hasText = (e.innerText || e.value || e.placeholder || '').trim().length > 0 || ['INPUT', 'SELECT', 'TEXTAREA', 'BUTTON'].includes(e.tagName); if (!hasText) continue;
    let clipped = true; { let p = e.parentElement; clipped = false; while (p && p !== document.documentElement) { const ps = getComputedStyle(p); if (ps.overflowX !== 'visible') { clipped = true; break; } p = p.parentElement; } }
    const key = (e.dataset.testid || '') + Math.round(r.left) + ':' + Math.round(r.top); if (seen.has(key)) continue; seen.add(key);
    out.push({what: (e.dataset.testid || e.tagName.toLowerCase()) + ' "' + (e.innerText || e.value || e.placeholder || '').trim().replace(/\\s+/g, ' ').slice(0, 28) + '"', side: left ? 'LEFT' : 'RIGHT', px: Math.round(left ? -r.left : r.right - W), y: Math.round(r.top)});
    if (out.length >= 5) break; }
  return out; }"""


async def run(page, ns, token, budget_s=95, routes=None):
    import time
    t_start = time.time()
    rows = ns["load"](OUT)
    done = {r["route"] for r in rows}
    await ns["sign_in"](page, token)
    for route in [r for r in (routes or ns["ROUTES"]) if r not in done]:
        if time.time() - t_start > budget_s:
            break
        st = await ns["go"](page, route, max_ms=5000)
        if st["dialogs"]:
            close = page.locator('[data-testid="company-modal-close"]')
            if await close.count():
                await close.first.click()
            else:
                await page.keyboard.press("Escape")
            await page.wait_for_timeout(400)
        found = []
        await page.evaluate("() => { const o = document.querySelector('[data-scroll-owner]'); if (o) { o.style.scrollBehavior = 'auto'; o.scrollTop = 0; } }")
        for step in range(4):
            found += await page.evaluate(CLIP)
            more = await page.evaluate("() => { const o = document.querySelector('[data-scroll-owner]'); if (!o) return false; const b = o.scrollTop; o.scrollTop = b + innerHeight - 140; return o.scrollTop > b + 5; }")
            if not more:
                break
            await page.wait_for_timeout(120)
        uniq = list({f["what"] + f["side"]: f for f in found}.values())[:5]
        wob = await page.evaluate("() => { const o = document.querySelector('[data-scroll-owner]'); if (!o) return null; o.scrollTop = 0; const sx = o.scrollWidth - o.clientWidth; let widest = null; if (sx > 1) { const or_ = o.getBoundingClientRect(); let worst = 0; for (const e of o.querySelectorAll('*')) { const r = e.getBoundingClientRect(); if (r.width < 4 || r.height < 4) continue; let p = e.parentElement, inner = false; while (p && p !== o) { const s = getComputedStyle(p); if (s.overflowX !== 'visible') { inner = true; break; } p = p.parentElement; } if (inner) continue; const over = Math.max(r.right - or_.right, or_.left - r.left); if (over > worst) { worst = over; widest = (e.dataset.testid || e.tagName.toLowerCase() + '.' + (e.className || '').toString().slice(0, 40)) + ' +' + Math.round(over) + 'px'; } } } return {sideways: sx, widest}; }")
        rows.append({"route": route, "crashed": st["crashed"], "clipped": uniq, "page_sideways": (wob or {}).get("sideways", 0), "widest": (wob or {}).get("widest")})
        ns["save"](OUT, rows)
    print("clip pass: saved %d routes | %.0f s" % (len(rows), time.time() - t_start))
    return rows
