"""Deny-default, auto-registered route catalogue; no role grants happen here."""
import re
from fastapi.routing import APIRoute
from pymongo import UpdateOne

POLICIES = {}
CATALOG = {}
PUBLIC = {"/api/auth/login", "/api/auth/signup/company", "/api/auth/signup/employee", "/api/health", "/api/health/ready", "/api/health/live"}
SELF = {"/api/auth/me", "/api/auth/refresh", "/api/access-control/me"}
MASTER_ROOTS = {"projects": "project", "sites": "site", "parties": "party", "items": "item", "bank-accounts": "bank", "banks": "bank", "units": "unit", "vehicles": "vehicle", "equipment": "equipment", "designations": "designation", "departments": "department", "cost-centers": "cost_center", "item-categories": "item_category", "expense-categories": "expense_category", "labour-categories": "labour_category", "hsn-codes": "hsn_code", "site-works": "site_work", "rate-contracts": "rate_contract", "site-party-mappings": "site_party_mapping", "item-unit-mappings": "item_unit_mapping", "item-supplier-mappings": "item_supplier_mapping", "party-types": "party_type", "payment-types": "payment_type", "bill-types": "bill_type", "bg-purposes": "bg_purpose"}
FEATURES = {"challans": ("operations", "challan"), "bills": ("finance", "bill"), "payments": ("finance", "payment"), "expenses": ("finance", "expense"), "govt-receipts": ("finance", "receipt"), "govt-receipts-summary": ("finance", "receipt"), "loans-v2": ("finance", "loan"), "loans": ("finance", "loan"), "staff-advances": ("finance", "advance"), "salary-v2": ("finance", "salary"), "salary": ("finance", "salary"), "site-transfers": ("operations", "site_transfer"), "inventory": ("operations", "inventory"), "checking": ("workflow", "checking"), "fd-bg": ("finance", "fd_bg"), "p2": ("finance", "p2"), "roznamcha": ("finance", "roznamcha"), "users": ("admin", "user"), "permissions": ("admin", "permission"), "access-control": ("admin", "access_control"), "global-audit": ("admin", "audit"), "dashboard": ("reports", "dashboard")}


def action_for(path, method):
    words = set(re.split(r"[/_-]", path.lower()))
    if words & {"export", "csv", "xlsx", "excel", "pdf", "download"}: return "export"
    if method == "DELETE" or words & {"delete", "remove", "purge"}: return "delete"
    if words & {"approve", "verify", "reject"}: return "approve"
    if method in ("GET", "HEAD", "OPTIONS"): return "view"
    if method in ("PUT", "PATCH") or words & {"close", "reverse", "cancel", "status", "toggle", "update", "assign", "release", "reconcile", "refresh"}: return "edit"
    return "create"


def resource_for(path):
    parts = [p for p in path.split("/") if p and p != "api" and not p.startswith("{")]
    root = parts[0] if parts else "system"
    if root == "masters" and len(parts) > 1:
        root = parts[2] if parts[1] == "smart" and len(parts) > 2 else parts[1]
    if root in MASTER_ROOTS: return "masters", MASTER_ROOTS[root]
    if "report" in root or root in ("export", "async-export", "kpi", "kpi-drilldown", "company-insights", "outstanding-payables", "analytics"):
        return "reports", (parts[1] if root in ("reports", "source-reports") and len(parts) > 1 else root).replace("-", "_")
    return FEATURES.get(root, ("operations", root.replace("-", "_")))


def dependency_permissions(dependant, method=None, path=""):
    found = set()
    for dep in dependant.dependencies:
        code = getattr(dep.call, "permission_code", None)
        if code: found.add(code)
        found.update(getattr(dep.call, "permission_codes", []))
        name = getattr(dep.call, "__name__", "")
        viewing = method in ("GET", "HEAD")
        if name == "salary_access": found.add("salary_view" if viewing else "salary_create")
        elif name == "p2_access": found.add("p2_view" if viewing else "p2_manage")
        elif name == "fd_bg_access":
            section = path.split("/fd-bg/", 1)[-1].split("/", 1)[0]
            found.update(f"{item}_{'view' if viewing else 'manage'}" for item in ([section] if section in ("fd", "bg") else ["fd", "bg"]))
        found.update(dependency_permissions(dep, method, path))
    return sorted(found)


def build_catalog(app):
    from .rules import route_policy
    CATALOG.clear(); POLICIES.clear()
    for route in app.routes:
        if not isinstance(route, APIRoute) or not route.path.startswith("/api"):
            continue
        for method in route.methods:
            policy = route_policy(route, method)
            if (method, route.path) in POLICIES:
                raise RuntimeError(f"Duplicate API permission route: {method} {route.path}")
            POLICIES[(method, route.path)] = policy
            if policy["kind"] != "business":
                continue
            key = policy["permission"]
            module, feature, action = key.split(".")
            old = policy.get("legacy_permissions", [])
            row = CATALOG.setdefault(key, {"id": key, "key": key, "company_id": "__catalog__", "module": module,
                "feature": feature, "action": action, "label": feature.replace("_", " ").title(), "routes": [], "legacy_codes": [], "active": True,
                "review_required": policy.get("review_required", False), "legacy_auto_view": policy.get("legacy_auto_view", True),
                "owner_grant_only": policy.get("owner_grant_only", False)})
            row["routes"].append({"path": route.path, "method": method})
            row["legacy_codes"] = sorted(set(row["legacy_codes"] + old))
    # Record-level history permission is separate from central admin browsing.
    CATALOG.setdefault("audit.history.view", {"id": "audit.history.view", "key": "audit.history.view", "company_id": "__catalog__", "module": "audit", "feature": "history", "action": "view", "label": "Record History", "routes": [], "legacy_codes": ["audit_view"], "active": True})
    return CATALOG


async def register_catalog(db):
    if CATALOG:
        await db.permissions.bulk_write([UpdateOne({"company_id": "__catalog__", "key": key}, {"$set": row}, upsert=True) for key, row in CATALOG.items()])
        await db.permissions.update_many({"company_id": "__catalog__", "key": {"$nin": list(CATALOG)}}, {"$set": {"active": False}})


def legacy_keys(codes, full=False):
    codes = set(codes)
    # owner_grant_only (PC): never inherited from an old designation, only given by name in Access Control.
    return sorted(key for key, row in CATALOG.items() if not row.get("review_required") and not row.get("owner_grant_only") and
                  (full or codes.intersection(row["legacy_codes"]) or
                  (row["action"] == "view" and row["module"] == "masters" and row.get("legacy_auto_view", True) and bool(codes))))


def aliases_for(keys):
    # Old frontend gates stay useful; granular server guards remain authoritative.
    return sorted({code for key in keys for code in CATALOG.get(key, {}).get("legacy_codes", [])})