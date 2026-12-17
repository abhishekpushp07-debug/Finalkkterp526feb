"""5.5 read-only sweep of the Aur kaam 30 and their forms for one person: opens (GET /reports/{id}), its own check (GET /check/{id}, with a
sample pick when the report asks for one), and Excel + PDF (GET /reports/{id}/files/{fmt}). Usage: python3 sweep30.py CODE PHONE [files]"""
import os
import sys
import time

sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import login_session

from owner_app import first50

API = [line.split("=", 1)[1].strip() for line in open("/app/frontend/.env") if line.startswith("REACT_APP_BACKEND_URL")][0] + "/api/owner-app/v1"
PICK = {"quick.people.transactions": {"party_types": "supplier"}}


def main(code: str, phone: str, with_files: bool) -> None:
    s = login_session(code, phone)
    ids = [*first50.NEW_30, *(v for k in first50.NEW_30 for v in first50.DIKHAO.get(k, ()))]
    bad = 0
    for rid in ids:
        t = time.time()
        q = PICK.get(rid, {})
        r = s.get(f"{API}/reports/{rid}", params=q, timeout=200)
        c = s.get(f"{API}/check/{rid}", params=q, timeout=200)
        cj = c.json() if c.headers.get("content-type", "").startswith("application/json") else {}
        files = [s.get(f"{API}/reports/{rid}/files/{fmt}", params=q, timeout=280).status_code for fmt in ("excel", "pdf")] if with_files else []
        verdict = "ok" if cj.get("ok") else "nothing" if cj.get("nothing_to_compare") else "BAD"
        bad += (r.status_code != 200) or verdict == "BAD" or any(f != 200 for f in files)
        failed = [x["name"] for x in cj.get("checks", []) if not x.get("ok")][:3]
        print(f"{rid:42} open {r.status_code} check {c.status_code} {verdict:7} files {files} {time.time() - t:5.1f}s {cj.get('error') or ''} {failed or ''}", flush=True)
    print(code, "reports", len(ids), "bad", bad, flush=True)


main(sys.argv[1], sys.argv[2], len(sys.argv) > 3 and sys.argv[3] == "files")
os._exit(0)
