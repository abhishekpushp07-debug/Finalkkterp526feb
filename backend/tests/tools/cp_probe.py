"""Client Portal probe (preview, FU1750): owner sets up a TEST client on Full175 Site A, opens the portal as the client and reads every
ready report. Prints what it finds; leaves the client set up (run with --clean to take it all back)."""
import json
import os
import re
import sys

import requests

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from auth_session_helper import login_session  # noqa: E402

API = [line.split("=", 1)[1].strip() for line in open("/app/frontend/.env") if line.startswith("REACT_APP_BACKEND_URL")][0] + "/api"
CO, PHONE = os.environ.get("CP_CO", "FU1750"), os.environ.get("CP_PHONE", "9017532522")
SITE_A = os.environ.get("CP_SITE", "784cea58-f95f-4a1a-9ecb-b02c01269803")
SITE_B = os.environ.get("CP_OUT", "773bec4c-ef2f-417a-a70d-353efdfb07d7")
NAME = "TEST CP Alpha Infra Pvt Ltd"


def ok(r, code=200):
    assert r.status_code == code, (r.status_code, r.text[:400])
    return r.json() if "json" in r.headers.get("content-type", "") else r


def strings(node, out):
    if isinstance(node, str):
        out.append(node)
    elif isinstance(node, list):
        for x in node:
            strings(x, out)
    elif isinstance(node, dict):
        for v in node.values():
            strings(v, out)
    return out


def main():
    s = login_session(CO, PHONE)
    rows = ok(s.get(f"{API}/client-portal/clients"))["clients"]
    client = next((c for c in rows if c["name"] == NAME), None) or ok(s.post(f"{API}/client-portal/clients", json={"name": NAME, "portal_name": "Alpha Infra"}))["client"]
    cid = client["id"]
    if "--clean" in sys.argv:
        ok(s.post(f"{API}/client-portal/admin/clients/{cid}/keys/revoke"))
        ok(s.put(f"{API}/client-portal/tag/site/{SITE_A}", json={"client_id": None}))
        print(ok(s.delete(f"{API}/client-portal/clients/{cid}")))
        ok(s.put(f"{API}/client-portal/admin/switch", json={"enabled": False}))
        return
    print("tag", ok(s.put(f"{API}/client-portal/tag/site/{SITE_A}", json={"client_id": cid})))
    ov = ok(s.get(f"{API}/client-portal/admin/overview"))
    ready = [r["id"] for g in ov["reports"] for r in g["reports"] if r["state"] == "ready"]
    print("ready", ready)
    print(ok(s.put(f"{API}/client-portal/admin/clients/{cid}/portal", json={"enabled": True, "reports": ready, "downloads": True, "website": "https://example.com"})))
    print(ok(s.put(f"{API}/client-portal/admin/switch", json={"enabled": True})))
    r = s.post(f"{API}/client-portal/admin/clients/{cid}/keys/create")
    if r.status_code == 409:
        r = s.post(f"{API}/client-portal/admin/clients/{cid}/keys/rotate")
    key = ok(r)["key"]
    link = ok(requests.post(f"{API}/client-portal/v1/open-link", headers={"X-SitePe-Key": key}, json={"staff_name": "Test Desk <b>"}))
    code = link["url"].split("c=")[1]
    page = requests.get(link["url"])
    print("page", page.status_code, page.headers.get("content-security-policy"))
    tok = ok(requests.post(f"{API}/client-portal/v1/session", json={"code": code}))["token"]
    print("again", requests.post(f"{API}/client-portal/v1/session", json={"code": code}).status_code)
    c = requests.Session()
    c.headers["Authorization"] = f"Bearer {tok}"
    me = ok(c.get(f"{API}/client-portal/v1/me"))
    print("me", json.dumps({k: me[k] for k in ("portal_name", "prepared_by", "staff_name", "sites")}), [r["id"] for g in me["groups"] for r in g["reports"]])
    for path in ("/sites", "/client-portal/admin/overview", "/dashboard/summary", "/client-portal/clients"):
        print("blocked", path, c.get(f"{API}{path}").status_code)
    print("write", c.post(f"{API}/sites", json={"name": "x"}).status_code, c.post(f"{API}/client-portal/v1/session", json={}).status_code)
    print("other site", c.get(f"{API}/client-portal/v1/reports/current-status", params={"sites": SITE_B}).status_code)
    bad = re.compile(os.environ.get("CP_BAD", r"Full175 Site B|Full175 Office|OFFICE"), re.I)
    for rid in [r["id"] for g in me["groups"] for r in g["reports"]]:
        q = {"site": SITE_A} if rid == "site-cost" else {}
        r = c.get(f"{API}/client-portal/v1/reports/{rid}", params=q)
        if r.status_code != 200:
            print(rid, r.status_code, r.text[:200])
            continue
        body = r.json()
        found = [t for t in strings(body, []) if bad.search(t)]
        opens = [x for x in strings([b.get("rows") for b in body.get("blocks") or [] if b and b.get("type") == "table"], [])][:0]
        print(rid, "blocks", [(b.get("type"), b.get("title")) for b in body.get("blocks") or [] if b][:8], "entities", len(body.get("entities") or []), "outside", found[:3], opens)
        x = c.get(f"{API}/client-portal/v1/reports/{rid}/download/xlsx", params=q)
        p = c.get(f"{API}/client-portal/v1/reports/{rid}/download/pdf", params=q)
        print("   files", x.status_code, len(x.content), p.status_code, len(p.content))
    json.dump({"token": tok, "client": cid}, open(f"/tmp/cp_probe_{CO}.json", "w"))


if __name__ == "__main__":
    main()
