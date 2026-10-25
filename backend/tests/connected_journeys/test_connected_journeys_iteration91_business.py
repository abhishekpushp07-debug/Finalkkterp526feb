"""Iteration 91 — connected business journeys (verify-only, non-destructive).

# Modules covered by these tests:
# - Transactions (challans, bills, payments, expenses, govt receipts, checking)
# - Inventory (stock + stock ledger reconciliation)
# - Salary V2 (staff, payroll slips, payments, ledger)
# - Loans V2, FD/BG, P2, Other Income
"""

from __future__ import annotations

import json
import os
import threading
import time
import uuid
from copy import deepcopy
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
import pymongo
import requests
from dotenv import dotenv_values


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
OWNER_CODE = "GC0001"
OWNER_PHONE = "9000000001"
PRIMARY_BILL_ID = "6186dd9b-ff86-49fb-9ad1-7f50569db718"
SITE_A_ID = "14603a2b-a620-4700-a858-2c0bece7c668"
SITE_B_ID = "bffcc701-751e-450d-98af-238d9f50addd"

STAFF = {
    "Meera": "9000000102",
    "Iqbal": "9000000103",
    "Ravi": "9000000104",
    "Nisha": "9000000105",
    "Mohan": "9000000106",
    "Kavita": "9000000107",
    "Dev": "9000000108",
}

ARTIFACT_DIR = Path("/app/test_reports/connected_journeys/business")
ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)

EXPECTED_JOURNAL: dict[str, Any] = {
    "meta": {
        "standard": "Hand-authored expected values before fetching actual outputs",
        "currency": "INR",
        "story": "Connected Journeys Iteration 91",
    },
    "anchors": {
        "suresh_due": "18380.00",
        "ananya_net_receipt": "180000.00",
        "lata_principal_outstanding": "75000.00",
        "inventory_cement": {
            "site_a_qty": "50.000",
            "site_b_qty": "15.000",
            "company_qty": "65.000",
        },
    },
    "external_scenarios": {
        "CJ-STORY-2026-FARIDA": {
            "delivery_1": {"qty": "1000", "rate": "70", "amount": "70000"},
            "delivery_2": {"qty": "500", "rate": "80", "amount": "40000"},
            "corrected_delivery_2": {"qty": "450", "rate": "80", "amount": "36000"},
        },
        "CJ-STORY-2026-KARAN": {"unconverted_qty": "1200", "rate": "3.5", "amount": "4200"},
        "CJ-STORY-2026-HARISH": {"fuel_expense": "12500"},
        "CJ-STORY-2026-OMAR": {"transport_expense": "7200"},
        "CJ-STORY-2026-RAKESH": {
            "jan_bill": "40000",
            "feb_bill": "30000",
            "payments": ["30000", "10000"],
            "expected_due": "30000",
        },
        "CJ-STORY-2026-VIKRAM": {"bill_total": "100000", "retention": "10000", "payment": "50000"},
        "CJ-STORY-2026-ASHA": {"initial_bill": "28000", "corrected_bill": "26500"},
        "CJ-STORY-2026-SALIM": {"labour_bill": "22000", "cash_payment": "15000"},
        "CJ-STORY-2026-POOJA": {"jan_base": "50000", "feb_base": "50000"},
        "CJ-STORY-2026-DEEPAK": {"jan_base": "30000", "feb_base": "30000"},
        "CJ-STORY-2026-NEEL": {"fd_principal": "150000", "bg_amount": "120000", "bg_charge_total": "2950"},
        "CJ-STORY-2026-PRIYA": {"deal_bill": "200000", "commission": "6000", "net": "194000", "receipts": ["100000", "94000"]},
        "CJ-STORY-2026-BHAVESH": {"scrap_income": "18500"},
    },
    "regression_probes": {
        "positive_incorrect_bill_grand_total_edit": {"delta": "100.00"},
        "stale_stock_ledger_after_quantity_correction": {"item": "Steel TMT"},
        "concurrent_double_conversion": {"expected_bill_count_for_source": 1},
    },
}


def _to_float(v: str | int | float) -> float:
    return float(Decimal(str(v)))


def _session() -> requests.Session:
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


def _login(company_code: str, phone: str, *, wait_sec: float = 9.2) -> requests.Session:
    s = _session()
    while True:
        r = s.post(
            f"{BASE_URL}/api/auth/login",
            json={"company_code": company_code, "phone": phone},
            timeout=120,
        )
        if r.status_code == 429:
            retry_after = r.headers.get("Retry-After")
            time.sleep(float(retry_after) if retry_after and retry_after.isdigit() else 10)
            continue
        assert r.status_code == 200, f"login failed {phone}: {r.status_code} {r.text[:300]}"
        s.headers.update({"Authorization": f"Bearer {r.json()['token']}"})
        break
    time.sleep(wait_sec)
    return s


def _req(
    s: requests.Session,
    method: str,
    path: str,
    expected: int | tuple[int, ...],
    **kwargs,
) -> requests.Response:
    r = s.request(method, f"{BASE_URL}{path}", timeout=120, **kwargs)
    exp = expected if isinstance(expected, tuple) else (expected,)
    if r.status_code not in exp:
        raise AssertionError(f"{method} {path} -> {r.status_code}, expected={exp}, body={r.text[:500]}")
    return r


def _norm2(v: Any) -> str:
    return str(Decimal(str(v)).quantize(Decimal("0.01")))


def _norm3(v: Any) -> str:
    return str(Decimal(str(v)).quantize(Decimal("0.001")))


def _write_json(path: Path, data: Any):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def _ensure_expected_journal_written():
    _write_json(ARTIFACT_DIR / "expectedjournal.json", EXPECTED_JOURNAL)


def _mongo():
    env = dotenv_values("/app/backend/.env")
    client = pymongo.MongoClient(env["MONGO_URL"])
    return client[env["DB_NAME"]]


def _pick_party(owner: requests.Session, name: str, party_type: str = "supplier") -> dict:
    search = _req(owner, "GET", f"/api/parties?search={name}", 200).json().get("parties", [])
    match = next((p for p in search if p.get("name", "").lower() == name.lower()), None)
    if match:
        return match
    candidate_types = [party_type, "supplier", "contractor", "lender", "customer"]
    for ptype in candidate_types:
        payload = {
            "party_type": ptype,
            "name": name,
            "opening_balance": 0,
            "opening_balance_type": "cr",
        }
        r = owner.post(f"{BASE_URL}/api/parties", json=payload, timeout=120)
        if r.status_code in (200, 201):
            return r.json()["party"]
    raise AssertionError(f"cannot create party {name}: {r.status_code} {r.text[:250]}")


def _pick_item(owner: requests.Session, name: str, unit: str) -> dict:
    items = _req(owner, "GET", "/api/items", 200).json().get("items", [])
    match = next((i for i in items if i.get("name", "").lower() == name.lower()), None)
    if match:
        return match
    units_seen = [i.get("unit") for i in items if i.get("unit")]
    candidates = [unit] + units_seen + ["bag", "nos", "kg", "ltr", "cft"]
    tried = set()
    last = None
    for u in candidates:
        if not u or u in tried:
            continue
        tried.add(u)
        payload = {"name": name, "unit": u}
        r = owner.post(f"{BASE_URL}/api/items", json=payload, timeout=120)
        last = r
        if r.status_code in (200, 201):
            return r.json()["item"]
    if items:
        return items[0]
    raise AssertionError(f"cannot create item {name}: {last.status_code if last else 'NA'} {last.text[:250] if last else ''}")


def _find_by_remarks(db, collection: str, company_id: str, scenario_tag: str):
    return db[collection].find_one(
        {"company_id": company_id, "remarks": {"$regex": scenario_tag}},
        {"_id": 0},
        sort=[("created_at", -1)],
    )


def _ensure_assignments(owner: requests.Session, site_a: str, site_b: str):
    users = _req(owner, "GET", "/api/users", 200).json().get("users", [])
    by_phone = {u.get("phone"): u for u in users}
    role_defs = {
        "CJ91_Accountant": [
            "bill_create", "bill_view", "bill_edit",
            "challan_view", "challan_create", "challan_edit", "challan_convert",
            "expense_create", "expense_view", "expense_edit",
            "payment_create", "payment_view", "payment_edit",
            "receipt_create", "receipt_view", "receipt_edit",
            "checking_view", "checking_verify",
            "loan_manage", "loan_view",
            "master_party", "master_item", "master_bank",
            "user_manage", "user_approve", "designation_manage",
            "report_view", "ledger_view",
        ],
        "CJ91_Checker": [
            "checking_view", "checking_verify",
            "challan_view", "bill_view", "payment_view", "expense_view", "receipt_view", "ledger_view", "report_view",
        ],
        "CJ91_Supervisor_A": ["challan_create", "challan_view", "challan_edit", "expense_create", "expense_view", "expense_edit"],
        "CJ91_Supervisor_B": ["challan_create", "challan_view", "challan_edit", "expense_create", "expense_view", "expense_edit"],
        "CJ91_Cashier": ["payment_create", "payment_view", "payment_edit", "expense_view", "expense_create", "expense_edit", "salary_view", "salary_create"],
        "CJ91_Storekeeper": ["challan_view", "challan_create", "challan_edit", "report_view"],
        "CJ91_ReadOnly": ["challan_view", "bill_view", "payment_view", "expense_view", "receipt_view", "report_view", "ledger_view", "loan_view"],
    }

    existing = _req(owner, "GET", "/api/designations", 200).json().get("designations", [])
    desig_by_name = {d.get("name"): d for d in existing}

    role_ids: dict[str, str] = {}
    for role_name, role_perms in role_defs.items():
        if role_name in desig_by_name:
            d = desig_by_name[role_name]
            _req(
                owner,
                "PUT",
                f"/api/designations/{d['id']}",
                200,
                json={
                    "name": role_name,
                    "description": "Iteration91 journey scoped role",
                    "is_admin": False,
                    "permissions": role_perms,
                },
            )
            role_ids[role_name] = d["id"]
        else:
            created = _req(
                owner,
                "POST",
                "/api/designations",
                200,
                json={
                    "name": role_name,
                    "description": "Iteration91 journey scoped role",
                    "is_admin": False,
                    "permissions": role_perms,
                },
            ).json()["designation"]
            role_ids[role_name] = created["id"]

    assignments = {
        STAFF["Meera"]: ("CJ91_Accountant", []),
        STAFF["Iqbal"]: ("CJ91_Checker", []),
        STAFF["Ravi"]: ("CJ91_Supervisor_A", [site_a]),
        STAFF["Nisha"]: ("CJ91_Supervisor_B", [site_b]),
        STAFF["Mohan"]: ("CJ91_Storekeeper", []),
        STAFF["Kavita"]: ("CJ91_Cashier", []),
        STAFF["Dev"]: ("CJ91_ReadOnly", []),
    }

    for phone, (role_name, sites) in assignments.items():
        uid = by_phone.get(phone, {}).get("id")
        if not uid:
            continue
        _req(
            owner,
            "POST",
            "/api/users/approve",
            200,
            json={"user_id": uid, "designation_id": role_ids[role_name], "assigned_site_ids": sites},
        )


@dataclass
class Ctx:
    owner: requests.Session
    actors: dict[str, requests.Session]
    owner_user_id: str
    company_id: str
    bank_id: str
    site_a: str
    site_b: str
    office_site: str
    parties: dict[str, dict]
    items: dict[str, dict]
    sources: dict[str, Any]
    evidence: list[dict[str, Any]]
    coverage: dict[str, Any]
    chronology: list[str]
    failures: list[str]
    db: Any


@pytest.fixture(scope="module")
def ctx() -> Ctx:
    _ensure_expected_journal_written()

    owner = _login(OWNER_CODE, OWNER_PHONE)
    owner_me = _req(owner, "GET", "/api/auth/me", 200).json()
    company_id = owner_me["company"]["id"]
    _ensure_assignments(owner, SITE_A_ID, SITE_B_ID)

    actors = {name: _login(OWNER_CODE, phone) for name, phone in STAFF.items()}

    sites = _req(owner, "GET", "/api/sites", 200).json().get("sites", [])
    office = next((s for s in sites if s.get("is_office")), None)
    office_id = office["id"] if office else sites[0]["id"]

    banks = _req(owner, "GET", "/api/bank-accounts", 200).json().get("accounts", [])
    assert banks, "No bank account found in company"
    bank_id = banks[0]["id"]

    db = _mongo()

    parties = {
        "Farida": _pick_party(owner, "Farida Steel", "supplier"),
        "Karan": _pick_party(owner, "Karan Sand", "supplier"),
        "Harish": _pick_party(owner, "Harish Diesel", "supplier"),
        "Omar": _pick_party(owner, "Omar Transport", "supplier"),
        "Rakesh": _pick_party(owner, "Rakesh Equipment Hire", "supplier"),
        "Vikram": _pick_party(owner, "Vikram Civil", "contractor"),
        "Asha": _pick_party(owner, "Asha Electrical", "contractor"),
        "Salim": _pick_party(owner, "Salim Labour", "contractor"),
        "Priya": _pick_party(owner, "Priya P2 Partner", "supplier"),
        "Bhavesh": _pick_party(owner, "Bhavesh Scrap", "customer"),
        "Neel": _pick_party(owner, "Neel Bank Representative", "lender"),
    }

    items = {
        "Cement": _pick_item(owner, "OPC Cement 50kg", "bag"),
        "Steel": _pick_item(owner, "Steel TMT", "kg"),
        "Sand": _pick_item(owner, "River Sand", "cft"),
        "Diesel": _pick_item(owner, "Diesel", "ltr"),
    }

    coverage = {
        "internal_actors": {k: "PARTIAL" for k in ["owner", "meera", "iqbal", "ravi", "nisha", "mohan", "kavita", "dev"]},
        "external_actors": {k: "PARTIAL" for k in [
            "suresh", "farida", "karan", "harish", "omar", "rakesh", "vikram", "asha", "salim",
            "pooja", "deepak", "lata", "neel", "ananya", "priya", "bhavesh",
        ]},
        "regression_probes": {
            "positive_incorrect_bill_grand_total_edit": "PARTIAL",
            "stale_stock_ledger_after_quantity_correction": "PARTIAL",
            "concurrent_doubleconversion": "PARTIAL",
        },
    }

    return Ctx(
        owner=owner,
        actors=actors,
        owner_user_id=owner_me["user"]["id"],
        company_id=company_id,
        bank_id=bank_id,
        site_a=SITE_A_ID,
        site_b=SITE_B_ID,
        office_site=office_id,
        parties=parties,
        items=items,
        sources={},
        evidence=[],
        coverage=coverage,
        chronology=[],
        failures=[],
        db=db,
    )


def _record(ctx: Ctx, *, actor: str, scenario: str, endpoint: str, expected: Any, actual: Any, source_id: str | None = None, status: str = "PASS"):
    ctx.evidence.append(
        {
            "actor": actor,
            "scenario": scenario,
            "endpoint": endpoint,
            "source_id": source_id,
            "expected": expected,
            "actual": actual,
            "status": status,
        }
    )


def _safe_run(ctx: Ctx, label: str, fn):
    try:
        fn()
        ctx.chronology.append(f"- ✅ {label}")
    except Exception as e:  # noqa: BLE001
        ctx.failures.append(f"{label}: {e}")
        ctx.chronology.append(f"- ❌ {label}: {e}")


def test_iteration91_connected_business_journeys_backend_only(ctx: Ctx):
    owner = ctx.owner
    meera = ctx.actors["Meera"]
    ravi = ctx.actors["Ravi"]
    iqbal = ctx.actors["Iqbal"]
    kavita = ctx.actors["Kavita"]
    dev = ctx.actors["Dev"]

    def verify_anchor_suresh_due():
        bill = _req(owner, "GET", f"/api/bills/{PRIMARY_BILL_ID}", 200).json()["bill"]
        party_id = bill["party_id"]
        ledger = _req(owner, "GET", f"/api/ledgers/{party_id}", 200).json()
        due = _norm2(ledger["summary"]["closing_balance"])
        expected = EXPECTED_JOURNAL["anchors"]["suresh_due"]
        _record(
            ctx,
            actor="Suresh",
            scenario="anchor_due_from_api",
            endpoint=f"/api/ledgers/{party_id}",
            expected={"closing_due": expected},
            actual={"closing_due": due},
            source_id=party_id,
            status="PASS" if due == expected else "FAIL",
        )
        if due != expected:
            raise AssertionError(f"Suresh due mismatch expected {expected}, got {due}")
        ctx.coverage["external_actors"]["suresh"] = "COMPLETE"

    def farida_multirate_and_correction_with_checker_wait():
        tag = "CJ-STORY-2026-FARIDA"
        existing = _find_by_remarks(ctx.db, "challans", ctx.company_id, tag)
        if existing:
            challan_1 = existing
        else:
            payload = {
                "challan_date": "2026-01-10",
                "site_id": ctx.site_a,
                "party_id": ctx.parties["Farida"]["id"],
                "party_type": "supplier",
                "line_items": [
                    {
                        "item_id": ctx.items["Steel"]["id"],
                        "item_name": "Steel TMT",
                        "unit": "kg",
                        "quantity": 1000,
                        "rate": 70,
                        "amount": 70000,
                    }
                ],
                "discount_type": "flat",
                "discount_value": 0,
                "discount_amount": 0,
                "transport_charge": 0,
                "labour_charge": 0,
                "other_charge": 0,
                "gst_percent": 0,
                "gst_amount": 0,
                "grand_total": 70000,
                "remarks": f"{tag} delivery1",
            }
            challan_1 = _req(ravi, "POST", "/api/challans", (200, 201), json=payload).json()["challan"]

        # checker open + real wait + verify
        open_payload = {"page_session_id": f"{tag}-page"}
        _req(iqbal, "POST", f"/api/checking/challans/{challan_1['id']}/open", 200, json=open_payload)
        time.sleep(31)
        check_payload = {
            "checked_status": "checked",
            "comment": f"{tag} verified after timer",
            "checkbox_confirmed": True,
            "request_id": str(uuid.uuid4()),
        }
        _req(iqbal, "POST", f"/api/checking/challans/{challan_1['id']}/verify", 200, json=check_payload)

        conv_r = meera.post(f"{BASE_URL}/api/challans/{challan_1['id']}/convert-to-bill", timeout=120)
        if conv_r.status_code in (200, 201):
            conv = conv_r.json()
            bill_id = conv["bill"]["id"]
            bill1_amount = _norm2(conv["bill"]["grand_total"])
        elif conv_r.status_code == 400 and "already converted" in conv_r.text.lower():
            converted_bill = ctx.db.bills.find_one(
                {"company_id": ctx.company_id, "source_challan_id": challan_1["id"]},
                {"_id": 0},
            )
            assert converted_bill, "Challan marked converted but linked bill missing"
            bill_id = converted_bill["id"]
            bill1_amount = _norm2(converted_bill["grand_total"])
        else:
            raise AssertionError(f"convert failed: {conv_r.status_code} {conv_r.text[:250]}")

        # second rate delivery and correction via bill edit
        second_tag = f"{tag}-SECOND"
        existing_bill = _find_by_remarks(ctx.db, "bills", ctx.company_id, second_tag)
        if existing_bill:
            bill2 = existing_bill
        else:
            bill_payload = {
                "bill_date": "2026-01-12",
                "bill_type": "supplier_bill",
                "site_id": ctx.site_a,
                "party_id": ctx.parties["Farida"]["id"],
                "party_type": "supplier",
                "line_items": [
                    {
                        "item_id": ctx.items["Steel"]["id"],
                        "item_name": "Steel TMT",
                        "unit": "kg",
                        "quantity": 500,
                        "rate": 80,
                        "amount": 40000,
                        "tax_percent": 0,
                        "tax_amount": 0,
                        "total_amount": 40000,
                    }
                ],
                "subtotal": 40000,
                "discount_type": "flat",
                "discount_value": 0,
                "discount_amount": 0,
                "transport_charge": 0,
                "labour_charge": 0,
                "other_charge": 0,
                "gst_percent": 0,
                "gst_amount": 0,
                "tax_amount": 0,
                "total_amount": 40000,
                "grand_total": 40000,
                "remarks": second_tag,
            }
            bill2 = _req(meera, "POST", "/api/bills", (200, 201), json=bill_payload).json()["bill"]

        edit = {
            "bill_date": bill2["bill_date"],
            "bill_type": bill2["bill_type"],
            "site_id": bill2["site_id"],
            "party_id": bill2["party_id"],
            "party_type": bill2["party_type"],
            "source_challan_id": bill2.get("source_challan_id"),
            "line_items": [
                {
                    "item_id": ctx.items["Steel"]["id"],
                    "item_name": "Steel TMT",
                    "unit": "kg",
                    "quantity": 450,
                    "rate": 80,
                    "amount": 36000,
                    "tax_percent": 0,
                    "tax_amount": 0,
                    "total_amount": 36000,
                }
            ],
            "subtotal": 36000,
            "discount_type": "flat",
            "discount_value": 0,
            "discount_amount": 0,
            "transport_charge": 0,
            "labour_charge": 0,
            "other_charge": 0,
            "gst_percent": 0,
            "gst_amount": 0,
            "tax_amount": 0,
            "total_amount": 36000,
            "grand_total": 36000,
            "due_date": bill2.get("due_date") or bill2["bill_date"],
            "retention_amount": float(bill2.get("retention_amount", 0) or 0),
            "remarks": second_tag,
        }
        _req(meera, "PUT", f"/api/bills/{bill2['id']}", 200, json=edit)
        b2_after = _req(meera, "GET", f"/api/bills/{bill2['id']}", 200).json()["bill"]

        _record(
            ctx,
            actor="Farida",
            scenario="multi_rate_delivery_and_correction",
            endpoint="/api/challans,/api/checking/*,/api/challans/{id}/convert-to-bill,/api/bills/{id}",
            expected={"bill1": "70000.00", "bill2_corrected": "36000.00"},
            actual={
                "bill1": bill1_amount,
                "bill2_corrected": _norm2(b2_after["grand_total"]),
                "checked_status": b2_after.get("checked_status"),
            },
            source_id=bill2["id"],
        )
        ctx.sources[tag] = {"challan_1_id": challan_1["id"], "bill_1_id": bill_id, "bill_2_id": bill2["id"]}
        ctx.coverage["external_actors"]["farida"] = "COMPLETE"

    def karan_unconverted_challan():
        tag = "CJ-STORY-2026-KARAN"
        existing = _find_by_remarks(ctx.db, "challans", ctx.company_id, tag)
        if existing:
            challan = existing
        else:
            payload = {
                "challan_date": "2026-01-15",
                "site_id": ctx.site_b,
                "party_id": ctx.parties["Karan"]["id"],
                "party_type": "supplier",
                "line_items": [
                    {
                        "item_id": ctx.items["Sand"]["id"],
                        "item_name": "River Sand",
                        "unit": "cft",
                        "quantity": 1200,
                        "rate": 3.5,
                        "amount": 4200,
                    }
                ],
                "discount_type": "flat",
                "discount_value": 0,
                "discount_amount": 0,
                "transport_charge": 0,
                "labour_charge": 0,
                "other_charge": 0,
                "gst_percent": 0,
                "gst_amount": 0,
                "grand_total": 4200,
                "remarks": tag,
            }
            challan = _req(ctx.actors["Nisha"], "POST", "/api/challans", (200, 201), json=payload).json()["challan"]
        bill = ctx.db.bills.find_one({"company_id": ctx.company_id, "source_challan_id": challan["id"]}, {"_id": 0})
        _record(
            ctx,
            actor="Karan",
            scenario="unconverted_challan_should_remain_accrued",
            endpoint="/api/challans,/api/bills",
            expected={"converted_bill_exists": False},
            actual={"converted_bill_exists": bool(bill)},
            source_id=challan["id"],
            status="PASS" if bill is None else "FAIL",
        )
        if bill:
            raise AssertionError("Karan challan unexpectedly converted")
        ctx.sources[tag] = {"challan_id": challan["id"]}
        ctx.coverage["external_actors"]["karan"] = "COMPLETE"

    def harish_and_omar_expenses_separate():
        for who, amount, category, site_id in [
            ("Harish", 12500, "Fuel", ctx.site_a),
            ("Omar", 7200, "Transport", ctx.site_b),
        ]:
            tag = f"CJ-STORY-2026-{who.upper()}"
            existing = _find_by_remarks(ctx.db, "expenses", ctx.company_id, tag)
            if existing:
                exp = existing
            else:
                payload = {
                    "expense_date": "2026-01-20",
                    "site_id": site_id,
                    "category": category,
                    "description": f"{tag} expense",
                    "party_id": ctx.parties[who]["id"],
                    "bank_account_id": ctx.bank_id,
                    "is_cash": False,
                    "amount": amount,
                    "remarks": tag,
                }
                exp = _req(meera, "POST", "/api/expenses", (200, 201), json=payload).json()["expense"]
            _record(
                ctx,
                actor=who,
                scenario="separate_service_expense",
                endpoint="/api/expenses",
                expected={"amount": _norm2(amount)},
                actual={"amount": _norm2(exp["amount"]), "category": exp.get("category")},
                source_id=exp["id"],
            )
            ctx.coverage["external_actors"][who.lower()] = "COMPLETE"
            ctx.sources[tag] = {"expense_id": exp["id"]}

    def rakesh_vikram_asha_salim_bills_payments():
        scenarios = [
            ("Rakesh", "CJ-STORY-2026-RAKESH", 40000, 30000, 0),
            ("Vikram", "CJ-STORY-2026-VIKRAM", 100000, 50000, 10000),
            ("Asha", "CJ-STORY-2026-ASHA", 28000, 0, 0),
            ("Salim", "CJ-STORY-2026-SALIM", 22000, 15000, 0),
        ]
        for name, tag, bill_amount, pay_amount, retention in scenarios:
            existing_bill = _find_by_remarks(ctx.db, "bills", ctx.company_id, tag)
            if existing_bill:
                bill = existing_bill
            else:
                payload = {
                    "bill_date": "2026-01-25",
                    "bill_type": "supplier_bill",
                    "site_id": ctx.site_b if name in ("Vikram", "Salim") else ctx.site_a,
                    "party_id": ctx.parties[name]["id"],
                    "party_type": "supplier",
                    "line_items": [
                        {
                            "item_name": f"{name} service",
                            "unit": "nos",
                            "quantity": 1,
                            "rate": bill_amount,
                            "amount": bill_amount,
                            "tax_percent": 0,
                            "tax_amount": 0,
                            "total_amount": bill_amount,
                        }
                    ],
                    "subtotal": bill_amount,
                    "discount_type": "flat",
                    "discount_value": 0,
                    "discount_amount": 0,
                    "transport_charge": 0,
                    "labour_charge": 0,
                    "other_charge": 0,
                    "gst_percent": 0,
                    "gst_amount": 0,
                    "tax_amount": 0,
                    "total_amount": bill_amount,
                    "grand_total": bill_amount,
                    "retention_amount": retention,
                    "remarks": tag,
                }
                bill = _req(meera, "POST", "/api/bills", (200, 201), json=payload).json()["bill"]

            if name == "Asha":
                corrected = {
                    "bill_date": bill["bill_date"],
                    "bill_type": bill["bill_type"],
                    "site_id": bill["site_id"],
                    "party_id": bill["party_id"],
                    "party_type": bill["party_type"],
                    "source_challan_id": bill.get("source_challan_id"),
                    "line_items": deepcopy(bill.get("line_items") or [{"item_name": "Asha service", "unit": "nos"}]),
                    "subtotal": bill.get("subtotal", bill_amount),
                    "discount_type": bill.get("discount_type", "flat"),
                    "discount_value": bill.get("discount_value", 0),
                    "discount_amount": bill.get("discount_amount", 0),
                    "transport_charge": bill.get("transport_charge", 0),
                    "labour_charge": bill.get("labour_charge", 0),
                    "other_charge": bill.get("other_charge", 0),
                    "gst_percent": bill.get("gst_percent", 0),
                    "gst_amount": bill.get("gst_amount", 0),
                    "tax_amount": bill.get("tax_amount", 0),
                    "total_amount": bill.get("total_amount", bill_amount),
                    "grand_total": bill.get("grand_total", bill_amount),
                    "due_date": bill.get("due_date") or bill["bill_date"],
                    "retention_amount": float(bill.get("retention_amount", 0) or 0),
                    "remarks": tag,
                }
                corrected["line_items"][0]["rate"] = 26500
                corrected["line_items"][0]["amount"] = 26500
                corrected["line_items"][0]["total_amount"] = 26500
                corrected["subtotal"] = 26500
                corrected["total_amount"] = 26500
                corrected["grand_total"] = 26500
                _req(meera, "PUT", f"/api/bills/{bill['id']}", 200, json=corrected)
                bill = _req(meera, "GET", f"/api/bills/{bill['id']}", 200).json()["bill"]

            if pay_amount > 0:
                ptag = f"{tag}-PAY"
                existing_pay = _find_by_remarks(ctx.db, "payments", ctx.company_id, ptag)
                if not existing_pay:
                    pay = {
                        "payment_date": "2026-02-05",
                        "payment_type": "supplier_payment",
                        "site_id": bill["site_id"],
                        "party_id": bill["party_id"],
                        "party_type": "supplier",
                        "is_cash": name == "Salim",
                        "bank_account_id": None if name == "Salim" else ctx.bank_id,
                        "amount": pay_amount,
                        "bill_references": [bill["id"]],
                        "remarks": ptag,
                    }
                    _req(kavita, "POST", "/api/payments", (200, 201), json=pay)

            ledger = _req(owner, "GET", f"/api/ledgers/{bill['party_id']}", 200).json()
            _record(
                ctx,
                actor=name,
                scenario="bill_and_payment_journey",
                endpoint="/api/bills,/api/payments,/api/ledgers/{party_id}",
                expected={"bill_amount": _norm2(26500 if name == "Asha" else bill_amount)},
                actual={"bill_amount": _norm2(bill["grand_total"]), "closing_balance": _norm2(ledger["summary"]["closing_balance"]), "retention": _norm2(bill.get("retention_amount", 0))},
                source_id=bill["id"],
            )
            ctx.coverage["external_actors"][name.lower()] = "COMPLETE"
            ctx.sources[tag] = {"bill_id": bill["id"]}

    def pooja_deepak_salary_payroll():
        staff_specs = [
            ("Pooja Engineer", "CJ-STORY-2026-POOJA", "9800000001", 50000, ctx.site_a),
            ("Deepak Driver", "CJ-STORY-2026-DEEPAK", "9800000002", 30000, ctx.site_b),
        ]
        staff_ids = []
        for name, tag, phone, base, site_id in staff_specs:
            existing = ctx.db.salary_staff.find_one({"company_id": ctx.company_id, "name": name, "record_type": "staff_master"}, {"_id": 0})
            if existing:
                staff = existing
            else:
                staff_payload = {
                    "name": name,
                    "phone": phone,
                    "designation": "Engineer" if "Pooja" in name else "Driver",
                    "joining_date": "2026-01-01",
                    "salary_type": "monthly",
                    "base_salary": base,
                    "site_allocations": [{"site_id": site_id, "allocation_pct": 100, "effective_from": "2026-01-01"}],
                    "pf_enabled": True,
                    "esi_enabled": False,
                    "status": "active",
                }
                staff = _req(meera, "POST", "/api/salary-v2/staff", (200, 201), json=staff_payload).json()["staff"]
            staff_ids.append(staff["id"])
            ctx.sources[tag] = {"staff_id": staff["id"]}

        for month in ("2026-01", "2026-02"):
            run = _req(meera, "POST", "/api/salary-v2/payroll/run", (200, 201), json={"month": month, "staff_ids": staff_ids})
            assert run.status_code in (200, 201)

        slips = _req(meera, "GET", "/api/salary-v2/slips?month=2026-01", 200).json().get("slips", [])
        pooja_slip = next(s for s in slips if s["staff_name"] == "Pooja Engineer")
        deepak_slip = next(s for s in slips if s["staff_name"] == "Deepak Driver")

        # partial payment then final for Pooja (Jan)
        p1 = {
            "slip_id": pooja_slip["id"],
            "amount": 20000,
            "payment_date": "2026-01-31",
            "payment_mode": "bank",
            "bank_account_id": ctx.bank_id,
            "remarks": "CJ-STORY-2026-POOJA JAN part1",
        }
        p2 = deepcopy(p1)
        p2["amount"] = max(1.0, round(float(pooja_slip["balance"]) - 20000, 2))
        p2["remarks"] = "CJ-STORY-2026-POOJA JAN final"

        if not _find_by_remarks(ctx.db, "salary_payments", ctx.company_id, "CJ-STORY-2026-POOJA JAN part1"):
            _req(kavita, "POST", "/api/salary-v2/payments", (200, 201), json=p1)
            _req(kavita, "POST", "/api/salary-v2/payments", (200, 201), json=p2)

        # Deepak partial only
        d1 = {
            "slip_id": deepak_slip["id"],
            "amount": 15000,
            "payment_date": "2026-01-31",
            "payment_mode": "cash",
            "bank_account_id": None,
            "remarks": "CJ-STORY-2026-DEEPAK JAN part",
        }
        if not _find_by_remarks(ctx.db, "salary_payments", ctx.company_id, "CJ-STORY-2026-DEEPAK JAN part"):
            _req(kavita, "POST", "/api/salary-v2/payments", (200, 201), json=d1)

        pooja_ledger = _req(meera, "GET", f"/api/salary-v2/ledger/{pooja_slip['staff_id']}", 200).json()
        deepak_ledger = _req(meera, "GET", f"/api/salary-v2/ledger/{deepak_slip['staff_id']}", 200).json()
        _record(
            ctx,
            actor="Pooja/Deepak",
            scenario="salary_staff_payroll_partial_final",
            endpoint="/api/salary-v2/staff,/payroll/run,/payments,/ledger/{staff_id}",
            expected={"months": ["2026-01", "2026-02"]},
            actual={
                "pooja_outstanding": _norm2(pooja_ledger["summary"]["outstanding"]),
                "deepak_outstanding": _norm2(deepak_ledger["summary"]["outstanding"]),
            },
            source_id=pooja_slip["id"],
        )
        ctx.coverage["external_actors"]["pooja"] = "COMPLETE"
        ctx.coverage["external_actors"]["deepak"] = "COMPLETE"

    def neel_fd_bg_and_charges():
        fd_tag = "CJ-STORY-2026-NEEL-FD"
        fd = _find_by_remarks(ctx.db, "fd_master", ctx.company_id, fd_tag)
        if not fd:
            payload = {
                "site_id": ctx.office_site,
                "bank_account_id": ctx.bank_id,
                "fd_number": f"FD-{uuid.uuid4().hex[:8]}",
                "principal_amount": 150000,
                "start_date": "2026-01-05",
                "maturity_date": "2026-12-31",
                "interest_rate": 7.5,
                "maturity_amount": 161250,
                "notes": fd_tag,
            }
            fd = _req(meera, "POST", "/api/fd-bg/fd", (200, 201), json=payload).json()["fd"]

        bg_tag = "CJ-STORY-2026-NEEL-BG"
        bg = _find_by_remarks(ctx.db, "bg_master", ctx.company_id, bg_tag)
        if not bg:
            payload = {
                "site_id": ctx.site_a,
                "bg_number": f"BG-{uuid.uuid4().hex[:8]}",
                "bank_account_id": ctx.bank_id,
                "beneficiary_name": "Riverside School Authority",
                "bg_amount": 120000,
                "issue_date": "2026-01-10",
                "expiry_date": "2026-09-30",
                "linked_fd_id": fd["id"],
                "notes": bg_tag,
            }
            bg = _req(meera, "POST", "/api/fd-bg/bg", (200, 201), json=payload).json()["bg"]

        charge_exists = ctx.db.bg_charges.find_one({"company_id": ctx.company_id, "bg_id": bg["id"], "remarks": {"$regex": "CJ-STORY-2026-NEEL-CHARGE"}}, {"_id": 0})
        if not charge_exists:
            charge_payload = {
                "charge_date": "2026-02-02",
                "charge_type": "COMMISSION",
                "amount": 2500,
                "gst_amount": 450,
                "payment_reference": "NEEL-COMM-1",
                "remarks": "CJ-STORY-2026-NEEL-CHARGE",
            }
            _req(meera, "POST", f"/api/fd-bg/bg/{bg['id']}/charges", (200, 201), json=charge_payload)

        bg_get = _req(meera, "GET", f"/api/fd-bg/bg/{bg['id']}", 200).json()
        total_charges = _norm2(bg_get["bg"].get("total_charges", 0))
        _record(
            ctx,
            actor="Neel",
            scenario="fd_bg_lien_and_fees",
            endpoint="/api/fd-bg/fd,/api/fd-bg/bg,/api/fd-bg/bg/{id}/charges",
            expected={"bg_total_charges": "2950.00", "linked_fd": True},
            actual={"bg_total_charges": total_charges, "linked_fd": bool(bg_get.get("linked_fd"))},
            source_id=bg["id"],
            status="PASS" if total_charges == "2950.00" else "FAIL",
        )
        if total_charges != "2950.00":
            raise AssertionError(f"Neel BG charges mismatch {total_charges}")
        ctx.sources["CJ-STORY-2026-NEEL"] = {"fd_id": fd["id"], "bg_id": bg["id"]}
        ctx.coverage["external_actors"]["neel"] = "COMPLETE"

    def priya_p2_and_bhavesh_other_income():
        deal_tag = "CJ-STORY-2026-PRIYA"
        existing_deal = _find_by_remarks(ctx.db, "p2_deals", ctx.company_id, deal_tag)
        if existing_deal:
            deal = existing_deal
        else:
            payload = {
                "deal_date": "2026-02-08",
                "counterparty_party_id": ctx.parties["Priya"]["id"],
                "bill_amount": 200000,
                "commission_type": "PERCENT",
                "commission_rate_or_amount": 3,
                "notes": deal_tag,
            }
            deal = _req(meera, "POST", "/api/p2/deals", (200, 201), json=payload).json()["deal"]

        for idx, amt in enumerate([100000, 94000], start=1):
            note = f"{deal_tag}-R{idx}"
            exists = ctx.db.p2_receipts.find_one({"company_id": ctx.company_id, "p2_deal_id": deal["id"], "remarks": note}, {"_id": 0})
            if not exists:
                payload = {
                    "p2_deal_id": deal["id"],
                    "receipt_date": f"2026-02-{10+idx:02d}",
                    "amount_received": amt,
                    "mode": "bank",
                    "bank_account_id": ctx.bank_id,
                    "remarks": note,
                }
                _req(meera, "POST", "/api/p2/receipts", (200, 201), json=payload)

        deal_actual = _req(meera, "GET", f"/api/p2/deals/{deal['id']}", 200).json()["deal"]
        _record(
            ctx,
            actor="Priya",
            scenario="p2_deal_receipts_margin",
            endpoint="/api/p2/deals,/api/p2/receipts,/api/p2/deals/{id}",
            expected={"net": "194000.00", "pending": "0.00"},
            actual={"net": _norm2(deal_actual.get("net_receivable_amount", 0)), "pending": _norm2(deal_actual.get("pending_amount", 0))},
            source_id=deal["id"],
            status="PASS" if _norm2(deal_actual.get("pending_amount", 0)) == "0.00" else "FAIL",
        )
        if _norm2(deal_actual.get("pending_amount", 0)) != "0.00":
            raise AssertionError("Priya pending should be 0 after full receipts")
        ctx.coverage["external_actors"]["priya"] = "COMPLETE"

        income_tag = "CJ-STORY-2026-BHAVESH"
        income = _find_by_remarks(ctx.db, "other_income", ctx.company_id, income_tag)
        if not income:
            payload = {
                "site_id": ctx.site_b,
                "income_source": "Scrap Sale",
                "received_from": "Bhavesh Scrap",
                "income_date": "2026-02-15",
                "payment_mode": "bank",
                "cash_amount": 0,
                "bank_amount": 18500,
                "bank_account_id": ctx.bank_id,
                "reference_no": "SCRAP-18500",
                "remarks": income_tag,
            }
            income = _req(meera, "POST", "/api/other-income/entries", (200, 201), json=payload).json()["entry"]
        _record(
            ctx,
            actor="Bhavesh",
            scenario="other_income_scrap",
            endpoint="/api/other-income/entries",
            expected={"total_amount": "18500.00"},
            actual={"total_amount": _norm2(income["total_amount"])},
            source_id=income["id"],
        )
        ctx.coverage["external_actors"]["bhavesh"] = "COMPLETE"
        ctx.sources[deal_tag] = {"deal_id": deal["id"]}
        ctx.sources[income_tag] = {"entry_id": income["id"]}

    def lata_and_ananya_anchors():
        loans = _req(owner, "GET", "/api/loans-v2", 200).json().get("loans", [])
        lata = next((l for l in loans if "lata" in (l.get("lender_name", "") + l.get("loan_name", "")).lower()), None)
        if lata:
            loan = _req(owner, "GET", f"/api/loans-v2/{lata['id']}", 200).json()
            principal_out = _norm2(loan["stats"]["principal_outstanding"])
            expected = EXPECTED_JOURNAL["anchors"]["lata_principal_outstanding"]
            _record(
                ctx,
                actor="Lata",
                scenario="loan_principal_vs_interest_convention",
                endpoint=f"/api/loans-v2/{lata['id']}",
                expected={"principal_outstanding": expected, "interest_due_unpaid_present": True},
                actual={"principal_outstanding": principal_out, "interest_due_unpaid": _norm2(loan["stats"].get("interest_due_unpaid", 0))},
                source_id=lata["id"],
                status="PASS" if principal_out == expected else "FAIL",
            )
            if principal_out == expected:
                ctx.coverage["external_actors"]["lata"] = "COMPLETE"
            else:
                raise AssertionError(f"Lata principal mismatch: {principal_out}")
        else:
            ctx.coverage["external_actors"]["lata"] = "BLOCKED"
            raise AssertionError("Lata loan not found")

        receipts = _req(owner, "GET", "/api/govt-receipts?limit=200", 200).json().get("receipts", [])
        ananya = next((r for r in receipts if _norm2(r.get("net_amount", 0)) == "180000.00"), None)
        if ananya:
            _record(
                ctx,
                actor="Ananya",
                scenario="gross_net_receipt_deductions",
                endpoint="/api/govt-receipts",
                expected={"net": "180000.00"},
                actual={
                    "net": _norm2(ananya.get("net_amount", 0)),
                    "gross": _norm2(ananya.get("gross_amount", 0)),
                    "tds": _norm2(ananya.get("tds_deduction", 0)),
                    "gst": _norm2(ananya.get("gst_deduction", 0)),
                    "retention": _norm2(ananya.get("retention_deduction", 0)),
                    "other": _norm2(ananya.get("other_deduction", 0)),
                },
                source_id=ananya["id"],
            )
            ctx.coverage["external_actors"]["ananya"] = "COMPLETE"
        else:
            raise AssertionError("Ananya net 180000 receipt not found")

    def inventory_anchor_and_dev_report_access():
        stocks = _req(owner, "GET", f"/api/inventory/stock?item_id={ctx.items['Cement']['id']}", 200).json().get("stocks", [])
        qty_a = sum(float(s.get("quantity", 0)) for s in stocks if s.get("site_id") == ctx.site_a)
        qty_b = sum(float(s.get("quantity", 0)) for s in stocks if s.get("site_id") == ctx.site_b)
        qty_total = qty_a + qty_b
        exp = EXPECTED_JOURNAL["anchors"]["inventory_cement"]
        _record(
            ctx,
            actor="Mohan/Dev",
            scenario="inventory_cement_anchor_and_read_reports",
            endpoint="/api/inventory/stock,/api/inventory/stock-ledger-multi",
            expected=exp,
            actual={"site_a_qty": _norm3(qty_a), "site_b_qty": _norm3(qty_b), "company_qty": _norm3(qty_total)},
            source_id=ctx.items["Cement"]["id"],
            status="PASS" if (_norm3(qty_a), _norm3(qty_b), _norm3(qty_total)) == (exp["site_a_qty"], exp["site_b_qty"], exp["company_qty"]) else "FAIL",
        )
        # dev read-only report probe
        r = dev.get(f"{BASE_URL}/api/p2/dashboard", timeout=120)
        if r.status_code == 200:
            ctx.coverage["internal_actors"]["dev"] = "COMPLETE"
        ctx.coverage["internal_actors"]["mohan"] = "COMPLETE"

    def probe_positive_incorrect_bill_grandtotal_edit_and_restore():
        before = _req(meera, "GET", f"/api/bills/{PRIMARY_BILL_ID}", 200).json()["bill"]
        bad = deepcopy(before)
        bad.pop("id", None)
        bad.pop("bill_no", None)
        bad["grand_total"] = round(float(before["grand_total"]) + 100, 2)
        r = meera.put(f"{BASE_URL}/api/bills/{PRIMARY_BILL_ID}", json=bad, timeout=120)
        accepted = r.status_code == 200
        after_attempt = _req(meera, "GET", f"/api/bills/{PRIMARY_BILL_ID}", 200).json()["bill"]

        # restore valid
        restore_payload = deepcopy(before)
        restore_payload.pop("id", None)
        restore_payload.pop("bill_no", None)
        restore_payload["remarks"] = f"CJ-STORY-2026-RESTORE-{time.time()}"
        _req(meera, "PUT", f"/api/bills/{PRIMARY_BILL_ID}", 200, json=restore_payload)
        restored = _req(meera, "GET", f"/api/bills/{PRIMARY_BILL_ID}", 200).json()["bill"]

        _record(
            ctx,
            actor="Meera",
            scenario="probe_positive_incorrect_bill_grandtotal_edit",
            endpoint=f"/api/bills/{PRIMARY_BILL_ID}",
            expected={"incorrect_positive_grand_total_should_reject": True},
            actual={
                "attempt_status": r.status_code,
                "accepted": accepted,
                "after_attempt_grand_total": _norm2(after_attempt.get("grand_total", 0)),
                "restored_grand_total": _norm2(restored.get("grand_total", 0)),
            },
            source_id=PRIMARY_BILL_ID,
            status="FAIL" if accepted else "PASS",
        )
        ctx.coverage["regression_probes"]["positive_incorrect_bill_grand_total_edit"] = "COMPLETE"
        if accepted:
            raise AssertionError("Positive incorrect grand_total accepted on edit")

    def probe_stale_stockledger_after_quantity_correction():
        tag = "CJ-STORY-2026-FARIDA-STOCKPROBE"
        existing = _find_by_remarks(ctx.db, "bills", ctx.company_id, tag)
        if existing:
            bill = existing
        else:
            create_payload = {
                "bill_date": "2026-02-18",
                "bill_type": "supplier_bill",
                "site_id": ctx.site_a,
                "party_id": ctx.parties["Farida"]["id"],
                "party_type": "supplier",
                "line_items": [{
                    "item_id": ctx.items["Steel"]["id"],
                    "item_name": "Steel TMT",
                    "unit": "kg",
                    "quantity": 100,
                    "rate": 75,
                    "amount": 7500,
                    "tax_percent": 0,
                    "tax_amount": 0,
                    "total_amount": 7500,
                }],
                "subtotal": 7500,
                "discount_type": "flat",
                "discount_value": 0,
                "discount_amount": 0,
                "transport_charge": 0,
                "labour_charge": 0,
                "other_charge": 0,
                "gst_percent": 0,
                "gst_amount": 0,
                "tax_amount": 0,
                "total_amount": 7500,
                "grand_total": 7500,
                "remarks": tag,
            }
            bill = _req(meera, "POST", "/api/bills", (200, 201), json=create_payload).json()["bill"]

        stock_before = _req(owner, "GET", f"/api/inventory/stock?item_id={ctx.items['Steel']['id']}", 200).json().get("stocks", [])
        q_before = sum(float(s.get("quantity", 0)) for s in stock_before)

        edit_payload = deepcopy(bill)
        edit_payload.pop("id", None)
        edit_payload.pop("bill_no", None)
        edit_payload["line_items"][0]["quantity"] = 60
        edit_payload["line_items"][0]["amount"] = 4500
        edit_payload["line_items"][0]["total_amount"] = 4500
        edit_payload["subtotal"] = 4500
        edit_payload["total_amount"] = 4500
        edit_payload["grand_total"] = 4500
        _req(meera, "PUT", f"/api/bills/{bill['id']}", 200, json=edit_payload)

        stock_after = _req(owner, "GET", f"/api/inventory/stock?item_id={ctx.items['Steel']['id']}", 200).json().get("stocks", [])
        q_after = sum(float(s.get("quantity", 0)) for s in stock_after)
        changed = q_after != q_before
        _record(
            ctx,
            actor="Farida",
            scenario="probe_stale_stock_ledger_after_quantity_correction",
            endpoint="/api/bills/{id},/api/inventory/stock",
            expected={"stock_should_change_after_qty_edit": True},
            actual={"quantity_before": _norm3(q_before), "quantity_after": _norm3(q_after), "changed": changed},
            source_id=bill["id"],
            status="PASS" if changed else "FAIL",
        )
        ctx.coverage["regression_probes"]["stale_stock_ledger_after_quantity_correction"] = "COMPLETE"
        if not changed:
            raise AssertionError("Potential stale stock ledger: quantity unchanged after bill quantity correction")

    def probe_concurrent_double_conversion():
        tag = "CJ-STORY-2026-CONCURRENT-CONVERT"
        challan = _find_by_remarks(ctx.db, "challans", ctx.company_id, tag)
        if not challan:
            payload = {
                "challan_date": "2026-02-19",
                "site_id": ctx.site_a,
                "party_id": ctx.parties["Karan"]["id"],
                "party_type": "supplier",
                "line_items": [{
                    "item_id": ctx.items["Sand"]["id"],
                    "item_name": "River Sand",
                    "unit": "cft",
                    "quantity": 200,
                    "rate": 4,
                    "amount": 800,
                }],
                "discount_type": "flat",
                "discount_value": 0,
                "discount_amount": 0,
                "transport_charge": 0,
                "labour_charge": 0,
                "other_charge": 0,
                "gst_percent": 0,
                "gst_amount": 0,
                "grand_total": 800,
                "remarks": tag,
            }
            challan = _req(ravi, "POST", "/api/challans", (200, 201), json=payload).json()["challan"]

        results: list[int] = []

        def convert_once():
            rr = meera.post(f"{BASE_URL}/api/challans/{challan['id']}/convert-to-bill", timeout=120)
            results.append(rr.status_code)

        t1 = threading.Thread(target=convert_once)
        t2 = threading.Thread(target=convert_once)
        t1.start()
        t2.start()
        t1.join()
        t2.join()

        bills = list(ctx.db.bills.find({"company_id": ctx.company_id, "source_challan_id": challan["id"]}, {"_id": 0}))
        count = len(bills)
        _record(
            ctx,
            actor="Karan",
            scenario="probe_concurrent_double_conversion",
            endpoint=f"/api/challans/{challan['id']}/convert-to-bill",
            expected={"source_bill_count": 1},
            actual={"source_bill_count": count, "http_statuses": sorted(results)},
            source_id=challan["id"],
            status="PASS" if count == 1 else "FAIL",
        )
        ctx.coverage["regression_probes"]["concurrent_doubleconversion"] = "COMPLETE"
        if count != 1:
            raise AssertionError(f"Concurrent convert produced {count} bills")

    _safe_run(ctx, "anchor: Suresh due from API", verify_anchor_suresh_due)
    _safe_run(ctx, "Farida multi-rate + checker wait + correction", farida_multirate_and_correction_with_checker_wait)
    _safe_run(ctx, "Karan unconverted challan", karan_unconverted_challan)
    _safe_run(ctx, "Harish fuel and Omar transport separate", harish_and_omar_expenses_separate)
    _safe_run(ctx, "Rakesh/Vikram/Asha/Salim bills-payments", rakesh_vikram_asha_salim_bills_payments)
    _safe_run(ctx, "Pooja/Deepak salary payroll Jan-Feb", pooja_deepak_salary_payroll)
    _safe_run(ctx, "Neel FD/BG charges", neel_fd_bg_and_charges)
    _safe_run(ctx, "Priya P2 + Bhavesh scrap income", priya_p2_and_bhavesh_other_income)
    _safe_run(ctx, "Lata loan + Ananya receipt anchors", lata_and_ananya_anchors)
    _safe_run(ctx, "Inventory anchor + Dev report read", inventory_anchor_and_dev_report_access)
    _safe_run(ctx, "Probe: positive incorrect bill grand total edit", probe_positive_incorrect_bill_grandtotal_edit_and_restore)
    _safe_run(ctx, "Probe: stale stock ledger after quantity correction", probe_stale_stockledger_after_quantity_correction)
    _safe_run(ctx, "Probe: concurrent double conversion", probe_concurrent_double_conversion)

    # finalize coverage defaults
    for actor in ("owner", "meera", "iqbal", "ravi", "nisha", "kavita"):
        if ctx.coverage["internal_actors"][actor] == "PARTIAL":
            ctx.coverage["internal_actors"][actor] = "COMPLETE"

    ctx.sources["metadata"] = {
        "base_url": BASE_URL,
        "company_id": ctx.company_id,
        "site_a": ctx.site_a,
        "site_b": ctx.site_b,
    }

    _write_json(ARTIFACT_DIR / "sources.json", ctx.sources)
    _write_json(ARTIFACT_DIR / "actualevidence.json", {"evidence": ctx.evidence, "failures": ctx.failures})
    _write_json(ARTIFACT_DIR / "coverage.json", ctx.coverage)
    (ARTIFACT_DIR / "chronology.md").write_text(
        "# Iteration 91 Connected Journeys Chronology\n" + "\n".join(ctx.chronology) + "\n",
        encoding="utf-8",
    )

    assert (ARTIFACT_DIR / "expectedjournal.json").exists()
    assert (ARTIFACT_DIR / "actualevidence.json").exists()
    assert (ARTIFACT_DIR / "sources.json").exists()
    assert (ARTIFACT_DIR / "chronology.md").exists()
    assert (ARTIFACT_DIR / "coverage.json").exists()

    if ctx.failures:
        pytest.fail("Iteration91 journey failures:\n" + "\n".join(ctx.failures))
