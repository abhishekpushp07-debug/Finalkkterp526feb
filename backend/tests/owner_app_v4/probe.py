"""Read-only probe of website addresses as a company's owner, over the running server: python probe.py ST7301 '/api/x?a=1' ... (JSON, cut)."""
import json
import os
import sys

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
from dotenv import load_dotenv  # noqa: E402

load_dotenv("/app/backend/.env")
import httpx  # noqa: E402
from pymongo import MongoClient  # noqa: E402

from auth import create_access_token  # noqa: E402

CUT = int(os.environ.get("CUT", "3000"))
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
BASE = "http://127.0.0.1:8001"


def headers(code, who=None):
    c = db.companies.find_one({"code": code})
    u = db.users.find_one({"company_id": c["id"], **({"id": who} if who else {"is_owner": True})})
    token = create_access_token({"user_id": u["id"], "company_id": c["id"], "pv": u.get("pin_version", 0)})
    return {"Authorization": "Bearer " + token}


def get(code, path, who=None):
    return httpx.get(BASE + path, headers=headers(code, who), timeout=240)


if __name__ == "__main__":
    for path in sys.argv[2:]:
        r = get(sys.argv[1], path, os.environ.get("WHO"))
        print("##", path, r.status_code)
        print(json.dumps(r.json(), default=str)[:CUT])


def post(code, path, body=None, who=None, key=None, method="POST"):
    h = headers(code, who)
    if key:
        h["Idempotency-Key"] = key
    return httpx.request(method, BASE + path, headers=h, json=body, timeout=240)


def put(code, path, body, who=None):
    return httpx.put(BASE + path, json=body, headers=headers(code, who), timeout=240)


def raw_put(code, path, data, who=None):
    return httpx.put(BASE + path, content=data, headers={**headers(code, who), "Content-Type": "application/octet-stream"}, timeout=240)
