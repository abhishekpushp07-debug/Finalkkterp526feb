#!/usr/bin/env python3
"""STEP 9 — Cold baseline measurement."""
import subprocess, time, json, statistics, os
from collections import defaultdict
from pathlib import Path
from dotenv import load_dotenv

load_dotenv('/app/frontend/.env')
API_URL = os.environ['REACT_APP_BACKEND_URL']

def get_token():
    r = subprocess.run(["curl","-s","-X","POST",f"{API_URL}/api/auth/login",
      "-H","Content-Type: application/json",
      "-d",json.dumps({"company_code":"0001","phone":"9000000001","password":"admin"})],
      capture_output=True, text=True, timeout=15)
    return json.loads(r.stdout)["token"]

def measure(token, rounds=5, label=""):
    H = f"Authorization: Bearer {token}"
    endpoints = [
        ("/api/kpi/pack", "KPI Pack"),
        ("/api/dashboard/stats", "Dashboard Stats"),
        ("/api/dashboard/analytics", "Dashboard Analytics"),
        ("/api/parties?party_type=supplier&limit=50", "Parties List"),
        ("/api/items?limit=50", "Items List"),
        ("/api/reports/dues-summary", "Dues Summary Report"),
        ("/api/checking/pending", "Checking Pending"),
    ]
    timings = defaultdict(list)
    for rnd in range(rounds):
        for path, name in endpoints:
            t0 = time.perf_counter()
            subprocess.run(["curl","-s","-H",H,f"{API_URL}{path}"], capture_output=True, timeout=15)
            ms = (time.perf_counter() - t0) * 1000
            timings[name].append(ms)
    return timings, endpoints

def pct(vals, p):
    s = sorted(vals)
    return s[min(int(len(s)*p/100), len(s)-1)]

def print_table(timings, endpoints, label):
    print(f"\n{'Endpoint':30s} | {'p50':>8s} | {'p95':>8s} | {'max':>8s} | N")
    print("-"*75)
    rows = []
    for _, name in endpoints:
        vals = timings[name]
        p50, p95, mx = pct(vals, 50), pct(vals, 95), max(vals)
        print(f"{name:30s} | {p50:>7.0f}ms | {p95:>7.0f}ms | {mx:>7.0f}ms | {len(vals)}")
        rows.append((name, p50, p95, mx, len(vals)))
    return rows

if __name__ == "__main__":
    import sys
    mode = sys.argv[1] if len(sys.argv) > 1 else "cold"
    token = get_token()
    
    if mode == "cold":
        print("=== COLD BASELINE (no warmup) ===")
        timings, endpoints = measure(token, rounds=5, label="cold")
        rows = print_table(timings, endpoints, "cold")
        
        md = ["# S9 — Before Cold p95 (No Warmup)", ""]
        md.append("**Date:** 2026-02-26  |  **Condition:** Immediately after restart")
        md.append("")
        md.append("| Endpoint | p50 (ms) | p95 (ms) | max (ms) | N |")
        md.append("|----------|----------|----------|----------|---|")
        for name, p50, p95, mx, n in rows:
            md.append(f"| `{name}` | {p50:.0f} | {p95:.0f} | {mx:.0f} | {n} |")
        Path("/app/memory/S9_before_cold_p95.md").write_text("\n".join(md))
        
        perf = subprocess.run(["grep","^PERF","/var/log/supervisor/backend.err.log"],capture_output=True,text=True).stdout.strip().split("\n")
        Path("/app/memory/S9_before_perf_logs_sample.txt").write_text("# S9 PERF Log (Cold)\n\n" + "\n".join(perf[-40:]))
        print("\nArtifacts saved")
