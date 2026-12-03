"""Testing-agent helper (iteration 359): ST7301 TEST client for the Subcontract UI check.
python tests/tools/cp_st7301_probe.py setup   -> prints one open link (client id saved in /tmp/cp_st_cid)
python tests/tools/cp_st7301_probe.py clean   -> revoke keys, untag P13 site, delete client, company switch Off"""
import os
import sys

import requests

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

CP = f"{BASE_URL}/api/client-portal"
P13 = "deb974e0-4e0b-4090-aeaf-5a6a9a5b902f"
st = login_session("ST7301", "9111107301")
if sys.argv[1] == "setup":
    cid = st.post(f"{CP}/clients", json={"name": "TEST CP ST UI Probe", "portal_name": "ST UI Probe"}).json()["client"]["id"]
    open("/tmp/cp_st_cid", "w").write(cid)
    print(st.put(f"{CP}/tag/site/{P13}", json={"client_id": cid}).status_code,
          st.put(f"{CP}/admin/clients/{cid}/portal", json={"enabled": True, "reports": ["subcontract.report"], "downloads": True}).status_code,
          st.put(f"{CP}/admin/switch", json={"enabled": True}).status_code)
    key = st.post(f"{CP}/admin/clients/{cid}/keys/create").json()["key"]
    print(requests.post(f"{CP}/v1/open-link", headers={"X-SitePe-Key": key}, json={"staff_name": "TEST ST Desk"}).json()["url"])
else:
    cid = open("/tmp/cp_st_cid").read().strip()
    print(st.post(f"{CP}/admin/clients/{cid}/keys/revoke").status_code, st.put(f"{CP}/tag/site/{P13}", json={"client_id": None}).status_code,
          st.delete(f"{CP}/clients/{cid}").status_code, st.put(f"{CP}/admin/switch", json={"enabled": False}).status_code)
