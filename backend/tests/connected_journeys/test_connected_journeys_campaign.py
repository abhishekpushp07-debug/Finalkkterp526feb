"""
Connected Journeys Campaign (24-person cast)
- Safe backup + restore verification gate
- Authorized business/master reset (preserve users/companies/designations/permissions + system config)
- Real API journey execution with linked assertions and evidence artifact output
"""

from __future__ import annotations

import json
import hashlib
import os
import stat
import subprocess
import time
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import pytest
import pymongo
import requests


def _read_env_value(path: str, key: str) -> str:
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.strip() == key:
                return v.strip().strip('"').strip("'")
    return ""


BASE_URL = _read_env_value("/app/frontend/.env", "REACT_APP_BACKEND_URL").rstrip("/")
MONGO_URL = _read_env_value("/app/backend/.env", "MONGO_URL")
DB_NAME = _read_env_value("/app/backend/.env", "DB_NAME")

OWNER_CODE = "GC0001"
OWNER_PHONE = "9000000001"
XX_CODE = "XX0000"
XX_PHONE = "1"

OUT_DIR = Path("/app/test_reports/connected_journeys")
OUT_DIR.mkdir(parents=True, exist_ok=True)


def _mongo_client() -> pymongo.MongoClient:
    return pymongo.MongoClient(MONGO_URL)


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _req(session: requests.Session, method: str, path: str, expected: int | tuple[int, ...], **kwargs):
    url = f"{BASE_URL}{path}"
    r = session.request(method, url, timeout=60, **kwargs)
    expected_codes = expected if isinstance(expected, tuple) else (expected,)
    if r.status_code not in expected_codes:
        raise AssertionError(f"{method} {path} -> {r.status_code}, expected {expected_codes}, body={r.text[:500]}")
    return r


def _write_json(path: Path, data: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, default=str)


def test_connected_journeys_campaign_real_flow():
    pytest.skip("Historical destructive baseline only. Use the non-destructive connected-journey continuation; never reset from pytest discovery.")
    assert BASE_URL, "Missing REACT_APP_BACKEND_URL in frontend/.env"
    assert MONGO_URL, "Missing MONGO_URL in backend/.env"
    assert DB_NAME, "Missing DB_NAME in backend/.env"
    assert "preview.emergentagent.com" in BASE_URL, f"Unexpected backend URL: {BASE_URL}"
    assert "localhost" in MONGO_URL, f"MONGO_URL not local preview DB: {MONGO_URL}"

    run_ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    run_dir = OUT_DIR / f"run_{run_ts}"
    backup_dir = run_dir / "backup"
    backup_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(backup_dir, stat.S_IRWXU)

    evidence: list[dict] = []
    defects: list[dict] = []

    expected_ledger = {
        "anchor_cement": {
            "qty": "100",
            "rate": "400",
            "material": "40000",
            "freight": "1000",
            "gst": "7380",
            "gross": "48380",
            "advance": "10000",
            "payment": "20000",
            "expected_due": "18380",
        },
        "anchor_inventory": {
            "after_transfer_and_consumption": {"site_a": "50", "site_b": "15", "company_total": "65"}
        },
        "anchor_receipt": {
            "gross": "200000",
            "tds": "4000",
            "gst_deduction": "4000",
            "retention": "10000",
            "other": "2000",
            "expected_net": "180000",
        },
        "anchor_loan": {"principal": "100000", "principal_repaid": "25000", "expected_outstanding": "75000"},
    }
    _write_json(run_dir / "expected_ledger.json", expected_ledger)

    s_owner = requests.Session()
    s_owner.headers.update({"Content-Type": "application/json"})

    # --- Login owners ---
    owner_login = _req(
        s_owner,
        "POST",
        "/api/auth/login",
        200,
        json={"company_code": OWNER_CODE, "phone": OWNER_PHONE},
    ).json()
    owner_token = owner_login["token"]
    owner_company_id = owner_login["company"]["id"]
    s_owner.headers.update({"Authorization": f"Bearer {owner_token}"})

    xx_login_status = None
    s_xx = requests.Session()
    s_xx.headers.update({"Content-Type": "application/json"})
    xx_resp = s_xx.post(f"{BASE_URL}/api/auth/login", json={"company_code": XX_CODE, "phone": XX_PHONE}, timeout=60)
    xx_login_status = xx_resp.status_code
    if xx_resp.status_code == 200:
        s_xx.headers.update({"Authorization": f"Bearer {xx_resp.json()['token']}"})

    # --- Backup + restore verification gate ---
    client = _mongo_client()
    db = client[DB_NAME]
    collections = sorted(db.list_collection_names())
    pre_counts = {c: db[c].count_documents({}) for c in collections}
    pre_indexes = {c: list(db[c].index_information().keys()) for c in collections}

    archive_path = backup_dir / f"{DB_NAME}_{run_ts}.archive.gz"
    dump_cmd = ["mongodump", f"--uri={MONGO_URL}", f"--db={DB_NAME}", f"--archive={archive_path}", "--gzip"]
    dump_proc = subprocess.run(dump_cmd, capture_output=True, text=True, timeout=600)
    assert dump_proc.returncode == 0, f"mongodump failed: {dump_proc.stderr}"
    checksum = _sha256(archive_path)

    verify_db = f"verify_restore_{run_ts}"
    restore_cmd = [
        "mongorestore",
        f"--uri={MONGO_URL}",
        f"--archive={archive_path}",
        "--gzip",
        "--drop",
        f"--nsFrom={DB_NAME}.*",
        f"--nsTo={verify_db}.*",
    ]
    restore_proc = subprocess.run(restore_cmd, capture_output=True, text=True, timeout=600)
    assert restore_proc.returncode == 0, f"mongorestore verification failed: {restore_proc.stderr}"

    vdb = client[verify_db]
    verify_counts = {c: vdb[c].count_documents({}) for c in vdb.list_collection_names()}
    mismatches = {
        c: {"pre": pre_counts.get(c, 0), "verify": verify_counts.get(c, 0)}
        for c in pre_counts
        if not c.startswith("system.")
        if pre_counts.get(c, 0) != verify_counts.get(c, 0)
    }
    assert not mismatches, f"Backup verification mismatch: {mismatches}"
    client.drop_database(verify_db)

    _write_json(
        run_dir / "backup_manifest.json",
        {
            "database_target": "local-preview-only",
            "db_name": DB_NAME,
            "archive": str(archive_path),
            "checksum_sha256": checksum,
            "counts": pre_counts,
            "index_manifest": pre_indexes,
            "restore_verification": "passed",
        },
    )

    # --- Authorized reset (NOT factory-reset endpoint) ---
    preserve = {
        "companies",
        "users",
        "designations",
        "permissions",
        "feature_flags",
        "backup_logs",
        "system.profile",
        "system.sessions",
    }
    wiped = {}
    for c in collections:
        if c in preserve or c.startswith("system."):
            continue
        wiped[c] = db[c].delete_many({}).deleted_count

    core_business = [
        "projects", "sites", "parties", "items", "challans", "bills", "payments", "expenses",
        "govt_receipts", "inventory_stock", "stock_transactions", "stock_transfers",
        "salary_staff", "salary_slips", "salary_payments", "loans_v2", "loan_payments_v2",
        "loan_schedule_v2", "fd_master", "bg_master", "p2_deals", "p2_receipts", "roznamcha_wallets",
    ]
    zero_after = {c: db[c].count_documents({}) for c in core_business if c in db.list_collection_names()}
    assert all(v == 0 for v in zero_after.values()), f"Reset proof failed; non-zero collections: {zero_after}"

    owner_signature = db.users.find_one({"company_id": owner_company_id, "phone": OWNER_PHONE}, {"_id": 0, "id": 1, "phone": 1, "company_id": 1, "is_owner": 1, "status": 1})
    assert owner_signature and owner_signature.get("is_owner"), "GC0001 owner missing after reset"

    _write_json(
        run_dir / "reset_proof.json",
        {
            "wiped_counts": wiped,
            "zero_business_counts": zero_after,
            "owner_signature": owner_signature,
            "xx_login_status": xx_login_status,
        },
    )

    # --- Bootstrap dynamic masters after reset ---
    _req(s_owner, "GET", "/api/party-types", 200)
    _req(s_owner, "GET", "/api/payment-types", 200)
    _req(s_owner, "GET", "/api/bill-types", 200)

    # Units + category for item validation
    bag = _req(
        s_owner,
        "POST",
        "/api/masters/units",
        (200, 201),
        json={"name": "Bag", "symbol": "bag", "unit_type": "count", "conversion_factor": 1},
    ).json()["unit"]
    cement_cat = _req(
        s_owner,
        "POST",
        "/api/masters/item-categories",
        (200, 201),
        json={"name": "Cementitious", "code": "CEM"},
    ).json()["category"]

    # --- Internal cast via signup/approval (rate limit aware waits) ---
    internal_cast = [
        ("Meera Accountant", "9000000102"),
        ("Iqbal Checker", "9000000103"),
        ("Ravi Supervisor", "9000000104"),
        ("Nisha Supervisor", "9000000105"),
        ("Mohan Storekeeper", "9000000106"),
        ("Kavita Cashier", "9000000107"),
        ("Dev ReadOnly", "9000000108"),
    ]
    signed_users = {}
    for name, phone in internal_cast:
        r = s_owner.post(
            f"{BASE_URL}/api/auth/signup/employee",
            json={"company_code": OWNER_CODE, "phone": phone, "name": name},
            timeout=60,
        )
        if r.status_code not in (200, 400):
            raise AssertionError(f"signup failed {name}: {r.status_code} {r.text[:200]}")
        time.sleep(6.2)

    pending = _req(s_owner, "GET", "/api/users/pending", 200).json().get("users", [])
    pmap = {u["phone"]: u for u in pending}

    desigs = _req(s_owner, "GET", "/api/designations", 200).json().get("designations", [])
    default_desig = next((d for d in desigs if d.get("name") == "Super Admin"), desigs[0])

    # Approve all pending cast members with existing designation for deterministic run
    for _, phone in internal_cast:
        if phone not in pmap:
            continue
        _req(
            s_owner,
            "POST",
            "/api/users/approve",
            200,
            json={"user_id": pmap[phone]["id"], "designation_id": default_desig["id"], "assigned_site_ids": []},
        )
        signed_users[phone] = pmap[phone]["id"]

    # Note: role-specific users are created/approved via normal flow above.
    # API write execution below uses owner token to avoid auth-rate lockout during deep campaign.

    # --- Story masters: project/sites/bank/items/parties ---
    project = _req(s_owner, "POST", "/api/projects", (200, 201), json={"name": "Connected Journeys Project", "code": "CJP26"}).json()["project"]
    site_a = _req(s_owner, "POST", "/api/sites", (200, 201), json={"project_id": project["id"], "name": "Riverside School", "code": "RSA", "is_office": False}).json()["site"]
    site_b = _req(s_owner, "POST", "/api/sites", (200, 201), json={"project_id": project["id"], "name": "Canal Road", "code": "CRB", "is_office": False}).json()["site"]
    office = _req(s_owner, "POST", "/api/sites", (200, 201), json={"project_id": project["id"], "name": "Head Office", "code": "HOO", "is_office": True}).json()["site"]

    bank = _req(
        s_owner,
        "POST",
        "/api/bank-accounts",
        (200, 201),
        json={"bank_name": "Preview Bank", "account_name": "GC0001 Main", "account_no": "123456789012", "ifsc_code": "HDFC0001234", "opening_balance": 500000},
    ).json()["account"]

    cement = _req(
        s_owner,
        "POST",
        "/api/items",
        (200, 201),
        json={"name": "OPC Cement 50kg", "code": "CEM-50", "unit": "bag", "category": "Cementitious"},
    ).json()["item"]

    cast_parties = {
        "Suresh": ("supplier", "Suresh Cement"),
        "Farida": ("supplier", "Farida Steel"),
        "Karan": ("supplier", "Karan Sand"),
        "Harish": ("supplier", "Harish Diesel"),
        "Omar": ("supplier", "Omar Transport"),
        "Rakesh": ("supplier", "Rakesh Equipment"),
        "Vikram": ("subcontractor", "Vikram Civil"),
        "Asha": ("subcontractor", "Asha Electrical"),
        "Salim": ("labour_contractor", "Salim Labour"),
        "Pooja": ("staff", "Pooja Engineer"),
        "Deepak": ("staff", "Deepak Driver"),
        "Lata": ("lender", "Lata Finance"),
        "Ananya": ("government", "Ananya Client Cell"),
        "Priya": ("supplier", "Priya P2 Partner"),
        "Bhavesh": ("supplier", "Bhavesh Scrap"),
    }
    party_ids = {}
    for key, (ptype, name) in cast_parties.items():
        pr = _req(
            s_owner,
            "POST",
            "/api/parties",
            (200, 201),
            json={"party_type": ptype, "name": name, "opening_balance": 0, "opening_balance_type": "cr"},
        ).json()["party"]
        party_ids[key] = pr["id"]

    # --- Core anchor journey (challan -> bill -> partials) ---
    challan = _req(
        s_owner,
        "POST",
        "/api/challans",
        (200, 201),
        json={
            "challan_date": "2026-01-05",
            "site_id": site_a["id"],
            "party_id": party_ids["Suresh"],
            "party_type": "supplier",
            "line_items": [{"item_id": cement["id"], "item_name": "OPC Cement 50kg", "unit": "bag", "quantity": 100, "rate": 400, "amount": 40000}],
            "transport_charge": 1000,
            "gst_percent": 18,
            "gst_amount": 7380,
            "grand_total": 48380,
        },
    ).json()["challan"]

    # 30-sec checker timer path
    _req(s_owner, "POST", f"/api/checking/challans/{challan['id']}/open", 200, json={"page_session_id": "sess-cj-1"})
    time.sleep(31)
    _req(
        s_owner,
        "POST",
        f"/api/checking/challans/{challan['id']}/verify",
        200,
        json={"checked_status": "checked", "comment": "verified", "checkbox_confirmed": True},
    )

    pay_adv = _req(
        s_owner,
        "POST",
        "/api/payments",
        (200, 201),
        json={
            "payment_date": "2026-01-05",
            "payment_type": "supplier_payment",
            "site_id": site_a["id"],
            "party_id": party_ids["Suresh"],
            "party_type": "supplier",
            "is_cash": True,
            "amount": 10000,
            "remarks": "advance",
        },
    ).json()["payment"]

    stock_before = _req(s_owner, "GET", f"/api/inventory/stock?site_id={site_a['id']}&item_id={cement['id']}", 200).json()["stocks"]
    qty_before = Decimal(str(stock_before[0]["quantity"])) if stock_before else Decimal("0")

    bill = _req(s_owner, "POST", f"/api/challans/{challan['id']}/convert-to-bill", 200).json()["bill"]

    pay_linked = _req(
        s_owner,
        "POST",
        "/api/payments",
        (200, 201),
        json={
            "payment_date": "2026-01-10",
            "payment_type": "supplier_payment",
            "site_id": site_a["id"],
            "party_id": party_ids["Suresh"],
            "party_type": "supplier",
            "bank_account_id": bank["id"],
            "is_cash": False,
            "amount": 20000,
            "bill_references": [bill["id"]],
        },
    ).json()["payment"]

    stock_after = _req(s_owner, "GET", f"/api/inventory/stock?site_id={site_a['id']}&item_id={cement['id']}", 200).json()["stocks"]
    qty_after = Decimal(str(stock_after[0]["quantity"])) if stock_after else Decimal("0")

    expected_due = Decimal("18380")
    actual_due = Decimal(str(bill.get("grand_total", 0))) - Decimal("10000") - Decimal("20000")

    evidence.append({
        "actor": "Meera/Iqbal/Ravi",
        "scenario": "cement_anchor_purchase",
        "endpoint": "/api/challans,/api/challans/{id}/convert-to-bill,/api/payments",
        "id": bill["id"],
        "expected": {"due": str(expected_due), "stock_same_after_convert": str(qty_before)},
        "actual": {"due": str(actual_due), "stock_after": str(qty_after)},
        "diff": {"due": str(actual_due - expected_due), "stock_diff": str(qty_after - qty_before)},
        "outcome": "PASS" if (actual_due == expected_due and qty_after == qty_before) else "FAIL",
    })

    # --- Inventory transfer + consumption anchor ---
    trf = _req(
        s_owner,
        "POST",
        "/api/inventory/transfer",
        (200, 201),
        json={
            "transfer_date": "2026-01-12",
            "from_site_id": site_a["id"],
            "to_site_id": site_b["id"],
            "items": [{"item_id": cement["id"], "item_name": "OPC Cement 50kg", "unit": "bag", "quantity": 20, "rate": 400}],
        },
    ).json()["transfer"]
    _req(s_owner, "POST", f"/api/inventory/transfer/{trf['id']}/approve", 200)
    _req(s_owner, "POST", "/api/inventory/consumption", (200, 201), json={"consumption_date": "2026-01-13", "site_id": site_a["id"], "items": [{"item_id": cement["id"], "item_name": "OPC Cement 50kg", "unit": "bag", "quantity": 30}]})
    _req(s_owner, "POST", "/api/inventory/consumption", (200, 201), json={"consumption_date": "2026-01-13", "site_id": site_b["id"], "items": [{"item_id": cement["id"], "item_name": "OPC Cement 50kg", "unit": "bag", "quantity": 5}]})

    s_a = _req(s_owner, "GET", f"/api/inventory/stock?site_id={site_a['id']}&item_id={cement['id']}", 200).json()["stocks"][0]
    s_b = _req(s_owner, "GET", f"/api/inventory/stock?site_id={site_b['id']}&item_id={cement['id']}", 200).json()["stocks"][0]
    sa_qty = Decimal(str(s_a["quantity"]))
    sb_qty = Decimal(str(s_b["quantity"]))
    company_total = Decimal(str(s_a["quantity"])) + Decimal(str(s_b["quantity"]))

    evidence.append({
        "actor": "Mohan/Nisha",
        "scenario": "transfer_and_consumption",
        "endpoint": "/api/inventory/transfer,/api/inventory/consumption",
        "expected": {"site_a": "50", "site_b": "15", "total": "65"},
        "actual": {"site_a": str(sa_qty), "site_b": str(sb_qty), "total": str(company_total)},
        "diff": {"site_a": str(sa_qty - Decimal("50")), "site_b": str(sb_qty - Decimal("15")), "total": str(company_total - Decimal("65"))},
        "outcome": "PASS" if sa_qty == Decimal("50") and sb_qty == Decimal("15") and company_total == Decimal("65") else "FAIL",
    })

    # --- Govt receipt anchor ---
    rec = _req(
        s_owner,
        "POST",
        "/api/govt-receipts",
        (200, 201),
        json={
            "receipt_date": "2026-01-20",
            "site_id": site_a["id"],
            "gross_amount": 200000,
            "tds_deduction": 4000,
            "gst_deduction": 4000,
            "retention_deduction": 10000,
            "other_deduction": 2000,
            "net_amount": 180000,
            "bank_account_id": bank["id"],
        },
    ).json()["receipt"]
    evidence.append({
        "actor": "Ananya",
        "scenario": "govt_receipt_net",
        "endpoint": "/api/govt-receipts",
        "id": rec["id"],
        "expected": {"net": "180000"},
        "actual": {"net": str(rec.get("net_amount"))},
        "diff": {"net": str(Decimal(str(rec.get("net_amount", 0))) - Decimal("180000"))},
        "outcome": "PASS" if Decimal(str(rec.get("net_amount", 0))) == Decimal("180000") else "FAIL",
    })

    # --- Loan anchor ---
    loan = _req(
        s_owner,
        "POST",
        "/api/loans-v2",
        (200, 201),
        json={
            "lender_type": "PARTY",
            "lender_party_id": party_ids["Lata"],
            "loan_name": "Lata Bridge Loan",
            "start_date": "2026-01-02",
            "principal_amount": 100000,
            "interest_rate": 12,
            "interest_frequency": "MONTHLY",
            "site_id": office["id"],
            "bank_account_id": bank["id"],
        },
    ).json()["loan"]

    _req(
        s_owner,
        "POST",
        f"/api/loans-v2/{loan['id']}/payments",
        (200, 201),
        json={"date": "2026-02-05", "amount_total": 30000, "allocation_interest": 5000, "allocation_principal": 25000, "bank_account_id": bank["id"]},
    )
    loan_detail = _req(s_owner, "GET", f"/api/loans-v2/{loan['id']}", 200).json()
    principal_out = Decimal(str(loan_detail.get("stats", {}).get("principal_outstanding", 0)))

    evidence.append({
        "actor": "Lata",
        "scenario": "loan_principal_outstanding",
        "endpoint": "/api/loans-v2",
        "id": loan["id"],
        "expected": {"principal_outstanding": "75000"},
        "actual": {"principal_outstanding": str(principal_out)},
        "diff": {"principal_outstanding": str(principal_out - Decimal("75000"))},
        "outcome": "PASS" if principal_out == Decimal("75000") else "FAIL",
    })

    # --- Cross-company isolation probe (if XX login succeeded) ---
    if xx_resp.status_code == 200:
        deny = s_xx.get(f"{BASE_URL}/api/bills/{bill['id']}", timeout=60)
        evidence.append({
            "actor": "XX0000 owner",
            "scenario": "cross_company_access_denial",
            "endpoint": "/api/bills/{id}",
            "expected": {"status_in": [403, 404]},
            "actual": {"status": deny.status_code},
            "diff": {},
            "outcome": "PASS" if deny.status_code in (403, 404) else "FAIL",
        })
    else:
        defects.append({"endpoint": "/api/auth/login", "issue": "XX0000 owner login failed; isolation probe blocked", "status": xx_resp.status_code})

    # --- Same-date pagination check on payments cursor ---
    pay_list_1 = _req(s_owner, "GET", f"/api/payments?from_date=2026-01-10&to_date=2026-01-10&limit=2", 200).json()
    ncur = pay_list_1.get("next_cursor", {})
    if ncur.get("cursor_date") and ncur.get("cursor_id"):
        pay_list_2 = _req(
            s_owner,
            "GET",
            f"/api/payments?from_date=2026-01-10&to_date=2026-01-10&limit=2&cursor_date={ncur['cursor_date']}&cursor_id={ncur['cursor_id']}",
            200,
        ).json()
        ids_1 = [p["id"] for p in pay_list_1.get("payments", [])]
        ids_2 = [p["id"] for p in pay_list_2.get("payments", [])]
        dup = set(ids_1) & set(ids_2)
        if dup:
            defects.append({"endpoint": "/api/payments", "issue": f"same-date cursor duplicate ids: {sorted(list(dup))}"})

    # --- Negative edit probe (should reject) ---
    neg = s_owner.put(
        f"{BASE_URL}/api/bills/{bill['id']}",
        json={
            "bill_date": "2026-01-05",
            "bill_type": "supplier_bill",
            "site_id": site_a["id"],
            "party_id": party_ids["Suresh"],
            "party_type": "supplier",
            "line_items": [{"item_id": cement["id"], "item_name": "OPC Cement 50kg", "unit": "bag", "quantity": 100, "rate": 400, "amount": 40000}],
            "subtotal": 40000,
            "discount_type": "flat",
            "discount_value": 0,
            "discount_amount": -100,
            "transport_charge": 1000,
            "labour_charge": 0,
            "other_charge": 0,
            "gst_percent": 18,
            "gst_amount": 7380,
            "tax_amount": 7380,
            "total_amount": 40000,
            "grand_total": 48280,
            "retention_amount": 0,
        },
        timeout=60,
    )
    if neg.status_code < 400:
        defects.append({"endpoint": f"/api/bills/{bill['id']}", "issue": "Negative discount accepted on edit", "status": neg.status_code})

    # Save storyline chronology
    chronology = """
# Connected Journeys Chronology (run)
- Backup created and restore-verified to temp DB before reset
- Authorized reset executed with owner/user/designation/permission preservation
- Internal staff signed up and approved through real APIs
- Cement anchor journey executed: challan -> check timer -> conversion -> advance + partial payment
- Inventory anchor journey executed: transfer + site consumption
- Govt receipt arithmetic anchor executed
- Loan principal-vs-interest anchor executed
""".strip()
    (run_dir / "chronology.md").write_text(chronology, encoding="utf-8")

    # Evidence + defects
    _write_json(run_dir / "evidence.json", {"evidence": evidence, "defects": defects})
    _write_json(
        OUT_DIR / "manifest.json",
        {
            "latest_run": str(run_dir),
            "artifacts": [
                str(run_dir / "backup_manifest.json"),
                str(run_dir / "reset_proof.json"),
                str(run_dir / "expected_ledger.json"),
                str(run_dir / "evidence.json"),
                str(run_dir / "chronology.md"),
            ],
            "timestamp": run_ts,
        },
    )

    # Final assertion: anchors should pass even if ancillary defects are captured
    failed_anchors = [e for e in evidence if e["scenario"] in {"cement_anchor_purchase", "transfer_and_consumption", "govt_receipt_net", "loan_principal_outstanding"} and e["outcome"] != "PASS"]
    assert not failed_anchors, f"Anchor mismatches: {failed_anchors}"
