"""Pocket 7 proof entry (throwaway company ST7301 only): one TEST supplier paid Rs 500 without any bill = supplier advance."""
import datetime
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

s = login_session("ST7301", "9111107301")
today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).date().isoformat()
parties = s.get(f"{BASE_URL}/api/parties", params={"search": "TEST P7 Advance Supplier", "limit": 50}, timeout=60).json()
parties = parties if isinstance(parties, list) else parties.get("data") or []
party = next((p for p in parties if p["name"] == "TEST P7 Advance Supplier"), None)
if not party:
    r = s.post(f"{BASE_URL}/api/parties", json={"party_type": "supplier", "name": "TEST P7 Advance Supplier"}, timeout=60)
    print("party", r.status_code, r.text[:200])
    party = r.json()["party"]
sites = s.get(f"{BASE_URL}/api/sites", timeout=60).json()
sites = sites if isinstance(sites, list) else sites.get("sites") or sites.get("items") or []
site = next(x for x in sites if (x.get("status") or "active").lower() == "active" and x.get("code") != "LOCKT" and "office" not in (x.get("name") or "").lower())
banks = s.get(f"{BASE_URL}/api/bank-accounts", params={"limit": 200}, timeout=60).json()
banks = banks if isinstance(banks, list) else banks.get("accounts") or banks.get("items") or banks.get("data") or []
print("site", site["name"], "banks", [b.get("name") or b.get("account_name") for b in banks][:5])
payload = {"site_id": site["id"], "party_id": party["id"], "party_type": "supplier", "amount": 500, "payment_type": "supplier", "payment_date": today,
           "remarks": "TEST pocket 7: supplier advance proof", **({"is_cash": False, "bank_account_id": banks[0]["id"]} if banks else {"is_cash": True})}
r = s.post(f"{BASE_URL}/api/payments", json=payload, timeout=60)
print("payment", r.status_code, r.text[:300])
