"""Throwaway company WK2606 with OLD-format wallet spends (made before the Wallet + Daily Kharch change).
Run once: python tests/wallet_kharch/setup_old_data.py  -> writes tests/wallet_kharch/state.json"""
import json
import sys
from pathlib import Path

import requests
from dotenv import dotenv_values

BASE = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
STATE = Path(__file__).with_name("state.json")
D1, D2, D3, D4 = "2026-11-02", "2026-11-05", "2026-11-09", "2026-11-12"
s = requests.Session()


def ok(r, label):
    if r.status_code != 200:
        sys.exit(f"{label}: {r.status_code} {r.text[:400]}")
    return r.json()


def post(path, body, label):
    return ok(s.post(f"{BASE}{path}", json=body, timeout=120), label)


def main():
    if STATE.exists():
        sys.exit("state.json exists: old data already made")
    res = ok(s.post(f"{BASE}/api/auth/signup/company", json={"company_name": "Wallet Kharch Test Co", "phone": "9111102606",
                                                             "owner_name": "WK Owner", "owner_digits_4": "2606"}, timeout=120), "signup")
    s.headers.update({"Authorization": f"Bearer {res['token']}"})
    st = {"company_code": res["company_code"], "phone": "9111102606"}
    ok(s.get(f"{BASE}/api/party-types", timeout=60), "party types")
    unit = post("/api/masters/units", {"name": "Bag WK", "symbol": "bgwk", "unit_type": "count"}, "unit")["unit"]
    cat = post("/api/masters/item-categories", {"name": "Cement WK", "kind": "material", "unit_ids": [unit["id"]]}, "cat")["category"]
    svc_unit = post("/api/masters/units", {"name": "Job WK", "symbol": "jbwk", "unit_type": "count"}, "unit2")["unit"]
    svc = post("/api/masters/item-categories", {"name": "Labour Work WK", "kind": "service", "unit_ids": [svc_unit["id"]]}, "svc")["category"]
    item = post("/api/items", {"name": "OPC WK", "category_id": cat["id"]}, "item")
    item = item.get("item", item)
    parties = {}
    for key, ptype, cats in (("supplier", "supplier", [cat["id"]]), ("subcon", "subcontractor", [svc["id"]]),
                             ("labour", "labour_contractor", [svc["id"]]), ("staff", "staff", [svc["id"]]), ("staff2", "staff", [svc["id"]])):
        p = post("/api/parties", {"party_type": ptype, "name": f"WK {key.title()}", "item_category_ids": cats}, key)
        parties[key] = p.get("party", p)
    pj = post("/api/projects", {"name": "WK Project", "code": "WKP1"}, "project")
    pj = pj.get("project", pj)
    site = post("/api/sites", {"project_id": pj["id"], "name": "WK Site A", "code": "WKSA"}, "site")
    site = site.get("site", site)
    bank = post("/api/bank-accounts", {"bank_name": "WK Bank", "account_no": "5012606001", "account_name": "WK Bank",
                                       "ifsc_code": "HDFC0002606", "opening_balance": 500000, "opening_date": "2026-11-01"}, "bank")
    bank = bank.get("account") or bank.get("bank") or bank
    line = lambda amt: [{"item_id": item["id"], "item_name": item["name"], "unit": unit["symbol"], "quantity": amt / 100, "rate": 100,
                         "amount": amt, "tax_percent": 0, "tax_amount": 0, "total_amount": amt}]
    bills = {}
    for key, amt, ptype in (("supplier", 10000, "supplier"),):
        b = post("/api/bills", {"bill_date": D1, "bill_type": "supplier_bill", "site_id": site["id"], "party_id": parties[key]["id"],
                                "party_type": ptype, "line_items": line(amt), "subtotal": amt, "total_amount": amt, "grand_total": amt}, f"bill {key}")
        bills[key] = b.get("bill", b)
    office = post("/api/roznamcha/wallets", {"wallet_type": "OFFICE", "owner_id": "office", "name": "WK Factory Cash",
                                             "opening_balance": 50000, "opening_date": "2026-11-01"}, "office wallet")["wallet"]
    ok(s.put(f"{BASE}/api/roznamcha/wallets/{office['id']}/factory-cash", timeout=60), "factory")
    staff_w = post("/api/roznamcha/wallets", {"wallet_type": "STAFF", "owner_id": parties["staff"]["id"], "name": "WK Staff Wallet",
                                              "opening_balance": 0, "opening_date": "2026-11-01"}, "staff wallet")["wallet"]
    site_w = post("/api/roznamcha/wallets", {"wallet_type": "SITE", "owner_id": site["id"], "name": "WK Site Wallet",
                                             "opening_balance": 0, "opening_date": "2026-11-01"}, "site wallet")["wallet"]
    post("/api/roznamcha/transfer", {"from_wallet_id": office["id"], "to_wallet_id": staff_w["id"], "amount": 20000, "entry_date": D1}, "t1")
    post("/api/roznamcha/transfer", {"from_wallet_id": office["id"], "to_wallet_id": site_w["id"], "amount": 5000, "entry_date": D1}, "t2")
    spends = {}
    for key, wallet, party, amt, when, catname in (("sup", staff_w, "supplier", 3000, D2, cat["name"]), ("sub", staff_w, "subcon", 2000, D2, svc["name"]),
                                                   ("lab", site_w, "labour", 1500, D3, svc["name"]), ("stf", staff_w, "staff2", 500, D3, svc["name"])):
        p = parties[party]
        spends[key] = post("/api/roznamcha/expense", {"wallet_id": wallet["id"], "amount": amt, "entry_date": when, "site_id": site["id"],
                                                      "paid_to_name": p["name"], "linked_party_id": p["id"], "linked_party_type": p["party_type"],
                                                      "category": catname, "payment_mode": "cash", "remarks": f"old {key}"}, key)["expense_id"]
    spends["chai"] = post("/api/roznamcha/expense", {"wallet_id": site_w["id"], "amount": 200, "entry_date": D3, "site_id": site["id"],
                                                     "paid_to_name": "Chai stall", "category": svc["name"], "payment_mode": "cash",
                                                     "remarks": "old no party"}, "chai")["expense_id"]
    post(f"/api/source-actions/roznamcha_expenses/{spends['lab']}", {"action": "reverse_expense", "date": D4, "reason": "galat entry"}, "reverse lab")
    post("/api/expenses", {"expense_date": D2, "site_id": site["id"], "category": svc["name"], "description": "Old bank kharch",
                           "party_id": parties["labour"]["id"], "is_cash": False, "bank_account_id": bank["id"], "amount": 700}, "dk bank")
    post("/api/expenses", {"expense_date": D3, "site_id": site["id"], "category": svc["name"], "description": "Old factory cash kharch",
                           "party_id": parties["labour"]["id"], "is_cash": True, "amount": 300}, "dk cash")
    post("/api/payments", {"payment_date": D3, "payment_type": "supplier", "site_id": site["id"], "party_id": parties["supplier"]["id"],
                           "party_type": "supplier", "bank_account_id": bank["id"], "is_cash": False, "amount": 4000}, "manual pay")
    st.update(token=res["token"], site=site, bank=bank, parties=parties, wallets={"office": office, "staff": staff_w, "site": site_w},
              spends=spends, bills=bills, item=item, unit=unit, categories={"cement": cat, "svc": svc})
    STATE.write_text(json.dumps(st, indent=1))
    print("OK", st["company_code"])


if __name__ == "__main__":
    main()
