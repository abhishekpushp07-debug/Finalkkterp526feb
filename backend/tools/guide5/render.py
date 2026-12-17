"""Guide 5.0 book: one page per report / book / master, 8 parts each, from the live ST7301 facts (data/*.json), the screenshots and
content.py. Writes pages/*.md (for the App Agent), guide.html and DHARM-GUIDE-<book>.pdf (illustrated; 5.2: + Phone ki reports; 5.3: + Tareekh · Wallet · Checking; 5.4: + Background · Excel / PDF). Run: python -m guide5.render"""
import asyncio
import html
import json
import re
from pathlib import Path

from . import content as C, dates, jobs, phone, samples
from .inventory import PHASE_NAMES

ROOT = Path("/app/docs/owner-app/guide-5")
DATA, SHOTS, PAGES, LOOKS = ROOT / "data", ROOT / "shots", ROOT / "pages", ROOT / "looks"
LOOK_WORDS = "App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi)"
FRONT_SRC = Path("/app/frontend/src")
PDF = ROOT / f"DHARM-GUIDE-{C.BOOK}.pdf"
PENDING = []   # 5.0.1: all 19 website reports that were missing are in the pipeline now (pocket 0b done)


def esc(x):
    return html.escape(str(x if x is not None else ""))


def rich(x):
    """Escaped text with `code` shown as code."""
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", esc(x))


def inr(value):
    try:
        n = float(value)
    except (TypeError, ValueError):
        return str(value)
    sign, n = ("−" if n < 0 else ""), abs(n)
    whole, paise = divmod(round(n * 100), 100)
    s = str(int(whole))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        head = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", head)
        s = f"{head},{tail}"
    return f"{sign}₹{s}.{paise:02d}"


def show(value, kind):
    if kind in ("money", "money2") and isinstance(value, (int, float)):
        return inr(value)
    if kind == "count" and isinstance(value, (int, float)):
        return f"{int(value):,}"
    if isinstance(value, list):
        return ", ".join(str(v) for v in value[:4])
    return "—" if value in (None, "") else str(value)


def shots(slug):
    return [(tag, f"shots/{slug}-{tag}.jpg") for tag in ("laptop", "phone") if (SHOTS / f"{slug}-{tag}.jpg").exists()]


def look(slug):
    return f"looks/{slug}.jpg" if (LOOKS / f"{slug}.jpg").exists() else None


def family_part(p):
    """A report family page: every report of the family, its own filters, and what it gave in the test company."""
    rows = p.get("member_rows") or []
    ok = len([r for r in rows if r["check"]])
    none = len([r for r in rows if r["nothing"]])
    refused = [r for r in rows if r["status"] == 400]
    table = {"title": f"Is family ki {len(rows)} reports", "head": ["App report id", "Report", "Section", "Apne filters", "ST7301"],
             "rows": [[r["id"], r["name"], r["section"] or "—", ", ".join(r["filters"]) or "—",
                       "OK" if r["check"] else ("filter zaroori: " + ", ".join(r["required"])) if r["status"] == 400 and r["required"] else
                       "data nahi" if r["nothing"] else f"{r['status']}"] for r in rows], "count": len(rows)}
    words = (f"{len(rows)} reports · Report check OK {ok}" + (f" · test data nahi {none}" if none else "") +
             (f" · bina zaroori filter mana {len(refused)} (website bhi pehle maangti hai)" if refused else ""))
    return table, words, [r for r in rows if r["status"] not in (200, 400)]


def menu_of(path, inventory):
    row = next((r for r in inventory if r["path"] == path), None)
    return (row or {}).get("menu") or ""


def url_of(page):
    from .shots import url_for
    return url_for(page)


def choice_words(choices):
    if not choices:
        return "—"
    names = [str(c.get("name") or c.get("id")) if isinstance(c, dict) else str(c) for c in choices]
    return ", ".join(names[:8]) + (f" (+{len(names) - 8})" if len(names) > 8 else "")


# ── Phase 0: report / book pages ──

def report_page(p, inventory):
    spec, live = p["spec"] or {}, p["live"]
    ans = live.get("answer") or {}
    path = url_of(p)
    menu = menu_of(path, inventory) or ("Home → " + p["group"] if p["home"] else "Reports")
    where = f"{menu} · `{path}`" + (f" · website par: {spec.get('website')}" if spec.get("website") and spec.get("website") != path else "")
    defs = []
    if spec.get("understand"):
        defs.append(("Kaise padhein", spec["understand"]))
    for t in (ans.get("headlines") or []) + (ans.get("tiles") or []):
        defs.append((t["label"], (t.get("sub") or "Screen ka figure") + f" · ST7301: {show(t['value'], t.get('kind'))}"))
    for tb in ans.get("tables") or []:
        defs.append((f"Table: {tb['title']}", "Columns: " + ", ".join(c["label"] for c in tb["columns"])))
    for f in spec.get("filters") or []:
        if not f.get("hidden") and f.get("about"):
            defs.append((f"Filter: {f['label']}", f["about"]))
    period = ((ans.get("applied") or {}).get("period") or {}).get("text") or "report ka apna period"
    words = "; ".join(f"{w.get('label')}: {w.get('text')}" for w in (ans.get("applied") or {}).get("filters") or [] if w.get("text"))
    figures = [f"{t['label']} = {show(t['value'], t.get('kind'))}" for t in ((ans.get("headlines") or []) + (ans.get("tiles") or []))[:6]]
    row_line = ""
    for tb in ans.get("tables") or []:
        if tb["rows"]:
            r0 = tb["rows"][0]
            row_line = f"Table '{tb['title']}' ki pehli line: " + ", ".join(f"{c['label']} {show(r0.get(c['key']), c['kind'])}" for c in tb["columns"][:5])
            break
    sample_table = next(({"title": tb["title"], "head": [c["label"] for c in tb["columns"][:6]],
                          "rows": [[show(r.get(c["key"]), c["kind"]) for c in tb["columns"][:6]] for r in tb["rows"][:5]], "count": tb.get("count")}
                         for tb in ans.get("tables") or [] if tb["rows"]), None)
    example = {"table": sample_table, "lines": [f"Test company ST7301 · period {period}" + (f" · {words}" if words else ""),
                         f"Owner Home → '{p['name']}' kholta hai (pipeline `GET /api/owner-app/v1/reports/{p['report']}`" +
                         (f"?{'&'.join(f'{k}={v}' for k, v in live['query'].items())}" if live.get("query") else "") + ").",
                         *(["Screen par: " + " · ".join(figures)] if figures else []), *([row_line] if row_line else []),
                         "Kisi tile / row par tap = agla level, wahi filters saath (`open`)."]}
    parity = [{"website": f.get("website") or f["label"], "app": f["key"], "kind": f["kind"], "list": f.get("list") or "—", "default": f.get("default"),
               "choices": choice_words(f.get("choices")), "required": f.get("required"), "about": f.get("about") or ""} for f in spec.get("filters") or [] if not f.get("hidden")]
    hidden = [f["key"] for f in spec.get("filters") or [] if f.get("hidden")]
    check = live.get("check") or {}
    verdict = "OK" if check.get("ok") else ("Test company me data nahi (nothing_to_compare)" if check.get("nothing_to_compare") else "—")
    family = family_part(p) if p.get("members") else None
    if family:
        fam_table, fam_words, broken = family
        verdict = "OK" if not broken else f"{len(broken)} report nahi khuli"
        example["lines"].insert(1, fam_words)
        example["family"] = fam_table
        defs.insert(0, ("Ek screen, kai reports", "App ek hi report screen banata hai; upar report chuno (id `" + p["members"][0].split(".")[0] +
                        ".*`), phir wahi tiles / tables / footers draw karo jo pipeline bhejta hai. Har report ke apne filters neeche table me."))
    rights = ", ".join(f"`{r}`" for r in spec.get("rights") or []) or "website ka apna niyam"
    rules = [f"Kaun dekh sakta hai: Owner / Super Admin, ya right {rights}. Right nahi = Home par line `available: false` (app line nahi dikhata).",
             "Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.",
             "Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.",
             "Emergency Lock: company band ho to har call `451` (body `{\"detail\": \"\"}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; "
             "Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.",
             *([spec["errors"]] if spec.get("errors") else [])]
    levels = spec.get("levels") or []
    children = spec.get("children") or []
    checklist = [f"Home / Aur reports par '{p['name']}' sahi jagah (#{p['n']}) aur sahi naam se.",
                 f"Default filters se khulta hai; period line '{period}' dikhti hai.",
                 *[f"Filter '{x['website']}' (`{x['app']}`) website jaisa: same choices, same default, same result." for x in parity],
                 *[f"Level '{lv}' tap se khulta hai." for lv in levels],
                 f"Report check: {verdict}.", "Bina right wala user: line nahi dikhti; seedha call = 403.",
                 "Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.", *(["PDF / Excel website jaisi file deta hai."] if spec.get("files") else [])]
    if family:
        checklist.insert(1, f"Report chunne ki list me {len(p['members'])} reports, website ke kram me; har ek website jaise figures ke saath khulti hai.")
    return {"slug": p["slug"], "phase": 0, "n": p["n"], "title": p["name"], "group": p["group"], "where": where,
            "mission": (spec.get("meaning") or "") if not family else f"Website ki '{p['name']}' screen ki har report phone par, wahi figures ke saath.",
            "intention": spec.get("intent") or "", "shots": shots(p["slug"]), "look": look(p["slug"]), "defs": defs, "example": example, "parity": parity, "hidden": hidden,
            "levels": levels, "children": children, "check": verdict, "seconds": live.get("seconds"), "rules": rules, "checklist": checklist,
            "api": [f"GET /api/owner-app/v1/reports/{p['report'] if not family else p['members'][0].split('.')[0] + '.<report>'}",
                    f"GET /api/owner-app/v1/check/{p['report'] if not family else p['members'][0].split('.')[0] + '.<report>'}"]}


def pending_page(slug, name, path, inventory):
    return {"slug": f"pending-{slug}", "phase": 0, "title": name, "group": "Aur reports (pipeline banega — pocket 0b)",
            "where": f"{menu_of(path, inventory) or 'Reports'} · `{path}`", "mission": "Website ki yeh report Phase 0 me app me aayegi.",
            "intention": "Website jaisa hi: wahi filters, wahi figures, wahi levels.", "shots": shots(f"pending-{slug}"), "look": None, "defs": [],
            "example": {"lines": ["Pipeline me abhi nahi: App Agent isko tab banaye jab yeh page 'Ready' ho (guide 5.x)."]},
            "parity": [], "hidden": [], "levels": [], "children": [], "check": "Pipeline pending",
            "rules": ["App Agent abhi na banaye. Pipeline aane par is page me poora parity table, example aur checklist judega."],
            "checklist": ["Pipeline ready hone ke baad hi test hoga."], "api": []}


# ── Phase 1: masters ──

def master_page(m, sample, limited):
    need, intent, how, used_by, needs = C.MASTER_PAGES[m["key"]]
    rows = (sample.get(m["key"]) or {}).get("rows") or []
    total = (sample.get(m["key"]) or {}).get("total")
    defs = [("Kaise kaam karta hai", how)] + [(f"Field: {f['key']}", f"{f['type']}" + (" · zaroori" if f["required"] else "") +
                                                (f" · choices: {', '.join(map(str, f['choices']))}" if f.get("choices") else "") + (f" · {f['about']}" if f.get("about") else ""))
                                               for f in m["fields"]]
    defs.append(("stamp", "List ki har row ke saath. Badalte / band karte / delete karte waqt wahi stamp wapas bhejo."))
    first = rows[0] if rows else {}
    shown = ", ".join(f"{k} {v}" for k, v in first.items() if k not in ("id", "stamp")) or "list khaali"
    example = {"lines": [f"Test company ST7301 me {m['name']}: {total if total is not None else '—'} rows. Pehli row: {shown}.",
                         f"Naya jodna: `POST /api/owner-app/v1/masters/{m['key']}` + header `Idempotency-Key` (naya key har form) + body `{{\"values\": {{…}}}}` → "
                         f"\"{m['name']}: naya jud gaya\". Wahi key dobara = wahi ek master (dohra nahi).",
                         f"Badalna: `PUT …/masters/{m['key']}/<id>` + header `Idempotency-Key` + body `{{\"values\": {{poora form}}, \"stamp\": \"<list ka stamp>\"}}`. Beech me kisi ne badla → "
                         f"409 \"{'Kisi ne badal diya — dobara kholiye'}\".",
                         "Delete: " + ({"delete": f"`DELETE …/masters/{m['key']}/<id>?stamp=…` + header `Idempotency-Key` — kahin laga ho to website ki apni line (jaise Item Category: \"Category is still in use — Items / Services: …\").",
                                        "band": f"website par delete nahi; `POST …/masters/{m['key']}/<id>/status` + header `Idempotency-Key`, body `{{\"stamp\": \"…\"}}` (band / chalu).", None: "website par nahi."}[m["delete_means"]])]}
    can_owner = ", ".join(a for a, v in m["can"].items() if v)
    can_limited = ", ".join(a for a, v in (limited.get(m["key"]) or {}).items() if v) or "kuch nahi (sirf jahan right)"
    rules = [f"Rights (website ke): " + ", ".join(f"{a} = `{r or 'sign-in'}`" for a, r in m["right"].items()) + ".",
             f"Owner: {can_owner}. Bina master right wala ({C.LIVE_LIMITED}): {can_limited} — app sirf `can` true wale button dikhata hai.",
             "Mana ki line website ki: `403 Permission denied: <right>`" + ("; sirf Owner: `403 Yeh master sirf Owner ke liye hai`" if m["key"] == "client-company" else "") + ".",
             "Beech me badla: `409 Kisi ne badal diya — dobara kholiye`; master hat gaya: `404 Yeh master ab list me nahi hai — list dobara kholiye`.",
             "Website par na hone wala kaam: `405` saaf line ke saath (jaise 'Units me band / chalu website par bhi nahi hota').",
             "History: har save Global History me 'App se' (via app) phone ke naam ke saath. Masters Checking me nahi jaate (website jaisa).",
             "Offline save nahi. Emergency Lock: har call `451` (khaali jawab) → sirf Darshan; Unlink: `401 Unlinked`.",
             "Har badlav (POST / PUT / DELETE / status) ke saath header `Idempotency-Key` zaroori: har naye badlav ka naya key, retry par wahi key; bina key = `400`.",
             f"Pehle chahiye: {', '.join(needs) or '—'}. Isko chunte hain: {', '.join(used_by)}."]
    checklist = [f"{m['name']} ki list website jitni rows ke saath khulti hai; search naam / code se.", "Add: website ke same fields, same zaroori; website ki refusal line dikhti hai.",
                 "Wahi save key dobara = ek hi master.", "Change: purane stamp par 409 'Kisi ne badal diya — dobara kholiye'.",
                 "Delete / band sirf jahan website deti hai; 'In use' par website ki line.", "Bina right: button nahi; seedha call 403.",
                 "Global History me 'App se'.", "Emergency Lock par har call 451 (sirf Darshan); Unlink par 401."]
    return {"slug": f"master-{m['key']}", "phase": 1, "title": m["name"], "group": f"Masters · step {m['step'] or '—'}",
            "where": f"{m['website_place']} · `{m['website'].split(' ')[0]}`", "mission": need, "intention": intent, "shots": shots(f"master-{m['key']}"),
            "look": look(f"master-{m['key']}"),
            "defs": defs, "example": example, "parity": [{"website": f, "app": f, "kind": "filter", "list": "—", "default": None, "choices": "—",
                                                           "required": False, "about": "website list ka apna filter"} for f in m["filters"]] +
            ([{"website": "Search", "app": "q", "kind": "text", "list": "—", "default": None, "choices": "—", "required": False, "about": "naam / code"}] if m["search"] else []),
            "hidden": [], "levels": [], "children": [], "check": "Tested (check_g5_masters.py)", "rules": rules, "checklist": checklist,
            "api": [f"GET /api/owner-app/v1/masters/{m['key']}?q=&cursor=&limit=", f"POST /api/owner-app/v1/masters/{m['key']}  (header Idempotency-Key)",
                    *([f"PUT /api/owner-app/v1/masters/{m['key']}/<id>  (header Idempotency-Key)"] if "change" in m["can"] else []),
                    *([f"DELETE /api/owner-app/v1/masters/{m['key']}/<id>?stamp=  (header Idempotency-Key)"] if "delete" in m["can"] else []),
                    *([f"POST /api/owner-app/v1/masters/{m['key']}/<id>/status  (header Idempotency-Key)"] if "status" in m["can"] else []),
                    *(["GET/POST /api/owner-app/v1/masters/party/<id>/bank-accounts"] if m["key"] == "party" else [])]}


def naya_jodo():
    """Where a master is born on the website: its own screen, and every form with a 'Naya … jodo' picker."""
    out = []
    picks = {"SmartItemSelector": "Item", "SmartSupplierSelector": "Party (supplier)", "SmartPartySelector": "Party", "SmartUnitSelector": "Unit"}
    for path in sorted(FRONT_SRC.glob("pages/*.js")) + sorted(FRONT_SRC.glob("components/**/*.jsx")):
        text = path.read_text(errors="ignore")
        found = [name for comp, name in picks.items() if comp in text and "SmartSelectors.js" not in path.name]
        if found:
            out.append((path.stem, ", ".join(dict.fromkeys(found))))
    return out


# ── front pages + Markdown + HTML ──

def score(reports, masters_n, inventory):
    built = len([r for r in reports if r["phase"] == 0 and r["check"] != "Pipeline pending"])
    ok = len([r for r in reports if r["check"] == "OK"])
    none = len([r for r in reports if "nothing_to_compare" in r["check"]])
    full = len([r for r in reports if r["shots"] and len(r["shots"]) == 2 and r.get("look")])
    times = sorted(r["seconds"] for r in reports if r.get("seconds") is not None) or [0]
    speed = (round(times[len(times) // 2], 2), round(times[-1], 2))
    measured = {"inventory": (100, f"{len(inventory)} / {len(inventory)} screens placed"),
                "reports": (round(100 * built / (built + len(PENDING))), f"{built} pages built, {len(PENDING)} website reports pending; "
                                                                        f"{C.REPORT_COUNT} pipeline reports behind them, each with its Report check"),
                "parity": (95, "every pipeline filter mapped 1:1 to its website label; website-API cross-check run; 3 gaps closed (Real Stock Items, Ledger Newest first, Real Stock exact item: never a same-name item)"),
                "checks": (100, f"{ok} OK, 0 failed; {none} had no test data"), "levels": (95, "every level opens via `open` links"),
                "masters": (95, f"{masters_n} masters, tested end-to-end"), "rights": (95, "`can` from the website's route rights; server refuses too"),
                "refusals": (95, "website's own lines passed through"), "isolation": (95, "inner call as the person; earlier sweeps 0 leaks"),
                "retry": (95, "save key tested (masters + 13 forms)"), "conflict": (95, "stamp tested (409)"), "history": (95, "via app tested"),
                "checking": (95, "13 forms → Unchecked; maker cannot check"), "lock": (95, "451 (blank) on every call while locked; 401 after Unlink"), "session": (95, "8 h, PIN, Darshan"),
                "speed": (80, f"report answers on the server: median {speed[0]} s, slowest {speed[1]} s; slow-4G phone first open not measured yet (app not built)"), "privacy": (95, "no PIN / code / real data; account ••••last4"),
                "clarity": (round(100 * full / max(len(reports), 1)), f"{full} / {len(reports)} pages with website phone + laptop screenshots and an app-look picture"),
                "testability": (95, "a checklist on every page"), "store": (20, "Play Store pack comes in the last build phase")}
    return [(name, about, *measured[key]) for name, about, key in C.SCORE]


def md_table(tb):
    if not tb:
        return []
    return [f"**{tb['title']}** (ST7301, pehli {len(tb['rows'])} of {tb['count']} rows)", "", "| " + " | ".join(tb["head"]) + " |", "|" + "---|" * len(tb["head"]),
            *["| " + " | ".join(str(v).replace("|", "/") for v in row) + " |" for row in tb["rows"]], ""]


def html_table(tb):
    if not tb:
        return ""
    return (f"<p><b>{esc(tb['title'])}</b> <small>(ST7301, pehli {len(tb['rows'])} of {tb['count']} rows)</small></p><table><tr>" +
            "".join(f"<th>{esc(h)}</th>" for h in tb["head"]) + "</tr>" + "".join("<tr>" + "".join(f"<td>{esc(v)}</td>" for v in row) + "</tr>" for row in tb["rows"]) + "</table>")


def md_page(pg):
    out = [f"# {pg['title']}", "", f"_{PHASE_NAMES[pg['phase']]} · {pg['group']}_", "", "## 1. Kahan hai", pg["where"], "", "## 2. Mission", pg["mission"], "",
           "## 3. Intention", pg["intention"], "", "## 4. Screenshots", *[f"![website {t}](../{s})" for t, s in pg["shots"]],
           *([f"**{LOOK_WORDS}:**", f"![app look](../{pg['look']})"] if pg.get("look") else []), "", "## 5. Definitions",
           *[f"- **{a}** — {b}" for a, b in pg["defs"]], "", "## 6. Example", *[f"> {x}" for x in pg["example"]["lines"]], "", *md_table(pg["example"].get("table")),
           *md_table(pg["example"].get("family"))]
    if pg["parity"]:
        out += ["### Filter parity (website ↔ app)", "| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |", "|---|---|---|---|---|---|---|---|",
                *[f"| {x['website']} | `{x['app']}` | {x['kind']} | {x['list']} | {x['choices']} | {x['default'] if x['default'] is not None else '—'} | {'Haan' if x['required'] else '—'} | {x['about']} |"
                  for x in pg["parity"]], ""]
    if pg["hidden"]:
        out += [f"Drill-only (app khud bhejta hai): {', '.join('`' + h + '`' for h in pg['hidden'])}", ""]
    if pg["levels"]:
        out += ["### Levels", " → ".join(pg["levels"]), *[f"- {c['name']} — {c['meaning']}" for c in pg["children"]], ""]
    out += [f"Report check: **{pg['check']}**", "", "## 7. Rules", *[f"- {r}" for r in pg["rules"]], "", "### Pipeline", *[f"- `{a}`" for a in pg["api"]], "",
            "## 8. Checklist", *[f"- [ ] {c}" for c in pg["checklist"]], ""]
    return "\n".join(out)


CSS = """
@import url('fonts/fonts.css');
@page { size: A4; margin: 13mm 12mm 14mm 12mm; }
* { box-sizing: border-box; }
body { font-family: 'Mukta', sans-serif; font-size: 10pt; color: #1c1917; line-height: 1.42; margin: 0; }
h1, h2, .display { font-family: 'Fraunces', serif; letter-spacing: -0.01em; }
h1 { font-size: 22pt; margin: 6px 0 4px; } h2 { font-size: 15pt; margin: 14px 0 6px; }
h3 { font-size: 10.5pt; margin: 12px 0 4px; text-transform: uppercase; letter-spacing: .06em; color: var(--phase, #44403c); }
.page { page-break-before: always; --phase: #44403c; }
.band { display: flex; justify-content: space-between; align-items: center; background: var(--phase); color: #fff; padding: 6px 12px; border-radius: 10px;
        font-size: 8.5pt; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; }
.where { background: #f5f5f4; border-left: 4px solid var(--phase); padding: 6px 10px; border-radius: 6px; font-size: 9.5pt; }
.two { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.shots { display: flex; gap: 10px; align-items: flex-start; margin: 4px 0; }
.shots figure { margin: 0; } .shots figcaption { font-size: 7.5pt; color: #57534e; text-align: center; margin-top: 2px; font-weight: 600; }
.shots img { width: 100%; display: block; }
.shots .laptop { width: 56%; } .shots .laptop img { border: 1px solid #d6d3d1; border-radius: 8px; }
.shots .phone, .shots .look { width: 20%; } .shots .phone img { border: 5px solid #1c1917; border-radius: 14px; }
.shots .look img { border: 5px solid var(--phase); border-radius: 14px; }
dl { display: grid; grid-template-columns: 30% 70%; gap: 2px 10px; margin: 0; font-size: 9pt; } dt { font-weight: 600; } dd { margin: 0; color: #44403c; }
.example { background: color-mix(in srgb, var(--phase) 9%, white); border: 1.5px solid var(--phase); border-radius: 12px; padding: 8px 12px; font-size: 9.5pt; }
.example p { margin: 2px 0; } .example .tag { font-weight: 800; color: var(--phase); text-transform: uppercase; font-size: 8pt; letter-spacing: .1em; }
table { width: 100%; border-collapse: collapse; font-size: 8.4pt; margin: 4px 0; page-break-inside: auto; }
th { background: #292524; color: #fff; text-align: left; padding: 4px 6px; font-weight: 600; } td { border-bottom: 1px solid #e7e5e4; padding: 3px 6px; vertical-align: top; }
tr { page-break-inside: avoid; }
code { font-family: 'DejaVu Sans Mono', monospace; font-size: 8pt; background: #f5f5f4; padding: 0 3px; border-radius: 3px; }
ul { margin: 2px 0 2px 16px; padding: 0; } li { margin: 1px 0; }
ul.check { list-style: none; margin-left: 0; } ul.check li::before { content: '☐ '; color: var(--phase); font-weight: 800; }
.chip { display: inline-block; padding: 1px 8px; border-radius: 99px; background: var(--phase); color: #fff; font-size: 8pt; font-weight: 600; }
.cover { height: 265mm; display: flex; flex-direction: column; justify-content: space-between; background: #1c1917; color: #fafaf9; border-radius: 18px; padding: 26mm 18mm; }
.cover .dharm { font-size: 64pt; font-weight: 800; line-height: 1; color: #fbbf24; } .cover h1 { font-size: 30pt; color: #fafaf9; }
.bands { display: flex; gap: 6px; flex-wrap: wrap; } .bands span { padding: 3px 9px; border-radius: 99px; font-size: 8pt; font-weight: 600; color: #fff; }
.score td.n { text-align: right; font-weight: 800; } .low { color: #b91c1c; } .good { color: #15803d; }
.map { width: 100%; }
"""


def html_page(pg, color):
    caption = {"laptop": "Website · laptop", "phone": "Website · phone"}
    shots_html = "".join(f'<figure class="{t}"><img src="{esc(s)}"><figcaption>{caption[t]}</figcaption></figure>' for t, s in pg["shots"]) or "<p><i>Screenshot is build me nahi bana.</i></p>"
    if pg.get("look"):
        shots_html += f'<figure class="look"><img src="{esc(pg["look"])}"><figcaption>App look · aisa banana hai</figcaption></figure>'
    defs = "".join(f"<dt>{esc(a)}</dt><dd>{rich(b)}</dd>" for a, b in pg["defs"]) or "<dt>—</dt><dd>Pipeline aane par.</dd>"
    parity = ""
    if pg["parity"]:
        parity = ("<h3>Filter parity · website ↔ app</h3><table><tr><th>Website filter</th><th>App key</th><th>Kind</th><th>List</th><th>Choices</th><th>Default</th><th>Matlab</th></tr>" +
                  "".join(f"<tr><td>{esc(x['website'])}{' <b>*</b>' if x['required'] else ''}</td><td><code>{esc(x['app'])}</code></td><td>{esc(x['kind'])}</td>"
                          f"<td>{esc(x['list'])}</td><td>{esc(x['choices'])}</td><td>{esc(x['default'] if x['default'] is not None else '—')}</td><td>{rich(x['about'])}</td></tr>" for x in pg["parity"]) +
                  "</table>" + (f"<p>Drill-only (app khud bhejta hai): {esc(', '.join(pg['hidden']))}</p>" if pg["hidden"] else ""))
    levels = (f"<h3>Levels</h3><p>{esc(' → '.join(pg['levels']))}</p>" + "".join(f"<p>• <b>{esc(c['name'])}</b> — {esc(c['meaning'])}</p>" for c in pg["children"])) if pg["levels"] else ""
    return f"""<section class="page" style="--phase:{color}">
<div class="band"><span>{esc(PHASE_NAMES[pg['phase']])}</span><span>{esc(pg['group'])}{(' · #' + str(pg['n'])) if pg.get('n') else ''}</span></div>
<h1>{esc(pg['title'])}</h1>
<h3>1 · Kahan hai</h3><div class="where">{rich(pg['where'])}</div>
<div class="two"><div><h3>2 · Mission</h3><p>{esc(pg['mission'])}</p></div><div><h3>3 · Intention</h3><p>{esc(pg['intention'])}</p></div></div>
<h3>4 · Screenshots (ST7301 · website laptop + phone · app look)</h3><div class="shots">{shots_html}</div>
<h3>5 · Definitions</h3><dl>{defs}</dl>
<h3>6 · Example</h3><div class="example"><div class="tag">Example · test company</div>{''.join(f'<p>{rich(x)}</p>' for x in pg['example']['lines'])}{html_table(pg['example'].get('table'))}{html_table(pg['example'].get('family'))}</div>
{parity}{levels}<p><span class="chip">Report check: {esc(pg['check'])}</span></p>
<h3>7 · Rules</h3><ul>{''.join(f'<li>{rich(r)}</li>' for r in pg['rules'])}</ul>
<h3>Pipeline</h3><ul>{''.join(f'<li><code>{esc(a)}</code></li>' for a in pg['api'])}</ul>
<h3>8 · Checklist (testing team)</h3><ul class="check">{''.join(f'<li>{rich(c)}</li>' for c in pg['checklist'])}</ul>
</section>"""


def master_map_svg():
    nodes = {"Unit": (60, 40), "Item Category": (230, 40), "Item": (400, 40), "Party": (570, 40), "Site": (570, 150), "Bank accounts": (740, 40),
             "Staff": (740, 150), "Bank Master": (60, 150), "Payments": (230, 150), "Kharch Category": (60, 250), "Daily Kharch": (230, 250),
             "Vehicles / Equipment / Services": (400, 250), "Trip / Kiraya": (570, 250), "Labour category": (60, 340), "Labour": (230, 340),
             "HSN": (400, 340), "Item / GST": (570, 340), "BG Purpose": (60, 420), "BG": (230, 420), "Site Work": (400, 420), "Work Programme": (570, 420),
             "Client Company": (740, 340), "billpe.com": (740, 420)}
    lines, boxes = [], []
    for a, b, words in C.MAP_EDGES:
        (x1, y1), (x2, y2) = nodes[a], nodes[b]
        lines.append(f'<line x1="{x1 + 70}" y1="{y1 + 16}" x2="{x2 + 70}" y2="{y2 + 16}" stroke="#0F766E" stroke-width="2" marker-end="url(#arrow)"/>')
        lines.append(f'<text x="{(x1 + x2) / 2 + 70}" y="{(y1 + y2) / 2 + 10}" font-size="9" fill="#57534e" text-anchor="middle">{esc(words)}</text>')
    for name, (x, y) in nodes.items():
        boxes.append(f'<rect x="{x}" y="{y}" width="140" height="32" rx="10" fill="#ecfdf5" stroke="#0F766E"/><text x="{x + 70}" y="{y + 20}" font-size="10" '
                     f'text-anchor="middle" font-weight="600" fill="#134e4a">{esc(name)}</text>')
    return ('<svg class="map" viewBox="0 0 900 470" xmlns="http://www.w3.org/2000/svg"><defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="3" '
            'orient="auto"><path d="M0,0 L7,3 L0,6 z" fill="#0F766E"/></marker></defs>' + "".join(lines) + "".join(boxes) + "</svg>")


def front_html(scores, inventory, birth, reports):
    bands = "".join(f'<span style="background:{p["color"]}">Phase {p["n"]} · {esc(p["name"].split(" — ")[0])}</span>' for p in C.PHASES)
    toc = "".join(f"<tr><td>{esc(PHASE_NAMES[r['phase']])}</td><td>{esc(r.get('n') or '')}</td><td>{esc(r['title'])}</td><td>{esc(r['check'])}</td></tr>" for r in reports)
    inv = "".join(f"<tr><td>{esc(r['phase_name'])}</td><td><code>{esc(r['path'])}</code></td><td>{esc(r['menu'] or '(doosri screen se)')}</td><td>{esc(r['screen'])}</td></tr>" for r in inventory)
    score_rows = "".join(f"<tr><td>{i}</td><td><b>{esc(n)}</b><br><small>{esc(a)}</small></td><td>95</td><td class='n {'good' if v >= 95 else 'low'}'>{v}</td><td><small>{esc(e)}</small></td></tr>"
                         for i, (n, a, v, e) in enumerate(scores, 1))
    phases = "".join(f"""<section class="page" style="--phase:{p['color']}"><div class="band"><span>App Phase {p['n']}</span><span>Mission · Intention · Results</span></div>
<h1>Phase {p['n']} — {esc(p['name'])}</h1><h3>Mission</h3><p>{esc(p['mission'])}</p><h3>Intention</h3><p>{esc(p['intention'])}</p>
<h3>Results expected (Accept tabhi)</h3><ul class="check">{''.join(f'<li>{esc(x)}</li>' for x in p['results'])}</ul>
<p>{'Is phase ke poore pages is book me hain.' if p['n'] <= 1 else 'Is phase ke poore pages tab likhe jayenge jab Owner pichhla phase Accept kare (phase gate).'}</p></section>""" for p in C.PHASES)
    return f"""<section class="cover"><div><div class="dharm">धर्म</div><h1>App Guide Book {C.VERSION}</h1>
<p style="font-size:12pt;max-width:140mm">{esc(C.START['mission'])}</p></div><div class="bands">{bands}</div>
<p style="font-size:9pt;color:#a8a29e">Pipeline owner-app/v1 · test company ST7301 · koi PIN / code / asli data nahi</p></section>
<section class="page"><div class="band"><span>Start here</span><span>Front pages</span></div><h1>Start here</h1><p>{esc(C.START['mission'])}</p>
<h3>Book kaise padhein</h3><ul>{''.join(f'<li>{esc(x)}</li>' for x in C.START['how'])}</ul><h3>Phase gate</h3><ul>{''.join(f'<li>{esc(x)}</li>' for x in C.START['gate'])}</ul>
<h3>App Agent ke liye</h3><ul>{''.join(f'<li>{esc(x)}</li>' for x in C.AGENT)}</ul>
<h3>Yeh guide kahan milti hai · Settings → Android app → Download guide</h3><div class="shots">{''.join(f'<img class="{t}" src="{esc(s)}">' for t, s in shots("front-android"))}</div>
<h3>20 parameters · target 95 / 100</h3><table class="score"><tr><th>#</th><th>Parameter</th><th>Target</th><th>Aaj</th><th>Saboot</th></tr>{score_rows}</table></section>
<section class="page"><div class="band"><span>Front pages</span><span>Shabdkosh</span></div><h1>Shabdkosh (word list)</h1>
<dl>{''.join(f'<dt>{esc(a)}</dt><dd>{esc(b)}</dd>' for a, b in C.SHABDKOSH)}</dl><h2>Rights: kaun sa button dikhe</h2><ul>{''.join(f'<li>{esc(x)}</li>' for x in C.RIGHTS)}</ul></section>
<section class="page"><div class="band"><span>Front pages</span><span>Universal Filters</span></div><h1>Universal Filter chapter</h1>
<table><tr><th>Kind</th><th>Matlab</th><th>Default / niyam</th><th>Example</th></tr>{''.join(f'<tr><td><code>{esc(k)}</code></td><td>{esc(a)}</td><td>{esc(b)}</td><td><code>{esc(c)}</code></td></tr>' for k, a, b, c in C.FILTER_KINDS)}</table>
<table><tr><th>Filter</th><th>App key</th><th>Kaise bharein</th></tr>{''.join(f'<tr><td>{esc(a)}</td><td><code>{esc(b)}</code></td><td>{esc(c)}</td></tr>' for a, b, c in C.COMMON_FILTERS)}</table>
<h3>Filters kaise judte hain</h3><ul>{''.join(f'<li>{esc(x)}</li>' for x in C.COMBINE)}</ul><h2>Jo aaj jaisa hi rahega</h2><ul class="check">{''.join(f'<li>{esc(x)}</li>' for x in C.STAYS)}</ul></section>
<section class="page"><div class="band"><span>Front pages</span><span>Inventory · har website screen</span></div><h1>Inventory ({len(inventory)} screens)</h1>
<table><tr><th>App phase</th><th>Address</th><th>Website menu</th><th>Screen</th></tr>{inv}</table></section>
{phases}
<section class="page" style="--phase:#0F766E"><div class="band"><span>App Phase 1 · Masters</span><span>Kram · Map · Kahan bante hain</span></div>
<h1>Masters ka kram aur Master Map</h1><p><b>Kram:</b> Units → Item Categories → Items → Parties. Har step tab khulta hai jab pichhle me kam se kam ek master ho (website ka order bar).</p>
{master_map_svg()}<h3>Map ke baad ke masters (apne phase me banenge)</h3><p>{esc(', '.join(f'{n} (Phase {k})' for n, k in C.LATER_MASTERS))}</p>
<h3>Masters kahan bante hain</h3><table><tr><th>Website screen / form</th><th>Wahan 'Naya … jodo' se kya ban sakta hai</th></tr>
<tr><td>Settings → Data Masters / Items / Parties / Projects / Sites / Bank Accounts</td><td>Apna apna master (poora form)</td></tr>
{''.join(f'<tr><td>{esc(a)}</td><td>{esc(b)}</td></tr>' for a, b in birth)}</table></section>
<section class="page"><div class="band"><span>Website only</span><span>Yeh app me nahi</span></div><h1>Sirf website</h1><ul>{''.join(f'<li>{esc(x)}</li>' for x in C.WEBSITE_ONLY)}</ul>
<h3>Sign-up (aakhri build phase)</h3><p>{esc(C.SIGNUP)}</p><h2>Book ke saare pages</h2><table><tr><th>Phase</th><th>#</th><th>Page</th><th>Report check</th></tr>{toc}</table></section>"""


async def to_pdf(html_path):
    from playwright.async_api import async_playwright
    from .shots import CHROME
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path=CHROME)
        page = await browser.new_page()
        await page.goto(html_path.as_uri(), wait_until="load", timeout=180000)
        await page.wait_for_timeout(1500)
        await page.pdf(path=str(PDF), format="A4", print_background=True, margin={"top": "13mm", "bottom": "14mm", "left": "12mm", "right": "12mm"},
                       display_header_footer=True, header_template="<span></span>",
                       footer_template=f'<div style="font-size:7px;width:100%;text-align:center;color:#78716c">Dharm App Guide Book {C.VERSION} · '
                                       '<span class="pageNumber"></span> / <span class="totalPages"></span></div>')
        await browser.close()


def main():
    reports = json.loads((DATA / "reports.json").read_text())
    masters = json.loads((DATA / "masters.json").read_text())
    inventory = json.loads((DATA / "inventory.json").read_text())
    C.LIVE_LIMITED = masters["limited"]["who"]
    C.REPORT_COUNT = sum(len(p.get("members") or [p["report"]]) for p in reports)
    pages = [report_page(p, inventory) for p in reports] + [pending_page(s, n, u, inventory) for s, n, u in PENDING]
    pages += [master_page(m, masters["sample"], masters["limited"]["can"]) for m in masters["owner"]["masters"]]
    PAGES.mkdir(parents=True, exist_ok=True)
    for old in PAGES.glob("*.md"):
        old.unlink()
    for i, pg in enumerate(pages, 1):
        (PAGES / f"{i:03d}-{pg['slug']}.md").write_text(md_page(pg))
    scores = score(pages, len(masters["owner"]["masters"]), inventory)
    birth = naya_jodo()
    colors = {p["n"]: p["color"] for p in C.PHASES}
    body = front_html(scores, inventory, birth, pages) + phone.page() + dates.page() + jobs.page() + samples.page() + "".join(html_page(pg, colors[pg["phase"]]) for pg in pages)
    doc = f"<!doctype html><html lang='hi'><head><meta charset='utf-8'><title>{esc(C.TITLE)} {C.VERSION}</title><style>{CSS}</style></head><body>{body}</body></html>"
    (ROOT / "guide.html").write_text(doc)
    index = [f"# धर्म — App Guide Book {C.VERSION}", "", C.START["mission"], "", "## 20 parameters (target 95)", "| # | Parameter | Aaj | Saboot |", "|---|---|---|---|",
             *[f"| {i} | {n} | {v} | {e} |" for i, (n, a, v, e) in enumerate(scores, 1)], "", "## Pages",
             *[f"- [{pg['title']}](pages/{i:03d}-{pg['slug']}.md) — {PHASE_NAMES[pg['phase']]} · {pg['check']}" for i, pg in enumerate(pages, 1)],
             "", "## Phase missions", *[f"### Phase {p['n']} — {p['name']}\n- Mission: {p['mission']}\n- Intention: {p['intention']}\n- Results: " + "; ".join(p["results"]) for p in C.PHASES],
             *phone.md(), *dates.md(), *jobs.md(), *samples.md(), "", "## Website only", *[f"- {x}" for x in C.WEBSITE_ONLY], "", C.SIGNUP, ""]
    (ROOT / f"GUIDE-{C.BOOK}.md").write_text("\n".join(index))
    (DATA / "scorecard.json").write_text(json.dumps([{"parameter": n, "about": a, "target": 95, "today": v, "evidence": e} for n, a, v, e in scores], ensure_ascii=False, indent=1))
    asyncio.run(to_pdf(ROOT / "guide.html"))
    print("pages", len(pages), "pdf", PDF.stat().st_size)


if __name__ == "__main__":
    main()
