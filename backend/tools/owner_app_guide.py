"""Writes the generated parts of the App Agent guide (docs/owner-app) from the pipeline's own report list, so the guide can never drift from the code.

    python tools/owner_app_guide.py                      # 02-REPORTS.md, 03-GLOBAL-LISTS.md and 07-CREATE.md from the registry / forms
    python tools/owner_app_guide.py --live BASE TOKENS   # also: Report check in the test companies (04-MILAAN.md) and real sample answers (samples/)

TOKENS is a JSON file {"name of the test sign-in": "token"} kept outside the repo. Nothing secret is written to the guide."""
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from owner_app import GUIDE_VERSION, PIPELINE, create, first50, forms, home, lists, registry  # noqa: F401 (forms registers the 13 Create forms)

OUT = ROOT.parent / "docs" / "owner-app"
DOOR = "/api/owner-app/v1"
KIND = {"multi": "kai chun sakte hain", "one": "ek chunna hai", "date": "tareekh (YYYY-MM-DD)", "choice": "diye gaye me se ek", "text": "likha hua", "number": "number",
        "flag": "haan / nahi (1 / 0)"}
SAMPLES = [("current-status", {}), ("current-status.entries", {"field": "bill_value", "limit": "3"}), ("total-party-dues", {}), ("total-party-dues.type", {"type": "lender"}),
           ("company-insights", {}), ("dues-advance-book", {}), ("bank-book", {}), ("cash-day-book", {}), ("audit-book", {}), ("lender-statements", {}), ("p2.deal-summary", {}),
           ("pc.register", {}), ("tds-register", {}), ("salary-tds-pending", {}), ("tax-summary", {}), ("employee-tracking", {}), ("employee-tracking.score", {}),
           ("global-history", {"limit": "3"}), ("checking", {"limit": "3"}), ("universal-report", {})]
SCRUB = [(re.compile(r"(?<!\d)[6-9]\d{9}(?!\d)"), "0000000000"), (re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b"), "0.0.0.0"), (re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"), "AAAAA0000A")]


def today():
    return datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%d %b %Y")


def filter_rows(spec):
    rows = []
    for f in spec["filters"]:
        where = f"global list `{f['list']}`" if f.get("list") else "report ki apni list (jawab ke `applied.choices` me)" if f["kind"] in ("multi", "one") and not f.get("choices") else \
            ", ".join(f"`{c['id']}`" for c in f["choices"][:30]) if f.get("choices") else "—"
        who = "app khud bhejta hai (tap se)" if f.get("hidden") else "owner chunta hai"
        rows.append(f"| `{f['key']}` | {f['label']} | {KIND.get(f['kind'], f['kind'])} | {where} | {who} | {f.get('about') or ''} |")
    return rows


def list_lines(spec):
    out = []
    for f in spec["filters"]:
        if f["kind"] not in ("multi", "one") or f.get("hidden") or f.get("choices"):
            continue
        if f.get("list"):
            out.append(f"- `{f['key']}` ({f['label']}): global list `{f['list']}` — website par poori: **{f.get('web') or 'haan'}**; pipeline me poori: **haan** (50-50, search ke saath).")
        else:
            out.append(f"- `{f['key']}` ({f['label']}): report ki apni list — website par: **{f.get('web') or 'sirf woh naam jo is report me aaye hain'}**; pipeline me: **wahi naam** (`applied.choices`).")
    return out or ["- Is report me chunne wali koi list nahi."]


def report_md(spec, results):
    built = bool(spec.get("read"))
    phase = registry.PHASE.get(spec["group"], 2)
    proof = results.get(spec["id"]) or results.get(spec.get("child_of") or "") or []
    lines = [f"### {spec['name']}", "", f"`{spec['id']}` · group: {dict(registry.GROUPS)[spec['group']]} · Phase {phase} · phone: {first50.place(registry.REPORTS, spec['id'])}" + (f" · level of `{spec['child_of']}`" if spec.get("child_of") else ""), "",
             f"1. **Naam:** {spec['name']}",
             f"2. **Pata:** website par: {spec['website']}. Pipeline: `GET {DOOR}/reports/{spec['id']}`"
             + (f" (pehla panna) aur book ke liye `{DOOR}/universal/...` (dekho `01-PIPELINE.md`)" if spec.get("door") == "universal" else "")
             + ". Website ka apna address (jahan se number aata hai): "
             + ", ".join(f"`{s}`" for s in spec.get("source") or []) + "."
             + (f" Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET {DOOR}/reports/{spec['id']}/files/excel` / `.../files/pdf`." if spec.get("files") else ""),
             f"3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **{'bani hai' if built else 'abhi baaki'}**.",
             f"4. **Matlab:** {spec['meaning']}", f"5. **Iraada:** {spec['intent']}", "6. **Filters:**", "",
             "   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |", "   |---|---|---|---|---|---|", *[f"   {r}" for r in filter_rows(spec)], "",
             f"7. **Kya samajhna hai:** {spec['understand']}",
             f"8. **Global lists aur levels:** levels: {' → '.join(spec['levels'])}." + (f" {spec['lists_note']}" if spec.get("lists_note") else ""), *[f"   {x}" for x in list_lines(spec)]]
    if proof:
        day = proof[0][3] if len(proof[0]) > 3 else results.get("_day", "")   # a v4 register keeps the day of its own check
        lines.append("9. **Number ka milaan:** " + "; ".join(f"{x[0]}: {x[1]}/{x[2]} check OK" for x in proof) + f" ({day}). Poora saboot: `04-MILAAN.md`.")
    else:
        lines.append("9. **Number ka milaan:** " + ("is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`)." if built else "pipeline banne par."))
    lines += [f"10. **Error check:** {spec['errors']} Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur \"Try again\" dikhata hai, koi number nahi.", ""]
    return lines


def reports_md(results):
    built = [s for s in registry.REPORTS.values() if s.get("read")]
    lines = ["# 02 — Poori report list (har report ke 10 point)", "",
             f"> Yeh file `backend/tools/owner_app_guide.py` se banti hai, pipeline ki apni report list se. Haath se mat badlo. Pipeline `{PIPELINE}` · guide {GUIDE_VERSION} · {today()}.", "",
             f"Kul {len(registry.REPORTS)} report / level: {len(built)} ki pipeline bani hai, {len(registry.REPORTS) - len(built)} abhi baaki.", "", "## Suchi", "",
             "| Group | Report | id | Phase | Pipeline | Phone (5.2: pehli 50 + Naye 25, `REPORTS-50.md`) |", "|---|---|---|---|---|---|"]
    lines[-3:-3] = home_md()
    for key, name in registry.GROUPS:
        for spec in registry.REPORTS.values():
            if spec["group"] == key:
                lines.append(f"| {name} | {spec['name']} | `{spec['id']}` | {registry.PHASE.get(key, 2)} | {'bani hai' if spec.get('read') else 'abhi baaki'} | {first50.place(registry.REPORTS, spec['id'])} |")
    lines.append("")
    for key, name in registry.GROUPS:
        specs = [s for s in registry.REPORTS.values() if s["group"] == key]
        if specs:
            lines += [f"## {name}", ""]
            for spec in specs:
                lines += report_md(spec, results)
    return "\n".join(lines) + "\n"


def home_md():
    """Pipeline v4: the app's Home = these 35 lines in this order (GET /catalog → `home`); every other report under "Aur reports" (`more`)."""
    out = ["## Home (app ka pehla report parda)", "", f"`GET {DOOR}/catalog` ka `home`: {len(home.ON_HOME)} report, 4 group, owner ke kram me. Baaki har bani report `more`"
           " (\"Aur reports\") me. Line par `query` = report kholte waqt pehle se laga filter; `also` = usi report ka doosra button.", "",
           "| # | Group | Line | Report id | Pehla filter |", "|---:|---|---|---|---|"]
    n = 0
    for _, group, rows in home.HOME:
        for row in rows:
            n += 1
            start = ", ".join(f"`{k}={v}`" for k, v in row["query"].items()) or "—"
            extra = "".join(f" · aur: {a['name']}" for a in row["also"])
            out.append(f"| {n} | {group} | {row['name']}{extra} | `{row['report']}` | {start} |")
    naye = "; ".join(f"{name}: " + ", ".join(f"`{r}`" for r in ids) for _, name, ids in first50.NAYE)
    return [*out, "", f"5.2: `naye` = Home ka khaana \"Naye reports\" (25, upar Important = app ki 2nd story; `15-CHANGES-5.2.md`). {naye}.", ""]


FIELD_KIND = {"text": "likha hua", "money": "rupees (2 decimal tak)", "number": "number", "date": "tareekh YYYY-MM-DD", "choice": "diye gaye me se ek",
              "list": "global list se id", "option": "is form ki apni list se id", "lines": "lines (har line ek {box: value})", "flag": "haan / na (true / false)"}


def box_rows(fields, prefix=""):
    rows = []
    for f in fields:
        where = f"global list `{f['list']}`" if f.get("list") else f"`options/{f['option']}`" if f.get("option") else \
            ", ".join(f"`{c['id']}` ({c['name']})" for c in f["choices"]) if f.get("choices") else "—"
        when = f.get("when")
        rules = when if isinstance(when, list) else [when] if when else []
        shown = "; ".join(f"`{r['field']}` {'me' if 'in' in r else 'me nahi'}: {', '.join(json.dumps(x) if not isinstance(x, str) else x for x in (r.get('in') or r.get('not_in')))}" for r in rules) or "hamesha"
        many = f" (zyada se zyada {f['most']})" if f.get("most") else ""
        start = "" if f.get("default") is None else f"`{json.dumps(f['default'])}`"
        rows.append(f"| `{prefix}{f['key']}` | {f['label']} | {FIELD_KIND[f['kind']]}{many} | {'haan' if f['required'] else '—'} | {where} | {shown} | {start} | {f.get('about') or ''} |")
        if f["kind"] == "lines":
            rows += box_rows(f["columns"], f"{f['key']}[].")
    return rows


def create_md():
    lines = [f"# 07 — Create: {len(create.TYPES)} entry ke form (apne-aap banti hai)", "",
             f"> Yeh file `backend/tools/owner_app_guide.py` se banti hai, pipeline ke apne forms se. Haath se mat badlo. Pipeline `{PIPELINE}` · guide {GUIDE_VERSION} · {today()}.", "",
             "Har form ka dhaancha `GET " + DOOR + "/create/{type}` se bhi milta hai (yahi boxes). Kaam ka tareeka, Jaanch, save key, photo aur Checking: `01-PIPELINE.md` §11-13"
             " aur `05-APP-RULES.md` §8.", "", "| type | naam | website ka form | website ka save address | haq (website wala) | photo module |", "|---|---|---|---|---|---|"]
    rights = lambda f: " + ".join(f"`{r}`" for r in (f["right"] if isinstance(f["right"], list) else [f["right"]]))
    lines += [f"| `{k}` | {f['name']} | {f['website']} | `POST {f['path']}` | {rights(f)} | `{f['module']}` |" for k, f in create.TYPES.items()]
    for k, f in create.TYPES.items():
        lines += ["", f"## {f['name']} (`{k}`)", "", f.get("about") or "", "", f"- Form: `GET {DOOR}/create/{k}` · lists: " +
                  (", ".join(f"`GET {DOOR}/create/{k}/options/{n}`" for n in sorted(create.option_names(f))) or "—"),
                  f"- Jaanch: `POST {DOOR}/create/{k}/jaanch` `{{\"values\": {{...}}}}` · Save: `POST {DOOR}/create/{k}` (header `Idempotency-Key`)", "",
                  "| box | naam | kaisa | zaroori | kahan se | kab dikhe | pehle se | note |", "|---|---|---|---|---|---|---|---|", *box_rows(f["fields"])]
    return "\n".join(lines) + "\n"


def lists_md():
    lines = ["# 03 — Global lists aur \"Global list check\"", "",
             f"> Yeh file `backend/tools/owner_app_guide.py` se banti hai. Haath se mat badlo. Pipeline `{PIPELINE}` · guide {GUIDE_VERSION} · {today()}.", "",
             "## Global lists", "", f"Pata: `GET {DOOR}/lists` (suchi) aur `GET {DOOR}/lists/{{key}}?search=&limit=50&after=`.", "",
             "| key | naam | website ka apna address | extra filter |", "|---|---|---|---|"]
    for key, spec in lists.LISTS.items():
        lines.append(f"| `{key}` | {spec[0]} | `{spec[1]}` | {', '.join(f'`{x}`' for x in spec[5]) or '—'} |")
    lines += ["", "Har jawab: `items` (id, name, ...), `total`, `next` (agla panna maangne ke liye `after` me bhejo; `null` = list khatm), `limit`, `search`.",
              "Haq website jaise: jis list ka website par haq nahi, uska jawab 403. Site-limited user ko sirf apni sites.", "",
              "## Global list check (har report × har filter)", "",
              "| Report | Filter | Kaun si list | Website par poori | Pipeline me poori |", "|---|---|---|---|---|"]
    for spec in registry.REPORTS.values():
        for f in spec["filters"]:
            if f["kind"] not in ("multi", "one") or f.get("hidden") or f.get("choices"):
                continue
            state = "" if spec.get("read") else " (abhi baaki)"
            if f.get("list"):
                lines.append(f"| {spec['name']}{state} | {f['label']} | `{f['list']}` | {f.get('web') or 'haan'} | haan |")
            else:
                lines.append(f"| {spec['name']}{state} | {f['label']} | report ki apni list | {f.get('web') or 'nahi — sirf is report me aaye naam'} | website jaisa (wahi naam) |")
    lines += ["", "Jahan website ki report me koi zaroori global list filter me nahi hai, woh `06-FINDINGS.md` me likha hai. Pipeline use chupchaap nahi jodta.", "",
              "## Kis report ke filter me kaun si global list hai (website par)", "",
              "`haan` = poori list filter me hai. `apni list` = sirf woh naam jo us report me aaye hain. `adhoori` = list hai par poori nahi (wajah saath me). `nahi` = website par yeh filter hai hi nahi.", "",
              "| Report | " + " | ".join(name for name, *_ in AXES) + " |", "|---|" + "---|" * len(AXES)]
    for spec in registry.REPORTS.values():
        if not spec.get("child_of"):
            lines.append(f"| {spec['name']} | " + " | ".join(axis(spec, held, keys) for _, held, keys in AXES) + " |")
    lines.append("")
    return "\n".join(lines) + "\n"


AXES = [("Sites", ("sites", "site-cost-sites"), ("sites", "site")), ("Individual types", ("party-types",), ("party_types", "types", "type")),
        ("Individuals", ("parties",), ("parties", "party", "suppliers", "individuals", "lender")), ("Items", ("items",), ("items", "item")),
        ("Item categories", ("item-categories",), ("categories", "category"))]


def axis(spec, held, keys):
    for f in spec["filters"]:
        if f.get("hidden"):
            continue
        if f.get("list") in held:
            return "haan" if not f.get("web") or f["web"].startswith("haan") else f"adhoori: {f['web'].removeprefix('nahi — ')}"
        if not f.get("list") and f["kind"] in ("multi", "one") and f["key"] in keys:
            return "apni list"
    return "nahi"


def live(base, token_file):
    import requests
    tokens = json.loads(Path(token_file).read_text())
    session = requests.Session()

    def get(name, path, params=None):
        r = session.get(base.rstrip("/") + DOOR + path, params=params or {}, headers={"Authorization": f"Bearer {tokens[name]}"}, timeout=300)
        return r.status_code, r.json()
    results, lines = {"_day": today()}, ["# 04 — Number ka milaan (Report check)", "",
                                        f"> Yeh file `backend/tools/owner_app_guide.py --live` se banti hai: test companies me pipeline ka `GET {DOOR}/check`. {today()}.", "",
                                        "Har line me do number: pipeline wala aur website wala (ya ek level ka jod aur us ke upar wala number). Dono paisa-paisa barabar hon to OK.", ""]
    for name in tokens:
        status, body = get(name, "/check")
        if status != 200:
            lines += [f"## {name}", "", f"Check nahi chala: {status} {body.get('detail')}", ""]
            continue
        lines += [f"## Test company: {name}", "", f"Poora nateeja: **{'sab OK' if body['ok'] else 'kuch OK nahi'}**", ""]
        for report in body["reports"]:
            good = sum(1 for c in report["checks"] if c["ok"])
            results.setdefault(report["report"]["id"], []).append((name, good, len(report["checks"])))
            lines += [f"### {report['report']['name']} (`{report['report']['id']}`) — khuli: {'haan' if report['opens'] else 'nahi'}"
                      + (f" — {report['error']}" if report.get("error") else ""), "", "| Jaanch | Pehla number | Doosra number | Nateeja |", "|---|---:|---:|---|"]
            lines += [f"| {c['name']} | {c['left']} | {c['right']} | {'OK' if c['ok'] else '**FARQ**'} |" for c in report["checks"]]
            lines.append("")
    lines += universal_proof()
    (OUT / "04-MILAAN.md").write_text(clean("\n".join(lines)) + "\n")
    first = next(iter(tokens))
    universal_samples(base, tokens[first])
    for report_id, params in SAMPLES:
        status, body = get(first, f"/reports/{report_id}", params)
        if status == 200:
            (OUT / "samples" / f"{report_id}.json").write_text(clean(json.dumps(trim(body), indent=1, ensure_ascii=False)) + "\n")
    for path, name in (("/catalog", "catalog"), ("/lists/sites", "list-sites"), ("/version", "version"), ("/check/total-party-dues", "check-total-party-dues")):
        status, body = get(first, path)
        if status == 200:
            (OUT / "samples" / f"{name}.json").write_text(clean(json.dumps(trim(body), indent=1, ensure_ascii=False)) + "\n")
    (OUT / "samples" / "check-results.json").write_text(json.dumps(results, indent=1) + "\n")
    return results


def clean(text):
    """No phone number, IP address or PAN ever reaches the guide, even a test company's."""
    for pattern, word in SCRUB:
        text = pattern.sub(word, text)
    return text


def universal_proof():
    """The Universal Report certification (every chapter and page of a book, and every filter, against the website's own answer): kept in samples/universal-proof.json."""
    saved = OUT / "samples" / "universal-proof.json"
    if not saved.exists():
        return []
    proof = json.loads(saved.read_text())
    lines = ["## Universal Report — book-by-book milaan", "",
             ("Universal Report website ka apna book-maker hai; pipeline use bina chhue paas karta hai. Saboot: ek hi book ke har chapter aur har page ka jawab pipeline se aur website se "
              "alag-alag maanga gaya aur dono akshar-akshar barabar nikle; PDF aur Excel ki file byte-byte wahi."), "",
             "| Test company | Book | Chapters | Pages padhe | Farq | PDF (pages · bytes · website jaisi) | Excel (bytes · website jaisi) |", "|---|---|---:|---:|---:|---|---|"]
    for k in proof["books"]:
        pdf, xlsx = k.get("pdf") or {}, k.get("xlsx") or {}
        lines.append(f"| {k['company']} | {k['book']} | {k['chapters']} | {k['pages']} | {k['differences']} | {pdf.get('pages')} · {pdf.get('bytes')} · {'haan' if pdf.get('same') else 'NAHI'} "
                     f"| {xlsx.get('bytes')} · {'haan' if xlsx.get('same') else 'NAHI'} |")
    lines += ["", "Har filter (book ke `state` ka har field) alag se: estimate website ke barabar, book ne wahi state rakha, har chapter website ke barabar.", "",
              "| Test company | Filter | Estimate = website | State wahi | Chapters | Farq |", "|---|---|---|---|---|---:|"]
    lines += [f"| {f['company']} | {f['filter']} | {'haan' if f['estimate_same'] else 'NAHI'} | {'haan' if f['state_kept'] else 'NAHI'} | {', '.join(f['chapters'])} | {f['differences']} |"
              for f in proof["filters"]]
    return [*lines, ""]


def universal_samples(base, token):
    """Real answers of the Universal Report door: options, a small book, its outline and one chapter."""
    import time

    import requests
    door, head = base.rstrip("/") + DOOR + "/universal", {"Authorization": f"Bearer {token}"}
    options = requests.get(door + "/options", headers=head, timeout=120).json()
    state = {**options["empty_state"], "sections": ["summary", "status"]}
    job = requests.post(door + "/books", json=state, headers=head, timeout=120).json()
    for _ in range(120):
        job = requests.get(f"{door}/books/{job['id']}", headers=head, timeout=120).json()
        if job.get("status") in ("done", "failed"):
            break
        time.sleep(1.5)
    answers = {"universal-options": options, "universal-book": job, "universal-estimate": requests.post(door + "/estimate", json=state, headers=head, timeout=120).json()}
    if job.get("status") == "done":
        answers["universal-outline"] = requests.get(f"{door}/books/{job['id']}/outline", headers=head, timeout=120).json()
        answers["universal-chapter-summary"] = requests.get(f"{door}/books/{job['id']}/chapters/summary", headers=head, timeout=120).json()
    for name, body in answers.items():
        (OUT / "samples" / f"{name}.json").write_text(clean(json.dumps(trim(body), indent=1, ensure_ascii=False)) + "\n")


def trim(value, keep=3):
    """A sample stays short: the first few rows of every list (a sample is for the shape, not for the data)."""
    if isinstance(value, dict):
        return {k: trim(v, keep) for k, v in value.items()}
    if isinstance(value, list):
        return [trim(v, keep) for v in value[:keep]] + ([f"... {len(value) - keep} more"] if len(value) > keep else [])
    return value


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "samples").mkdir(exist_ok=True)
    saved = OUT / "samples" / "check-results.json"
    results = live(sys.argv[2], sys.argv[3]) if len(sys.argv) > 3 and sys.argv[1] == "--live" else json.loads(saved.read_text()) if saved.exists() else {}
    (OUT / "02-REPORTS.md").write_text(reports_md(results))
    (OUT / "03-GLOBAL-LISTS.md").write_text(lists_md())
    (OUT / "07-CREATE.md").write_text(create_md())
    (OUT / "REPORTS-50.md").write_text(first50.record_md(registry.REPORTS, f"Pipeline `{PIPELINE}` · guide {GUIDE_VERSION} · {today()}"))
    print("guide written:", OUT, "| reports:", len(registry.REPORTS), "| built:", sum(1 for s in registry.REPORTS.values() if s.get("read")))


if __name__ == "__main__":
    main()
