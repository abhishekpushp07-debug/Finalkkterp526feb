"""Phase 64 REQ-949 (test-side, never shipped): the proposed card anatomy drawn from the SAME website answer as the live
app's picture, then put side by side: left = live app today (audit picture), right = proposal.
Anatomy: one hero figure · one label · at most one secondary line · optional chip; a chevron only when the website gives
an `open` (a card without one is drawn flat, so it no longer looks tappable). Numbers are the website's, formatted as the
app formats them (src/format.ts); the mock adds, sums or computes nothing.
usage: python3 scripts/p64/mock.py <report-id> [<report-id> ...]   (read-only GET with the website sign-in)
"""
import asyncio
import glob
import html
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "offline-checks"))
import record as R  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.path.join(HERE, "..", "..", "reports-check", "audit64")
FONTS = os.path.join(HERE, "..", "..", "assets", "fonts")
EXE = (glob.glob("/pw-browsers/chromium_headless_shell-*/*/chrome-headless-shell") or [None])[0]
FIT = "document.querySelectorAll('.hero,.ra').forEach(h=>{let f=parseFloat(getComputedStyle(h).fontSize);while(h.scrollWidth>h.clientWidth&&f>12){f-=1;h.style.fontSize=f+'px'}})"
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
TONE = {"navy": "#2B4A6B", "teal": "#2E9C91", "blue": "#3D8FD1", "green": "#3E9B62", "purple": "#7D62C4", "rose": "#C4566E", "gold": "#B48A2C", "slate": "#5D7180"}


def indian(v, d=0):
    whole, _, part = f"{abs(v):.{d}f}".partition(".")
    last3, rest = whole[-3:], whole[:-3]
    grp = ",".join([rest[max(0, i - 2):i] for i in range(len(rest), 0, -2)][::-1]) if rest else ""
    return ("-" if v < 0 else "") + (f"{grp},{last3}" if grp else last3) + (f".{part}" if part else "")


def show(v, kind):
    """src/format.ts `show`, line for line."""
    if v is None:
        return "—"
    if kind == "date" and isinstance(v, str) and len(v) >= 10:
        return f"{v[8:10]} {MONTHS[int(v[5:7]) - 1]} {v[:4]}"
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        if kind == "money2":
            return ("-" if v < 0 else "") + "₹" + indian(abs(v), 2)
        if kind == "money":
            return ("-" if v < 0 else "") + "₹" + indian(round(abs(v)), 0)
        if kind == "count":
            return indian(v)
        if kind in ("qty", "number"):
            w, _, p = indian(v, 3).partition(".")
            return w + ("." + p.rstrip("0") if p.rstrip("0") else "")
        if kind == "pct":
            return f"{v:.1f} %"
    return str(v)


def b64(n):
    import base64
    return base64.b64encode(open(f"{FONTS}/NotoSans-{n}.ttf", "rb").read()).decode()


def e(x):
    return html.escape(str(x))


def card(label, value, kind, sub=None, tone=None, opens=False, wide=False):
    chev = '<span class="chev">›</span>' if opens else ""
    return (f'<div class="card{" wide" if wide else ""}{"" if opens else " flat"}" style="--tone:{TONE.get(tone or "", "#3BB8AC")}">'
            f'<div class="lab">{e(label)}{chev}</div><div class="hero">{e(show(value, kind))}</div>'
            + (f'<div class="sub">{e(sub)}</div>' if sub else "") + "</div>")


def tiles(b):
    items = b.get("items") or []
    out = [f'<div class="sec">{e(b["title"])}</div>'] if b.get("title") else []
    cards = [card(t.get("label"), t.get("value"), t.get("kind"), t.get("sub"), t.get("tone"), bool((t.get("open") and not t.get("lock")) or b.get("open")),
                  wide=(i == 0 and (t.get("role") == "sum" or len(items) % 2 == 1))) for i, t in enumerate(items)]
    return "".join(out) + '<div class="grid">' + "".join(cards) + "</div>"


def split(cols):
    under = {c.get("above") for c in cols if c.get("above")}
    cols = [c for c in cols if c["key"] not in under]
    main = next((c for c in cols if c["kind"] == "text"), cols[0] if cols else None)
    amount = next((c for c in cols if c["kind"] in ("money2", "money") and c is not main), None)
    return main, amount, [c for c in cols if c is not main and c is not amount]


def row(b, r):
    """Title + amount on one line; one labelled secondary line; a % column (if any) as the chip; the rest behind the tap."""
    main, amount, rest = split(b["columns"])
    o = r.get("_open") or {}
    filled = [c for c in rest if r.get(c["key"]) not in (None, "")]
    second = next((c for c in filled if c["kind"] != "pct"), None)
    pct = next((c for c in filled if c["kind"] == "pct"), None)
    chev = '<span class="chev">›</span>' if ("report" in o or "entry" in o) else ""
    chip = f'<span class="pchip">{e(c_label(pct))} {e(show(r.get(pct["key"]), "pct"))}</span>' if pct else ""
    parts = [c for c in filled if c["kind"] in ("date", "text")][:2] or ([second] if second else [])
    sub = " · ".join(e(show(r.get(c["key"]), c["kind"])) if c["kind"] in ("date", "text") else f'{e(c_label(c))} {e(show(r.get(c["key"]), c["kind"]))}' for c in parts[:2])
    return (f'<div class="row{"" if chev else " flat"}"><div class="rtop"><span class="rt">{e(show(r.get(main["key"]), main["kind"]) if main else "")}</span>'
            f'<span class="ra">{e(show(r.get(amount["key"]), amount["kind"])) if amount else ""}</span>{chev}</div>'
            + (f'<div class="rsub"><span class="sub">{sub}</span>{chip}</div>' if sub or chip else "") + "</div>")


def c_label(c):
    return c["label"][:1].upper() + c["label"][1:]


def table(b, n=8):
    head = f'<div class="sec">{e(b.get("title") or "")}<span class="cnt">{e(show((b.get("page") or {}).get("total"), "count")) if (b.get("page") or {}).get("total") is not None else ""}</span></div>'
    return head + "".join(row(b, r) for r in (b.get("rows") or [])[:n])


def blocks_html(blocks):
    out = []
    for b in blocks:
        t = b.get("type")
        if t == "tiles":
            out.append(tiles(b))
        elif t == "headline":
            out.append('<div class="grid">' + card(b.get("label"), b.get("value"), b.get("kind"), b.get("sub"), wide=True) + "</div>")
        elif t == "table":
            out.append(table(b))
        elif t == "heading":
            out.append(f'<div class="sec big">{e(b["text"])}</div>')
    return "".join(out)


def page(ans):
    rep, applied = ans.get("report") or {}, ans.get("applied") or {}
    blocks = list(ans.get("blocks") or [])
    if ans.get("entities"):
        en = ans["entities"][0]
        blocks += [{"type": "heading", "text": en.get("title")}] + (en.get("blocks") or [])
    period = (applied.get("period") or {}).get("text") or ""
    faces = "".join(f'@font-face{{font-family:N;font-weight:{w};src:url(data:font/ttf;base64,{b64(n)})}}' for w, n in ((400, "Regular"), (500, "Medium"), (600, "SemiBold"), (700, "Bold")))
    chips = "".join(f'<span class=chip>{e(f["label"])}: {e(f["text"])}</span>' for f in applied.get("filters") or [])
    css = open(os.path.join(HERE, "mock.css")).read()
    return (f"<html><head><meta charset=utf-8><style>{faces}{css}</style></head><body><div class=head><span class=back>‹</span>"
            f"<div><div class=title>{e(ans.get('title') or rep.get('name'))}</div><div class=period>{e(period)}</div></div></div><div class=frow><span class=filters>Filters</span></div>"
            f"<div class=chips>{chips}</div><div class=body>{blocks_html(blocks)}</div><div class=tag>Proposal · same website numbers</div><script>{FIT}</script></body></html>")


def answer(rid):
    if os.environ.get("KEEP") and os.path.exists(f"{SHOTS}/mocks/{rid}.answer.json"):
        return json.load(open(f"{SHOTS}/mocks/{rid}.answer.json"))
    if os.environ.get("SNAP"):
        snap = os.path.join(HERE, "..", "..", ".snapshot", "ST7301", "owner")
        hit = json.load(open(f"{snap}/manifest.json"))["answers"][f"/reports/{rid}"]
        return json.load(open(f"{snap}/{hit['file']}"))["body"]
    t = R.token("ST7301", "owner")
    out = subprocess.run(["curl", "-s", "-m", "90", "-A", R.UA, "-H", f"Authorization: Bearer {t}", R.SITE + f"/api/owner-app/v1/reports/{rid}"], capture_output=True)
    return json.loads(out.stdout)


async def one(pw, rid):
    ans = answer(rid)
    json.dump(ans, open(f"{SHOTS}/mocks/{rid}.answer.json", "w"), ensure_ascii=False)
    b = await pw.chromium.launch(executable_path=EXE)
    p = await (await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1)).new_page()
    await p.set_content(page(ans))
    await p.wait_for_timeout(600)
    await p.screenshot(path=f"{SHOTS}/mocks/{rid}.after.png")
    js = "\n".join(x for x in open(os.path.join(HERE, "..", "verify", "audit64.js")).read().splitlines() if not x.startswith("//")).strip().rstrip(";")
    await p.evaluate("() => document.querySelectorAll('.card,.row').forEach((e, i) => e.setAttribute('data-testid', 'm' + i))")
    n = await p.evaluate("() => document.querySelectorAll('.card,.row').length")
    seen = await p.evaluate(js, {"tids": [f"m{i}" for i in range(n)], "fold": 844 - 96})
    json.dump(seen, open(f"{SHOTS}/mocks/{rid}.after-seen.json", "w"))
    await b.close()
    from PIL import Image, ImageDraw, ImageFont
    mine = f"{SHOTS}/mocks/{rid}.before.jpg" if os.environ.get("SNAP") else f"{SHOTS}/light/main__{rid}.jpg"
    before, after = Image.open(mine).convert("RGB"), Image.open(f"{SHOTS}/mocks/{rid}.after.png").convert("RGB")
    W = Image.new("RGB", (390 * 2 + 36, 844 + 56), "#EEF4F7")
    d, f = ImageDraw.Draw(W), ImageFont.truetype(f"{FONTS}/NotoSans-SemiBold.ttf", 18)
    d.text((12, 16), "Before — the app today" + (" (recorded answer)" if os.environ.get("SNAP") else ""), fill="#0F2733", font=f)
    d.text((390 + 24, 16), "After — proposal (same numbers)", fill="#0F2733", font=f)
    W.paste(before, (12, 48))
    W.paste(after, (390 + 24, 48))
    W.save(f"{SHOTS}/mocks/{rid}.before-after.png")
    print("MOCK", rid, f"{SHOTS}/mocks/{rid}.before-after.png")


async def main():
    os.makedirs(f"{SHOTS}/mocks", exist_ok=True)
    async with async_playwright() as pw:
        for rid in sys.argv[1:]:
            await one(pw, rid)


asyncio.run(main())
