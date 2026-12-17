"""Snapshot of the website's report catalogs (Expense, Inventory, Site to Site, FD & BG, Roznamcha, Full Reports, Salary,
Quick Reports, WP Reports) for the phone pipeline's
registry: owner_app/website_catalogs.json. The pipeline's Report check compares it with the live catalog, so a new website report is noticed.
Run (reads only): cd backend/tools && python export_report_catalogs.py"""
import json
import sys
from pathlib import Path

sys.path[:0] = ["/app/backend/tests/owner_app_v4", "/app/backend"]
import probe  # noqa: E402
from routers.reports_comprehensive import router  # noqa: E402

OUT = Path("/app/backend/owner_app/website_catalogs.json")
FAMILIES = ["expense-reports", "inventory-reports", "site-transfer-reports", "fd-bg-reports", "roznamcha-reports", "reports", "salary-v2/reports", "simple-reports", "wp-reports"]
KEEP = ("id", "code", "name", "endpoint", "description", "requires_party", "party_optional", "filters", "api_path", "hidden_filters", "pick_one", "as_of")   # pick_one: W-27
TAKES = {r.path.removeprefix(router.prefix): sorted(p.name for p in r.dependant.query_params) for r in router.routes}   # 5.5.1: a Full Report's own query boxes


def flat(family, data):
    if "sections" not in data:
        return [{k: r[k] for k in KEEP if k in r} for r in data["reports"]]
    return [{**{k: r[k] for k in KEEP if k in r}, "section": s["name"], **({"section_id": s["id"]} if family != "reports" else {"takes": TAKES[r["endpoint"]]})}
            for s in data["sections"] for r in s["reports"]]


def main():
    out = {family: flat(family, probe.get("ST7301", f"/api/{family}/catalog").json()) for family in FAMILIES}
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    print({k: len(v) for k, v in out.items()})


if __name__ == "__main__":
    main()
