"""Phase 20 levels sweep: every report id in the recorded ST7301 catalogs + every id reached through `open` in the recorded
answers, against the REPORTS-CHECK.md rows of Phases 11-20 and the Phase 11-20 tables of verify/pockets.md."""
import glob
import json
import os
import re
import sys
from collections import defaultdict

sys.path.insert(0, "/app/mobile/scripts/verify")
from harness import opens  # noqa: E402

SNAP = "/app/mobile/.snapshot/ST7301"
cat_ids = defaultdict(set)  # id -> roles
level_of = {}
for role in ("owner", "checker", "supervisor"):
    f = f"{SNAP}/{role}/catalog.json"
    if not os.path.exists(f):
        continue
    cat = json.load(open(f))["body"]
    for g in cat.get("groups", []):
        for r in g.get("reports", []):
            cat_ids[r["id"]].add(role)
            if r.get("level_of"):
                level_of[r["id"]] = r["level_of"]
reached = defaultdict(set)  # target id -> parents seen opening it
for role in ("owner", "checker", "supervisor"):
    d = f"{SNAP}/{role}"
    man = json.load(open(f"{d}/manifest.json"))["answers"]
    for p, v in man.items():
        if not p.startswith("/reports/") or v["status"] != 200:
            continue
        body = json.load(open(f"{d}/{v['file']}"))["body"]
        src = p.split("/reports/", 1)[1].split("?")[0]
        for t, *_ in opens(body):
            if t != "entry":
                reached[t].add(src)
md = open("/app/mobile/REPORTS-CHECK.md").read()
rows = {}
for n in range(11, 21):
    if f"## Phase {n}\n" not in md:
        continue
    sec = md.split(f"## Phase {n}\n", 1)[1].split("\n## ", 1)[0]
    for line in sec.splitlines():
        m = re.match(r"^\| \d+ \| `([^`]+)` \|", line)
        if m:
            rows[m[1]] = n
pk = open("/app/memory/product/verify/pockets.md").read()
planned = {}
for m in re.finditer(r"^## Phase (\d+)\n(.*?)(?=^## |\Z)", pk, re.M | re.S):
    for r in re.findall(r"^\| \d+ \| `([^`]+)` \|", m[2], re.M):
        planned.setdefault(r, int(m[1]))
all_ids = set(cat_ids) | set(reached)
covered = sorted(i for i in all_ids if i in rows)
why = defaultdict(list)
for i in sorted(all_ids - set(covered)):
    if i in planned and planned[i] > 20:
        why[f"planned for Phase {planned[i]} (after 20)"].append(i)
    elif i in planned:
        why[f"in the Phase {planned[i]} table but no row"].append(i)
    elif i not in cat_ids:
        why["reached only through open, not in any catalog and not in the plan"].append(i)
    elif cat_ids[i] - {"owner"} and "owner" not in cat_ids[i]:
        why["only in a Checker / Supervisor catalog, not in the plan"].append(i)
    else:
        why["in the Owner catalog, not in the Phase 11-20 plan"].append(i)
out = {"catalog_ids": len(cat_ids), "level_ids_reached": len(reached), "levels_not_in_catalog": sorted(set(reached) - set(cat_ids)),
       "all_ids": len(all_ids), "covered": len(covered), "not_covered": {k: v for k, v in why.items()}}
json.dump(out, open("/tmp/verify/sweep.json", "w"), indent=1)
print(json.dumps({k: (v if not isinstance(v, dict) else {kk: len(vv) for kk, vv in v.items()}) for k, v in out.items() if k != "levels_not_in_catalog"}))
print("levels not in catalog", len(out["levels_not_in_catalog"]), out["levels_not_in_catalog"][:15])
