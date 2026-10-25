"""Explicit setup CLI for Clean Story Phase B (resumable, manifest-driven)."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone

from .config import EXPECTED, EXPECTED_JOURNAL_PATH
from .helpers_api import BASE_URL, req
from .helpers_io import add_checkpoint, load_manifest, save_manifest, upsert_event, write_json
from .helpers_phase_b import (
    _db,
    ensure_parties,
    ensure_permissions,
    ensure_salary_staff,
    find_by_remarks,
    login_all,
    once_event,
)


def _write_expected_journal() -> None:
    payload = {
        "prepared_before_writes_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "B01-B26",
        "expected": EXPECTED,
        "notes": {
            "bank_formula": "opening500000 + inflows302500 - outflows274400 = 528100",
            "salary": "Pooja net 49000/month; Deepak net 29400 with one-time Jan advance recovery 3000",
            "inventory": "Service free-text bill lines must not create physical stock",
        },
    }
    write_json(EXPECTED_JOURNAL_PATH, payload)


def run_setup() -> None:
    manifest = load_manifest()
    if not manifest.get("masters", {}).get("bank"):
        raise AssertionError("Phase A manifest missing required masters. Run Phase A setup first.")

    _write_expected_journal()

    sessions = login_all()
    owner = sessions["Owner"]
    meera = sessions["Meera"]
    nisha = sessions["Nisha"]
    kavita = sessions["Kavita"]

    owner_me = req(owner, "GET", "/api/auth/me", 200).json()
    company_id = owner_me["company"]["id"]
    bank_id = manifest["masters"]["bank"]["id"]
    site_a = manifest["masters"]["site_a"]["id"]
    site_b = manifest["masters"]["site_b"]["id"]
    project_id = manifest["masters"]["project"]["id"]
    item_diesel = manifest["masters"]["item_diesel"]["id"]
    item_cement = manifest["masters"]["item_cement50"]["id"]
    item_steel = manifest["masters"]["item_steeltmt"]["id"]
    item_sand = manifest["masters"]["item_sand"]["id"]
    party_ananya = manifest["masters"]["party_ananya26"]["id"]

    ensure_permissions(owner, manifest, site_a, site_b)
    parties = ensure_parties(owner, manifest, site_a)

    db = _db()
    case_errors: list[str] = []

    def guarded(label: str, fn):
        try:
            fn()
        except Exception as exc:  # noqa: BLE001
            case_errors.append(f"{label}: {exc}")

    def b01_b03_loan_chain():
        if "B01_loan_lata" not in manifest.get("events", {}):
            payload = {
                "lender_type": "PARTY",
                "lender_party_id": parties["Lata"]["id"],
                "loan_name": "CSB-LATA-LOAN",
                "start_date": "2026-01-01",
                "principal_amount": 100000,
                "interest_rate": 12,
                "interest_frequency": "MONTHLY",
                "repayment_type": "INTEREST_ONLY",
                "day_count_convention": "ACTUAL/365",
                "tenure_months": 3,
                "site_id": site_a,
                "bank_account_id": bank_id,
                "notes": "CSB-B01",
            }
            loan = req(meera, "POST", "/api/loans-v2", (200, 201), json=payload).json()["loan"]
            upsert_event(manifest, "B01_loan_lata", loan)
            add_checkpoint(manifest, {"checkpoint": "B01", "actor": "Meera", "endpoint": "POST /api/loans-v2", "source_id": loan.get("id"), "date": "2026-01-01"})

        loan_id = manifest["events"]["B01_loan_lata"]["id"]
        manifest.setdefault("phase_b_refs", {})["lata_loan_id"] = loan_id
        save_manifest(manifest)

        if "B01_disbursement_lata" not in manifest.get("events", {}):
            disb = req(meera, "POST", f"/api/loans-v2/{loan_id}/disbursements", (200, 201), json={
                "date": "2026-01-01", "amount": 100000, "bank_account_id": bank_id, "reference": "CSB-B01-DISB", "remarks": "CSB-B01"
            }).json()["disbursement"]
            upsert_event(manifest, "B01_disbursement_lata", disb)

        if "B02_lata_principal_payment" not in manifest.get("events", {}):
            p = req(meera, "POST", f"/api/loans-v2/{loan_id}/payments", (200, 201), json={
                "date": "2026-01-16", "amount_total": 25000,
                "allocation_interest": 0, "allocation_principal": 25000,
                "bank_account_id": bank_id, "remarks": "CSB-B02"
            }).json()["payment"]
            upsert_event(manifest, "B02_lata_principal_payment", p)

        if "B03_lata_interest_payment" not in manifest.get("events", {}):
            p = req(meera, "POST", f"/api/loans-v2/{loan_id}/payments", (200, 201), json={
                "date": "2026-01-31", "amount_total": 400,
                "allocation_interest": 400, "allocation_principal": 0,
                "bank_account_id": bank_id, "remarks": "CSB-B03"
            }).json()["payment"]
            upsert_event(manifest, "B03_lata_interest_payment", p)

    def b04_govt_receipt_ananya():
        once_event(manifest, "B04_ananya_receipt", "Meera", "POST", "/api/govt-receipts", {
            "receipt_date": "2026-01-20", "site_id": site_a, "ra_bill_no": "CSB-B04", "expected_amount": 200000,
            "gross_amount": 200000, "tds_deduction": 4000, "gst_deduction": 4000,
            "retention_deduction": 10000, "other_deduction": 2000, "net_amount": 180000,
            "payment_mode": "bank", "bank_account_id": bank_id, "remarks": "CSB-B04"
        }, "receipt", meera)

    def b05_to_b16_supplier_service_chain():
        # Harish diesel stock bill
        b05 = once_event(manifest, "B05_harish_diesel_bill", "Meera", "POST", "/api/bills", {
            "bill_date": "2026-01-13", "bill_type": "supplier_bill", "site_id": site_b, "project_id": project_id,
            "party_id": parties["Harish"]["id"], "party_type": "supplier", "source_challan_id": None,
            "line_items": [{"item_id": item_diesel, "track_inventory": True, "item_name": "Diesel", "unit": "litre", "quantity": 50, "rate": 100, "amount": 5000, "tax_percent": 0, "tax_amount": 0, "total_amount": 5000}],
            "subtotal": 5000, "discount_type": "flat", "discount_value": 0, "discount_amount": 0,
            "transport_charge": 0, "labour_charge": 0, "other_charge": 0, "gst_percent": 0, "gst_amount": 0,
            "tax_amount": 0, "total_amount": 5000, "grand_total": 5000, "remarks": "CSB-B05"
        }, "bill", meera)

        once_event(manifest, "B06_harish_payment", "Kavita", "POST", "/api/payments", {
            "payment_date": "2026-01-14", "payment_type": "supplier_payment", "site_id": site_b,
            "party_id": parties["Harish"]["id"], "party_type": "supplier", "bank_account_id": bank_id,
            "is_cash": False, "amount": 5000, "bill_references": [b05["id"]], "remarks": "CSB-B06"
        }, "payment", kavita)
        once_event(manifest, "B06_diesel_consumption", "Nisha", "POST", "/api/inventory/consumption", {
            "consumption_date": "2026-01-14", "site_id": site_b,
            "items": [{"item_id": item_diesel, "item_name": "Diesel", "unit": "litre", "quantity": 50, "rate": 100}],
            "remarks": "CSB-B06-CONSUME"
        }, "consumption", nisha)

        # Service bills (no item_id, no track_inventory)
        b07 = once_event(manifest, "B07_omar_service_bill", "Meera", "POST", "/api/bills", {
            "bill_date": "2026-01-14", "bill_type": "supplier_bill", "site_id": site_b, "project_id": project_id,
            "party_id": parties["Omar"]["id"], "party_type": "supplier", "source_challan_id": None,
            "line_items": [{"item_name": "Transport Service", "unit": "nos", "quantity": 1, "rate": 3000, "amount": 3000, "tax_percent": 0, "tax_amount": 0, "total_amount": 3000}],
            "subtotal": 3000, "discount_type": "flat", "discount_value": 0, "discount_amount": 0,
            "transport_charge": 0, "labour_charge": 0, "other_charge": 0, "gst_percent": 0, "gst_amount": 0,
            "tax_amount": 0, "total_amount": 3000, "grand_total": 3000, "remarks": "CSB-B07"
        }, "bill", meera)
        once_event(manifest, "B08_omar_payment", "Kavita", "POST", "/api/payments", {
            "payment_date": "2026-01-15", "payment_type": "supplier_payment", "site_id": site_b,
            "party_id": parties["Omar"]["id"], "party_type": "supplier", "bank_account_id": bank_id,
            "is_cash": False, "amount": 3000, "bill_references": [b07["id"]], "remarks": "CSB-B08"
        }, "payment", kavita)

        b09 = once_event(manifest, "B09_rakesh_service_bill", "Meera", "POST", "/api/bills", {
            "bill_date": "2026-01-16", "bill_type": "supplier_bill", "site_id": site_a, "project_id": project_id,
            "party_id": parties["Rakesh"]["id"], "party_type": "supplier", "source_challan_id": None,
            "line_items": [{"item_name": "Equipment Hire", "unit": "nos", "quantity": 1, "rate": 12000, "amount": 12000, "tax_percent": 0, "tax_amount": 0, "total_amount": 12000}],
            "subtotal": 12000, "discount_type": "flat", "discount_value": 0, "discount_amount": 0,
            "transport_charge": 0, "labour_charge": 0, "other_charge": 0, "gst_percent": 0, "gst_amount": 0,
            "tax_amount": 0, "total_amount": 12000, "grand_total": 12000, "remarks": "CSB-B09"
        }, "bill", meera)
        once_event(manifest, "B10_rakesh_payment_1", "Kavita", "POST", "/api/payments", {
            "payment_date": "2026-01-20", "payment_type": "supplier_payment", "site_id": site_a,
            "party_id": parties["Rakesh"]["id"], "party_type": "supplier", "bank_account_id": bank_id,
            "is_cash": False, "amount": 4000, "bill_references": [b09["id"]], "remarks": "CSB-B10-1"
        }, "payment", kavita)
        once_event(manifest, "B10_rakesh_payment_2", "Kavita", "POST", "/api/payments", {
            "payment_date": "2026-02-20", "payment_type": "supplier_payment", "site_id": site_a,
            "party_id": parties["Rakesh"]["id"], "party_type": "supplier", "bank_account_id": bank_id,
            "is_cash": False, "amount": 8000, "bill_references": [b09["id"]], "remarks": "CSB-B10-2"
        }, "payment", kavita)

        b11 = once_event(manifest, "B11_vikram_bill", "Meera", "POST", "/api/bills", {
            "bill_date": "2026-01-17", "bill_type": "subcontractor_bill", "site_id": site_b, "project_id": project_id,
            "party_id": parties["Vikram"]["id"], "party_type": "subcontractor", "source_challan_id": None,
            "line_items": [{"item_name": "Civil Subcontract", "unit": "nos", "quantity": 1, "rate": 30000, "amount": 30000, "tax_percent": 0, "tax_amount": 0, "total_amount": 30000}],
            "subtotal": 30000, "discount_type": "flat", "discount_value": 0, "discount_amount": 0,
            "transport_charge": 0, "labour_charge": 0, "other_charge": 0, "gst_percent": 0, "gst_amount": 0,
            "tax_amount": 0, "total_amount": 30000, "grand_total": 30000, "retention_amount": 3000, "remarks": "CSB-B11"
        }, "bill", meera)
        once_event(manifest, "B12_vikram_payment", "Kavita", "POST", "/api/payments", {
            "payment_date": "2026-01-25", "payment_type": "subcontractor_payment", "site_id": site_b,
            "party_id": parties["Vikram"]["id"], "party_type": "subcontractor", "bank_account_id": bank_id,
            "is_cash": False, "amount": 17000, "bill_references": [b11["id"]], "remarks": "CSB-B12"
        }, "payment", kavita)

        b13 = once_event(manifest, "B13_asha_bill", "Meera", "POST", "/api/bills", {
            "bill_date": "2026-01-18", "bill_type": "subcontractor_bill", "site_id": site_a, "project_id": project_id,
            "party_id": parties["Asha"]["id"], "party_type": "subcontractor", "source_challan_id": None,
            "line_items": [{"item_name": "Electrical Service", "unit": "nos", "quantity": 1, "rate": 9000, "amount": 9000, "tax_percent": 0, "tax_amount": 0, "total_amount": 9000}],
            "subtotal": 9000, "discount_type": "flat", "discount_value": 0, "discount_amount": 0,
            "transport_charge": 0, "labour_charge": 0, "other_charge": 0, "gst_percent": 0, "gst_amount": 0,
            "tax_amount": 0, "total_amount": 9000, "grand_total": 9000, "remarks": "CSB-B13"
        }, "bill", meera)
        if "B13_asha_bill_corrected" not in manifest.get("events", {}):
            edit = {
                "bill_date": "2026-01-19", "bill_type": "subcontractor_bill", "site_id": site_a,
                "party_id": parties["Asha"]["id"], "party_type": "subcontractor", "source_challan_id": None,
                "line_items": [{"item_name": "Electrical Service", "unit": "nos", "quantity": 1, "rate": 8000, "amount": 8000, "tax_percent": 0, "tax_amount": 0, "total_amount": 8000}],
                "subtotal": 8000, "discount_type": "flat", "discount_value": 0, "discount_amount": 0,
                "transport_charge": 0, "labour_charge": 0, "other_charge": 0, "gst_percent": 0, "gst_amount": 0,
                "tax_amount": 0, "total_amount": 8000, "grand_total": 8000, "due_date": "2026-01-31", "retention_amount": 0,
                "remarks": "CSB-B13-CORR",
            }
            req(meera, "PUT", f"/api/bills/{b13['id']}", 200, json=edit)
            upsert_event(manifest, "B13_asha_bill_corrected", {"bill_id": b13["id"], "grand_total": 8000})

        once_event(manifest, "B14_asha_payment", "Kavita", "POST", "/api/payments", {
            "payment_date": "2026-02-02", "payment_type": "subcontractor_payment", "site_id": site_a,
            "party_id": parties["Asha"]["id"], "party_type": "subcontractor", "bank_account_id": bank_id,
            "is_cash": False, "amount": 8000, "bill_references": [b13["id"]], "remarks": "CSB-B14"
        }, "payment", kavita)

        b15 = once_event(manifest, "B15_salim_labour_bill", "Meera", "POST", "/api/bills", {
            "bill_date": "2026-01-19", "bill_type": "labour_bill", "site_id": site_b, "project_id": project_id,
            "party_id": parties["Salim"]["id"], "party_type": "labour_contractor", "source_challan_id": None,
            "line_items": [{"item_name": "Labour Contract", "unit": "nos", "quantity": 1, "rate": 10000, "amount": 10000, "tax_percent": 0, "tax_amount": 0, "total_amount": 10000}],
            "subtotal": 10000, "discount_type": "flat", "discount_value": 0, "discount_amount": 0,
            "transport_charge": 0, "labour_charge": 0, "other_charge": 0, "gst_percent": 0, "gst_amount": 0,
            "tax_amount": 0, "total_amount": 10000, "grand_total": 10000, "remarks": "CSB-B15"
        }, "bill", meera)
        once_event(manifest, "B16_salim_payment", "Kavita", "POST", "/api/payments", {
            "payment_date": "2026-01-22", "payment_type": "labour_payment", "site_id": site_b,
            "party_id": parties["Salim"]["id"], "party_type": "labour_contractor", "bank_account_id": bank_id,
            "is_cash": False, "amount": 6000, "bill_references": [b15["id"]], "remarks": "CSB-B16"
        }, "payment", kavita)

    def b17_to_b21_salary_chain():
        staff = ensure_salary_staff(meera, db, company_id, site_a, site_b, parties)
        manifest.setdefault("phase_b_refs", {})["pooja_staff_id"] = staff["Pooja Engineer"]["id"]
        manifest.setdefault("phase_b_refs", {})["deepak_staff_id"] = staff["Deepak Driver"]["id"]
        save_manifest(manifest)

        # B17 general advance via payment module (no linked slip)
        once_event(manifest, "B17_deepak_advance", "Kavita", "POST", "/api/payments", {
            "payment_date": "2026-01-10", "payment_type": "staff_advance", "site_id": site_b,
            "party_id": parties["Deepak"]["id"], "party_type": "staff", "bank_account_id": bank_id,
            "is_cash": False, "amount": 3000, "bill_references": [], "remarks": "CSB-B17"
        }, "payment", kavita)

        if "B18_payroll_jan" not in manifest.get("events", {}):
            run = req(meera, "POST", "/api/salary-v2/payroll/run", (200, 201), json={
                "month": "2026-01",
                "staff_ids": [staff["Pooja Engineer"]["id"], staff["Deepak Driver"]["id"]],
                "override_components": {staff["Deepak Driver"]["id"]: {"advance_recovery": 3000}},
            }).json()
            upsert_event(manifest, "B18_payroll_jan", run)

        if "B21_payroll_feb" not in manifest.get("events", {}):
            run = req(meera, "POST", "/api/salary-v2/payroll/run", (200, 201), json={
                "month": "2026-02", "staff_ids": [staff["Pooja Engineer"]["id"], staff["Deepak Driver"]["id"]]
            }).json()
            upsert_event(manifest, "B21_payroll_feb", run)
        if "B21_payroll_mar" not in manifest.get("events", {}):
            run = req(meera, "POST", "/api/salary-v2/payroll/run", (200, 201), json={
                "month": "2026-03", "staff_ids": [staff["Pooja Engineer"]["id"], staff["Deepak Driver"]["id"]]
            }).json()
            upsert_event(manifest, "B21_payroll_mar", run)

        jan_slips = req(meera, "GET", "/api/salary-v2/slips?month=2026-01&limit=200", 200).json().get("slips", [])
        pooja_jan = next(s for s in jan_slips if s.get("staff_id") == staff["Pooja Engineer"]["id"])
        deepak_jan = next(s for s in jan_slips if s.get("staff_id") == staff["Deepak Driver"]["id"])

        once_event(manifest, "B19_pooja_payment_1", "Kavita", "POST", "/api/salary-v2/payments", {
            "slip_id": pooja_jan["id"], "amount": 20000, "payment_date": "2026-01-31", "payment_mode": "bank", "bank_account_id": bank_id, "remarks": "CSB-B19-1"
        }, "payment", kavita)
        once_event(manifest, "B19_pooja_payment_2", "Kavita", "POST", "/api/salary-v2/payments", {
            "slip_id": pooja_jan["id"], "amount": 29000, "payment_date": "2026-02-10", "payment_mode": "bank", "bank_account_id": bank_id, "remarks": "CSB-B19-2"
        }, "payment", kavita)
        once_event(manifest, "B20_deepak_salary_payment", "Kavita", "POST", "/api/salary-v2/payments", {
            "slip_id": deepak_jan["id"], "amount": 20000, "payment_date": "2026-01-31", "payment_mode": "bank", "bank_account_id": bank_id, "remarks": "CSB-B20"
        }, "payment", kavita)

    def b22_to_b23_fd_bg():
        if "B22_neel_fd" not in manifest.get("events", {}):
            fd = req(meera, "POST", "/api/fd-bg/fd", (200, 201), json={
                "site_id": site_a, "bank_account_id": bank_id, "fd_number": "CSB-FD-NEEL-2026", "principal_amount": 50000,
                "start_date": "2026-01-20", "maturity_date": "2026-12-31", "interest_rate": 6.0, "maturity_amount": 53000, "notes": "CSB-B22"
            }).json()["fd"]
            upsert_event(manifest, "B22_neel_fd", fd)
        fd_id = manifest["events"]["B22_neel_fd"]["id"]

        if "B23_neel_bg" not in manifest.get("events", {}):
            bg = req(meera, "POST", "/api/fd-bg/bg", (200, 201), json={
                "site_id": site_a, "bg_number": "CSB-BG-NEEL-2026", "bank_account_id": bank_id,
                "beneficiary_name": "Journey Govt", "bg_amount": 20000,
                "issue_date": "2026-01-20", "expiry_date": "2026-12-31", "linked_fd_id": fd_id, "notes": "CSB-B23"
            }).json()["bg"]
            upsert_event(manifest, "B23_neel_bg", bg)
        bg_id = manifest["events"]["B23_neel_bg"]["id"]

        if "B23_neel_bg_fee" not in manifest.get("events", {}):
            ch = req(meera, "POST", f"/api/fd-bg/bg/{bg_id}/charges", (200, 201), json={
                "charge_date": "2026-01-20", "charge_type": "PROCESSING", "amount": 1000, "gst_amount": 0,
                "payment_reference": "CSB-B23-FEE", "remarks": "CSB-B23"
            }).json()["charge"]
            upsert_event(manifest, "B23_neel_bg_fee", ch)

    def b24_to_b26_p2_other_income():
        if "B24_priya_deal" not in manifest.get("events", {}):
            d = req(meera, "POST", "/api/p2/deals", (200, 201), json={
                "deal_date": "2026-02-01", "counterparty_party_id": parties["Priya"]["id"],
                "bill_amount": 20000, "commission_type": "PERCENT", "commission_rate_or_amount": 75,
                "notes": "CSB-B24"
            }).json()["deal"]
            upsert_event(manifest, "B24_priya_deal", d)

        deal_id = manifest["events"]["B24_priya_deal"]["id"]
        if "B24_priya_receipt" not in manifest.get("events", {}):
            # Native P2 is net-settled: 20000 gross minus 15000 withheld commission.
            r = meera.post(
                f"{BASE_URL}/api/p2/receipts",
                json={
                    "p2_deal_id": deal_id, "receipt_date": "2026-02-01", "amount_received": 5000,
                    "mode": "bank", "bank_account_id": bank_id, "reference_no": "CSB-B24-R", "remarks": "CSB-B24"
                },
                timeout=120,
            )
            if r.status_code not in (200, 201):
                upsert_event(manifest, "B24_priya_receipt_blocked", {"status": r.status_code, "body": r.text[:500]})
            else:
                upsert_event(manifest, "B24_priya_receipt", r.json()["receipt"])

        # Keep the old planning-error payment auditable; do not pay withheld
        # commission a second time. The corrective endpoint is idempotent.
        if manifest.get("events", {}).get("B25_priya_settlement_payment") and not manifest.get("events", {}).get("B25_priya_settlement_reversal"):
            original = manifest["events"]["B25_priya_settlement_payment"]
            corrected = req(kavita, "POST", f"/api/payments/{original['id']}/reverse", 200, json={
                "reversal_date": "2026-02-03", "reason": "Correct story planning error: P2 commission is withheld from gross, not paid twice"
            }).json()["reversal"]
            upsert_event(manifest, "B25_priya_settlement_reversal", corrected)

        once_event(manifest, "B26_bhavesh_other_income", "Meera", "POST", "/api/other-income/entries", {
            "site_id": site_a, "income_source": "Scrap Sale", "received_from": "Bhavesh", "income_date": "2026-02-10",
            "payment_mode": "bank", "cash_amount": 0, "bank_amount": 2500, "bank_account_id": bank_id,
            "reference_no": "CSB-B26", "remarks": "CSB-B26"
        }, "entry", meera)

    guarded("B01-B03 loan chain", b01_b03_loan_chain)
    guarded("B04 govt receipt", b04_govt_receipt_ananya)
    guarded("B05-B16 supplier/service chain", b05_to_b16_supplier_service_chain)
    guarded("B17-B21 salary chain", b17_to_b21_salary_chain)
    guarded("B22-B23 fd/bg", b22_to_b23_fd_bg)
    guarded("B24-B26 p2/income", b24_to_b26_p2_other_income)

    manifest.setdefault("phase_b_meta", {})["last_run_case_errors"] = case_errors
    manifest.setdefault("phase_b_meta", {})["phase_b_items"] = {
        "cement": item_cement,
        "steel": item_steel,
        "sand": item_sand,
        "diesel": item_diesel,
        "ananya_party": party_ananya,
    }
    manifest.setdefault("phase_b_meta", {})["phase_b_parties"] = {k: v["id"] for k, v in parties.items()}
    save_manifest(manifest)

    if case_errors:
        raise AssertionError("Phase B setup completed with blockers:\n" + "\n".join(case_errors))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Clean Story Phase B explicit setup")
    parser.add_argument("--run", action="store_true", help="Execute setup writes")
    args = parser.parse_args()
    if not args.run:
        print("Dry mode. Run with: PYTHONPATH=/app python -m backend.tests.clean_story_phase_b.setup_phase_b --run")
    else:
        run_setup()
        print("Phase B setup complete")
