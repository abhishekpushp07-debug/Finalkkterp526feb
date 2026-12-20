"""Phase 77 REQ-1203..1206 (test-side, read-only, curl GETs only): every shown filter of every main report and दिखाओ view,
asked on the website with its default, one non-default value and (when that changes nothing) a second value.
A filter whose answers are identical for the default and both values is an "inert" candidate (REQ-1206).
usage: SHARD=k/N [CO=WA2606 ONLY=category-kharch] python3 scripts/p77/web77.py  → /tmp/p77/web-<CO>-<k>.jsonl
Answers are kept in /app/mobile/.snapshot/p77/<CO>/ (gitignored test data) for phone77.py to compare with.
"""
import hashlib
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "offline-checks"))
from record import API, UA, token  # noqa: E402

CO = os.environ.get("CO", "ST7301")
SHARD = [int(x) for x in os.environ.get("SHARD", "0/1").split("/")]
ONLY = [x for x in os.environ.get("ONLY", "").split(",") if x]
DIR = os.path.join(os.path.dirname(__file__), "..", "..", ".snapshot", "p77", CO)
TOK = token(CO, "owner")
# Strong values (Phase 77): the test data is mostly from December, so a date / amount / text value must cut it to show a change
TEXT = {"keyword": ["S1", "zzqx"], "q": ["S1", "zzqx"], "search": ["S1", "zzqx"], "month": ["2026-11", "2026-10"], "fy": ["2025-26", "2024-25"],
        "designation": ["Engineer", "zzqx"], "entity_type": ["bill", "payment"], "amount_min": ["10000", "10000000"],
        "amount_max": ["10000", "1"], "due_above": ["10000", "10000000"], "unpaid_days": ["30", "365"]}
TODAY, CUT, FY = "2026-12-19", "2026-12-10", "2026-04-01"


def query(params):
    """The app's own query form (src/report/useReport.ts `query`): insertion order, a multi's comma stays plain."""
    from urllib.parse import quote
    return "&".join(f"{quote(str(k), safe='')}={quote(str(v), safe='').replace('%2C', ',')}" for k, v in params.items())


def get(path):
    f = os.path.join(DIR, hashlib.sha1(path.encode()).hexdigest()[:20] + ".json")
    if os.path.exists(f):
        return json.load(open(f))
    out = subprocess.run(["curl", "-s", "-m", "90", "-A", UA, "-H", f"Authorization: Bearer {TOK}", "-w", "\n%{http_code}", API + path],
                         capture_output=True, timeout=100)
    data, _, code = out.stdout.rpartition(b"\n")
    try:
        body = json.loads(data or b"null")
    except Exception:  # noqa: BLE001
        body = {"_text": data[:300].decode("utf-8", "replace")}
    rec = {"path": path, "status": int(code or 0), "body": body}
    if rec["status"] == 401:
        raise SystemExit(f"401 at {path}: the session was signed out")
    if rec["status"] not in (0, 429, 502, 503, 504):
        json.dump(rec, open(f, "w"), ensure_ascii=False)
    return rec


def items_of(f, answer=None):
    """The filter's choices as the panel shows them: a list, else the answer's applied.choices, else the catalogue's."""
    told = (((answer or {}).get("applied") or {}).get("choices") or {}).get(f["key"]) if isinstance(answer, dict) else None
    if told and not f.get("list"):
        return [c["id"] for c in told]
    if f.get("choices"):
        return [c["id"] for c in f["choices"]]
    if f.get("list"):
        b = get(f"/lists/{f['list']}?search=&limit=50")["body"]
        return [x["id"] for x in (b or {}).get("items") or []] if isinstance(b, dict) else []
    return []


def values(f, answer, keys):
    """Up to two non-default param sets for one filter. A date goes as the period panel sends it: both ends when the
    report has both (Month / custom), else alone (As-on: only To)."""
    if f["kind"] == "flag":
        return [{f["key"]: "0" if str(f.get("default")) in ("1", "true", "True") else "1"}]
    if f["key"] == "date_from" and "date_to" in keys:
        return [{"date_from": CUT, "date_to": TODAY}, {"date_from": TODAY, "date_to": TODAY}]
    if f["key"] == "date_to" and "date_from" in keys:
        return [{"date_from": FY, "date_to": CUT}, {"date_from": FY, "date_to": "2026-04-30"}]
    if f["kind"] == "date":
        vals = [CUT, "2026-04-30"]
    elif f["kind"] in ("text", "number"):
        vals = TEXT.get(f["key"], ["1", "2"])
    else:
        vals = [str(x) for x in items_of(f, answer)]
    return [{f["key"]: v} for v in vals if v != str(f.get("default"))][:2]


def rows(rec):
    """Lines in the answer's tables (an empty answer cannot show whether a filter works)."""
    b = rec.get("body")
    return sum(len(x.get("rows") or []) for x in (b.get("blocks") or [])) if isinstance(b, dict) else 0


def gate(rep, key):
    """Choice-first reports: a required filter takes its first list item; `either` takes its first filter's first choice."""
    out = {}
    for f in rep["filters"]:
        if f["required"] and f["key"] != key:
            first = items_of(f)[:1]
            out.update({f["key"]: str(first[0])} if first else {})
    keys = rep.get("either") or []
    if keys and key not in keys:
        f = next(x for x in rep["filters"] if x["key"] == keys[0])
        first = items_of(f)[:1] or items_of(f, get(f"/reports/{rep['id']}?{keys[0]}=")["body"])[:1]
        out.update({keys[0]: str(first[0])} if first else {})
    return out


def data(rec):
    b = rec.get("body")
    return json.dumps(b.get("blocks") if isinstance(b, dict) else b, sort_keys=True, ensure_ascii=False)


def one_filter(rep, f):
    base = gate(rep, f["key"])
    dflt = get(f"/reports/{rep['id']}" + (f"?{query(base)}" if base else ""))
    keys = {x["key"] for x in rep["filters"] if not x["hidden"]}
    vals, tried = values(f, dflt.get("body"), keys), []
    for v in vals:
        p = {**base, **v}
        r = get(f"/reports/{rep['id']}?{query(p)}")
        tried.append({"value": v[f["key"]], "params": p, "status": r["status"], "same": data(r) == data(dflt), "rows": rows(r)})
        if not tried[-1]["same"]:
            break
    inert = bool(tried) and len(tried) == len(vals) and all(t["same"] and t["status"] == 200 for t in tried) and rows(dflt) > 0
    return {"report": rep["id"], "key": f["key"], "label": f["label"], "kind": f["kind"], "default": f.get("default"),
            "required": f["required"], "gate": base, "default_status": dflt["status"], "default_rows": rows(dflt), "tried": tried, "inert": inert}


def screens(cat):
    mains = [r for g in cat["groups"] for r in g["reports"] if not r.get("level_of") and r.get("available", True)]
    return [("main", r) for r in mains] + [("view", v) for r in mains for v in (r.get("dikhao") or []) if v["id"] != r["id"]]


def main():
    os.makedirs(DIR, exist_ok=True)
    os.makedirs("/tmp/p77", exist_ok=True)
    cat = get("/catalog")["body"]
    todo = [(k, r) for i, (k, r) in enumerate(screens(cat)) if i % SHARD[1] == SHARD[0] and (not ONLY or r["id"] in ONLY)]
    out = f"/tmp/p77/web-{CO}-{SHARD[0]}.jsonl"
    done = {json.loads(x)["key"] for x in open(out)} if os.path.exists(out) else set()

    def run(kr):
        kind, rep = kr
        if f"{kind}:{rep['id']}" in done:
            return None
        rows = [one_filter(rep, f) for f in rep["filters"] if not f["hidden"]]
        with open(out, "a") as fh:
            fh.write(json.dumps({"key": f"{kind}:{rep['id']}", "filters": rows}, ensure_ascii=False) + "\n")
        return rep["id"], sum(r["inert"] for r in rows), len(rows)

    with ThreadPoolExecutor(int(os.environ.get("LANES", "3"))) as ex:
        for x in ex.map(run, todo):
            print("DONE", x, flush=True)


if __name__ == "__main__":
    main()
