"""Guide 4.2 (plan 12 Dec E): the 10 small mock-up pictures of the "धर्म" app (Home, Report, Create, Checking, Settings; light + dark),
drawn as plain HTML from the pipeline's own answers in a test company and photographed by the local Chromium. No paid service, no painted image.

    python tools/owner_app_mockups.py BASE TOKEN_FILE      # TOKEN_FILE: one line, a test company's owner token (kept outside the repo)

Writes docs/owner-app/look/NN-screen-light.jpg / -dark.jpg. Colours, glass and type: docs/owner-app/look/design-4.2.json (and 10-LOOK-4.2.md)."""
import asyncio
import html
import re
import sys
from pathlib import Path

import httpx

OUT = Path(__file__).resolve().parents[2] / "docs" / "owner-app" / "look"
DOOR = "/api/owner-app/v1"
SCRUB = re.compile(r"(?<!\d)[6-9]\d{9}(?!\d)")
TONES = {  # pipeline tile tone -> (light, dark): one matched shade per theme
    "green": ("#0d8050", "#2fd88e"), "rose": ("#cb2a2a", "#ff6161"), "gold": ("#b45309", "#fbbf24"), "amber": ("#b45309", "#fbbf24"),
    "blue": ("#1d68bd", "#4da2ff"), "teal": ("#0f766e", "#2dd4bf"), "navy": ("#1e3a8a", "#93b4ff"), "purple": ("#6d28d9", "#c4a5ff"), "slate": ("#475569", "#94a3b8")}

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans:wght@400;500;600;700;800&family=Noto+Sans+Devanagari:wght@500;700&display=swap');
*{box-sizing:border-box;margin:0;padding:0}
body{width:390px;height:844px;overflow:hidden;font-family:'Noto Sans','Noto Sans Devanagari',sans-serif;font-size:13px;color:var(--t1);background:var(--canvas)}
.light{--canvas:radial-gradient(at 0% 0%,#e3eefb 0%,transparent 55%),radial-gradient(at 100% 10%,#efe6fb 0%,transparent 50%),radial-gradient(at 40% 100%,#e2f5ec 0%,#f5f8fb 100%);
 --t1:#0f172a;--t2:#475569;--t3:#64748b;--card:rgba(255,255,255,.62);--card2:rgba(255,255,255,.80);--bar:rgba(255,255,255,.80);--edge:rgba(255,255,255,.9);
 --line:rgba(15,23,42,.08);--btn:#0f172a;--btnt:#fff;--chip:rgba(255,255,255,.75);--head:#0c1322;--headt:#f8fafc;--heads:#94a3b8;--onact:#fff}
.dark{--canvas:radial-gradient(at 10% 10%,#0f1b30 0%,transparent 60%),radial-gradient(at 90% 90%,#0a1424 0%,transparent 60%),#060b13;
 --t1:#e8eef7;--t2:#a5b4c8;--t3:#7d8ba1;--card:rgba(16,27,45,.62);--card2:rgba(22,36,60,.78);--bar:rgba(10,18,30,.82);--edge:rgba(255,255,255,.12);
 --line:rgba(255,255,255,.08);--btn:#e8eef7;--btnt:#0a1220;--chip:rgba(255,255,255,.12);--head:rgba(255,255,255,.10);--headt:#f8fafc;--heads:#a5b4c8;--onact:#06121f}
.dark body::after,.dark .grain{content:'';position:fixed;inset:0;pointer-events:none;opacity:.07;
 background-image:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='120' height='120'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2'/></filter><rect width='120' height='120' filter='url(%23n)'/></svg>")}
.num{font-variant-numeric:tabular-nums;font-feature-settings:'tnum' 1}
.status{height:30px;display:flex;justify-content:space-between;align-items:center;padding:0 22px;font-size:11px;font-weight:600;color:var(--t2)}
.top{position:relative;height:52px;display:flex;align-items:center;gap:10px;padding:0 16px;background:var(--bar);backdrop-filter:blur(18px) saturate(150%);border-bottom:1px solid var(--line)}
.top h1{font-size:18px;font-weight:700;letter-spacing:-.015em}.top .sub{font-size:11px;color:var(--t3)}
.wrap{padding:14px 16px 90px;display:flex;flex-direction:column;gap:12px}
.card{background:var(--card);border:1px solid var(--edge);border-radius:14px;padding:12px;box-shadow:inset 0 1px 0 var(--edge),0 2px 10px rgba(15,23,42,.05)}
.card2{background:var(--card2)}
.head{background:var(--head);color:var(--headt);border-radius:16px;padding:14px;border:1px solid var(--edge)}
.head .s{color:var(--heads);font-size:11px}
.lbl{font-size:10px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--t3)}
.row{display:flex;justify-content:space-between;align-items:center;gap:8px}
.chips{display:flex;flex-wrap:wrap;gap:6px}
.chip{background:var(--chip);border:1px solid var(--edge);border-radius:999px;padding:5px 10px;font-size:11px;font-weight:600;color:var(--t1)}
.chip.on::before{content:'✓ ';color:var(--info)}
.btn{border-radius:999px;padding:9px 14px;font-weight:700;font-size:12px;background:var(--btn);color:var(--btnt);display:inline-flex;gap:6px;align-items:center}
.ghost{background:var(--chip);color:var(--t1);border:1px solid var(--edge)}
.tiles{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.tile{border-radius:12px;padding:10px;background:var(--card);border:1px solid var(--edge);border-left:3px solid var(--tone)}
.tile .v{font-size:15px;font-weight:700;color:var(--tone);margin-top:2px}.tile .l{font-size:11px;color:var(--t2)}
table{width:100%;border-collapse:collapse;font-size:11px}td,th{padding:6px 4px;border-bottom:1px solid var(--line);text-align:left}th{color:var(--t3);font-weight:600}
td.r,th.r{text-align:right}
.bottom{position:absolute;left:0;right:0;bottom:0;height:62px;background:var(--bar);backdrop-filter:blur(18px) saturate(150%);border-top:1px solid var(--line);
 display:flex;justify-content:space-around;align-items:center;font-size:10px;font-weight:600;color:var(--t3)}
.bottom .on{color:var(--t1)}.dot{display:block;width:22px;height:4px;border-radius:4px;margin:0 auto 5px;background:currentColor;opacity:.5}
.bottom .on .dot{opacity:1;background:var(--info)}
.folder{border-radius:18px;padding:12px 12px 10px;background:var(--card);border:1px solid var(--edge);position:relative;overflow:hidden}
.folder .peek{margin-top:8px;display:flex;flex-direction:column;gap:5px}
.folder .peek div{background:var(--card2);border:1px solid var(--edge);border-radius:9px;padding:6px 8px;font-size:11px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.steps{display:flex;gap:4px;align-items:center;font-size:11px;font-weight:700;color:var(--t3)}
.steps b{padding:4px 9px;border-radius:999px;background:var(--chip);border:1px solid var(--edge)}.steps b.done{color:var(--good)}.steps b.now{color:#fff;background:var(--info);border-color:var(--info)}
.box{border:1px solid var(--line);background:var(--card2);border-radius:10px;padding:7px 10px}.box .lbl{font-size:9px}
.sheet{position:absolute;left:0;right:0;bottom:62px;background:var(--bar);backdrop-filter:blur(18px) saturate(150%);border-top-left-radius:22px;border-top-right-radius:22px;
 border:1px solid var(--edge);padding:12px 16px 14px;box-shadow:0 -8px 28px rgba(0,0,0,.18)}
.grab{width:38px;height:4px;border-radius:4px;background:var(--t3);opacity:.5;margin:0 auto 10px}
.ring{width:54px;height:54px;border-radius:50%;display:grid;place-items:center;font-weight:800;font-size:14px;
 background:conic-gradient(var(--warn) var(--p),var(--line) 0);position:relative}.ring::after{content:'';position:absolute;inset:5px;border-radius:50%;background:var(--card2)}
.ring span{position:relative;z-index:1}
.switch{width:44px;height:26px;border-radius:999px;background:var(--info);position:relative}.switch::after{content:'';position:absolute;top:3px;width:20px;height:20px;border-radius:50%;background:#fff}
.light .switch{background:var(--line)}.light .switch::after{left:3px}.dark .switch::after{right:3px}
.ok{color:var(--good);font-weight:700}
"""


def theme_vars(theme):
    i = 0 if theme == "light" else 1
    pick = {"good": "green", "bad": "rose", "warn": "gold", "info": "blue", "money": "teal"}
    return ";".join(f"--{k}:{TONES[v][i]}" for k, v in pick.items())


def rupees(x):
    if x is None:
        return "—"
    neg, x = x < 0, abs(float(x))
    whole, paise = f"{x:.2f}".split(".")
    head, tail = whole[:-3], whole[-3:]
    head = ",".join([head[max(0, i - 2):i] for i in range(len(head), 0, -2)][::-1]) if head else ""
    return f"{'−' if neg else ''}₹{head + ',' if head else ''}{tail}.{paise}"


def e(text):
    return html.escape(SCRUB.sub("0000000000", str(text if text is not None else "")))


def tone(t, theme):
    return TONES.get(t or "slate", TONES["slate"])[0 if theme == "light" else 1]


def frame(theme, title, sub, body, tab, extra=""):
    tabs = "".join(f"<div class='{'on' if n == tab else ''}'><span class='dot'></span>{n}</div>" for n in ("Home", "Reports", "Create", "Checking", "Settings"))
    return (f"<html class='{theme}'><head><meta charset='utf-8'><style>{CSS}</style></head><body style='{theme_vars(theme)}'><div class='grain'></div>"
            f"<div class='status'><span class='num'>9:41</span><span>4G · 82%</span></div>"
            f"<div class='top'><div><h1>{e(title)}</h1><div class='sub'>{e(sub)}</div></div></div>"
            f"<div class='wrap'>{body}</div>{extra}<div class='bottom'>{tabs}</div></body></html>")


def home(d, theme):
    def peek(g):
        return "".join(f"<div>{r['n']}. {e(r['name'])}</div>" for r in g["reports"][:2])
    folders = "".join(f"<div class='folder'><div class='row'><b>{e(g['name'])}</b><span class='lbl'>{len(g['reports'])}</span></div>"
                      f"<div class='peek'>{peek(g)}</div></div>" for g in d["home"])
    waiting = sum(t["count"] for t in d["checking"]["types"])
    kinds = ", ".join(f"{t['name']} {t['count']}" for t in d["checking"]["types"][:3])
    body = (f"<div class='head'><div class='row'><div><div class='s'>Checking me baaki</div><div class='num' style='font-size:24px;font-weight:800'>{waiting}</div>"
            f"<div class='s'>{e(kinds)}</div></div>"
            f"<span class='btn' style='background:var(--good);color:var(--onact)'>+ Create</span></div></div>"
            f"<div style='display:grid;grid-template-columns:1fr 1fr;gap:10px'>{folders}</div>"
            f"<div class='card row'><span>Aur reports</span><span class='lbl'>{d['more']} report</span></div>")
    return frame(theme, "धर्म", f"{d['company']} · {d['person']}", body, "Home")


def report(d, theme):
    r = d["report"]
    tiles = "".join(f"<div class='tile' style='--tone:{tone(t.get('tone'), theme)}'><div class='l'>{e(t['label'])}</div>"
                    f"<div class='v num'>{rupees(t['value']) if t.get('kind', '').startswith('money') else e(t['value'])}</div></div>" for t in r["tiles"][:4])
    rows = "".join(f"<tr><td>{e(x[0])}</td><td>{e(x[1])}</td><td class='r num'>{rupees(x[2])}</td></tr>" for x in r["rows"][:6])
    body = ("<div class='chips'>" + "".join(f"<span class='chip on'>{e(c)}</span>" for c in r["chips"]) + "<span class='chip'>+ Filter</span></div>"
            f"<div class='tiles'>{tiles}</div>"
            f"<div class='card'><div class='row' style='margin-bottom:6px'><b>{e(r['table'])}</b><span class='lbl'>{r['total']} entries</span></div>"
            f"<table><tr><th>No</th><th>Party</th><th class='r'>Amount</th></tr>{rows}</table></div>"
            f"<div class='row'><span class='btn ghost'>Share</span><span class='btn ghost'>Excel</span><span class='btn ghost'>PDF</span>"
            f"<span class='chip' style='color:var(--good)'>Report check: {e(r['check'])}</span></div>")
    return frame(theme, r["title"], r["period"], body, "Reports")


def create(d, theme):
    c = d["create"]
    boxes = "".join(f"<div class='box'><div class='lbl'>{e(k)}</div><div>{e(v)}</div></div>" for k, v in c["boxes"])
    lines = "".join(f"<div class='row' style='padding:4px 0;border-bottom:1px solid var(--line)'><span style='color:var(--t2)'>{e(p['label'])}</span>"
                    f"<span class='num'><b>{rupees(p['value']) if isinstance(p['value'], (int, float)) else e(p['value'])}</b></span></div>" for p in c["preview"][:6])
    body = ("<div class='steps'><b class='done'>✓ Fill</b>›<b class='now'>Jaanch</b>›<b>Save</b>›<b>Photo</b></div>"
            f"<div style='display:grid;grid-template-columns:1fr 1fr;gap:8px'>{boxes}</div>"
            f"<div class='card card2'><div class='row' style='margin-bottom:4px'><b>Jaanch: website ke figure</b><span class='ok'>Theek</span></div>{lines}</div>"
            "<div class='row'><span class='btn ghost'>Draft rakho</span><span class='btn' style='background:var(--good);color:var(--onact)'>Save</span></div>"
            f"<div class='card row' style='border-left:3px solid var(--warn)'><div><b>Draft · {e(c['draft'])}</b><div style='color:var(--t3);font-size:11px'>2 din pehle · 7 din me apne-aap hatega</div></div>"
            "<span class='chip'>Kholo</span></div>")
    return frame(theme, c["name"], "Create · 13 entry types", body, "Create")


def checking(d, theme):
    k = d["checking"]
    cards = "".join(f"<div class='card' style='padding:9px 12px'><div class='row'><b>{e(x['type'])} · {e(x['number'])}</b><span class='num'><b>{rupees(x['amount'])}</b></span></div>"
                    f"<div style='color:var(--t3);font-size:11px'>{e(x['date'])} · {e(x['site'])} · {e(x['party'] or '')}</div></div>" for x in k["entries"][:3])
    facts = "".join(f"<div class='row' style='font-size:11px;padding:3px 0'><span style='color:var(--t2)'>{e(f[0])}</span><b class='num'>{e(f[1])}</b></div>" for f in k["facts"][:5])
    sheet = (f"<div class='sheet'><div class='grab'></div><div class='row'><div><b>{e(k['open'])}</b><div style='color:var(--t3);font-size:11px'>30 second dekh kar faisla</div></div>"
             f"<div class='ring num' style='--p:60%'><span>18</span></div></div>{facts}"
             "<div class='row' style='margin-top:8px'><span class='btn' style='background:var(--good);color:var(--onact)'>Check</span>"
             "<span class='btn' style='background:var(--warn);color:var(--onact)'>Flag</span><span class='btn' style='background:var(--bad);color:var(--onact)'>Reject</span></div></div>")
    chips = "".join(f"<span class='chip'>{e(t['name'])} <b class='num'>{t['count']}</b></span>" for t in k["types"][:4])
    return frame(theme, "Checking", f"{sum(t['count'] for t in k['types'])} baaki", f"<div class='chips'>{chips}</div>{cards}", "Checking", sheet)


def settings(d, theme):
    body = (f"<div class='card row'><div><b>{e(d['person'])}</b><div style='color:var(--t3);font-size:11px'>{e(d['company'])} · Owner</div></div><span class='chip'>PIN se khula</span></div>"
            f"<div class='card'><div class='lbl'>Is phone par</div><div class='row' style='margin-top:8px'><span>Dark</span><span class='switch'></span>"
            "<span class='btn' style='background:var(--bad);color:var(--onact)'>Unlink</span></div>"
            "<div style='color:var(--t3);font-size:11px;margin-top:6px'>Pehli baar phone ka theme; switch dabane ke baad aapka.</div></div>"
            "<div class='card row'><span>Drafts</span><b class='num'>3 / 20</b></div>"
            f"<div class='card'><div class='row'><span>Guide</span><b class='num'>{e(d['guide'])}</b></div><div class='row' style='margin-top:6px'><span>Pipeline</span><b>{e(d['pipeline'])}</b></div></div>"
            "<div class='card' style='border-left:3px solid var(--bad)'><b>Emergency Lock</b><div style='color:var(--t3);font-size:11px'>Lock lagte hi app band; drafts phone se hat jaate hain.</div></div>")
    return frame(theme, "Settings", "Light / Dark · Unlink", body, "Settings")


async def gather(base, token):
    async with httpx.AsyncClient(base_url=base, headers={"Authorization": f"Bearer {token}"}, timeout=240) as web:
        get = lambda p, **q: web.get(DOOR + p, params=q)
        version, catalog, waiting = (await get("/version")).json(), (await get("/catalog")).json(), (await get("/checking", limit=20)).json()
        reg = (await get("/reports/register.bills")).json()
        check = (await get("/check/register.bills")).json()
        first = waiting["entries"][0]
        entry = (await get(f"/checking/{first['module']}/{first['id']}")).json()
        parties = (await get("/create/trip/options/parties")).json()["options"]
        pick = None
        for p in parties:
            services = (await get("/create/trip/options/services", party_id=p["id"])).json()["options"]
            if services:
                pick = (p, services[0])
                break
        sites = (await get("/lists/sites")).json()["items"]
        site = next(s for s in sites if not s["inactive"])
        values = {"entry_date": version["server_day"], "site_id": site["id"], "party_id": pick[0]["id"], "vehicle_no": "RJ14 GA 1234",
                  "lines": [{"item_id": pick[1]["id"], "quantity": 2}], "cuts": [{"label": "Diesel humne diya", "amount": 500}], "remarks": "Mock-up Jaanch"}
        jaanch = (await web.post(DOOR + "/create/trip/jaanch", json={"values": values})).json()
    tiles = next(b for b in reg["blocks"] if b.get("type") == "tiles")["items"]
    table = next(b for b in reg["blocks"] if b.get("page"))
    keys = [c["key"] for c in table["columns"]]
    col = lambda *names: next((k for k in names if k in keys), keys[0])
    no, party, amount = col("ref", "no"), col("party", "name"), col("amount", "total")
    return {"company": "Step One Test Co", "person": version["person"]["name"], "guide": "4.2.0", "pipeline": version["pipeline"],
            "home": catalog["home"], "more": len(catalog["more"]),
            "report": {"title": reg["title"], "period": reg["applied"]["period"]["text"], "chips": [f"{f['label']}: {f['text']}" for f in reg["applied"]["filters"][:3]],
                       "tiles": tiles, "table": table.get("title") or "Bills", "total": table["page"]["total"],
                       "rows": [(r.get(no), r.get(party), r.get(amount)) for r in table["rows"]], "check": "OK" if check.get("ok") else "dekhiye"},
            "checking": {"types": [t for t in waiting["types"] if t["count"]], "entries": waiting["entries"],
                         "open": f"{first['type']} · {first['number']}", "facts": [(f["label"], f["value"]) for f in entry.get("facts") or [] if f.get("value") not in (None, "")]},
            "create": {"name": "Trip", "boxes": [("Tareekh", values["entry_date"]), ("Site", site["name"]), ("Transporter", pick[0]["name"]), ("Gaadi no", values["vehicle_no"]),
                                                 ("Service", pick[1]["name"]), ("Matra", "2")], "preview": jaanch.get("preview") or [], "draft": "Kiraya · JCB 3DX"}}


async def shoot(pages):
    from playwright.async_api import async_playwright
    async with async_playwright() as play:
        browser = await play.chromium.launch(executable_path="/usr/bin/chromium")
        page = await browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=1)
        for name, markup in pages:
            await page.set_content(markup, wait_until="networkidle")
            await page.screenshot(path=str(OUT / name), type="jpeg", quality=84)
        await browser.close()


def main():
    base, token = sys.argv[1], Path(sys.argv[2]).read_text().strip()
    data = asyncio.run(gather(base, token))
    OUT.mkdir(parents=True, exist_ok=True)
    screens = [("01-home", home), ("02-report", report), ("03-create", create), ("04-checking", checking), ("05-settings", settings)]
    asyncio.run(shoot([(f"{n}-{t}.jpg", draw(data, t)) for n, draw in screens for t in ("light", "dark")]))
    print("pictures:", sorted(p.name for p in OUT.glob("*.jpg")))


if __name__ == "__main__":
    main()
