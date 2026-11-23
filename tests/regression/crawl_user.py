"""Light mobile pass for one user (read-only): each address -> crash / no-access page / blank, and one finger drag that must move something
when anything on the screen can scroll. Used for restricted users and the CEO panel. Resumable per output file."""
SCROLLERS = """() => [...document.querySelectorAll('body *')].filter(e => { const s = getComputedStyle(e); if (!['auto', 'scroll'].includes(s.overflowY) || e.scrollHeight <= e.clientHeight + 20) return false; const r = e.getBoundingClientRect(); return r.width > 150 && r.height > 150 && r.left < innerWidth && r.right > 0; }).map(e => (e.dataset.testid || e.tagName) + ':' + (e.scrollHeight - e.clientHeight))"""
MENU = """() => [...document.querySelectorAll('[data-testid="app-sidebar"] a[href]')].map(a => a.getAttribute('href')).filter((h, i, all) => h.startsWith('/') && all.indexOf(h) === i)"""
WHAT = """() => { const o = document.querySelector('[data-scroll-owner]') || document.body; const t = (o.innerText || '').replace(/\\s+/g, ' ').trim(); const i = t.indexOf('Access not assigned'); return i >= 0 ? t.slice(i, i + 150) : t.slice(0, 90); }"""


async def run(page, ns, token, user, extra, out, budget_s=95, menu=True):
    import time
    t_start = time.time()
    rows = ns["load"](out)
    finger = await ns["make_finger"](page)
    cal = await ns["calibrate"](page, finger)
    errs, bad = [], []
    page.on("pageerror", lambda e: errs.append(str(e)[:160]))
    page.on("response", lambda r: bad.append("%s %s" % (r.status, r.url.split("/api/")[1].split("?")[0][:50])) if r.status >= 400 and "/api/" in r.url and "client-errors" not in r.url else None)
    await ns["sign_in"](page, token, extra[0])
    await page.wait_for_timeout(1500)
    items = await page.evaluate(MENU) if menu else []
    routes = list(dict.fromkeys(items + extra))
    done = {r["route"] for r in rows}
    hard = False
    for route in [r for r in routes if r not in done]:
        if time.time() - t_start > budget_s:
            break
        errs.clear(); bad.clear()
        st = await ns["go"](page, route, hard=hard)
        hard = st["crashed"]
        row = {"route": route, "user": user, "in_menu": route in items, "final": st["path"], "crashed": st["crashed"], "denied": st["denied"], "len": st["len"], "side": st["side"], "popup": st["dialogs"]}
        if st["dialogs"]:
            close = page.locator('[data-testid="company-modal-close"]')
            if await close.count():
                await close.first.click()
            else:
                await page.keyboard.press("Escape")
            await page.wait_for_timeout(500)
        row["scrollers"] = (await page.evaluate(SCROLLERS))[:3]
        row["doc_range"] = await page.evaluate("() => document.documentElement.scrollHeight - innerHeight")
        if not st["crashed"] and (row["scrollers"] or row["doc_range"] > 20):
            await page.evaluate("() => { document.querySelectorAll('body *').forEach(e => { if (e.scrollTop) e.scrollTop = 0; }); scrollTo(0, 0); }")
            f = await finger(195, 560, 0, -300)
            row["moved"] = max([e["dy"] for e in f["els"]] + [f["win"], 0])
        row["text"] = await page.evaluate(WHAT)
        row["page_errors"] = list(dict.fromkeys(errs))[:2]
        row["api_fail"] = list(dict.fromkeys(bad))[:4]
        rows.append(row)
        ns["save"](out, rows)
    print("%s: calibration %s px | menu items %d | saved %d of %d addresses | %.0f s" % (user, cal, len(items), len(rows), len(routes), time.time() - t_start))
    return rows, items
