"""Read-only K1 snapshot of the salary Payment Status report for the 5 test companies: python tests/tools/k1_status_snap.py <out.json>."""
import json
import sys

sys.path.insert(0, "/app/backend/tests")
sys.path.insert(0, "/app/backend/tests/tools")
from s_salary_snap import OWNERS, clean  # noqa: E402

VARIANTS = ["", "?month=2026-10", "?month=2026-03", "?date_to=2026-11-30", "?payment_status=partial", "?payment_status=unpaid"]


def snap(out):
    from auth_session_helper import BASE_URL, login_session
    result = {}
    for code, phone in OWNERS:
        session = login_session(code, phone)
        for variant in VARIANTS:
            r = session.get(f"{BASE_URL}/api/salary-v2/reports/payment-status{variant}", timeout=120)
            result[f"{code} {variant}"] = {"status": r.status_code, "body": clean(r.json()) if r.status_code == 200 else r.text[:300]}
        print(code, {v or "default": result[f"{code} {v}"]["status"] for v in VARIANTS}, flush=True)
    json.dump(result, open(out, "w"), indent=1, sort_keys=True)


if __name__ == "__main__":
    snap(sys.argv[1])
