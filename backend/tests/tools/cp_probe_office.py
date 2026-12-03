"""Testing-agent probe: where does 'Full175 Office' appear in the client's Current Status pages? (iteration 359)"""
import json
import os
import sys

import requests

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

CP = f"{BASE_URL}/api/client-portal"
SITE_B = "773bec4c-ef2f-417a-a70d-353efdfb07d7"


def paths(node, word, path="", out=None):
    out = [] if out is None else out
    if isinstance(node, str) and word in node:
        out.append((path, node))
    elif isinstance(node, list):
        for i, x in enumerate(node):
            paths(x, word, f"{path}[{i}]", out)
    elif isinstance(node, dict):
        for k, v in node.items():
            paths(v, word, f"{path}.{k}", out)
    return out


o = login_session("FU1750", "9017532522")
cid = o.post(f"{CP}/clients", json={"name": "TEST CP Probe Office"}).json()["client"]["id"]
try:
    o.put(f"{CP}/tag/site/{SITE_B}", json={"client_id": cid})
    o.put(f"{CP}/admin/clients/{cid}/portal", json={"enabled": True, "reports": ["current-status"], "downloads": True})
    url = o.post(f"{CP}/admin/clients/{cid}/preview").json()["url"]
    tok = requests.post(f"{CP}/v1/session", json={"code": url.split("c=")[1]}).json()["token"]
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {tok}"
    top = s.get(f"{CP}/v1/reports/current-status").json()
    for p, v in paths(top, "Full175 Office"):
        print("TOP", p, "=>", v)
    print("TOP keys", list(top.keys()))
    for b in top["entities"][0]["blocks"][3:4]:
        if "Office" in json.dumps(b):
            print(json.dumps(b)[:900])
finally:
    o.put(f"{CP}/tag/site/{SITE_B}", json={"client_id": None})
    o.delete(f"{CP}/clients/{cid}")
