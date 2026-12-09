"""Speed pocket 6a: Dues & Advance Book kept copy (switch DUES_BOOK_CACHE_V1). SHADOW compares without changing answers; ENABLED answers
from the kept copy but a save anywhere in the company gives a fresh answer at once; DISABLED = always fresh. ST7301 test data: one EMD."""
import asyncio
import json
import os
import sys
import time
import uuid

sys.path.insert(0, "/app/backend/tests/loadtest")
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import fixture  # noqa: E402

db = fixture.mongo()
import httpx  # noqa: E402
import dues_book  # noqa: E402
from auth import create_access_token  # noqa: E402
from server import app  # noqa: E402

PARTY = "76c77928-249b-4ba4-a48e-7c01b85643dc"   # TEST government party of ST7301
SITE = "19d839b6-160b-4059-a39b-fbf5d0488528"


def same(a, b):
    return json.dumps(a, sort_keys=True, default=str) == json.dumps(b, sort_keys=True, default=str)


async def main():
    out = {}
    c = db.companies.find_one({"code": "ST7301"})
    u = db.users.find_one({"company_id": c["id"], "is_owner": True})
    h = {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": c["id"], "pv": u.get("pin_version", 0)})}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t", timeout=120) as cl:
        get = lambda: cl.get("/api/dues-advance-book", headers=h)  # noqa: E731
        os.environ["FLAG_DUES_BOOK_CACHE_V1"] = "SHADOW"
        before = dict(dues_book.SHADOW)
        shadow = [(await get()).json() for _ in range(3)]
        out["1 SHADOW: compared, no mismatch, same answers"] = (dues_book.SHADOW["compared"] - before["compared"] >= 2,
                                                                dues_book.SHADOW["mismatch"] == before["mismatch"], same(shadow[0], shadow[2]))
        os.environ["FLAG_DUES_BOOK_CACHE_V1"] = "ENABLED"
        t0 = time.time(); a = (await get()).json(); t1 = time.time(); b = (await get()).json(); t2 = time.time()
        out["2 ENABLED: kept copy = fresh answer, and quicker"] = (same(a, b), same(a, shadow[0]), round((t1 - t0) * 1000), round((t2 - t1) * 1000))
        bank = db.bank_accounts.find_one({"company_id": c["id"], "status": "active"}, {"id": 1})["id"]
        body = {"payment_date": "2026-12-05", "payment_type": "supplier", "site_id": SITE, "party_id": PARTY, "party_type": "government", "bank_account_id": bank,
                "amount": 777, "reference_no": f"EMD-P6A-{uuid.uuid4().hex[:6]}", "remarks": "Pocket 6a cache test", "payment_purpose": "deposit",
                "deposit_kind": "emd", "expected_return_date": "2027-02-28"}
        saved = await cl.post("/api/payments", json=body, headers={**h, "Idempotency-Key": str(uuid.uuid4())})
        after = (await get()).json()
        out["3 a save: next answer is fresh at once (jama +777)"] = (saved.status_code, round(after["summary"]["jama"] - b["summary"]["jama"], 2))
        os.environ["FLAG_DUES_BOOK_CACHE_V1"] = "DISABLED"
        fresh = (await get()).json()
        out["4 DISABLED (rollback): fresh = what ENABLED answered"] = same(fresh, after)
        del os.environ["FLAG_DUES_BOOK_CACHE_V1"]
        other_c = db.companies.find_one({"code": "WA2606"})
        ou = db.users.find_one({"company_id": other_c["id"], "is_owner": True})
        oh = {"Authorization": "Bearer " + create_access_token({"user_id": ou["id"], "company_id": other_c["id"], "pv": ou.get("pin_version", 0)})}
        os.environ["FLAG_DUES_BOOK_CACHE_V1"] = "ENABLED"
        theirs = (await cl.get("/api/dues-advance-book", headers=oh)).json()
        del os.environ["FLAG_DUES_BOOK_CACHE_V1"]
        out["5 another company never gets this copy"] = (theirs["summary"]["dues"] != after["summary"]["dues"],
                                                         not any(p["id"] == PARTY for t in theirs["types"] for p in t["parties"]))
    return out


if __name__ == "__main__":
    for k, v in asyncio.run(main()).items():
        print(k, v)
