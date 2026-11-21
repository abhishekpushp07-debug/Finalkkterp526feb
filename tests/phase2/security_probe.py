"""Step 19 security probes (preview only). Read-only against FU1750/JO2026; any write attempt targets throwaway ST7301
with an under-privileged user and an empty body, so even a broken guard could not change money.
Run: python3 tests/phase2/security_probe.py   (the brute-force probe is last; it locks this IP's logins for 5 min)"""
import base64
import json
import os
import re
import subprocess
import sys
import time

import requests
from dotenv import dotenv_values
from pymongo import MongoClient

sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import BASE_URL, login_session  # noqa: E402

env = dotenv_values("/app/backend/.env")
DB = MongoClient(env["MONGO_URL"])[env["DB_NAME"]]
CID = {c["code"]: c["id"] for c in DB.companies.find({}, {"_id": 0, "code": 1, "id": 1})}
rows = []


def check(area, name, ok, info=""):
    rows.append({"area": area, "probe": name, "pass": bool(ok), "info": str(info)[:160]})
    print("PASS" if ok else "FAIL", area, "|", name, "|", str(info)[:160])


def one(collection, code):
    doc = DB[collection].find_one({"company_id": CID[code]}, {"_id": 0, "id": 1})
    return doc and doc["id"]


def forge(token, **claims):
    head, body, sig = token.split(".")
    pad = body + "=" * (-len(body) % 4)
    data = {**json.loads(base64.urlsafe_b64decode(pad)), **claims}
    new = base64.urlsafe_b64encode(json.dumps(data).encode()).decode().rstrip("=")
    return f"{head}.{new}.{sig}"


def main():
    anon = requests.Session()
    fu_owner = login_session("FU1750", "9017532522")
    jo_owner = login_session("JO2026", "9000000201")
    noaccess = login_session("JO2026", "9000000209")
    site_a = login_session("FU1750", "9017532602")
    st_low = login_session("ST7301", "9111107302")
    token = fu_owner.headers["Authorization"].split()[1]

    # 1. Session / token
    for path in ["/api/auth/me", "/api/bills", "/api/payments", "/api/reports/site-profit", "/api/documents/status", "/api/admin/backups"]:
        check("session", f"no token {path}", anon.get(BASE_URL + path).status_code == 401)
    bad = {"Authorization": f"Bearer {token[:-4]}AAAA"}
    check("session", "tampered signature", anon.get(BASE_URL + "/api/auth/me", headers=bad).status_code == 401)
    forged = forge(token, company_id=CID["JO2026"])
    check("session", "forged company claim", anon.get(BASE_URL + "/api/bills", headers={"Authorization": f"Bearer {forged}"}).status_code == 401)
    none_alg = base64.urlsafe_b64encode(b'{"alg":"none","typ":"JWT"}').decode().rstrip("=") + "." + token.split(".")[1] + "."
    check("session", "alg=none token", anon.get(BASE_URL + "/api/auth/me", headers={"Authorization": f"Bearer {none_alg}"}).status_code == 401)
    ceo = forge(token, is_ceo=True, user_id="ceo-sitepe-system")
    check("session", "forged CEO claim", anon.get(BASE_URL + "/api/ceo/backups", headers={"Authorization": f"Bearer {ceo}"}).status_code in (401, 403))
    check("session", "company token on CEO route", fu_owner.get(BASE_URL + "/api/ceo/backups").status_code in (401, 403))

    # 2. Company isolation (JO2026 owner reads FU1750 ids)
    for coll, path in [("bills", "/api/bills/{}"), ("payments", "/api/payments/{}"), ("challans", "/api/challans/{}"),
                       ("expenses", "/api/expenses/{}"), ("govt_receipts", "/api/receipts/{}"), ("p2_deals", "/api/p2/deals/{}"),
                       ("parties", "/api/parties/{}")]:
        eid = one(coll, "FU1750")
        if not eid:
            continue
        r = jo_owner.get(BASE_URL + path.format(eid))
        check("isolation", f"JO owner -> FU {coll}", r.status_code in (403, 404), r.status_code)
        d = jo_owner.get(f"{BASE_URL}/api/documents/entries/{coll}/{eid}") if coll in ("bills", "payments", "challans", "expenses", "govt_receipts", "p2_deals") else None
        if d is not None:
            check("isolation", f"JO owner -> FU {coll} photos", d.status_code in (403, 404), d.status_code)
    sites = jo_owner.get(BASE_URL + "/api/sites").json()
    site_rows = sites if isinstance(sites, list) else sites.get("sites") or []
    fu_sites = {s["id"] for s in DB.sites.find({"company_id": CID["FU1750"]}, {"_id": 0, "id": 1})}
    check("isolation", "JO site list has no FU sites", not any(s.get("id") in fu_sites for s in site_rows), len(site_rows))
    lists = jo_owner.get(BASE_URL + "/api/bills", params={"limit": 200}).json()
    items = lists.get("bills") or lists.get("items") or []
    check("isolation", "JO bill list has no FU rows", all(b.get("company_id") in (None, CID["JO2026"]) for b in items), len(items))
    check("isolation", "file path other company", jo_owner.get(f"{BASE_URL}/api/files/{CID['FU1750']}/x.jpg").status_code == 404)
    check("isolation", "file path traversal", jo_owner.get(f"{BASE_URL}/api/files/{CID['JO2026']}/..%2F..%2Fetc%2Fpasswd").status_code in (400, 404))

    # 3. Roles: no-access employee and site viewer
    for path in ["/api/bills", "/api/payments", "/api/reports/site-profit", "/api/employee-tracking/summary", "/api/access-control/users",
                 "/api/admin/backups", "/api/users", "/api/admin/backups/live/excel"]:
        r = noaccess.get(BASE_URL + path)
        check("roles", f"no-access GET {path}", r.status_code == 403, r.status_code)
    b_site = DB.sites.find_one({"company_id": CID["FU1750"], "name": {"$regex": "B$"}}, {"_id": 0, "id": 1})
    if b_site:
        bill_b = DB.bills.find_one({"company_id": CID["FU1750"], "site_id": b_site["id"]}, {"_id": 0, "id": 1})
        if bill_b:
            r = site_a.get(f"{BASE_URL}/api/bills/{bill_b['id']}")
            check("roles", "site A viewer -> site B bill", r.status_code in (403, 404), r.status_code)
    st_user = DB.users.find_one({"company_id": CID["ST7301"], "phone": "9111107302"}, {"_id": 0, "id": 1})
    for method, path in [("post", "/api/access-control/roles"), ("put", f"/api/access-control/users/{st_user['id']}"),
                         ("put", f"/api/users/{st_user['id']}"), ("post", "/api/users/approve"), ("post", "/api/admin/company-reset"),
                         ("post", "/api/admin/factory-reset"), ("post", "/api/admin/backups/run"), ("post", "/api/admin/jobs/create"),
                         ("post", "/api/admin/summary-rebuild")]:
        r = getattr(st_low, method)(BASE_URL + path, json={})
        check("roles", f"low user {method.upper()} {path.split('/api/')[1][:40]}", r.status_code in (401, 403), r.status_code)
    me = st_low.get(BASE_URL + "/api/auth/me").json()
    check("roles", "self-escalation blocked (still not owner)", not (me.get("user") or me).get("is_owner"))

    # 4. Input abuse
    r = anon.post(BASE_URL + "/api/auth/login", json={"company_code": {"$ne": ""}, "phone": {"$ne": ""}})
    check("input", "NoSQL operator in login", r.status_code == 422, r.status_code)
    r = fu_owner.get(BASE_URL + "/api/bills", params={"limit": 999999})
    check("input", "huge page size clamped", r.status_code == 200 and len((r.json().get("bills") or [])) <= 1000, r.status_code)
    r = fu_owner.get(BASE_URL + "/api/parties", params={"search": "a.*(" * 50})
    check("input", "regex-breaking search", r.status_code in (200, 400, 422), r.status_code)

    # 5. Transport / headers / CORS
    r = anon.get(BASE_URL + "/api/health", headers={"Origin": "https://evil.example"})
    allow, cred = r.headers.get("access-control-allow-origin"), r.headers.get("access-control-allow-credentials")
    # Bearer tokens live in the app, not in cookies: a wildcard without credentials cannot read anyone's data.
    check("headers", "CORS never pairs an origin with credentials", cred != "true", f"origin={allow} credentials={cred}")
    r = fu_owner.get(BASE_URL + "/api/auth/me")
    check("headers", "nosniff on API", r.headers.get("x-content-type-options") == "nosniff", r.headers.get("x-content-type-options"))
    body = json.dumps(r.json())
    check("secrets", "me response has no secret fields", not re.search(r'"(password|hashed|secret|otp)[a-z_]*"\s*:', body, re.I))
    for leak in ["/.env", "/backend/.env", "/api/.env", "/static/js/../../.env"]:
        r = anon.get(BASE_URL + leak)
        check("secrets", f"{leak} not served", "MONGO_URL" not in r.text and "JWT_SECRET" not in r.text, r.status_code)
    tracked = subprocess.run(["git", "-C", "/app", "ls-files"], capture_output=True, text=True).stdout.split()
    check("secrets", "no .env tracked in git", not any(p.endswith(".env") for p in tracked))
    secret_values = [v for k, v in env.items() if k in ("JWT_SECRET_KEY", "BACKUP_ENCRYPTION_KEY", "WEBHOOK_CRON_SECRET", "EMERGENT_LLM_KEY") and v and len(v) > 12]
    hits = subprocess.run(["grep", "-rlF", *sum([["-e", v] for v in secret_values], []), "/app/frontend/build", "/app/frontend/src"],
                          capture_output=True, text=True).stdout.strip()
    check("secrets", "no secret value in frontend bundle/src", not hits, hits[:120])

    # 6. Brute force (last: locks this IP's logins for 5 minutes)
    codes = []
    for i in range(14):
        codes.append(anon.post(BASE_URL + "/api/auth/login", json={"company_code": "ZZ0000", "phone": f"90000{i:05d}"}).status_code)
    check("login", "brute force hits 429", 429 in codes, codes)
    passed = sum(r["pass"] for r in rows)
    os.makedirs("/app/test_reports/phase2", exist_ok=True)
    json.dump({"passed": passed, "total": len(rows), "rows": rows, "at": time.strftime("%Y-%m-%d %H:%M")},
              open("/app/test_reports/phase2/step19_security.json", "w"), indent=1)
    print(f"RESULT {passed}/{len(rows)}")


if __name__ == "__main__":
    main()
