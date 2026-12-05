"""Bank cache fence + dashboard source-total verification (preview, backend-only)."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
import uuid

import pytest
import pymongo
import requests
from dotenv import dotenv_values


FRONTEND_ENV = dotenv_values("/app/frontend/.env")
BACKEND_ENV = dotenv_values("/app/backend/.env")
BASE_URL = FRONTEND_ENV["REACT_APP_BACKEND_URL"].rstrip("/")
MONGO_URL = BACKEND_ENV["MONGO_URL"]
DB_NAME = BACKEND_ENV["DB_NAME"]


def _d(v) -> Decimal:
    return Decimal(str(v or 0))


def _login(company_code: str, phone: str) -> requests.Session:
    if not pymongo.MongoClient(MONGO_URL)[DB_NAME].companies.find_one({"code": company_code}, {"_id": 1}):
        pytest.skip(f"Company {company_code} was removed in the owner-approved 2026-11-14 preview cleanup (test_credentials.md)")
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    resp = s.post(
        f"{BASE_URL}/api/auth/login",
        json={"company_code": company_code, "phone": phone},
        timeout=120,
    )
    assert resp.status_code == 200, f"login failed {company_code}/{phone}: {resp.status_code} {resp.text[:300]}"
    token = resp.json()["token"]
    s.headers.update({"Authorization": f"Bearer {token}"})
    return s


def _bank_balance(session: requests.Session, bank_id: str, from_date: str = "2020-01-01", to_date: str = "2099-12-31") -> Decimal:
    resp = session.get(
        f"{BASE_URL}/api/reports/bank-book",
        params={"bank_account_id": bank_id, "from_date": from_date, "to_date": to_date},
        timeout=120,
    )
    assert resp.status_code == 200, f"bank-book failed: {resp.status_code} {resp.text[:300]}"
    rows = [row for row in resp.json().get("banks", []) if row.get("bank_id") == bank_id]
    assert rows, f"bank row not found for bank_id={bank_id}"
    return _d(rows[0].get("closing_balance", 0))


def _pick_first(session: requests.Session, path: str, key: str):
    r = session.get(f"{BASE_URL}{path}", timeout=120)
    assert r.status_code == 200, f"{path} failed: {r.status_code} {r.text[:300]}"
    rows = r.json().get(key, [])
    assert rows, f"No data available in {path}"
    return rows[0]


def _source_stats(db, company_id: str, from_date: str, to_date: str, site_ids: list[str] | None):
    def _q(date_field: str):
        q = {"company_id": company_id, date_field: {"$gte": from_date, "$lte": to_date}}
        if site_ids:
            q["site_id"] = {"$in": site_ids}
        return q

    def _agg(collection: str, date_field: str, value_expr):
        rows = list(db[collection].aggregate([
            {"$match": _q(date_field)},
            {"$group": {
                "_id": None,
                "count": {"$sum": 1},
                "total": {"$sum": value_expr},
                "unchecked": {"$sum": {"$cond": [{"$in": ["$checked_status", ["unchecked", "flagged"]]}, 1, 0]}},
            }},
        ]))
        return rows[0] if rows else {"count": 0, "total": 0, "unchecked": 0}

    challans = _agg("challans", "challan_date", {"$ifNull": ["$grand_total", "$total_amount"]})
    bills = _agg("bills", "bill_date", {"$ifNull": ["$grand_total", "$total_amount"]})
    payments = _agg("payments", "payment_date", "$amount")
    expenses = _agg("expenses", "expense_date", "$amount")
    receipts = _agg("govt_receipts", "receipt_date", "$net_amount")
    return {
        "challans": challans,
        "bills": bills,
        "payments": payments,
        "expenses": expenses,
        "receipts": receipts,
        "total_unchecked": int(challans["unchecked"] + bills["unchecked"] + payments["unchecked"] + expenses["unchecked"]),
    }


# Bank read cache + durable write fence verification on isolated XX0000 only.
def test_xx0000_bank_fence_create_update_reverse_and_cash_expense_no_bank_impact():
    mongo = pymongo.MongoClient(MONGO_URL)[DB_NAME]
    s = _login("XX0000", "1")

    site = _pick_first(s, "/api/sites?page=1&limit=200", "sites")
    bank = _pick_first(s, "/api/bank-accounts?page=1&limit=200", "accounts")
    party = _pick_first(s, "/api/parties?limit=200", "data")

    payment_types_resp = s.get(f"{BASE_URL}/api/payment-types", timeout=120)
    assert payment_types_resp.status_code == 200, f"/api/payment-types failed: {payment_types_resp.status_code}"
    payment_types = payment_types_resp.json().get("payment_types", [])
    assert payment_types, "No payment types found in XX0000"
    payment_type_code = payment_types[0]["code"]

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    probe_tag = f"T1-BANK-CACHE-{uuid.uuid4().hex[:8]}"
    amount_create = Decimal("3")
    amount_update = Decimal("5")

    baseline = _bank_balance(s, bank["id"])

    create_payload = {
        "payment_date": today,
        "payment_type": payment_type_code,
        "site_id": site["id"],
        "party_id": party["id"],
        "party_type": party.get("party_type", "supplier"),
        "bank_account_id": bank["id"],
        "is_cash": False,
        "amount": float(amount_create),
        "bill_references": [],
        "remarks": f"{probe_tag}-create",
    }
    c = s.post(f"{BASE_URL}/api/payments", json=create_payload, timeout=120)
    assert c.status_code in (200, 201), f"create payment failed: {c.status_code} {c.text[:300]}"
    created_payment = c.json().get("payment", {})
    assert created_payment.get("id"), "created payment id missing"

    after_create = _bank_balance(s, bank["id"])
    assert after_create == baseline - amount_create, (
        f"Bank read after create stale/incorrect; baseline={baseline}, after_create={after_create}, amount={amount_create}, payment_id={created_payment.get('id')}"
    )

    detail = s.get(f"{BASE_URL}/api/payments/{created_payment['id']}", timeout=120)
    assert detail.status_code == 200, f"payment detail failed: {detail.status_code}"
    current = detail.json()["payment"]
    update_payload = {
        "payment_date": current["payment_date"],
        "payment_type": current["payment_type"],
        "site_id": current["site_id"],
        "party_id": current["party_id"],
        "party_type": current["party_type"],
        "bank_account_id": current["bank_account_id"],
        "is_cash": current["is_cash"],
        "amount": float(amount_update),
        "reference_no": current.get("reference_no"),
        "bill_references": current.get("bill_references", []),
        "remarks": f"{probe_tag}-update",
    }
    u = s.put(f"{BASE_URL}/api/payments/{created_payment['id']}", json=update_payload, timeout=120)
    assert u.status_code == 200, f"update payment failed: {u.status_code} {u.text[:300]}"

    after_update = _bank_balance(s, bank["id"])
    assert after_update == baseline - amount_update, (
        f"Bank read after update stale/incorrect; baseline={baseline}, after_update={after_update}, amount={amount_update}, payment_id={created_payment.get('id')}"
    )

    rev = s.post(
        f"{BASE_URL}/api/payments/{created_payment['id']}/reverse",
        json={"reversal_date": today, "reason": f"{probe_tag}-reverse"},
        timeout=120,
    )
    assert rev.status_code == 200, f"reverse payment failed: {rev.status_code} {rev.text[:300]}"
    reversal = rev.json().get("reversal", {})
    assert reversal.get("id"), "reversal id missing"

    after_reverse = _bank_balance(s, bank["id"])
    assert after_reverse == baseline, (
        f"Bank read after reversal stale/incorrect; baseline={baseline}, after_reverse={after_reverse}, payment_id={created_payment.get('id')}, reversal_id={reversal.get('id')}"
    )

    versions_before = mongo.report_versions.find_one({"_id": "bank-book"}, {"_id": 0}) or {}
    rev_before = int(versions_before.get("revision", 0))
    pending_before = int(versions_before.get("pending", 0))

    cash_expense = {
        "expense_date": today,
        "site_id": site["id"],
        "category": "misc",
        "description": f"{probe_tag}-cash-expense",
        "party_id": None,
        "bank_account_id": None,
        "is_cash": True,
        "amount": 1,
        "remarks": f"{probe_tag}-cash-expense",
    }
    ex = s.post(f"{BASE_URL}/api/expenses", json=cash_expense, timeout=120)
    assert ex.status_code in (200, 201), f"cash expense failed: {ex.status_code} {ex.text[:300]}"

    after_cash_expense = _bank_balance(s, bank["id"])
    assert after_cash_expense == baseline, (
        f"Cash-only expense changed bank unexpectedly: baseline={baseline}, after_cash_expense={after_cash_expense}"
    )

    versions_after = mongo.report_versions.find_one({"_id": "bank-book"}, {"_id": 0}) or {}
    rev_after = int(versions_after.get("revision", 0))
    pending_after = int(versions_after.get("pending", 0))
    assert rev_after == rev_before and pending_after == pending_before, (
        f"Cash-only expense should not fence bank version. before={versions_before}, after={versions_after}"
    )


# LO2600 dashboard/materialization verification against source totals and scoped sites.
def test_lo2600_dashboard_source_totals_and_site_scope_no_cutoff_behavior():
    s = _login("LO2600", "9000999000")
    db = pymongo.MongoClient(MONGO_URL)[DB_NAME]
    lo_company = db.companies.find_one({"code": "LO2600"}, {"_id": 0, "id": 1})
    assert lo_company and lo_company.get("id"), "LO2600 company missing"
    cid = lo_company["id"]

    sites_resp = s.get(f"{BASE_URL}/api/sites?page=1&limit=500", timeout=120)
    assert sites_resp.status_code == 200, f"sites failed: {sites_resp.status_code}"
    all_sites = sites_resp.json().get("sites", [])
    assert len(all_sites) >= 2, "Need >=2 sites for scoped-site verification"

    site_one = all_sites[0]["id"]
    site_two = all_sites[1]["id"]
    fd, td = "2026-01-01", "2026-03-31"

    def _dash(site_ids: list[str] | None):
        params = {"from_date": fd, "to_date": td}
        if site_ids:
            params["site_ids"] = ",".join(site_ids)
        r = s.get(f"{BASE_URL}/api/dashboard/stats", params=params, timeout=120)
        assert r.status_code == 200, f"dashboard failed params={params}: {r.status_code} {r.text[:240]}"
        return r.json()

    dash_all = _dash(None)
    dash_s1 = _dash([site_one])
    dash_s12 = _dash([site_one, site_two])

    src_all = _source_stats(db, cid, fd, td, None)
    src_s1 = _source_stats(db, cid, fd, td, [site_one])
    src_s12 = _source_stats(db, cid, fd, td, [site_one, site_two])

    def _assert_match(api, src, scope_label: str):
        assert int(api["bills"]["total"]) == int(src["bills"]["count"]), f"{scope_label} bills count mismatch"
        assert _d(api["bills"]["total_amount"]) == _d(src["bills"]["total"]), f"{scope_label} bills amount mismatch"
        assert int(api["payments"]["total"]) == int(src["payments"]["count"]), f"{scope_label} payments count mismatch"
        assert _d(api["payments"]["total_amount"]) == _d(src["payments"]["total"]), f"{scope_label} payments amount mismatch"
        assert int(api["expenses"]["total"]) == int(src["expenses"]["count"]), f"{scope_label} expenses count mismatch"
        assert _d(api["expenses"]["total_amount"]) == _d(src["expenses"]["total"]), f"{scope_label} expenses amount mismatch"
        assert _d(api["receipts"]["total_amount"]) == _d(src["receipts"]["total"]), f"{scope_label} receipts amount mismatch"
        assert int(api["total_unchecked"]) == int(src["total_unchecked"]), f"{scope_label} unchecked mismatch"

    _assert_match(dash_all, src_all, "all-sites")
    _assert_match(dash_s1, src_s1, "site-one")
    _assert_match(dash_s12, src_s12, "site-one-two")

    assert _d(dash_s1["bills"]["total_amount"]) <= _d(dash_all["bills"]["total_amount"])
    assert _d(dash_s12["bills"]["total_amount"]) <= _d(dash_all["bills"]["total_amount"])


# Payment reversal idempotency + permission guard (isolated probe on XX0000).
def test_xx0000_payment_reversal_idempotency_and_cross_company_permission_guard():
    db = pymongo.MongoClient(MONGO_URL)[DB_NAME]
    s_xx = _login("XX0000", "1")
    site = _pick_first(s_xx, "/api/sites?page=1&limit=200", "sites")
    bank = _pick_first(s_xx, "/api/bank-accounts?page=1&limit=200", "accounts")
    party = _pick_first(s_xx, "/api/parties?limit=200", "data")
    ptypes = s_xx.get(f"{BASE_URL}/api/payment-types", timeout=120)
    assert ptypes.status_code == 200
    payment_type = ptypes.json()["payment_types"][0]["code"]
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    probe_tag = f"T1-REV-{uuid.uuid4().hex[:8]}"

    created = s_xx.post(
        f"{BASE_URL}/api/payments",
        json={
            "payment_date": today,
            "payment_type": payment_type,
            "site_id": site["id"],
            "party_id": party["id"],
            "party_type": party.get("party_type", "supplier"),
            "bank_account_id": bank["id"],
            "is_cash": False,
            "amount": 2,
            "bill_references": [],
            "remarks": f"{probe_tag}-create",
        },
        timeout=120,
    )
    assert created.status_code in (200, 201), f"create failed: {created.status_code} {created.text[:220]}"
    payment_id = created.json()["payment"]["id"]

    first = s_xx.post(
        f"{BASE_URL}/api/payments/{payment_id}/reverse",
        json={"reversal_date": today, "reason": f"{probe_tag}-first"},
        timeout=120,
    )
    assert first.status_code == 200, f"first reversal failed: {first.status_code} {first.text[:220]}"
    first_body = first.json()
    first_reversal_id = first_body.get("reversal", {}).get("id")
    assert first_reversal_id, "first reversal id missing"

    second = s_xx.post(
        f"{BASE_URL}/api/payments/{payment_id}/reverse",
        json={"reversal_date": today, "reason": f"{probe_tag}-second"},
        timeout=120,
    )
    assert second.status_code == 200, f"second reversal failed: {second.status_code} {second.text[:220]}"
    second_body = second.json()
    assert second_body.get("message") == "Payment already reversed"
    assert second_body.get("reversal", {}).get("id") == first_reversal_id
    reversal_rows = db.payments.count_documents({
        "company_id": created.json()["payment"]["company_id"],
        "source_module": "payment_reversal",
        "source_payment_id": payment_id,
    })
    assert reversal_rows == 1, f"Idempotency broken; expected 1 reversal row, found {reversal_rows}"

    s_gc = _login("GC0001", "9000000108")
    cross = s_gc.post(
        f"{BASE_URL}/api/payments/{payment_id}/reverse",
        json={"reversal_date": today, "reason": f"{probe_tag}-cross-company"},
        timeout=120,
    )
    assert cross.status_code in (403, 404), (
        f"cross-company reversal should be denied: {cross.status_code} {cross.text[:220]}"
    )


# Targeted isolated edits (amount/site/checked status) must refresh dashboard summary cache.
def test_xx0000_dashboard_cache_invalidation_for_payment_edits_and_checking_state():
    db = pymongo.MongoClient(MONGO_URL)[DB_NAME]
    s = _login("XX0000", "1")
    xx_company = db.companies.find_one({"code": "XX0000"}, {"_id": 0, "id": 1})
    assert xx_company and xx_company.get("id"), "XX0000 company missing"
    cid = xx_company["id"]

    sites = s.get(f"{BASE_URL}/api/sites?page=1&limit=500", timeout=120)
    assert sites.status_code == 200
    site_rows = sites.json().get("sites", [])
    if len(site_rows) < 2:
        base = site_rows[0]
        new_code = f"T1S{uuid.uuid4().hex[:5].upper()}"
        made = s.post(
            f"{BASE_URL}/api/sites",
            json={
                "project_id": base["project_id"],
                "name": f"T1 Isolated Site {new_code}",
                "code": new_code,
                "address": "Isolated test site",
            },
            timeout=120,
        )
        assert made.status_code in (200, 201), f"second site create failed: {made.status_code} {made.text[:220]}"
        sites = s.get(f"{BASE_URL}/api/sites?page=1&limit=500", timeout=120)
        assert sites.status_code == 200
        site_rows = sites.json().get("sites", [])

    assert len(site_rows) >= 2, "Need at least two XX0000 sites for site-change verification"
    site1, site2 = site_rows[0]["id"], site_rows[1]["id"]

    bank = _pick_first(s, "/api/bank-accounts?page=1&limit=200", "accounts")
    party = _pick_first(s, "/api/parties?limit=200", "data")
    ptypes = s.get(f"{BASE_URL}/api/payment-types", timeout=120)
    assert ptypes.status_code == 200
    ptype = ptypes.json()["payment_types"][0]["code"]
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    def _dash(site_ids: list[str] | None):
        params = {"from_date": day, "to_date": day}
        if site_ids:
            params["site_ids"] = ",".join(site_ids)
        r = s.get(f"{BASE_URL}/api/dashboard/stats", params=params, timeout=120)
        assert r.status_code == 200, f"dashboard failed params={params}: {r.status_code} {r.text[:220]}"
        return r.json()

    def _assert_dash_matches_source(scope_sites: list[str] | None, label: str):
        api = _dash(scope_sites)
        src = _source_stats(db, cid, day, day, scope_sites)
        assert int(api["payments"]["total"]) == int(src["payments"]["count"]), f"{label}: payments count mismatch"
        assert _d(api["payments"]["total_amount"]) == _d(src["payments"]["total"]), f"{label}: payments total mismatch"
        assert int(api["total_unchecked"]) == int(src["total_unchecked"]), f"{label}: unchecked mismatch"

    baseline_all = _dash(None)
    baseline_amount = _d(baseline_all["payments"]["total_amount"])

    probe = f"T1-DASH-{uuid.uuid4().hex[:8]}"
    created = s.post(
        f"{BASE_URL}/api/payments",
        json={
            "payment_date": day,
            "payment_type": ptype,
            "site_id": site1,
            "party_id": party["id"],
            "party_type": party.get("party_type", "supplier"),
            "bank_account_id": bank["id"],
            "is_cash": False,
            "amount": 4,
            "bill_references": [],
            "remarks": f"{probe}-create",
        },
        timeout=120,
    )
    assert created.status_code in (200, 201), f"payment create failed: {created.status_code} {created.text[:220]}"
    payment_id = created.json()["payment"]["id"]

    _assert_dash_matches_source([site1], "after-create/site1")
    _assert_dash_matches_source(None, "after-create/all")

    upd = s.put(
        f"{BASE_URL}/api/payments/{payment_id}",
        json={
            "payment_date": day,
            "payment_type": ptype,
            "site_id": site2,
            "party_id": party["id"],
            "party_type": party.get("party_type", "supplier"),
            "bank_account_id": bank["id"],
            "is_cash": False,
            "amount": 7,
            "bill_references": [],
            "remarks": f"{probe}-update-site-amount",
        },
        timeout=120,
    )
    assert upd.status_code == 200, f"payment update failed: {upd.status_code} {upd.text[:220]}"

    _assert_dash_matches_source([site1], "after-update/site1")
    _assert_dash_matches_source([site2], "after-update/site2")
    _assert_dash_matches_source(None, "after-update/all")

    # checked_status edit path: open -> wait -> verify checked should reduce unchecked totals.
    opened = s.post(
        f"{BASE_URL}/api/checking/payments/{payment_id}/open",
        json={"page_session_id": probe},
        timeout=120,
    )
    assert opened.status_code == 200, f"checking open failed: {opened.status_code} {opened.text[:220]}"

    import time as _time
    _time.sleep(31)
    verified = s.post(
        f"{BASE_URL}/api/checking/payments/{payment_id}/verify",
        json={
            "checked_status": "checked",
            "comment": f"{probe}-checked",
            "checkbox_confirmed": True,
            "request_id": probe,
        },
        timeout=120,
    )
    assert verified.status_code == 200, f"checking verify failed: {verified.status_code} {verified.text[:220]}"

    _assert_dash_matches_source([site2], "after-check/site2")
    _assert_dash_matches_source(None, "after-check/all")

    # zero-net total behavior via reversal: amount effect should return to baseline all-sites total.
    rev = s.post(
        f"{BASE_URL}/api/payments/{payment_id}/reverse",
        json={"reversal_date": day, "reason": f"{probe}-reverse"},
        timeout=120,
    )
    assert rev.status_code == 200, f"reverse failed: {rev.status_code} {rev.text[:220]}"

    after_reverse_all = _dash(None)
    assert _d(after_reverse_all["payments"]["total_amount"]) == baseline_amount, (
        f"Zero-net reversal should restore all-site payment total amount baseline. "
        f"baseline={baseline_amount}, now={after_reverse_all['payments']['total_amount']}"
    )
    _assert_dash_matches_source(None, "after-reverse/all")
