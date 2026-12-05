"""Phase 7 fixture (ST7301, TEST data through the app's own APIs): four P2 deals for the Rejected rule + cancel recovery.
D1 bank collection C1 (C1 to be Rejected) · D2 cash collection C2 cancelled by X2 (X2 to be Rejected) · D3 deal cancelled (cancel to be
Rejected) · D4 bank collection C4 (D4 to be Rejected). Writes /app/test_reports/p2rj/fixture.json. Run once."""
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

OUT = "/app/test_reports/p2rj/fixture.json"
TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).date().isoformat()
os.makedirs(os.path.dirname(OUT), exist_ok=True)
if os.path.exists(OUT):
    sys.exit(f"{OUT} exists: fixture already made")
owner = login_session("ST7301", "9111107301")


def call(method, path, body=None, **params):
    r = owner.request(method, f"{BASE_URL}{path}", json=body, params=params, timeout=110)
    assert r.status_code == 200, f"{method} {path}: {r.status_code} {r.text[:300]}"
    return r.json()


WALLET = call("GET", "/api/p2/collection-options")["wallets"][0]["id"]
BANK = call("GET", "/api/bank-accounts", limit=200)["accounts"][0]["id"]
SUPPLIER = next(p["id"] for p in call("GET", "/api/parties", search="TEST P9 P2 Supplier", limit=50)["data"] if p["name"] == "TEST P9 P2 Supplier")


def deal(tag):
    return call("POST", "/api/p2/deals", {"deal_date": TODAY, "counterparty_party_id": SUPPLIER, "bill_amount": 1000, "commission_type": "PERCENT",
                                          "commission_rate_or_amount": 3, "notes": f"TEST P2RJ {tag}"})["deal"]["id"]


def collect(deal_id, amount, mode):
    body = {"p2_deal_id": deal_id, "receipt_date": TODAY, "amount_received": amount, "mode": mode, "reference_no": f"TEST P2RJ {deal_id[:6]}",
            "remarks": "TEST P2RJ", **({"cash_wallet_id": WALLET} if mode == "cash" else {"bank_account_id": BANK})}
    return call("POST", "/api/p2/receipts", body)["receipt"]["id"]


fx = {"date": TODAY, "wallet": WALLET, "bank": BANK}
fx["D1"] = deal("D1")
fx["C1"] = collect(fx["D1"], 500, "bank")
fx["D2"] = deal("D2")
fx["C2"] = collect(fx["D2"], 300, "cash")
fx["X2"] = call("POST", f"/api/p2/receipts/{fx['C2']}/cancel", {"action": "cancel_collection", "date": TODAY, "reason": "TEST P2RJ cancel"})["receipt"]["id"]
fx["D3"] = deal("D3")
call("POST", f"/api/p2/deals/{fx['D3']}/cancel", {"action": "cancel_recorded_posting", "date": TODAY, "reason": "TEST P2RJ deal cancel"})
fx["D4"] = deal("D4")
fx["C4"] = collect(fx["D4"], 200, "bank")
json.dump(fx, open(OUT, "w"), indent=1)
print(json.dumps(fx, indent=1))
