"""Plan pocket 1 (aaj ki tasveer): server time of every screen call from a safety-net capture (read only).
Run: python3 tests/readiness/speed_baseline.py k9  ->  /app/test_reports/speed_<label>.json + /app/memory/SPEED_BASELINE.md"""
import json
import statistics
import sys
from collections import defaultdict

GROUPS = [("Dashboard / Analysis", ("/api/dashboard", "/api/simple-reports/company", "/api/kpi", "/api/insights", "/api/owner")),
          ("Reports", ("/api/reports", "/api/simple-reports", "/api/detailed-reports", "/api/universal")),
          ("Ledgers / Dues Book", ("/api/ledger", "/api/party", "/api/parties", "/api/dues", "/api/jama")),
          ("Checking / lists", ("/api/checking", "/api/verification", "/api/payments", "/api/bills", "/api/challans", "/api/govt-receipts", "/api/receipts")),
          ("CA / Tally", ("/api/ca-book", "/api/audit-book", "/api/ca-portal"))]
LIMIT = 150


def group_of(path):
    return next((name for name, prefixes in GROUPS if path.startswith(prefixes)), "Other")


def ms(row):
    runs = [x for x in (row.get("more_ms") or []) if isinstance(x, (int, float))] or [row.get("server_ms") or 0]
    return statistics.median(runs)


def p(values, q):
    values = sorted(values)
    return round(values[min(len(values) - 1, int(len(values) * q))], 1) if values else 0


def main(label):
    data = json.load(open(f"/app/test_reports/safety_net/{label}.json"))
    out, lines = {"label": label, "companies": {}}, [f"# Speed baseline ({label}, Preview, server time per call)", "",
                                                     f"Lakshya: 95% calls < {LIMIT} ms. Sirf padha gaya, kuch nahi badla.", ""]
    for code, c in data["companies"].items():
        rows = [(path, ms(r)) for path, r in c["rows"].items() if r.get("status") == 200]
        times = [t for _, t in rows]
        by = defaultdict(list)
        for path, t in rows:
            by[group_of(path)].append(t)
        slow = sorted(rows, key=lambda x: -x[1])[:25]
        out["companies"][code] = {"calls": len(rows), "p50": p(times, 0.5), "p95": p(times, 0.95), "p99": p(times, 0.99),
                                  "over_limit": sum(t > LIMIT for t in times),
                                  "groups": {g: {"calls": len(v), "p95": p(v, 0.95), "max": round(max(v), 1), "over_limit": sum(t > LIMIT for t in v)} for g, v in by.items()},
                                  "slowest": [{"path": a, "ms": round(t, 1)} for a, t in slow]}
        s = out["companies"][code]
        lines += [f"## {code}: {s['calls']} calls · p50 {s['p50']} ms · p95 {s['p95']} ms · p99 {s['p99']} ms · {s['over_limit']} calls > {LIMIT} ms", "",
                  "| Group | Calls | p95 ms | Max ms | > limit |", "|---|---|---|---|---|"]
        lines += [f"| {g} | {v['calls']} | {v['p95']} | {v['max']} | {v['over_limit']} |" for g, v in sorted(s["groups"].items())]
        lines += ["", "Slowest:", ""] + [f"- {x['ms']} ms · {x['path'][:140]}" for x in s["slowest"][:15]] + [""]
    json.dump(out, open(f"/app/test_reports/speed_{label}.json", "w"), indent=1)
    open("/app/memory/SPEED_BASELINE.md", "w").write("\n".join(lines))
    return out


if __name__ == "__main__":
    r = main(sys.argv[1])
    for code, s in r["companies"].items():
        print(code, {k: s[k] for k in ("calls", "p50", "p95", "p99", "over_limit")})
        for g, v in sorted(s["groups"].items()):
            print("   ", g, v)
        for x in s["slowest"][:12]:
            print("     ", x["ms"], x["path"][:120])
