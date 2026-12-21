"""Phase 84 Q-1340 (test-side): median of the vision-critique runs per screen, then the median over the 20 screens.
Runs: reports-check/light84/runs/<set>_<A|B>_<k>.json, each {"s": [[n, h, m, d, c, t, k, overall, note], ...]} for the
10 screens of grid A or B (order below). An overall of 0 / null (the critic declined the screen) is left out of that run.
usage: python3 scripts/p84/score84.py → prints per screen medians and the set medians; writes runs/scores.json
"""
import glob
import json
import statistics as st

A = "home,bill,payment,checking,all-reports,settings,plus-sheet,filter-panel,facts-sheet,keypad".split(",")
B = "bank-book,party-summary,site-performance,total-party-dues,current-status,payments-register,cash-flow,staff-salary-advance,credit-analysis,company-insights".split(",")
DIR = "/app/mobile/reports-check/light84/runs/"
RUB = ["hierarchy", "material", "depth", "colour", "typography", "consistency"]


def collect(name):
    per = {}
    for f in sorted(glob.glob(f"{DIR}{name}_*_*.json")):
        grid = A if "_A_" in f else B
        for row in json.load(open(f))["s"]:
            if row[7]:
                per.setdefault(grid[row[0] - 1], []).append(row)
    return per


def summary(per):
    out = {}
    for screen, rows in per.items():
        out[screen] = {"overall": st.median(r[7] for r in rows), "runs": len(rows)}
        out[screen].update({k: st.median(r[i + 1] for r in rows if r[i + 1]) for i, k in enumerate(RUB)})
    return out


res = {}
for name in ("before", "after"):
    s = summary(collect(name))
    res[name] = {"screens": s, "median": st.median(v["overall"] for v in s.values()) if s else None}
    print(name, "median", res[name]["median"])
    for k in A + B:
        if k in s:
            print(f"  {k:22} {s[k]['overall']:4}  ({s[k]['runs']} runs)  " + " ".join(f"{r[:4]} {s[k][r]}" for r in RUB))
json.dump(res, open(DIR + "scores.json", "w"), indent=1)
