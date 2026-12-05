"""Checking golden rule, Phase 2 (a final Rejected entry counts nowhere): read-only answers of every report a company can open.
  snap OUT.json CODE...            every report (4 website catalogs, the money books, CA files, ledgers, owner app + its ties, Universal Report)
  twin COLL ID[,ID] OUT.json CODE  same, with those entries moved out of the company for the read and moved back (Rejected == not there)
  diff A.json B.json [MAX]         what changed: rows/keys, numbers, words
Run from /app/backend. In-process (no login); GET only, except the twin's own take-out / put-back."""
import asyncio
import io
import json
import os
import sys
import zipfile
from datetime import datetime
from zoneinfo import ZoneInfo

FY = "2026-04-01"
END = datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()
DROP = {"generated_at", "computed_at", "as_of", "request_id", "elapsed_ms", "cache", "cached", "took_ms", "duration_ms", "built_at", "generated",
        "checked_at", "job_id", "id_token", "server_time", "now", "timing", "ms", "seconds_taken", "fetched_at"}
D, R = {"date_from": FY, "date_to": END}, {"from_date": FY, "to_date": END}
BOTH = {**D, **R}
PORTAL_SITE = "S1 Site"   # ST7301 site with the most Rejected entries
READS = [
    ("audit_ca", "/audit-book", D), ("ca_master_book", "/ca-book/reports", D), ("tally_preview", "/ca-book/tally", D),
    ("bank_book", "/reports/bank-book", R), ("where_money_went", "/simple-reports/company/where-money-went", D),
    ("cashflow_simple", "/simple-reports/company/cashflow", D), ("money_summary", "/simple-reports/company/money-summary", D),
    ("insights", "/simple-reports/company/detailed-analysis", D), ("current_status_individuals", "/simple-reports/company/party-individual-aggregate", D),
    ("current_status_suppliers", "/simple-reports/company/supplier-aggregate", D), ("party_summary", "/simple-reports/people/party-summary", D),
    ("dues_book", "/dues-advance-book", D), ("site_inactive", "/site-inactive/overview", {}), ("tds_register", "/reports/tds-register", {"fy": "2026-27"}),
    ("cash_day_book", "/reports/cash-day-book", D), ("dashboard_stats", "/dashboard/stats", {}), ("dashboard_analytics", "/dashboard/analytics", D),
    ("kpi", "/kpi/pack", D), ("insights_company", "/dashboard/company-insights/insights_v1", D),
    ("outstanding_payables", "/outstanding/payables", {}), ("outstanding_receivables", "/outstanding/receivables", {}),
    ("labour_deals", "/labour-register/deals", {}), ("labour_contractors", "/labour-register/contractor-report", D),
    ("subcontracts", "/labour-register/subcontracts", {}), ("subcontract_report", "/labour-register/subcontracts/report", D),
    ("subcontract_billable", "/labour-register/subcontract-bills/billable", {}),
    # lists: a Rejected entry stays in its own list (named Rejected)
    ("list_bills", "/bills", {"page_size": 2000}), ("list_payments", "/payments", {"page_size": 2000}), ("list_challans", "/challans", {"page_size": 2000}),
    ("checking", "/checking/pending", {}),
    # P2 (Phase 7): dashboard, supplier summary, liabilities, deal list
    ("p2_dashboard", "/p2/dashboard", D), ("p2_supplier", "/p2/supplier-summary", D), ("list_p2_deals", "/p2/deals", {"limit": 2000}),
    # salary family (Phase 3): module screens + reports (lists keep Rejected, named)
    ("salary_tds_pending", "/salary-tds/pending", {}),
    ("wallet_balances", "/roznamcha-reports/wallet-balances", {}), ("wallet_transfers", "/roznamcha-reports/transfers-summary", {}),
    ("wallet_list", "/roznamcha/wallets", {}),
    ("salary_home", "/salary-v2/home-kpis", {}), ("salary_register", "/salary-v2/reports/salary-register", {}),
    ("salary_site_cost", "/salary-v2/reports/site-cost-summary", {}), ("salary_staff_ledger_summary", "/salary-v2/reports/staff-ledger-summary", {}),
    ("salary_payment_status", "/salary-v2/reports/payment-status", {}), ("salary_total", "/salary-v2/reports/total-report", {}),
    ("salary_designation", "/salary-v2/reports/designation-summary", {}), ("salary_components", "/salary-v2/reports/components-breakdown", {}),
    ("list_salary_payments", "/salary-v2/payments", {"limit": 2000}), ("list_salary_slips", "/salary-v2/slips", {"limit": 2000}),
    ("detailed_salary_payments", "/detailed-reports/salary-payments", {"limit": 2000}),
    # FD / BG (Phase 3) + other expenses
    ("other_expenses_summary", "/other-expenses/summary", D), ("fdbg_fd_summary", "/fd-bg-reports/fd-summary", D),
    ("fdbg_fd_maturity", "/fd-bg-reports/fd-maturity", D), ("fdbg_fd_ledger", "/fd-bg-reports/fd-ledger", D),
    ("fdbg_bg_summary", "/fd-bg-reports/bg-summary", D), ("fdbg_bg_charges", "/fd-bg-reports/bg-charges", D),
    ("fdbg_linked", "/fd-bg-reports/fd-bg-linked", D), ("fdbg_intent", "/fd-bg/intent-summary", {}),
    ("fdbg_card_blocks", "/fd-bg/card-blocks", {}), ("fdbg_free_fds", "/fd-bg/free-fds", {}),
    ("kpi_finance_fd", "/simple-reports/kpi-drilldown", {**D, "type": "finance_fd"}),
    ("kpi_finance_bg", "/simple-reports/kpi-drilldown", {**D, "type": "finance_bg"}),
    ("list_fd", "/fd-bg/fd", {}), ("list_bg", "/fd-bg/bg", {}),
    # site transfers (Phase 3)
    ("list_transfers", "/site-transfers", {"limit": 100}), ("inventory_dashboard", "/inventory/dashboard", {}),
    ("real_stock_status", "/wp-reports/real-stock-status", D),
    # stock counts (Phase 3): stock on hand, valuation, movement, approval queue; the count list keeps Rejected (named)
    ("inventory_stock", "/inventory/stock", {}), ("inventory_valuation", "/inventory/reports/valuation", {}),
    ("inventory_movement", "/inventory/reports/movement", D), ("approval_workflow", "/reports/operations/approval-workflow", {}),
    ("list_stock_counts", "/stock-count/sessions", {}),
    # labour register (Phase 3): the register list keeps Rejected (named); month contractor report, site cards with theka progress
    ("labour_entries", "/labour-register/entries", {}), ("labour_contractor_month", "/labour-register/contractor-report", {"month": "2026-12"}),
    *[(f"transfer_acc_{n}", f"/site-transfers/accounting/{n}", D) for n in ("income-from-transfers", "cost-from-transfers", "transfer-summary", "valuation-report")],
    *[(f"transfer_kpi_{n}", f"/site-transfer-kpi/{n}", D) for n in ("1-summary", "2-site-volume", "3-item-register", "4-income", "5-cost", "6-valuation-impact")],
]
CATALOGS = (("/reports", "/reports/catalog"), ("/simple-reports", "/simple-reports/catalog"),
            ("/expense-reports", "/expense-reports/catalog"), ("/inventory-reports", "/inventory-reports/catalog"), ("/p2-reports", "/p2-reports/catalog"))


def clean(value, parent=""):
    if isinstance(value, dict):
        return {k: clean(v, k) for k, v in sorted(value.items()) if k not in DROP and not (parent == "meta" and k in ("ref", "perf_ms"))}
    if isinstance(value, list):
        return [clean(v) for v in value]
    return value


def endpoints(data):
    out = []

    def walk(x):
        if isinstance(x, dict):
            if isinstance(x.get("endpoint"), str):
                out.append(x["endpoint"])
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(data)
    return sorted(set(out))


def xlsx_cells(content):
    from openpyxl import load_workbook
    try:
        book = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    except Exception as error:   # noqa: BLE001
        return {"error": type(error).__name__}
    return {ws.title: [list(r) for r in ws.iter_rows(values_only=True)] for ws in book.worksheets}


def zip_texts(content):
    try:
        z = zipfile.ZipFile(io.BytesIO(content))
    except Exception as error:   # noqa: BLE001
        return {"error": type(error).__name__}
    return {n: z.read(n).decode("utf-8", "replace").splitlines() for n in sorted(z.namelist())}


async def company(client, code):
    from auth import create_access_token
    from deps import raw_db
    c = await raw_db.companies.find_one({"code": code}, {"_id": 0, "id": 1})
    owner = await raw_db.users.find_one({"company_id": c["id"], "is_owner": True}, {"_id": 0})
    h = {"Authorization": "Bearer " + create_access_token({"user_id": owner["id"], "company_id": c["id"], "pv": owner.get("pin_version", 0)})}

    async def get(path, params):
        r = await client.get("/api" + path, headers=h, params=params)
        try:
            return r.json() if r.status_code == 200 else {"status": r.status_code}
        except ValueError:
            return {"bytes": len(r.content)}

    if os.environ.get("RJ_ONLY") == "portal":
        return clean({**await kpi_reads(get), **await portal_reads(get, c["id"])})
    out = {name: await get(path, params) for name, path, params in READS}
    out.update(await kpi_reads(get))
    out.update(await portal_reads(get, c["id"]))
    for prefix, catalog in CATALOGS:
        for ep in endpoints(await get(catalog, {})):
            out[f"cat{prefix}{ep}"] = await get(prefix + ep, BOTH)
    for spec in [r for g in (await get("/owner-app/v1/catalog", {})).get("groups", []) for r in g["reports"]]:
        if not spec.get("level_of"):
            out[f"app/{spec['id']}"] = await get(f"/owner-app/v1/reports/{spec['id']}", {})
    out["app_ties"] = await get("/owner-app/v1/check", {})
    parties = await raw_db.parties.find({"company_id": c["id"]}, {"_id": 0, "id": 1}).sort("id", 1).to_list(400)
    out["ledgers"] = {p["id"]: await get(f"/ledgers/{p['id']}", {"to_date": END, "page_size": 10000}) for p in parties}
    out["settlements"] = {p["id"]: await get(f"/supplier-settlements/{p['id']}", {}) for p in parties}
    staff = await raw_db.salary_staff.find({"company_id": c["id"]}, {"_id": 0, "id": 1}).sort("id", 1).to_list(200)
    out["salary_ledgers"] = {s["id"]: await get(f"/salary-v2/ledger/{s['id']}", {}) for s in staff}
    out["universal"] = await universal(owner)
    if code == "ST7301":
        out["file_ca_excel"] = xlsx_cells((await client.get("/api/ca-book/files/excel", headers=h, params=D)).content)
        out["file_tally"] = zip_texts((await client.get("/api/ca-book/tally/file", headers=h, params=D)).content)
        out["file_audit_export"] = await get("/audit-book/export", D)
    return clean(out)


async def kpi_reads(get):
    from routers.kpi_drilldown import HANDLERS
    return {f"kpi_dd/{t}": await get("/simple-reports/kpi-drilldown", {**D, "type": t}) for t in sorted(HANDLERS)}


async def portal_reads(get, cid):
    """The 14 client-portal reports, read the way the portal reads them (owner-app pipeline, own site only) for the site with most Rejected."""
    from client_portal import ready
    from deps import raw_db
    from owner_app import registry
    site = await raw_db.sites.find_one({"company_id": cid, "name": PORTAL_SITE}, {"_id": 0, "id": 1})
    if not site:
        return {}
    party = await raw_db.payments.find_one({"company_id": {"$in": [cid, f"twin-hold:{cid}"]}, "site_id": site["id"], "checked_status": "rejected", "party_id": {"$nin": [None, ""]}},
                                           {"_id": 0, "party_id": 1}, sort=[("id", 1)])
    out = {}
    for rid in [*ready.READY, "dues-advance-book.party"]:
        keys = {f["key"] for f in registry.REPORTS[rid]["filters"]}
        q = {k: v for k, v in D.items() if k in keys}
        q.update({k: site["id"] for k in ("sites", "site") if k in keys})
        if "party" in keys and party:
            q["party"] = party["party_id"]
        out[f"portal/{rid}"] = await get(f"/owner-app/v1/reports/{rid}", q)
    return out


async def universal(owner):
    from universal_book import book
    from universal_book.filters import BookState
    try:
        return await book.build(owner, BookState(date_from=FY, date_to=END))
    except Exception as error:   # noqa: BLE001
        return {"error": f"{type(error).__name__}: {error}"}


async def snap(path, codes):
    sys.path.insert(0, os.getcwd())
    import httpx
    import server  # noqa: F401
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=900)
    data = {code: await company(client, code) for code in codes}
    await client.aclose()
    json.dump(data, open(path, "w"), sort_keys=True, default=str)
    print("saved", path, "reads", sum(len(v) for v in data.values()))


async def twin(coll, ids, path, code):
    """Move the entries out of their company for the read only (nothing is deleted); they come back exactly, even when the read fails.
    Several collections: COLL "p2_receipts:ID,ID+p2_deals:ID" (ids argument then ignored)."""
    sys.path.insert(0, os.getcwd())
    import server  # noqa: F401
    from deps import raw_db
    specs = [(c, i.split(",")) for c, i in (part.split(":", 1) for part in coll.split("+"))] if ":" in coll else [(coll, ids)]
    held = []
    try:
        for name, wanted in specs:
            docs = await raw_db[name].find({"id": {"$in": wanted}}, {"_id": 1, "company_id": 1}).to_list(None)
            assert len(docs) == len(wanted) and len({d["company_id"] for d in docs}) == 1, f"{name}: found {len(docs)} of {len(wanted)}"
            cid = docs[0]["company_id"]
            json.dump([{**d, "_id": str(d["_id"])} for d in docs], open(f"/root/twin_{name}.json", "w"))
            await raw_db[name].update_many({"id": {"$in": wanted}, "company_id": cid}, {"$set": {"company_id": f"twin-hold:{cid}"}})
            held.append((name, wanted, cid))
        await snap(path, [code])
    finally:
        for name, wanted, cid in held:
            back = await raw_db[name].update_many({"id": {"$in": wanted}, "company_id": f"twin-hold:{cid}"}, {"$set": {"company_id": cid}})
            print("put back", back.modified_count, "of", len(wanted), name)


NOISE = ("audit-trail", "/activity", "perf_ms", "audit_log")   # the snapshot's own file downloads write history lines


def key(x):
    return json.dumps(x, sort_keys=True, default=str)


def walk(a, b, where, out):
    if any(n in where for n in NOISE):
        return
    if isinstance(a, dict) and isinstance(b, dict):
        if set(a) != set(b):
            out["shape"].append((where, sorted(set(a) ^ set(b))[:6]))
        for k in sorted(set(a) & set(b)):
            walk(a[k], b[k], where + "/" + str(k), out)
    elif isinstance(a, list) and isinstance(b, list):
        if sorted(map(key, a)) == sorted(map(key, b)):
            return   # same rows, maybe another order (equal sort keys)
        if len(a) == len(b) and all(not isinstance(x, (dict, list)) for x in a + b):
            for i, (x, y) in enumerate(zip(a, b)):
                walk(x, y, f"{where}[{i}]", out)
            return
        ka, kb = {key(x): x for x in a}, {key(x): x for x in b}
        gone, came = [ka[k] for k in ka if k not in kb], [kb[k] for k in kb if k not in ka]
        if len(gone) == len(came) == 1 and isinstance(gone[0], dict):
            walk(gone[0], came[0], f"{where}[~]", out)   # one row changed: show its fields
            return
        out["rows"].append((where, len(a), len(b), [key(x)[:220] for x in gone[:3]], [key(x)[:220] for x in came[:3]]))
    elif isinstance(a, str) and isinstance(b, str):
        if a != b:
            out["words"].setdefault((a, b), []).append(where)
    elif a != b:
        out["numbers"].append((where, a, b))


def diff(pa, pb, most=40):
    a, b = json.load(open(pa)), json.load(open(pb))
    out = {"shape": [], "numbers": [], "words": {}, "rows": []}
    walk(a, b, "", out)
    print("row sets different:", len(out["rows"]))
    for where, na, nb, gone, came in out["rows"][:most]:
        print(f"   {where}  rows {na} -> {nb}\n      only before: {gone}\n      only after:  {came}")
    print("rows/keys different:", len(out["shape"]))
    for s in out["shape"][:most]:
        print("  ", s)
    print("numbers different:", len(out["numbers"]))
    for s in out["numbers"][:most]:
        print("  ", s)
    print("word changes:", len(out["words"]))
    for (old, new), places in sorted(out["words"].items(), key=lambda x: -len(x[1]))[:most]:
        print(f"  {len(places):5d}  {old[:100]!r} -> {new[:100]!r}   e.g. {places[0][:110]}")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "snap":
        asyncio.run(snap(sys.argv[2], sys.argv[3:] or ["ST7301"]))
    elif cmd == "twin":
        asyncio.run(twin(sys.argv[2], sys.argv[3].split(","), sys.argv[4], sys.argv[5]))   # multi: twin "c:i,i+c2:i" - OUT CODE
    else:
        diff(sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 40)
