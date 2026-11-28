"""Pocket A2 (2026-11-28): full answers of every screen/file the Individual TDS rename touched, read with one code copy.
Run once with the Phase-1 code (cd /tmp/base/backend) and once with today's code (cd /app/backend) on the same data, then
compare with p21_full_compare.py diff A.json B.json: every number, key and row must be the same; only words may differ.
Reads only (GET). Excel/PDF/Tally files are downloaded for ST7301 only (each download writes one history line there).
Usage: python /app/backend/tests/tools/p21_full_compare.py snap OUT.json | diff A.json B.json"""
import asyncio
import io
import json
import os
import sys
import zipfile

FY, END = "2026-04-01", "2026-11-28"
CODES = ("ST7301", "FU1750", "WA2606", "NI0901", "JO2026")
DROP = {"generated_at", "computed_at", "as_of", "request_id", "elapsed_ms", "cache", "cached", "took_ms", "duration_ms", "built_at", "generated"}
D, R = {"date_from": FY, "date_to": END}, {"from_date": FY, "to_date": END}
READS = [
    ("audit_ca", "/audit-book", D), ("ca_master_book", "/ca-book/reports", D), ("tally_preview", "/ca-book/tally", D),
    ("bank_book", "/reports/bank-book", R), ("tax_report", "/reports/financial/tax-summary", R),
    ("outstanding_payables", "/reports/financial/outstanding-payables", R), ("outstanding_receivables", "/reports/financial/outstanding-receivables", R),
    ("cash_flow", "/reports/financial/cash-flow", R), ("profitability", "/reports/financial/profitability", R),
    ("compliance", "/reports/operations/compliance-checklist", R), ("data_quality", "/reports/operations/data-quality", R),
    ("audit_trail", "/reports/operations/audit-trail", {**R, "period": "custom"}),
    ("where_money_went", "/simple-reports/company/where-money-went", D), ("cashflow_simple", "/simple-reports/company/cashflow", D),
    ("money_summary", "/simple-reports/company/money-summary", D), ("insights", "/simple-reports/company/detailed-analysis", D),
    ("current_status_individuals", "/simple-reports/company/party-individual-aggregate", D),
    ("current_status_suppliers", "/simple-reports/company/supplier-aggregate", D), ("party_summary", "/simple-reports/people/party-summary", D),
    ("dues_book", "/dues-advance-book", D), ("site_inactive", "/site-inactive/overview", {}),
    ("payments", "/payments", {"page_size": 2000}), ("bills", "/bills", {"page_size": 2000}), ("checking", "/checking/pending", {}),
]


def clean(value):
    if isinstance(value, dict):
        return {k: clean(v) for k, v in sorted(value.items()) if k not in DROP}
    if isinstance(value, list):
        return [clean(v) for v in value]
    return value


def xlsx_cells(content):
    from openpyxl import load_workbook
    book = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    return {ws.title: [list(r) for r in ws.iter_rows(values_only=True)] for ws in book.worksheets}


def zip_texts(content):
    z = zipfile.ZipFile(io.BytesIO(content))
    return {n: z.read(n).decode("utf-8", "replace").splitlines() for n in sorted(z.namelist())}


async def company(client, code):
    from auth import create_access_token
    from deps import raw_db
    c = await raw_db.companies.find_one({"code": code}, {"_id": 0, "id": 1})
    owner = await raw_db.users.find_one({"company_id": c["id"], "is_owner": True}, {"_id": 0})
    h = {"Authorization": "Bearer " + create_access_token({"user_id": owner["id"], "company_id": c["id"], "pv": owner.get("pin_version", 0)})}

    async def get(path, params):
        r = await client.get("/api" + path, headers=h, params=params)
        return r

    out = {}
    for name, path, params in READS:
        r = await get(path, params)
        out[name] = r.json() if r.status_code == 200 else {"status": r.status_code}
    sites = await raw_db.sites.find({"company_id": c["id"]}, {"_id": 0, "id": 1}).sort("id", 1).to_list(40)
    out["site_precheck"] = {s["id"]: (await get(f"/site-inactive/{s['id']}/precheck", {})).json() for s in sites[:15]}
    parties = await raw_db.parties.find({"company_id": c["id"]}, {"_id": 0, "id": 1}).sort("id", 1).to_list(400)
    out["ledgers"] = {p["id"]: (await get(f"/ledgers/{p['id']}", {"to_date": END, "page_size": 10000})).json() for p in parties}
    tds_pay = await raw_db.payments.find({"company_id": c["id"], "payment_kind": {"$in": ["payment_tds", "tds_only"]}}, {"_id": 0, "id": 1}).sort("id", 1).to_list(60)
    out["payment_pages"] = {p["id"]: (await get(f"/payments/{p['id']}", {})).json() for p in tds_pay}
    tds_bills = await raw_db.bills.find({"company_id": c["id"], "withholding_amount": {"$gt": 0}}, {"_id": 0, "id": 1}).sort("id", 1).to_list(60)
    out["bill_pages"] = {b["id"]: (await get(f"/bills/{b['id']}", {})).json() for b in tds_bills}
    if code == "ST7301":
        out["file_ca_excel"] = xlsx_cells((await get("/ca-book/files/excel", D)).content)
        out["file_tally"] = zip_texts((await get("/ca-book/tally/file", D)).content)
        out["file_audit_export"] = (await get("/audit-book/export", D)).json()
    return clean(out)


async def snap(path):
    sys.path.insert(0, os.getcwd())
    import httpx
    import server
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=600)
    data = {code: await company(client, code) for code in CODES}
    await client.aclose()
    json.dump(data, open(path, "w"), sort_keys=True, default=str)
    print("saved", path)


def walk(a, b, where, out):
    if isinstance(a, dict) and isinstance(b, dict):
        if set(a) != set(b):
            out["shape"].append((where, sorted(set(a) ^ set(b))[:6]))
        for k in set(a) & set(b):
            walk(a[k], b[k], where + "/" + str(k), out)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            out["shape"].append((where, f"rows {len(a)} -> {len(b)}"))
        for i, (x, y) in enumerate(zip(a, b)):
            walk(x, y, f"{where}[{i}]", out)
    elif isinstance(a, str) and isinstance(b, str):
        if a != b:
            out["words"].setdefault((a, b), []).append(where)
    elif a != b:
        out["numbers"].append((where, a, b))


def diff(pa, pb):
    a, b = json.load(open(pa)), json.load(open(pb))
    out = {"shape": [], "numbers": [], "words": {}}
    walk(a, b, "", out)
    print("rows/keys different:", len(out["shape"]))
    for s in out["shape"][:20]:
        print("  ", s)
    print("numbers different:", len(out["numbers"]))
    for s in out["numbers"][:20]:
        print("  ", s)
    print("word changes (old -> new, how many places):", len(out["words"]))
    for (old, new), places in sorted(out["words"].items(), key=lambda x: -len(x[1])):
        print(f"  {len(places):5d}  {old[:110]!r}\n         -> {new[:110]!r}   e.g. {places[0][:90]}")


if __name__ == "__main__":
    if sys.argv[1] == "same":
        pass
    elif sys.argv[1] == "snap":
        asyncio.run(snap(sys.argv[2]))
    else:
        diff(sys.argv[2], sys.argv[3])


SAME_MEANING = [("Individual TDS", "TDS"), ("Govt TDS", "TDS"), ("TDS / tax deposited", "TDS deposited"), ("TDS Remittances", "TDS deposits"),
                ("Tax withheld", "TDS withheld"), ("TDS by govt (26AS)", "TDS (26AS)"), ("TDS deducted by govt on receipts", "TDS deducted on our receipts"),
                ("TDS deduction", "TDS deduction"), ("an TDS", "a TDS")]


def canon(value):
    if isinstance(value, str):
        for old, new in SAME_MEANING:
            value = value.replace(old, new)
        return value
    if isinstance(value, dict):
        return {canon(k): canon(v) for k, v in value.items()}
    if isinstance(value, list):
        return [canon(v) for v in value]
    return value


def walk_any_order(a, b, where, out):
    if isinstance(a, list) and isinstance(b, list) and a != b and len(a) == len(b):
        key = lambda v: json.dumps(v, sort_keys=True, default=str)
        if sorted(a, key=key) == sorted(b, key=key):
            out["order_only"].append(where)
            return
    if isinstance(a, dict) and isinstance(b, dict):
        if set(a) != set(b):
            out["shape"].append((where, sorted(set(a) ^ set(b))[:6]))
        for k in sorted(set(a) & set(b)):
            walk_any_order(a[k], b[k], where + "/" + str(k), out)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            out["shape"].append((where, f"rows {len(a)} -> {len(b)}"))
        for i, (x, y) in enumerate(zip(a, b)):
            walk_any_order(x, y, f"{where}[{i}]", out)
    elif a != b:
        out["left"].append((where, a, b))


def same_meaning(pa, pb):
    a, b = canon(json.load(open(pa))), canon(json.load(open(pb)))
    out = {"shape": [], "left": [], "order_only": []}
    walk_any_order(a, b, "", out)
    print("after reading the new words as the old ones:")
    print("  rows/keys different:", len(out["shape"]), out["shape"][:10])
    print("  values different:", len(out["left"]))
    for s in out["left"][:40]:
        print("    ", str(s)[:300])
    print("  lists with the same rows in another order:", len(out["order_only"]), out["order_only"][:10])


if __name__ == "__main__" and sys.argv[1] == "same":
    same_meaning(sys.argv[2], sys.argv[3])
