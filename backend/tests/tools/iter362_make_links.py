"""Iteration 362 helper: rotate Alpha's key and print two one-time portal links (Director = all ticked; PM = real-stock-status only)."""
import os
import sys

import requests

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from auth_session_helper import BASE_URL, login_session

CP = f"{BASE_URL}/api/client-portal"
ALPHA = "83ad063d-f503-4e9b-b814-64fb25f80647"
owner = login_session("FU1750", "9017532522")
key = owner.post(f"{CP}/admin/clients/{ALPHA}/keys/rotate").json()["key"]
for body in ({"staff_name": "TEST_Dir", "role": "Director"}, {"staff_name": "TEST_PM", "role": "Project Manager", "reports": ["real-stock-status"]}):
    print(requests.post(f"{CP}/v1/open-link", headers={"X-SitePe-Key": key}, json=body).json()["url"])
