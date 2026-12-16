"""Probe W-28 (read only): Excel + PDF of the Naye 25 + every dikhao form as one person; status, size, seconds."""
import sys, time, io
sys.path.insert(0, "/app/backend/tests"); sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv; load_dotenv("/app/backend/.env")
from auth_session_helper import login_session
from owner_app import first50 as F
API = [l.split("=", 1)[1].strip() for l in open("/app/frontend/.env") if l.startswith("REACT_APP_BACKEND_URL")][0]
V = f"{API}/api/owner-app/v1"
s = login_session(sys.argv[1], sys.argv[2])
ids = sorted({*F.NEW_25, *(v for forms in F.DIKHAO.values() for v in forms)})
only = sys.argv[3:] or ids
bad = []
for rid in only:
    for fmt in ("excel", "pdf"):
        t = time.time()
        r = s.get(f"{V}/reports/{rid}/files/{fmt}", params={"site": "x"} if rid == "subcontract.cards" else {}, timeout=280)
        took = round(time.time() - t, 1)
        ok = r.status_code == 200 and len(r.content) > 500
        if not ok or took > 20:
            bad.append((rid, fmt, r.status_code, len(r.content), took, r.text[:150] if r.status_code != 200 else ""))
        print(rid, fmt, r.status_code, len(r.content), took, flush=True)
print("BAD", bad)
