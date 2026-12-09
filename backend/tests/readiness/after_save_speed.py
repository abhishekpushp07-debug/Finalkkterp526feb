"""Plan 10 Dec speed check (Preview, live server): right after a save, how fast do Home and the Dues Book open (server time, Server-Timing)?
Each round = one small EMD jama in ST7301 / WA2606 (allowed test data, nothing deleted), then the person opens Home and the Dues Book after a pause."""
import json
import os
import statistics
import sys
import time
import uuid

import requests

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
sys.path.insert(0, "/app/backend/tests/loadtest")
import fixture  # noqa: E402
from dotenv import load_dotenv  # noqa: E402
load_dotenv("/app/backend/.env")
from auth import create_access_token  # noqa: E402

API = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0] + "/api"
db = fixture.mongo()
ROUNDS = int(sys.argv[1]) if len(sys.argv) > 1 else 8
PAUSES = (0.6, 1.2, 2.5)


def server_ms(r):
    for part in r.headers.get("server-timing", "").split(","):
        if part.strip().startswith("total;dur="):
            return float(part.split("dur=")[1])
    return None


def p95(xs):
    xs = sorted(xs)
    return xs[max(0, int(round(0.95 * len(xs))) - 1)] if xs else None


def company(code):
    c = db.companies.find_one({"code": code})
    u = db.users.find_one({"company_id": c["id"], "is_owner": True})
    h = {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": c["id"], "pv": u.get("pin_version", 0)})}
    pay = db.payments.find_one({"company_id": c["id"], "payment_purpose": "deposit", "deposit_kind": "emd", "is_deleted": {"$ne": True}}) or \
        db.payments.find_one({"company_id": c["id"], "payment_type": "supplier", "party_type": "supplier", "is_deleted": {"$ne": True}, "site_id": {"$ne": None}}, sort=[("created_at", -1)])
    bank = db.bank_accounts.find_one({"company_id": c["id"], "status": "active"}, {"id": 1})["id"]
    return c, h, pay, bank


def run(code):
    c, h, pay, bank = company(code)
    s = requests.Session()
    out = {"save": [], "home": [], "dues": [], "errors": 0, "requests": 0}
    for path in ("home/showcase", "dues-advance-book"):
        s.get(f"{API}/{path}", headers=h, timeout=60)
    for i in range(ROUNDS):
        body = {"payment_date": "2026-12-06", "payment_type": "supplier", "site_id": pay["site_id"], "party_id": pay["party_id"], "party_type": pay.get("party_type", "government"),
                "bank_account_id": bank, "amount": 50 + i, "reference_no": f"EMD-SPD-{uuid.uuid4().hex[:6]}", "remarks": "Speed after save test",
                **({"payment_purpose": "deposit", "deposit_kind": "emd", "expected_return_date": "2027-03-31"} if pay.get("deposit_kind") else {})}
        r = s.post(f"{API}/payments", json=body, headers={**h, "Idempotency-Key": str(uuid.uuid4())}, timeout=60)
        out["requests"] += 1
        out["errors"] += r.status_code >= 400
        out["save"].append(server_ms(r))
        time.sleep(PAUSES[i % len(PAUSES)])
        for key, path in (("home", "home/showcase"), ("dues", "dues-advance-book")):
            r = s.get(f"{API}/{path}", headers=h, timeout=60)
            out["requests"] += 1
            out["errors"] += r.status_code >= 400
            out[key].append(server_ms(r))
        r = s.get(f"{API}/dues-advance-book", headers=h, timeout=60)   # the repeat open
        out.setdefault("repeat", []).append(server_ms(r))
        out["requests"] += 1
    return {k: {"p95": p95(v), "median": round(statistics.median(v)), "all": v} if isinstance(v, list) else v for k, v in out.items()}


if __name__ == "__main__":
    print(json.dumps({code: run(code) for code in ("ST7301", "WA2606")}))
