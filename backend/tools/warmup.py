#!/usr/bin/env python3
"""
STEP 9 — Safe Post-Deploy Warmup Script
READ-ONLY: Only GETs. No side effects. No admin/seed endpoints.
Order: erp-api first (priority), then app-api.
Idempotent. Safe to re-run.
"""
import subprocess, time, json, sys, os, logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s [WARMUP] %(message)s")
log = logging.getLogger("warmup")

ERP_URL = os.environ.get("ERP_API_URL", "http://localhost:8001")
APP_URL = os.environ.get("APP_API_URL", "http://localhost:8002")
WARMUP_TIMEOUT = int(os.environ.get("WARMUP_TIMEOUT", "60"))
READINESS_FILE = "/tmp/erp_api_ready"

# Key endpoints to warm (read-only GETs only)
WARMUP_ENDPOINTS = [
    "/api/health",
    "/api/kpi/pack",
    "/api/dashboard/stats",
    "/api/dashboard/analytics",
    "/api/dashboard/recent-activity?limit=5",
    "/api/parties?party_type=supplier&limit=20",
    "/api/items?limit=20",
    "/api/reports/dues-summary",
    "/api/checking/pending",
    "/api/masters/units",
    "/api/masters/item-categories",
    "/api/masters/expense-categories",
    "/api/outstanding/payables",
    "/api/bank-accounts",
    "/api/designations",
    "/api/users?status=active",
    "/api/inventory/stock",
    "/api/challans?limit=10",
    "/api/bills?limit=10",
    "/api/payments?limit=10",
]

def _login(base_url):
    """Login and get auth token."""
    try:
        r = subprocess.run(
            ["curl", "-s", "--connect-timeout", "5", "-X", "POST",
             f"{base_url}/api/auth/login",
             "-H", "Content-Type: application/json",
             "-d", json.dumps({"company_code": "0001", "phone": "9000000001", "password": "admin"})],
            capture_output=True, text=True, timeout=10
        )
        return json.loads(r.stdout).get("token")
    except Exception as e:
        log.error(f"Login failed on {base_url}: {e}")
        return None

def _warm_service(base_url, name, token):
    """Warm a single service by hitting all key endpoints."""
    log.info(f"Warming {name} ({base_url})...")
    t0 = time.perf_counter()
    passed = 0
    failed = 0
    
    for ep in WARMUP_ENDPOINTS:
        try:
            cmd = ["curl", "-s", "--connect-timeout", "5",
                   "-H", f"Authorization: Bearer {token}",
                   "-o", "/dev/null", "-w", "%{http_code}",
                   f"{base_url}{ep}"]
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            code = r.stdout.strip()
            if code in ("200", "403"):  # 403 = ERP-only on app-api, expected
                passed += 1
            else:
                failed += 1
                log.warning(f"  {ep} -> {code}")
        except Exception as e:
            failed += 1
            log.warning(f"  {ep} -> TIMEOUT/ERROR: {e}")
    
    elapsed = (time.perf_counter() - t0) * 1000
    log.info(f"{name} warmup done: {passed}/{passed+failed} OK in {elapsed:.0f}ms")
    return passed, failed

def _wait_for_health(base_url, name, max_wait=30):
    """Wait for service health endpoint to respond."""
    for i in range(max_wait):
        try:
            r = subprocess.run(
                ["curl", "-s", "--connect-timeout", "2", f"{base_url}/api/health"],
                capture_output=True, text=True, timeout=5
            )
            if "healthy" in r.stdout:
                return True
        except Exception:
            pass
        time.sleep(1)
    log.error(f"{name} health check failed after {max_wait}s")
    return False

def main():
    overall_start = time.perf_counter()
    results = {"erp": {}, "app": {}}
    
    # Remove stale readiness file
    try: os.unlink(READINESS_FILE)
    except FileNotFoundError: pass
    
    # Phase 1: Wait for erp-api health
    log.info("Phase 1: Waiting for erp-api health...")
    if not _wait_for_health(ERP_URL, "erp-api"):
        log.error("ABORT: erp-api not healthy")
        sys.exit(1)
    
    # Phase 2: Login + warm erp-api
    log.info("Phase 2: Warming erp-api (PRIORITY)...")
    token = _login(ERP_URL)
    if not token:
        log.error("ABORT: login failed")
        sys.exit(1)
    
    erp_passed, erp_failed = _warm_service(ERP_URL, "erp-api", token)
    results["erp"] = {"passed": erp_passed, "failed": erp_failed}
    
    # Phase 3: Mark erp-api ready
    with open(READINESS_FILE, "w") as f:
        f.write(f"ready={time.time()}\n")
    log.info(f"erp-api READY (readiness file: {READINESS_FILE})")
    
    # Phase 4: Wait for app-api health + warm
    log.info("Phase 4: Warming app-api (non-priority)...")
    if _wait_for_health(APP_URL, "app-api", max_wait=15):
        app_token = _login(APP_URL)
        if app_token:
            app_passed, app_failed = _warm_service(APP_URL, "app-api", app_token)
            results["app"] = {"passed": app_passed, "failed": app_failed}
        else:
            log.warning("app-api login failed, skipping warmup")
    else:
        log.warning("app-api not healthy, skipping warmup")
    
    total_ms = (time.perf_counter() - overall_start) * 1000
    log.info(f"Warmup complete in {total_ms:.0f}ms")
    log.info(f"  erp-api: {results['erp'].get('passed',0)}/{results['erp'].get('passed',0)+results['erp'].get('failed',0)} OK")
    log.info(f"  app-api: {results['app'].get('passed',0)}/{results['app'].get('passed',0)+results['app'].get('failed',0)} OK")
    
    # Write log
    with open("/app/memory/S9_warmup_run_log.txt", "w") as f:
        f.write(f"Warmup completed at {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Total time: {total_ms:.0f}ms\n")
        f.write(f"erp-api: {results['erp'].get('passed',0)} passed, {results['erp'].get('failed',0)} failed\n")
        f.write(f"app-api: {results['app'].get('passed',0)} passed, {results['app'].get('failed',0)} failed\n")
        f.write(f"Readiness: {READINESS_FILE}\n")
    
    return 0 if erp_failed == 0 else 1

if __name__ == "__main__":
    sys.exit(main())
