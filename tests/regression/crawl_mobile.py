"""Mobile second pass (read-only): top-third finger drag, bottom reach + what a floating button hides, drag back up, wide tables.
Resumable: every call continues after the last saved route. Run through the browser tool with `page` at 390x844."""
OUT = "/tmp/reg_mobile.json"


async def run(page, ns, token, budget_s=80, user="FU1750_owner"):
    import time
    t_start = time.time()
    rows = ns["load"](OUT)
    done = {r["route"] for r in rows}
    todo = [r for r in ns["ROUTES"] if r not in done]
    finger = await ns["make_finger"](page)
    cal = await ns["calibrate"](page, finger)
    errs, bad = [], []
    page.on("pageerror", lambda e: errs.append(str(e)[:160]))
    page.on("response", lambda r: bad.append("%s %s %s" % (r.status, r.request.method, r.url.split("/api/")[1].split("?")[0][:60])) if r.status >= 400 and "/api/" in r.url and "client-errors" not in r.url else None)
    await ns["sign_in"](page, token)
    hard = False
    for route in todo:
        if time.time() - t_start > budget_s:
            break
        errs.clear(); bad.clear()
        st = await ns["go"](page, route, hard=hard)
        hard = False
        row = {"route": route, "user": user, "viewport": "390x844", "final": st["path"], "crashed": st["crashed"], "len": st["len"], "range": st["range"], "side": st["side"], "popup": st["dialogs"], "settle_ms": st["settle_ms"]}
        if st["crashed"]:
            hard = True
        elif st["dialogs"]:
            row["popup_moved"] = [e for e in (await finger(195, 620, 0, -300))["els"] if e["dy"] > 0][:2]
            close = page.locator('[data-testid="company-modal-close"]')
            if await close.count():
                await close.first.click()
            else:
                await page.keyboard.press("Escape")
            await page.wait_for_timeout(600)
            st = await page.evaluate(ns["STATE"])
            row["popup_left_open"] = st["dialogs"]
            row["range"] = st["range"]
        if not st["crashed"] and st["range"] > 20:
            await page.evaluate("() => { const o = document.querySelector('[data-scroll-owner]'); if (o) o.scrollTop = 0; }")
            f1 = await finger(195, 300, 0, -280)
            row["top_third"] = max([e["dy"] for e in f1["els"]] + [f1["win"], 0])
            row["top_third_what"] = [e["name"] for e in f1["els"] if e["dy"] > 0][:2]
            cov = await page.evaluate(ns["COVER"])
            row["bottom_top"] = cov["top"] if cov else None
            row["covered"] = cov["covered"] if cov else []
            f2 = await finger(195, 320, 0, 300)
            row["back_up"] = min([e["dy"] for e in f2["els"]] + [f2["win"], 0])
            await page.evaluate("() => { const o = document.querySelector('[data-scroll-owner]'); if (o) o.scrollTop = 0; }")
            await page.wait_for_timeout(120)
            w = await page.evaluate(ns["WIDE"])
            if w:
                fh = await finger(min(330, w["x"] + 80), w["y"], -220, 0)
                fv = await finger(w["x"], w["y"], 0, -260)
                row["wide"] = {"name": w["name"], "rangeX": w["rangeX"], "sideways": max([abs(e["dx"]) for e in fh["els"]] + [0]), "vertical_from_table": max([e["dy"] for e in fv["els"]] + [fv["win"], 0])}
        row["page_errors"] = list(dict.fromkeys(errs))[:3]
        row["api_fail"] = list(dict.fromkeys(bad))[:5]
        rows.append(row)
        ns["save"](OUT, rows)
    print("calibration %s px | saved %d of %d routes | this call %.0f s" % (cal, len(rows), len(ns["ROUTES"]), time.time() - t_start))
    return rows
