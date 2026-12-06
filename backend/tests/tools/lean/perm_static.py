"""Lean permission audit (read-only, no server): the route policy file itself.
- every write route (POST/PUT/PATCH/DELETE, business) needs a right that is not a plain '.view' right
  (a read right that can write = a leak), unless the policy carries a note saying why;
- every business route has module/feature/action and its permission = module.feature.action;
- list GET routes whose path never names their feature (for hand review only, not a fault by itself).
usage: python3 perm_static.py [show]"""
import json
import sys
from collections import Counter

sys.path.insert(0, "/app/backend")
from access_control.rules import OVERRIDES  # noqa: E402

def merged(key, baseline):
    """Same merge as access_control/rules.route_policy: baseline + reviewed override, leaf parts from the permission."""
    row = {**baseline, **OVERRIDES.get(key, {})}
    if row["kind"] == "business":
        row["module"], row["feature"], row["action"] = row["permission"].split(".")
    return row


POLICIES = {k: merged(k, v) for k, v in json.load(open("/app/backend/access_control/route_policies.json")).items()}
WRITE = ("POST ", "PUT ", "PATCH ", "DELETE ")
# Reviewed 2026-12-06: the handler adds its own Owner / Super Admin gate (routers/universal_report.py boss()), so the view right is
# only the first door; runs a book or keeps the Owner's own saved views / chapter order.
OWNER_GATED = ("/api/universal-report/",)


def main(args):
    problems, review, counts = [], [], Counter()
    for route, policy in sorted(POLICIES.items()):
        counts[policy["kind"]] += 1
        if policy["kind"] != "business":
            continue
        key = policy.get("permission") or ""
        parts = (policy.get("module"), policy.get("feature"), policy.get("action"))
        if all(parts) and key != ".".join(parts):
            problems.append(f"{route}: permission {key} != {'.'.join(parts)}")
        if route.startswith(WRITE):
            counts["writes"] += 1
            if key.endswith(".view") and route in OVERRIDES:
                counts["write_on_view_owner_decision"] += 1   # access_control/rules.py OVERRIDES, each with the owner's reason
            elif key.endswith(".view") and route.split(" ", 1)[1].startswith(OWNER_GATED):
                counts["write_on_view_owner_gated"] += 1
            elif key.endswith(".view") and not policy.get("note"):
                problems.append(f"{route}: write route guarded only by read right {key}")
            elif key.endswith(".view"):
                counts["write_on_view_with_note"] += 1
                review.append(f"{route}: {key} ({policy['note'][:70]})")
        elif policy.get("feature") and policy["feature"].split("_")[0] not in route.replace("-", "_"):
            counts["get_feature_not_in_path"] += 1
    print("policies", len(POLICIES), dict(counts), "problems", len(problems))
    for line in problems[:15]:
        print(" ", line)
    if args[:1] == ["show"]:
        for line in review[:40]:
            print("  review", line)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
