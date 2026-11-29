"""Read-only snapshot of every salary screen/report for the 5 test companies: python tests/tools/s_salary_snap.py <out.json> | diff <a.json> <b.json>."""
import json
import sys

sys.path.insert(0, "/app/backend/tests")

OWNERS = [("ST7301", "9111107301"), ("WA2606", "9111102606"), ("FU1750", "9017532522"), ("NI0901", "9111100901"), ("JO2026", "9000000201")]
PATHS = ["/salary-v2/slips?limit=200", "/salary-v2/staff", "/salary-v2/home-kpis", "/salary-v2/payments?limit=100",
    "/salary-v2/reports/salary-register", "/salary-v2/reports/site-cost-summary", "/salary-v2/reports/staff-ledger-summary",
    "/salary-v2/reports/payment-status", "/salary-v2/reports/components-breakdown", "/salary-v2/reports/designation-summary",
    "/salary-v2/reports/total-report", "/salary-v2/ctc-reports/site-wise", "/salary-v2/ctc-reports/month-wise",
    "/salary-v2/ctc-reports/period-wise", "/salary-v2/export/salary-register"]
VOLATILE = {"generated_at", "as_of", "updated_at"}


def clean(value):
    if isinstance(value, dict):
        return {k: clean(v) for k, v in sorted(value.items()) if k not in VOLATILE}
    if isinstance(value, list):
        return [clean(v) for v in value]
    return value


def snap(out):
    from auth_session_helper import BASE_URL, login_session
    result = {}
    for code, phone in OWNERS:
        session = login_session(code, phone)
        for path in PATHS:
            r = session.get(f"{BASE_URL}/api{path}", timeout=120)
            body = r.text if "export" in path else clean(r.json()) if r.status_code == 200 else r.text[:300]
            result[f"{code} {path}"] = {"status": r.status_code, "body": body}
        print(code, "read", flush=True)
    json.dump(result, open(out, "w"), indent=1, sort_keys=True)


def walk(a, b, path, out):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            walk(a.get(k, "<absent>"), b.get(k, "<absent>"), f"{path}.{k}", out)
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            walk(x, y, f"{path}[{i}]", out)
    elif a != b:
        out.append(f"{path}: {str(a)[:160]} -> {str(b)[:160]}")


def diff(first, second):
    a, b = json.load(open(first)), json.load(open(second))
    out = []
    for key in sorted(set(a) | set(b)):
        walk(a.get(key), b.get(key), key, out)
    print(len(out), "differences")
    for line in out[:200]:
        print(line)


if __name__ == "__main__":
    if sys.argv[1] == "diff":
        diff(sys.argv[2], sys.argv[3])
    else:
        snap(sys.argv[1])
