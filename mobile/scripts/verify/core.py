"""Test-side only (never shipped): one signed-in app session on Expo web + direct pipeline reads with the same phone token.

Preview only (ST7301). Phase 12+: the app's own website sign-in (Phase 26): the company code + phone are put where the app
keeps a remembered sign-in, Darshan is held and the PIN typed on the quick-PIN keypad (credentials read from
/app/memory/test_credentials.md at run time, never printed). No phone is linked. Direct reads use the same Bearer token
through curl (Cloudflare refuses python urllib, error 1010). Every non-GET call is answered here and never reaches the
website (no writes in Phases 11-20), except the sign-in itself.
"""
import asyncio
import glob
import json
import os
import subprocess
import re
import sys

APP = os.environ.get("VERIFY_APP", "https://dharm-app-1--71aox4ph.expo.preview.emergentagent.com")
API = os.environ.get("VERIFY_API", "https://construction-books-5--6d50sbnr.preview.emergentagent.com/api/owner-app/v1")
WHO = {"owner": "Step1 Owner", "super": "S1 Site Supervisor", "checker": "Step Checker"}
CORS = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*", "Access-Control-Allow-Methods": "*"}
UA = "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/131 Mobile Safari/537.36 dharm-verify"


def login_row(role):
    """(company code, phone, PIN) of a preview test person; never printed. A company code as role = that company's Owner."""
    if role in ("WA2606", "TE3200"):
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "offline-checks"))
        import record
        return record.creds(role, "owner")
    if role == "FU1750-viewer":  # F-62-3: read-only, the file's site_a_viewer row + its TEST_LOGIN_PIN line (never guessed)
        text = open("/app/memory/test_credentials.md", encoding="utf-8").read()
        row = next(r for r in text.splitlines() if r.startswith("| F175 site_a_viewer | FU1750 |"))
        return "FU1750", re.sub(r"\D", "", row.split("|")[3]), re.search(r"TEST_LOGIN_PIN: `(\d{4})`", text)[1]
    text = open("/app/memory/test_credentials.md", encoding="utf-8").read().split("Preview test website", 1)[1]
    for row in text.splitlines():
        if row.startswith("| ") and WHO[role] in row and "ST7301" in row:
            cells = [c.strip().strip("`") for c in row.strip().strip("|").split("|")]
            return re.findall(r"[A-Z]{2}\d{4}", cells[1])[0], re.sub(r"\D", "", cells[2]), re.sub(r"\D", "", cells[3])
    raise RuntimeError("login row not found")
KEYS = "/tmp/verify"
# Snapshot mode (Phase 13+): VERIFY_SNAPSHOT=1 serves the app and the direct reads from /app/mobile/.snapshot (the Phase 29
# recording of the preview's READ answers); the sign-in is answered here; nothing reaches the website. An address that was
# not recorded is answered 404 and noted per R-step, so that R-line becomes `live pending` instead of a result.
SNAP = os.environ.get("VERIFY_SNAPSHOT") == "1"
SNAPDIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".snapshot", "ST7301")
ROLEDIR = {"owner": "owner", "super": "supervisor", "checker": "checker"}
_MANI = {}


def snap(role, pq):
    d = os.path.join(SNAPDIR, ROLEDIR[role])
    if role not in _MANI:
        f = os.path.join(d, "manifest.json")
        _MANI[role] = json.load(open(f))["answers"] if os.path.exists(f) else {}
    hit = _MANI[role].get(pq)
    if not hit:
        return None
    r = json.load(open(os.path.join(d, hit["file"])))
    return r["status"], r["body"], r.get("headers") or {}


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
        self.block = "R-1"  # the R-step running now (snapshot mode notes what was not recorded per step)
        self.missing = []  # (R-step, path?query) not in the snapshot
        self.allow = []  # Phase 56: regexes of write paths a journey lets through (jobs, sign-out, account close on TEST people)

    # ---------- browser ----------
    async def start(self, pw):
        self.browser = await pw.chromium.launch(executable_path=EXE)
        self.ctx = await self.browser.new_context(viewport={"width": 390, "height": 844}, timezone_id="Asia/Kolkata", accept_downloads=True)
        code, phone, _ = login_row(self.role)
        await self.ctx.add_init_script(f"try{{if(!sessionStorage.getItem('sign_in'))sessionStorage.setItem('sign_in',{json.dumps(json.dumps({'code': code, 'phone': phone}))})}}catch(e){{}}")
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
            if rq.method not in ("GET", "OPTIONS") and path != "/universal/estimate" and not any(re.fullmatch(a, path) for a in self.allow):
                self.blocked.append((rq.method, path))
                return await route.fulfill(status=409, json={"detail": "verify: write blocked"})
            if SNAP:
                if rq.method == "OPTIONS":
                    return await route.fulfill(status=204, headers=CORS)
                pq = rq.url.split("/v1", 1)[1]
                got = snap(self.role, pq) if rq.method == "GET" else None
                await asyncio.sleep(0.15)
                if got is None:
                    self.missing.append((self.block, pq))
                    return await route.fulfill(status=404, headers=CORS, json={"detail": "snapshot: not recorded"})
                hdr = {k: v for k, v in got[2].items() if k != "content-type"}
                return await route.fulfill(status=got[0], headers={**CORS, **hdr}, json=got[1])
            await route.fallback()

        if SNAP:
            async def auth(route):
                if route.request.method == "OPTIONS":
                    return await route.fulfill(status=204, headers=CORS)
                owner = self.role == "owner"
                return await route.fulfill(status=200, headers=CORS, json={"token": "snapshot", "user": {"name": WHO[self.role], "is_owner": owner}})
            await self.ctx.route("**/api/auth/**", auth)
            await self.ctx.route(re.compile(r"preview\.emergentagent\.com/api/(?!auth|owner-app)"), lambda r: r.abort())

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
        for k in login_row(self.role)[2]:
            await page.get_by_test_id(f"keypad-key-{k}").click()
        await page.get_by_test_id("tab-home").wait_for(timeout=40000)
        await page.wait_for_timeout(3000)

    async def sign_out(self):
        await self.nav("/profile", 1500)
        await self.tap("settings-signout")
        await self.tap("signout-yes")
        await self.page.get_by_test_id("darshan-photo").wait_for(timeout=20000)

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
        if SNAP:
            got = snap(self.role, path)
            if got is None:
                self.missing.append((self.block, path))
                return None, None, {}
            return got[0], (json.dumps(got[1]).encode() if raw else got[1]), got[2]
        out = subprocess.run(["curl", "-s", "-m", "90", "-A", UA, "-H", f"Authorization: Bearer {self.token}", "-D", "-", API + path],
                             capture_output=True, timeout=100)
        head, _, data = out.stdout.partition(b"\r\n\r\n")
        while head.startswith(b"HTTP/") and data.startswith(b"HTTP/"):  # 100-continue / proxies
            head, _, data = data.partition(b"\r\n\r\n")
        lines = head.decode("latin-1").split("\r\n")
        try:
            status = int(lines[0].split()[1])
        except Exception:  # noqa: BLE001
            return None, None, {}
        headers = dict(x.split(": ", 1) for x in lines[1:] if ": " in x)
        if raw:
            return status, data, headers
        try:
            body = json.loads(data or b"null")
        except Exception:  # noqa: BLE001
            body = data[:300]
        return status, body, headers
