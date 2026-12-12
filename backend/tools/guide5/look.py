"""Guide 5.0.1: one "App look" picture for every guide page — how that page should look in the धर्म app (owner-approved design 4.2: light,
frosted glass, tone colours, Noto Sans), drawn as plain HTML from the page's own pipeline answer in the test company (data/reports.json,
data/masters.json) and photographed by the local Chromium. A design target, not a screenshot of a built app.
Run after collect: python -m guide5.look   (writes docs/owner-app/guide-5/looks/<slug>.jpg)"""
import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import owner_app_mockups as mock  # noqa: E402

from .shots import CHROME  # noqa: E402

ROOT = Path("/app/docs/owner-app/guide-5")
LOOKS = ROOT / "looks"
THEME = "light"
MONEY = ("money", "money2")


def value(v, kind):
    if kind in MONEY and isinstance(v, (int, float)):
        return mock.rupees(v)
    if kind == "count" and isinstance(v, (int, float)):
        return f"{int(v):,}"
    if isinstance(v, float):
        return f"{v:,.3f}".rstrip("0").rstrip(".")
    return "—" if v in (None, "") else str(v)


def tiles_html(tiles):
    return "".join(f"<div class='tile' style='--tone:{mock.tone(t.get('tone') or ('teal' if t.get('kind') in MONEY else 'slate'), THEME)}'>"
                   f"<div class='l'>{mock.e(t['label'])}</div><div class='v num'>{mock.e(value(t['value'], t.get('kind')))}</div>"
                   + (f"<div class='l' style='font-size:10px'>{mock.e(t['sub'])}</div>" if t.get("sub") else "") + "</div>" for t in tiles)


def row_cards(table):
    """A table on the phone: one card per line — first text column bold, the next one under it, the first rupee column on the right."""
    cols = table["columns"]
    filled = lambda c: any(r.get(c["key"]) not in (None, "", "—") and not isinstance(r.get(c["key"]), (int, float)) for r in table["rows"])  # noqa: E731
    text = [c for c in cols if c["kind"] not in MONEY + ("count",) and filled(c)] or [c for c in cols if c["kind"] not in MONEY + ("count",)]
    money = next((c for c in cols if c["kind"] in MONEY), None) or next((c for c in cols if c["kind"] == "count"), None)
    lead, sub = (text[0] if text else cols[0]), (text[1] if len(text) > 1 else None)
    out = []
    for r in table["rows"][:4]:
        right = f"<b class='num'>{mock.e(value(r.get(money['key']), money['kind']))}</b>" if money else ""
        under = f"<div style='color:var(--t3);font-size:11px'>{mock.e(sub['label'])}: {mock.e(value(r.get(sub['key']), sub['kind']))}</div>" if sub else ""
        out.append(f"<div class='box'><div class='row'><b style='font-size:12px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:220px'>"
                   f"{mock.e(value(r.get(lead['key']), lead['kind']))}</b>{right}</div>{under}</div>")
    total = table.get("total") or {}
    foot = (f"<div class='row' style='margin-top:6px;font-size:11px'><span class='lbl'>Total</span><b class='num'>{mock.e(value(total.get(money['key']), money['kind']))}</b></div>"
            if money and isinstance(total.get(money["key"]), (int, float)) else "")
    return (f"<div class='card'><div class='row' style='margin-bottom:6px'><b>{mock.e(table['title'])}</b><span class='lbl'>{table.get('count', len(table['rows']))} lines</span></div>"
            f"<div style='display:flex;flex-direction:column;gap:6px'>{''.join(out) or '<span style=color:var(--t3)>Is filter me kuch nahi.</span>'}</div>{foot}</div>")


def report_look(p):
    ans = p["live"].get("answer") or {}
    spec = p.get("spec") or {}
    if "types" in ans:   # Checking: the waiting list by type
        chips = "".join(f"<span class='chip'>{mock.e(t.get('name'))} <b class='num'>{t.get('count')}</b></span>" for t in (ans.get("types") or [])[:6])
        body = (f"<div class='head'><div class='s'>Checking me baaki</div><div class='num' style='font-size:24px;font-weight:800'>{ans.get('count') or 0}</div></div>"
                f"<div class='chips'>{chips}</div><div class='card'>Entry kholo → 30 second → Check / Flag / Reject</div>")
        return mock.frame(THEME, "Checking", "Waiting list", body, "Checking")
    applied = ans.get("applied") or {}
    period = (applied.get("period") or {}).get("text") or ""
    chips = [f"{w['label']}: {w['text']}" for w in applied.get("filters") or [] if w.get("text")][:3]
    picker = ""
    if p.get("members"):
        first = (p.get("member_rows") or [{}])[0]
        picker = (f"<div class='card row'><div><div class='lbl'>Report chuno · {len(p['members'])}</div><b>{mock.e(first.get('name') or '')}</b></div>"
                  "<span class='chip'>Badlo ▾</span></div>")
    heads = "".join(f"<div class='head'><div class='s'>{mock.e(h['label'])}</div><div class='num' style='font-size:22px;font-weight:800'>"
                    f"{mock.e(value(h['value'], h.get('kind')))}</div>{'<div class=s>' + mock.e(h['sub']) + '</div>' if h.get('sub') else ''}</div>"
                    for h in (ans.get("headlines") or [])[:1])
    tiles = (ans.get("tiles") or [])[:4 if heads else 6]
    table = next((t for t in ans.get("tables") or [] if t["rows"]), None) or next(iter(ans.get("tables") or []), None)
    levels = spec.get("levels") or []
    actions = ("<div class='row'>" + ("<span class='btn ghost'>Excel</span><span class='btn ghost'>PDF</span>" if spec.get("files") else "<span class='btn ghost'>Share</span>")
               + f"<span class='chip' style='color:var(--good)'>Report check</span></div>")
    body = (picker + "<div class='chips'>" + "".join(f"<span class='chip on'>{mock.e(c)}</span>" for c in chips) + "<span class='chip'>+ Filter</span></div>"
            + heads + (f"<div class='tiles'>{tiles_html(tiles)}</div>" if tiles else "") + (row_cards(table) if table else "")
            + (f"<div class='lbl'>Tap = agla level: {mock.e(' → '.join(levels[:3]))}</div>" if len(levels) > 1 else "") + actions)
    return mock.frame(THEME, p["name"], period or (ans.get("tagline") or ""), body, "Home" if p.get("home") else "Reports")


def hint(f):
    """What the box asks for, in the app's words."""
    if f.get("choices"):
        return ", ".join(map(str, f["choices"][:3])) + (" …" if len(f["choices"]) > 3 else "")
    if f["key"].endswith("_id") or f["key"].endswith("_ids"):
        return "list se chuno"
    return {"string": "likho", "number": "number", "integer": "number", "boolean": "haan / na", "date": "tareekh", "array": "ek ya zyada"}.get(f["type"], f["type"])


def master_look(m, sample):
    rows = (sample.get(m["key"]) or {}).get("rows") or []
    total = (sample.get(m["key"]) or {}).get("total")
    cards = "".join(f"<div class='box'><div class='row'><b>{mock.e(r.get('name') or r.get('code') or r.get('symbol') or '—')}</b>"
                    f"<span class='chip'>Badlo</span></div><div style='color:var(--t3);font-size:11px'>"
                    f"{mock.e(' · '.join(str(v) for k, v in r.items() if k not in ('id', 'stamp', 'name') and v not in (None, ''))[:60])}</div></div>" for r in rows[:3])
    fields = "".join(f"<div class='box'><div class='lbl'>{mock.e(f['key'].replace('_', ' '))}{' *' if f['required'] else ''}</div>"
                     f"<div style='color:var(--t3)'>{mock.e(hint(f))}</div></div>"
                     for f in m["fields"][:6])
    search = "<div class='box' style='color:var(--t3)'>Khojo: naam / code</div>" if m.get("search") else ""
    body = (f"<div class='row'><span class='lbl'>{total if total is not None else '—'} rows</span><span class='btn' style='background:var(--good);color:var(--onact)'>+ Naya jodo</span></div>"
            f"{search}<div style='display:flex;flex-direction:column;gap:6px'>{cards or '<div class=card>List khaali</div>'}</div>")
    sheet = (f"<div class='sheet'><div class='grab'></div><div class='row' style='margin-bottom:8px'><b>Naya {mock.e(m['name'])}</b><span class='lbl'>website ke fields</span></div>"
             f"<div style='display:grid;grid-template-columns:1fr 1fr;gap:6px'>{fields}</div><div class='row' style='margin-top:10px'><span class='btn ghost'>Band karo</span>"
             "<span class='btn' style='background:var(--good);color:var(--onact)'>Save</span></div>"
             "<div style='color:var(--t3);font-size:10px;margin-top:6px'>Save → Global History me 'App se'. Beech me kisi ne badla → 'Kisi ne badal diya — dobara kholiye'.</div></div>")
    return mock.frame(THEME, m["name"], "Masters · App Phase 1", body, "Home", sheet)


def jobs():
    reports = json.loads((ROOT / "data" / "reports.json").read_text())
    masters = json.loads((ROOT / "data" / "masters.json").read_text())
    out = [(p["slug"], report_look(p)) for p in reports]
    out += [(f"master-{m['key']}", master_look(m, masters["sample"])) for m in masters["owner"]["masters"]]
    return out


async def shoot(items):
    from playwright.async_api import async_playwright
    async with async_playwright() as play:
        browser = await play.chromium.launch(executable_path=CHROME)
        page = await browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=1)
        for slug, markup in items:
            await page.set_content(markup, wait_until="networkidle", timeout=60000)
            await page.screenshot(path=str(LOOKS / f"{slug}.jpg"), type="jpeg", quality=72)
        await browser.close()


def main():
    LOOKS.mkdir(parents=True, exist_ok=True)
    items = jobs()
    asyncio.run(shoot(items))
    print("looks", len(items), sum(f.stat().st_size for f in LOOKS.glob("*.jpg")))


if __name__ == "__main__":
    main()
