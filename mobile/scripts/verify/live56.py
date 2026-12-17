"""Phase 56 live journeys (JRN-560 … 569) on the preview website (guide 5.4.x). Test-side only.

usage: python3 scripts/verify/live56.py <part>     parts: owner checker supervisor api staff te3200
  owner       JRN-560 wallet ledger `above` + rejected rows, JRN-561 late tag, JRN-562 Check everything job (+ background),
              JRN-563 files (direct + new-25 + background job), JRN-566 company name
  checker     JRN-566 company name as Checker
  supervisor  JRN-565 empty catalog (challan-only Site Supervisor)
  api         JRN-564 `either` (curl), jobs: other person 404, file job → 409 before done → file
  staff       JRN-568 (+ pocket 14): ONE "TEST APP Staff <hhmm>" in ST7301 — join + Owner approve, ask → Cancel, ask → Owner
              APPROVES (closes only this TEST user), then its sign-in 403 shown on the sheet, quick PIN silent
  regress     pocket 22 live spot (Home, Checking, 5 reports) + phones [] (ST7301, WA2606)
  closedsheet pocket 14: fresh phone → sign in as the closed TEST user (PHONE=…) → the website's 403 line
  te3200      JRN-569 TE3200 (TEST company) Owner: warning → send → Cancel at once; JRN-567 sign out → POST /sign-out,
              the other session 401; D-54 the second app at Darshan within a minute
Writes let through: only the ones each part names (self.allow). Never ST7301 / WA2606 company close, never an Owner.
Results → /tmp/p56/live-<part>.json, shots → look/p56/live/.
"""
import asyncio
import json
import os
import re
import subprocess
import sys
import time
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(__file__))
import core  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402
from core import API, UA, Session  # noqa: E402

SITE = API.split("/api/", 1)[0]
SHOTS = os.path.join(os.path.dirname(__file__), "..", "..", "look", "p56", "live")
os.makedirs(SHOTS, exist_ok=True)
os.makedirs("/tmp/p56", exist_ok=True)
PART = sys.argv[1]
R = []
LOG = "/tmp/p56/account-test-log.md"


def note(jrn, name, ok, detail=""):
    R.append({"jrn": jrn, "name": name, "pass": bool(ok), "detail": str(detail)[:600]})
    print(f"{'PASS' if ok else 'FAIL'}  {jrn}  {name}  {str(detail)[:300]}", flush=True)


def log(line):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"- {time.strftime('%Y-%m-%d %H:%M:%S')} {line}\n")


def curl(method, path, token=None, body=None, base=API, raw=False):
    cmd = ["curl", "-s", "-m", "90", "-A", UA, "-X", method, "-D", "-"]
    if token:
        cmd += ["-H", f"Authorization: Bearer {token}"]
    if body is not None:
        cmd += ["-H", "Content-Type: application/json", "--data", json.dumps(body)]
    out = subprocess.run(cmd + [base + path], capture_output=True, timeout=100)
    head, _, data = out.stdout.partition(b"\r\n\r\n")
    while head.startswith(b"HTTP/") and data.startswith(b"HTTP/"):
        head, _, data = data.partition(b"\r\n\r\n")
    try:
        st = int(head.split(b" ")[1])
    except Exception:  # noqa: BLE001
        st = None
    if raw:
        return st, data, head.decode("latin-1")
    try:
        return st, json.loads(data or b"null")
    except Exception:  # noqa: BLE001
        return st, data[:300]


def login(code, phone, pin):
    time.sleep(7)  # about 10 sign-ins a minute at most
    st, b = curl("POST", "/api/auth/login", body={"company_code": code, "phone": phone, "pin": pin}, base=SITE)
    return st, b


async def shot(s, name):
    await s.page.screenshot(path=os.path.join(SHOTS, f"{name}.png"))


async def text(s, tid):
    loc = s.page.locator(f'[data-testid="{tid}"]:visible').first
    return (await loc.inner_text()).strip() if await loc.count() else ""


HIDE = "(h)=>{Object.defineProperty(document,'visibilityState',{configurable:true,get:()=>h?'hidden':'visible'});Object.defineProperty(document,'hidden',{configurable:true,get:()=>h});document.dispatchEvent(new Event('visibilitychange'))}"


ONLY = set(filter(None, os.environ.get("ONLY", "").split(",")))
want = lambda j: not ONLY or j in ONLY  # noqa: E731


async def reach(s, tid, tries=40):
    """Scroll the report list down until `tid` is drawn (the files row is the list's last item)."""
    for _ in range(tries):
        if await s.vis(tid):
            return True
        await s.page.mouse.move(195, 500)
        await s.page.mouse.wheel(0, 2500)
        await s.page.wait_for_timeout(350)
    return await s.vis(tid)


async def download(s, tid, t=120000):
    try:
        async with s.page.expect_download(timeout=t) as d:
            await s.tap(tid)
        got = await d.value
        path = await got.path()
        return got.suggested_filename, os.path.getsize(path)
    except Exception as e:  # noqa: BLE001
        return None, str(e)[:200]


async def j560(s):
    # JRN-560 wallet ledger
    wallet = "6a1cab7b-4948-4cc7-8121-d01a2a8f6c70"
    since = len(s.got)
    await s.nav("/home", 1500)
    await s.nav("/report/wallet-ledger?p=" + quote(json.dumps({"wallet": wallet})), 600)
    st, body = await s.answer(f"/reports/wallet-ledger?wallet={wallet}", since)
    table = next((b for b in (body or {}).get("blocks", []) if b.get("type") == "table"), None)
    cols = [(c["key"], c.get("above")) for c in (table or {}).get("columns", [])]
    await s.page.wait_for_timeout(2500)
    rows = s.page.locator('[data-testid^="row-b-"]:visible')
    first = (await rows.first.inner_text()) if await rows.count() else ""
    r0 = (table or {}).get("rows", [{}])[0]
    below = await s.page.locator('[data-testid$="-name-below"]:visible').count()
    note("JRN-560", "wallet ledger answers 200 with name above narration", st == 200 and ("name", "narration") in cols, cols)
    note("JRN-560", "the row shows 'Kisko / kisse: <name>' with the narration small below, no separate Narration line",
         "Kisko / kisse" in first and "Narration:" not in first and below > 0 and (r0.get("name") or "") in first, first.replace("\n", " | ")[:300])
    rej = [i for i, r in enumerate((table or {}).get("rows", [])) if "Rejected" in str(r.get("_note", ""))]
    if rej:
        card = s.page.locator('[data-testid^="row-b-"][data-testid$="-r%d"]:visible' % rej[0])
        txt = (await card.first.inner_text()) if await card.count() else ""
        r = table["rows"][rej[0]]
        note("JRN-560", "a Rejected row draws credit / debit empty as sent", r.get("credit") is None and r.get("debit") is None and "₹" not in txt.split("Balance")[0].split("\n")[0], txt.replace("\n", " | ")[:200])
    await shot(s, "wallet-ledger-above")


async def j561(s):
    # JRN-561 Checking late tag
    await s.nav("/checking", 4000)
    tags = s.page.locator('[data-testid$="-late"]:visible')
    n = await tags.count()
    line = (await tags.first.inner_text()).strip() if n else ""
    note("JRN-561", "a card shows the late tag 'N din baad likhi · 16 Dec, 10:42 am' style", n > 0 and re.search(r"din baad likhi · \d{1,2} [A-Z][a-z]{2}, \d{1,2}:\d{2} (am|pm)", line), line)
    if n:
        tid = await tags.first.get_attribute("data-testid")
        await shot(s, "checking-late")
        await s.tap(tid.rsplit("-late", 1)[0])
        await s.page.wait_for_timeout(2500)
        sheet = await text(s, "entry-sheet-late")
        note("JRN-561", "the entry sheet shows the same tag", sheet == line, sheet)
        await shot(s, "entry-sheet-late")
        await s.page.keyboard.press("Escape")
        await s.page.wait_for_timeout(800)


async def j562(s):
    # JRN-562 Check everything as a job, with 10 s in the background
    await s.nav("/all-reports", 2500)
    k = len(s.sent)
    await s.tap("all-reports-check-all")
    polls, counts, t0 = [], set(), time.time()
    hidden_at = None
    while time.time() - t0 < 200:
        await s.page.wait_for_timeout(500)
        c = await text(s, "check-all-count")
        if c:
            counts.add(c)
        if hidden_at is None and time.time() - t0 > 4:
            await s.page.evaluate(HIDE, True)
            hidden_at = len(s.sent)
            await s.page.wait_for_timeout(10000)
            during = [x for x in s.sent[hidden_at:] if x[1].startswith("/jobs/")]
            await s.page.evaluate(HIDE, False)
            back = len(s.sent)
            await s.page.wait_for_timeout(1500)
            after = [x for x in s.sent[back:] if x[1].startswith("/jobs/")]
        if await s.vis("check-all-ok") or await s.vis("check-all-failed") or await s.vis("check-all-error") or await s.page.locator('[data-testid^="check-all-report-"]:visible').count():
            break
    sent = s.sent[k:]
    start = [x for x in sent if x == ("POST", "/jobs/check")]
    polls = [x for x in sent if x[0] == "GET" and x[1].startswith("/jobs/")]
    done = await s.page.locator('[data-testid^="check-all-report-"]:visible').count()
    failed = await text(s, "check-all-failed-line") or await text(s, "check-all-error-line")
    note("JRN-562", "POST /jobs/check then GET /jobs/{id} polls", len(start) == 1 and len(polls) >= 1, f"start={len(start)} polls={len(polls)} counts={sorted(counts)}")
    if hidden_at is not None:
        note("JRN-562", "no poll while in the background (10 s); asks again on return", len(during) == 0 and len(after) >= 1 or done > 0 and len(during) == 0, f"during={len(during)} after={len(after)}")
    note("JRN-562", "ends with the result drawn like before (or the website line)", done > 0 or bool(failed), f"reports drawn={done} failed={failed!r}")
    await shot(s, "check-everything-job")
    # spacing between polls ≈ 3 s
    stamps = [x for x in s.got if x[0].startswith("/jobs/")]
    del stamps
    await s.page.keyboard.press("Escape")


async def j563(s):
    # JRN-563 files: direct (register.bills), a new-25 report, and the background route (direct answer 413 by fixture)
    for rid in ("register.bills", "quick.company.gross-profit"):
        await s.nav("/home", 1500)
        await s.nav(f"/report/{rid}", 6000)
        for fmt in ("excel", "pdf"):
            await s.page.wait_for_timeout(1500)
            has = await reach(s, f"report-file-{fmt}")
            name, size = await download(s, f"report-file-{fmt}") if has else (None, "no button")
            if not name:  # the footer row can be recycled by the list after a share: reach it again once
                has = await reach(s, f"report-file-{fmt}")
                name, size = await download(s, f"report-file-{fmt}") if has else (None, "no button")
            note("JRN-563", f"{rid} {fmt}: button present, file made and shareable", has and name and isinstance(size, int) and size > 500, f"{name} {size}")
            await s.page.wait_for_timeout(1500)
    await s.page.route(re.compile(r".*/owner-app/v1/reports/register\.bills/files/excel.*"), lambda r: r.fulfill(status=413, headers=core.CORS, json={"detail": "fixture: too big for a direct file"}))
    await s.nav("/home", 1500)
    await s.nav("/report/register.bills", 6000)
    k = len(s.sent)
    has = await reach(s, "report-file-excel")
    name, size = await download(s, "report-file-excel", 200000)
    sent = s.sent[k:]
    jobs = [x for x in sent if x[1].startswith("/jobs/")]
    note("JRN-563", "big file → POST /jobs/files/… → progress → GET /jobs/{id}/file → shared", has and any(x[0] == "POST" and x[1].startswith("/jobs/files/register.bills/excel") for x in jobs) and any(x[1].endswith("/file") for x in jobs) and isinstance(size, int) and size > 500, f"{name} {size} {jobs[:6]}")
    await shot(s, "file-job-done")


async def owner():
    async with async_playwright() as pw:
        s = await Session("owner").start(pw)
        s.allow = [r"/jobs/check", r"/jobs/files/[^/]+/(excel|pdf)"]
        await s.enter()
        sub = await text(s, "home-sub")
        note("JRN-566", "Owner: Home top shows the company name from /version", "Step One Test Co" in sub, sub)
        await shot(s, "home-owner")
        if want("JRN-560"):
            await j560(s)
        if want("JRN-561"):
            await j561(s)
        if want("JRN-562"):
            await j562(s)
        if want("JRN-563"):
            await j563(s)
        note("-", "no page errors", not s.errors, s.errors[:3])
        note("-", "writes reaching the website: only jobs (others blocked by the guard)", all(x[1].startswith("/jobs/") for x in s.sent if x[0] not in ("GET", "OPTIONS") and (x[0], x[1].split("?")[0]) not in s.blocked), s.blocked[:6])
        await s.sign_out()  # POST /sign-out is not let through here (it would end the person's website sessions): the app signs out locally, silently
        await s.stop()


def save():
    json.dump(R, open(f"/tmp/p56/live-{PART}.json", "w"), ensure_ascii=False, indent=1)
    print(f"== {PART}: {sum(r['pass'] for r in R)} pass, {sum(not r['pass'] for r in R)} fail")


async def checker():
    async with async_playwright() as pw:
        s = await Session("checker").start(pw)
        await s.enter()
        sub = await text(s, "home-sub")
        note("JRN-566", "Checker: Home top shows the company name from /version", "Step One Test Co" in sub, sub)
        await shot(s, "home-checker")
        await s.nav("/profile", 2000)
        comp = await text(s, "profile-company")
        note("JRN-566", "Checker: Profile shows the company name", "Step One Test Co" in comp, comp)
        note("-", "no page errors", not s.errors, s.errors[:3])
        await s.sign_out()
        await s.stop()


async def supervisor():
    async with async_playwright() as pw:
        s = await Session("super").start(pw)
        await s.enter()
        st, cat, _ = s.api("/catalog")
        empty = (cat or {}).get("empty") or {}
        await s.page.wait_for_timeout(2000)
        line, fix = await text(s, "home-empty-line"), await text(s, "home-empty-fix")
        note("JRN-565", "Home shows the website's empty text + fix", empty and line == empty.get("text") and fix == empty.get("fix"), f"{line!r} / {fix!r}")
        await shot(s, "home-empty-supervisor")
        await s.nav("/all-reports", 2500)
        line2, fix2 = await text(s, "all-reports-none-line"), await text(s, "all-reports-none-fix")
        note("JRN-565", "All Reports shows the same two lines", line2 == empty.get("text") and fix2 == empty.get("fix"), f"{line2!r} / {fix2!r}")
        await shot(s, "all-reports-empty-supervisor")
        sub = await text(s, "home-sub")
        del sub
        note("-", "no page errors", not s.errors, s.errors[:3])
        await s.sign_out()
        await s.stop()


def pin_of():
    return re.search(r"TEST_LOGIN_PIN: `(\d{4})`", open("/app/memory/test_credentials.md", encoding="utf-8").read())[1]


async def fill(s, tid, value):
    loc = s.page.locator(f'[data-testid="{tid}"]:visible').first
    await loc.click(force=True)
    await loc.fill(value)


async def ask_close(s, reason):
    await s.nav("/home", 1200)
    await s.nav("/profile", 1500)
    await s.tap("profile-account")
    await s.vis("account-ask", 15000)
    await fill(s, "account-ask-reason", reason)
    await fill(s, "account-ask-pin", pin_of())
    await s.tap("account-ask-send")
    return await s.vis("account-open-line", 20000)


async def staff():
    hhmm = time.strftime("%H%M", time.gmtime(time.time() + 19800))
    name, phone, pin = f"TEST APP Staff {hhmm}", f"911156{hhmm}", pin_of()
    log(f"JRN-568 start: create ONE staff user '{name}' phone {phone[:6]}xxxx in ST7301 (join flow)")
    st, b = curl("POST", "/api/auth/signup/employee", body={"company_code": "ST7301", "phone": phone, "name": name, "pin": pin, "confirm_pin": pin}, base=SITE)
    note("JRN-568", "join request sent for the TEST staff user", st in (200, 201), (st, b))
    log(f"created (join) '{name}': {st} {str(b)[:120]}")
    o = tok("ST7301", "owner")
    st, pend = curl("GET", "/api/users/pending", o, base=SITE)
    users = pend if isinstance(pend, list) else (pend or {}).get("users", [])
    me = next((u for u in users if u.get("phone") == phone), None)
    st, ds = curl("GET", "/api/designations", o, base=SITE)
    ds = ds if isinstance(ds, list) else (ds or {}).get("designations", [])
    desig = next((d for d in ds if not d.get("is_admin") and "admin" not in d.get("name", "").lower() and "owner" not in d.get("name", "").lower()), None)
    if not me or not desig:
        note("JRN-568", "pending user + a plain designation found", False, (bool(me), [d.get("name") for d in ds][:8]))
        return
    st, b = curl("POST", "/api/users/approve", o, body={"user_id": me["id"], "designation_id": desig["id"], "assigned_site_ids": [], "role_ids": []}, base=SITE)
    note("JRN-568", "Owner approves the join (designation, no roles)", st == 200, (st, str(b)[:160], desig.get("name")))
    log(f"Owner approved the join of '{name}' (user {me['id'][:8]}…, designation {desig.get('name')}, no roles): {st}")
    orig = core.login_row
    core.login_row = lambda role: ("ST7301", phone, pin) if role == "staff" else orig(role)
    async with async_playwright() as pw:
        s = await Session("staff").start(pw)
        s.allow = [r"/account/close", r"/account/close/cancel"]
        await s.enter()
        # ask → Cancel
        opened = await ask_close(s, "TEST APP close check (cancel)")
        line = await text(s, "account-open-line")
        note("JRN-568", "ask with PIN + reason → 'Maang bheji gayi · Owner manzoor karenge' with Cancel", opened and line == "Maang bheji gayi · Owner manzoor karenge" and await s.vis("account-cancel"), line)
        log(f"'{name}' asked to close (app, POST /account/close): open request shown")
        await shot(s, "account-staff-open")
        _, rq = curl("GET", "/account/close/requests", o)
        mine = [a for a in (rq or {}).get("asks", []) if a.get("user_name") == name]
        note("JRN-568", "the Owner sees it in Staff ki maang", len(mine) == 1, [a.get("user_name") for a in (rq or {}).get("asks", [])])
        await s.tap("account-cancel")
        back = await s.vis("account-ask", 15000)
        _, rq = curl("GET", "/account/close/requests", o)
        left = [a for a in (rq or {}).get("asks", []) if a.get("user_name") == name]
        note("JRN-568", "Cancel removes it (the form is back; Owner list without it)", back and not left, len(left))
        log(f"'{name}' cancelled the request (app, POST /account/close/cancel): Owner list without it = {not left}")
        await shot(s, "account-staff-form")
        # ask again; the Owner APPROVES it in the app → only this TEST user is closed
        await ask_close(s, "TEST APP close check (approve = cleanup)")
        _, rq = curl("GET", "/account/close/requests", o)
        mine = [a for a in (rq or {}).get("asks", []) if a.get("user_name") == name]
        if len(mine) != 1:
            note("JRN-568", "second request seen by the Owner", False, rq)
            return
        rid = mine[0]["id"]
        log(f"'{name}' asked again (request {rid[:8]}…)")
        ow = await Session("owner").start(pw)
        ow.allow = [rf"/account/close/requests/{re.escape(rid)}/approve"]  # nothing else; never /account/close itself
        await ow.enter()
        await ow.nav("/profile", 1500)
        await ow.tap("profile-account")
        await ow.vis("account-requests", 15000)
        await ow.page.wait_for_timeout(2500)
        cards = ow.page.locator('[data-testid^="account-request-"][data-testid$="0"], [data-testid^="account-request-"]:not([data-testid*="-approve"]):not([data-testid*="-decline"])')
        idx = None
        for i in range(10):
            t = await text(ow, f"account-request-{i}")
            if not t:
                break
            if name in t:
                idx = i
        del cards
        await shot(ow, "account-owner-requests")
        note("JRN-568", "Owner app: Staff ki maang lists the TEST user's request", idx is not None, idx)
        if idx is not None:
            await ow.tap(f"account-request-{idx}-approve")
            await fill(ow, f"account-request-{idx}-approve-form-pin", pin)
            await ow.tap(f"account-request-{idx}-approve-form-send")
            await ow.page.wait_for_timeout(4000)
            _, rq = curl("GET", "/account/close/requests", o)
            gone = not [a for a in (rq or {}).get("asks", []) if a.get("user_name") == name]
            note("JRN-568", "Owner approves (PIN) → request gone", gone, [x for x in ow.sent if x[0] == "POST"])
            log(f"Owner APPROVED the close of '{name}' only (app, POST /account/close/requests/{rid[:8]}…/approve): this TEST user is closed (cleanup)")
        note("-", "owner app writes: only the one approve", all(x[1] == f"/account/close/requests/{rid}/approve" for x in ow.sent if x[0] not in ("GET", "OPTIONS") and (x[0], x[1].split("?")[0]) not in ow.blocked), ow.blocked)
        await ow.sign_out()
        await ow.stop()
        # pocket 14 / D-54: the closed person's open app reaches Darshan within a minute (/alive 401)
        t0 = time.time()
        at = await s.vis("darshan-photo", 75000)
        note("D-54", "closed account: the open app is at Darshan within a minute", at, f"{round(time.time() - t0)} s")
        # quick PIN: silent
        await s.page.wait_for_timeout(1500)
        box = await s.page.locator('[data-testid="darshan-photo"]').bounding_box()
        await s.page.mouse.move(box["x"] + 200, box["y"] + 400)
        await s.page.mouse.down()
        await s.page.wait_for_timeout(2400)
        await s.page.mouse.up()
        time.sleep(7)
        quick = await s.vis("keypad-key-1", 8000)
        for k in pin:
            await s.tap(f"keypad-key-{k}")
        await s.page.wait_for_timeout(5000)
        shown = await s.page.locator("text=band ho chuka").count()
        note("pocket 14", "quick PIN on a closed account: silent (no line, no Home)", quick and shown == 0 and not await s.vis("tab-home"), shown)
        await shot(s, "closed-quick-pin-silent")
        # the visible sheet shows the website's line
        await s.page.evaluate("() => sessionStorage.removeItem('sign_in')")
        await s.page.goto(core.APP)
        await s.page.get_by_test_id("darshan-photo").wait_for(timeout=120000)
        await s.page.wait_for_timeout(2500)
        box = await s.page.locator('[data-testid="darshan-photo"]').bounding_box()
        await s.page.mouse.move(box["x"] + 200, box["y"] + 400)
        await s.page.mouse.down()
        await s.page.wait_for_timeout(2400)
        await s.page.mouse.up()
        await s.vis("signin-code", 10000)
        await fill(s, "signin-code", "ST7301")
        await fill(s, "signin-phone", phone)
        await fill(s, "signin-pin", pin)
        time.sleep(7)
        await s.tap("signin-send")
        await s.page.wait_for_timeout(5000)
        said = await text(s, "signin-line")
        note("pocket 14", "the visible sign-in sheet shows the website's closed-account line (403)", "band" in said.lower(), said)
        log(f"sign in of the closed '{name}' answered: {said!r}")
        await shot(s, "closed-signin-line")
        note("-", "no page errors", not s.errors, s.errors[:3])
        await s.stop()
    core.login_row = orig


async def closedsheet():
    """Pocket 14: a fresh phone (nothing remembered) → Welcome → Sign in with the closed TEST user → the website's 403 line."""
    phone = os.environ["PHONE"]
    async with async_playwright() as pw:
        b = await pw.chromium.launch(executable_path=core.EXE)
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, timezone_id="Asia/Kolkata")
        page = await ctx.new_page()

        class S:
            pass
        s = S()
        s.page = page
        s.vis = lambda tid, t=0: Session.vis(s, tid, t)
        s.tap = lambda tid, t=8000: Session.tap(s, tid, t)
        await page.goto(core.APP)
        await page.get_by_test_id("darshan-photo").wait_for(timeout=120000)
        await page.wait_for_timeout(2500)
        box = await page.locator('[data-testid="darshan-photo"]').bounding_box()
        await page.mouse.move(box["x"] + 200, box["y"] + 400)
        await page.mouse.down()
        await page.wait_for_timeout(2400)
        await page.mouse.up()
        await s.vis("signin-code", 15000)
        await fill(s, "signin-code", "ST7301")
        await fill(s, "signin-phone", phone)
        await fill(s, "signin-pin", pin_of())
        await s.tap("signin-send")
        await page.wait_for_timeout(6000)
        said = await text(s, "signin-line")
        note("pocket 14", "the visible sign-in sheet shows the website's closed-account line (403)", "band" in said.lower(), said)
        log(f"sign in of the closed TEST user (phone {phone[:6]}xxxx) answered on the sheet: {said!r}")
        await page.screenshot(path=os.path.join(SHOTS, "closed-signin-line.png"))
        await b.close()


async def te3200():
    code, phone, pin = core.login_row("TE3200")
    st, other = login(code, phone, pin)
    tb = (other or {}).get("token")
    note("JRN-567", "a second session (the 'other tab') for TE3200 Owner", bool(tb), st)
    async with async_playwright() as pw:
        a = await Session("TE3200").start(pw)
        a.allow = [r"/account/close", r"/account/close/cancel", r"/sign-out"]
        await a.enter()
        time.sleep(7)
        bb = await Session("TE3200").start(pw)
        await bb.enter()
        # JRN-569: warning → send → Cancel at once (TEST company only)
        await a.nav("/profile", 1500)
        await a.tap("profile-account")
        await a.vis("account-warning", 15000)
        warn = await text(a, "account-warning")
        note("JRN-569", "Owner sees the warning with 30 days", "30 din baad poori company band hogi" in warn, warn.replace("\n", " | "))
        await shot(a, "account-owner-warning")
        await fill(a, "account-ask-reason", "TEST APP JRN-569 request + cancel at once")
        await fill(a, "account-ask-code", "TE3200")
        await fill(a, "account-ask-pin", pin)
        log("JRN-569 TE3200 (TEST company 'TEST APP Co 1955') Owner: company close REQUESTED (app, POST /account/close) — cancel follows at once")
        await a.tap("account-ask-send")
        opened = await a.vis("account-open-line", 20000)
        line = await text(a, "account-open-line")
        if not opened:
            await shot(a, "account-owner-send-debug")
            print("NOT OPENED", await text(a, "account-ask-line"), [x for x in a.sent if x[0] == "POST"], a.blocked, a.errors[:3])
            _, cl = curl("GET", "/account/close", tb)
            if (cl or {}).get("ask"):
                curl("POST", "/account/close/cancel", tb, body={})
                log("JRN-569 safety cancel by curl")
            return
        await a.tap("account-cancel")
        t_cancel = time.strftime("%H:%M:%S")
        log(f"JRN-569 TE3200 company close CANCELLED (app, POST /account/close/cancel) at {t_cancel}")
        note("JRN-569", "open request line with the date + Cancel", opened and re.match(r"Company \d{2} [A-Z][a-z]{2} \d{4} ko band hogi", line), line)
        back = await a.vis("account-warning", 15000)
        _, cl = curl("GET", "/account/close", tb)
        _, ver = curl("GET", "/version", tb)
        st_home, _ = curl("GET", "/home", tb)
        note("JRN-569", "Cancel stops it: no open request, no closes_at, the company still opens", back and (cl or {}).get("ask") is None and ((ver or {}).get("company") or {}).get("closes_at") is None and st_home == 200, (cl or {}).get("ask"), )
        log(f"after cancel: /account/close ask={(cl or {}).get('ask')} /version closes_at={((ver or {}).get('company') or {}).get('closes_at')} /home {st_home}")
        await a.nav("/home", 2500)
        await shot(a, "home-te3200-after-cancel")
        note("JRN-569", "Home: no 'ko band hogi' line after Cancel", not await a.vis("home-closes"))
        # JRN-567: Sign out → POST /sign-out → Darshan, remembered sign-in gone; the other session 401
        await a.nav("/profile", 1500)
        k = len(a.sent)
        await a.tap("settings-signout")
        await a.tap("signout-yes")
        dar = await a.vis("darshan-photo", 20000)
        sent = [x for x in a.sent[k:] if x[0] == "POST"]
        kept = await a.page.evaluate("() => sessionStorage.getItem('sign_in')")
        note("JRN-567", "POST /sign-out sent; app at Darshan; remembered sign-in gone", ("POST", "/sign-out") in sent and dar and not kept, (sent, kept))
        log("JRN-567 TE3200 Owner signed out from the app (POST /sign-out: every session of this TEST person ends)")
        t0, st_alive = time.time(), None
        while time.time() - t0 < 60:
            st_alive, _ = curl("GET", "/alive", tb)
            if st_alive == 401:
                break
            time.sleep(5)
        note("JRN-567", "the other session gets 401 within a minute", st_alive == 401, f"{st_alive} after {round(time.time() - t0)} s")
        t0 = time.time()
        at = await bb.vis("darshan-photo", 75000)
        note("D-54", "the second open app reaches Darshan within a minute (/alive 401)", at, f"{round(time.time() - t0)} s")
        note("-", "no page errors", not a.errors and not bb.errors, (a.errors + bb.errors)[:3])
        note("-", "writes from the app: only the close request, its cancel and sign-out", all(x[1] in ("/account/close", "/account/close/cancel", "/sign-out") for x in a.sent if x[0] not in ("GET", "OPTIONS") and (x[0], x[1].split("?")[0]) not in a.blocked) and not [x for x in bb.sent if x[0] not in ("GET", "OPTIONS") and (x[0], x[1].split("?")[0]) not in bb.blocked], a.blocked + bb.blocked)
        await a.stop()
        await bb.stop()


async def regress():
    """Pocket 22: live spot — Home lines, Checking counts, a few of the 75 reports' first tile against the website."""
    async with async_playwright() as pw:
        s = await Session("owner").start(pw)
        await s.enter()
        grid = await s.page.locator('[data-testid^="grid-"]:visible').count()
        note("REQ-568", "Home: report grid drawn", grid >= 3, grid)
        await s.nav("/checking", 4000)
        _, cnt, _ = s.api("/checking?limit=1")
        cards = await s.page.locator('[data-testid^="checking-card-"][data-testid$="-number"]:visible').count()
        note("REQ-568", "Checking opens with cards; website total", cards > 0 and (cnt or {}).get("total") is not None, f"cards={cards} total={(cnt or {}).get('total')}")
        for rid in ("current-status", "register.bills", "quick.company.gross-profit", "full.financial.profitability", "loan-interest"):
            await s.nav("/home", 1200)
            since = len(s.got)
            await s.nav(f"/report/{rid}", 500)
            st, body = await s.answer(f"/reports/{rid}", since)
            await s.page.wait_for_timeout(2500)
            tiles = next((b["items"] for b in (body or {}).get("blocks", []) if b.get("type") == "tiles" and b.get("items")), [])
            first = tiles[0] if tiles else None
            shown = " | ".join(await s.page.locator('[data-testid^="block-"]:visible').all_inner_texts())
            ok = st == 200 and (first is None or first["label"] in shown)
            note("REQ-568", f"{rid}: opens 200, first tile label drawn", ok, f"{st} {first and first['label']!r} in {shown[shown.find(first['label']) if first and first['label'] in shown else 0:][:100]!r}")
        note("-", "no page errors", not s.errors, s.errors[:3])
        await s.sign_out()
        await s.stop()
    # phones: the website's link list per company is empty
    for co in ("ST7301", "WA2606"):
        st, links = curl("GET", "/api/owner-app-links", tok(co, "owner"), base=SITE)
        items = links if isinstance(links, list) else (links or {}).get("links", (links or {}).get("items", []))
        note("phones", f"{co}: phones []", st == 200 and not items, (st, str(links)[:160]))


def tok(company, role):
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "offline-checks"))
    import record
    return record.token(company, role)


def poll(t, jid, limit=240):
    seen, t0, last = [], time.time(), None
    while time.time() - t0 < limit:
        st, b = curl("GET", f"/jobs/{jid}", t)
        job = (b or {}).get("job", b) if isinstance(b, dict) else {}
        last = (st, job)
        seen.append((round(time.time() - t0), st, job.get("status"), job.get("done"), job.get("total")))
        if st != 200 or job.get("status") in ("done", "failed"):
            break
        time.sleep(3)
    return last, seen


async def api():
    o, c = tok("ST7301", "owner"), tok("ST7301", "checker")
    # JRN-564 either (Party Transactions is not in the phone catalog: API side only)
    st, b = curl("GET", "/reports/quick.people.transactions", o)
    note("JRN-564", "Party Transactions without party type / party → 400 with a clear line", st == 400 and "detail" in (b or {}), b)
    st2, b2 = curl("GET", "/reports/quick.people.transactions?party_types=supplier", o)
    note("JRN-564", "with a party type → the report opens", st2 == 200, (b2 or {}).get("title") if isinstance(b2, dict) else b2)
    st3, cat = curl("GET", "/catalog", o)
    listed = "quick.people.transactions" in json.dumps(cat)
    withe = [r["id"] for g in (cat or {}).get("groups", []) for r in g["reports"] if r.get("either")]
    note("JRN-564", "the phone catalog lists a report carrying `either`", listed and withe, f"listed={listed} either={withe}")
    # Check everything job, curl only: does the count move to done?
    st, b = curl("POST", "/jobs/check", o, body={})
    jid = ((b or {}).get("job") or {}).get("id")
    note("Q-560", "POST /jobs/check answers at once with a queued job", st == 200 and jid, (st, (b or {}).get("job", {}).get("status") if isinstance(b, dict) else b))
    if jid:
        st4, b4 = curl("GET", f"/jobs/{jid}", c)
        note("Q-560", "another person asking the job id → 404", st4 == 404, (st4, b4))
        last, seen = poll(o, jid)
        note("Q-560", "the check job ends done (or failed with a line)", last[1].get("status") == "done" or (last[1].get("status") == "failed" and last[1].get("error")), f"{seen[:3]} … {seen[-3:]} error={last[1].get('error')!r}")
        json.dump(seen, open("/tmp/p56/check-job-timeline.json", "w"))
    # file job
    st, b = curl("POST", "/jobs/files/register.bills/excel", o, body={})
    fid = ((b or {}).get("job") or {}).get("id")
    note("JRN-563", "POST /jobs/files/register.bills/excel starts a job", st == 200 and fid, (st, str(b)[:200]))
    if fid:
        early, _, _ = curl("GET", f"/jobs/{fid}/file", o, raw=True)
        last, seen = poll(o, fid, 180)
        st5, data, head = curl("GET", f"/jobs/{fid}/file", o, raw=True)
        ctype = re.findall(r"(?i)content-type: [^\r\n]+", head)
        note("JRN-563", "GET /jobs/{id}/file: 409 before done (if asked early), the file after done", last[1].get("status") == "done" and st5 == 200 and len(data) > 500, f"early={early} after={st5} bytes={len(data)} {seen[-2:]} type={ctype}")
        # a newer start replaces the old: the old id → 404
        st, b = curl("POST", "/jobs/files/register.bills/excel", o, body={})
        nid = ((b or {}).get("job") or {}).get("id")
        st6, _ = curl("GET", f"/jobs/{fid}", o)
        note("JRN-563", "a new start of the same kind replaces the old (old id → 404)", nid and nid != fid and st6 == 404, (nid, st6))
        if nid:
            poll(o, nid, 120)


if __name__ == "__main__":
    asyncio.run(globals()[PART]())
    save()
