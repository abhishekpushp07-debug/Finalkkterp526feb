"""Phase 12 probe: signed in as company A (DA2698 owner), call every GET route with company B's (ST7301) ids in the path
and in the common filters; no response may carry company B's names, numbers or company id. Read-only (GET only)."""
import asyncio
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import zipfile

import httpx
from dotenv import load_dotenv
from pymongo import MongoClient

sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import login_session  # noqa: E402

load_dotenv("/app/backend/.env")
BASE = "http://localhost:8001"
B_CID = "c3e85d16-fede-4ce2-ab36-468fde877400"
A_CID = "9065a9be-fcc1-417b-be9a-b9b477204eb9"
OUT = "/root/sal/p12/cross_company.json"
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]

PARAM_SOURCE = {
    "site_id": "sites", "party_id": "parties", "loan_id": "loans_v2", "entry_id": "bills", "client_id": "client_companies",
    "item_id": "items", "bill_id": "bills", "receipt_id": "govt_receipts", "transfer_id": "site_transfers_v2",
    "wallet_id": "roznamcha_wallets", "bg_id": "bg_master", "fd_id": "fd_master", "staff_id": "salary_staff",
    "slip_id": "salary_slips", "theka_id": "subcontracts", "challan_id": "challans", "payment_id": "payments",
    "expense_id": "roznamcha_expenses", "advance_id": "staff_advances", "transaction_id": "stock_transactions",
    "session_id": "stock_counts", "deal_id": "p2_deals", "staff_party_id": "parties", "user_id": "users",
    "backup_id": "backup_records", "job_id": "universal_book_jobs", "file_id": "uploaded_files",
    "command_id": "business_commands", "event_id": "govt_receipt_events", "entity_id": "bills", "stage_id": "wp_stage",
    "bank_account_id": "bank_accounts", "account_id": "bank_accounts",
}
FIXED = {"module": "bills", "fmt": "xlsx", "month": "2026-11", "key": "bills", "kind": "summary", "variant": "original",
         "company_id": B_CID, "section": "finance", "report_slug": "bills", "report_name": "summary", "report_id": "bank-book",
         "filename": "probe.pdf", "pack_id": "probe", "book_id": "probe", "group_id": "probe", "ticket_id": "probe", "run_id": "probe"}
QUERY_KEYS = ("site_id", "site_ids", "party_id", "bank_account_id", "staff_id", "loan_id", "item_id", "client_id", "wallet_id")


def one_id(coll):
    doc = db[coll].find_one({"company_id": B_CID, "id": {"$type": "string"}}, {"_id": 0, "id": 1}, sort=[("created_at", -1)])
    return doc["id"] if doc else "probe-missing"


def canaries():
    words = set()
    company = db.companies.find_one({"id": B_CID}, {"_id": 0, "name": 1, "code": 1})
    words.update([company["name"], company["code"]])
    for coll, field in (("sites", "name"), ("parties", "name"), ("salary_staff", "name"), ("bank_accounts", "account_number"),
                        ("bills", "bill_number"), ("payments", "payment_number"), ("p2_deals", "deal_number"), ("users", "name")):
        for doc in db[coll].find({"company_id": B_CID}, {"_id": 0, field: 1}).limit(300):
            if isinstance(doc.get(field), str):
                words.add(doc[field].strip())
    own = json.dumps([list(db[c].find({"company_id": A_CID}, {"_id": 0})) for c in ("sites", "parties", "items", "users", "bank_accounts", "bills", "payments")], default=str)
    keep = (w for w in words if w not in own and ((len(w) >= 6 and not w.isdigit()) or (w.isdigit() and len(w) >= 9)))
    return sorted(keep) + [B_CID]


def text_of(r):
    kind = r.headers.get("content-type", "")
    body = r.content
    if body[:2] == b"PK":
        try:
            with zipfile.ZipFile(io.BytesIO(body)) as z:
                return " ".join(z.read(n).decode("utf-8", "ignore") for n in z.namelist() if n.endswith((".xml", ".csv", ".json", ".txt", ".md", ".html")))
        except zipfile.BadZipFile:
            return ""
    if body[:4] == b"%PDF":
        with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
            f.write(body); f.flush()
            return subprocess.run(["pdftotext", f.name, "-"], capture_output=True, text=True, timeout=60).stdout
    return r.text if ("json" in kind or "text" in kind or "csv" in kind or not kind) else ""


async def main():
    token = login_session("DA2698", "9313144262").headers["Authorization"]
    policies = json.load(open("/root/sal/p12/live_policies.json"))
    ids = {name: one_id(coll) for name, coll in PARAM_SOURCE.items()}
    words = canaries()
    pattern = re.compile("|".join(re.escape(w) for w in sorted(words, key=len, reverse=True)))
    routes = [k.split(" ", 1)[1] for k, v in policies.items() if k.startswith("GET ") and v["kind"] in ("business", "self")]
    query = {k: ids.get(k if k != "site_ids" else "site_id") for k in QUERY_KEYS}
    query.update({"from_date": "2026-04-01", "to_date": "2026-12-05", "date_from": "2026-04-01", "date_to": "2026-12-05"})
    sem = asyncio.Semaphore(6)
    report = {"routes": len(routes), "canaries": len(words), "status": {}, "hits": [], "errors": []}

    async def call(client, path, with_query):
        url = BASE + re.sub(r"\{([^}]+)\}", lambda m: ids.get(m.group(1)) or FIXED.get(m.group(1), "probe"), path)
        async with sem:
            try:
                r = await client.get(url, params=query if with_query else None, headers={"Authorization": token})
            except Exception as exc:  # timeouts are recorded, never hidden
                report["errors"].append({"path": path, "q": with_query, "error": type(exc).__name__})
                return
        report["status"][str(r.status_code)] = report["status"].get(str(r.status_code), 0) + 1
        if r.status_code >= 500:
            report["errors"].append({"path": path, "q": with_query, "status": r.status_code, "body": r.text[:200]})
        found = sorted(set(pattern.findall(text_of(r))))
        if found:
            report["hits"].append({"path": path, "q": with_query, "status": r.status_code, "found": found[:8]})

    async with httpx.AsyncClient(timeout=90) as client:
        for with_query in (False, True):
            await asyncio.gather(*(call(client, p, with_query) for p in routes))
    json.dump(report, open(OUT, "w"), indent=1)
    print(json.dumps({k: report[k] for k in ("routes", "canaries", "status")}), "hits", len(report["hits"]), "errors", len(report["errors"]))


if __name__ == "__main__":
    asyncio.run(main())
