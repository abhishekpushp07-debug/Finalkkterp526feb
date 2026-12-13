"""T1 iteration (Phase 2.1 Kharcha ka Ek Niyam §3/§4): independent checks of Payment ka prakar, Jama wapsi and Jama (wapas lena hai).
Writes small TEST entries in ST7301 only; nothing is deleted."""
import os
import sys
import time
import uuid

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from auth_session_helper import login_session
from test_p21_payment_purpose import BASE_URL, CID, DAY, DB, ids, pay, s

BACK = "2026-12-07"
WAPSI = "2027-03-31"   # Plan 10 Dec pocket 4: a new EMD / Security jama needs its expected return date
PERIOD = {"from_date": "2026-04-01", "to_date": "2026-12-31"}
_C = {}


def checker(n):
    phone = {1: "9111107303", 2: "9111107304"}[n]
    if phone not in _C:
        _C[phone] = login_session("ST7301", phone)
    return _C[phone]


def card(**params):
    return s().get(f"{BASE_URL}/api/dashboard/company-report/current_status_v1", params=params or PERIOD, timeout=200).json()


def refund(pid, bank, amount, day=BACK):
    return s().post(f"{BASE_URL}/api/payments/{pid}/deposit-refund",
                    json={"refund_date": day, "amount": amount, "bank_account_id": bank, "remarks": "TEST t1 p21 wapsi"}, timeout=60)


def position(pid):
    return s().get(f"{BASE_URL}/api/payments/{pid}/deposit-position", timeout=60).json()


def party_of(ptype):
    p = DB.parties.find_one({"company_id": CID, "party_type": ptype}, {"_id": 0, "id": 1})
    return p and p["id"]


# --- 2.1a validation: what each party type may say
@pytest.mark.parametrize("ptype,extra,code", [
    ("subcontractor", {"payment_purpose": "deposit"}, 400),                               # Jama without kind
    ("subcontractor", {"payment_purpose": "loan"}, 400),                                  # unknown purpose
    ("subcontractor", {"payment_purpose": "deposit", "deposit_kind": "security", "payment_kind": "payment_tds", "tds_amount": 1, "tds_challan_no": "T1"}, 409),
    ("subcontractor", {"payment_purpose": "advance", "payment_kind": "tds_only", "amount": 11, "tds_amount": 11, "tds_challan_no": "T1"}, 409),
    ("supplier", {"payment_purpose": "advance"}, 409),
    ("supplier", {"payment_purpose": "deposit", "deposit_kind": "security"}, 409),
    ("lender", {"payment_purpose": "advance"}, 409),
    ("staff", {"payment_purpose": "deposit", "deposit_kind": "emd"}, 409),
])
def test_purpose_rules(ptype, extra, code):
    _, _, site, bank = ids()
    party = party_of(ptype)
    if not party:
        pytest.skip(f"no {ptype} party in ST7301")
    r = pay(party, ptype, site, bank, **extra)
    assert r.status_code == code, r.text[:300]


def test_advance_with_bill_reference_refused():
    sub, _, site, bank = ids()
    bill = DB.bills.find_one({"company_id": CID, "party_id": sub}, {"_id": 0, "id": 1})
    if not bill:
        pytest.skip("no bill of the subcontractor")
    r = pay(sub, "subcontractor", site, bank, payment_purpose="advance", bill_references=[bill["id"]])
    assert r.status_code == 409, r.text[:300]


def test_lender_plain_payment_still_refused_and_supplier_not_kharcha():
    _, sup, site, bank = ids()
    lender = party_of("lender")
    if lender:
        assert pay(lender, "lender", site, bank).status_code in (400, 409)
    before = next(r["non_supplier_cost"] for r in card(from_date=DAY, to_date=DAY)["site_table"] if r["site_id"] == site)
    assert pay(sup, "supplier", site, bank, amount=1).status_code == 200
    after = next(r["non_supplier_cost"] for r in card(from_date=DAY, to_date=DAY)["site_table"] if r["site_id"] == site)
    assert abs(after - before) < 0.01


# --- 2.1c: jama raises Total Expense once, jama line once; wapsi lowers both; bank book shows the money in
def test_jama_counts_once_and_wapsi_lowers_both_and_shows_in_bank_book():
    sub, _, site, bank = ids()
    g0 = card()["company_totals"]
    jama = pay(sub, "subcontractor", site, bank, amount=13, payment_purpose="deposit", deposit_kind="security", expected_return_date=WAPSI).json()["payment"]
    g1 = card()["company_totals"]
    assert abs(g1["total_expense"] - g0["total_expense"] - 13) < 0.01
    assert abs(g1["jama_outstanding"] - g0["jama_outstanding"] - 13) < 0.01
    r = refund(jama["id"], bank, 5)
    assert r.status_code == 200, r.text[:300]
    back = r.json()["refund"]
    assert back["checked_status"] == "unchecked" and back["payment_no"].startswith("JW")
    g2 = card()["company_totals"]
    assert abs(g2["total_expense"] - g1["total_expense"] + 5) < 0.01
    assert abs(g2["jama_outstanding"] - g1["jama_outstanding"] + 5) < 0.01
    book = s().get(f"{BASE_URL}/api/source-reports/bank-book", params={"bank_account_id": bank, "from_date": BACK, "to_date": BACK}, timeout=120)
    assert book.status_code == 200 and back["payment_no"] in book.text, book.text[:300]
    ledger = s().get(f"{BASE_URL}/api/ledgers/{sub}", params={"from_date": BACK, "to_date": BACK}, timeout=60).text
    assert "Jama wapas aaya (bank mein)" in ledger
    # the refund in the payments list carries chip data
    listed = s().get(f"{BASE_URL}/api/payments", params={"payment_purpose": "deposit", "party_id": sub, "limit": 300}, timeout=60).json()["payments"]
    assert back["id"] in [x["id"] for x in listed]
    _C["jama13"] = (jama["id"], back["id"])


def test_reversed_jama_has_no_wapsi_and_leaves_the_line():
    sub, _, site, bank = ids()
    g0 = card()["company_totals"]["jama_outstanding"]
    jama = pay(sub, "subcontractor", site, bank, amount=7, payment_purpose="deposit", deposit_kind="other").json()["payment"]
    rev = s().post(f"{BASE_URL}/api/payments/{jama['id']}/reverse", json={"reversal_date": BACK, "reason": "TEST t1 p21 reverse"}, timeout=60)
    assert rev.status_code == 200, rev.text[:300]
    assert refund(jama["id"], bank, 1).status_code == 409
    assert abs(card()["company_totals"]["jama_outstanding"] - g0) < 0.01


def test_jama_with_money_back_cannot_move_site_or_party():
    sub, _, site, bank = ids()
    jama = pay(sub, "subcontractor", site, bank, amount=6, payment_purpose="deposit", deposit_kind="emd", expected_return_date=WAPSI).json()["payment"]
    assert refund(jama["id"], bank, 2).status_code == 200
    body = {"payment_date": DAY, "payment_type": "supplier", "site_id": site, "party_id": sub, "party_type": "subcontractor",
            "bank_account_id": bank, "amount": 6, "remarks": "TEST t1 p21 move", "correction_reason": "TEST t1 p21 move"}
    other_site = DB.sites.find_one({"company_id": CID, "id": {"$ne": site}, "status": {"$ne": "inactive"}, "name": {"$ne": "OFFICE"}}, {"_id": 0, "id": 1})
    if other_site:
        assert s().put(f"{BASE_URL}/api/payments/{jama['id']}", json={**body, "site_id": other_site["id"]}, timeout=60).status_code == 409
    other = DB.parties.find_one({"company_id": CID, "party_type": "subcontractor", "id": {"$ne": sub}}, {"_id": 0, "id": 1})
    if other:
        assert s().put(f"{BASE_URL}/api/payments/{jama['id']}", json={**body, "party_id": other["id"]}, timeout=60).status_code == 409
    assert s().put(f"{BASE_URL}/api/payments/{jama['id']}", json={**body, "payment_purpose": "payment"}, timeout=60).status_code == 409
    # only a kind sent (purpose not sent) must not silently turn the Jama into a Payment
    r = s().put(f"{BASE_URL}/api/payments/{jama['id']}", json={**body, "deposit_kind": "security"}, timeout=60)
    assert r.status_code in (200, 409)
    assert DB.payments.find_one({"id": jama["id"]}, {"_id": 0, "payment_purpose": 1})["payment_purpose"] == "deposit"


def _decide(person, picks, status="rejected"):
    sid = str(uuid.uuid4())
    for module, eid in picks:
        assert person.post(f"{BASE_URL}/api/checking/{module}/{eid}/open", json={"page_session_id": sid}, timeout=60).status_code == 200
    time.sleep(31)
    out = {}
    for module, eid in picks:
        r = person.post(f"{BASE_URL}/api/checking/{module}/{eid}/verify",
                        json={"checked_status": status, "checkbox_confirmed": True, "comment": "TEST t1 p21 reject"}, timeout=60)
        out[eid] = r
    return out


def test_checking_reject_guard_and_wapsi_reject_brings_baaki_back():
    sub, _, site, bank = ids()
    jama = pay(sub, "subcontractor", site, bank, amount=10, payment_purpose="deposit", deposit_kind="rent_deposit").json()["payment"]
    back = refund(jama["id"], bank, 4).json()["refund"]
    g_mid = card()["company_totals"]["jama_outstanding"]
    first = _decide(checker(1), [("payments", jama["id"]), ("payments", back["id"])])
    print("first", {k: (v.status_code, v.text[:150]) for k, v in first.items()})
    assert all(v.status_code in (200, 409) for v in first.values())
    final = _decide(checker(2), [("payments", jama["id"])])[jama["id"]]
    print("final jama", final.status_code, final.text[:200])
    assert final.status_code == 409 and "wapas" in final.text
    final_back = _decide(checker(2), [("payments", back["id"])])[back["id"]]
    assert final_back.status_code == 200, final_back.text[:300]
    assert DB.payments.find_one({"id": back["id"]}, {"_id": 0, "checked_status": 1})["checked_status"] == "rejected"
    pos = position(jama["id"])
    assert (pos["returned"], pos["left"]) == (0, 10)
    assert abs(card()["company_totals"]["jama_outstanding"] - g_mid - 4) < 0.01
    # now the jama itself can be final rejected and leaves the line
    final2 = _decide(checker(2), [("payments", jama["id"])])[jama["id"]]
    assert final2.status_code == 200, final2.text[:300]
    assert abs(card()["company_totals"]["jama_outstanding"] - g_mid + 6) < 0.01
    assert refund(jama["id"], bank, 1).status_code == 409   # rejected jama has no wapsi


def test_wallet_jama_edit_keeps_purpose_and_cannot_go_below_back():
    sub, _, site, bank = ids()
    wallets = s().get(f"{BASE_URL}/api/roznamcha/wallets", timeout=60).json()["wallets"]
    wallet = next((w for w in wallets if w.get("active", True) and (w.get("balance") or w.get("current_balance") or 0) >= 20), None)
    if not wallet:
        pytest.skip("no ST7301 wallet with Rs 20")
    body = {"wallet_id": wallet["id"], "site_id": site, "amount": 6, "entry_date": DAY, "payment_mode": "cash", "spend_type": "individual",
            "linked_party_id": sub, "remarks": "TEST t1 p21 wallet jama", "payment_purpose": "deposit", "deposit_kind": "emd",
            "expected_return_date": WAPSI}
    r = s().post(f"{BASE_URL}/api/roznamcha/expense", json=body, timeout=60)
    assert r.status_code == 200, r.text[:300]
    eid = r.json()["expense_id"]
    pay_row = DB.payments.find_one({"source_wallet_expense_id": eid}, {"_id": 0, "id": 1, "payment_purpose": 1, "deposit_kind": 1})
    assert (pay_row["payment_purpose"], pay_row["deposit_kind"]) == ("deposit", "emd")
    edit = {"wallet_id": wallet["id"], "amount": 5, "entry_date": DAY, "site_id": site, "remarks": "TEST t1 p21 wallet edit", "correction_reason": "TEST t1 edit"}
    e1 = s().put(f"{BASE_URL}/api/roznamcha/expenses/{eid}", json=edit, timeout=60)
    assert e1.status_code == 200, e1.text[:300]
    assert DB.payments.find_one({"id": pay_row["id"]}, {"_id": 0, "payment_purpose": 1})["payment_purpose"] == "deposit"
    assert refund(pay_row["id"], bank, 3).status_code == 200
    assert s().put(f"{BASE_URL}/api/roznamcha/expenses/{eid}", json={**edit, "amount": 2}, timeout=60).status_code == 409
    # only a kind sent must not drop the Jama while money is back
    k = s().put(f"{BASE_URL}/api/roznamcha/expenses/{eid}", json={**edit, "deposit_kind": "security"}, timeout=60)
    print("kind-only wallet edit", k.status_code, k.text[:200])
    kept = DB.payments.find_one({"id": pay_row["id"]}, {"_id": 0, "payment_purpose": 1})["payment_purpose"]
    if kept != "deposit":   # put the TEST jama back so no wapsi hangs on a plain payment
        s().put(f"{BASE_URL}/api/roznamcha/expenses/{eid}", json={**edit, "payment_purpose": "deposit", "deposit_kind": "emd"}, timeout=60)
    assert kept == "deposit", "kind-only wallet edit turned a Jama with money back into a Payment (guard bypassed)"


def test_bank_jama_kind_only_edit_keeps_jama():
    sub, _, site, bank = ids()
    jama = pay(sub, "subcontractor", site, bank, amount=3, payment_purpose="deposit", deposit_kind="emd", expected_return_date=WAPSI).json()["payment"]
    body = {"payment_date": DAY, "payment_type": "supplier", "site_id": site, "party_id": sub, "party_type": "subcontractor",
            "bank_account_id": bank, "amount": 3, "remarks": "TEST t1 p21 kind", "correction_reason": "TEST t1 kind", "deposit_kind": "security"}
    r = s().put(f"{BASE_URL}/api/payments/{jama['id']}", json=body, timeout=60)
    got = DB.payments.find_one({"id": jama["id"]}, {"_id": 0, "payment_purpose": 1, "deposit_kind": 1})
    print("bank kind-only", r.status_code, got)
    assert r.status_code == 400 or got == {"payment_purpose": "deposit", "deposit_kind": "security"}


def test_drill_and_owner_app_and_insights_agree():
    g = card()["company_totals"]
    params = {"field": "jama_outstanding", "date_from": PERIOD["from_date"], "date_to": PERIOD["to_date"]}
    d = s().get(f"{BASE_URL}/api/simple-reports/company/partb-drilldown", params=params, timeout=200).json()
    meta = d["meta"]
    assert meta["info_only"] and meta["total_column"] == "amount"
    assert meta["columns"] == ["reference", "party", "party_type", "kind", "date", "given", "returned", "amount", "expected_return_date", "due_text"]   # + wapsi date (10 Dec p4)
    assert abs(d["total"] - g["jama_outstanding"]) < 0.01
    side = {x["label"]: x["amount"] for x in meta["side_lines"]}
    assert abs(side["Retention (govt ke paas ruka)"] - g["retention_outstanding"]) < 0.01 and "FD mein pada mool" in side
    assert abs(sum(r["amount"] for r in d["rows"]) - d["total"]) < 0.01
    a = s().get(f"{BASE_URL}/api/simple-reports/company/detailed-analysis", params=PERIOD, timeout=200).json()["kpis"]
    k = next(x for x in a if x["label"] == "Jama (wapas lena hai)")   # Phase 3's Cumulative cards come after it
    assert k["group"] == "Dues" and abs(k["value"] - g["jama_outstanding"]) < 0.01
    titles = [x["title"] for x in k["details"]["extra_sections"]]
    assert {"Type-wise", "Party-wise", "Kis cheez ka"} <= set(titles), titles
    o = s().get(f"{BASE_URL}/api/owner-app/v1/reports/current-status", params={"date_from": PERIOD["from_date"], "date_to": PERIOD["to_date"]}, timeout=200)
    assert o.status_code == 200 and "Jama (wapas lena hai)" in o.text


def test_settlement_allocation_cannot_link_advance_or_jama_to_a_bill():
    """'Advance / Jama kisi bill se nahi judta' must also hold on the Party settlement panel (supplier-settlements allocations)."""
    sub, _, site, bank = ids()
    bill = DB.bills.find_one({"company_id": CID, "party_id": sub}, {"_id": 0, "id": 1})
    if not bill:
        pytest.skip("no bill of the subcontractor")
    adv = pay(sub, "subcontractor", site, bank, amount=2, payment_purpose="advance", remarks="TEST t1 p21 alloc check").json()["payment"]
    url = f"{BASE_URL}/api/supplier-settlements/payments/{adv['id']}/allocations"
    r = s().put(url, json={"allocations": [{"bill_id": bill["id"], "amount": 2}], "reason": "TEST t1 p21 alloc"}, timeout=60)
    linked = DB.payments.find_one({"id": adv["id"]}, {"_id": 0, "bill_references": 1})["bill_references"]
    if linked:   # undo on the TEST entry
        s().put(url, json={"allocations": [], "reason": "TEST t1 p21 undo alloc"}, timeout=60)
    assert r.status_code == 409 and not linked, f"advance got linked to a bill: {r.status_code} {r.text[:200]}"
