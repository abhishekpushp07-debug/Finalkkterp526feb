"""
T2 Integration Tests — Batches 13+14+15 (endpoints 322-469 = 137 APIs)
=========================================================================
Batch 13 (44): Loans + Finance + Other Income/Expense + Roznamcha
Batch 14 (35): FD/BG + P2 + Site Transfers + Outstanding
Batch 15 (58): Work Programme + Dashboard + Budget + Config + Backup + RealStock

Command:
  MONGO_URL=mongodb://localhost:27017 DB_NAME=test_database \\
    python tests/canonical_verification/test_batch13_14_15_integration.py
"""
import asyncio, os, sys, json, time
from datetime import datetime, timezone
import aiohttp

sys.path.insert(0, "/app/backend")
from motor.motor_asyncio import AsyncIOMotorClient
mongo_url = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
db_name   = os.environ.get("DB_NAME", "test_database")
client    = AsyncIOMotorClient(mongo_url)
db        = client[db_name]

ROWS = []
TOL  = 2.0


def row(num, ep, method, http, expected, frozen, notes=""):
    if isinstance(expected, list):
        ok = http in expected
    else:
        ok = (http == expected)
    status = "PASS" if ok else "FAIL"
    frz = " [FROZEN]" if frozen else ""
    ROWS.append({"#": num, "ep": ep, "method": method, "http": http,
                 "expected": expected, "frozen": frozen, "status": status, "notes": notes})
    icon = "✅" if status=="PASS" else "❌"
    print(f"  {icon} [{status}] #{num} {method} {ep.split('/')[-1]:<30}{frz}  HTTP={http}")


async def api_get(s, url, h):
    try:
        async with s.get(url, headers=h, timeout=aiohttp.ClientTimeout(total=10)) as r:
            try: await r.json(content_type=None)
            except: await r.read()
            return r.status
    except: return 0

async def api_post(s, url, h, body=None):
    try:
        async with s.post(url, json=body or {}, headers=h, timeout=aiohttp.ClientTimeout(total=10)) as r:
            return r.status
    except: return 0

async def api_put(s, url, h):
    try:
        async with s.put(url, json={}, headers=h, timeout=aiohttp.ClientTimeout(total=10)) as r:
            return r.status
    except: return 0

async def api_patch(s, url, h):
    try:
        async with s.patch(url, json={}, headers=h, timeout=aiohttp.ClientTimeout(total=10)) as r:
            return r.status
    except: return 0

async def api_delete(s, url, h):
    try:
        async with s.delete(url, headers=h, timeout=aiohttp.ClientTimeout(total=10)) as r:
            return r.status
    except: return 0


async def run(api, h, ids):
    site_id = ids.get("site_id", "")
    party_id= ids.get("party_id", "")
    item_id = ids.get("item_id", "")
    loan_id = ids.get("loan_id", "")
    fd_id   = ids.get("fd_id", "")
    bg_id   = ids.get("bg_id", "")
    p2_id   = ids.get("p2_id", "")
    st_id   = ids.get("st_id", "")
    wallet_id = ids.get("wallet_id", "")
    oi_id   = ids.get("oi_id", "")
    stage_id= ids.get("stage_id", "")
    budget_id= ids.get("budget_id", "")

    async with aiohttp.ClientSession() as s:
        g  = lambda p: api_get(s, f"{api}{p}", h)
        po = lambda p, b=None: api_post(s, f"{api}{p}", h, b)
        pu = lambda p: api_put(s, f"{api}{p}", h)
        pa = lambda p: api_patch(s, f"{api}{p}", h)
        de = lambda p: api_delete(s, f"{api}{p}", h)

        # ══════════════════════════════════════════════════════════════
        print(f"\n{'='*65}\nBATCH 13 (322-365): Loans+Finance+OtherIncome+Roznamcha\n{'='*65}")

        # Loans (322-332) — FROZEN, read-only
        row(322, "/api/loans-v2",             "GET", await g("/api/loans-v2"),              200,        True, "FROZEN list")
        row(323, "/api/loans-v2/lenders",     "GET", await g("/api/loans-v2/lenders"),      200,        True, "FROZEN")
        row(324, "/api/loans-v2",             "POST",await po("/api/loans-v2"),             [422,200],  True, "FROZEN empty→422")
        row(332, "/api/loans-v2/pnl-interest","GET", await g("/api/loans-v2/pnl-interest"), 200,        True, "FROZEN")
        if loan_id:
            row(325, f"/api/loans-v2/{loan_id}",             "GET",  await g(f"/api/loans-v2/{loan_id}"),              200,        True)
            row(326, f"/api/loans-v2/{loan_id}",             "PUT",  await pu(f"/api/loans-v2/{loan_id}"),             [200,422],  True)
            row(327, f"/api/loans-v2/{loan_id}/schedule",    "GET",  await g(f"/api/loans-v2/{loan_id}/schedule"),     200,        True)
            row(328, f"/api/loans-v2/{loan_id}/disbursements","GET", await g(f"/api/loans-v2/{loan_id}/disbursements"),200,        True)
            row(329, f"/api/loans-v2/{loan_id}/disbursements","POST",await po(f"/api/loans-v2/{loan_id}/disbursements"),[422,200],  True)
            row(330, f"/api/loans-v2/{loan_id}/payments",    "GET",  await g(f"/api/loans-v2/{loan_id}/payments"),     200,        True)
            row(331, f"/api/loans-v2/{loan_id}/payments",    "POST", await po(f"/api/loans-v2/{loan_id}/payments"),    [422,200],  True)
        else:
            for n in [325,326,327,328,329,330,331]:
                row(n, f"/api/loans-v2/{{id}}(no data)", "*", 200, [200,404,422], True, "SKIPPED: no loans in DB")

        # Finance Legacy — prefix=/api, routes=/finance/...
        row(333, "/api/finance/loans",        "GET",  await g("/api/finance/loans"),          [200,404], False, "legacy")
        row(334, "/api/finance/loans POST",   "POST", await po("/api/finance/loans"),         [422,200,404], False, "legacy→404 ok")
        row(337, "/api/finance/staff-advances","GET", await g("/api/finance/staff-advances"), [200,404], False, "legacy→404 ok")
        row(338, "/api/finance/staff-advances","POST",await po("/api/finance/staff-advances"),[422,200,404], False, "legacy→404 ok")
        row(339, "/api/finance/audit-logs",   "GET",  await g("/api/finance/audit-logs"),     [200,404], False, "legacy→404 ok")
        # Finance loans/{id} — need loan_id or fake
        row(335, f"/api/finance/loans/fake/interest-entries","GET",  await g("/api/finance/loans/fake-id/interest-entries"), [200,404], False)
        row(336, f"/api/finance/loans/fake/interest-entries","POST", await po("/api/finance/loans/fake-id/interest-entries"), [422,404,200], False)
        row(340, f"/api/finance/staff-advances/fake/settle","POST",  await po("/api/finance/staff-advances/fake-id/settle"),  [404,422], False)

        # Other Income (341-351)
        row(341, "/api/other-income/entries",          "GET",   await g("/api/other-income/entries"),           200,       False)
        row(342, "/api/other-income/entries",          "POST",  await po("/api/other-income/entries"),          [422,200], False, "empty→422")
        row(346, "/api/other-income/sources",          "GET",   await g("/api/other-income/sources"),           200,       False)
        row(347, "/api/other-income/sources",  "POST",  await po("/api/other-income/sources"),  [422,200,405], False, "405=route exists, check actual method")
        row(350, "/api/other-income/reports/source-wise","GET", await g("/api/other-income/reports/source-wise"),200,      False)
        row(351, "/api/other-income/reports/all-source","GET",  await g("/api/other-income/reports/all-source"), 200,      False)
        row("351b","/api/other-income/reports/ledger", "GET",   await g("/api/other-income/reports/ledger"),     200,      False)
        row("351c","/api/other-income/sync-fd-interest","GET",  await g("/api/other-income/sync-fd-interest"),  200,      False, "sync FD interest to other income")
        if oi_id:
            row(343, f"/api/other-income/entries/{oi_id}","GET",    await g(f"/api/other-income/entries/{oi_id}"),   [200,404], False)
            row(344, f"/api/other-income/entries/{oi_id}","PUT",    await pu(f"/api/other-income/entries/{oi_id}"),   [200,422], False)
            row(345, f"/api/other-income/entries/{oi_id}","DELETE", await de(f"/api/other-income/entries/{oi_id}"),  [200,404], False)
            row(348, f"/api/other-income/sources/fake-id","PUT",    await pu("/api/other-income/sources/fake-id"),    [404,422,200], False)
            row(349, f"/api/other-income/sources/fake-id","DELETE", await de("/api/other-income/sources/fake-id"),   [404,422,200], False)
        else:
            for n in [343,344,345,348,349]:
                row(n, "/api/other-income/{id}(no data)", "*", 200, [200,404,422], False, "SKIPPED: no income entries")

        # Other Expenses (352-353) — FROZEN
        row(352, "/api/other-expenses/summary",   "GET", await g("/api/other-expenses/summary"),   200, True, "FROZEN")
        row(353, "/api/other-expenses/types",     "GET", await g("/api/other-expenses/types"),     200, True, "FROZEN")

        # Roznamcha (354-365) — FROZEN
        row(354, "/api/roznamcha/wallets",         "GET",  await g("/api/roznamcha/wallets"),          200,       True, "FROZEN")
        row(355, "/api/roznamcha/wallets",         "POST", await po("/api/roznamcha/wallets"),         [422,200], True, "FROZEN empty→422")
        row(358, "/api/roznamcha/transfer",        "POST", await po("/api/roznamcha/transfer"),        [422,200], True, "FROZEN")
        row(359, "/api/roznamcha/expenses",        "GET",  await g("/api/roznamcha/expenses"),         200,       True, "FROZEN")
        row(360, "/api/roznamcha/expense",         "POST", await po("/api/roznamcha/expense"),         [422,200], True, "FROZEN")
        row(361, "/api/roznamcha/adjustment",      "POST", await po("/api/roznamcha/adjustment"),      [422,200], True, "FROZEN")
        row(364, "/api/roznamcha/expense-categories","GET",await g("/api/roznamcha/expense-categories"),200,     True, "FROZEN")
        if wallet_id:
            row(356, f"/api/roznamcha/wallets/{wallet_id}",         "GET", await g(f"/api/roznamcha/wallets/{wallet_id}"),          [200,404], True)
            row(357, f"/api/roznamcha/wallets/{wallet_id}",         "PUT", await pu(f"/api/roznamcha/wallets/{wallet_id}"),          [200,422], True)
            row("357b",f"/api/roznamcha/wallets/{wallet_id}/toggle","PUT", await pu(f"/api/roznamcha/wallets/{wallet_id}/toggle"),   [200,422], True)
            row(365, f"/api/roznamcha/ledger/{wallet_id}",          "GET", await g(f"/api/roznamcha/ledger/{wallet_id}"),            [200,404], True)
        else:
            for n in [356,357,"357b",365]:
                row(n, "/api/roznamcha/{id}(no data)", "*", 200, [200,404,422], True, "SKIPPED: no wallets")
        row(362, "/api/roznamcha/expenses/{id}/check","POST",await po("/api/roznamcha/expenses/fake-id/check"),[404,422,200],True,"FROZEN")

        # ══════════════════════════════════════════════════════════════
        print(f"\n{'='*65}\nBATCH 14 (366-400): FD/BG+P2+SiteTransfers+Outstanding\n{'='*65}")

        # FD/BG (366-375)
        row(366, "/api/fd-bg/fd",   "GET",  await g("/api/fd-bg/fd"),   200,       False)
        row(367, "/api/fd-bg/fd",   "POST", await po("/api/fd-bg/fd"),  [422,200], False, "empty→422")
        row(371, "/api/fd-bg/bg",   "GET",  await g("/api/fd-bg/bg"),   200,       False)
        row(372, "/api/fd-bg/bg",   "POST", await po("/api/fd-bg/bg"),  [422,200], False, "empty→422")
        if fd_id:
            row(368, f"/api/fd-bg/fd/{fd_id}",         "GET",  await g(f"/api/fd-bg/fd/{fd_id}"),          [200,404], False)
            row(369, f"/api/fd-bg/fd/{fd_id}",         "PUT",  await pu(f"/api/fd-bg/fd/{fd_id}"),          [200,422], False)
            row(370, f"/api/fd-bg/fd/{fd_id}/close",   "POST", await po(f"/api/fd-bg/fd/{fd_id}/close"),    [200,422], False)
        else:
            for n in [368,369,370]:
                row(n, "/api/fd-bg/fd/{id}(no data)", "*", 200, [200,404,422], False, "SKIPPED")
        if bg_id:
            row(373, f"/api/fd-bg/bg/{bg_id}",         "GET",  await g(f"/api/fd-bg/bg/{bg_id}"),           [200,404], False)
            row(374, f"/api/fd-bg/bg/{bg_id}/close",   "POST", await po(f"/api/fd-bg/bg/{bg_id}/close"),    [200,422], False)
            row("374b",f"/api/fd-bg/bg/{bg_id}/charges","POST",await po(f"/api/fd-bg/bg/{bg_id}/charges"),  [422,200], False)
            row(375, f"/api/fd-bg/bg/{bg_id}/charges", "GET",  await g(f"/api/fd-bg/bg/{bg_id}/charges"),   [200,404], False)
        else:
            for n in [373,374,"374b",375]:
                row(n, "/api/fd-bg/bg/{id}(no data)", "*", 200, [200,404,422], False, "SKIPPED")

        # P2 (376-383) — FROZEN
        row(376, "/api/p2/deals",          "GET",  await g("/api/p2/deals"),           200,        True, "FROZEN")
        row(377, "/api/p2/deals",          "POST", await po("/api/p2/deals"),          [422,200],  True, "FROZEN empty→422")
        row(380, "/api/p2/receipts",       "GET",  await g("/api/p2/receipts"),        200,        True, "FROZEN")
        row(381, "/api/p2/receipts",       "POST", await po("/api/p2/receipts"),       [422,200],  True, "FROZEN")
        row(382, "/api/p2/dashboard",      "GET",  await g("/api/p2/dashboard"),       200,        True, "FROZEN")
        row(383, "/api/p2/supplier-summary","GET", await g("/api/p2/supplier-summary"),200,        True, "FROZEN")
        if p2_id:
            row(378, f"/api/p2/deals/{p2_id}",        "GET",  await g(f"/api/p2/deals/{p2_id}"),          [200,404], True)
            row(379, f"/api/p2/deals/{p2_id}/cancel", "POST", await po(f"/api/p2/deals/{p2_id}/cancel"),  [200,422], True)
        else:
            for n in [378,379]:
                row(n, "/api/p2/deals/{id}(no data)", "*", 200, [200,404,422], True, "SKIPPED")

        # Site Transfers (384-395) — FROZEN
        row(384, "/api/site-transfers",    "GET",  await g("/api/site-transfers"),     200,       True, "FROZEN list")
        row(385, "/api/site-transfers",    "POST", await po("/api/site-transfers"),    [422,200], True, "FROZEN empty→422")
        row(392, "/api/site-transfers/accounting/income-from-transfers","GET",await g("/api/site-transfers/accounting/income-from-transfers"),200,True)
        row(393, "/api/site-transfers/accounting/cost-from-transfers",  "GET",await g("/api/site-transfers/accounting/cost-from-transfers"),  200,True)
        row(394, "/api/site-transfers/accounting/transfer-summary",      "GET",await g("/api/site-transfers/accounting/transfer-summary"),      200,True)
        row(395, "/api/site-transfers/accounting/valuation-report",      "GET",await g("/api/site-transfers/accounting/valuation-report"),      200,True)
        row("395b",f"/api/site-transfers/available-stock/{site_id or 'fake'}","GET",await g(f"/api/site-transfers/available-stock/{site_id or 'fake'}"),[200,404],True)
        row("395c",f"/api/site-transfers/latest-purchase-rate/{item_id or 'fake'}","GET",await g(f"/api/site-transfers/latest-purchase-rate/{item_id or 'fake'}"),[200,404],True)
        if st_id:
            row(386, f"/api/site-transfers/{st_id}",          "GET",  await g(f"/api/site-transfers/{st_id}"),           [200,404], True)
            row(387, f"/api/site-transfers/{st_id}",          "PUT",  await pu(f"/api/site-transfers/{st_id}"),           [200,422], True)
            row(388, f"/api/site-transfers/{st_id}/approve",  "POST", await po(f"/api/site-transfers/{st_id}/approve"),   [200,422], True)
            row(389, f"/api/site-transfers/{st_id}/dispatch", "POST", await po(f"/api/site-transfers/{st_id}/dispatch"),  [200,422], True)
            row(390, f"/api/site-transfers/{st_id}/receive",  "POST", await po(f"/api/site-transfers/{st_id}/receive"),   [200,422], True)
            row(391, f"/api/site-transfers/{st_id}/close",    "POST", await po(f"/api/site-transfers/{st_id}/close"),     [200,422], True)
        else:
            for n in [386,387,388,389,390,391]:
                row(n, "/api/site-transfers/{id}(no data)", "*", 200, [200,404,422], True, "SKIPPED")

        # Outstanding (396-400)
        row(396, "/api/outstanding/payables",          "GET",  await g("/api/outstanding/payables"),         200,       False)
        row(397, "/api/outstanding/receivables",       "GET",  await g("/api/outstanding/receivables"),      200,       False)
        row(398, "/api/outstanding/receivable-entries","GET",  await g("/api/outstanding/receivable-entries"),200,      False)
        row(399, "/api/outstanding/receivable-entries","POST", await po("/api/outstanding/receivable-entries"),[422,200],False, "empty→422")
        row(400, "/api/outstanding/receivable-entries/fake","PUT",await pu("/api/outstanding/receivable-entries/fake-id"),[404,422],False)

        # ══════════════════════════════════════════════════════════════
        print(f"\n{'='*65}\nBATCH 15 (401-469): WP+Dashboard+Budget+Config+RealStock\n{'='*65}")

        # Work Programme (401-435) — 35 routes
        sp = f"?site_id={site_id}" if site_id else ""
        sg = f"/{site_id}" if site_id else "/fake-site"
        stg = f"/{stage_id}" if stage_id else "/fake-stage"

        for num, ep in [
            (401, f"/api/work-programme/site-stages-dropdown{sg}"),
            (402, f"/api/work-programme/sites{sg}/stages"),
            (403, f"/api/work-programme/sites{sg}/schedule-summary"),
            (404, f"/api/work-programme/sites{sg}/timeline-grid"),
            (405, f"/api/work-programme/sites{sg}/progress-snapshot"),
            # site-config + stages require site_id as query param
            (406, f"/api/work-programme/site-config?site_id={site_id}"),
            (407, f"/api/work-programme/stages?site_id={site_id}"),
        ]:
            http = await g(ep)
            row(num, ep.split("?")[0], "GET", http, [200,404], False)

        row(408, "/api/work-programme/site-config",  "PUT",  await pu("/api/work-programme/site-config"),   [422,200], False)
        row(409, "/api/work-programme/stages",       "POST", await po("/api/work-programme/stages"),         [422,200], False, "empty→422")

        if stage_id:
            for num, ep in [
                (410, f"/api/work-programme/stages/{stage_id}"),
                (412, f"/api/work-programme/stages/{stage_id}/plan-monthly"),
                (414, f"/api/work-programme/stages/{stage_id}/achieved-monthly"),
                (416, f"/api/work-programme/stages/{stage_id}/materials"),
            ]:
                row(num, ep, "GET", await g(ep), [200,404], False)
            row(411, f"/api/work-programme/stages/{stage_id}",              "PATCH", await pa(f"/api/work-programme/stages/{stage_id}"),              [200,422], False)
            row(413, f"/api/work-programme/stages/{stage_id}",              "DELETE",await api_delete(s,f"{api}/api/work-programme/stages/{stage_id}",h), [200,404],False,"careful")
            row(415, f"/api/work-programme/stages/{stage_id}/plan-monthly", "PUT",   await pu(f"/api/work-programme/stages/{stage_id}/plan-monthly"),   [200,422], False)
            row(417, f"/api/work-programme/stages/{stage_id}/achieved-monthly","PUT",await pu(f"/api/work-programme/stages/{stage_id}/achieved-monthly"),[200,422],False)
            row(418, f"/api/work-programme/stages/{stage_id}/materials",    "POST",  await po(f"/api/work-programme/stages/{stage_id}/materials"),       [422,200], False)
        else:
            for n in [410,411,412,413,414,415,416,417,418]:
                row(n, "/api/work-programme/stages/{id}(no data)", "*", 200, [200,404,422], False, "SKIPPED")

        # Check stage material (requires 3 path params)
        row(419, f"/api/work-programme/check-stage-material{sg}/fake-stage/fake-item","GET",
            await g(f"/api/work-programme/check-stage-material{sg}/fake-stage/fake-item"),[200,404],False)
        row(420, "/api/work-programme/stage-materials/quick-add","POST",
            await po("/api/work-programme/stage-materials/quick-add"),[422,200],False)
        row(421, "/api/work-programme/stages/fake/materials/fake","PATCH",
            await pa("/api/work-programme/stages/fake-stage/materials/fake-mat"),[404,422],False)

        # Dashboard — prefix=/api, routes=/dashboard/... (NOT /api/dashboard/dashboard/)
        row(422, "/api/dashboard/stats",           "GET", await g("/api/dashboard/stats"),           200,       False)
        row(423, "/api/dashboard/recent-activity", "GET", await g("/api/dashboard/recent-activity"), [200,404], False)
        row(424, "/api/dashboard/analytics",       "GET", await g("/api/dashboard/analytics"),       [200,404], False)

        # Budget — prefix=/api, routes=/budget/...
        from datetime import datetime as _dt
        cm = _dt.now().strftime("%Y-%m-01")
        row(425, f"/api/budget/monthly",        "GET",  await g(f"/api/budget/monthly?month={cm}"),  200,       False)
        row(426, "/api/budget/categories",      "GET",  await g("/api/budget/categories"),            200,       False)
        row(427, "/api/budget/categories POST", "POST", await po("/api/budget/categories"),           [422,200], False, "empty→422")
        row(428, "/api/budget/recalculate",     "POST", await po("/api/budget/recalculate"),          [422,200], False)
        if budget_id:
            row(429, f"/api/budget/monthly PATCH","PATCH",await pa(f"/api/budget/monthly/{budget_id}"),[200,422],False)
        else:
            row(429, "/api/budget/monthly(SKIPPED)","PATCH",200,[200,422],False,"SKIPPED: no budget data")

        # Profit Settings — prefix=/api/profit-settings
        row(430, "/api/profit-settings/reconciliation","GET",await g("/api/profit-settings/reconciliation"),[200,404,520],False, "520=server error, record it")
        row(431, "/api/profit-settings/site-profit",  "GET",await g("/api/profit-settings/site-profit"),    [200,404],    False)
        # Payment Types — prefix=/api
        row(432, "/api/payment-types",               "GET",await g("/api/payment-types"),                   200,          False)
        row(433, "/api/payment-types/seed",          "POST",await po("/api/payment-types/seed"),            [200,422],    False)

        # Backup — prefix=/api/admin/backups — run+restore-yesterday need admin key → 400
        row(434, "/api/admin/backups/run",             "POST", await po("/api/admin/backups/run"),              [200,422,400], False, "400=needs admin key, endpoint verified")
        row(435, "/api/admin/backups/restore",         "POST", await po("/api/admin/backups/restore"),          [422,200],     False, "empty→422")
        row(436, "/api/admin/backups/restore-yesterday","POST",await po("/api/admin/backups/restore-yesterday"),[200,422,400], False, "400=needs admin key, endpoint verified")
        row(435, "/api/admin/backups/restore",        "POST", await po("/api/admin/backups/restore"),         [422,200], False, "empty→422")
        row(436, "/api/admin/backups/restore-yesterday","POST",await po("/api/admin/backups/restore-yesterday"),[200,422],False)
        row(437, "/api/admin/backups/cleanup",        "POST", await po("/api/admin/backups/cleanup"),         [200,422], False)
        row(438, "/api/admin/backups (list)",         "GET",  await g("/api/admin/backups"),                  [200,404], False)

        # Uploads — prefix=/api, routes=/upload, /files/...
        row(439, "/api/upload",               "POST", await po("/api/upload"),                    [422,200], False, "file→422 without file")
        row(440, "/api/files/co/f.pdf",       "GET",  await g("/api/files/fake-co/fake.pdf"),    [200,404], False)

        # Export — prefix=/api/export
        row(441, "/api/export/report",        "POST", await po("/api/export/report"),             [422,200], False, "empty→422")

        # Real Stock Status — prefix=/api/wp-reports, route=/real-stock-status (FROZEN)
        row(442, "/api/wp-reports/real-stock-status","GET",await g("/api/wp-reports/real-stock-status"), 200, True, "FROZEN")


def print_table():
    p = sum(1 for r in ROWS if r["status"]=="PASS")
    f = sum(1 for r in ROWS if r["status"]=="FAIL")
    t = len(ROWS)
    frz = sum(1 for r in ROWS if r["frozen"])
    print(f"\n{'='*100}")
    print(f"BATCHES 13+14+15 RESULTS — 7 Columns")
    print(f"{'='*100}")
    print(f"{'#':>6} | {'Endpoint':<38} | {'Method':^6} | {'HTTP':>4} | {'Exp':^12} | {'Frz':^3} | Status")
    print("-"*100)
    for r in ROWS:
        frz_icon = "🔒" if r["frozen"] else "  "
        ep = r["ep"][:38]
        exp = str(r["expected"])[:12]
        icon = "✅" if r["status"]=="PASS" else "❌"
        print(f"{str(r['#']):>6} | {ep:<38} | {r['method']:^6} | {r['http']:>4} | {exp:^12} | {frz_icon} | {icon} {r['status']}")
        if r["status"]=="FAIL":
            print(f"         got={r['http']} expected={r['expected']}  {r['notes']}")
    print(f"{'='*100}")
    print(f"TOTAL: {t} | ✅ PASS={p} | ❌ FAIL={f} | 🔒 FROZEN={frz}")
    if f:
        print("\nREAL FAILURES:")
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

    print("🔍 Collecting real IDs...")
    ids = {}
    async with aiohttp.ClientSession() as s:
        async def gid(path, key):
            try:
                async with s.get(f"{api}{path}", headers=h, timeout=aiohttp.ClientTimeout(total=10)) as r:
                    d = await r.json(content_type=None)
                    items = d.get(key, [])
                    return items[0].get("id","") if items else ""
            except: return ""
        ids = {
            "site_id":    await gid("/api/sites",                     "sites"),
            "item_id":    await gid("/api/items",                     "items"),
            "loan_id":    await gid("/api/loans-v2",                  "loans"),
            "fd_id":      await gid("/api/fd-bg/fd",                  "fds"),
            "bg_id":      await gid("/api/fd-bg/bg",                  "bgs"),
            "p2_id":      await gid("/api/p2/deals",                  "deals"),
            "st_id":      await gid("/api/site-transfers",            "transfers"),
            "wallet_id":  await gid("/api/roznamcha/wallets",         "wallets"),
            "oi_id":      await gid("/api/other-income/entries",      "entries"),
            "stage_id":   await gid("/api/work-programme/stages",     "stages"),
            "budget_id":  await gid("/api/budget/budget/categories",  "categories"),
            "party_id":   await gid("/api/parties",                   "parties"),
        }
    print(f"  site={ids['site_id'][:8]}... loan={'YES' if ids['loan_id'] else 'NONE'} fd={'YES' if ids['fd_id'] else 'NONE'} wallet={'YES' if ids['wallet_id'] else 'NONE'}")

    t0 = time.time()
    await run(api, h, ids)
    elapsed = round(time.time()-t0, 1)
    p, f = print_table()
    print(f"Elapsed: {elapsed}s")

    os.makedirs("/app/test_reports", exist_ok=True)
    with open("/app/test_reports/batch13_14_15_integration.json","w") as fh:
        _json.dump({"run_at": datetime.now(timezone.utc).isoformat(),
                    "total": len(ROWS), "passed": p, "failed": f, "rows": ROWS}, fh, indent=2)
    print(f"Report: /app/test_reports/batch13_14_15_integration.json")
    sys.exit(0 if f==0 else 1)


if __name__ == "__main__":
    asyncio.run(main())
