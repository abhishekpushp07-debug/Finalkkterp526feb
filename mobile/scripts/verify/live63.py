"""Phase 63 live (test-side). Parts: read (no saves) · dk (ST7301 Daily Kharch ×2: double tap, forced drop) ·
pay (WA2606 Payment ×1) · bill (ST7301 Individual Bill ×1 + duplicate-invoice warning, not saved).
Writes only ST7301 / WA2606, ₹1, remarks "TEST app phase63". Log: /tmp/p63/live.json
usage: python3 scripts/verify/live63.py read|dk|pay|bill
"""
import asyncio
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))
from core import Session  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

OUT, IDS = {}, json.load(open("/tmp/p63ids.json"))
SHOTS = os.path.join(os.path.dirname(__file__), "..", "..", "reports-check")
REM = "TEST app phase63"


def say(k, ok, note=""):
    OUT[k] = {"ok": bool(ok), "note": str(note)[:700]}
    print(("PASS " if ok else "FAIL ") + k + (" — " + str(note)[:300] if note else ""), flush=True)
    json.dump(OUT, open(f"/tmp/p63/live-{sys.argv[1]}.json", "w"), indent=1, default=str)


class F:
    def __init__(self, s):
        self.s, self.p = s, s.page

    def v(self, tid):
        return self.p.locator(f'[data-testid="{tid}"]:visible').first

    async def pick(self, k, item, search=None):
        await self.v(f"create-field-{k}").click()
        if search:
            await self.v(f"create-field-{k}-picker-search").fill(search)
        try:
            await self.v(f"create-field-{k}-picker-item-{item}").click(timeout=20000)
        except Exception:
            await self.p.screenshot(path=f"/tmp/p63/pick-{k}.png")
            raise
        await self.p.wait_for_timeout(300)

    async def type(self, k, t):
        await self.v(f"create-field-{k}").fill(t)

    async def open(self, t):
        await self.s.nav("/home", 1500)
        await self.v("tab-plus").click()
        row = self.v(f"plus-entry-{t}")
        await row.scroll_into_view_if_needed(timeout=20000)
        await row.click(timeout=20000)
        t0 = time.time()
        await self.p.locator('[data-testid^="create-field-"]:visible').first.wait_for(timeout=20000)
        return round((time.time() - t0) * 1000)

    async def disabled(self):
        return await self.v("create-save").get_attribute("aria-disabled") == "true"

    async def jaanch(self):
        n = len(self.s.got)
        await self.v("create-jaanch").click()
        for _ in range(120):
            if any("/jaanch" in g[0] for g in self.s.got[n:]) or await self.v("create-errors").count() or await self.v("create-preview").count():
                break
            await asyncio.sleep(0.25)
        await self.p.wait_for_timeout(800)

    async def texts(self, prefix):
        return await self.p.evaluate("(p) => [...document.querySelectorAll(`[data-testid^='${p}']`)].filter(e => e.checkVisibility()).map(e => e.innerText.trim())", prefix)


async def read(pw):
    s = Session("owner")
    await s.start(pw)
    s.allow.append(r"/create/[^/]+/jaanch$")
    await s.enter()
    f = F(s)
    await f.v("tab-plus").click()
    await f.v("plus-entries").wait_for(timeout=20000)
    rows = await f.texts("plus-entry-")
    masters = await f.p.locator('[data-testid^="plus-master-"]:visible').count()
    want = [t["name"] for t in s.api("/create")[1]["types"]]
    say("JRN-900 rows from /create above masters", [r.split("\n")[0] for r in rows] == want and masters > 0, f"{len(rows)} rows {[r.split(chr(10))[0] for r in rows][:4]}…; masters {masters}")
    await f.p.screenshot(path=f"{SHOTS}/p63-plus.png")
    await f.v("tab-plus").click()
    await f.p.wait_for_timeout(900)
    ms = [await f.open("daily-kharch") for _ in range(1)]
    labels = [x.strip() for x in (await f.v("create-card").inner_text()).split("\n") if x.strip()]
    form = s.api("/create/daily-kharch")[1]
    say("JRN-902 boxes in website order, Save off", all(fl["label"] in " ".join(labels) for fl in form["fields"]) and await f.disabled(), f"open {ms} ms; {labels[:8]}")
    w = IDS.get("wallet") or s.api("/create/daily-kharch/options/wallets")[1]["options"][0]["id"]
    cat = s.api("/create/daily-kharch/options/categories")[1]["options"][0]["id"]
    await f.pick("wallet_id", w)
    await f.type("paid_to", "TEST")
    await f.pick("site_id", IDS["st_sites"][2][1], "S1 Site")
    await f.pick("kharch_category_id", cat)
    await f.type("amount", "1")
    await f.jaanch()
    errs = await f.texts("create-errors-")
    say("JRN-903 website error shown, Save off", errs == ["Remarks (kya aur kyun) bhariye"] and await f.disabled(), errs)
    await f.type("remarks", REM)
    await f.jaanch()
    prev = await f.texts("create-preview-")
    say("JRN-904a preview = website figures", any("Rakam" in p and "₹1.00" in p for p in prev) and not await f.disabled(), prev)
    await f.p.screenshot(path=f"{SHOTS}/p63-dk-preview.png")
    await f.type("amount", "2")
    await f.p.wait_for_timeout(400)
    say("JRN-905 change after Jaanch → Save off", await f.disabled() and not await f.v("create-preview").count())
    await f.v("back-button").click()
    await f.p.wait_for_timeout(800)
    leave = await f.v("create-leave").count()
    await f.v("create-leave-stay").click()
    kept = await f.v("create-field-remarks").input_value()
    await f.v("back-button").click()
    await f.v("create-leave-go").click(timeout=8000)
    await f.p.wait_for_timeout(1200)
    say("JRN-913 Form chhod dein?", leave == 1 and kept == REM and "/create/" not in f.p.url, f"asked {leave}, kept {kept!r}, now {f.p.url[-20:]}")
    await f.open("payment")
    await f.pick("payment_type", "supplier")
    pt = (await f.v("create-field-party_type").inner_text()).strip()
    await f.v("create-field-payment_kind-payment_tds").click()
    shown = {k: await f.v(f"create-field-{k}").count() for k in ("amount", "party_part", "tds_amount", "tds_challan_no", "source_loan_id")}
    await f.pick("payment_type", "loan_repayment")
    lender = {k: await f.v(f"create-field-{k}").count() for k in ("source_loan_id", "loan_allocation_principal", "payment_purpose")}
    say("JRN-907 payment type → party type; when", pt == "Supplier" and shown == {"amount": 0, "party_part": 1, "tds_amount": 1, "tds_challan_no": 1, "source_loan_id": 0} and lender == {"source_loan_id": 1, "loan_allocation_principal": 1, "payment_purpose": 0}, f"{pt!r} {shown} lender {lender}")
    await f.p.screenshot(path=f"{SHOTS}/p63-payment.png")
    await s.stop()
    for role in ("checker", "super"):
        await asyncio.sleep(8)
        s2 = Session(role)
        await s2.start(pw)
        await s2.enter()
        f2 = F(s2)
        types = [t["key"] for t in s2.api("/create")[1]["types"]]
        await f2.v("tab-plus").click()
        await f2.p.wait_for_timeout(3500)
        got = [t.replace("plus-entry-", "") for t in await f2.p.evaluate("() => [...document.querySelectorAll('[data-testid^=plus-entry-]')].filter(e=>e.checkVisibility()).map(e=>e.dataset.testid)")]
        m = await f2.p.locator('[data-testid^="plus-master-"]:visible').count()
        say(f"JRN-901/912 {role}: only website types", got == types, f"website {types}; app {got}; masters rows {m}")
        await s2.stop()


async def writer(pw, who):
    s = Session(who)
    await s.start(pw)
    s.allow += [r"/create/[^/]+/jaanch$", r"/create/[^/]+$"]
    await s.enter()
    posts = []
    s.page.on("request", lambda r: posts.append((r.url.split("/v1")[-1], r.headers.get("idempotency-key"), r.post_data)) if r.method == "POST" and "/create/" in r.url and not r.url.endswith("/jaanch") else None)
    return s, F(s), posts


async def saved(f):
    await f.v("create-saved").wait_for(timeout=60000)
    return (await f.v("create-saved-number").inner_text()).strip()


async def dk_fill(f, s, amount):
    w = next(o["id"] for o in s.api("/create/daily-kharch/options/wallets")[1]["options"] if o["balance"] >= 10)
    await f.pick("wallet_id", w)
    await f.type("paid_to", "TEST app")
    await f.pick("site_id", IDS["st_sites"][2][1], "S1 Site")
    await f.pick("kharch_category_id", s.api("/create/daily-kharch/options/categories")[1]["options"][1]["id"])
    await f.type("amount", amount)
    await f.type("remarks", REM)
    await f.jaanch()


async def dk(pw):
    """Ran once on 2026-12-18 (EXP00001 + EXP00002/2026-27, ST7301): double tap, then a forced drop with the same key."""
    s, f, posts = await writer(pw, "owner")
    await f.open("daily-kharch")
    await dk_fill(f, s, "1")
    await f.v("create-save").dblclick()
    n1 = await saved(f)
    say("JRN-904/906a double tap → one save", len(posts) == 1 and n1, f"{n1}; POSTs {len(posts)}")
    first = {}

    async def drop(route):
        if not first:
            r = await route.fetch()
            first["body"] = await r.json()
            return await route.abort("failed")
        await route.fallback()

    await f.p.route("**/api/owner-app/v1/create/daily-kharch", drop)
    await f.v("create-saved-again").click()
    await dk_fill(f, s, "2")
    await f.v("create-save").click()
    n2 = await saved(f)
    keys = [k for _, k, _ in posts[1:]]
    say("JRN-906b/911 drop → same key, same entry; new form new key", len(keys) == 2 and keys[0] == keys[1] != posts[0][1] and n2 == first["body"]["entry"]["number"] != n1, f"{n2}; keys {keys}")
    await s.stop()


async def pay(pw):
    """Ran once on 2026-12-18 (PAY00173/2026-27, WA2606)."""
    s, f, posts = await writer(pw, "WA2606")
    await f.open("payment")
    await f.pick("payment_type", "supplier")
    await f.pick("site_id", IDS["wa_sites"][1][1])
    await f.pick("party_id", IDS["wa_sup"][2][1], "WK Supplier")
    await f.v("create-field-payment_kind-payment").click()
    await f.type("amount", "1")
    await f.pick("bank_account_id", IDS["wa_banks"][0][1])
    await f.type("reference_no", "TESTAPP63")
    await f.type("remarks", REM)
    await f.jaanch()
    await f.v("create-save").click()
    n = await saved(f)
    sent = json.loads(posts[0][2])["values"] if posts else {}
    hidden = [k for k in ("tds_amount", "party_part", "source_loan_id", "loan_allocation_interest", "tax_period", "deposit_kind") if k in sent]
    say("JRN-908 payment saved once, hidden boxes not sent", n and len(posts) == 1 and not hidden, f"{n}; sent {sorted(sent)}")
    await s.stop()


async def bill(pw):
    """No save: ST7301 has direct New Bill switched off on the website; WA2606 has no bill items (WEBSITE-FINAL.md)."""
    s, f, posts = await writer(pw, "owner")
    site, party = IDS["st_sites"][2][1], IDS["st_sub"][0][1]
    items = s.api(f"/create/bill/options/items?party_id={party}&site_id={site}")[1]["options"][:1]
    await f.open("bill")
    await f.pick("bill_type", "subcontractor_bill")
    await f.pick("site_id", site, "S1 Site")
    await f.pick("party_id", party, "Petidar lr10287")
    await f.type("supplier_invoice_no", "TESTAPP63-B1")
    await f.v("create-field-line_items-add").click()
    await f.pick("line_items-0-item_id", items[0]["id"])
    await f.v("create-field-line_items-0-quantity").fill("1")
    await f.v("create-field-line_items-0-rate").fill("1")
    await f.type("remarks", REM)
    await f.jaanch()
    pt = (await f.v("create-field-party_type").inner_text()).strip()
    ret = await f.v("create-field-retention_amount").count()
    unit = await f.v("create-field-line_items-0-unit").input_value()
    errs = await f.texts("create-errors-")
    say("JRN-909 bill type → party type; lines; website's own refusal shown, Save off",
        "ubcontractor" in pt and ret == 1 and unit and errs and await f.disabled() and not posts, f"party type {pt!r}; unit {unit!r}; retention box {ret}; website says {errs}")
    await f.p.screenshot(path=f"{SHOTS}/p63-bill-refused.png")
    await f.pick("bill_type", "staff_claim")
    gone = await f.v("create-field-retention_amount").count()
    await f.v("create-field-line_items-add").click()
    two = await f.p.locator('[data-testid^="create-field-line_items-"][data-testid$="-remove"]:visible').count()
    await f.v("create-field-line_items-1-remove").click()
    one = await f.p.locator('[data-testid^="create-field-line_items-"][data-testid$="-remove"]:visible').count()
    pt2 = (await f.v("create-field-party_type").inner_text()).strip()
    say("JRN-909b staff claim → party Staff, Retention/TDS hidden; lines add/remove", gone == 0 and two == 2 and one == 1 and pt2 == "Staff", f"party type {pt2!r}; retention {gone}; lines {two}→{one}")
    await f.v("back-button").click()
    await f.v("create-leave-go").click(timeout=8000)
    await s.stop()

async def main():
    os.makedirs("/tmp/p63", exist_ok=True)
    async with async_playwright() as pw:
        await {"read": read, "dk": dk, "pay": pay, "bill": bill}[sys.argv[1]](pw)
    print(sum(v["ok"] for v in OUT.values()), "pass /", len(OUT))


asyncio.run(main())
