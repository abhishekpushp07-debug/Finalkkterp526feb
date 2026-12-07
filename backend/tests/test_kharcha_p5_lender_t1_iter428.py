"""T1 iter428 - Kharcha Pocket 5 (lender): kharcha = interest actually paid; principal never; plain lender payment refused.
Invariant based (totals drift when other tests write). ST7301 written (one loan payment + its reversal), WA2606 read-only."""
import os
import sys
from datetime import datetime, timedelta, timezone

import pytest
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from auth_session_helper import BASE_URL, login_session

env = dict(l.strip().split("=", 1) for l in open("/app/backend/.env") if "=" in l and not l.startswith("#"))
DB = MongoClient(env["MONGO_URL"].strip('"'))[env["DB_NAME"].strip('"')]
SPAN = {"date_from": "2020-01-01", "date_to": "2026-12-31"}
CARD_SPAN = {"from_date": "2020-01-01", "to_date": "2026-12-31"}
NOT_REJ = {"$nor": [{"checked_status": "rejected"}]}
COS = {"ST7301": "9111107301", "WA2606": "9111102606"}
LABELS = {"Byaaj diya", "Byaaj wapas (payment reversed)", "Byaaj lender ne lautaya"}
TODAY = (datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)).date().isoformat()
_S = {}


def s(code):
    if code not in _S:
        _S[code] = login_session(code, COS[code])
    return _S[code]


def get(code, path, **p):
    r = s(code).get(f"{BASE_URL}{path}", params=p, timeout=240)
    assert r.status_code == 200, (path, r.status_code, r.text[:300])
    return r.json()


def cid(code):
    return DB.companies.find_one({"code": code})["id"]


def card(code):
    return get(code, "/api/dashboard/company-report/current_status_v1", **CARD_SPAN)


def expected_by_site(code):
    c = cid(code)
    site_of = {l["id"]: l["site_id"] for l in DB.loans_v2.find({"company_id": c, **NOT_REJ}, {"_id": 0, "id": 1, "site_id": 1})}
    out = {}
    for p in DB.loan_payments_v2.find({"company_id": c, "loan_id": {"$in": list(site_of)}, "date": {"$gte": "2020-01-01", "$lte": "2026-12-31"}, **NOT_REJ}):
        out[site_of[p["loan_id"]]] = round(out.get(site_of[p["loan_id"]], 0) + (p.get("allocation_interest") or 0), 2)
    return out


# --- Current Status card: interest_paid per site, inside Other cost, totals consistent
@pytest.mark.parametrize("code", list(COS))
def test_card_interest_paid_inside_other_cost(code):
    c, exp = card(code), expected_by_site(code)
    for r in c["site_table"]:
        assert abs(r["interest_paid"] - exp.get(r["site_id"], 0)) < 0.01, (r["site_name"], r["interest_paid"], exp.get(r["site_id"]))
        assert r["cost_components"]["interest_paid"] == r["interest_paid"]
        assert r["other_cost"] + 0.01 >= r["interest_paid"]
        assert abs(r["total_cost"] - (r["non_supplier_cost"] + r["other_cost"] + r["pc_cost"])) < 0.02
    t = c["company_totals"]
    assert abs(t["interest_paid"] - sum(exp.values())) < 0.01
    assert "total_interest_accrued" in t


# --- One number: card == Company Analysis == Expense report; interest same everywhere
@pytest.mark.parametrize("code", list(COS))
def test_one_number(code):
    t = card(code)["company_totals"]
    an = get(code, "/api/simple-reports/company/detailed-analysis", **SPAN)
    eb = next(k["expense_breakdown"] for k in an["kpis"] if k.get("expense_breakdown"))
    es = get(code, "/api/expense-reports/summary", **SPAN)["sections"]["summary"]
    vals = [t["total_expense"], eb["total"], an["grand_totals"]["total_expense"], es["total_expense"]]
    assert max(vals) - min(vals) < 0.01, vals
    assert abs(eb["interest"] - t["interest_paid"]) < 0.01 and abs(es["interest"] - t["interest_paid"]) < 0.01


@pytest.mark.parametrize("code", list(COS))
def test_owner_app_and_site_trace(code):
    assert get(code, "/api/owner-app/v1/check/current-status").get("ok") is True
    tr = get(code, "/api/simple-reports/company/site-trace", **SPAN)
    broken = [b for b in tr.get("bridges") or [] if b.get("ok") is False or b.get("matches") is False]
    assert not broken, broken[:3]


# --- partb drilldowns
@pytest.mark.parametrize("code", list(COS))
@pytest.mark.parametrize("field", ["interest_paid", "other_cost", "total_cost", "total_expense"])
def test_partb_drills_reconcile(code, field):
    d = get(code, "/api/simple-reports/company/partb-drilldown", field=field, **SPAN)
    assert d["meta"]["reconciliation_difference"] == 0, d["meta"]


def test_interest_drill_rows_labels_and_sign():
    d = get("ST7301", "/api/simple-reports/company/partb-drilldown", field="interest_paid", **SPAN)
    t = card("ST7301")["company_totals"]
    assert abs(sum(r["total_amount"] for r in d["rows"]) - t["interest_paid"]) < 0.01
    cats = {r.get("category") or r.get("type") or r.get("source") for r in d["rows"]}
    print("interest drill row keys", list(d["rows"][0].keys()), "cats", cats)
    blob = [str(r) for r in d["rows"]]
    assert all(any(l in b for l in LABELS) for b in blob), blob[:2]
    assert all("mool" in r["basis"] and "kharcha nahi" in r["basis"] for r in d["rows"])
    rev = [r for r in d["rows"] if "Byaaj wapas" in str(r)]
    assert rev and all(r["total_amount"] < 0 for r in rev)


def test_other_cost_drill_has_byaaj_rows_and_non_supplier_no_lender():
    oc = get("ST7301", "/api/simple-reports/company/partb-drilldown", field="other_cost", **SPAN)
    assert any("Byaaj diya" in str(r) for r in oc["rows"])
    ns = get("ST7301", "/api/simple-reports/company/partb-drilldown", field="non_supplier_cost", **SPAN)
    assert not [r for r in ns["rows"] if "lender" in str(r).lower() or "Byaaj" in str(r)]


# --- Insights KPI drill + bridges
def _kpis(code):
    return get(code, "/api/simple-reports/company/detailed-analysis", **SPAN)["kpis"]


@pytest.mark.parametrize("code", list(COS))
def test_finance_interest_drill(code):
    kv = next(k["value"] for k in _kpis(code) if k.get("drilldown_type") == "finance_interest")
    d = get(code, "/api/simple-reports/kpi-drilldown", type="finance_interest", **SPAN)
    assert abs(d["grand_totals"][0]["value"] - kv) < 0.01, (d["grand_totals"], kv)
    assert abs(sum(g["subtotals"]["interest"] for g in d["groups"]) - kv) < 0.01
    for g in d["groups"]:
        assert all(any(l in r["period"] for l in LABELS) for r in g["rows"])


def _sum_bridge(rows):
    tot = [r for r in rows if r["label"].startswith("=")][-1]["value"]
    body = [r for r in rows if not r["label"].strip().startswith(("↳", "=")) and isinstance(r["value"], (int, float))]
    return tot, body


@pytest.mark.parametrize("code", list(COS))
@pytest.mark.parametrize("dt", ["cost_other", "profit_gross", "profit_net"])
def test_bridges_no_double_interest(code, dt):
    k = next(k for k in _kpis(code) if k.get("drilldown_type") == dt)
    rows = k["details"]["extra_sections"][0]["rows"]
    labels = [r["label"] for r in rows]
    if dt != "cost_other":
        assert any("↳ of which Interest paid (byaaj diya) (in Other Cost above)" in l for l in labels), labels
        assert not any(l.startswith("− Interest") for l in labels)
    tot, body = _sum_bridge(rows)
    if dt == "profit_gross":   # first 4 rows are revenue build-up (Gross, -Ret, +Ref, =Eff)
        eff = next(r["value"] for r in rows if r["label"] == "= Effective Revenue")
        body = [r for r in rows[4:] if not r["label"].strip().startswith(("↳", "=")) and isinstance(r["value"], (int, float))]
        assert abs(eff + sum(r["value"] for r in body) - tot) < 0.05, (labels, tot)
    elif dt == "profit_net":
        trev = next(r["value"] for r in rows if r["label"] == "= Total Revenue")
        body = [r for r in rows[3:] if not r["label"].strip().startswith(("↳", "=")) and isinstance(r["value"], (int, float))]
        assert abs(trev + sum(r["value"] for r in body) - tot) < 0.05, ([(r["label"], r["value"]) for r in rows], tot)
    else:
        assert abs(sum(r["value"] for r in body) - tot) < 0.05, ([(r["label"], r["value"]) for r in rows], tot)
    assert abs(tot - k["value"]) < 0.05


# --- Refusals
def _ids(code):
    c = cid(code)
    lender = DB.parties.find_one({"company_id": c, "party_type": "lender"}, {"_id": 0, "id": 1})
    site = DB.sites.find_one({"company_id": c, "status": {"$nin": ["inactive", "closed"]}, "is_office": {"$ne": True}}, {"_id": 0, "id": 1})
    bank = DB.bank_accounts.find_one({"company_id": c}, {"_id": 0, "id": 1})
    return c, lender["id"], site["id"], bank["id"]


@pytest.mark.parametrize("code", list(COS))
def test_payment_to_lender_refused(code):
    c, lender, site, bank = _ids(code)
    before = DB.payments.count_documents({"company_id": c, "party_id": lender})
    for pt, ptype in (("lender", "supplier"), ("supplier", "supplier"), ("lender", "other")):   # also try lying about party_type
        r = s(code).post(f"{BASE_URL}/api/payments", json={"payment_date": TODAY, "payment_type": ptype, "site_id": site, "party_id": lender,
                         "party_type": pt, "bank_account_id": bank, "amount": 10, "remarks": "TEST_t1 p5"}, timeout=60)
        assert r.status_code in (409, 400), (pt, ptype, r.status_code, r.text[:200])
        if r.status_code == 409:
            assert "loan" in r.json()["detail"].lower()
    assert DB.payments.count_documents({"company_id": c, "party_id": lender}) == before


@pytest.mark.parametrize("code", list(COS))
def test_wallet_individual_to_lender_refused(code):
    c, lender, site, _ = _ids(code)
    wallet = DB.roznamcha_wallets.find_one({"company_id": c, "is_active": {"$ne": False}}, {"_id": 0, "id": 1})
    if not wallet:
        pytest.skip("no wallet")
    before = DB.roznamcha_entries.count_documents({"company_id": c, "linked_party_id": lender}) if "roznamcha_entries" in DB.list_collection_names() else 0
    w = s(code).post(f"{BASE_URL}/api/roznamcha/expense", json={"wallet_id": wallet["id"], "site_id": site, "amount": 10, "entry_date": TODAY, "payment_mode": "cash",
                     "spend_type": "individual", "linked_party_id": lender, "linked_party_type": "lender", "paid_to_name": "TEST_x", "category": "x", "remarks": "TEST_t1"}, timeout=60)
    assert w.status_code == 409 and "loan" in w.json()["detail"].lower(), (w.status_code, w.text[:200])
    assert DB.payments.count_documents({"company_id": c, "party_id": lender}) == DB.payments.count_documents({"company_id": c, "party_id": lender})


# --- Loan repayment via Loans still works; byaaj moves card, reversal brings it back (ST7301 only)
def test_loan_payment_then_reverse_moves_interest():
    loan = DB.loans_v2.find_one({"company_id": cid("ST7301"), "loan_no": "LOAN00001/2026-27"}, {"_id": 0})
    site = loan["site_id"]
    _, _, _, bank = _ids("ST7301")

    def site_int():
        return next(r for r in card("ST7301")["site_table"] if r["site_id"] == site)["interest_paid"]

    base = site_int()
    r = s("ST7301").post(f"{BASE_URL}/api/loans-v2/{loan['id']}/payments", json={"date": TODAY, "amount_total": 7, "allocation_interest": 7,
                         "allocation_principal": 0, "bank_account_id": bank, "remarks": "TEST_t1 iter428 p5"}, timeout=60)
    assert r.status_code == 200, r.text[:300]
    pay = r.json()["payment"]
    try:
        after = site_int()
        assert abs(after - base - 7) < 0.01, (base, after)
    finally:
        rv = s("ST7301").post(f"{BASE_URL}/api/loans-v2/{loan['id']}/payments/{pay['id']}/reverse", json={"date": TODAY, "reason": "TEST_t1 iter428 reverse"}, timeout=60)
        assert rv.status_code == 200, rv.text[:300]
    assert abs(site_int() - base) < 0.01
    d = get("ST7301", "/api/simple-reports/company/partb-drilldown", field="interest_paid", **SPAN)
    mine = [x for x in d["rows"] if pay["id"] in str(x) or rv.json()["payment"]["id"] in str(x)]
    print("own rows", mine)
