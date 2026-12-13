"""Critical workflow -> live tests (census PASSED > 0) that touch it, and how many of those tests check real values."""
import json
import re
from pathlib import Path

DATA = Path("/app/memory/test_audit/data")
FLOWS = [
    ("Sign in with PIN, wrong-PIN lock", r"/auth/login|/auth/pin"),
    ("Company walls (one company never sees another)", r"WA2606|other company|cross.company|isolation|another company"),
    ("Site walls (site-limited people)", r"assigned_site|site_scope|S1 Site Supervisor|9111107302|site.limited"),
    ("Rights / permission gate", r"permission|403"),
    ("Bill / challan create with GST, discount, totals", r"tax_percent|discount_amount|grand_total"),
    ("Payments against bills, TDS", r"/payments|tds"),
    ("Salary make, net pay, slips", r"salary-v2|net_salary|make_slip|/payroll"),
    ("Stock in / out, never below zero", r"/challans|stock|/issue|site-transfer"),
    ("Checking (maker-checker, reject reason)", r"/checking|verify|reject"),
    ("Save key (double-tap / retry safety)", r"Idempotency-Key|save_key|X-Save-Key"),
    ("Emergency Lock", r"emergency"),
    ("Phone pipeline reports = website", r"owner-app/v1"),
    ("Backups and restore", r"backup|restore"),
    ("CA book / Tally export", r"ca-book|tally"),
    ("Client portal (billpe)", r"client.portal|billpe"),
    ("Photos and documents", r"photo|document"),
    ("Global History", r"global.history|global_audit|/history"),
    ("Night jobs (salary run, mails, backups at night)", r"cron|night|morning"),
]


def main():
    census = {}
    for j in DATA.glob("census_*.jsonl"):
        for l in j.read_text().splitlines():
            if l.strip():
                r = json.loads(l)
                census[r["file"]] = r
    asserts = {f["file"]: f for f in json.load(open("/app/memory/test_audit/data/asserts.json"))["files"]} if Path("/app/memory/test_audit/data/asserts.json").exists() else {}
    out = []
    for name, rx in FLOWS:
        files = live = live_tests = value_tests = 0
        for rel, r in census.items():
            p = Path("/app") / rel
            if not p.exists():
                continue
            if not re.search(rx, p.read_text(errors="ignore")):
                continue
            files += 1
            passed = (r.get("counts") or {}).get("PASSED", 0) + (1 if r.get("status") == "pass" else 0)
            if passed:
                live += 1
                live_tests += passed
                a = asserts.get(rel)
                if a:
                    value_tests += sum(1 for t in a["tests"] if t["class"] == "has_value_assert")
        out.append({"flow": name, "files": files, "live_files": live, "passing_tests": live_tests, "value_tests_in_live_files": value_tests})
        print(f"{name:52} files {files:3} | live files {live:3} | passing tests {live_tests:4} | value-checking tests in live files {value_tests:4}")
    (DATA / "flows.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
