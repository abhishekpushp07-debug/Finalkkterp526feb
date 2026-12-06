"""Lean privacy audit (read-only, GET only): runs p12_site_scope_probe.py for EVERY site-limited person who can sign in
(test PIN checked locally first). Each run: every GET route, with and without another site's ids; no answer may carry another
site's entry numbers. Prints one masked line per person + total hits. usage: python3 perm_scope_all.py [CODE ...]"""
import json
import subprocess
import sys

sys.path.insert(0, "/app/backend/tests/tools/lean")
from perm_people import database, people, tag  # noqa: E402


def main(codes):
    db = database()
    total_hits = total_errors = runs = 0
    for company, user in people(db, codes or None, limited_only=True):
        out = subprocess.run([sys.executable, "/app/backend/tests/tools/p12_site_scope_probe.py", company["code"], user["phone"]],
                             capture_output=True, text=True, timeout=900)
        report_path = f"/root/sal/p12/site_scope_{company['code']}_{user['phone']}.json"
        try:
            report = json.load(open(report_path))
        except FileNotFoundError:
            print(tag(company, user), "no report", out.stderr[-200:])
            total_errors += 1
            continue
        runs += 1
        total_hits += len(report["hits"])
        total_errors += len(report["errors"])
        print(tag(company, user), "routes", report["routes"], "canaries", report["canaries"], "hits", len(report["hits"]),
              "errors", len(report["errors"]), [h["path"] for h in report["hits"]][:4])
    print("people", runs, "hits", total_hits, "errors", total_errors)
    return 1 if total_hits or total_errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
