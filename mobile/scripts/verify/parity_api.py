"""Phase 23 pockets 5, 8, 9, 10, 22 (website side, live when awake): the website's numbers agree with each other
before the app draws them. The app never calculates; this only compares numbers the website sends.
  A. /check for every company owner + ST7301 Checker / Supervisor: the website's own sums = totals list.
  B. drill: a tile that opens another report (Dikhao / drill) -> its value appears in the opened report.
  C. dikhao: a tile label shared by a report and its other views -> same value (same default params).
  D. names: catalog name = report answer name; Naye card name = catalog name (search shows the catalog name).
Every answer is recorded into .snapshot (Rec.get). usage: python3 scripts/verify/parity_api.py -> /tmp/verify/parity_api.json
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "offline-checks"))
sys.path.insert(0, os.path.dirname(__file__))
import record as R  # noqa: E402
from harness import ask  # noqa: E402

out = {"check": {}, "drill": {"asked": 0, "ok": 0, "miss": []}, "dikhao": {"pairs": 0, "same": 0, "diff": []}, "names": {"report": [], "naye": []}}


def nums(x, acc):
    if isinstance(x, bool):
        return acc
    if isinstance(x, (int, float)):
        acc.add(round(float(x), 2))
    elif isinstance(x, dict):
        for v in x.values():
            nums(v, acc)
    elif isinstance(x, list):
        for v in x:
            nums(v, acc)
    return acc


def tiles(body):
    return [i for b in (body or {}).get("blocks", []) if isinstance(b, dict) and b.get("type") == "tiles" for i in b.get("items", [])]


# A. the website's own cross-checks
for co, role in (("ST7301", "owner"), ("ST7301", "checker"), ("ST7301", "supervisor"), ("WA2606", "owner"), ("TE3200", "owner")):
    r = R.Rec(co, role)
    st, b = r.get("/check", force=True)
    r.save()
    reps = (b or {}).get("reports", []) if isinstance(b, dict) else []
    checks = [c for x in reps for c in x.get("checks", [])]
    bad = [(x["report"]["id"], c["name"], c.get("left"), c.get("right")) for x in reps for c in x.get("checks", []) if not c.get("ok")]
    out["check"][f"{co}/{role}"] = {"status": st, "ok": (b or {}).get("ok") if isinstance(b, dict) else None, "reports": len(reps), "checks": len(checks), "not_ok": bad[:20], "not_ok_n": len(bad)}
    print("check", co, role, out["check"][f"{co}/{role}"]["status"], len(reps), len(checks), "not ok", len(bad), flush=True)

r = R.Rec("ST7301", "owner")
_, cat = r.get("/catalog", force=True)
reps = R.reports(cat)
by_id = {x["id"]: x for x in reps}
tops = [x for x in reps if not x.get("level_of")]
views = {x["id"]: [v for v in (x.get("dikhao") or []) if v.get("available")] for x in tops}
asks = {x["id"]: ask(x["id"], R.default_params(r, x)) for x in tops + [v for vs in views.values() for v in vs]}
got = r.many(list(asks.values()))
body = {rid: got[p][1] if got[p][0] == 200 else None for rid, p in asks.items()}

# D. names
for rid, b in body.items():
    if b and rid in by_id and (b.get("report") or {}).get("name") != by_id[rid]["name"]:
        out["names"]["report"].append((rid, by_id[rid]["name"], (b.get("report") or {}).get("name")))
for g in (cat.get("naye") or {}).get("groups", []):
    for n in g.get("reports", []):
        c = by_id.get(n["report"])
        if not c or c["name"] != n["name"]:
            out["names"]["naye"].append((n["report"], n["name"], c and c["name"]))

# B. drill: parent tile value appears in the opened report
child = []
for rid, b in body.items():
    per = {}
    for t in tiles(b):
        o = t.get("open")
        if not o or not isinstance(t.get("value"), (int, float)) or isinstance(t.get("value"), bool) or not o.get("report"):
            continue
        if per.setdefault(o["report"], 0) >= 3:
            continue
        per[o["report"]] += 1
        child.append((rid, t["label"], round(float(t["value"]), 2), ask(o["report"], o.get("params") or {})))
cg = r.many(sorted({c[3] for c in child}))
for rid, label, v, path in child:
    st, cb = cg[path]
    out["drill"]["asked"] += 1
    if st == 200 and v in nums(cb, set()):
        out["drill"]["ok"] += 1
    else:
        out["drill"]["miss"].append((rid, label, v, path[:140], st))

# C. dikhao views: same tile label -> same value
for rid, vs in views.items():
    pt = {t["label"]: t.get("value") for t in tiles(body.get(rid))}
    for v in vs:
        for t in tiles(body.get(v["id"])):
            if t["label"] in pt:
                out["dikhao"]["pairs"] += 1
                if pt[t["label"]] == t.get("value"):
                    out["dikhao"]["same"] += 1
                else:
                    out["dikhao"]["diff"].append((rid, v["id"], t["label"], pt[t["label"]], t.get("value")))
r.save()
json.dump(out, open("/tmp/verify/parity_api.json", "w"), indent=1, ensure_ascii=False)
print("drill", out["drill"]["asked"], "ok", out["drill"]["ok"], "miss", len(out["drill"]["miss"]))
print("dikhao pairs", out["dikhao"]["pairs"], "same", out["dikhao"]["same"], "diff", len(out["dikhao"]["diff"]))
print("names report", len(out["names"]["report"]), "naye", len(out["names"]["naye"]))
