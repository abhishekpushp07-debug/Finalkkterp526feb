"""Phase 12 write probe: a throwaway company's Owner (attacker, PR1212) sends every write route that takes an id in its
address, filled with ANOTHER company's ids (victim DA2698), and a minimal body built from the API's own schema.
Nothing may succeed, and the victim company must be byte-for-byte unchanged afterwards (fingerprint before / after).
Destructive whole-company routes are left out here and reviewed by hand (see SKIP)."""
import asyncio
import hashlib
import json
import os
import re
import sys
import uuid
from pathlib import Path

import httpx
from dotenv import load_dotenv
from pymongo import MongoClient

sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/backend/tests")
os.chdir("/app/backend")
from auth_session_helper import login_session, preview_pin  # noqa: E402

load_dotenv("/app/backend/.env")
BASE = "http://localhost:8001"
STATE = Path("/app/test_reports/p12_probe_company.json")
VICTIM = "DA2698"
SKIP = ("restore", "company-reset", "factory-reset", "/api/ceo/", "/api/seed/", "/api/ci/", "backups/import", "backups/run", "cache/flush")
SOURCE = {"site_id": "sites", "party_id": "parties", "item_id": "items", "account_id": "bank_accounts", "bill_id": "bills",
          "payment_id": "payments", "challan_id": "challans", "unit_id": "units", "category_id": "item_categories", "project_id": "projects",
          "user_id": "users", "designation_id": "designations", "entry_id": "bills", "entity_id": "bills", "record_id": "bills",
          "transaction_id": "stock_transactions", "role_id": "roles"}
FIXED = {"module": "bills", "kind": "bill", "action": "probe", "fmt": "xlsx", "month": "2026-11", "index": "0", "filename": "probe.pdf", "report_id": "bank-book"}
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def attacker():
    if not STATE.exists():
        r = httpx.post(f"{BASE}/api/auth/signup/company", json={"company_name": "Probe Audit Co", "phone": "9313112120", "owner_name": "TEST P12 Probe Owner",
                                                                  "owner_digits_4": "1212", "pin": preview_pin(), "confirm_pin": preview_pin()}, timeout=60)
        assert r.status_code == 200, r.text[:300]
        STATE.write_text(json.dumps({"code": "PR1212", "phone": "9313112120"}))
    s = json.loads(STATE.read_text())
    return login_session(s["code"], s["phone"]).headers["Authorization"]


def fingerprint(cid):
    out = {}
    for name in sorted(db.list_collection_names()):
        docs = list(db[name].find({"company_id": cid}).sort("_id", 1))
        if docs:
            out[name] = hashlib.sha256(json.dumps(docs, default=str, sort_keys=True).encode()).hexdigest()
    return out


def example(schema, spec, depth=0):
    if "$ref" in schema:
        return example(spec["components"]["schemas"][schema["$ref"].split("/")[-1]], spec, depth)
    for key in ("anyOf", "oneOf", "allOf"):
        if key in schema:
            options = [o for o in schema[key] if o.get("type") != "null"] or schema[key]
            return example(options[0], spec, depth)
    if "enum" in schema:
        return schema["enum"][0]
    kind = schema.get("type")
    if kind == "object" or "properties" in schema:
        if depth > 4:
            return {}
        return {k: example(v, spec, depth + 1) for k, v in schema.get("properties", {}).items() if k in schema.get("required", [])}
    if kind == "array":
        return []
    if kind in ("number", "integer"):
        return 1
    if kind == "boolean":
        return False
    fmt = schema.get("format", "")
    return "2026-12-05" if fmt == "date" else "probe"


async def main():
    import server
    spec = server.app.openapi()
    token = attacker()
    victim = db.companies.find_one({"code": VICTIM}, {"_id": 0, "id": 1})["id"]
    ids = {}
    for name, coll in SOURCE.items():
        doc = db[coll].find_one({"company_id": victim}, {"_id": 0, "id": 1}, sort=[("created_at", -1)])
        ids[name] = doc["id"] if doc else str(uuid.uuid4())
    before = fingerprint(victim)
    policies = json.load(open("/root/sal/p12/live_policies.json"))
    routes = sorted(k for k, v in policies.items() if not k.startswith("GET ") and v["kind"] in ("business", "self") and "{" in k
                    and not any(s in k for s in SKIP))
    report = {"routes": len(routes), "status": {}, "succeeded": [], "five_xx": []}
    async with httpx.AsyncClient(timeout=120) as client:
        for key in routes:
            method, path = key.split(" ", 1)
            op = spec["paths"].get(path, {}).get(method.lower(), {})
            body = None
            content = op.get("requestBody", {}).get("content", {})
            if "application/json" in content:
                body = example(content["application/json"]["schema"], spec)
            params = {p["name"]: example(p.get("schema", {}), spec) for p in op.get("parameters", []) if p["in"] == "query" and p.get("required")}
            url = BASE + re.sub(r"\{([^}]+)\}", lambda m: ids.get(m.group(1)) or FIXED.get(m.group(1), str(uuid.uuid4())), path)
            r = await client.request(method, url, json=body, params=params, headers={"Authorization": token})
            report["status"][str(r.status_code)] = report["status"].get(str(r.status_code), 0) + 1
            if r.status_code < 300:
                report["succeeded"].append({"route": key, "status": r.status_code, "body": r.text[:200]})
            elif r.status_code >= 500:
                report["five_xx"].append({"route": key, "status": r.status_code, "body": r.text[:200]})
    after = fingerprint(victim)
    report["victim_changed"] = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
    json.dump(report, open("/root/sal/p12/write_probe.json", "w"), indent=1)
    print(json.dumps({k: report[k] for k in ("routes", "status", "victim_changed")}), "succeeded", len(report["succeeded"]), "5xx", len(report["five_xx"]))


if __name__ == "__main__":
    asyncio.run(main())
