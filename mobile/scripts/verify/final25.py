"""Phase 25: one table from the live results. Test-side only.
  app side (harness.py owner, VERIFY_QUICK=1, live)   R-1 places, R-2 values, R-3 order, R-6 scroll paging   /tmp/verify/res/<id>.json
  API side (live_record.py, live)                     R-4 filters, R-5 levels, R-6 pages, R-7 /check, R-8 files  /tmp/p25/live/<id>.json
  roles (rights_api.py, live)                         R-9 Checker + Site Supervisor (challan-only)               /tmp/verify/res/rights_*.json
  R-10 = /check lines of the report all OK (ok=True); nothing to compare = N/A
usage: python3 scripts/verify/final25.py -> REPORTS-CHECK.md "## Phase 25" + /tmp/p25/summary.json
"""
import json
import os
import re

E = os.environ.get
RES, LIVE, MD = "/tmp/verify/res", E("LIVE_DIR", "/tmp/p25/live"), "/app/mobile/REPORTS-CHECK.md"
PH, OUT = E("PHASE", "25"), E("SUMMARY", "/tmp/p25/summary.json")
top = open(E("TOP", "/tmp/p25/top.txt")).read().split()
levels = open(E("LEVELS", "/tmp/p25/levels.txt")).read().split() if E("LEVELS", "x") else []
views = open(E("VIEWS", "/tmp/p25/views.txt")).read().split()
load = lambda p: json.load(open(p)) if os.path.exists(p) else None  # noqa: E731
S = {"rows": 0, "values": 0, "differ": 0, "rows_drawn": 0, "lines": {}, "fails": [], "pending": []}


def merge6(a, b):
    v = {a, b}
    return "FAIL" if "FAIL" in v else ("PASS" if "PASS" in v else ("N/A" if v & {"N/A"} else "PENDING"))


def r9(rid):
    out, notes = [], []
    for role in ("super", "checker"):
        x = load(f"{RES}/rights_{role}_{rid}.json")
        if not x or x.get("live") != LIVE_DAY:
            return "PENDING", "not run today"
        st = x["forced"][0]
        good = (st == 200 or (st == 400 and bool(x["forced"][1]) and bool(x.get("note")))) if x["in_catalog"] else (st in (403, 404) and bool(x["forced"][1]))
        out.append(good)
        who = "Site Supervisor (challan-only)" if role == "super" else "Checker"
        if x["in_catalog"]:
            notes.append(f"{who}: in catalog, {st}" + (f" ({x['note'][:90]})" if x.get("note") else ("" if x.get("same_shape_as_owner") else ", website sends a narrower answer")))
        else:
            notes.append(f"{who}: not in catalog, forced {st} '{(x['forced'][1] or '')[:40]}'")
    return ("PASS" if all(out) else "FAIL"), "; ".join(notes)


LIVE_DAY = __import__("time").strftime("%Y-%m-%d")
lines = [f"## Phase {PH}", "", E("INTRO", "Final live pass (guide 5.4.1, ST7301 Owner, preview website):") + " app side R-1/R-2/R-3/R-6 by the harness on the live answers; R-4/R-5/R-6/R-7/R-8/R-10 API side; R-9 API side for Checker + the challan-only Site Supervisor. Kind: T = top report (75), L = level, V = दिखाओ view.", "",
         "| # | Report id | Kind | R-1 | R-2 | R-3 | R-4 | R-5 | R-6 | R-7 | R-8 | R-9 | R-10 | Notes |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
for i, rid in enumerate(top + levels + views, 1):
    kind = "T" if rid in top else ("L" if rid in levels else "V")
    a, b = load(f"{RES}/{rid}.json") or {}, load(f"{LIVE}/{rid}.json") or {}
    if a.get("at", "")[:10] != LIVE_DAY:
        a = {}
    A, B = a.get("R", {}), b.get("R", {})
    par = a.get("parity") or {}
    R = {"R-1": A.get("R-1", "PENDING"), "R-2": A.get("R-2", "PENDING"), "R-3": A.get("R-3", "PENDING"),
         "R-4": B.get("R-4", "PENDING"), "R-5": B.get("R-5", "PENDING"), "R-6": merge6(A.get("R-6", "N/A"), B.get("R-6", "N/A")) if (A or B) else "PENDING",
         "R-7": B.get("R-7", "PENDING"), "R-8": B.get("R-8", "PENDING")}
    R["R-9"], n9 = r9(rid)
    n7 = (b.get("notes") or {}).get("R-7", "")
    R["R-10"] = "PASS" if "ok=True" in n7 else ("N/A" if ("nothing to compare" in n7 or "ok=None" in n7) else ("FAIL" if n7 else "PENDING"))
    if kind == "L" and R["R-1"] == "N/A":
        pass
    S["rows"] += 1
    S["values"] += par.get("values") or 0
    S["differ"] += len(par.get("bad") or [])
    S["rows_drawn"] += par.get("rows_drawn") or 0
    for k, v in R.items():
        S["lines"].setdefault(k, {}).setdefault(v, 0)
        S["lines"][k][v] += 1
        if v == "FAIL":
            S["fails"].append((rid, k))
        if v == "PENDING":
            S["pending"].append((rid, k))
    note = [f"R-2: {par.get('values')} values, {len(par.get('bad') or [])} differ, rows {par.get('rows_drawn')}" if par else "",
            f"R-1: {(a.get('notes') or {}).get('R-1', '')[:120]}" if (a.get("notes") or {}).get("R-1") else "",
            f"API: {(b.get('notes') or {}).get('R-4', '')[:60]}; {(b.get('notes') or {}).get('R-5', '')[:50]}; {(b.get('notes') or {}).get('R-6', '')[:60]}; {n7[:50]}" if b else "",
            f"R-9: {n9[:160]}"]
    lines.append(f"| {i} | `{rid}` | {kind} | " + " | ".join(R[f"R-{k}"] for k in range(1, 11)) + " | " + "<br>".join(x.replace("|", "/") for x in note if x) + " |")
block = "\n".join(lines) + "\n"
body = open(MD, encoding="utf-8").read()
if f"## Phase {PH}\n" in body:
    pre, rest = body.split(f"## Phase {PH}\n", 1)
    post = rest.split("\n## ", 1)[1] if "\n## " in rest else ""
    body = pre.rstrip() + "\n\n" + block + (("\n## " + post) if post else "")
else:
    body = body.rstrip() + "\n\n" + block
open(MD, "w", encoding="utf-8").write(body)
json.dump(S, open(OUT, "w"), indent=1)
print(json.dumps({k: v for k, v in S.items() if k not in ("pending",)}, indent=0)[:3000])
print("pending", len(S["pending"]), S["pending"][:12])
