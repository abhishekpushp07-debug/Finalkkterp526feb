"""Strict verify-only checks for Clean Story Phase B (no setup writes)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from .config import CHRONOLOGY_PATH, COMPANY_CODE, COVERAGE_PATH, EVIDENCE_PATH, EXPECTED, PHONES
from .helpers_api import login, req
from .helpers_io import load_manifest, write_json
from .helpers_phase_b import summarize_phase_b_numbers


def _status(expected: Any, actual: Any) -> str:
    return "PASS" if expected == actual else "FAIL"


def test_clean_story_phase_b_verify_only():
    manifest = load_manifest()
    if not manifest.get("events", {}).get("B01_loan_lata"):
        pytest.skip("Phase B setup not present. Run setup CLI with --run first.")

    sessions = {name: login(COMPANY_CODE, phone) for name, phone in PHONES.items()}
    dev = sessions["Dev"]
    owner = sessions["Owner"]

    m = manifest["masters"]
    bank_id = m["bank"]["id"]
    site_a = m["site_a"]["id"]
    site_b = m["site_b"]["id"]
    item_ids = {
        "cement": m["item_cement50"]["id"],
        "steel": m["item_steeltmt"]["id"],
        "sand": m["item_sand"]["id"],
        "diesel": m["item_diesel"]["id"],
    }

    party_ids = {
        "Harish": manifest["masters"].get("party_harish26", {}).get("id") or manifest["phase_b_meta"]["phase_b_parties"]["Harish"],
        "Omar": manifest["masters"].get("party_omar26", {}).get("id") or manifest["phase_b_meta"]["phase_b_parties"]["Omar"],
        "Rakesh": manifest["masters"].get("party_rakesh26", {}).get("id") or manifest["phase_b_meta"]["phase_b_parties"]["Rakesh"],
        "Vikram": manifest["masters"].get("party_vikram26", {}).get("id") or manifest["phase_b_meta"]["phase_b_parties"]["Vikram"],
        "Asha": manifest["masters"].get("party_asha26", {}).get("id") or manifest["phase_b_meta"]["phase_b_parties"]["Asha"],
        "Salim": manifest["masters"].get("party_salim26", {}).get("id") or manifest["phase_b_meta"]["phase_b_parties"]["Salim"],
    }

    rows: list[dict[str, Any]] = []
    failures: list[str] = []
    chronology: list[str] = ["# Clean Story Phase B chronology"]

    required_b = [
        "B01_loan_lata", "B01_disbursement_lata", "B02_lata_principal_payment", "B03_lata_interest_payment",
        "B04_ananya_receipt", "B05_harish_diesel_bill", "B06_harish_payment", "B06_diesel_consumption",
        "B07_omar_service_bill", "B08_omar_payment", "B09_rakesh_service_bill", "B10_rakesh_payment_1",
        "B10_rakesh_payment_2", "B11_vikram_bill", "B12_vikram_payment", "B13_asha_bill", "B13_asha_bill_corrected",
        "B14_asha_payment", "B15_salim_labour_bill", "B16_salim_payment", "B17_deepak_advance", "B18_payroll_jan",
        "B19_pooja_payment_1", "B19_pooja_payment_2", "B20_deepak_salary_payment", "B21_payroll_feb", "B21_payroll_mar",
        "B22_neel_fd", "B23_neel_bg", "B23_neel_bg_fee", "B24_priya_deal", "B24_priya_receipt", "B25_priya_settlement_payment", "B25_priya_settlement_reversal", "B26_bhavesh_other_income",
    ]
    for k in required_b:
        ok = k in manifest.get("events", {})
        rows.append({"check": f"event_present:{k}", "expected": True, "actual": ok, "status": _status(True, ok)})
        if not ok:
            failures.append(f"Missing manifest event: {k}")

    if "B24_priya_receipt" not in manifest.get("events", {}) and "B24_priya_receipt_blocked" in manifest.get("events", {}):
        rows.append({
            "check": "B24_receipt_20000_blocked_native_rule",
            "expected": "receipt_created",
            "actual": manifest["events"]["B24_priya_receipt_blocked"],
            "status": "FAIL",
        })
        failures.append("B24 20k P2 receipt blocked by net-receivable rule (native behavior).")
    if manifest.get("events", {}).get("B24_priya_receipt"):
        deal_id = manifest["events"]["B24_priya_deal"]["id"]
        current_p2 = req(dev, "GET", f"/api/p2/deals/{deal_id}", 200).json()
        deal = current_p2["deal"]
        for field, expected in [("bill_amount", 20000.0), ("commission_amount", 15000.0), ("net_receivable_amount", 5000.0), ("received_total", 5000.0), ("pending_amount", 0.0)]:
            actual = deal[field]
            rows.append({"check": f"native_p2_{field}", "expected": expected, "actual": actual, "status": _status(expected, actual)})
        original = req(dev, "GET", f"/api/payments/{manifest['events']['B25_priya_settlement_payment']['id']}", 200).json()["payment"]
        reversal = req(dev, "GET", f"/api/payments/{manifest['events']['B25_priya_settlement_reversal']['id']}", 200).json()["payment"]
        rows.append({"check": "withheld_commission_cash_payment_reversed_once", "expected": 0.0, "actual": original["amount"] + reversal["amount"], "status": _status(0.0, original["amount"] + reversal["amount"])})

    # created_by proof for writes (sampled high-value source events)
    created_specs = [
        ("B05_harish_diesel_bill", "bill", "/api/bills/{id}"),
        ("B06_harish_payment", "payment", "/api/payments/{id}"),
        ("B11_vikram_bill", "bill", "/api/bills/{id}"),
        ("B15_salim_labour_bill", "bill", "/api/bills/{id}"),
    ]
    for tag, key, url_tpl in created_specs:
        if tag not in manifest.get("events", {}):
            failures.append(f"Missing event for created_by check: {tag}")
            continue
        path = url_tpl.format(id=manifest["events"][tag]["id"])
        doc = req(dev, "GET", path, 200).json()[key]
        intended_actor = "Kavita" if tag == "B06_harish_payment" else "Meera"
        actor_record = manifest["actors"][intended_actor]
        expected_actor = actor_record.get("id") or actor_record.get("user", {}).get("id")
        assert expected_actor, f"Actor ID missing: {intended_actor}"
        ok = doc.get("created_by") == expected_actor
        rows.append({"check": f"created_by:{tag}", "expected": expected_actor, "actual": doc.get("created_by"), "status": _status(True, ok)})
        if not ok:
            failures.append(f"created_by missing for {tag}")

    # Service bills must not create physical stock
    stock_after = req(dev, "GET", "/api/inventory/stock", 200).json().get("stocks", [])
    service_bill_keys = ["B07_omar_service_bill", "B09_rakesh_service_bill", "B11_vikram_bill", "B15_salim_labour_bill"]
    service_bills = [manifest["events"][k]["id"] for k in service_bill_keys if k in manifest.get("events", {})]
    material_ids = set(item_ids.values())
    service_stock_refs = [s for s in stock_after if s.get("item_id") not in material_ids]
    no_stock = len(service_stock_refs) == 0
    rows.append({"check": "service_bills_no_physical_stock", "expected": True, "actual": no_stock, "status": _status(True, no_stock)})
    if not no_stock:
        failures.append("Service/free-text bills unexpectedly created stock rows.")

    # full numbers snapshot
    numbers = summarize_phase_b_numbers(
        owner=owner,
        dev=dev,
        manifest=manifest,
        bank_id=bank_id,
        item_ids=item_ids,
        party_ids=party_ids,
    )
    rows.append({
        "check": "bank_closing_march31",
        "expected": EXPECTED["bank_expected_closing"],
        "actual": numbers["bank_book"]["actual_closing"],
        "status": _status(EXPECTED["bank_expected_closing"], numbers["bank_book"]["actual_closing"]),
    })
    if EXPECTED["bank_expected_closing"] != numbers["bank_book"]["actual_closing"]:
        failures.append("Bank-book closing mismatch vs expected 528100 (known cross-module coverage gap likely).")
    for month, start, end, expected_open, expected_debit, expected_credit, expected_close in [
        ("jan", "2026-01-01", "2026-01-31", 500000.0, 214400.0, 280000.0, 565600.0),
        ("feb", "2026-02-01", "2026-02-28", 565600.0, 45000.0, 7500.0, 528100.0),
        ("mar", "2026-03-01", "2026-03-31", 528100.0, 0.0, 0.0, 528100.0),
    ]:
        period = req(dev, "GET", "/api/reports/bank-book", 200, params={"bank_account_id": bank_id, "from_date": start, "to_date": end}).json()["banks"][0]
        for field, expected in [("opening_balance", expected_open), ("total_debit", expected_debit), ("total_credit", expected_credit), ("closing_balance", expected_close)]:
            rows.append({"check": f"bank_{month}_{field}", "expected": expected, "actual": period[field], "status": _status(expected, period[field])})

    rows.append({
        "check": "diesel_end_qty_zero",
        "expected": EXPECTED["diesel_end_qty"],
        "actual": numbers["stock"]["diesel_qty"],
        "status": _status(EXPECTED["diesel_end_qty"], numbers["stock"]["diesel_qty"]),
    })
    if EXPECTED["diesel_end_qty"] != numbers["stock"]["diesel_qty"]:
        failures.append("Diesel ending quantity not zero after full consume.")

    for key in ["cement_qty", "cement_value", "steel_qty", "steel_value", "sand_qty", "sand_value"]:
        exp = EXPECTED["phase_a_stock"][key]
        act = numbers["stock"][key]
        rows.append({"check": f"phaseA_stock_unchanged:{key}", "expected": exp, "actual": act, "status": _status(exp, act)})
        if exp != act:
            failures.append(f"Phase A stock changed unexpectedly for {key}: expected {exp}, got {act}")

    rows.append({
        "check": "supplier_due_vikram",
        "expected": 13000.0,
        "actual": numbers["supplier_dues"]["Vikram"],
        "status": _status(13000.0, numbers["supplier_dues"]["Vikram"]),
    })
    rows.append({
        "check": "supplier_due_salim",
        "expected": 4000.0,
        "actual": numbers["supplier_dues"]["Salim"],
        "status": _status(4000.0, numbers["supplier_dues"]["Salim"]),
    })
    for person, expected in [("Harish", 0.0), ("Omar", 0.0), ("Rakesh", 0.0), ("Asha", 0.0)]:
        actual = numbers["supplier_dues"][person]
        rows.append({"check": f"supplier_due_{person.lower()}", "expected": expected, "actual": actual, "status": _status(expected, actual)})
    for section, field, expected in [("salary", "pooja_outstanding", 98000.0), ("salary", "deepak_outstanding", 65200.0),
                                     ("lata", "principal_outstanding", 75000.0), ("lata", "interest_due_unpaid", 1942.46)]:
        actual = numbers[section][field]
        rows.append({"check": f"{section}_{field}", "expected": expected, "actual": actual, "status": _status(expected, actual)})

    # salary 6 slips + export content
    slips = req(dev, "GET", "/api/salary-v2/slips?month=2026-01&limit=200", 200).json().get("slips", [])
    slips += req(dev, "GET", "/api/salary-v2/slips?month=2026-02&limit=200", 200).json().get("slips", [])
    slips += req(dev, "GET", "/api/salary-v2/slips?month=2026-03&limit=200", 200).json().get("slips", [])
    target_slips = [s for s in slips if s.get("staff_name") in {"Pooja Engineer", "Deepak Driver"}]
    rows.append({"check": "salary_slips_count_pooja_deepak", "expected": 6, "actual": len(target_slips), "status": _status(6, len(target_slips))})
    if len(target_slips) != 6:
        failures.append(f"Expected 6 slips for Pooja/Deepak Jan-Mar, got {len(target_slips)}")

    salary_register = req(dev, "GET", "/api/salary-v2/reports/salary-register", 200).json()
    export_csv = req(dev, "POST", "/api/export/report", 200, json={"report_name": "Salary Register", "data": salary_register, "format": "csv"})
    csv_text = export_csv.content.decode("utf-8", errors="ignore")
    has_pooja = "Pooja" in csv_text
    has_deepak = "Deepak" in csv_text
    rows.append({"check": "salary_export_contains_pooja", "expected": True, "actual": has_pooja, "status": _status(True, has_pooja)})
    rows.append({"check": "salary_export_contains_deepak", "expected": True, "actual": has_deepak, "status": _status(True, has_deepak)})
    if not has_pooja or not has_deepak:
        failures.append("Salary export missing expected names (Pooja/Deepak).")

    # report catalog sanity and envelope/pagination probes
    simple_catalog = req(dev, "GET", "/api/simple-reports/catalog", 200).json()
    has_reports = any(section.get("reports") for section in simple_catalog["sections"])
    rows.append({"check": "simple_reports_catalog_has_reports", "expected": True, "actual": has_reports, "status": _status(True, has_reports)})

    bills_page = req(dev, "GET", "/api/bills?page=1&limit=10", 200).json()
    rows.append({"check": "bills_envelope_has_pages", "expected": True, "actual": ("bills" in bills_page and "pages" in bills_page), "status": _status(True, ("bills" in bills_page and "pages" in bills_page))})

    # 24 actor coverage map
    coverage = {
        "internal_actors": {
            "Owner": "COMPLETE", "Meera": "COMPLETE", "Iqbal": "PARTIAL", "Ravi": "PARTIAL",
            "Nisha": "COMPLETE", "Mohan": "PARTIAL", "Kavita": "COMPLETE", "Dev": "COMPLETE",
        },
        "external_actors": {
            "Suresh": "CARRIED_FROM_PHASE_A", "Farida": "CARRIED_FROM_PHASE_A", "Karan": "CARRIED_FROM_PHASE_A",
            "Harish": "COMPLETE", "Omar": "COMPLETE", "Rakesh": "COMPLETE", "Vikram": "COMPLETE",
            "Asha": "COMPLETE", "Salim": "COMPLETE", "Pooja": "COMPLETE", "Deepak": "COMPLETE",
            "Lata": "COMPLETE", "Neel": "COMPLETE", "Ananya": "COMPLETE", "Priya": "PARTIAL", "Bhavesh": "COMPLETE",
        },
    }

    chronology += [f"- {r['check']}: {r['status']}" for r in rows]

    evidence = {
        "summary": "Clean Story Phase B verify-only evidence",
        "rows": rows,
        "numbers": numbers,
        "case_errors_from_setup": manifest.get("phase_b_meta", {}).get("last_run_case_errors", []),
        "bank_book_note": "Posted bank cash across modules; mirrors deduplicated, unreceived FD interest and withheld P2 commission excluded from cash.",
    }
    write_json(EVIDENCE_PATH, evidence)
    write_json(COVERAGE_PATH, coverage)
    CHRONOLOGY_PATH.write_text("\n".join(chronology) + "\n", encoding="utf-8")

    assert Path(EVIDENCE_PATH).exists()
    assert Path(COVERAGE_PATH).exists()
    assert Path(CHRONOLOGY_PATH).exists()

    failures += [row["check"] for row in rows if row["status"] != "PASS"]
    if failures:
        pytest.fail(json.dumps(failures, indent=2))
