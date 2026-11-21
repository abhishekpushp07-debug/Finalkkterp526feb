"""Step 11 database audit (read-only): tenancy, dangling references, duplicate ids/numbers, index cover."""
import json, os, re, sys
from collections import defaultdict, Counter
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]

REFS = {"party_id": "parties", "supplier_id": "parties", "supplier_party_id": "parties", "site_id": "sites",
        "from_site_id": "sites", "to_site_id": "sites", "item_id": "items", "bank_account_id": "bank_accounts",
        "project_id": "projects", "staff_id": "salary_staff", "wallet_id": "roznamcha_wallets", "loan_id": "loans_v2",
        "bill_id": "bills", "challan_id": "challans", "deal_id": "p2_deals", "unit_id": "units", "category_id": "item_categories"}
NUMBER_FIELDS = ["challan_no", "challan_number", "bill_no", "bill_number", "payment_no", "payment_number", "voucher_no",
                 "receipt_no", "expense_no", "transfer_no", "grn_no", "deal_no"]
SKIP = {"audit_logs", "business_commands", "permissions", "system.profile", "business_read_versions", "ci_runs",
        "verification_audit", "global_audit", "budget_audit", "ceo_audit_logs", "master_audit_trails"}
SOFT = {"deleted", "cancelled", "void", "reversed", "removed"}


def walk(doc, path=""):
    if isinstance(doc, dict):
        for k, v in doc.items():
            yield from walk(v, f"{path}.{k}" if path else k)
    elif isinstance(doc, list):
        for v in doc:
            yield from walk(v, path)
    else:
        yield path, doc


companies = {c["id"] for c in db.companies.find({}, {"id": 1})}
ids = defaultdict(dict)
for coll in set(REFS.values()):
    for d in db[coll].find({}, {"id": 1, "company_id": 1}):
        if d.get("id"):
            ids[coll][d["id"]] = d.get("company_id")
report = {"tenancy": {}, "dangling": defaultdict(Counter), "dangling_examples": {}, "cross_company": defaultdict(Counter),
          "dup_ids": {}, "dup_numbers": {}, "no_id_index": [], "counts": {}}
for coll in sorted(db.list_collection_names()):
    if coll in SKIP or coll.startswith("system."):
        continue
    n = db[coll].estimated_document_count()
    report["counts"][coll] = n
    if not n:
        continue
    idx = db[coll].index_information()
    first_keys = [list(v["key"])[0][0] for v in idx.values()]
    sample = db[coll].find_one({}, {"_id": 0})
    if "id" in (sample or {}) and not any(list(v["key"])[0][0] == "id" or [k for k, _ in v["key"]][:2] == ["company_id", "id"] for v in idx.values()):
        report["no_id_index"].append(coll)
    missing_cid = db[coll].count_documents({"company_id": {"$exists": False}})
    orphan_cid = db[coll].count_documents({"company_id": {"$exists": True, "$nin": list(companies) + ["__catalog__", "sitepe-platform", None]}})
    if missing_cid or orphan_cid:
        report["tenancy"][coll] = {"missing_company_id": missing_cid, "unknown_company": orphan_cid, "total": n}
    seen_ids, dup = Counter(), 0
    numbers = defaultdict(Counter)
    for d in db[coll].find({}, {"_id": 0}):
        if d.get("id"):
            seen_ids[d["id"]] += 1
        status = str(d.get("status", "")).lower()
        live = status not in SOFT and not d.get("is_deleted") and not d.get("deleted_at")
        for f in NUMBER_FIELDS:
            if live and d.get(f) not in (None, ""):
                numbers[f][(d.get("company_id"), d[f])] += 1
        cid = d.get("company_id")
        for path, val in walk(d):
            leaf = path.split(".")[-1]
            target = REFS.get(leaf)
            if not target or not isinstance(val, str) or not val or coll == target:
                continue
            if val not in ids[target]:
                report["dangling"][coll][f"{path}->{target}"] += 1
                report["dangling_examples"].setdefault(f"{coll}.{path}", {"id": d.get("id"), "value": val})
            elif cid and ids[target][val] and ids[target][val] != cid:
                report["cross_company"][coll][f"{path}->{target}"] += 1
    dups = {k: v for k, v in seen_ids.items() if v > 1}
    if dups:
        report["dup_ids"][coll] = len(dups)
    for f, c in numbers.items():
        dn = [f"{k[1]}x{v}" for k, v in c.items() if v > 1]
        if dn:
            report["dup_numbers"][f"{coll}.{f}"] = dn[:10]
print(json.dumps(report, indent=1, default=str))
