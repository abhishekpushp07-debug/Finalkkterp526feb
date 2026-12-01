"""iter349 probe: parallel create of the same Site Work name (race on the name check). Cleans up what it makes."""
import os
import sys
import uuid
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import login_session

BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
API = f"{BASE}/api/masters/site-works"
s = login_session("ST7301", "9111107301")
site = next(x for x in s.get(f"{API}/sites", timeout=60).json()["sites"] if not x.get("is_office") and x.get("status", "active") == "active")
name = f"TEST_RACE {uuid.uuid4().hex[:5]}"
with ThreadPoolExecutor(6) as ex:
    res = list(ex.map(lambda _: s.post(API, json={"site_id": site["id"], "name": name}, timeout=60), range(6)))
print("codes", [r.status_code for r in res])
made = [r.json()["work"] for r in res if r.status_code == 200]
print("created", len(made), "seq", [w["seq_no"] for w in made])
for w in made:
    print("cleanup", s.delete(f"{API}/{w['id']}", timeout=60).status_code)
