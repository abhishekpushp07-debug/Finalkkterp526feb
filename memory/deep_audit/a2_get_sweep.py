"""Deep Audit A2 (read-only): call every GET route once as the ST7301 owner, in-process, with real ST7301 ids.
Records status, time, size, response shape and red flags. Nothing is saved by the audit itself (GETs only).
Usage: cd /app/backend && python /app/memory/deep_audit/a2_get_sweep.py"""
import asyncio
import json
import math
import os
import re
import sys
import time

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")

INV = "/app/memory/deep_audit/a1_inventory.json"
OUT = "/app/memory/deep_audit/a2_get_sweep.json"
COMPANY_CODE = "ST7301"
SKIP = ("/api/cron", "/api/webhook")   # platform-only entry points, read by code instead

ID_FROM = {  # path/query parameter -> collection holding a real ST7301 record
    "site_id": "sites", "party_id": "parties", "supplier_id": "parties", "staff_party_id": "parties", "loan_id": "loans_v2",
    "item_id": "items", "item": "items", "stage_id": "wp_stage", "bill_id": "bills", "backup_id": "backup_records",
    "receipt_id": "govt_receipts", "wallet_id": "roznamcha_wallets", "bg_id": "bg_master", "staff_id": "salary_staff",
    "file_id": "uploaded_files", "ticket_id": "ceo_support_tickets", "challan_id": "challans", "payment_id": "payments",
    "expense_id": "expenses", "advance_id": "staff_advances", "transaction_id": "stock_transactions",
    "transfer_id": "site_transfers_v2", "deal_id": "p2_deals", "fd_id": "fd_master", "slip_id": "salary_slips",
    "command_id": "business_commands", "job_id": "export_jobs", "bank_account_id": "bank_accounts",
    "event_id": "site_status_events", "run_id": "statement_runs", "entry_id": "expenses", "record_id": "payments",
}
FIXED = {"date_from": "2026-04-01", "date_to": "2026-11-29", "from_date": "2026-04-01", "to_date": "2026-11-29",
         "month": "2026-11", "day": "2026-11-28", "fy": "2026-27", "module": "payments", "q": "TEST", "fmt": "xlsx",
         "kind": "payment", "report_type": "summary", "type": "payment", "root": "root", "entity_id": "TEST-AUDIT-none"}
LEAK = re.compile(r"Traceback|File \"/|/app/backend|pymongo|motor\.|ObjectId\(|KeyError|TypeError|AttributeError|ValueError|NoneType|bson\.|Exception:", re.I)


def shape(v, depth=0):
    if depth > 3:
        return "…"
    if isinstance(v, dict):
        return {k: shape(x, depth + 1) for k, x in list(v.items())[:40]}
    if isinstance(v, list):
        return [shape(v[0], depth + 1), len(v)] if v else []
    if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
        return "NaN/Inf"
    return type(v).__name__


def flags_of(status, text, data, ms):
    f = []
    if status >= 500:
        f.append("5xx")
    if LEAK.search(text[:4000]) and status >= 400:
        f.append("error_leaks_internals")
    if '"_id"' in text[:200000]:
        f.append("mongo__id_in_response")
    if re.search(r"\bNaN\b|\bInfinity\b", text[:200000]):
        f.append("nan_in_json")
    if status == 200 and isinstance(data, dict) and (data.get("error") or data.get("success") is False or data.get("ok") is False):
        f.append("200_with_error_body")
    if ms > 5000:
        f.append("slow_over_5s")
    if status in (401, 403):
        f.append(f"denied_{status}")
    return f


async def samples(raw_db, cid):
    out = {}
    for name, coll in ID_FROM.items():
        doc = await raw_db[coll].find_one({"company_id": cid}, {"_id": 0, "id": 1}, sort=[("created_at", -1)])
        out[name] = (doc or {}).get("id") or "TEST-AUDIT-none"
    return out


async def main():
    import httpx
    import server
    from auth import create_access_token
    from deps import raw_db
    inv = json.load(open(INV))
    c = await raw_db.companies.find_one({"code": COMPANY_CODE}, {"_id": 0, "id": 1})
    cid = c["id"]
    owner = await raw_db.users.find_one({"company_id": cid, "is_owner": True}, {"_id": 0})
    h = {"Authorization": "Bearer " + create_access_token({"user_id": owner["id"], "company_id": cid, "pv": owner.get("pin_version", 0)})}
    ids = await samples(raw_db, cid)
    ids.update({"company_id": cid, "user_id": owner["id"]})
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=120)
    rows = []
    for r in inv["routes"]:
        if r["method"] != "GET" or r["path"].startswith(SKIP):
            continue
        path = r["path"]
        for p in r["path_params"]:
            path = re.sub(r"\{" + p + r"(:path)?\}", str(ids.get(p) or FIXED.get(p) or "TEST-AUDIT-none"), path)
        params = {q["name"]: ids.get(q["name"]) or FIXED.get(q["name"]) or "TEST-AUDIT" for q in r["query"] if q["required"]}
        t = time.perf_counter()
        try:
            resp = await client.get(path, headers=h, params=params)
            ms = round((time.perf_counter() - t) * 1000)
            ctype = resp.headers.get("content-type", "")
            text = resp.text if ("json" in ctype or "text" in ctype) else ""
            data = None
            if "json" in ctype:
                try:
                    data = resp.json()
                except ValueError:
                    data = "INVALID_JSON"
            row = {"key": r["key"], "url": path, "params": params, "status": resp.status_code, "ms": ms, "bytes": len(resp.content),
                   "ctype": ctype.split(";")[0], "flags": flags_of(resp.status_code, text, data, ms),
                   "shape": shape(data) if data is not None and resp.status_code == 200 else None,
                   "error": (text[:400] if resp.status_code >= 400 else None)}
        except Exception as e:  # the app itself raised (no response) — the strongest finding
            row = {"key": r["key"], "url": path, "params": params, "status": "EXC", "ms": round((time.perf_counter() - t) * 1000),
                   "flags": ["unhandled_exception"], "error": f"{type(e).__name__}: {str(e)[:300]}"}
        rows.append(row)
    await client.aclose()
    json.dump({"ids": ids, "rows": rows}, open(OUT, "w"), indent=1, default=str)
    from collections import Counter
    print("GET routes called", len(rows))
    print("status", Counter(str(x["status"]) for x in rows).most_common())
    print("flags", Counter(f for x in rows for f in x["flags"]).most_common())


if __name__ == "__main__":
    asyncio.run(main())
