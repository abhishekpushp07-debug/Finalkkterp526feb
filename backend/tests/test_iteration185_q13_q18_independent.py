"""Focused independent verification for Q13/Q18 full175 fixes (read-only)."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from collections import defaultdict

import pytest
from dotenv import dotenv_values
from pymongo import MongoClient

from auth_session_helper import BASE_URL, login_session


# Q13/Q18 full175 scope and source fixtures
COMPANY_CODE = "FU1750"
OWNER_PHONE = "9017532522"
COMPANY_ID = "ba520f66-00a8-4cb7-be9f-2a16f3841947"
SITE_A = "784cea58-f95f-4a1a-9ecb-b02c01269803"
SITE_B = "773bec4c-ef2f-417a-a70d-353efdfb07d7"
# Pinned to the iteration185 payroll fixture; Batch1 later added another staff to FU1750.
F175_STAFF_ID, F175_STAFF_PARTY = "6301ac72-6b1e-48a2-9a74-8c16d2c8c7b1", "1f8508c7-c67a-4d05-901f-0e7920e48956"


def m2(n: float) -> float:
    return round(float(n or 0.0) + 1e-9, 2)


def alloc(amt: float, shares: list[dict]) -> dict[str, float]:
    """Independent site allocation helper from source shares."""
    if not shares:
        return {}
    costs = [float(s.get("cost", 0) or 0) for s in shares]
    total = sum(costs)
    if total <= 0:
        return {}
    out: dict[str, float] = {}
    running = 0.0
    for idx, share in enumerate(shares):
        sid = share.get("site_id")
        if not sid:
            continue
        if idx == len(shares) - 1:
            part = m2(amt - running)
        else:
            part = m2(amt * (costs[idx] / total))
            running += part
        out[sid] = m2(out.get(sid, 0.0) + part)
    return out


@pytest.fixture(scope="module")
def owner_session():
    return login_session(COMPANY_CODE, OWNER_PHONE)


@pytest.fixture(scope="module")
def mongo_db():
    cfg = dotenv_values("/app/backend/.env")
    client = MongoClient(cfg["MONGO_URL"])
    return client[cfg["DB_NAME"]]


def independent_staff_math(db, cutoff: str):
    slips = list(
        db.salary_slips.find(
            {
                "company_id": COMPANY_ID,
                "financial_contract_version": 2,
                "staff_id": F175_STAFF_ID,
                "salary_date": {"$lte": cutoff},
            },
            {"_id": 0},
        )
    )
    slip_ids = [s["id"] for s in slips]
    payments = list(
        db.salary_payments.find(
            {
                "company_id": COMPANY_ID,
                "slip_id": {"$in": slip_ids},
                "payment_date": {"$lte": cutoff},
            },
            {"_id": 0},
        )
    )
    settlements = list(
        db.staff_advance_settlements.find(
            {
                "company_id": COMPANY_ID,
                "salary_slip_id": {"$in": slip_ids},
                "settlement_date": {"$lte": cutoff},
            },
            {"_id": 0},
        )
    )
    advances = list(
        db.staff_advances.find(
            {
                "company_id": COMPANY_ID,
                "financial_contract_version": 2,
                "staff_party_id": F175_STAFF_PARTY,
                "advance_date": {"$lte": cutoff},
            },
            {"_id": 0},
        )
    )
    advance_ids = [a["id"] for a in advances]
    advance_settles = list(
        db.staff_advance_settlements.find(
            {
                "company_id": COMPANY_ID,
                "advance_id": {"$in": advance_ids},
                "settlement_date": {"$lte": cutoff},
            },
            {"_id": 0},
        )
    )

    paid_by_slip = defaultdict(float)
    paid_by_slip_site = defaultdict(lambda: defaultdict(float))
    for p in payments:
        paid_by_slip[p["slip_id"]] += float(p.get("amount", 0) or 0)
        shares = p.get("site_costs") or []
        if not shares:
            slip = next((s for s in slips if s["id"] == p["slip_id"]), None)
            shares = (slip or {}).get("site_costs") or []
        for sid, amt in alloc(float(p.get("amount", 0) or 0), shares).items():
            paid_by_slip_site[p["slip_id"]][sid] += amt

    recovered_by_slip = defaultdict(float)
    for s in settlements:
        if str(s.get("settlement_type", "")).startswith("salary_recovery"):
            recovered_by_slip[s["salary_slip_id"]] += float(s.get("amount", 0) or 0)

    by_site = defaultdict(lambda: defaultdict(float))
    source_ids = []
    for slip in slips:
        source_ids.append(slip["id"])
        shares = slip.get("site_costs") or []
        entitlement = float(slip.get("salary_entitlement", 0) or 0)
        earned = float(slip.get("salary_cost", 0) or 0)
        recovered = recovered_by_slip[slip["id"]]
        entitlement_after = m2(entitlement - recovered)

        by_entitled = alloc(entitlement, shares)
        by_after = alloc(entitlement_after, shares)
        by_earned = alloc(earned, shares)

        for sid in by_after:
            paid_amt = m2(paid_by_slip_site[slip["id"]].get(sid, 0.0))
            due = m2(by_after[sid] - paid_amt)
            by_site[sid]["salary_earned"] += by_earned[sid]
            by_site[sid]["salary_entitlement"] += by_entitled[sid]
            by_site[sid]["salary_recovered"] += m2(by_entitled[sid] - by_after[sid])
            by_site[sid]["salary_paid"] += paid_amt
            by_site[sid]["salary_due"] += max(due, 0.0)
            by_site[sid]["salary_overpayment"] += max(-due, 0.0)

    settled_by_advance = defaultdict(float)
    for s in advance_settles:
        settled_by_advance[s["advance_id"]] += float(s.get("amount", 0) or 0)
    for adv in advances:
        source_ids.append(adv["id"])
        sid = adv.get("site_id")
        amt = float(adv.get("amount", 0) or 0)
        out = m2(amt - settled_by_advance[adv["id"]])
        by_site[sid]["advance_given"] += amt
        by_site[sid]["advance_pending"] += out

    totals = defaultdict(float)
    for sid, row in by_site.items():
        row["combined_net"] = m2(row["salary_due"] - row["salary_overpayment"] - row["advance_pending"])
        for k, v in row.items():
            totals[k] += v
        by_site[sid] = {k: m2(v) for k, v in row.items()}

    return {
        "totals": {k: m2(v) for k, v in totals.items()},
        "sites": by_site,
        "source_ids": sorted(set(source_ids)),
    }


def independent_interest_act365(db):
    loan_id = "9ad3ff55-2272-4dc6-975a-203ba8e45536"
    drawdowns = list(db.loan_disbursements_v2.find({"loan_id": loan_id}, {"_id": 0}))
    payments = list(db.loan_payments_v2.find({"loan_id": loan_id}, {"_id": 0}))

    by_day = defaultdict(float)
    for d in drawdowns:
        by_day[d["date"]] += float(d.get("amount", 0) or 0)
    for p in payments:
        principal = float(p.get("allocation_principal", 0) or 0)
        if principal:
            by_day[p["date"]] -= principal

    start = date(2026, 1, 1)
    end = date(2026, 12, 31)
    principal = 0.0
    interest = 0.0
    day = start
    while day <= end:
        ds = day.isoformat()
        principal += by_day.get(ds, 0.0)
        interest += principal * 0.365 / 365
        day += timedelta(days=1)

    cash_interest = sum(float(p.get("allocation_interest", 0) or 0) for p in payments)
    return {
        "interest_expense": m2(interest),
        "interest_cash": m2(cash_interest),
        "interest_unpaid": m2(interest - cash_interest),
    }


# Source-native sanity anchors
def test_source_facts_salary_and_loan_native_math(mongo_db):
    salary = independent_staff_math(mongo_db, "2026-12-31")
    assert salary["totals"]["salary_earned"] == 300.03
    assert salary["totals"]["salary_entitlement"] == 288.44
    assert salary["totals"]["salary_paid"] == 100.01
    assert salary["totals"]["salary_due"] == 188.43
    assert salary["totals"]["advance_given"] == 30.0
    assert salary["totals"]["advance_pending"] == 30.0
    assert salary["totals"]["combined_net"] == 158.43

    loan = independent_interest_act365(mongo_db)
    assert loan["interest_expense"] == 298.65
    assert loan["interest_cash"] == 80.0
    assert loan["interest_unpaid"] == 218.65


# Q13 endpoint verification against independent source math
def test_q13_full_year_totals_and_site_conservation(owner_session, mongo_db):
    expected = independent_staff_math(mongo_db, "2026-12-31")
    resp = owner_session.get(
        f"{BASE_URL}/api/simple-reports/people/staff-advance",
        params={
            "date_from": "2026-01-01",
            "date_to": "2026-12-31",
            "site_ids": f"{SITE_A},{SITE_B}",
            "party_ids": F175_STAFF_PARTY,
        },
        timeout=120,
    )
    assert resp.status_code == 200, resp.text[:500]
    payload = resp.json()

    tiles = payload.get("tiles", {})
    assert m2(tiles.get("total_salary", 0)) == 100.01  # legacy paid tile
    assert m2(tiles.get("total_salary_earned", 0)) == expected["totals"]["salary_earned"]
    assert m2(tiles.get("total_salary_entitlement", 0)) == expected["totals"]["salary_entitlement"]
    assert m2(tiles.get("total_salary_due", 0)) == expected["totals"]["salary_due"]
    assert m2(tiles.get("total_advance_given", 0)) == expected["totals"]["advance_given"]
    assert m2(tiles.get("total_advance_pending", 0)) == expected["totals"]["advance_pending"]
    assert m2(tiles.get("combined_net", 0)) == expected["totals"]["combined_net"]

    table = payload.get("table", [])
    api_site_sum = defaultdict(float)
    api_sources = set()
    for row in table:
        sid = row.get("site_id")
        if sid not in (SITE_A, SITE_B):
            continue
        api_sources.update(row.get("source_ids") or [])
        for k in (
            "salary_earned",
            "salary_entitlement",
            "salary_recovered",
            "salary_paid",
            "salary_due",
            "salary_overpayment",
            "advance_given",
            "advance_pending",
            "combined_net",
        ):
            api_site_sum[k] += float(row.get(k, 0) or 0)

    for k, v in expected["totals"].items():
        assert m2(api_site_sum[k]) == m2(v)
    assert set(expected["source_ids"]).issubset(api_sources)


def test_q13_cutoff_dates_no_500_and_recovery_reversal_behavior(owner_session):
    checkpoints = [
        ("2026-05-31", {"total_salary_due": 60.01, "total_advance_pending": 0.0}),
        # June3 paid the remaining60.01. July recovery and its contra BOTH
        # have July31 effective dates; a date-cutoff query sees their net zero.
        ("2026-06-30", {"total_salary_due": 0.0, "total_advance_pending": 30.0}),
        ("2026-07-31", {"total_salary_due": 88.42, "total_advance_pending": 30.0}),
        ("2026-08-01", {"total_salary_due": 88.42, "total_advance_pending": 30.0}),
        ("2026-08-31", {"total_salary_due": 188.43, "total_advance_pending": 30.0}),
    ]
    for cutoff, expected in checkpoints:
        resp = owner_session.get(
            f"{BASE_URL}/api/simple-reports/people/staff-advance",
            params={"date_to": cutoff, "site_ids": f"{SITE_A},{SITE_B}", "party_ids": F175_STAFF_PARTY},
            timeout=120,
        )
        assert resp.status_code == 200, f"{cutoff}: {resp.status_code} {resp.text[:300]}"
        payload = resp.json()
        for key, val in expected.items():
            assert m2(payload.get("tiles", {}).get(key, 0)) == m2(val), f"{cutoff} {key}"


# Q18 endpoint + scope verification
def test_q18_explicit_ab_and_company_rollup(owner_session):
    ab = owner_session.get(
        f"{BASE_URL}/api/simple-reports/company/net-profit",
        params={"date_from": "2026-01-01", "date_to": "2026-12-31", "site_ids": f"{SITE_A},{SITE_B}"},
        timeout=120,
    )
    assert ab.status_code == 200, ab.text[:500]
    ab_tiles = ab.json().get("tiles", {})
    assert m2(ab_tiles.get("gross_profit", 0)) == -1351.03
    assert m2(ab_tiles.get("interest", 0)) == 298.65
    assert m2(ab_tiles.get("net_profit", 0)) == -1497.68

    company = owner_session.get(
        f"{BASE_URL}/api/simple-reports/company/net-profit",
        params={"date_from": "2026-01-01", "date_to": "2026-12-31"},
        timeout=120,
    )
    assert company.status_code == 200, company.text[:500]
    all_tiles = company.json().get("tiles", {})
    assert m2(all_tiles.get("gross_profit", 0)) == -16351.03
    assert m2(all_tiles.get("interest", 0)) == 298.65
    assert m2(all_tiles.get("net_profit", 0)) == -16497.68


def test_q18_interest_is_expense_not_cash_subtraction(owner_session, mongo_db):
    expected = independent_interest_act365(mongo_db)
    resp = owner_session.get(
        f"{BASE_URL}/api/simple-reports/company/net-profit",
        params={"date_from": "2026-01-01", "date_to": "2026-12-31", "site_ids": f"{SITE_A},{SITE_B}"},
        timeout=120,
    )
    assert resp.status_code == 200, resp.text[:300]
    tiles = resp.json().get("tiles", {})
    assert m2(tiles.get("interest", 0)) == expected["interest_expense"]
    assert expected["interest_expense"] != m2(expected["interest_unpaid"])  # guard against wrong-cash formula


def test_q18_scope_own_other_and_readonly_behaviour(owner_session):
    owner_a = owner_session.get(
        f"{BASE_URL}/api/simple-reports/company/net-profit",
        params={"date_from": "2026-01-01", "date_to": "2026-12-31", "site_ids": SITE_A},
        timeout=120,
    )
    assert owner_a.status_code == 200, owner_a.text[:300]
    owner_a_np = m2(owner_a.json().get("tiles", {}).get("net_profit", 0))

    viewer_a = login_session(COMPANY_CODE, "9017532602")
    viewer_a_all = viewer_a.get(
        f"{BASE_URL}/api/simple-reports/company/net-profit",
        params={"date_from": "2026-01-01", "date_to": "2026-12-31"},
        timeout=120,
    )
    assert viewer_a_all.status_code == 200, viewer_a_all.text[:300]
    assert m2(viewer_a_all.json().get("tiles", {}).get("net_profit", 0)) == owner_a_np

    viewer_a_other = viewer_a.get(
        f"{BASE_URL}/api/simple-reports/company/net-profit",
        params={"date_from": "2026-01-01", "date_to": "2026-12-31", "site_ids": SITE_B},
        timeout=120,
    )
    assert viewer_a_other.status_code == 403, viewer_a_other.text[:300]

    read_only = login_session(COMPANY_CODE, "9017532604")
    read_only_resp = read_only.get(
        f"{BASE_URL}/api/simple-reports/company/net-profit",
        params={"date_from": "2026-01-01", "date_to": "2026-12-31"},
        timeout=120,
    )
    # This existing actor HAS report view permission and SiteA scope. Read-only
    # means no writes, not no reads. Do not change its grants to satisfy a test.
    assert read_only_resp.status_code == 200, read_only_resp.text[:300]
    assert m2(read_only_resp.json()["tiles"]["net_profit"]) == owner_a_np
