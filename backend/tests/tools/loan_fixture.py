"""Phase 3 loans fixture (ST7301 LOAN00001, TEST data). Run `make` once (writes /app/test_reports/salrj/loans.json), then `reject`
(Step Checker first reject, Step Checker Two final). L1 bank repayment 50 (loan face), L2 cash repayment 30 from TEST P9 Office Cash
(payments face), LR3 the reversal of bank repayment L3 40, D1 cash drawdown 70 into TEST P9 Office Cash (if the loan allows it)."""
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))
from auth_session_helper import BASE_URL, login_session  # noqa: E402
from rj_fixture import decide  # noqa: E402

OUT = "/app/test_reports/salrj/loans.json"
API = f"{BASE_URL}/api"
LOAN = "5486805c-fd8c-46f2-9789-f9874e6a9669"
WALLET = "6a1cab7b-4948-4cc7-8121-d01a2a8f6c70"
TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).date().isoformat()


def ok(r):
    assert r.status_code == 200, f"{r.status_code} {r.text[:300]}"
    return r.json()


if sys.argv[1] == "make":
    if os.path.exists(OUT):
        sys.exit(f"{OUT} exists")
    owner = login_session("ST7301", "9111107301")
    bank = ok(owner.get(f"{API}/bank-accounts", params={"limit": 200}))["accounts"][0]["id"]

    def pay(amount, cash=False):
        return ok(owner.post(f"{API}/loans-v2/{LOAN}/payments", json={"date": TODAY, "amount_total": amount, "allocation_interest": amount, "allocation_principal": 0,
                  **({"pay_from_wallet_id": WALLET} if cash else {"bank_account_id": bank}), "remarks": "TEST loanrj fixture"}))["payment"]
    fx = {"L1": pay(50), "L2": pay(30, cash=True), "L3": pay(40)}
    rev = ok(owner.post(f"{API}/loans-v2/{LOAN}/payments/{fx['L3']['id']}/reverse", json={"date": TODAY, "reason": "TEST loanrj reverse"}))
    fx["LR3"] = rev["payment"]
    d = owner.post(f"{API}/loans-v2/{LOAN}/disbursements", json={"date": TODAY, "amount": 70, "is_cash": True, "reference": "TEST loanrj", "remarks": "TEST loanrj drawdown"})
    fx["D1"] = d.json().get("disbursement") if d.status_code == 200 else None
    print("drawdown", d.status_code, d.text[:200])
    json.dump({k: v["id"] if v else None for k, v in fx.items()} | {"L2_line": fx["L2"]["source_payment_id"]}, open(OUT, "w"), indent=1)
    print(open(OUT).read())
else:
    fx = json.load(open(OUT))
    picks = [("loan_payments_v2", fx["L1"]), ("payments", fx["L2_line"]), ("loan_payments_v2", fx["LR3"])] + ([("loan_disbursements_v2", fx["D1"])] if fx.get("D1") else [])
    first, second = login_session("ST7301", "9111107303"), login_session("ST7301", "9111107304")
    decide(first, picks, "first reject")
    decide(second, picks, "second opinion, final")
