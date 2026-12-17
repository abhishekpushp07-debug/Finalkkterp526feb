"""5.5.1 read-only before/after snapshot: /catalog and /version for a set of people, saved to memory/t9/snap551/<label>/. Usage: python3 snap551.py LABEL"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import login_session

API = [line.split("=", 1)[1].strip() for line in open("/app/frontend/.env") if line.startswith("REACT_APP_BACKEND_URL")][0] + "/api/owner-app/v1"
PEOPLE = [("ST7301", "9111107301"), ("WA2606", "9111102606"), ("WA2606", "9111102607"), ("JO2026", "9000000201"), ("JO2026", "9000000202"),
          ("JO2026", "9000000204"), ("JO2026", "9000000208"), ("FU1750", "9017532522"), ("FU1750", "9017532602")]


def main(label: str) -> None:
    out = Path(f"/app/memory/t9/snap551/{label}")
    out.mkdir(parents=True, exist_ok=True)
    for code, phone in PEOPLE:
        s = login_session(code, phone)
        body = s.get(f"{API}/catalog", timeout=120).json()
        body.pop("server_time", None)
        (out / f"{code}-{phone[-4:]}.json").write_text(json.dumps(body, ensure_ascii=False, indent=1, sort_keys=True))
        print(code, phone[-4:], "ok", flush=True)


main(sys.argv[1])
os._exit(0)
