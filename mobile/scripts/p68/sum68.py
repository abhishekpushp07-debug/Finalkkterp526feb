"""Phase 68 summary of /tmp/p68/fold-*.jsonl (test-side): top fold px, lost words, wrong / missing bars.
usage: python3 scripts/p68/sum68.py [dir]"""
import glob
import json
import statistics
import sys

d = sys.argv[1] if len(sys.argv) > 1 else "/tmp/p68"
rows = [json.loads(x) for f in glob.glob(f"{d}/fold-*.jsonl") for x in open(f)]
ok = [r for r in rows if r.get("status") == 200]
px = [r["fold"]["px"] for r in ok if r.get("fold")]
over = sorted(((r["fold"]["px"], r["key"], r["fold"]["lines"]) for r in ok if r.get("fold") and r["fold"]["px"] > 60), reverse=True)
print(f"screens {len(rows)} answered {len(ok)} errors {[r['key'] for r in rows if r.get('error')]}")
print(f"fold px: max {max(px)} median {statistics.median(px)} over60 {len(over)}")
for o in over[:12]:
    print("  ", o[0], o[1], o[2][:8])
print("words", sum(r["words"] for r in ok), "lost", sum(len(r["lost"]) for r in ok), [(r["key"], r["lost"][:2]) for r in ok if r["lost"]][:6])
print("bars", sum(r["bars"] for r in ok), "wrong", sum(len(r["wrong_bars"]) for r in ok), "missing", sum(len(r["missing_bars"]) for r in ok),
      [(r["key"], r["wrong_bars"][:2], r["missing_bars"][:2]) for r in ok if r["wrong_bars"] or r["missing_bars"]][:6])
print("opened", sum(r["opened"] for r in ok))
