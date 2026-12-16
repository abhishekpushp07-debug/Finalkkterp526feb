"""Phase 21 pockets 7, 8, 10, 11, 14-18 (app side, live): one browser = one phone, companies switched by sign-out → sign-in.
ST7301 Owner (quick PIN) → sign out → WA2606 Owner (Welcome sheet sign-in) → sign out → TE3200 Owner → … (rapid ×5).
After each sign-in: every main screen's whole DOM text (hidden back-stack screens included) is searched for the other
companies' company name, code and unique list/master names; Back is pressed 4× and searched again; web storage is
dumped. Writes are blocked by core.Session's guard. Logins are spaced 7 s (≤ 10 / minute).
usage: python3 scripts/verify/separation_app.py   -> /tmp/verify/sep_app.json
"""
import asyncio
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "offline-checks"))
import record as R  # noqa: E402
from core import Session, login_row  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

CO = ["ST7301", "WA2606", "TE3200"]
SCREENS = ["/home", "/checking", "/all-reports", "/masters", "/bill", "/payment", "/profile"]


def marks(c):
    rec = R.Rec(c, "owner")
    out = {c}
    for p, a in rec.manifest["answers"].items():
        if not p.startswith(("/lists/", "/masters/", "/home")) or a["status"] != 200:
            continue
        b = json.load(open(f"{rec.dir}/{a['file']}"))["body"]
        stack = [b]
        while stack:
            x = stack.pop()
            if isinstance(x, dict):
                for k, v in x.items():
                    if k in ("name", "company", "company_name") and isinstance(v, str) and len(v) >= 8:
                        out.add(v)
                    stack.append(v)
            elif isinstance(x, list):
                stack.extend(x)
    return out


MARK = {c: marks(c) for c in CO}
UNIQUE = {c: MARK[c] - set().union(*(MARK[o] for o in CO if o != c)) for c in CO}
res = {"steps": [], "leaks": []}


async def dom(s):
    return await s.page.evaluate("() => document.body.textContent")


async def check(s, now, label):
    found = {}
    texts = []
    for path in SCREENS:
        await s.nav(path, 2500)
        texts.append(await dom(s))
    for _ in range(4):
        await s.page.go_back()
        await s.page.wait_for_timeout(900)
        texts.append(await dom(s))
    text = "\n".join(texts)
    for o in CO:
        if o != now:
            hit = [m for m in UNIQUE[o] if m in text][:5]
            if hit:
                found[o] = hit
    store = await s.page.evaluate("() => ({session: {...sessionStorage}, local: {...localStorage}})")
    sign_in = json.loads(store["session"].get("sign_in") or "{}")
    code_ok = sign_in.get("code") in (None, now)
    own = sum(1 for m in UNIQUE[now] if m in text)
    step = {"step": label, "company": now, "own_marks_seen": own, "leak": found, "sign_in_code": sign_in.get("code"), "storage_keys": sorted(store["session"]) + sorted(store["local"]), "code_ok": code_ok}
    res["steps"].append(step)
    if found or not code_ok:
        res["leaks"].append(step)
    print(json.dumps(step, ensure_ascii=False)[:300], flush=True)


async def sheet_sign_in(s, company):
    code, phone, pin = login_row(company)
    page = s.page
    await page.get_by_test_id("darshan-photo").wait_for(timeout=30000)
    await page.wait_for_timeout(1500)
    box = await page.locator('[data-testid="darshan-photo"]').bounding_box()
    await page.mouse.move(box["x"] + 200, box["y"] + 400)
    await page.mouse.down()
    await page.wait_for_timeout(2400)
    await page.mouse.up()
    await page.get_by_test_id("signin-code").wait_for(timeout=15000)
    await page.get_by_test_id("signin-code").fill(code)
    await page.get_by_test_id("signin-phone").fill(phone)
    await page.get_by_test_id("signin-pin").fill(pin)
    await page.get_by_test_id("signin-send").click()
    await page.get_by_test_id("home").wait_for(timeout=40000)
    await page.wait_for_timeout(3000)


async def main():
    async with async_playwright() as pw:
        s = await Session("owner").start(pw)
        await s.enter()
        await s.page.get_by_test_id("home").wait_for(timeout=40000)
        await check(s, "ST7301", "1 ST7301 quick PIN")
        order = ["WA2606", "TE3200", "ST7301", "WA2606", "TE3200"]
        for i, c in enumerate(order):
            await s.sign_out()
            time.sleep(7)
            await sheet_sign_in(s, c if c != "ST7301" else "owner")
            await check(s, c, f"{i + 2} switch to {c}")
        # Pocket 8: the remembered sign-in is the last company's; a reload (new start) + quick PIN opens that company
        await s.page.reload()
        time.sleep(7)
        code, _, pin = login_row(order[-1])
        page = s.page
        await page.get_by_test_id("darshan-photo").wait_for(timeout=60000)
        await page.wait_for_timeout(2500)
        box = await page.locator('[data-testid="darshan-photo"]').bounding_box()
        await page.mouse.move(box["x"] + 200, box["y"] + 400)
        await page.mouse.down()
        await page.wait_for_timeout(2400)
        await page.mouse.up()
        await page.get_by_test_id("keypad-key-1").wait_for(timeout=8000)
        for k in pin:
            await page.get_by_test_id(f"keypad-key-{k}").click()
        await page.get_by_test_id("home").wait_for(timeout=40000)
        await page.wait_for_timeout(3000)
        await check(s, order[-1], "8 quick PIN after reload")
        await s.page.screenshot(path="/app/mobile/reports-check/p21-after-switches-home.png")
        await s.sign_out()
        res["errors"] = s.errors[:10]
        res["writes_blocked"] = [m for m in s.sent if m[0] != "GET"][:20]
        await s.stop()
    json.dump(res, open("/tmp/verify/sep_app.json", "w"), indent=1, ensure_ascii=False)
    print("LEAKS", len(res["leaks"]), "unique marks", {c: len(UNIQUE[c]) for c in CO})


asyncio.run(main())
