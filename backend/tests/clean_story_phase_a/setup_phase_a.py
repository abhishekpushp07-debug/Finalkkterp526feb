"""Explicit setup CLI for Clean Story Phase A (idempotent/resumable)."""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone

import pymongo
from dotenv import dotenv_values

from .config import COMPANY, EXPECTED, EXPECTED_JOURNAL_PATH, STAFF
from .helpers_api import BASE_URL, auth_post, expect_list_envelope, login, req
from .helpers_io import add_checkpoint, ensure_credentials_entries, load_manifest, save_manifest, upsert_manifest_entity


def _db():
    env = dotenv_values("/app/backend/.env")
    return pymongo.MongoClient(env["MONGO_URL"])[env["DB_NAME"]]


def _write_expected_journal() -> None:
    payload = {
        "prepared_before_writes_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "A01-A15",
        "expected": EXPECTED,
    }
    EXPECTED_JOURNAL_PATH.parent.mkdir(parents=True, exist_ok=True)
    EXPECTED_JOURNAL_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _find_exact(rows: list[dict], **pairs):
    for r in rows:
        if all(r.get(k) == v for k, v in pairs.items()):
            return r
    return None


def _company_setup(manifest: dict, db) -> str:
    pre = db.companies.find_one({"code": COMPANY["code"]}, {"_id": 0})
    upsert_manifest_entity(manifest, "company", "preexisting_lookup", {"found": bool(pre), "company": pre or {}})
    if pre:
        code = pre["code"]
    else:
        signup = auth_post("/api/auth/signup/company", {
            "company_name": COMPANY["name"],
            "phone": COMPANY["owner_phone"],
            "owner_name": COMPANY["owner_name"],
            "owner_digits_4": COMPANY["owner_digits_4"],
        })
        if signup["status"] in (200, 201):
            code = signup["json"]["company_code"]
        else:
            user_doc = db.users.find_one({"phone": COMPANY["owner_phone"]}, {"_id": 0})
            if not user_doc:
                raise AssertionError(f"company signup failed: {signup['status']} {signup['json']}")
            cdoc = db.companies.find_one({"id": user_doc["company_id"]}, {"_id": 0})
            if not cdoc:
                raise AssertionError("owner phone exists but company not found")
            code = cdoc["code"]
    upsert_manifest_entity(manifest, "company", "identity", {
        "requested_code": COMPANY["code"],
        "actual_code": code,
        "owner_phone": COMPANY["owner_phone"],
        "code_match": code == COMPANY["code"],
    })
    if code != COMPANY["code"]:
        add_checkpoint(manifest, {
            "checkpoint": "company_code_mismatch",
            "actor": "system",
            "endpoint": "POST /api/auth/signup/company",
            "source_id": pre.get("id") if pre else None,
            "date": datetime.now(timezone.utc).date().isoformat(),
            "expected": COMPANY["code"],
            "actual": code,
        })
    return code


def _upsert_designations(owner, site_a: str, site_b: str) -> dict[str, str]:
    roles = {
        "CSA_Accountant": ["bill_create", "bill_view", "bill_edit", "challan_view", "challan_convert", "payment_create", "payment_view", "payment_edit", "master_party", "master_item", "master_bank", "report_view", "ledger_view"],
        "CSA_Checker": ["checking_view", "checking_verify", "challan_view", "bill_view", "payment_view", "report_view", "ledger_view"],
        "CSA_Supervisor_A": ["challan_create", "challan_view", "challan_edit", "bill_view"],
        "CSA_Supervisor_B": ["challan_create", "challan_view", "challan_edit", "bill_view"],
        "CSA_Storekeeper": ["challan_create", "challan_view", "challan_edit", "report_view"],
        "CSA_Cashier": ["payment_create", "payment_view", "payment_edit", "ledger_view", "report_view"],
        "CSA_Auditor": ["report_view", "ledger_view", "challan_view", "bill_view", "payment_view"],
    }
    existing = req(owner, "GET", "/api/designations", 200).json().get("designations", [])
    by_name = {d["name"]: d for d in existing}
    out: dict[str, str] = {}
    for name, perms in roles.items():
        body = {"name": name, "description": "Clean Story Phase A role", "is_admin": False, "permissions": perms}
        if name in by_name:
            req(owner, "PUT", f"/api/designations/{by_name[name]['id']}", 200, json=body)
            out[name] = by_name[name]["id"]
        else:
            made = req(owner, "POST", "/api/designations", (200, 201), json=body).json()["designation"]
            out[name] = made["id"]
    return out


def _get_or_create_owner_masters(owner, manifest: dict):
    # Ensure party type defaults exist for this company before party creation.
    req(owner, "GET", "/api/party-types", 200)
    units_resp = req(owner, "GET", "/api/masters/units", (200, 403))
    if units_resp.status_code == 403:
        raise AssertionError("/api/masters/units is blocked on this service; cannot create required units")
    units = units_resp.json().get("units", [])
    by_symbol = {u.get("symbol"): u for u in units}
    for nm, sym, ut in [("Number", "nos", "count"), ("Bag", "bag", "pack"), ("Kilogram", "kg", "weight"), ("Cubic Feet", "cft", "volume"), ("Litre", "litre", "volume")]:
        if sym not in by_symbol:
            made = req(owner, "POST", "/api/masters/units", (200, 201), json={"name": nm, "symbol": sym, "unit_type": ut, "conversion_factor": 1.0}).json().get("unit", {})
            by_symbol[sym] = made
    projects = req(owner, "GET", "/api/projects?page=1&limit=500", 200).json().get("projects", [])
    prj = _find_exact(projects, name="Public Works 2026", code="PW2026")
    if not prj:
        prj = req(owner, "POST", "/api/projects", (200, 201), json={"name": "Public Works 2026", "code": "PW2026", "client_name": "Ananya (fictional)", "start_date": "2026-01-01"}).json()["project"]
    upsert_manifest_entity(manifest, "masters", "project", prj)

    sites = req(owner, "GET", "/api/sites?page=1&limit=500", 200).json().get("sites", [])
    s_a = _find_exact(sites, name="Riverside School A", code="RSA2026")
    s_b = _find_exact(sites, name="Canal Road B", code="CRB2026")
    if not s_a:
        s_a = req(owner, "POST", "/api/sites", (200, 201), json={"project_id": prj["id"], "name": "Riverside School A", "code": "RSA2026", "address": "A Site"}).json()["site"]
    if not s_b:
        s_b = req(owner, "POST", "/api/sites", (200, 201), json={"project_id": prj["id"], "name": "Canal Road B", "code": "CRB2026", "address": "B Site"}).json()["site"]
    upsert_manifest_entity(manifest, "masters", "site_a", s_a)
    upsert_manifest_entity(manifest, "masters", "site_b", s_b)

    party_rows = expect_list_envelope(req(owner, "GET", "/api/parties?limit=500", 200).json(), ("data",))
    parties = [
        ("government", "Ananya (fictional)", "ANANYA26"),
        ("supplier", "Suresh Cement", "SURESH26"),
        ("supplier", "Farida Steel", "FARIDA26"),
        ("supplier", "Karan Sand", "KARAN26"),
    ]
    for ptype, name, code in parties:
        p = _find_exact(party_rows, name=name, party_type=ptype)
        if not p:
            body = {"party_type": ptype, "name": name, "code": code, "opening_balance": 0, "opening_balance_type": "cr", "assigned_site_id": s_a["id"]}
            p = req(owner, "POST", "/api/parties", (200, 201), json=body).json()["party"]
            party_rows.append(p)
        upsert_manifest_entity(manifest, "masters", f"party_{code.lower()}", p)

    item_rows = expect_list_envelope(req(owner, "GET", "/api/items?limit=500", 200).json(), ("data",))
    observed_units = [i.get("unit") for i in item_rows if i.get("unit")]
    for name, code, unit in [("Cement", "CEMENT50", "bag"), ("Steel TMT", "STEELTMT", "kg"), ("Sand", "SAND", "cft"), ("Diesel", "DIESEL", "litre")]:
        it = _find_exact(item_rows, name=name, code=code)
        if not it:
            candidates = [unit] + observed_units + ["nos", "kg", "cft", "ltr"]
            created = None
            for u in candidates:
                r = owner.post(f"{BASE_URL}/api/items", json={"name": name, "code": code, "unit": u}, timeout=120)
                if r.status_code in (200, 201):
                    created = r.json()["item"]
                    break
            if not created:
                raise AssertionError(f"failed to create item {code} with allowed unit")
            it = created
            item_rows.append(it)
        upsert_manifest_entity(manifest, "masters", f"item_{code.lower()}", it)

    banks = req(owner, "GET", "/api/bank-accounts?page=1&limit=500", 200).json().get("accounts", [])
    bank = _find_exact(banks, bank_name="Journey Bank", account_name="Journey Operating Account")
    if not bank:
        bank = req(owner, "POST", "/api/bank-accounts", (200, 201), json={"bank_name": "Journey Bank", "account_name": "Journey Operating Account", "account_no": "111122223333", "ifsc_code": "SBIN0001234", "opening_balance": EXPECTED["bank_opening"], "opening_balance_date": "2026-01-01"}).json()["account"]
    upsert_manifest_entity(manifest, "masters", "bank", bank)


def _phase_a_events(sessions: dict, manifest: dict):
    m = manifest["masters"]
    site_a, site_b = m["site_a"]["id"], m["site_b"]["id"]
    suresh = m["party_suresh26"]["id"]
    farida = m["party_farida26"]["id"]
    karan = m["party_karan26"]["id"]
    cement = m["item_cement50"]["id"]
    steel = m["item_steeltmt"]["id"]
    sand = m["item_sand"]["id"]
    bank = m["bank"]["id"]

    def once(key: str, actor: str, method: str, path: str, payload: dict, source_key: str):
        if key in manifest.get("events", {}):
            return manifest["events"][key]
        out = req(sessions[actor], method, path, (200, 201), json=payload).json()[source_key]
        upsert_manifest_entity(manifest, "events", key, out)
        add_checkpoint(manifest, {"checkpoint": key, "actor": actor, "endpoint": f"{method} {path}", "source_id": out.get("id"), "date": payload.get("payment_date") or payload.get("challan_date") or payload.get("bill_date") or payload.get("transfer_date")})
        return out

    once("A01_payment_advance", "Kavita", "POST", "/api/payments", {"payment_date": "2026-01-02", "payment_type": "supplier", "site_id": site_a, "party_id": suresh, "party_type": "supplier", "bank_account_id": bank, "is_cash": False, "amount": 10000, "bill_references": [], "remarks": "CSA-A01"}, "payment")
    ch_a02 = once("A02_cement_challan", "Ravi", "POST", "/api/challans", {"challan_date": "2026-01-03", "site_id": site_a, "party_id": suresh, "party_type": "supplier", "line_items": [{"item_id": cement, "item_name": "Cement", "unit": "bag", "quantity": 100, "rate": 400, "amount": 40000}], "discount_type": "flat", "discount_value": 0, "discount_amount": 0, "transport_charge": 1000, "labour_charge": 0, "other_charge": 0, "gst_percent": 18.45, "gst_amount": 7380, "grand_total": 48380, "remarks": "CSA-A02"}, "challan")

    if "A03_checked" not in manifest.get("events", {}):
        req(sessions["Iqbal"], "POST", f"/api/checking/challans/{ch_a02['id']}/open", 200, json={"page_session_id": "CSA-A03"})
        time.sleep(30)
        chk = req(sessions["Iqbal"], "POST", f"/api/checking/challans/{ch_a02['id']}/verify", (200, 429), json={"checked_status": "checked", "comment": "CSA-A03", "checkbox_confirmed": True, "request_id": "CSA-A03"})
        upsert_manifest_entity(manifest, "events", "A03_checked", {"challan_id": ch_a02["id"], "status": chk.status_code, "body": chk.json()})

    if "A04_cement_bill" not in manifest.get("events", {}):
        c = req(sessions["Meera"], "POST", f"/api/challans/{ch_a02['id']}/convert-to-bill", (200, 400), json={"bill_date": "2026-01-04"})
        upsert_manifest_entity(manifest, "events", "A04_cement_bill", c.json())
    bill_a04 = manifest["events"].get("A04_cement_bill", {}).get("bill")

    tr = once("A05_transfer", "Mohan", "POST", "/api/site-transfers", {"transfer_date": "2026-01-05", "source_site_id": site_a, "destination_site_id": site_b, "line_items": [{"item_id": cement, "item_name": "Cement", "unit": "bag", "quantity": 20, "base_rate": 400, "rate": 400, "final_rate": 400, "amount": 8000}] ,"remarks": "CSA-A05"}, "transfer")
    if "A05_transfer_received" not in manifest.get("events", {}):
        req(sessions["Nisha"], "POST", f"/api/site-transfers/{tr['id']}/approve", (200, 400))
        req(sessions["Nisha"], "POST", f"/api/site-transfers/{tr['id']}/dispatch", (200, 400))
        recv = req(sessions["Nisha"], "POST", f"/api/site-transfers/{tr['id']}/receive", (200, 400))
        upsert_manifest_entity(manifest, "events", "A05_transfer_received", recv.json())

    once("A06_consume_A", "Mohan", "POST", "/api/inventory/consumption", {"consumption_date": "2026-01-06", "site_id": site_a, "items": [{"item_id": cement, "item_name": "Cement", "unit": "bag", "quantity": 30, "rate": 400}], "remarks": "CSA-A06"}, "consumption")
    once("A07_consume_B", "Nisha", "POST", "/api/inventory/consumption", {"consumption_date": "2026-01-06", "site_id": site_b, "items": [{"item_id": cement, "item_name": "Cement", "unit": "bag", "quantity": 5, "rate": 400}], "remarks": "CSA-A07"}, "consumption")

    once("A08_payment_20000", "Kavita", "POST", "/api/payments", {"payment_date": "2026-01-07", "payment_type": "supplier", "site_id": site_a, "party_id": suresh, "party_type": "supplier", "bank_account_id": bank, "is_cash": False, "amount": 20000, "bill_references": [bill_a04["id"]] if bill_a04 else [], "remarks": "CSA-A08"}, "payment")
    ch_a09 = once("A09_steel_challan", "Ravi", "POST", "/api/challans", {"challan_date": "2026-01-08", "site_id": site_a, "party_id": farida, "party_type": "supplier", "line_items": [{"item_id": steel, "item_name": "Steel TMT", "unit": "kg", "quantity": 1000, "rate": 70, "amount": 70000}], "discount_type": "flat", "discount_value": 0, "discount_amount": 0, "transport_charge": 0, "labour_charge": 0, "other_charge": 0, "gst_percent": 0, "gst_amount": 0, "grand_total": 70000, "remarks": "CSA-A09"}, "challan")

    if "A10_steel_checked" not in manifest.get("events", {}):
        req(sessions["Iqbal"], "POST", f"/api/checking/challans/{ch_a09['id']}/open", 200, json={"page_session_id": "CSA-A10"})
        time.sleep(30)
        chk2 = req(sessions["Iqbal"], "POST", f"/api/checking/challans/{ch_a09['id']}/verify", (200, 429), json={"checked_status": "checked", "comment": "CSA-A10", "checkbox_confirmed": True, "request_id": "CSA-A10"})
        upsert_manifest_entity(manifest, "events", "A10_steel_checked", {"challan_id": ch_a09["id"], "status": chk2.status_code, "body": chk2.json()})
    if "A10_steel_bill" not in manifest.get("events", {}):
        b = req(sessions["Meera"], "POST", f"/api/challans/{ch_a09['id']}/convert-to-bill", (200, 400), json={"bill_date": "2026-01-08"})
        upsert_manifest_entity(manifest, "events", "A10_steel_bill", b.json())

    b11 = once("A11_steel_direct", "Meera", "POST", "/api/bills", {"bill_date": "2026-01-09", "bill_type": "supplier_bill", "site_id": site_a, "party_id": farida, "party_type": "supplier", "source_challan_id": None, "line_items": [{"item_id": steel, "item_name": "Steel TMT", "unit": "kg", "quantity": 500, "rate": 80, "amount": 40000, "tax_percent": 0, "tax_amount": 0, "total_amount": 40000}], "subtotal": 40000, "discount_type": "flat", "discount_value": 0, "discount_amount": 0, "transport_charge": 0, "labour_charge": 0, "other_charge": 0, "gst_percent": 0, "gst_amount": 0, "tax_amount": 0, "total_amount": 40000, "grand_total": 40000, "due_date": "2026-01-31", "retention_amount": 0, "remarks": "CSA-A11"}, "bill")
    if "A12_steel_edit" not in manifest.get("events", {}):
        edit = {k: v for k, v in b11.items() if k not in {"id", "bill_no", "company_id", "created_by", "created_at", "updated_at", "project_id", "checked_status", "attachments"}}
        edit["bill_date"] = "2026-01-10"
        edit["line_items"][0]["quantity"] = 450
        edit["line_items"][0]["amount"] = 36000
        edit["line_items"][0]["total_amount"] = 36000
        edit["subtotal"] = 36000
        edit["total_amount"] = 36000
        edit["grand_total"] = 36000
        edit["remarks"] = "CSA-A12"
        req(sessions["Meera"], "PUT", f"/api/bills/{b11['id']}", 200, json=edit)
        upsert_manifest_entity(manifest, "events", "A12_steel_edit", {"bill_id": b11["id"]})

    steel_conv = manifest["events"].get("A10_steel_bill", {}).get("bill", {})
    once("A13_payment_30000", "Kavita", "POST", "/api/payments", {"payment_date": "2026-01-12", "payment_type": "supplier", "site_id": site_a, "party_id": farida, "party_type": "supplier", "bank_account_id": bank, "is_cash": False, "amount": 30000, "bill_references": [x for x in [steel_conv.get("id"), b11.get("id")] if x], "remarks": "CSA-A13"}, "payment")

    once("A14_sand_unconverted", "Ravi", "POST", "/api/challans", {"challan_date": "2026-01-11", "site_id": site_a, "party_id": karan, "party_type": "supplier", "line_items": [{"item_id": sand, "item_name": "Sand", "unit": "cft", "quantity": 200, "rate": 100, "amount": 20000}], "discount_type": "flat", "discount_value": 0, "discount_amount": 0, "transport_charge": 0, "labour_charge": 0, "other_charge": 0, "gst_percent": 0, "gst_amount": 0, "grand_total": 20000, "remarks": "CSA-A14"}, "challan")
    if "A15_dev_views" not in manifest.get("events", {}):
        view_paths = [
            "/api/inventory/stock",
            "/api/inventory/stock-ledger-multi?item_ids=all",
            f"/api/ledgers/{suresh}",
            f"/api/ledgers/{farida}",
            "/api/simple-reports/suppliers/due-summary",
            "/api/reports/bank-book",
        ]
        statuses = {p: req(sessions["Dev"], "GET", p, (200, 404)).status_code for p in view_paths}
        upsert_manifest_entity(manifest, "events", "A15_dev_views", statuses)


def run_setup() -> None:
    manifest = load_manifest()
    _write_expected_journal()
    db = _db()
    code = _company_setup(manifest, db)

    owner = login(code, COMPANY["owner_phone"])
    owner_me = req(owner, "GET", "/api/auth/me", 200).json()
    upsert_manifest_entity(manifest, "actors", "owner", owner_me["user"])
    upsert_manifest_entity(manifest, "company", "runtime", owner_me["company"])

    # Signups (idempotent by pending/approved existence)
    users = req(owner, "GET", "/api/users", 200).json().get("users", [])
    by_phone = {u.get("phone"): u for u in users}
    for st in STAFF:
        if st["phone"] not in by_phone:
            out = auth_post("/api/auth/signup/employee", {"company_code": code, "phone": st["phone"], "name": st["name"]})
            if out["status"] not in (200, 201, 400):
                raise AssertionError(f"employee signup failed {st['phone']}: {out}")

    users = req(owner, "GET", "/api/users", 200).json().get("users", [])
    by_phone = {u.get("phone"): u for u in users}

    _get_or_create_owner_masters(owner, manifest)
    site_a = manifest["masters"]["site_a"]["id"]
    site_b = manifest["masters"]["site_b"]["id"]
    role_ids = _upsert_designations(owner, site_a, site_b)

    role_map = {
        "9000000202": ("CSA_Accountant", []),
        "9000000203": ("CSA_Checker", [site_a, site_b]),
        "9000000204": ("CSA_Supervisor_A", [site_a]),
        "9000000205": ("CSA_Supervisor_B", [site_b]),
        "9000000206": ("CSA_Storekeeper", [site_a, site_b]),
        "9000000207": ("CSA_Cashier", []),
        "9000000208": ("CSA_Auditor", []),
    }
    for phone, (role_name, site_ids) in role_map.items():
        u = by_phone.get(phone)
        if not u:
            raise AssertionError(f"missing user for {phone}")
        if u.get("status") != "approved" or u.get("designation_id") != role_ids[role_name] or u.get("assigned_site_ids", []) != site_ids:
            req(owner, "POST", "/api/users/approve", 200, json={"user_id": u["id"], "designation_id": role_ids[role_name], "assigned_site_ids": site_ids})

    ensure_credentials_entries(code, [{"name": COMPANY["owner_name"], "phone": COMPANY["owner_phone"], "role": "owner"}] + STAFF)

    sessions = {"Owner": owner}
    for st in STAFF:
        first = st["name"].split()[0]
        sessions[first] = login(code, st["phone"])
        me = req(sessions[first], "GET", "/api/auth/me", 200).json()
        upsert_manifest_entity(manifest, "actors", first, me["user"])

    _phase_a_events(sessions, manifest)
    save_manifest(manifest)
    print("Setup complete. Manifest:", str(manifest.get("meta", {})))


if __name__ == "__main__":
    run_setup()
