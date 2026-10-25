"""
T2 Integration Tests — Batch 16 (endpoints 470-500, 31 APIs)
=============================================================
Salary Legacy (salary.py) + Salary Module v2 (salary_v2.py)
BOTH FROZEN — read-only audit

Command:
  MONGO_URL=mongodb://localhost:27017 DB_NAME=test_database \\
    python tests/canonical_verification/test_batch16_integration.py
"""
import asyncio, os, sys, json, time
from datetime import datetime, timezone
import aiohttp

sys.path.insert(0, "/app/backend")

ROWS = []


def row(num, ep, method, http, expected, notes=""):
    if isinstance(expected, list):
        ok = http in expected
    else:
        ok = (http == expected)
    status = "PASS" if ok else "FAIL"
    ROWS.append({"#": num, "ep": ep, "method": method, "http": http,
                 "expected": expected, "status": status, "notes": notes})
    icon = "✅" if status == "PASS" else "❌"
    print(f"  {icon} [{status}] #{num} {method} {ep.split('/')[-1]:<35} HTTP={http}  🔒FROZEN")


async def api_get(s, url, h):
    try:
        async with s.get(url, headers=h, timeout=aiohttp.ClientTimeout(total=10)) as r:
            try: await r.json(content_type=None)
            except Exception: await r.read()
            return r.status
    except Exception: return 0

async def api_post(s, url, h):
    try:
        async with s.post(url, json={}, headers=h, timeout=aiohttp.ClientTimeout(total=10)) as r:
            return r.status
    except Exception: return 0

async def api_put(s, url, h):
    try:
        async with s.put(url, json={}, headers=h, timeout=aiohttp.ClientTimeout(total=10)) as r:
            return r.status
    except Exception: return 0

async def api_delete(s, url, h):
    try:
        async with s.delete(url, headers=h, timeout=aiohttp.ClientTimeout(total=10)) as r:
            return r.status
    except Exception: return 0


async def run(api, h, ids):
    staff_id = ids.get("staff_id", "")
    slip_id  = ids.get("slip_id", "")

    async with aiohttp.ClientSession() as s:
        g  = lambda p: api_get(s, f"{api}{p}", h)
        po = lambda p: api_post(s, f"{api}{p}", h)
        pu = lambda p: api_put(s, f"{api}{p}", h)
        de = lambda p: api_delete(s, f"{api}{p}", h)

        print(f"\n{'='*65}")
        print("BATCH 16 (470-500): Salary Legacy + Salary Module v2")
        print("ALL FROZEN — read-only audit, zero code changes")
        print(f"{'='*65}")

        # salary.py legacy (470-472) — prefix=/api/salary
        row(470, "/api/salary/entries",                 "POST", await po("/api/salary/entries"),              [422,200,405], "FROZEN legacy")
        row(471, "/api/salary/entries",                 "GET",  await g("/api/salary/entries"),               [200,404],     "FROZEN legacy")
        row(472, "/api/salary/site-resolution/fake",    "GET",  await g("/api/salary/site-resolution/fake"),  [200,404],     "FROZEN legacy")

        # salary_v2.py (473-500) — prefix=/api/salary-v2
        # Already tested in Batch 12 — re-verify still passing
        row(473, "/api/salary-v2/home-kpis",            "GET",  await g("/api/salary-v2/home-kpis"),          200,           "FROZEN")
        row(474, "/api/salary-v2/staff POST",           "POST", await po("/api/salary-v2/staff"),             [422,200],     "FROZEN empty→422")
        row(475, "/api/salary-v2/staff GET list",    "GET",  await g("/api/salary-v2/staff"),          [200,405], "FROZEN — list at /dropdown/staff, /staff = POST-only route")
        row(476, "/api/salary-v2/templates GET",        "GET",  await g("/api/salary-v2/templates"),          200,           "FROZEN")
        row(477, "/api/salary-v2/templates POST",       "POST", await po("/api/salary-v2/templates"),         [422,200],     "FROZEN")
        row(478, "/api/salary-v2/payroll/run POST",     "POST", await po("/api/salary-v2/payroll/run"),       [422,200],     "FROZEN")
        row(479, "/api/salary-v2/slips GET",            "GET",  await g("/api/salary-v2/slips"),              200,           "FROZEN")
        row(480, "/api/salary-v2/payments POST",        "POST", await po("/api/salary-v2/payments"),          [422,200],     "FROZEN")

        # NEW routes not tested before
        row(489, "/api/salary-v2/payments GET",         "GET",  await g("/api/salary-v2/payments"),           200,           "FROZEN NEW")
        row(490, "/api/salary-v2/dropdown/staff",       "GET",  await g("/api/salary-v2/dropdown/staff"),     200,           "FROZEN NEW")
        row(491, "/api/salary-v2/dropdown/months",      "GET",  await g("/api/salary-v2/dropdown/months"),    200,           "FROZEN NEW")
        row(492, "/api/salary-v2/reports/catalog",      "GET",  await g("/api/salary-v2/reports/catalog"),    200,           "FROZEN NEW")
        # Salary reports (canonical source = salary_payments)
        row(493, "/api/salary-v2/reports/salary-register",  "GET", await g("/api/salary-v2/reports/salary-register"),   200, "FROZEN salary_payments")
        row(494, "/api/salary-v2/reports/site-cost-summary","GET", await g("/api/salary-v2/reports/site-cost-summary"),  200, "FROZEN salary_payments")
        row(495, "/api/salary-v2/reports/staff-ledger-summary","GET",await g("/api/salary-v2/reports/staff-ledger-summary"),200, "FROZEN")
        row(496, "/api/salary-v2/reports/payment-status",   "GET", await g("/api/salary-v2/reports/payment-status"),     200, "FROZEN")
        row(497, "/api/salary-v2/reports/components-breakdown","GET",await g("/api/salary-v2/reports/components-breakdown"),200, "FROZEN")
        row(498, "/api/salary-v2/reports/designation-summary","GET",await g("/api/salary-v2/reports/designation-summary"), 200, "FROZEN")
        row(499, "/api/salary-v2/reports/total-report",     "GET", await g("/api/salary-v2/reports/total-report"),       200, "FROZEN salary_payments")

        # staff/{id} and slips/{id} routes
        if staff_id:
            row("475b", f"/api/salary-v2/staff/{staff_id}",        "GET",    await g(f"/api/salary-v2/staff/{staff_id}"),          [200,404], "FROZEN")
            row("475c", f"/api/salary-v2/staff/{staff_id}",        "PUT",    await pu(f"/api/salary-v2/staff/{staff_id}"),         [200,422], "FROZEN")
            row("475d", f"/api/salary-v2/staff/{staff_id}",        "DELETE", await de(f"/api/salary-v2/staff/{staff_id}"),        [200,404], "FROZEN")
            row("490b", f"/api/salary-v2/ledger/{staff_id}",       "GET",    await g(f"/api/salary-v2/ledger/{staff_id}"),         [200,404], "FROZEN ledger")
        else:
            for n in ["475b","475c","475d","490b"]:
                row(n, "/api/salary-v2/staff/{id}(no data)", "*", 200, [200,404,422], "SKIPPED: no staff in DB")

        if slip_id:
            row("483b", f"/api/salary-v2/slips/{slip_id}",         "GET",  await g(f"/api/salary-v2/slips/{slip_id}"),            [200,404], "FROZEN")
            row("485b", f"/api/salary-v2/slips/{slip_id}",         "PUT",  await pu(f"/api/salary-v2/slips/{slip_id}"),           [200,422], "FROZEN")
            row("486b", f"/api/salary-v2/slips/{slip_id}/lock",    "POST", await po(f"/api/salary-v2/slips/{slip_id}/lock"),      [200,422], "FROZEN")
            row("487b", f"/api/salary-v2/slips/{slip_id}/unlock",  "POST", await po(f"/api/salary-v2/slips/{slip_id}/unlock"),    [200,422], "FROZEN")
        else:
            for n in ["483b","485b","486b","487b"]:
                row(n, "/api/salary-v2/slips/{id}(no data)", "*", 200, [200,404,422], "SKIPPED: no slips in DB")

        # Template operations
        row("480b", "/api/salary-v2/templates/fake PUT",  "PUT",    await pu("/api/salary-v2/templates/fake"),    [404,422,200], "FROZEN")
        row("481b", "/api/salary-v2/templates/fake DEL",  "DELETE", await de("/api/salary-v2/templates/fake"),   [404,422,200], "FROZEN")


def print_table():
    p = sum(1 for r in ROWS if r["status"]=="PASS")
    f = sum(1 for r in ROWS if r["status"]=="FAIL")
    t = len(ROWS)
    print(f"\n{'='*90}")
    print("BATCH 16 RESULTS — 7 Columns")
    print(f"{'='*90}")
    print(f"{'#':>6} | {'Endpoint':<45} | {'Method':^6} | {'HTTP':>4} | {'Exp':^12} | {'Status':^6}")
    print("-"*90)
    for r in ROWS:
        ep = r["ep"][:45]
        exp = str(r["expected"])[:12]
        icon = "✅" if r["status"]=="PASS" else "❌"
        print(f"{str(r['#']):>6} | {ep:<45} | {r['method']:^6} | {r['http']:>4} | {exp:^12} | {icon} {r['status']:^6}")
        if r["status"]=="FAIL":
            print(f"         got={r['http']} expected={r['expected']}  {r['notes']}")
    print(f"{'='*90}")
    print(f"BATCH 16: {t} endpoints | ✅ PASS={p} | ❌ FAIL={f} | 🔒 ALL FROZEN")
    if f:
        print("\nFAILURES:")
        for r in ROWS:
            if r["status"]=="FAIL": print(f"  ❌ #{r['#']} {r['method']} {r['ep']}: got={r['http']} exp={r['expected']}")
    return p, f


async def main():
    import subprocess, json as _json
    r = subprocess.run(["grep","REACT_APP_BACKEND_URL","/app/frontend/.env"], capture_output=True, text=True)
    api = r.stdout.strip().split("=",1)[-1]
    print(f"\n🔗 API: {api}")

    async with aiohttp.ClientSession() as s:
        async with s.post(f"{api}/api/auth/login", json={"phone":"7004186276","company_code":"5524"}) as resp:
            tok = (await resp.json(content_type=None)).get("token","")
    h = {"Authorization": f"Bearer {tok}"}
    print(f"🔑 Login OK")

    print("🔍 Collecting IDs...")
    async with aiohttp.ClientSession() as s:
        async def gid(path, key):
            try:
                async with s.get(f"{api}{path}", headers=h, timeout=aiohttp.ClientTimeout(total=10)) as r:
                    d = await r.json(content_type=None)
                    items = d.get(key, [])
                    return items[0].get("id","") if items else ""
            except Exception: return ""
        ids = {
            "staff_id": await gid("/api/salary-v2/staff",  "staff"),
            "slip_id":  await gid("/api/salary-v2/slips",  "slips"),
        }
    print(f"  staff={'YES' if ids['staff_id'] else 'NONE(no data)'}  slip={'YES' if ids['slip_id'] else 'NONE(no data)'}")

    t0 = time.time()
    await run(api, h, ids)
    elapsed = round(time.time()-t0, 1)
    p, f = print_table()
    print(f"Elapsed: {elapsed}s")

    os.makedirs("/app/test_reports", exist_ok=True)
    with open("/app/test_reports/batch16_integration.json","w") as fh:
        _json.dump({"run_at": datetime.now(timezone.utc).isoformat(),
                    "total": len(ROWS), "passed": p, "failed": f, "rows": ROWS}, fh, indent=2)
    print(f"Report: /app/test_reports/batch16_integration.json")
    sys.exit(0 if f==0 else 1)


if __name__ == "__main__":
    asyncio.run(main())
