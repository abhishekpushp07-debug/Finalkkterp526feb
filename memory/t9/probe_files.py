"""Probe: the Naye 25 + dikhao forms as the Owner: block types, rows, required filters (read only)."""
import sys, json
sys.path.insert(0, "/app/backend/tests"); sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv; load_dotenv("/app/backend/.env")
from auth_session_helper import login_session
from owner_app import registry as R, first50 as F
API = [l.split("=", 1)[1].strip() for l in open("/app/frontend/.env") if l.startswith("REACT_APP_BACKEND_URL")][0]
V = f"{API}/api/owner-app/v1"
code, phone = sys.argv[1], sys.argv[2]
s = login_session(code, phone)
cat = s.get(f"{V}/catalog").json()
top = [r for g in cat["groups"] for r in g["reports"]] if "groups" in cat else []
naye = [i for _, _, ids in F.NAYE for i in ids]
dik = sorted({d["id"] for r in top for d in r.get("dikhao", [])})
for rid in naye + dik:
    spec = R.REPORTS[rid]
    req = [f["key"] for f in spec["filters"] if f.get("required")]
    r = s.get(f"{V}/reports/{rid}", timeout=120)
    if r.status_code != 200:
        print(rid, "STATUS", r.status_code, r.text[:120], "req", req); continue
    b = r.json()
    blocks = [(x.get("type"), len(x.get("rows") or x.get("items") or []), bool(x.get("page"))) for x in b.get("blocks", [])]
    print(rid, "req", req, blocks)
