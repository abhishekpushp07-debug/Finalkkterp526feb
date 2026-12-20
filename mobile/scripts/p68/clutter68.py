"""Phase 68 Q-1021: median clutter with the CARDS-AUDIT rule (scripts/p64/audit_md.py score()), before → after.
usage: python3 scripts/p68/clutter68.py <before-tag> <after-tag>   (audit runs in /tmp/<tag>/audit-*.jsonl)"""
import glob
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(HERE, "..", "p64", "audit_md.py")).read().split("\ndef main():")[0])  # score(), RULE


def load(tag):
    out = {}
    for f in sorted(glob.glob(f"/tmp/{tag}/audit-*.jsonl")):
        for x in open(f):
            if x.strip():
                r = json.loads(x)
                out[r["key"]] = r
    return {k: r for k, r in out.items() if r["kind"] in ("main", "view") and r.get("status") == 200}


tags = sys.argv[1:] or ["p65v3", "p68"]
runs = {t: {k: score(r.get("seen"))["n"] for k, r in load(t).items()} for t in tags}
both = set.intersection(*(set(v) for v in runs.values()))
for t, v in runs.items():
    xs = [v[k] for k in both]
    print(f"{t}: screens {len(xs)} median {statistics.median(xs):.2f} worst {max(xs):.1f}")
if len(tags) == 2:
    a, b = tags
    worse = sorted(((runs[b][k] - runs[a][k], k) for k in both), reverse=True)[:5]
    print("most raised:", [(k, round(d, 2)) for d, k in worse])
