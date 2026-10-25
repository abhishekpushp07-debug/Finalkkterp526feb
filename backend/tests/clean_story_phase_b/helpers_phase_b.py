from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

import pymongo
from dotenv import dotenv_values

from .config import COMPANY_CODE, EXPECTED, OWNER_PHONE, PHONES
from .helpers_api import expect_list_envelope, login, req
from .helpers_io import add_checkpoint, upsert_event


def _db():
    env = dotenv_values("/app/backend/.env")
    return pymongo.MongoClient(env["MONGO_URL"])[env["DB_NAME"]]


def _now_date() -> str:
    return datetime.now(timezone.utc).date().isoformat()


def _n2(v: Any) -> float:
    return float(Decimal(str(v or 0)).quantize(Decimal("0.01")))


def find_by_remarks(db, coll: str, company_id: str, remarks: str):
    return db[coll].find_one(
        {"company_id": company_id, "remarks": remarks},
        {"_id": 0},
        sort=[("created_at", -1)],
    )


def ensure_permissions(owner, manifest: dict[str, Any], site_a: str, site_b: str) -> None:
    perms = {
        "CSB_Accountant": [
            "bill_create", "bill_view", "bill_edit", "challan_view", "challan_convert",
            "payment_create", "payment_view", "payment_edit", "master_party", "master_item", "master_bank",
            "report_view", "ledger_view", "receipt_create", "receipt_view",
            "salary_create", "salary_view", "loan_manage", "loan_view",
            "fd_manage", "fd_view", "bg_manage", "bg_view", "p2_manage", "p2_view",
        ],
        "CSB_Checker": ["checking_view", "checking_verify", "challan_view", "bill_view", "payment_view", "report_view", "ledger_view"],
        "CSB_Supervisor_A": ["challan_create", "challan_view", "challan_edit", "bill_view", "report_view"],
        "CSB_Supervisor_B": ["challan_create", "challan_view", "challan_edit", "bill_view", "report_view"],
        "CSB_Storekeeper": ["challan_create", "challan_view", "challan_edit", "report_view"],
        "CSB_Cashier": ["payment_create", "payment_view", "payment_edit", "ledger_view", "report_view", "salary_create", "salary_view"],
        "CSB_Auditor": ["report_view", "ledger_view", "challan_view", "bill_view", "payment_view", "salary_view", "loan_view", "fd_view", "bg_view", "p2_view"],
    }
    desigs = req(owner, "GET", "/api/designations", 200).json().get("designations", [])
    by_name = {d["name"]: d for d in desigs}
    role_ids: dict[str, str] = {}
    for name, p in perms.items():
        payload = {"name": name, "description": "Clean Story Phase B role", "is_admin": False, "permissions": p}
        if name in by_name:
            req(owner, "PUT", f"/api/designations/{by_name[name]['id']}", 200, json=payload)
            role_ids[name] = by_name[name]["id"]
        else:
            made = req(owner, "POST", "/api/designations", (200, 201), json=payload).json()["designation"]
            role_ids[name] = made["id"]

    users = req(owner, "GET", "/api/users", 200).json().get("users", [])
    by_phone = {u.get("phone"): u for u in users}
    assignments = {
        PHONES["Meera"]: ("CSB_Accountant", []),
        PHONES["Iqbal"]: ("CSB_Checker", [site_a, site_b]),
        PHONES["Ravi"]: ("CSB_Supervisor_A", [site_a]),
        PHONES["Nisha"]: ("CSB_Supervisor_B", [site_b]),
        PHONES["Mohan"]: ("CSB_Storekeeper", [site_a, site_b]),
        PHONES["Kavita"]: ("CSB_Cashier", []),
        PHONES["Dev"]: ("CSB_Auditor", []),
    }
    for phone, (role_name, sites) in assignments.items():
        u = by_phone.get(phone)
        if not u:
            continue
        if u.get("designation_id") != role_ids[role_name] or u.get("assigned_site_ids", []) != sites or u.get("status") != "approved":
            req(owner, "POST", "/api/users/approve", 200, json={"user_id": u["id"], "designation_id": role_ids[role_name], "assigned_site_ids": sites})
    manifest.setdefault("phase_b_meta", {})["designation_set"] = "CSB_*"


def ensure_parties(owner, manifest: dict[str, Any], site_a: str) -> dict[str, dict]:
    req(owner, "GET", "/api/party-types", 200)
    pt = req(owner, "GET", "/api/payment-types", 200).json().get("payment_types", [])
    existing_codes = {x.get("code") for x in pt}
    needed_types = [
        ("Supplier Payment", "supplier_payment", ["supplier"]),
        ("Subcontractor Payment", "subcontractor_payment", ["subcontractor"]),
        ("Labour Payment", "labour_payment", ["labour_contractor"]),
        ("Staff Salary", "staff_salary", ["staff"]),
        ("Staff Advance", "staff_advance", ["staff"]),
    ]
    for nm, code, aps in needed_types:
        if code not in existing_codes:
            req(owner, "POST", "/api/payment-types", (200, 201), json={"name": nm, "code": code, "applicable_party_types": aps})
    req(owner, "GET", "/api/bill-types", 200)

    rows = expect_list_envelope(req(owner, "GET", "/api/parties?limit=500", 200).json(), ("data",))

    need = [
        ("Harish", "HARISH26", "supplier"),
        ("Omar", "OMAR26", "supplier"),
        ("Rakesh", "RAKESH26", "supplier"),
        ("Vikram", "VIKRAM26", "subcontractor"),
        ("Asha", "ASHA26", "subcontractor"),
        ("Salim", "SALIM26", "labour_contractor"),
        ("Lata", "LATA26", "lender"),
        ("Neel", "NEEL26", "lender"),
        ("Priya", "PRIYA26", "supplier"),
        ("Pooja", "POOJA26", "staff"),
        ("Deepak", "DEEPAK26", "staff"),
    ]

    out: dict[str, dict] = {}
    for nm, code, ptype in need:
        saved = manifest.get("masters", {}).get(f"party_{code.lower()}")
        matches = [p for p in rows if p.get("id") == saved.get("id")] if saved else [p for p in rows if p.get("code") == code]
        if len(matches) > 1:
            raise AssertionError(f"Duplicate logical party: {code}")
        found = matches[0] if matches else None
        if saved and not found:
            raise AssertionError(f"Saved party {code} missing from API response; inspect pagination, do not recreate")
        if not found:
            body = {
                "party_type": ptype,
                "name": nm,
                "code": code,
                "opening_balance": 0,
                "opening_balance_type": "cr",
                "assigned_site_id": site_a,
            }
            found = req(owner, "POST", "/api/parties", (200, 201), json=body).json()["party"]
            rows.append(found)
        out[nm] = found
        manifest.setdefault("masters", {})[f"party_{code.lower()}"] = found
    return out


def login_all() -> dict[str, Any]:
    sessions = {}
    for actor, phone in PHONES.items():
        sessions[actor] = login(COMPANY_CODE, phone)
    return sessions


def once_event(manifest: dict[str, Any], key: str, actor: str, method: str, path: str, payload: dict[str, Any], source_key: str, session):
    if key in manifest.get("events", {}):
        return manifest["events"][key]
    out = req(session, method, path, (200, 201), json=payload).json()[source_key]
    upsert_event(manifest, key, out)
    add_checkpoint(manifest, {
        "checkpoint": key,
        "actor": actor,
        "endpoint": f"{method} {path}",
        "source_id": out.get("id"),
        "date": payload.get("payment_date") or payload.get("bill_date") or payload.get("challan_date") or payload.get("expense_date") or payload.get("deal_date") or payload.get("receipt_date") or payload.get("date") or _now_date(),
    })
    return out


def ensure_salary_staff(meera, db, company_id: str, site_a: str, site_b: str, parties: dict[str, dict]) -> dict[str, dict]:
    wanted = {
        "Pooja Engineer": {"phone": "9900000201", "base": 50000, "site": site_a, "party": parties["Pooja"]["id"]},
        "Deepak Driver": {"phone": "9900000202", "base": 30000, "site": site_b, "party": parties["Deepak"]["id"]},
    }
    out: dict[str, dict] = {}
    for name, cfg in wanted.items():
        row = db.salary_staff.find_one({"company_id": company_id, "record_type": "staff_master", "name": name}, {"_id": 0})
        if not row:
            payload = {
                "name": name,
                "phone": cfg["phone"],
                "designation": "Engineer" if "Pooja" in name else "Driver",
                "joining_date": "2026-01-01",
                "salary_type": "monthly",
                "base_salary": cfg["base"],
                "site_allocations": [{"site_id": cfg["site"], "allocation_pct": 100, "effective_from": "2026-01-01"}],
                "pf_enabled": True,
                "esi_enabled": False,
                "status": "active",
                "masters_party_id": cfg["party"],
            }
            row = req(meera, "POST", "/api/salary-v2/staff", (200, 201), json=payload).json()["staff"]
        out[name] = row
    return out


def summarize_phase_b_numbers(owner, dev, manifest: dict[str, Any], bank_id: str, item_ids: dict[str, str], party_ids: dict[str, str]) -> dict[str, Any]:
    out: dict[str, Any] = {}

    bank = req(dev, "GET", "/api/reports/bank-book", 200, params={"bank_account_id": bank_id, "to_date": "2026-03-31"}).json()
    row = next((b for b in bank.get("banks", []) if b.get("bank_id") == bank_id), None)
    out["bank_book"] = {
        "expected_closing": EXPECTED["bank_expected_closing"],
        "actual_closing": row.get("closing_balance") if row else None,
        "actual_total_debit": row.get("total_debit") if row else None,
        "actual_total_credit": row.get("total_credit") if row else None,
    }

    pooja_ledger = req(dev, "GET", f"/api/salary-v2/ledger/{manifest['phase_b_refs']['pooja_staff_id']}", 200).json()
    deepak_ledger = req(dev, "GET", f"/api/salary-v2/ledger/{manifest['phase_b_refs']['deepak_staff_id']}", 200).json()
    out["salary"] = {
        "pooja_outstanding": _n2(pooja_ledger["summary"].get("outstanding", 0)),
        "deepak_outstanding": _n2(deepak_ledger["summary"].get("outstanding", 0)),
    }

    lata_loan = req(dev, "GET", f"/api/loans-v2/{manifest['phase_b_refs']['lata_loan_id']}", 200).json()
    out["lata"] = {
        "principal_outstanding": _n2(lata_loan["stats"].get("principal_outstanding", 0)),
        "interest_due_unpaid": _n2(lata_loan["stats"].get("interest_due_unpaid", 0)),
    }

    stock = req(dev, "GET", "/api/inventory/stock", 200).json().get("stocks", [])
    by_item = {
        "cement": [s for s in stock if s.get("item_id") == item_ids["cement"]],
        "steel": [s for s in stock if s.get("item_id") == item_ids["steel"]],
        "sand": [s for s in stock if s.get("item_id") == item_ids["sand"]],
        "diesel": [s for s in stock if s.get("item_id") == item_ids["diesel"]],
    }
    out["stock"] = {
        "cement_qty": _n2(sum(float(x.get("quantity", 0)) for x in by_item["cement"])),
        "cement_value": _n2(sum(float(x.get("value", 0)) for x in by_item["cement"])),
        "steel_qty": _n2(sum(float(x.get("quantity", 0)) for x in by_item["steel"])),
        "steel_value": _n2(sum(float(x.get("value", 0)) for x in by_item["steel"])),
        "sand_qty": _n2(sum(float(x.get("quantity", 0)) for x in by_item["sand"])),
        "sand_value": _n2(sum(float(x.get("value", 0)) for x in by_item["sand"])),
        "diesel_qty": _n2(sum(float(x.get("quantity", 0)) for x in by_item["diesel"])),
    }

    dues = {}
    for nm, pid in party_ids.items():
        led = req(dev, "GET", f"/api/ledgers/{pid}", 200).json()
        dues[nm] = _n2(led["summary"].get("closing_balance", 0))
    out["supplier_dues"] = dues
    return out
