"""Test-side only (never shipped): one signed-in app session on Expo web + direct pipeline reads with the same phone token.

Preview only (ST7301). Link codes come from the helper given in VERIFY_CODE (default /tmp/code.py <role>); the device key is
kept in /tmp/verify/key_<role>.json for the phase, so each role links once. Every non-GET call is answered here and never
reaches the website (no writes in Phases 11-20), except the phone's own /phone/* calls.
"""
import asyncio
import glob
import json
import os
import subprocess
import urllib.error
import urllib.request

APP = os.environ.get("VERIFY_APP", "https://dharm-app-1--71aox4ph.expo.preview.emergentagent.com")
API = os.environ.get("VERIFY_API", "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/api/owner-app/v1")
CODE = os.environ.get("VERIFY_CODE", "/tmp/code.py")
PIN = os.environ.get("VERIFY_PIN", "4643")
KEYS = "/tmp/verify"
EXE = (glob.glob("/pw-browsers/chromium_headless_shell-*/*/chrome-headless-shell") or [None])[0]
os.makedirs(KEYS, exist_ok=True)


class Session:
    def __init__(self, role: str):
        self.role = role
        self.token = None
        self.sent = []  # (method, path?query) in order
        self.got = []  # (path?query, status, json|None) in order
        self.blocked = []
        self.errors = []

    # ---------- browser ----------
    async def start(self, pw):
        self.browser = await pw.chromium.launch(executable_path=EXE)
        self.ctx = await self.browser.new_context(viewport={"width": 390, "height": 844}, timezone_id="Asia/Kolkata", accept_downloads=True)
        kf = f"{KEYS}/key_{self.role}.json"
        if os.path.exists(kf):
            k = json.load(open(kf))["device_key"]
            await self.ctx.add_init_script(f"try{{if(!sessionStorage.getItem('device_key'))sessionStorage.setItem('device_key',{json.dumps(k)})}}catch(e){{}}")
        self.page = page = await self.ctx.new_page()
        page.on("pageerror", lambda e: self.errors.append("PAGEERROR " + str(e)[:300]))
        page.on("console", lambda m: self.errors.append("CONSOLE " + m.text[:300]) if m.type == "error" and "Failed to load resource" not in m.text else None)

        def onreq(rq):
            if API not in rq.url:
                return
            a = rq.headers.get("authorization")
            if a:
                self.token = a.split(" ", 1)[1]
            if rq.method != "OPTIONS":
                self.sent.append((rq.method, rq.url.split("/v1", 1)[1]))

        async def onresp(rs):
            if API in rs.url and rs.request.method == "GET":
                body = None
                try:
                    body = await rs.json()
                except Exception:
                    pass
                self.got.append((rs.url.split("/v1", 1)[1], rs.status, body))

        page.on("request", onreq)
        page.on("response", onresp)

        async def guard(route):
            rq = route.request
            path = rq.url.split("/v1", 1)[-1].split("?")[0]
            if rq.method not in ("GET", "OPTIONS") and not path.startswith("/phone/") and path != "/universal/estimate":
                self.blocked.append((rq.method, path))
                return await route.fulfill(status=409, json={"detail": "verify: write blocked"})
            await route.fallback()

        await page.route("**/api/owner-app/v1/**", guard)
        return self

    async def enter(self):
        page = self.page
        await page.goto(APP)
        await page.get_by_test_id("darshan-photo").wait_for(timeout=120000)
        await page.wait_for_timeout(2500)
        box = await page.locator('[data-testid="darshan-photo"]').bounding_box()
        await page.mouse.move(box["x"] + 200, box["y"] + 400)
        await page.mouse.down()
        await page.wait_for_timeout(2400)
        await page.mouse.up()
        await page.get_by_test_id("keypad-key-1").wait_for(timeout=8000)
        await page.wait_for_timeout(600)
        if not await page.evaluate("sessionStorage.getItem('device_key')"):
            code = subprocess.check_output(["python3", CODE, self.role], text=True).strip()
            assert len(code) == 8 and code.isdigit(), "no link code"
            for k in code:
                await page.get_by_test_id(f"keypad-key-{k}").click()
            await page.wait_for_timeout(2000)
        for k in PIN:
            await page.get_by_test_id(f"keypad-key-{k}").click()
        await page.get_by_test_id("tab-home").wait_for(timeout=40000)
        await page.wait_for_timeout(3000)
        k = await page.evaluate("sessionStorage.getItem('device_key')")
        if k:
            json.dump({"device_key": k}, open(f"{KEYS}/key_{self.role}.json", "w"))

    async def nav(self, path: str, settle: int = 600):
        await self.page.evaluate("(p)=>{history.pushState({}, '', p); dispatchEvent(new PopStateEvent('popstate', {state: history.state}))}", path)
        await self.page.wait_for_timeout(settle)

    async def vis(self, tid: str, t: int = 0) -> bool:
        loc = self.page.locator(f'[data-testid="{tid}"]:visible').first
        if t:
            try:
                await loc.wait_for(state="visible", timeout=t)
            except Exception:
                return False
        return await loc.count() > 0

    async def tap(self, tid: str, t: int = 8000):
        loc = self.page.locator(f'[data-testid="{tid}"]:visible').first
        await loc.wait_for(state="visible", timeout=t)
        await loc.click(force=True)

    async def answer(self, path: str, since: int, t: float = 40.0):
        """The GET answer for exactly `path` (with its query) that arrived after request index `since`."""
        end = asyncio.get_event_loop().time() + t
        busy = None
        while asyncio.get_event_loop().time() < end:
            for p, st, body in self.got[since:]:
                if p == path:
                    if st in (423, 429, 503):  # the app waits and asks again; its later answer counts
                        busy = (st, body)
                        continue
                    return st, body
            await asyncio.sleep(0.25)
        return busy or (None, None)

    async def stop(self):
        await self.browser.close()

    # ---------- direct pipeline reads (same phone token) ----------
    def api(self, path: str, raw: bool = False, tries: int = 4):
        """GET with the phone token; a 'changed during this read' / busy answer is asked again (the website says Retry)."""
        import time
        for _ in range(tries - 1):
            out = self._api(path, raw)
            if out[0] not in (409, 423, 429, 503):
                return out
            time.sleep(2.5)
        return self._api(path, raw)

    def _api(self, path: str, raw: bool = False):
        h = {"Authorization": f"Bearer {self.token}", "User-Agent": "Mozilla/5.0 (Linux; Android 14) dharm-verify"}
        rq = urllib.request.Request(API + path, headers=h)
        try:
            with urllib.request.urlopen(rq, timeout=90) as x:
                data = x.read()
                return x.status, (data if raw else json.loads(data or b"null")), dict(x.headers)
        except urllib.error.HTTPError as e:
            body = e.read()
            try:
                body = json.loads(body)
            except Exception:
                body = body[:300]
            return e.code, body, dict(e.headers)
