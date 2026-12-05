"""Phase 12 same-company site write probe, all inside the throwaway company PR1212 (Probe Audit Co, fictional):
fixture: two sites A / B, entries on site B (challan -> bill, bank payment), and a person limited to site A who holds every
grantable right. probe: that person sends every write route with site B's ids; site B's entries must stay byte-for-byte unchanged.
usage: p12_site_write_probe.py fixture | p12_site_write_probe.py probe"""
import asyncio
import hashlib
import json
import os
import re
import sys
import uuid
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx
import requests

sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/backend/tests")
sys.path.insert(0, "/app/backend/tests/tools")
os.chdir("/app/backend")
from auth_session_helper import BASE_URL, login_session, preview_pin  # noqa: E402
from p12_write_probe import FIXED, SKIP, STATE, db, example  # noqa: E402

API = BASE_URL + "/api"
TODAY = datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()
PERSON = "9313112121"


def ok(r):
    assert r.status_code == 200, f"{r.request.method} {r.url} {r.status_code} {r.text[:300]}"
    return r.json()


def fixture():
    state = json.loads(STATE.read_text())
    if state.get("site_b"):
        print("fixture already made", state)
        return
    owner = login_session(state["code"], state["phone"])
    post = lambda path, body=None: ok(owner.post(API + path, json=body, timeout=60))
    tag = uuid.uuid4().hex[:4].upper()
    project = post("/projects", {"name": f"P12 Project {tag}", "code": f"P12P{tag}"})["project"]
    site_a = post("/sites", {"project_id": project["id"], "name": f"P12 Site A {tag}", "code": f"P12A{tag}"})["site"]
    site_b = post("/sites", {"project_id": project["id"], "name": f"P12 Site B {tag}", "code": f"P12B{tag}"})["site"]
    unit = post("/masters/units", {"name": f"Bag {tag}", "symbol": f"bg{tag.lower()}", "unit_type": "count"})["unit"]
    cat = post("/masters/item-categories", {"name": f"Cement {tag}", "kind": "material", "unit_ids": [unit["id"]]})["category"]
    item = post("/items", {"name": f"OPC {tag}", "unit": unit["symbol"], "category_id": cat["id"]})["item"]
    party = post("/parties", {"party_type": "supplier", "name": f"TEST P12 Supplier {tag}", "assigned_site_id": site_b["id"], "item_category_ids": [cat["id"]]})["party"]
    bank = post("/bank-accounts", {"bank_name": f"P12 Bank {tag}", "account_name": "Probe", "account_no": f"8{uuid.uuid4().int % 10**11:011d}",
                                   "ifsc_code": "SBIN0000001", "opening_balance": 50000, "opening_balance_date": TODAY})["account"]
    challan = post("/challans", {"challan_date": TODAY, "site_id": site_b["id"], "party_id": party["id"], "party_type": "supplier", "company_challan_no": f"P12-{tag}",
                                 "line_items": [{"item_id": item["id"], "item_name": item["name"], "unit": unit["symbol"], "quantity": 5, "rate": 300, "amount": 1500}]})["challan"]
    post(f"/challans/{challan['id']}/approve")
    bill = post(f"/challans/{challan['id']}/convert-to-bill", {"bill_date": TODAY})["bill"]
    challan2 = post("/challans", {"challan_date": TODAY, "site_id": site_b["id"], "party_id": party["id"], "party_type": "supplier", "company_challan_no": f"P12-{tag}-2",
                                  "line_items": [{"item_id": item["id"], "item_name": item["name"], "unit": unit["symbol"], "quantity": 2, "rate": 300, "amount": 600}]})["challan"]
    payment = post("/payments", {"payment_date": TODAY, "payment_type": "supplier", "site_id": site_b["id"], "party_id": party["id"], "party_type": "supplier",
                                 "bank_account_id": bank["id"], "amount": 500, "reference_no": f"UTR{tag}"})["payment"]
    pin = preview_pin()
    r = requests.post(f"{API}/auth/signup/employee", json={"company_code": state["code"], "phone": PERSON, "name": "TEST P12 Site A Person", "pin": pin, "confirm_pin": pin}, timeout=60)
    assert r.status_code in (200, 400), r.text[:200]
    people = ok(owner.get(f"{API}/access-control/users", params={"limit": 100}, timeout=60))["users"]
    person = next(u for u in people if u["phone"] == PERSON)
    designation = next(d for d in ok(owner.get(f"{API}/designations", timeout=60))["designations"] if not d.get("is_admin") and d["name"].lower() != "super admin")
    ok(owner.post(f"{API}/users/approve", json={"user_id": person["id"], "designation_id": designation["id"], "assigned_site_ids": [site_a["id"]]}, timeout=60))
    catalog = ok(owner.get(f"{API}/access-control/catalog", timeout=60))
    rows = catalog.get("permissions") or catalog.get("catalog") or catalog
    keys = sorted(p["key"] for p in rows if not p.get("review_required") and not p.get("owner_grant_only"))
    now = ok(owner.get(f"{API}/access-control/users/{person['id']}", timeout=60))
    ok(owner.put(f"{API}/access-control/users/{person['id']}", json={"role_ids": [], "direct_permission_keys": keys, "expected_revision": now["access_revision"]}, timeout=60))
    state.update({"site_a": site_a["id"], "site_b": site_b["id"], "party_b": party["id"], "item": item["id"], "bank": bank["id"], "bill_b": bill["id"],
                  "challan_b": challan2["id"], "payment_b": payment["id"], "person_phone": PERSON, "person_id": person["id"], "keys": len(keys)})
    STATE.write_text(json.dumps(state, indent=1))
    print("fixture made", state)


def fingerprint(cid, site_b, ids):
    out = {}
    for name in sorted(db.list_collection_names()):
        docs = list(db[name].find({"company_id": cid, "$or": [{"site_id": site_b}, {"id": {"$in": ids}}, {"source_site_id": site_b}, {"destination_site_id": site_b}]}).sort("_id", 1))
        if docs:
            out[name] = hashlib.sha256(json.dumps(docs, default=str, sort_keys=True).encode()).hexdigest()
    return out


async def probe():
    import server
    spec = server.app.openapi()
    state = json.loads(STATE.read_text())
    cid = db.companies.find_one({"code": state["code"]}, {"_id": 0, "id": 1})["id"]
    token = login_session(state["code"], state["person_phone"]).headers["Authorization"]
    ids = {"site_id": state["site_b"], "bill_id": state["bill_b"], "payment_id": state["payment_b"], "challan_id": state["challan_b"],
           "entry_id": state["bill_b"], "entity_id": state["bill_b"], "record_id": state["bill_b"], "party_id": state["party_b"]}
    watched = [state[k] for k in ("site_b", "bill_b", "payment_b", "challan_b")]
    before = fingerprint(cid, state["site_b"], watched)
    policies = json.load(open("/root/sal/p12/live_policies.json"))
    routes = sorted(k for k, v in policies.items() if not k.startswith("GET ") and v["kind"] in ("business", "self") and any(f"{{{p}}}" in k for p in ids)
                    and not any(s in k for s in SKIP))
    report = {"routes": len(routes), "status": {}, "succeeded": [], "five_xx": []}
    async with httpx.AsyncClient(timeout=120) as client:
        for key in routes:
            method, path = key.split(" ", 1)
            op = spec["paths"].get(path, {}).get(method.lower(), {})
            content = op.get("requestBody", {}).get("content", {})
            body = example(content["application/json"]["schema"], spec) if "application/json" in content else None
            if isinstance(body, dict):
                body.update({k: v for k, v in (("site_id", state["site_b"]),) if k in body})
            params = {p["name"]: example(p.get("schema", {}), spec) for p in op.get("parameters", []) if p["in"] == "query" and p.get("required")}
            url = "http://localhost:8001" + re.sub(r"\{([^}]+)\}", lambda m: ids.get(m.group(1)) or FIXED.get(m.group(1), str(uuid.uuid4())), path)
            r = await client.request(method, url, json=body, params=params, headers={"Authorization": token})
            report["status"][str(r.status_code)] = report["status"].get(str(r.status_code), 0) + 1
            if r.status_code < 300:
                report["succeeded"].append({"route": key, "status": r.status_code, "body": r.text[:200]})
            elif r.status_code >= 500:
                report["five_xx"].append({"route": key, "status": r.status_code, "body": r.text[:200]})
    after = fingerprint(cid, state["site_b"], watched)
    report["site_b_changed"] = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
    json.dump(report, open("/root/sal/p12/site_write_probe.json", "w"), indent=1)
    print(json.dumps({k: report[k] for k in ("routes", "status", "site_b_changed")}), "succeeded", len(report["succeeded"]), "5xx", len(report["five_xx"]))


async def probe_create():
    """Creating with site B in the body (routes without an id in the address): every one must be refused."""
    import server
    spec = server.app.openapi()
    state = json.loads(STATE.read_text())
    token = login_session(state["code"], state["person_phone"]).headers["Authorization"]
    policies = json.load(open("/root/sal/p12/live_policies.json"))
    report = {"routes": 0, "status": {}, "succeeded": []}
    async with httpx.AsyncClient(timeout=120) as client:
        for key in sorted(k for k, v in policies.items() if k.split(" ")[0] in ("POST", "PUT", "PATCH") and v["kind"] in ("business", "self") and "{" not in k
                          and not any(s in k for s in SKIP)):
            method, path = key.split(" ", 1)
            op = spec["paths"].get(path, {}).get(method.lower(), {})
            content = op.get("requestBody", {}).get("content", {})
            if "application/json" not in content:
                continue
            schema = content["application/json"]["schema"]
            resolved = spec["components"]["schemas"][schema["$ref"].split("/")[-1]] if "$ref" in schema else schema
            fields = [f for f in ("site_id", "site_ids", "source_site_id", "destination_site_id") if f in resolved.get("properties", {})]
            if not fields:
                continue
            body = example(schema, spec)
            body.update({f: [state["site_b"]] if f == "site_ids" else state["site_b"] for f in fields})
            params = {p["name"]: example(p.get("schema", {}), spec) for p in op.get("parameters", []) if p["in"] == "query" and p.get("required")}
            r = await client.request(method, "http://localhost:8001" + path, json=body, params=params, headers={"Authorization": token})
            report["routes"] += 1
            report["status"][str(r.status_code)] = report["status"].get(str(r.status_code), 0) + 1
            if r.status_code < 300:
                report["succeeded"].append({"route": key, "status": r.status_code, "body": r.text[:200]})
    json.dump(report, open("/root/sal/p12/site_create_probe.json", "w"), indent=1)
    print(json.dumps({k: report[k] for k in ("routes", "status")}), "succeeded", len(report["succeeded"]))


if __name__ == "__main__":
    if sys.argv[1] == "fixture":
        fixture()
    else:
        asyncio.run(probe() if sys.argv[1] == "probe" else probe_create())
