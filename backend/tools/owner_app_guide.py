"""Writes the generated parts of the App Agent guide (docs/owner-app) from the pipeline's own report list, so the guide can never drift from the code.

    python tools/owner_app_guide.py                      # 02-REPORTS.md and 03-GLOBAL-LISTS.md from the registry
    python tools/owner_app_guide.py --live BASE TOKENS   # also: Report check in the test companies (04-MILAAN.md) and real sample answers (samples/)

TOKENS is a JSON file {"name of the test sign-in": "token"} kept outside the repo. Nothing secret is written to the guide."""
import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from owner_app import GUIDE_VERSION, PIPELINE, lists, registry  # noqa: E402

OUT = ROOT.parent / "docs" / "owner-app"
DOOR = "/api/owner-app/v1"
KIND = {"multi": "kai chun sakte hain", "one": "ek chunna hai", "date": "tareekh (YYYY-MM-DD)", "choice": "diye gaye me se ek", "text": "likha hua", "number": "number",
        "flag": "haan / nahi (1 / 0)"}
SAMPLES = [("current-status", {}), ("current-status.entries", {"field": "bill_value", "limit": "3"}), ("total-party-dues", {}), ("total-party-dues.type", {"type": "lender"}),
           ("company-insights", {})]


def today():
    return datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%d %b %Y")


def group_name(key):
    return dict(registry.GROUPS)[key]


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
    lines = [f"### {spec['name']}", "", f"`{spec['id']}` · group: {group_name(spec['group'])} · Phase {phase}" + (f" · level of `{spec['child_of']}`" if spec.get("child_of") else ""), "",
             f"1. **Naam:** {spec['name']}",
             f"2. **Pata:** website par: {spec['website']}. Pipeline: `GET {DOOR}/reports/{spec['id']}`. Website ka apna address (jahan se number aata hai): "
             + ", ".join(f"`{s}`" for s in spec.get("source") or []) + ".",
             f"3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **{'bani hai' if built else 'abhi baaki (Phase 2)'}**.",
             f"4. **Matlab:** {spec['meaning']}", f"5. **Iraada:** {spec['intent']}", "6. **Filters:**", "",
             "   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |", "   |---|---|---|---|---|---|", *[f"   {r}" for r in filter_rows(spec)], "",
             f"7. **Kya samajhna hai:** {spec['understand']}",
             f"8. **Global lists aur levels:** levels: {' → '.join(spec['levels'])}." + (f" {spec['lists_note']}" if spec.get("lists_note") else ""), *[f"   {x}" for x in list_lines(spec)]]
    if proof:
        lines.append("9. **Number ka milaan:** " + "; ".join(f"{name}: {ok}/{total} check OK" for name, ok, total in proof) + f" ({results.get('_day', '')}). Poora saboot: `04-MILAAN.md`.")
    else:
        lines.append("9. **Number ka milaan:** " + ("is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`)." if built else "pipeline banne par."))
    lines += [f"10. **Error check:** {spec['errors']} Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur \"Try again\" dikhata hai, koi number nahi.", ""]
    return lines


def reports_md(results):
    built = [s for s in registry.REPORTS.values() if s.get("read")]
    lines = ["# 02 — Poori report list (har report ke 10 point)", "",
             f"> Yeh file `backend/tools/owner_app_guide.py` se banti hai, pipeline ki apni report list se. Haath se mat badlo. Pipeline `{PIPELINE}` · guide {GUIDE_VERSION} · {today()}.", "",
             f"Kul {len(registry.REPORTS)} report / level: {len(built)} ki pipeline bani hai, {len(registry.REPORTS) - len(built)} abhi baaki.", "", "## Suchi", "",
             "| Group | Report | id | Phase | Pipeline |", "|---|---|---|---|---|"]
    for key, name in registry.GROUPS:
        for spec in registry.REPORTS.values():
            if spec["group"] == key:
                lines.append(f"| {name} | {spec['name']} | `{spec['id']}` | {registry.PHASE.get(key, 2)} | {'bani hai' if spec.get('read') else 'abhi baaki'} |")
    lines.append("")
    for key, name in registry.GROUPS:
        specs = [s for s in registry.REPORTS.values() if s["group"] == key]
        if specs:
            lines += [f"## {name}", ""]
            for spec in specs:
                lines += report_md(spec, results)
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
    lines += ["", "Jahan website ki report me koi zaroori global list filter me nahi hai, woh `06-FINDINGS.md` me likha hai. Pipeline use chupchaap nahi jodta.", ""]
    return "\n".join(lines) + "\n"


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
    (OUT / "04-MILAAN.md").write_text("\n".join(lines) + "\n")
    first = next(iter(tokens))
    for report_id, params in SAMPLES:
        status, body = get(first, f"/reports/{report_id}", params)
        if status == 200:
            (OUT / "samples" / f"{report_id}.json").write_text(json.dumps(trim(body), indent=1, ensure_ascii=False) + "\n")
    for path, name in (("/catalog", "catalog"), ("/lists/sites", "list-sites"), ("/version", "version"), ("/check/total-party-dues", "check-total-party-dues")):
        status, body = get(first, path)
        if status == 200:
            (OUT / "samples" / f"{name}.json").write_text(json.dumps(trim(body), indent=1, ensure_ascii=False) + "\n")
    (OUT / "samples" / "check-results.json").write_text(json.dumps(results, indent=1) + "\n")
    return results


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
    print("guide written:", OUT, "| reports:", len(registry.REPORTS), "| built:", sum(1 for s in registry.REPORTS.values() if s.get("read")))


if __name__ == "__main__":
    main()
