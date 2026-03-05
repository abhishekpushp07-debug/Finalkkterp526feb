"""
Orphan API Audit — SitePe ERP
==============================
Identifies backend API endpoints NOT used by the frontend.
Cross-references: 624 backend routes vs frontend API calls.
"""
import re
import subprocess
import json
from collections import defaultdict

# ── Step 1: Get all backend routes ────────────────────────────────────────────

def get_backend_routes():
    result = subprocess.run(
        ["python3", "-c", """
import sys; sys.path.insert(0, '.')
from server import app
for route in app.routes:
    if hasattr(route, 'methods') and hasattr(route, 'path'):
        for m in route.methods:
            if m in ('GET','POST','PUT','DELETE','PATCH'):
                print(f'{m} {route.path}')
"""], capture_output=True, text=True, cwd="/app/backend"
    )
    routes = set()
    for line in result.stdout.strip().split("\n"):
        if line.strip():
            routes.add(line.strip())
    return routes


# ── Step 2: Get all frontend API calls ────────────────────────────────────────

def get_frontend_calls():
    """Extract ALL API endpoints called from frontend JS files."""
    result = subprocess.run(
        ["grep", "-rhoP",
         r"""(get|post|put|delete|patch)\(['"\`]([^'"\`]+)""",
         "--include=*.js", "--include=*.jsx", "/app/frontend/src"],
        capture_output=True, text=True
    )
    
    calls = set()
    for line in result.stdout.strip().split("\n"):
        if not line.strip():
            continue
        # Parse: get("/api/foo/bar") or get(`${API}/foo/bar`)
        m = re.match(r'(get|post|put|delete|patch)\([\'"`](.+)', line)
        if not m:
            continue
        method = m.group(1).upper()
        path = m.group(2).rstrip("'\"` ")
        
        # Normalize dynamic paths
        # ${API}/foo -> /api/foo
        path = re.sub(r'\$\{API\}', '/api', path)
        path = re.sub(r'\$\{BACKEND_URL\}', '', path)
        path = re.sub(r'\$\{MASTERS_API\}', '/api/masters', path)
        
        # Remove query params
        path = path.split("?")[0]
        
        # Remove trailing dynamic segments: ${id}, ${foo.bar}
        path = re.sub(r'/\$\{[^}]+\}(/|$)', '/{param}/', path)
        path = path.rstrip("/")
        
        if path.startswith("/api/"):
            calls.add(f"{method} {path}")
    
    return calls


def normalize_backend_route(route):
    """Convert /api/bills/{bill_id} → /api/bills/{param}"""
    method, path = route.split(" ", 1)
    # Replace all {xxx} with {param}
    normalized = re.sub(r'\{[^}]+\}', '{param}', path)
    return f"{method} {normalized}"


def normalize_frontend_call(call):
    """Normalize frontend path for matching."""
    method, path = call.split(" ", 1)
    # Trailing slash cleanup
    path = path.rstrip("/")
    # Replace {param} variations
    path = re.sub(r'/\{param\}', '/{param}', path)
    return f"{method} {path}"


def match_route_to_call(backend_route, frontend_calls_normalized):
    """Check if a backend route is used by any frontend call."""
    method, path = backend_route.split(" ", 1)
    norm_path = re.sub(r'\{[^}]+\}', '{param}', path)
    norm_route = f"{method} {norm_path}"
    
    # Exact match
    if norm_route in frontend_calls_normalized:
        return True
    
    # Prefix match (frontend might call /api/foo/{param}/bar, backend has /api/foo/{id}/bar)
    # Strip params and check prefix
    base_path = re.sub(r'/\{[^}]+\}.*', '', path)
    for fc in frontend_calls_normalized:
        fc_method, fc_path = fc.split(" ", 1)
        if fc_method != method:
            continue
        fc_base = re.sub(r'/\{[^}]+\}.*', '', fc_path)
        if fc_base == base_path and len(base_path) > 10:
            return True
        # Also check if frontend path starts with backend path prefix
        if fc_path.startswith(base_path) and base_path.count("/") >= 2:
            return True
    
    return False


def run_audit():
    print(f"\n{'='*80}")
    print(f"  ORPHAN API AUDIT — SitePe ERP")
    print(f"{'='*80}\n")
    
    backend_routes = get_backend_routes()
    frontend_calls = get_frontend_calls()
    
    print(f"  Backend routes: {len(backend_routes)}")
    print(f"  Frontend calls: {len(frontend_calls)}")
    
    # Normalize frontend calls for matching
    frontend_norm = set()
    for fc in frontend_calls:
        frontend_norm.add(normalize_frontend_call(fc))
    
    # Categorize routes
    used = []
    orphans = []
    internal = []  # Routes that are internal/system
    
    internal_prefixes = [
        "/api/health", "/api/seed", "/api/kpi-schema-backfill",
        "/api/debug", "/api/test", "/api/admin/cleanup",
    ]
    
    for route in sorted(backend_routes):
        method, path = route.split(" ", 1)
        
        # Check if internal/system route
        is_internal = any(path.startswith(p) for p in internal_prefixes)
        if is_internal:
            internal.append(route)
            continue
        
        if match_route_to_call(route, frontend_norm):
            used.append(route)
        else:
            orphans.append(route)
    
    # Categorize orphans by module
    orphan_modules = defaultdict(list)
    for route in orphans:
        parts = route.split("/")
        if len(parts) >= 4:
            module = parts[2]  # /api/{module}/...
        else:
            module = "root"
        orphan_modules[module].append(route)
    
    print(f"\n  Results:")
    print(f"  ├─ Used by frontend: {len(used)}")
    print(f"  ├─ Orphan (no frontend usage): {len(orphans)}")
    print(f"  └─ Internal/System: {len(internal)}")
    
    print(f"\n{'='*60}")
    print(f"  ORPHAN APIs BY MODULE ({len(orphans)} total)")
    print(f"{'='*60}")
    
    for module in sorted(orphan_modules.keys()):
        routes = orphan_modules[module]
        print(f"\n  [{module.upper()}] ({len(routes)} orphans):")
        for r in sorted(routes):
            print(f"    {r}")
    
    if internal:
        print(f"\n{'='*60}")
        print(f"  INTERNAL/SYSTEM ROUTES ({len(internal)})")
        print(f"{'='*60}")
        for r in sorted(internal):
            print(f"    {r}")
    
    # Save report
    report = {
        "timestamp": str(json.dumps(str(__import__('datetime').datetime.now()))),
        "summary": {
            "total_backend_routes": len(backend_routes),
            "total_frontend_calls": len(frontend_calls),
            "used_by_frontend": len(used),
            "orphan_count": len(orphans),
            "internal_count": len(internal),
            "orphan_percentage": round(len(orphans) / len(backend_routes) * 100, 1)
        },
        "orphan_routes": sorted(orphans),
        "orphan_by_module": {k: sorted(v) for k, v in orphan_modules.items()},
        "internal_routes": sorted(internal),
        "used_routes": sorted(used),
    }
    
    with open("/app/test_reports/orphan_api_audit.json", "w") as f:
        json.dump(report, f, indent=2)
    
    print(f"\n  Report saved: /app/test_reports/orphan_api_audit.json")
    print(f"\n  Orphan rate: {report['summary']['orphan_percentage']}% ({len(orphans)}/{len(backend_routes)})")
    
    return report


if __name__ == "__main__":
    run_audit()
