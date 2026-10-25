#!/usr/bin/env python3
"""
STEP 8E — Cold + Warm Flood Isolation Test
Proves ERP stays fast even during app-api flood.
"""
import subprocess, time, json, statistics, sys, os

ERP_URL = "http://localhost:8001"
APP_URL = "http://localhost:8002"

def get_token(url):
    """Login and get auth token."""
    r = subprocess.run(
        ["curl", "-s", "-X", "POST", f"{url}/api/auth/login",
         "-H", "Content-Type: application/json",
         "-d", json.dumps({"company_code": "0001", "phone": "9000000001", "password": "admin"})],
        capture_output=True, text=True, timeout=15
    )
    return json.loads(r.stdout)["token"]

def measure_erp_p95(token, label="", rounds=5):
    """Measure ERP p95 for 3 key endpoints."""
    endpoints = [
        "/api/dashboard/stats",
        "/api/kpi/pack",
        "/api/checking/pending",
    ]
    timings = {ep: [] for ep in endpoints}
    
    for _ in range(rounds):
        for ep in endpoints:
            t0 = time.perf_counter()
            subprocess.run(
                ["curl", "-s", "-H", f"Authorization: Bearer {token}", f"{ERP_URL}{ep}"],
                capture_output=True, timeout=10
            )
            ms = (time.perf_counter() - t0) * 1000
            timings[ep].append(ms)
    
    results = {}
    for ep, vals in timings.items():
        vals.sort()
        p95_idx = min(int(len(vals) * 0.95), len(vals) - 1)
        results[ep] = {
            "p50": vals[len(vals) // 2],
            "p95": vals[p95_idx],
            "max": vals[-1],
            "n": len(vals)
        }
    return results

def run_app_flood(token, duration_sec=10, concurrency=10):
    """Flood app-api with heavy requests for specified duration."""
    import threading
    stop = threading.Event()
    count = [0]
    
    def _worker():
        endpoints = [
            "/api/reports/dues-summary",
            "/api/dashboard/analytics",
            "/api/checking/pending",
            "/api/outstanding/payables",
        ]
        while not stop.is_set():
            for ep in endpoints:
                if stop.is_set():
                    break
                try:
                    subprocess.run(
                        ["curl", "-s", "-H", f"Authorization: Bearer {token}", f"{APP_URL}{ep}"],
                        capture_output=True, timeout=10
                    )
                    count[0] += 1
                except Exception:
                    pass
    
    threads = [threading.Thread(target=_worker, daemon=True) for _ in range(concurrency)]
    for t in threads:
        t.start()
    time.sleep(duration_sec)
    stop.set()
    for t in threads:
        t.join(timeout=2)
    return count[0]

def main():
    test_type = sys.argv[1] if len(sys.argv) > 1 else "both"
    
    erp_token = get_token(ERP_URL)
    app_token = get_token(APP_URL)
    
    results = {}
    
    if test_type in ("cold", "both"):
        print("=" * 60)
        print("COLD TEST — Measuring immediately after restart")
        print("=" * 60)
        
        # ERP baseline (no flood)
        print("\n1. ERP p95 baseline (no flood)...")
        baseline = measure_erp_p95(erp_token, "cold_baseline", rounds=5)
        results["cold_baseline"] = baseline
        for ep, v in baseline.items():
            print(f"   {ep}: p50={v['p50']:.0f}ms p95={v['p95']:.0f}ms")
        
        # ERP during app flood
        print(f"\n2. Starting app-api flood (10 threads, 10s)...")
        import threading
        flood_count = [0]
        erp_during = {}
        
        def _flood():
            flood_count[0] = run_app_flood(app_token, duration_sec=12, concurrency=10)
        
        flood_thread = threading.Thread(target=_flood, daemon=True)
        flood_thread.start()
        time.sleep(2)  # Let flood stabilize
        
        print("3. Measuring ERP p95 during flood...")
        erp_during = measure_erp_p95(erp_token, "cold_during_flood", rounds=5)
        results["cold_during_flood"] = erp_during
        for ep, v in erp_during.items():
            print(f"   {ep}: p50={v['p50']:.0f}ms p95={v['p95']:.0f}ms")
        
        flood_thread.join(timeout=15)
        print(f"   App flood completed: {flood_count[0]} requests sent")
        results["cold_flood_count"] = flood_count[0]
    
    if test_type in ("warm", "both"):
        print("\n" + "=" * 60)
        print("WARM TEST — After warmup")
        print("=" * 60)
        
        # Warmup
        print("\n1. Warming up ERP + app-api...")
        for _ in range(3):
            measure_erp_p95(erp_token, rounds=2)
        
        # ERP baseline (warm, no flood)
        print("2. ERP p95 baseline (warm, no flood)...")
        baseline_warm = measure_erp_p95(erp_token, "warm_baseline", rounds=5)
        results["warm_baseline"] = baseline_warm
        for ep, v in baseline_warm.items():
            print(f"   {ep}: p50={v['p50']:.0f}ms p95={v['p95']:.0f}ms")
        
        # ERP during warm flood
        print(f"\n3. Starting app-api flood (10 threads, 10s)...")
        import threading
        flood_count2 = [0]
        
        def _flood2():
            flood_count2[0] = run_app_flood(app_token, duration_sec=12, concurrency=10)
        
        flood_thread2 = threading.Thread(target=_flood2, daemon=True)
        flood_thread2.start()
        time.sleep(2)
        
        print("4. Measuring ERP p95 during flood...")
        erp_during_warm = measure_erp_p95(erp_token, "warm_during_flood", rounds=5)
        results["warm_during_flood"] = erp_during_warm
        for ep, v in erp_during_warm.items():
            print(f"   {ep}: p50={v['p50']:.0f}ms p95={v['p95']:.0f}ms")
        
        flood_thread2.join(timeout=15)
        print(f"   App flood completed: {flood_count2[0]} requests sent")
        results["warm_flood_count"] = flood_count2[0]
    
    # Write results
    with open("/tmp/s8e_results.json", "w") as f:
        json.dump(results, f, indent=2)
    print(f"\nResults saved to /tmp/s8e_results.json")
    return results

if __name__ == "__main__":
    main()
