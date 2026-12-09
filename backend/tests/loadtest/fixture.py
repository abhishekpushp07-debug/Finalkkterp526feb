"""LOADTEST fixture (plan 11 Dec 2026, Phase 1 D) — Preview only. Clones the small test company WA2606 into N tagged
companies "LOADTEST nnnn" (codes LT0000…), some big (years of entries), some with 100 staff. Nothing outbound is cloned
(no mail recipients, alerts, portal keys, files, PINs, history logs). Every row carries fixture_run_id; cleanup removes every
row of these companies from every collection and proves it with counts.

  python3 fixture.py create <companies> <big> <staff_companies>
  python3 fixture.py cleanup
"""
import json
import os
import random
import re
import sys
import time
import uuid
from pathlib import Path

from dotenv import load_dotenv
from pymongo import MongoClient

sys.path.insert(0, "/app/backend")

RUN = "LOADTEST-1211"
NS = uuid.UUID("7d2f0d3e-5a1b-4c11-9a77-2b1f5e3c1211")
OUT = Path("/app/test_reports/loadtest")
TEMPLATE = "WA2606"
UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
DATE = re.compile(r"^(\d{4})(-\d{2}-\d{2})")
CLONE = ["bank_accounts", "bg_purposes", "bill_types", "bills", "budget_categories", "ca_book_settings", "challans", "checking_settings",
         "company_switches", "daily_summary", "designations", "expense_categories", "expenses", "govt_receipts", "inventory_stock", "item_categories",
         "items", "lender_statements", "loan_disbursements_v2", "loan_payments_v2", "loan_schedule_v2", "loans_v2", "monthly_budgets", "number_series",
         "parties", "party_types", "payment_types", "payments", "pc_entries", "pc_officers", "permissions", "projects", "roles", "roznamcha_entries",
         "roznamcha_expenses", "roznamcha_wallets", "salary_entries", "sites", "special_expenses", "staff_advances", "stock_transactions", "units",
         "user_has_direct_permissions", "user_has_roles", "users", "wallet_access", "wallet_settings", "wp_stage"]
YEARS = ["bills", "challans", "payments", "expenses", "stock_transactions", "roznamcha_entries", "roznamcha_expenses", "pc_entries", "special_expenses"]


def mongo():
    """Preview database only: refuses any Mongo that is not on this machine (never production)."""
    load_dotenv("/app/backend/.env")
    url = os.environ["MONGO_URL"]
    if not re.search(r"@?(localhost|127\.0\.0\.1)(:\d+)?(/|$)", url):
        raise SystemExit("LOADTEST runs only on the local Preview database")
    return MongoClient(url)[os.environ["DB_NAME"]]


def nid(*parts):
    return str(uuid.uuid5(NS, ":".join(parts)))


def remap(value, mapping, years=0):
    if isinstance(value, str):
        out = UUID.sub(lambda m: mapping.get(m.group(0), m.group(0)), value)
        if years:
            out = DATE.sub(lambda m: f"{int(m.group(1)) - years}{m.group(2)}", out)
        return out
    if isinstance(value, dict):
        return {k: remap(v, mapping, years) for k, v in value.items() if k != "_id"}
    if isinstance(value, list):
        return [remap(v, mapping, years) for v in value]
    return value


def all_permissions():
    policies = json.loads(Path("/app/backend/access_control/route_policies.json").read_text())
    keys = {v.get("permission") for v in policies.values() if isinstance(v, dict) and v.get("kind") == "business"}
    return sorted(k for k in keys if k)


def create(n, big, staffed, big_years=10, staff_per=100):
    db = mongo()
    template = db.companies.find_one({"code": TEMPLATE}) or db.companies.find_one({"company_code": TEMPLATE})
    tcid = template["id"]
    if db.companies.count_documents({"fixture_run_id": RUN}):
        raise SystemExit("LOADTEST companies already exist: run cleanup first")
    docs = {c: list(db[c].find({"company_id": tcid})) for c in CLONE}
    ids = {d["id"] for rows in docs.values() for d in rows if isinstance(d.get("id"), str) and UUID.fullmatch(d["id"])}
    owner = next(u for u in docs["users"] if u.get("is_owner"))
    staff_t = next(u for u in docs["users"] if not u.get("is_owner") and u.get("status") == "approved")
    keys = all_permissions()
    paid = next((e for e in docs["expenses"] if e.get("wallet_kharch") and e.get("created_by") == staff_t["id"] and not e.get("reversal_id")), None)
    kharch = paid and {"site_id": paid["site_id"], "wallet_id": paid["wallet_id"], "kharch_category_id": paid["kharch_category_id"]}
    masters = {d.get("id") for c in ("parties", "sites", "items", "projects", "users", "bank_accounts", "roznamcha_wallets", "expense_categories",
                                     "designations", "units", "item_categories", "wallet_access", "wallet_settings") for d in docs[c]}
    moving = {d["id"] for c in YEARS for d in docs[c] if isinstance(d.get("id"), str)} - masters
    tag = {"fixture_run_id": RUN, "is_load_fixture": True}
    manifest, counts, t0 = {"run": RUN, "template": TEMPLATE, "companies": [], "census": census(db)}, {}, time.time()
    for i in range(n):
        cid = nid(RUN, str(i))
        mapping = {**{old: nid(RUN, str(i), old) for old in ids}, tcid: cid}
        for coll, rows in docs.items():
            batch = [{**remap(d, mapping), **tag} for d in rows]
            if coll == "users":
                for u in batch:
                    u["phone"] = f"97{i:04d}{batch.index(u):04d}"
            if batch:
                db[coll].insert_many(batch, ordered=False)
                counts[coll] = counts.get(coll, 0) + len(batch)
        is_big, has_staff = i % 10 in (0, 5) and i // 5 < big, i % 10 == 0 and i // 10 < staffed   # spread: every stage mixes small, big and 100-staff
        if is_big:   # years of entries: the same year's entries again, dated 1..big_years years back, each copy with its own ids
            for year in range(1, big_years + 1):
                copy = {**mapping, **{old: nid(RUN, str(i), str(year), old) for old in moving}}
                for coll in YEARS:
                    batch = [{**remap(d, copy, year), **tag} for d in docs[coll]]
                    if batch:
                        db[coll].insert_many(batch, ordered=False)
                        counts[coll] = counts.get(coll, 0) + len(batch)
        staff = []
        if has_staff:
            for s in range(staff_per):
                uid = nid(RUN, str(i), "staff", str(s))
                user = {**remap(staff_t, mapping), "id": uid, "name": f"LT Staff {s:03d}", "phone": f"98{i:04d}{s:04d}", **tag}
                grants = {"company_id": cid, "user_id": uid, "id": f"{cid}:{uid}:grants", "permission_keys": keys, "updated_at": "2026-12-11T00:00:00+00:00",
                          "updated_by": mapping[owner["id"]], **tag}
                wallets = remap(next((w for w in docs["wallet_access"] if w["user_id"] == staff_t["id"]), {}), mapping)
                db.users.insert_one(user)
                db.user_has_direct_permissions.insert_one(grants)
                if wallets:
                    db.wallet_access.insert_one({**wallets, "user_id": uid, "id": f"{cid}:{uid}", **tag})
                staff.append(uid)
            counts["users"] = counts.get("users", 0) + staff_per
        company = {**{k: v for k, v in template.items() if k != "_id"}, "id": cid, "name": f"LOADTEST {i:04d}", "code": f"LT{i:04d}", **tag}
        company.pop("company_code", None)
        db.companies.insert_one(company)
        manifest["companies"].append({"id": cid, "code": company["code"], "big": is_big, "owner_id": mapping[owner["id"]], "staff_ids": staff,
                                      "sites": [mapping[d["id"]] for d in docs["sites"]], "parties": [mapping[d["id"]] for d in docs["parties"]][:20],
                                      "bills": [mapping[d["id"]] for d in docs["bills"]][:20], "banks": [mapping[d["id"]] for d in docs["bank_accounts"]],
                                      "wallets": [mapping[d["id"]] for d in docs["roznamcha_wallets"]],
                                      "kharch": kharch and {k: mapping.get(v, v) for k, v in kharch.items()}})
    manifest["counts"], manifest["seconds"] = counts, round(time.time() - t0, 1)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "manifest.json").write_text(json.dumps(manifest))
    print("created", n, "companies |", sum(counts.values()), "rows |", manifest["seconds"], "s |", {k: v for k, v in sorted(counts.items(), key=lambda kv: -kv[1])[:6]})


def tokens(manifest):
    db = mongo()
    from auth import create_access_token
    out = {}
    for c in manifest["companies"]:
        people = [c["owner_id"], *c["staff_ids"]]
        pv = {u["id"]: u.get("pin_version", 0) for u in db.users.find({"id": {"$in": people}}, {"id": 1, "pin_version": 1})}
        out[c["id"]] = [create_access_token({"user_id": uid, "company_id": c["id"], "pv": pv.get(uid, 0)}) for uid in people]
    return out


def census(db):
    return {n: db[n].estimated_document_count() for n in sorted(db.list_collection_names()) if not n.startswith("system.")}


def cleanup():
    db = mongo()
    ids = [c["id"] for c in db.companies.find({"fixture_run_id": RUN}, {"id": 1})]
    if not ids:
        raise SystemExit("no LOADTEST companies")
    keyed = re.compile("|".join(map(re.escape, ids)))   # uuid5 ids of this run only: cannot match any real row
    match = {"$or": [{"company_id": {"$in": ids}}, {"fixture_run_id": RUN}, {"_id": {"$in": ids}}, {"_id": keyed}]}
    names = [n for n in db.list_collection_names() if not n.startswith("system.")]
    before = {n: db[n].count_documents(match) for n in names}
    removed = {n: db[n].delete_many(match).deleted_count for n, count in before.items() if count}
    after = {n: db[n].count_documents(match) for n in names}
    manifest = json.loads((OUT / "manifest.json").read_text())
    start, now = manifest.get("census", {}), census(db)
    drift = {n: now.get(n, 0) - start[n] for n in start if now.get(n, 0) != start[n]}
    proof = {"companies": len(ids), "rows_before": sum(before.values()), "rows_removed": sum(removed.values()), "rows_after": sum(after.values()),
             "by_collection": removed, "census_drift_vs_before_create": drift, "new_collections": sorted(set(now) - set(start)),
             "at": time.strftime("%Y-%m-%d %H:%M:%S")}
    (OUT / "cleanup_proof.json").write_text(json.dumps(proof, indent=1))
    print("cleanup | companies", len(ids), "| rows before", proof["rows_before"], "| removed", proof["rows_removed"], "| left", proof["rows_after"],
          "| census drift", drift, "| new collections", proof["new_collections"])


if __name__ == "__main__":
    random.seed(1211)
    if sys.argv[1] == "create":
        create(int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]))
    elif sys.argv[1] == "cleanup":
        cleanup()
