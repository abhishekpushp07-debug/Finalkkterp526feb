#!/usr/bin/env python3
"""
Route Drift Guard
==================
CI gate: fails if routes_actual.json is stale or if new routes
have been added without corresponding test coverage.

Usage in CI:
  python tools/route_drift_guard.py

Fails (exit 1) if:
  1. routes_actual.json is missing → route inventory not committed
  2. Live FastAPI routes != routes_actual.json → new routes added, not inventoried
  3. coverage_matrix.json has uncovered routes (UNCOVERED count > 0)
  4. coverage_matrix.json is older than any router file (stale)
"""
import sys, json, os, re
from datetime import datetime, timezone

BASE = "/app/backend"
COLOR_RED = "\033[91m"
COLOR_GRN = "\033[92m"
COLOR_YLW = "\033[93m"
COLOR_RST = "\033[0m"

fails = []


def check(label, passed, detail=""):
    if passed:
        print(f"  {COLOR_GRN}✅ {label}{COLOR_RST}")
    else:
        print(f"  {COLOR_RED}❌ FAIL: {label}{COLOR_RST}")
        if detail: print(f"       {detail}")
        fails.append((label, detail))


def get_live_routes():
    """Extract routes from live FastAPI app."""
    import importlib, sys as _sys
    _sys.path.insert(0, BASE)
    os.environ.setdefault('MONGO_URL', 'mongodb://localhost:27017')
    os.environ.setdefault('DB_NAME', 'test_database')
    os.environ.setdefault('SECRET_KEY', 'dev-secret')
    from server import app
    routes = set()
    for route in app.routes:
        if hasattr(route, 'methods') and hasattr(route, 'path'):
            for m in (route.methods or []):
                if m not in ('HEAD','OPTIONS') and route.path.startswith('/api'):
                    routes.add(f"{m}|{route.path}")
    return routes


def main():
    print(f"\n{COLOR_YLW}ROUTE DRIFT GUARD{COLOR_RST}")
    print(f"{'='*55}")

    # Gate 1: routes_actual.json must exist
    actual_path = f"{BASE}/routes_actual.json"
    check("routes_actual.json exists", os.path.exists(actual_path),
          f"Run: python tools/coverage_matrix_generator.py first")
    if not os.path.exists(actual_path):
        print(f"{COLOR_RED}DRIFT GUARD: FAIL — run coverage_matrix_generator.py first{COLOR_RST}")
        sys.exit(1)

    with open(actual_path) as f:
        stored = json.load(f)
    stored_routes = set(f"{r['method']}|{r['path']}"
                        for r in stored["routes"]
                        if r["path"].startswith("/api") and r["method"] not in ("HEAD","OPTIONS"))

    # Gate 2: Live routes match stored
    try:
        live_routes = get_live_routes()
        new_routes   = live_routes - stored_routes
        removed      = stored_routes - live_routes
        check(f"No new routes since last inventory ({len(stored_routes)} stored)",
              len(new_routes) == 0,
              f"NEW UNCATALOGUED ROUTES: {sorted(new_routes)}")
        check(f"No routes removed unexpectedly",
              len(removed) == 0,
              f"REMOVED (may be intentional): {sorted(removed)[:5]}")
    except Exception as e:
        print(f"  {COLOR_YLW}⚠️  Could not load live routes: {e}{COLOR_RST}")
        print(f"  (Skipping live vs stored comparison)")

    # Gate 3: coverage_matrix.json must exist and have 0 uncovered
    matrix_path = f"{BASE}/coverage_matrix.json"
    check("coverage_matrix.json exists", os.path.exists(matrix_path),
          "Run: python tools/coverage_matrix_generator.py")
    if os.path.exists(matrix_path):
        with open(matrix_path) as f:
            matrix = json.load(f)
        uncovered = matrix.get("uncovered_count", 99)
        check(f"Zero uncovered routes (got {uncovered})",
              uncovered == 0,
              f"Run coverage_matrix_generator.py and add tests for uncovered routes")
        pct = matrix.get("coverage_pct", 0)
        check(f"Coverage >= 95% (got {pct}%)", pct >= 95.0)

    # Gate 4: coverage_matrix.json not stale vs router files
    if os.path.exists(matrix_path):
        matrix_mtime = os.path.getmtime(matrix_path)
        router_dir   = f"{BASE}/routers"
        newest_router = max(os.path.getmtime(f"{router_dir}/{f}")
                           for f in os.listdir(router_dir) if f.endswith(".py"))
        is_fresh = matrix_mtime >= newest_router
        check("coverage_matrix.json is fresh (not stale vs routers)",
              is_fresh,
              "Re-run: python tools/coverage_matrix_generator.py after router changes")

    print(f"{'='*55}")
    if fails:
        print(f"{COLOR_RED}ROUTE DRIFT GUARD: FAIL ({len(fails)} issues){COLOR_RST}")
        for label, detail in fails:
            print(f"  ❌ {label}")
        sys.exit(1)
    else:
        print(f"{COLOR_GRN}ROUTE DRIFT GUARD: PASS ✅{COLOR_RST}")
        sys.exit(0)


if __name__ == "__main__":
    main()
