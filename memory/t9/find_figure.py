"""Read-only: open every phone report for one person and list every figure inside [LOW, HIGH]. Usage: python3 find_figure.py CODE PHONE LOW HIGH"""
import json
import os
import sys

sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import login_session

from owner_app import registry

API = [line.split("=", 1)[1].strip() for line in open("/app/frontend/.env") if line.startswith("REACT_APP_BACKEND_URL")][0] + "/api/owner-app/v1"


def walk(o, path, low, high, hits):
    if isinstance(o, dict):
        label = o.get("label") or o.get("title") or o.get("name")
        for k, v in o.items():
            walk(v, f"{path}/{label or k}" if k == "value" else f"{path}.{k}", low, high, hits)
    elif isinstance(o, list):
        for i, v in enumerate(o[:400]):
            walk(v, f"{path}[{i}]", low, high, hits)
    elif isinstance(o, (int, float)) and not isinstance(o, bool) and low <= abs(o) <= high:
        hits.append((path[-140:], o))


def main(code, phone, low, high):
    s = login_session(code, phone)
    out = {}
    for rid in registry.REPORTS:
        r = s.get(f"{API}/reports/{rid}", timeout=200)
        if r.status_code != 200:
            continue
        hits = []
        walk(r.json().get("sections"), "", low, high, hits)
        if hits:
            out[rid] = hits[:12]
            print(rid, hits[:4], flush=True)
    json.dump(out, open(f"/app/memory/t9/find_{code}_{int(low)}.json", "w"), indent=1)
    print("done", len(out), flush=True)


main(sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]))
os._exit(0)
