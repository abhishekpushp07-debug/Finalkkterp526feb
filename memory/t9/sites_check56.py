"""5.6 read-only: every phone Full Report with two sites opens, and its own Report check agrees with the website. Usage: python3 sites_check56.py CODE PHONE"""
import os
import sys

sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import login_session

from owner_app import registry

API = [line.split("=", 1)[1].strip() for line in open("/app/frontend/.env") if line.startswith("REACT_APP_BACKEND_URL")][0] + "/api/owner-app/v1"
PARTY = {"full.parties.ledger": "party", "full.parties.statement": "party"}


def main(code: str, phone: str) -> None:
    s = login_session(code, phone)
    sites = [i["id"] for i in s.get(f"{API}/lists/sites", timeout=60).json()["items"] if not i.get("inactive")][:2]
    bad = 0
    ids = [k for k in registry.REPORTS if k.startswith("full.")]
    for rid in ids:
        q = {"site": ",".join(sites)}
        r = s.get(f"{API}/reports/{rid}", params=q, timeout=200)
        if r.status_code == 400 and "party" in r.text.lower():
            print(f"{rid:44} needs a party: skipped")
            continue
        c = s.get(f"{API}/check/{rid}", params=q, timeout=200)
        cj = c.json() if c.headers.get("content-type", "").startswith("application/json") else {}
        verdict = "ok" if cj.get("ok") else "nothing" if cj.get("nothing_to_compare") else "BAD"
        shown = next((f.get("text") for f in (r.json().get("applied") or {}).get("filters", []) if f["key"] == "site"), None) if r.status_code == 200 else None
        bad += r.status_code != 200 or verdict == "BAD"
        print(f"{rid:44} open {r.status_code} check {c.status_code} {verdict:7} sites: {shown}", flush=True)
    print(code, phone[-4:], "reports", len(ids), "sites", len(sites), "bad", bad, flush=True)


main(sys.argv[1], sys.argv[2])
os._exit(0)
