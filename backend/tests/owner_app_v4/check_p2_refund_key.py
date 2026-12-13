"""Roadmap sweep R-BUG-071: one refund save answered twice (lost answer, reload, same key) makes one entry. ST7301 only."""
import sys
import uuid

sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import BASE_URL, login_session  # noqa: E402

BAD = []


def ok(cond, label):
    print("PASS" if cond else "FAIL", label)
    cond or BAD.append(label)


s = login_session("ST7301", "9111107301")
API = f"{BASE_URL}/api"
banks = s.get(f"{API}/bank-accounts").json()
bank = next(b for b in (banks if isinstance(banks, list) else banks.get("accounts") or banks.get("bank_accounts") or []) if b.get("id"))
tag = f"TEST idem 071 {uuid.uuid4().hex[:6]}"
body = {"site_id": "", "income_source": "Income Tax Refund", "received_from": "TEST ITD", "income_date": "2026-12-12", "payment_mode": "bank",
        "cash_amount": 0, "bank_amount": 1, "bank_account_id": bank["id"], "reference_no": tag, "remarks": tag, "refund_fy": "2024-25"}
key = str(uuid.uuid4())
r1 = s.post(f"{API}/other-income/entries", json=body, headers={"Idempotency-Key": key})
print("first", r1.status_code, r1.text[:200])
r2 = s.post(f"{API}/other-income/entries", json=body, headers={"Idempotency-Key": key})
print("again", r2.status_code, r2.text[:200])
ok(r1.status_code == 200 and r2.status_code == 200, "both answers 200")
id1, id2 = (r.json().get("entry", {}).get("id") for r in (r1, r2))
ok(id1 and id1 == id2, "the same entry answered twice")
rows = [e for e in s.get(f"{API}/other-income/entries", params={"date_from": "2026-12-12", "date_to": "2026-12-12"}).json().get("entries", [])
        if e.get("reference_no") == tag]
ok(len(rows) == 1, f"one entry saved ({len(rows)})")
r3 = s.post(f"{API}/other-income/entries", json={**body, "remarks": tag + " changed"}, headers={"Idempotency-Key": key})
print("same key, other body", r3.status_code, r3.text[:160])
ok(r3.status_code in (409, 422), "same key with a different entry is refused")
print("BAD", len(BAD), BAD)
sys.exit(1 if BAD else 0)
