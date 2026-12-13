"""Test-to-feature map: which feature areas have live, value-checking tests (from asserts.json + inventory.json)."""
import json
import re
from collections import defaultdict

AREAS = [
    ("Sign-in & PIN", r"auth|login|pin_|sign_in|signup"),
    ("Access rights, site scope, company isolation", r"access|permission|rbac|scope|isolation|role|step7a"),
    ("Phone pipeline (owner app)", r"owner_app|phone"),
    ("Emergency Lock", r"emergency|ceo_lock"),
    ("Masters (parties, items, sites)", r"master|part(y|ies)|items_|sites?_|units|vehicle|services|smart"),
    ("Purchases (challans, bills, supplier invoices)", r"challan|bill|invoice|supplier|purchase|trade|pricing"),
    ("Payments, TDS, bank", r"payment|tds|bank|paid_from|cash_rules"),
    ("Expenses, Daily Kharch, Roznamcha, wallets", r"expense|kharch|roznamcha|wallet|cash_day"),
    ("Salary, Haazri, staff advances", r"salary|haazri|payroll|slip|staff|advance"),
    ("Stock, inventory, site transfers", r"stock|inventory|transfer|wp_|low_stock"),
    ("Checking (maker-checker, 2nd opinion, rejected)", r"check|rejected|second_opinion|verification"),
    ("Loans, FD / BG, lenders", r"loan|fd_|fdbg|bg_|lender|interest"),
    ("P2 deals", r"p2_|_p2\b|p2\."),
    ("Registers & contracts (labour, trip, kiraya, fee, govt, subcontract)", r"labour|trip|kiraya|fee_|govt|register|contractor|subcontract|deal"),
    ("Reports, ledgers, dashboards", r"report|kpi|dashboard|insight|ledger|dues|outstanding|cumulative|drilldown|universal|statement"),
    ("CA book, Tally, exports, backups", r"ca_book|tally|export|backup|excel|pdf"),
    ("Client portal", r"client_portal"),
    ("Photos & documents", r"photo|document|shelf|archive|drive"),
    ("Budget & opening balances", r"budget|opening"),
    ("Global history / audit trail", r"history|audit|global"),
    ("Night jobs & email", r"morning|mail|night|cron|catchup"),
    ("Speed / performance", r"speed|perf|capacity|slow|query_perf"),
]


def main():
    asserts = json.load(open("/app/memory/test_audit/data/asserts.json"))["files"]
    inv = {r["file"]: r for r in json.load(open("/app/memory/test_audit/data/inventory.json"))}
    rows = defaultdict(lambda: {"files": 0, "tests": 0, "live": 0, "value": 0, "inproc_files": 0, "scripts": 0})
    for f in asserts:
        name = f["file"].lower()
        r = inv.get(f["file"], {})
        for area, rx in AREAS:
            if re.search(rx, name):
                a = rows[area]
                a["files"] += 1
                a["tests"] += len(f["tests"])
                if not f["dead"] and not r.get("cron"):
                    a["live"] += len(f["tests"])
                    a["value"] += sum(1 for t in f["tests"] if t["class"] == "has_value_assert")
                if r.get("transport", "").startswith("in-process"):
                    a["inproc_files"] += 1
    for r in inv.values():
        if r["style"] != "pytest" and r["file"].startswith("backend/tests/owner_app_v4/check"):
            rows["Phone pipeline (owner app)"]["scripts"] += 1
    out = []
    for area, _ in AREAS:
        a = rows[area]
        out.append({"area": area, **a})
        print(f"{area:70} files {a['files']:3}  tests {a['tests']:4}  live {a['live']:4}  value-checking {a['value']:4}  in-process files {a['inproc_files']:2}  check scripts {a['scripts']}")
    json.dump(out, open("/app/memory/test_audit/data/coverage_map.json", "w"), indent=1)


if __name__ == "__main__":
    main()
