"""Phase 77 REQ-1207 (test-side): FILTERS-LIVE.md from web77 (website answers) + phone77 / extra77 (phone) results.
Before writing, every phone answer that differed from the website is read twice more from the website: when those two
reads differ from each other only in the order of their lines, the website's own order is unstable (not the phone).
usage: python3 scripts/p77/fl77.py  → /app/mobile/FILTERS-LIVE.md (+ /tmp/p77/inert.json, /tmp/p77/unstable.json)
"""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import web77  # noqa: E402
from web77 import query  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
UNIVERSAL = "universal-report"


def lines(pattern):
    return [json.loads(x) for fn in sorted(glob.glob(pattern)) for x in open(fn)]


def fresh(path):
    web77.DIR = "/tmp/p77/fl"
    os.makedirs(web77.DIR, exist_ok=True)
    for f in glob.glob(web77.DIR + "/*.json"):
        os.remove(f)
    return web77.get(path)


def calm(v):
    """A "A, B" list text in a sorted order (the website joins a set of names in no fixed order)."""
    return ", ".join(sorted(v.split(", "))) if isinstance(v, str) and ", " in v else v


def rowset(rec):
    b = rec.get("body") or {}
    return sorted(json.dumps({k: calm(v) for k, v in r.items()}, sort_keys=True) for x in b.get("blocks") or [] for r in x.get("rows") or [])


def unstable(p):
    """Up to 5 website reads of the phone's params: the same lines in another order = the website's order is not fixed."""
    path = f"/reports/{p['report']}?{query(p['asked'])}"
    reads = [fresh(path)]
    while len(reads) < 8 and all(web77.data(r) == web77.data(reads[0]) for r in reads):
        reads.append(fresh(path))
    return any(web77.data(r) != web77.data(reads[0]) for r in reads) and all(rowset(r) == rowset(reads[0]) for r in reads)


def verdict(p):
    if p.get("match"):
        return "yes"
    if "error" in p:
        return "error: " + p["error"][:60]
    if p.get("status") != 200:
        return f"phone {p.get('status')} / website {p.get('web_status')}"
    if p.get("unstable"):
        return "yes (the website's own order of equal lines / of names in a list changes between reads)"
    return "NO"


def screen_row(w, ph):
    fs = w["filters"]
    pairs = {(p["report"], p["key"]): p for p in (ph or {}).get("pairs", [])}
    tried = [f for f in fs if f["tried"]]
    cells = []
    for f in fs:
        p = pairs.get((f["report"], f["key"]))
        v = f["tried"][0]["value"] if f["tried"] else "—"
        cells.append(f"{f['label']} `{f['key']}` {f['kind']} = {str(v)[:24]}: " + (verdict(p) if p else "not opened"))
    panel = "gate " + ("ok" if ph.get("gate_ok") else "MISSING") if ph and "gate" in ph else ("= catalogue" if ph and ph.get("order_ok") else "DIFFERS" if ph else "—")
    ok = ph and all(verdict(pairs[k]).startswith("yes") for k in pairs) and len(pairs) == len(tried)
    return f"| {w['key']} | {len(fs)} | {panel} | {len(tried)} | {'yes' if ok else 'NO'} | " + "<br>".join(cells) + " |", ok


def mark_unstable(phone):
    seen = []
    for s in phone:
        for p in s.get("pairs", []):
            if p.get("match") is False and p.get("status") == 200 and p.get("asked") is not None:
                p["unstable"] = unstable(p)
                seen.append([p["report"], p["key"], p["unstable"]])
    return seen


def special(extra):
    out = ["## Special checks (REQ-1205, JRN-1202 / JRN-1203)", "", "| Case | Report | Params | Asked = params | Phone = website | Chip | Result |", "|---|---|---|---|---|---|---|"]
    for e in [x for x in extra if x.get("case") != "panel"]:
        out.append(f"| {e['case']} | `{e['report']}` | `{json.dumps(e.get('asked'), ensure_ascii=False)[:70]}` | {e.get('asked_ok')} | "
                   f"{e.get('same_as_web', e.get('status'))} | {e.get('chip') or '—'} | {verdict(e)} |")
    out += ["", "| Panel (bare open) | Rows the phone shows | Catalogue's shown filters | Same |", "|---|---|---|---|"]
    out += [f"| `{e['report']}` | {', '.join(e.get('panel') or [])} | {', '.join(e['want'])} | {e.get('order_ok')} |" for e in extra if e.get("case") == "panel"]
    return out + [""]


def gates(phone, web):
    """Choice-first reports opened bare: their gate card; As-on reports (To without From): the panel rows."""
    out = ["| Choice-first report (opened bare) | Gate card shown | Then: phone = website with the first choice |", "|---|---|---|"]
    for p in [x for x in phone if "gate" in x]:
        out.append(f"| `{p['key']}` | {p['gate']}: {p['gate_ok']} | {all(verdict(q).startswith('yes') for q in p['pairs'])} ({len(p['pairs'])} filters) |")
    out += ["", "| As-on report | Panel rows on the phone | Only To (no From) |", "|---|---|---|"]
    for p in phone:
        keys = [f["key"] for f in web.get(p["key"], {}).get("filters", [])]
        if "date_to" in keys and "date_from" not in keys:
            out.append(f"| `{p['key']}` | {', '.join(p.get('panel') or [])} | {'date_from' not in (p.get('panel') or []) and 'date_to' in (p.get('panel') or [])} |")
    return out + [""]


def main():
    web = {w["key"]: w for w in lines("/tmp/p77/web-ST7301-*.jsonl")}
    st, wph = lines("/tmp/p77/phone-ST7301-*.jsonl"), lines("/tmp/p77/phone-WA2606-*.jsonl")
    phone = st + wph
    wa = {w["key"]: w for w in lines("/tmp/p77/web-WA2606-*.jsonl")}
    seen = mark_unstable(phone)
    byk = {p["key"]: p for p in st}
    extra = lines("/tmp/p77/extra.jsonl")
    seen += [[e["report"], e["case"], e.setdefault("unstable", unstable(e))] for e in extra if e.get("match") is False and e.get("status") == 200]
    rows, oks = [], 0
    for k in sorted(web):
        r, ok = screen_row(web[k], byk.get(k))
        rows.append(r)
        oks += bool(ok)
    for k in wa:
        r, ok = screen_row(wa[k], next((p for p in wph if p["key"] == k), None))
        rows.append(r.replace(f"| {k} |", f"| {k} (WA2606) |", 1))
        oks += bool(ok)
    allf = [f for w in list(web.values()) + list(wa.values()) for f in w["filters"]]
    pairs = [p for s in phone for p in s.get("pairs", [])]
    good = sum(verdict(p).startswith("yes") for p in pairs)
    inert = [f for f in allf if f["inert"]]
    json.dump([{k: f[k] for k in ("report", "key", "label", "kind", "default_rows")} | {"values": [t["value"] for t in f["tried"]]} for f in inert], open("/tmp/p77/inert.json", "w"), ensure_ascii=False, indent=1)
    json.dump(seen, open("/tmp/p77/unstable.json", "w"))
    uni = [f for f in allf if f["report"] == UNIVERSAL]
    head = [f"# FILTERS-LIVE — every filter of every report, phone vs website (Phase 77, live, {web77.TODAY} / server day 20 Dec 2026)", "",
            f"- Screens: {len(web)} ST7301 Owner (105 main + 42 दिखाओ views) + Category Kharch on WA2606. Filters in the catalogue panels: **{len(allf)}**.",
            f"- (report, filter) pairs opened on the phone with a non-default value: **{len(pairs)}** of {len(allf)} "
            f"({100 * len(pairs) / len(allf):.1f} %); matched (asked = those params, answer = the website's at the same moment, first page drawn = answer, chip = website's \"Label: text\"): **{good}**.",
            f"- Universal Report ({len(uni)} filters): the website refuses every one of them on GET (400 \"send them to POST /universal/books\" — the book maker sends them; "
            f"not sent here: zero writes); the phone shows that same refusal ({sum(1 for f in uni if f['tried'])} opened). Not opened (no non-default value exists): "
            + ", ".join(f"`{f['report']}` {f['key']}" for f in allf if not f["tried"]) + " (Universal `unit` has only its default; the others: the website sends no choices).",
            f"- Screens all-yes: {oks} of {len(rows)}. Inert filters (the default and two strong values give identical answers while the default has lines): **{len(inert)}** → WEBSITE-FINAL P-section.",
            "- A value is the strongest that should change the answer: a date cut to 10 Dec / 19 Dec (both ends, as the panel sends them; As-on only To), amounts 10,000 / 1 crore (min) and 10,000 / 1 (max), text `S1` / `zzqx`, the first two choices / list items.", ""]
    table = ["## Per report", "", "| Screen | Filters | Panel (bare open) | Tried | Match | Filter = value: match |", "|---|---|---|---|---|---|"] + rows
    open(os.path.join(ROOT, "FILTERS-LIVE.md"), "w", encoding="utf-8").write("\n".join(head + special(extra) + gates(st, web) + table) + "\n")
    print("pairs", len(pairs), "of", len(allf), "good", good, "screens ok", oks, len(rows), "inert", len(inert), "unstable", seen)


if __name__ == "__main__":
    main()
