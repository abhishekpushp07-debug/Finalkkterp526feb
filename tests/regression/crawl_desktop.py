"""Desktop pass (read-only): every route at 1920x800, mouse wheel on the page, bottom reach. Resumable like the mobile pass."""
OUT = "/tmp/reg_desktop.json"


async def run(page, ns, token, budget_s=100, user="FU1750_owner"):
    import time
    t_start = time.time()
    rows = ns["load"](OUT)
    done = {r["route"] for r in rows}
    todo = [r for r in ns["ROUTES"] if r not in done]
    errs, bad = [], []
    page.on("pageerror", lambda e: errs.append(str(e)[:160]))
    page.on("response", lambda r: bad.append("%s %s %s" % (r.status, r.request.method, r.url.split("/api/")[1].split("?")[0][:60])) if r.status >= 400 and "/api/" in r.url and "client-errors" not in r.url else None)
    await ns["sign_in"](page, token)

    async def wheel(dy):
        await page.evaluate(ns["PREP"])
        await page.evaluate(ns["MARK"])
        await page.mouse.move(1150, 480)
        await page.mouse.wheel(0, dy)
        await page.wait_for_timeout(350)
        return await page.evaluate(ns["DIFF"])

    hard = False
    for route in todo:
        if time.time() - t_start > budget_s:
            break
        errs.clear(); bad.clear()
        st = await ns["go"](page, route, hard=hard)
        hard = st["crashed"]
        row = {"route": route, "user": user, "viewport": "1920x800", "final": st["path"], "crashed": st["crashed"], "len": st["len"], "range": st["range"], "side": st["side"], "popup": st["dialogs"]}
        if st["dialogs"] and not st["crashed"]:
            row["popup_wheel"] = [e for e in (await wheel(400))["els"] if e["dy"] > 0][:2]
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
            w = await wheel(500)
            row["wheel"] = max([e["dy"] for e in w["els"]] + [w["win"], 0])
            row["wheel_what"] = [e["name"] for e in w["els"] if e["dy"] > 0][:2]
            for _ in range(40):
                before = await page.evaluate("() => document.querySelector('[data-scroll-owner]').scrollTop")
                await page.mouse.wheel(0, 3000)
                await page.wait_for_timeout(60)
                if await page.evaluate("() => document.querySelector('[data-scroll-owner]').scrollTop") == before:
                    break
            end = await page.evaluate("() => { const o = document.querySelector('[data-scroll-owner]'); return {top: Math.round(o.scrollTop), max: o.scrollHeight - o.clientHeight}; }")
            row["bottom_by_wheel"] = abs(end["top"] - end["max"]) <= 3
            row["covered"] = (await page.evaluate(ns["COVER"]) or {}).get("covered", [])
        row["page_errors"] = list(dict.fromkeys(errs))[:3]
        row["api_fail"] = list(dict.fromkeys(bad))[:5]
        rows.append(row)
        ns["save"](OUT, rows)
    print("saved %d of %d routes | this call %.0f s" % (len(rows), len(ns["ROUTES"]), time.time() - t_start))
    return rows
