"""Testing-agent helper: ask one-time open links for the TEST Alpha client (key from env CP_KEY). Prints URLs only."""
import os
import sys

import requests

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from auth_session_helper import BASE_URL  # noqa: E402

n = int(sys.argv[1]) if len(sys.argv) > 1 else 1
for i in range(n):
    r = requests.post(f"{BASE_URL}/api/client-portal/v1/open-link", headers={"X-SitePe-Key": os.environ["CP_KEY"]},
                      json={"staff_name": f"TEST Desk {i}"})
    print(r.status_code, r.json().get("url") or r.text[:200])
