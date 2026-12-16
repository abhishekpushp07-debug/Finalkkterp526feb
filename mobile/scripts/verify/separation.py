"""Phase 21 pockets 1-6, 9-14 (API side): company separation ST7301 <-> WA2606 <-> TE3200. Test-side, GETs only.

Every company's Owner token (website login once each, reused from /tmp/snapshot_tokens.json) first re-reads its own
surfaces (catalog, home, version, masters, lists, checking, universal options, Home reports) and those answers give the
ids and names "seen" for that company. Then each other company's token asks every id-carrying address of that company
(checking entries, entries, reports / checks with its ids as params, masters rows). A refusal (400/403/404/422) is
expected; a 200 is a LEAK when its body holds any id or name of the asked company that is not in the address itself and
not also the asker's own. Every answer is recorded into .snapshot/<asker>/owner (offline-runnable).
usage: python3 scripts/verify/separation.py   -> /tmp/verify/sep_api.json + summary on stdout
"""
import json
import os
import re
import sys
from urllib.parse import unquote

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "offline-checks"))
import record as R  # noqa: E402

CO = ["ST7301", "WA2606", "TE3200"]
UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
OWN = ["/catalog", "/home", "/version", "/masters", "/universal/options", "/checking/counts"]
recs = {c: R.Rec(c, "owner") for c in CO}


def bodies(rec):
    for p, a in rec.manifest["answers"].items():
        try:
            yield p, json.load(open(f"{rec.dir}/{a['file']}"))["body"]
        except Exception:  # noqa: BLE001
            continue


def names(body, out):
    if isinstance(body, dict):
        for k, v in body.items():
            if k == "name" and isinstance(v, str) and len(v.strip()) >= 6:
                out.add(v.strip())
            names(v, out)
    elif isinstance(body, list):
        for v in body:
            names(v, out)


# Pockets 1-3: each company's own surfaces, fresh
seen = {}
for c, rec in recs.items():
    own = [p for p in rec.manifest["answers"] if p.split("?")[0] in OWN or p.startswith(("/lists/", "/masters/", "/checking?")) or p.count("/") == 2 and p.startswith("/reports/") and "?" not in p]
    rec.many(sorted(set(own + OWN))[:160])
    ids, nm = set(), set()
    for p, b in bodies(rec):
        ids |= set(UUID.findall(json.dumps(b)))
        if p.startswith(("/lists/", "/masters/")):
            names(b, nm)
    seen[c] = {"ids": ids, "names": nm}
    # the id-carrying addresses of this company, taken before any other company's answers are recorded
    seen[c]["paths"] = sorted((p for p in rec.manifest["answers"] if UUID.search(p) and p.startswith(("/checking/", "/entries/", "/reports/", "/check/", "/masters/", "/lists/"))), key=lambda p: (not p.startswith(("/checking/", "/entries/", "/masters/")), p))[:260]
    print(c, "own answers", len(rec.manifest["answers"]), "ids", len(ids), "names", len(nm), flush=True)

GENERIC = set.intersection(*(seen[c]["names"] for c in CO))
out = {"pairs": {}, "leaks": []}
for a in CO:
    others = set().union(*(seen[c]["ids"] for c in CO if c != a))
    paths = [p for p in seen[a]["paths"] if set(UUID.findall(unquote(p))) & (seen[a]["ids"] - others)]
    for b in CO:
        if b == a:
            continue
        rb = recs[b]
        mine_ids = seen[b]["ids"]
        foreign_names = {n for n in seen[a]["names"] - seen[b]["names"] - GENERIC}
        res = rb.many(paths)
        tally = {}
        for p, (st, body) in res.items():
            text = json.dumps(body, ensure_ascii=False) if body is not None else ""
            asked = set(UUID.findall(unquote(p)))
            hit_ids = (set(UUID.findall(text)) & seen[a]["ids"]) - asked - mine_ids
            hit_names = [n for n in foreign_names if n in text][:3]
            kind = "refused" if st in (400, 403, 404, 422) else "leak" if st == 200 and (hit_ids or hit_names) else f"{st} no {a} data"
            tally[kind] = tally.get(kind, 0) + 1
            if kind == "leak":
                out["leaks"].append({"asker": b, "of": a, "path": p, "ids": sorted(hit_ids)[:3], "names": hit_names})
        out["pairs"][f"{b} asks {a}"] = {"asked": len(paths), **tally}
        print(f"{b} asks {a}: {len(paths)} -> {tally}", flush=True)
json.dump(out, open("/tmp/verify/sep_api.json", "w"), indent=1, ensure_ascii=False)
print("LEAKS", len(out["leaks"]))
