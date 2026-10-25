from pathlib import Path

BASE_ENV_PATH = "/app/frontend/.env"
CREDS_PATH = Path("/app/memory/test_credentials.md")
ART_DIR = Path("/app/test_reports/clean_story")
MANIFEST_PATH = ART_DIR / "manifest.json"
EVIDENCE_PATH = ART_DIR / "evidence.json"
COVERAGE_PATH = ART_DIR / "coverage.json"
CHRONOLOGY_PATH = ART_DIR / "chronology.md"
EXPECTED_JOURNAL_PATH = ART_DIR / "expected_journal.json"

COMPANY = {
    "name": "Journey Construction",
    "code": "JO2026",
    "owner_name": "Arjun Fictional Journey",
    "owner_phone": "9000000201",
    "owner_digits_4": "2026",
}

STAFF = [
    {"name": "Meera Accountant", "phone": "9000000202", "role": "accountant"},
    {"name": "Iqbal Checker", "phone": "9000000203", "role": "checker"},
    {"name": "Ravi Supervisor", "phone": "9000000204", "role": "supervisor_a"},
    {"name": "Nisha Supervisor", "phone": "9000000205", "role": "supervisor_b"},
    {"name": "Mohan Storekeeper", "phone": "9000000206", "role": "storekeeper"},
    {"name": "Kavita Cashier", "phone": "9000000207", "role": "cashier"},
    {"name": "Dev Auditor", "phone": "9000000208", "role": "auditor"},
]

EXPECTED = {
    "bank_opening": 500000.0,
    "phase_a": {
        "suresh_due": 18380.0,
        "farida_due": 76000.0,
        "bank_closing": 440000.0,
        "cement_qty": {"A": 50.0, "B": 15.0, "total": 65.0},
        "cement_value": 26000.0,
        "steel_qty": 1450.0,
        "steel_value": 106000.0,
        "sand_qty": 200.0,
        "sand_value": 20000.0,
    },
}
