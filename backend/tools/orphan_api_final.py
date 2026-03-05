"""
Orphan API Audit — Final Categorized Analysis
==============================================
Analyzes 624 backend endpoints for frontend usage.

Run: cd /app/backend && python tools/orphan_api_final.py
"""
import subprocess
import json
import re
from collections import defaultdict


def get_backend_routes():
    r = subprocess.run(["python3", "-c", """
import sys; sys.path.insert(0, '.')
from server import app
for route in app.routes:
    if hasattr(route, 'methods') and hasattr(route, 'path'):
        for m in route.methods:
            if m in ('GET','POST','PUT','DELETE','PATCH'):
                print(f'{m} {route.path}')
"""], capture_output=True, text=True, cwd="/app/backend")
    return set(r.stdout.strip().split("\n"))


def get_frontend_calls():
    r = subprocess.run(["grep", "-rhoP", r"(get|post|put|delete|patch)\(['\"\`]([^'\"\`]+)",
                        "--include=*.js", "--include=*.jsx", "/app/frontend/src"],
                       capture_output=True, text=True)
    calls = set()
    for line in r.stdout.strip().split("\n"):
        m = re.match(r'(get|post|put|delete|patch)\([\'"`](.+)', line)
        if not m: continue
        method, path = m.group(1).upper(), m.group(2).rstrip("'\"` ")
        path = re.sub(r'\$\{API\}', '/api', path)
        path = re.sub(r'\$\{BACKEND_URL\}', '', path)
        path = re.sub(r'\$\{MASTERS_API\}', '/api/masters', path)
        path = path.split("?")[0]
        path = re.sub(r'/\$\{[^}]+\}', '/{param}', path).rstrip("/")
        if path.startswith("/api/"):
            calls.add(f"{method} {path}")
    return calls


def run():
    backend = get_backend_routes()
    frontend = get_frontend_calls()

    # Normalize frontend for matching
    frontend_bases = set()
    for fc in frontend:
        method, path = fc.split(" ", 1)
        base = re.sub(r'/\{param\}.*', '', path)
        frontend_bases.add(f"{method} {base}")
        frontend_bases.add(fc)

    # Classify each backend route
    categories = {
        "USED": [],           # Directly called by frontend
        "CATALOG_DYNAMIC": [],# Called via catalog/endpoint pattern (reports)
        "CRUD_PARAM": [],     # CRUD on entities with {id} params
        "FASTAPI_BUILTIN": [],# /docs, /openapi.json, /redoc
        "K8S_HEALTH": [],     # /livez, /readyz, /health
        "ADMIN_OPS": [],      # Admin/internal operations
        "SAFE_TO_REMOVE": [], # Truly unused, can be deleted
    }

    # Report catalog endpoints (called dynamically)
    catalog_prefixes = [
        "/api/reports/", "/api/simple-reports/", "/api/expense-reports/",
        "/api/inventory-report/", "/api/salary-report/", "/api/detailed-report/",
        "/api/fd-bg-report/", "/api/site-transfer-reports/",
        "/api/p2-reports/", "/api/roznamcha-reports/", "/api/wp-reports/",
        "/api/salary-v2/reports/", "/api/salary-v2/ctc-reports/",
        "/api/site-transfers/accounting/", "/api/other-income/reports/",
        "/api/ceo-report/", "/api/company-report/",
    ]

    admin_prefixes = [
        "/api/admin/", "/api/cache/", "/api/seed", "/api/debug",
        "/api/payment-types/seed", "/api/metrics", "/api/service-info",
    ]

    k8s_paths = ["/api/health", "/api/livez", "/api/readyz"]
    fastapi_paths = ["/docs", "/openapi.json", "/redoc"]

    for route in sorted(backend):
        method, path = route.split(" ", 1)
        norm_base = re.sub(r'/\{[^}]+\}.*', '', path)

        # Check direct frontend usage
        if f"{method} {norm_base}" in frontend_bases or route in frontend_bases:
            categories["USED"].append(route)
            continue
        # Check with param matching
        found = False
        for fb in frontend_bases:
            fb_m, fb_p = fb.split(" ", 1)
            if fb_m == method and fb_p.startswith(norm_base) and len(norm_base) > 10:
                categories["USED"].append(route)
                found = True
                break
        if found: continue

        # FastAPI builtin
        if any(path.startswith(p) or path == p for p in fastapi_paths):
            categories["FASTAPI_BUILTIN"].append(route)
            continue

        # K8s health
        if any(path.startswith(p) for p in k8s_paths):
            categories["K8S_HEALTH"].append(route)
            continue

        # Admin ops
        if any(path.startswith(p) for p in admin_prefixes):
            categories["ADMIN_OPS"].append(route)
            continue

        # Catalog-driven reports
        if any(path.startswith(p) for p in catalog_prefixes):
            categories["CATALOG_DYNAMIC"].append(route)
            continue

        # CRUD param routes (PUT/DELETE/PATCH /api/X/{id})
        if "{" in path and method in ("PUT", "DELETE", "PATCH", "GET"):
            categories["CRUD_PARAM"].append(route)
            continue

        # Dashboard/insights/kpi (called dynamically)
        if any(x in path for x in ["dashboard", "insights", "kpi", "drilldown"]):
            categories["CATALOG_DYNAMIC"].append(route)
            continue

        # Everything else = safe to remove
        categories["SAFE_TO_REMOVE"].append(route)

    # Print report
    print(f"\n{'='*80}")
    print(f"  ORPHAN API AUDIT — FINAL CATEGORIZED REPORT")
    print(f"{'='*80}")
    print(f"  Total backend routes: {len(backend)}")
    print(f"  Total frontend calls: {len(frontend)}")
    print()

    total_used = len(categories["USED"]) + len(categories["CATALOG_DYNAMIC"]) + len(categories["CRUD_PARAM"])
    total_system = len(categories["FASTAPI_BUILTIN"]) + len(categories["K8S_HEALTH"]) + len(categories["ADMIN_OPS"])
    total_remove = len(categories["SAFE_TO_REMOVE"])

    print(f"  ACTIVELY USED: {total_used}")
    print(f"    - Direct frontend calls: {len(categories['USED'])}")
    print(f"    - Catalog/dynamic reports: {len(categories['CATALOG_DYNAMIC'])}")
    print(f"    - CRUD param routes: {len(categories['CRUD_PARAM'])}")
    print(f"  SYSTEM/ADMIN: {total_system}")
    print(f"    - FastAPI built-in: {len(categories['FASTAPI_BUILTIN'])}")
    print(f"    - K8s health: {len(categories['K8S_HEALTH'])}")
    print(f"    - Admin ops: {len(categories['ADMIN_OPS'])}")
    print(f"  SAFE TO REMOVE: {total_remove}")

    if categories["SAFE_TO_REMOVE"]:
        print(f"\n{'='*60}")
        print(f"  SAFE TO REMOVE ({total_remove} endpoints):")
        print(f"{'='*60}")
        # Group by module
        by_module = defaultdict(list)
        for r in categories["SAFE_TO_REMOVE"]:
            parts = r.split("/")
            mod = parts[2] if len(parts) > 2 else "root"
            by_module[mod].append(r)
        for mod in sorted(by_module.keys()):
            print(f"\n  [{mod}]")
            for r in sorted(by_module[mod]):
                print(f"    {r}")

    # Save
    report = {
        "summary": {
            "total_routes": len(backend),
            "actively_used": total_used,
            "system_admin": total_system,
            "safe_to_remove": total_remove,
            "orphan_rate": f"{total_remove/len(backend)*100:.1f}%"
        },
        "categories": {k: sorted(v) for k, v in categories.items()},
    }
    with open("/app/test_reports/orphan_api_final.json", "w") as f:
        json.dump(report, f, indent=2)
    print(f"\n  Report: /app/test_reports/orphan_api_final.json")
    return report


if __name__ == "__main__":
    run()
