"""Phase 57 pocket 1 (test-side, curl, GETs only): record the next 30 reports into .snapshot/batch30/ (outside git).
For ST7301 Owner, per id of website-batch-30.md:
  default GET /reports/{id}; a 400 that names a filter → ask again with the first item of that list
  /check?report=<id>; up to 3 levels via `open`; nextPage ×2 for every paged table
  Checker + Site Supervisor forced GET (the 403 lines)
Party Transactions: default (400 "Select a party type…") + party_type + party.
usage: python3 scripts/verify/batch30.py [--force]   → .snapshot/batch30/{owner,checker,supervisor}/ + batch30/index.json
"""
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "offline-checks"))
sys.path.insert(0, os.path.dirname(__file__))
import record as R  # noqa: E402
from harness import ask, next_page, opens  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..", "..", ".snapshot", "batch30")
FORCE = "--force" in sys.argv
IDS = re.findall(r"^> \d+\. `([^`]+)`", open("/app/memory/product/website-batch-30.md").read(), re.M)
assert len(IDS) == 30, IDS
CAT55 = os.path.join(ROOT, "owner", "catalog-5.5.0.json")
VIEWS = []
if os.path.exists(CAT55):  # the 8 दिखाओ roop of the 30 (18-CHANGES-5.5 §2), recorded the same way
    _c = json.load(open(CAT55))["body"]
    VIEWS = [v["id"] for g in _c["groups"] for r in g["reports"] if r["id"] in IDS for v in (r.get("dikhao") or [])]
IDS = IDS + VIEWS
ONLY = [x for x in os.environ.get("ONLY", "").split(",") if x]


def rec(role):
    r = R.Rec("ST7301", role)
    r.dir = os.path.join(ROOT, role)
    os.makedirs(r.dir, exist_ok=True)
    mf = f"{r.dir}/manifest.json"
    r.manifest = json.load(open(mf)) if os.path.exists(mf) else {"company": "ST7301", "role": role, "answers": {}}
    return r


o, c, s = rec("owner"), rec("checker"), rec("supervisor")
index = json.load(open(os.path.join(ROOT, "index.json"))) if ONLY and os.path.exists(os.path.join(ROOT, "index.json")) else {"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "label": "fixture source: real recorded answers, test-side only", "ids": {}}
LISTS = {}


def first_of(lst):
    if lst not in LISTS:
        st, b = o.get(f"/lists/{lst}?search=&limit=50", force=FORCE)
        LISTS[lst] = (b or {}).get("items") or [] if st == 200 else []
    return LISTS[lst][0] if LISTS[lst] else None


def tables(ans):
    out = [b for b in ans.get("blocks", []) if b.get("type") == "table"]
    for e in ans.get("entities") or []:
        out += [b for b in e.get("blocks", []) if b.get("type") == "table"]
    return out


for n, rid in enumerate(IDS, 1):
    if ONLY and rid not in ONLY:
        continue
    t0 = time.time()
    st, b = o.get(ask(rid, {}), force=FORCE)
    row = {"n": n, "default": [st, (b or {}).get("detail") if isinstance(b, dict) and st != 200 else None], "asks": [ask(rid, {})]}
    params = {}
    if rid == "quick.people.transactions":
        pt = first_of("party-types")
        # 17-CHANGES-5.4 §3: either ["party_types", "parties"]
        params = {"party_types": "supplier"}
        st2, b2 = o.get(ask(rid, params), force=FORCE)
        row["party_type"] = [st2, params]
        first_of("parties")
        pa = next((x for x in LISTS["parties"] if x.get("type") == "supplier"), None) or (LISTS["parties"] or [None])[0]
        if pa:
            st3, b3 = o.get(ask(rid, {"parties": pa["id"]}), force=FORCE)
            row["party"] = [st3, {"parties": pa["id"]}, pa.get("name")]
        st, b = st2, b2
        row["asks"] += [ask(rid, params)] + ([ask(rid, {"parties": pa["id"]})] if pa else [])
    elif st == 400 and isinstance(b, dict):
        row["gate"] = b.get("detail")
    row["status"] = st
    if st == 200:
        row["blocks"] = [x.get("type") for x in b.get("blocks", [])]
        cs, cb = o.get(f"/check/{rid}" + ("?" + "&".join(f"{k}={v}" for k, v in params.items()) if params else ""), force=FORCE)
        row["check"] = [cs, (cb or {}).get("ok") if isinstance(cb, dict) else None]
        lv = []
        for tgt, p, _tid, _on in opens(b)[:40]:
            if tgt == "entry" or len(lv) >= 3 or tgt in [x[0] for x in lv]:
                continue
            ls, lb = o.get(ask(tgt, p), force=FORCE)
            lv.append((tgt, ls, ask(tgt, p)))
        row["levels"] = lv
        pages = []
        for t in tables(b):
            pg = t.get("page") or {}
            cur = dict(params)
            for _ in range(2):
                if not pg.get("more"):
                    break
                cur = {**params, **next_page(pg)}
                ps, pb = o.get(ask(rid, cur), force=FORCE)
                pages.append((ask(rid, cur), ps))
                nt = [x for x in tables(pb or {}) if (x.get("page") or {}).get("table") == pg.get("table")] if ps == 200 else []
                pg = (nt[0].get("page") or {}) if nt else {}
        row["pages"] = pages
    for who, rr in (("checker", c), ("supervisor", s)):
        fs, fb = rr.get(ask(rid, params), force=FORCE)
        row[who] = [fs, (fb or {}).get("detail") if isinstance(fb, dict) and fs != 200 else "200 answer"]
    row["seconds"] = round(time.time() - t0, 1)
    index["ids"][rid] = row
    print(n, rid, st, row.get("gate") or "", "blocks", row.get("blocks"), "check", row.get("check"), "levels", len(row.get("levels") or []), "pages", len(row.get("pages") or []), "C/S", row["checker"][0], row["supervisor"][0], row["seconds"], "s", flush=True)
    for rr in (o, c, s):
        rr.save()
    json.dump(index, open(os.path.join(ROOT, "index.json"), "w"), ensure_ascii=False, indent=1)
print("answers:", {k: len(v.manifest["answers"]) for k, v in (("owner", o), ("checker", c), ("supervisor", s))})
