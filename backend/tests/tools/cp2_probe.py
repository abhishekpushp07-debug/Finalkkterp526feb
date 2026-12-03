"""Client Portal Phase 2 probe (preview): opens the TEST client and prints the three party reports as the client sees them."""
import json
import os
import sys

import requests

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from auth_session_helper import login_session  # noqa: E402

API = [line.split("=", 1)[1].strip() for line in open("/app/frontend/.env") if line.startswith("REACT_APP_BACKEND_URL")][0] + "/api"
CO, PHONE = os.environ.get("CP_CO", "FU1750"), os.environ.get("CP_PHONE", "9017532522")
NAME = os.environ.get("CP_NAME", "TEST CP Alpha Infra Pvt Ltd")
SITE = os.environ.get("CP_SITE", "773bec4c-ef2f-417a-a70d-353efdfb07d7")
TICKS = ["current-status", "site-cost", "cash-day-book", "subcontract.report", "subcontract.cards", "total-party-dues", "dues-advance-book", "ledger"]


def main():
    s = login_session(CO, PHONE)
    rows = s.get(f"{API}/client-portal/clients").json()["clients"]
    client = next((c for c in rows if c["name"] == NAME), None) or s.post(f"{API}/client-portal/clients", json={"name": NAME}).json()["client"]
    cid = client["id"]
    if "--clean" in sys.argv:
        s.post(f"{API}/client-portal/admin/clients/{cid}/keys/revoke")
        s.put(f"{API}/client-portal/tag/site/{SITE}", json={"client_id": None})
        print(s.delete(f"{API}/client-portal/clients/{cid}").json())
        s.put(f"{API}/client-portal/admin/switch", json={"enabled": False})
        return
    s.put(f"{API}/client-portal/tag/site/{SITE}", json={"client_id": cid})
    print(s.put(f"{API}/client-portal/admin/clients/{cid}/portal", json={"enabled": True, "reports": TICKS, "downloads": True, "website": ""}).json())
    s.put(f"{API}/client-portal/admin/switch", json={"enabled": True})
    r = s.post(f"{API}/client-portal/admin/clients/{cid}/keys/create")
    key = (r if r.status_code != 409 else s.post(f"{API}/client-portal/admin/clients/{cid}/keys/rotate")).json()["key"]
    url = requests.post(f"{API}/client-portal/v1/open-link", headers={"X-SitePe-Key": key}, json={"staff_name": "Probe"}).json()["url"]
    tok = requests.post(f"{API}/client-portal/v1/session", json={"code": url.split("c=")[1]}).json()["token"]
    json.dump({"token": tok, "client": cid}, open(f"/tmp/cp2_{CO}.json", "w"))
    print("saved", cid)


if __name__ == "__main__":
    main()
