"""Pocket 9: a cash collection cannot be cancelled when its wallet no longer holds that cash on the cancel date.
Throwaway company ST7301 only. Cash is parked in a second wallet ("TEST P9 Spare Cash"), the cancel must be refused without showing
any balance, the cash comes back and the same cancel then goes through. No 30-second waits here: the deal, its collection and the
cancel are left unchecked for the checker (their ids are printed and written to the journal). Each run leaves two wallet transfers."""
import datetime
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

TAG = datetime.datetime.now().strftime("%H%M%S")
TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).date().isoformat()
OUT = f"/app/test_reports/pocket9/wallet_short_{TAG}.json"
log = {"tag": TAG, "date": TODAY, "steps": [], "fails": []}
owner = login_session("ST7301", "9111107301")


def note(name, ok, detail=""):
    log["steps"].append({"step": name, "ok": bool(ok), "detail": str(detail)[:500]})
    if not ok:
        log["fails"].append(name)
    print(("PASS " if ok else "FAIL ") + name + (f" | {str(detail)[:300]}" if detail != "" else ""), flush=True)
    json.dump(log, open(OUT, "w"), indent=1)


def get(path, **params):
    r = owner.get(f"{BASE_URL}{path}", params=params, timeout=110)
    assert r.status_code == 200, f"{path}: {r.status_code} {r.text[:200]}"
    return r.json()


def post(path, body):
    return owner.post(f"{BASE_URL}{path}", json=body, timeout=110)


def wallets():
    return {w["name"]: w for w in get("/api/roznamcha/wallets")["wallets"]}


office = wallets()["TEST P9 Office Cash"]
if "TEST P9 Spare Cash" not in wallets():
    site = next(s for s in (lambda box: box.get("sites") or box.get("data") or box)(get("/api/sites", limit=100)) if s["name"] == "S1 Site")
    r = post("/api/roznamcha/wallets", {"wallet_type": "SITE", "owner_id": site["id"], "name": "TEST P9 Spare Cash", "opening_balance": 0, "opening_date": TODAY})
    note("setup: second cash wallet 'TEST P9 Spare Cash' made on S1 Site", r.status_code == 200, r.text[:160])
spare = wallets()["TEST P9 Spare Cash"]
supplier = next(p["id"] for p in get("/api/parties", search="TEST P9 P2 Supplier", limit=50)["data"] if p["name"] == "TEST P9 P2 Supplier")
start = office["current_balance"]

deal = post("/api/p2/deals", {"deal_date": TODAY, "counterparty_party_id": supplier, "bill_amount": 1000, "commission_type": "FLAT",
            "commission_rate_or_amount": 100, "notes": f"TEST P9 wallet short {TAG}"}).json()["deal"]
got = post("/api/p2/receipts", {"p2_deal_id": deal["id"], "receipt_date": TODAY, "amount_received": 500, "mode": "cash", "cash_wallet_id": office["id"],
           "reference_no": f"P9W-{TAG}"}).json()["receipt"]
held = wallets()["TEST P9 Office Cash"]["current_balance"]
note("cash collection 500 went into the office wallet", round(held - start, 2) == 500, f"{start} -> {held}")

park = round(held - 100, 2)
r = post("/api/roznamcha/transfer", {"from_wallet_id": office["id"], "to_wallet_id": spare["id"], "amount": park, "entry_date": TODAY,
         "narration": f"TEST p9 park cash {TAG}"})
left = wallets()["TEST P9 Office Cash"]["current_balance"]
note("cash parked in the spare wallet: the office wallet holds only 100", r.status_code == 200 and left == 100, f"{r.status_code} office wallet now {left}")

body = {"action": "cancel_collection", "date": TODAY, "reason": "TEST p9 wallet me cash kam"}
r = post(f"/api/p2/receipts/{got['id']}/cancel", body)
said = r.json().get("detail") if r.headers.get("content-type", "").startswith("application/json") else r.text[:200]
note("cancel of the 500 collection is refused: the wallet does not hold 500", r.status_code == 409 and "itna cash nahi hai" in str(said), f"{r.status_code} {said}")
note("the refusal shows no balance figure", "Available" not in str(said) and not re.search(r"\d{3,}", str(said).replace("P9", "")), said)
rows = get(f"/api/p2/deals/{deal['id']}")["receipts"]
note("nothing was written by the refused cancel", len(rows) == 1 and not rows[0].get("reversal_date") and wallets()["TEST P9 Office Cash"]["current_balance"] == 100,
     f"rows {len(rows)}, office wallet {wallets()['TEST P9 Office Cash']['current_balance']}")

r = post("/api/roznamcha/transfer", {"from_wallet_id": spare["id"], "to_wallet_id": office["id"], "amount": park, "entry_date": TODAY,
         "narration": f"TEST p9 cash back {TAG}"})
note("cash brought back to the office wallet", r.status_code == 200 and wallets()["TEST P9 Office Cash"]["current_balance"] == held, r.text[:120])
r = post(f"/api/p2/receipts/{got['id']}/cancel", body)
minus = r.json().get("receipt") or {}
end = wallets()
note("the same cancel now goes through and the wallet is back where it started", r.status_code == 200 and end["TEST P9 Office Cash"]["current_balance"] == start
     and end["TEST P9 Spare Cash"]["current_balance"] == spare["current_balance"], f"{r.status_code} office {end['TEST P9 Office Cash']['current_balance']} (start {start})")
log["left_unchecked"] = [["p2_deals", deal["id"], deal["deal_no"]], ["p2_receipts", got["id"], got["receipt_no"]], ["p2_receipts", minus.get("id"), minus.get("receipt_no")]]
json.dump(log, open(OUT, "w"), indent=1)
print("LEFT UNCHECKED:", log["left_unchecked"], flush=True)
print("DONE fails:", log["fails"], "| journal", OUT, flush=True)
