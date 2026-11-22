"""Reviewed exceptions to the frozen, exact method/template baseline.

The baseline is an inventory, not certification of each handler's data scope.
New routes receive isolated unreviewed keys, never an existing role's grants.
"""
import hashlib
import inspect
import json
from pathlib import Path

BASELINE = json.loads(Path(__file__).with_name("route_policies.json").read_text())
OVERRIDES = {
    "POST /api/budget/recalculate": {"permission": "operations.budget.edit"},
    "GET /api/readyz": {"kind": "public"},
    "GET /api/livez": {"kind": "public"},
    "POST /api/checking/{module}/{entry_id}/open": {"permission": "workflow.checking.view"},
    "POST /api/challans/{challan_id}/convert-to-bill": {"permission": "operations.challan.convert"},
    "POST /api/roznamcha/expenses/{expense_id}/check": {"permission": "finance.roznamcha.approve"},
    "POST /api/salary-v2/slips/{slip_id}/lock": {"permission": "finance.salary.approve"},
    "POST /api/salary-v2/slips/{slip_id}/unlock": {"permission": "finance.salary.edit"},
    "POST /api/loans-v2/{loan_id}/rate-changes": {"permission": "finance.loan.edit"},
    "POST /api/site-transfers/{transfer_id}/quick-complete": {"permission": "operations.site_transfer.approve"},
    # Owner decision 2026-11-20: whoever can open the Budget module may add, correct or remove a Special Expense.
    "POST /api/budget/special-expenses": {"permission": "operations.budget.view"},
    "PUT /api/budget/special-expenses/{entry_id}": {"permission": "operations.budget.view"},
    "DELETE /api/budget/special-expenses/{entry_id}": {"permission": "operations.budget.view"},
}


def route_policy(route, method):
    identity = f"{method} {route.path}"
    endpoint = inspect.unwrap(route.endpoint)
    signature = f"{endpoint.__module__}.{endpoint.__name__}"
    baseline = BASELINE.get(identity)
    if not baseline or baseline.get("endpoint") != signature:
        # A new endpoint cannot inherit an already-assigned view/create leaf.
        digest = hashlib.sha256(identity.encode()).hexdigest()[:16]
        action = "view" if method in ("GET", "HEAD") else "execute"
        # module / feature / action travel with every business policy: start-up reads them (a missing "action" stopped the server).
        return {"kind": "business", "permission": f"unreviewed.route_{digest}.{action}", "module": "unreviewed", "feature": f"route_{digest}",
                "action": action, "legacy_permissions": [], "review_required": True, "endpoint": signature}
    result = {**baseline, **OVERRIDES.get(identity, {})}
    if result["kind"] == "business":
        result["module"], result["feature"], result["action"] = result["permission"].split(".")
    return result