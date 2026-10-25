from pathlib import Path

BASE_ENV_PATH = "/app/frontend/.env"
MANIFEST_PATH = Path("/app/test_reports/clean_story/manifest.json")
PHASE_B_DIR = Path("/app/test_reports/clean_story/phase_b")

EXPECTED_JOURNAL_PATH = PHASE_B_DIR / "expected_journal.json"
EVIDENCE_PATH = PHASE_B_DIR / "evidence.json"
CHRONOLOGY_PATH = PHASE_B_DIR / "chronology.md"
COVERAGE_PATH = PHASE_B_DIR / "coverage.json"

COMPANY_CODE = "JO2026"
OWNER_PHONE = "9000000201"

PHONES = {
    "Owner": "9000000201",
    "Meera": "9000000202",
    "Iqbal": "9000000203",
    "Ravi": "9000000204",
    "Nisha": "9000000205",
    "Mohan": "9000000206",
    "Kavita": "9000000207",
    "Dev": "9000000208",
}

EXPECTED = {
    "bank_expected_closing": 528100.0,
    "pooja_monthly_net": 49000.0,
    "deepak_monthly_net": 29400.0,
    "deepak_jan_net_after_advance": 26400.0,
    "pooja_total_dues_feb_mar": 98000.0,
    "deepak_total_dues": 65200.0,
    "lata_principal_outstanding": 75000.0,
    "lata_interest_paid": 400.0,
    "lata_interest_due_total": 1942.46,
    "diesel_end_qty": 0.0,
    "phase_a_stock": {
        "cement_qty": 65.0,
        "cement_value": 26000.0,
        "steel_qty": 1450.0,
        "steel_value": 106000.0,
        "sand_qty": 200.0,
        "sand_value": 20000.0,
    },
}
