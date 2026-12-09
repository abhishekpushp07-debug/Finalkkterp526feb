"""Plan 9 Dec pocket 13: 1 January ki taiyaari report + test data ki list. READ ONLY: only find / count / aggregate and GET calls.
Nothing is changed, hidden or deleted; the list is for the owner's decision ("haan" ke bina kuch nahi hatega).
Run: python3 tests/readiness/jan1_report.py  ->  /app/test_reports/jan1_readiness.json + /app/memory/JAN1_READINESS.md"""
import json
import os
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

import requests

sys.path.insert(0, "/app/backend/tests/loadtest")
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import fixture  # noqa: E402

db = fixture.mongo()
from auth import create_access_token  # noqa: E402

API = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0].strip()
FY = ("2026-04-01", "2026-12-31")
REFS = {   # collection -> [(field, master collection)]
    "payments": [("party_id", "parties"), ("site_id", "sites"), ("bank_account_id", "bank_accounts")],
    "bills": [("party_id", "parties"), ("site_id", "sites")],
    "challans": [("party_id", "parties"), ("site_id", "sites")],
    "govt_receipts": [("site_id", "sites"), ("bank_account_id", "bank_accounts")],
    "salary_slips": [("staff_id", "salary_staff"), ("site_id", "sites")],
    "salary_payments": [("staff_id", "salary_staff")],
    "other_income": [("site_id", "sites")],
}
MONEY = {"payments": ["amount"], "bills": ["grand_total", "subtotal", "gst_amount"],
         "govt_receipts": ["gross_amount", "net_amount", "tds_deduction", "gst_deduction", "retention_deduction", "other_deduction"],
         "salary_payments": ["amount"], "other_income": ["amount"]}


def paisa_bad(value):
    return isinstance(value, (int, float)) and abs(round(value * 100) - value * 100) > 1e-6


def companies():
    return list(db.companies.find({}, {"_id": 0, "id": 1, "code": 1, "company_code": 1, "name": 1, "created_at": 1}))


def inventory(found):
    names = [n for n in db.list_collection_names() if not n.startswith("system.")]
    per = defaultdict(Counter)
    for n in names:
        for row in db[n].aggregate([{"$match": {"company_id": {"$exists": True}}}, {"$group": {"_id": "$company_id", "n": {"$sum": 1}}}]):
            per[row["_id"]][n] = row["n"]
    known = {c["id"] for c in found}
    orphans = {cid: dict(c) for cid, c in per.items() if cid not in known}
    out = []
    for c in found:
        rows = per.get(c["id"], Counter())
        out.append({"code": c.get("code") or c.get("company_code"), "name": c.get("name"), "created_at": c.get("created_at"),
                    "users": rows.get("users", 0), "rows": sum(rows.values()), "top": dict(rows.most_common(8)),
                    "test": True, "why": "Owner rule: 31 Dec 2026 tak ka sab data testing hai"})
    return out, {"companies_missing": len(orphans), "rows": sum(sum(c.values()) for c in orphans.values()),
                 "by_collection": dict(sum((Counter(c) for c in orphans.values()), Counter()))}


def cross_company():
    owner = {m: {d["id"]: d.get("company_id") for d in db[m].find({}, {"_id": 0, "id": 1, "company_id": 1})} for m in {m for refs in REFS.values() for _, m in refs}}
    out = {}
    for coll, refs in REFS.items():
        for field, master in refs:
            wrong = missing = 0
            for d in db[coll].find({field: {"$nin": [None, ""]}}, {"_id": 0, "company_id": 1, field: 1}):
                home = owner[master].get(d[field])
                missing += home is None
                wrong += home is not None and home != d.get("company_id")
            out[f"{coll}.{field}"] = {"other_company": wrong, "not_found": missing}
    return out


def money_checks():
    out = {}
    for coll, fields in MONEY.items():
        bad = Counter()
        for d in db[coll].find({}, {"_id": 0, **{f: 1 for f in fields}}):
            for f in fields:
                bad[f] += paisa_bad(d.get(f))
        out[coll] = dict(bad)
    gap, codes = Counter(), {c["id"]: c.get("code") for c in db.companies.find({}, {"_id": 0, "id": 1, "code": 1})}
    for d in db.govt_receipts.find({"record_type": "original"}, {"_id": 0, "company_id": 1, "gross_amount": 1, "net_amount": 1, "tds_deduction": 1, "gst_deduction": 1,
                                                                 "retention_deduction": 1, "other_deduction": 1}):
        cut = sum(round((d.get(k) or 0) * 100) for k in ("tds_deduction", "gst_deduction", "retention_deduction", "other_deduction"))
        if round((d.get("gross_amount") or 0) * 100) - cut != round((d.get("net_amount") or 0) * 100):
            gap[codes.get(d.get("company_id"), "bina company (purani hatayi company)")] += 1
    out["govt_receipts gross − katauti ≠ net"] = dict(gap)
    return out


def stuck(codes):
    old = (datetime.now(timezone.utc) - timedelta(minutes=10)).isoformat()
    states = Counter(d.get("state") for d in db.business_commands.find({}, {"state": 1}))
    open_rows = [{"company": codes.get(d.get("company_id"), d.get("company_id")), "operation": d.get("operation"), "state": d.get("state"), "created_at": d.get("created_at")}
                 for d in db.business_commands.find({"state": {"$in": ["running", "rolling_back", "recovery_required", "recovering"]}, "created_at": {"$lt": old}},
                                                    {"_id": 0, "company_id": 1, "operation": 1, "state": 1, "created_at": 1})]
    return {"command_states": dict(states), "open_older_than_10_min": open_rows, "locks_held": db.business_locks.count_documents({}),
            "tally_batches_preparing": db.ca_tally_batches.count_documents({"state": "preparing"})}


def tally(codes):
    out = []
    for cid, code in codes.items():
        reg = db.ca_tally_register.count_documents({"company_id": cid})
        batches = Counter(d.get("state") for d in db.ca_tally_batches.find({"company_id": cid}, {"state": 1}))
        start = (db.ca_tally_settings.find_one({"company_id": cid}, {"_id": 0, "start_date": 1}) or {}).get("start_date") if "ca_tally_settings" in db.list_collection_names() else None
        if reg or batches:
            out.append({"company": code, "register_rows": reg, "batches": dict(batches), "tally_start_date": start})
    return out


def test_marks():
    names = [n for n in db.list_collection_names() if not n.startswith("system.")]
    fixture_rows = {n: c for n in names if (c := db[n].count_documents({"fixture_run_id": {"$exists": True}}))}
    loadtest = {n: c for n in ("companies", "users", "parties", "sites") if (c := db[n].count_documents({"name": {"$regex": "^(LOADTEST|LT Staff)"}}))}
    return {"fixture_run_rows": fixture_rows, "loadtest_named_rows": loadtest}


def golden(found):
    out = {}
    for c in found:
        u = db.users.find_one({"company_id": c["id"], "is_owner": True}, {"_id": 0, "id": 1, "pin_version": 1})
        if not u:
            out[c.get("code")] = "no owner"
            continue
        tok = create_access_token({"user_id": u["id"], "company_id": c["id"], "pv": u.get("pin_version", 0)})
        t0 = time.time()
        r = requests.get(f"{API}/api/simple-reports/company/detailed-analysis", params={"date_from": FY[0], "date_to": FY[1], "include_office": "true"},
                         headers={"Authorization": f"Bearer {tok}"}, timeout=180)
        if r.status_code != 200:
            out[c.get("code")] = f"HTTP {r.status_code}"
            continue
        k = {x.get("drilldown_type"): x["value"] for x in r.json()["kpis"] if x.get("drilldown_type") in ("cost_total_expense", "profit_net", "revenue_gross", "total_party_dues")}
        out[c.get("code")] = {**{key: round(v, 2) for key, v in k.items()}, "ms": round((time.time() - t0) * 1000)}
    return out


def markdown(rep):
    lines = ["# 1 January ki taiyaari report (READ ONLY)", "", f"Bana: {rep['at']} · Preview database · kuch bhi badla / hataya nahi gaya.", "",
             "## Test data ki list (owner ke 'haan' ke bina kuch nahi hatega, koi collection drop nahi hoga)", "",
             "| Code | Naam | Bana | Users | Rows | Sabse zyada |", "|---|---|---|---|---|---|"]
    for c in rep["companies"]:
        top = ", ".join(f"{k} {v}" for k, v in list(c["top"].items())[:4])
        lines.append(f"| {c['code']} | {c['name']} | {(c['created_at'] or '')[:10]} | {c['users']} | {c['rows']} | {top} |")
    o = rep["orphans"]
    lines += ["", f"Bina company ki rows: {o['rows']} ({o['companies_missing']} purani / hatayi gayi company ids) — {o['by_collection']}", "",
              "## Company ka data doosri company mein (galat jod)", ""]
    lines += [f"- {k}: doosri company {v['other_company']}, nahi mila {v['not_found']}" for k, v in rep["cross_company"].items()]
    lines += ["", "## Paisa-paisa (2 decimal se zyada ya gross − katauti ≠ net)", ""] + [f"- {k}: {v}" for k, v in rep["money"].items()]
    s = rep["stuck"]
    lines += ["", "## Adhoori / atki entries", "", f"- Command states: {s['command_states']}", f"- 10 minute se purane khule commands: {len(s['open_older_than_10_min'])}"]
    lines += [f"  - {r['company']} · {r['operation']} · {r['state']} · {r['created_at'][:19]}" for r in s["open_older_than_10_min"]]
    lines += [f"- Locks: {s['locks_held']} · Tally batch 'preparing': {s['tally_batches_preparing']}", "", "## Tally register / batch (asli start par khaali hona chahiye)", ""]
    lines += [f"- {t['company']}: register {t['register_rows']}, batches {t['batches']}, Tally start {t['tally_start_date']}" for t in rep["tally"]] or ["- koi nahi"]
    lines += ["", "## Purane test ke nishaan", "", f"- fixture_run_id rows: {rep['test_marks']['fixture_run_rows'] or 'koi nahi'}",
              f"- LOADTEST naam wali rows: {rep['test_marks']['loadtest_named_rows'] or 'koi nahi'}", "", f"## Golden figures (FY {FY[0]} – {FY[1]}, Dashboard rule)", ""]
    lines += [f"- {code}: {v}" for code, v in rep["golden"].items()]
    lines += ["", "## Baaki", "", "- 2 January: scheduled kaam (night jobs) ki jaanch — tab tak cron ko nahi chhuna.",
              "- Owner ka faisla chahiye: kaunsi test companies / rows hatani hain (soft ya narrow delete, sirf owner ke button se)."]
    return "\n".join(lines) + "\n"


def main():
    found = companies()
    codes = {c["id"]: c.get("code") or c.get("company_code") for c in found}
    listed, orphans = inventory(found)
    rep = {"at": datetime.now(timezone.utc).isoformat()[:19], "companies": listed, "orphans": orphans, "cross_company": cross_company(),
           "money": money_checks(), "stuck": stuck(codes), "tally": tally(codes), "test_marks": test_marks(), "golden": golden(found)}
    json.dump(rep, open("/app/test_reports/jan1_readiness.json", "w"), indent=1, default=str)
    open("/app/memory/JAN1_READINESS.md", "w").write(markdown(rep))
    return rep


if __name__ == "__main__":
    r = main()
    print(json.dumps({k: r[k] for k in ("orphans", "cross_company", "money", "stuck", "tally", "test_marks", "golden")}, default=str)[:6000])
