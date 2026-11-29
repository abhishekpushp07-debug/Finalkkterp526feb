"""Salary TDS pockets (2026-11-29): the same data read with two code copies, so only the effect of the code shows.
Run once in the old code copy (cd /root/head_copy/backend) and once in today's code (cd /app/backend), then diff.
Reads only (GET, in-process, no start-up jobs). Usage:
  python /app/backend/tests/tools/t_tds_code_compare.py snap OUT.json
  python /app/backend/tests/tools/t_tds_code_compare.py diff OLD.json NEW.json [CODE]"""
import asyncio
import json
import os
import sys

CODES = ("ST7301", "WA2606", "FU1750", "NI0901", "JO2026")
D = "date_from=2026-04-01&date_to=2026-11-30"
R = "from_date=2026-04-01&to_date=2026-11-30"
PATHS = [
    "/reports/tds-register?fy=2026-27&quarter=FY", "/reports/tds-register?fy=2026-27&quarter=Q3", "/reports/tds-register?fy=2026-27&quarter=Q2",
    f"/audit-book?{D}", f"/audit-book/sections/other_out?{D}", f"/audit-book/sections/salary?{D}", f"/ca-book/reports?{D}", f"/ca-book/tally?{D}",
    f"/reports/bank-book?{R}", f"/reports/financial/tax-summary?{R}", f"/reports/financial/outstanding-payables?{R}",
    f"/reports/financial/outstanding-receivables?{R}", f"/reports/financial/cash-flow?{R}", f"/reports/financial/profitability?{R}",
    f"/reports/financial/summary?{R}", f"/reports/financial/expenses-analysis?{R}", f"/reports/parties/credit-analysis", f"/reports/parties/outstanding-summary?{R}",
    f"/reports/projects/overview", f"/simple-reports/company/where-money-went?{D}", f"/simple-reports/company/cashflow?{D}",
    f"/simple-reports/company/money-summary?{D}", f"/simple-reports/company/detailed-analysis?{D}", f"/simple-reports/company/party-individual-aggregate?{D}",
    f"/simple-reports/company/supplier-aggregate?{D}", f"/simple-reports/company/total-party-dues?{D}", f"/simple-reports/company/gross-profit?{D}",
    f"/simple-reports/company/net-profit?{D}", f"/simple-reports/sites/money-snapshot?{D}", f"/simple-reports/sites/cost-split?{D}",
    f"/simple-reports/sites/due-snapshot?{D}", f"/simple-reports/people/party-summary?{D}", f"/simple-reports/people/staff-advance?{D}",
    f"/dues-advance-book?{D}", f"/detailed-reports/total-expense?{D}", "/checking/pending", "/payments?page_size=2000", "/budget/monthly?month=2026-11-01&as_of=2026-11-28",
    "/salary-v2/slips?limit=200", "/salary-v2/staff", "/salary-v2/home-kpis", "/salary-v2/payments?limit=100", "/salary-v2/reports/salary-register",
    "/salary-v2/reports/site-cost-summary", "/salary-v2/reports/staff-ledger-summary", "/salary-v2/reports/payment-status", "/salary-v2/reports/components-breakdown",
    "/salary-v2/reports/designation-summary", "/salary-v2/reports/total-report", "/salary-v2/ctc-reports/site-wise", "/salary-v2/ctc-reports/month-wise",
    "/salary-v2/ctc-reports/period-wise", "/outstanding/payables", "/home/showcase", "/dashboard/stats", "/dashboard/analytics",
    "/dashboard/company-report/summary_v1", "/dashboard/company-report/current_status_v1", f"/kpi/pack?{R}",
    "/dashboard/company-insights/insights_v1", "/outstanding/receivables", "/bank-accounts",
    # Labour Register deals (pockets L1-L7): the register, its report and the bills must read the same without a deal
    "/labour-register/entries?date_from=2026-04-01&date_to=2026-11-30", "/labour-register/entries?date_from=2026-04-01&date_to=2026-11-30&billed=false",
    "/labour-register/contractor-report?month=2026-11", "/labour-register/contractor-report?month=2026-10", "/labour-register/contractors", "/bills?page_size=2000",
]
DROP = {"generated_at", "computed_at", "as_of", "request_id", "elapsed_ms", "cache", "cached", "took_ms", "duration_ms", "built_at", "generated", "updated_at", "ref", "perf_ms", "time_ms"}


def clean(value):
    if isinstance(value, dict):
        return {k: clean(v) for k, v in sorted(value.items()) if k not in DROP}
    if isinstance(value, list):
        return [clean(v) for v in value]
    return value


async def snap(out):
    sys.path.insert(0, os.getcwd())
    import httpx
    import server
    from auth import create_access_token
    from deps import raw_db
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=600)
    result = {}
    for code in CODES:
        c = await raw_db.companies.find_one({"code": code}, {"_id": 0, "id": 1})
        owner = await raw_db.users.find_one({"company_id": c["id"], "is_owner": True}, {"_id": 0})
        head = {"Authorization": "Bearer " + create_access_token({"user_id": owner["id"], "company_id": c["id"], "pv": owner.get("pin_version", 0)})}
        bad = {}
        for path in PATHS:
            r = await client.get("/api" + path, headers=head)
            try:
                body = clean(r.json()) if r.status_code == 200 else r.text[:200]
            except ValueError:
                body = f"non-json {len(r.content)} bytes"
            result[f"{code} {path.split('?')[0]}{'?' + path.split('?')[1] if 'quarter' in path else ''}"] = {"status": r.status_code, "body": body}
            if r.status_code != 200:
                bad[path.split("?")[0]] = r.status_code
        print(code, len(PATHS), "reads; not 200:", bad, flush=True)
    await client.aclose()
    json.dump(result, open(out, "w"), sort_keys=True, default=str)


def walk(a, b, where, out):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                out["keys"].append((f"{where}.{k}", "new" if k not in a else "gone", (b if k in b else a)[k]))
            else:
                walk(a[k], b[k], f"{where}.{k}", out)
    elif isinstance(a, list) and isinstance(b, list):
        if a != b and os.environ.get("SORT") and all(isinstance(x, dict) for x in a + b):   # the same rows in another order are the same answer
            a, b = (sorted(rows, key=lambda r: json.dumps(r, sort_keys=True, default=str)) for rows in (a, b))
        if len(a) != len(b):
            out["rows"].append((where, len(a), len(b)))
        for i, (x, y) in enumerate(zip(a, b)):
            walk(x, y, f"{where}[{i}]", out)
    elif isinstance(a, str) and isinstance(b, str):
        if a != b:
            out["words"].append((where, a, b))
    elif a != b:
        out["numbers"].append((where, a, b))


def diff(first, second, only=None):
    a, b = json.load(open(first)), json.load(open(second))
    for key in sorted(set(a) | set(b)):
        if only and not key.startswith(only):
            continue
        out = {"keys": [], "rows": [], "numbers": [], "words": []}
        walk(a.get(key), b.get(key), "", out)
        if any(out.values()):
            print(f"== {key}: new/gone keys {len(out['keys'])}, row counts {len(out['rows'])}, numbers {len(out['numbers'])}, words {len(out['words'])}")
            for kind in ("rows", "numbers", "keys", "words"):
                for row in out[kind][:int(os.environ.get("SHOW", "6"))]:
                    print(f"     {kind}: {str(row)[:260]}")


if __name__ == "__main__":
    if sys.argv[1] == "snap":
        asyncio.run(snap(sys.argv[2]))
    else:
        diff(*sys.argv[2:5])
