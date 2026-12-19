"""Read-only: S1 Supplier on Total Party Dues (supplier type), all fields."""
import json
import sys

import requests

sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import login_session

B = [line.split("=", 1)[1].strip() for line in open("/app/frontend/.env") if line.startswith("REACT_APP_BACKEND_URL")][0]
s = login_session("ST7301", "9111107301")
j = s.get(f"{B}/api/simple-reports/company/total-party-dues", timeout=90).json()
print(list(j.keys()))


def walk(x):
    if isinstance(x, dict):
        if str(x.get("party_name") or x.get("name") or "") == "S1 Supplier":
            print(json.dumps(x, default=str)[:1800])
            return True
        return any(walk(v) for v in x.values())
    if isinstance(x, list):
        return any(walk(v) for v in x)
    return False


walk(j)
