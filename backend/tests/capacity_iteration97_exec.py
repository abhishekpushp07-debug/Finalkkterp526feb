"""Iteration 97 capacity execution (best-effort, stop-gated)."""
from __future__ import annotations

import asyncio
import json
import os
import subprocess
import sys
import random
import shutil
import statistics
import time
import uuid
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import aiohttp
import pymongo
import requests
from dotenv import dotenv_values


TARGET = {"bills": 600000, "payments": 400000, "receipts": 200000, "expenses": 200000, "users": 2000, "parties": 1000, "items": 1000}


def now():
    return datetime.now(timezone.utc).isoformat()


def env():
    f = dotenv_values("/app/frontend/.env")
    b = dotenv_values("/app/backend/.env")
    for k, v in b.items():
        if v is not None:
            os.environ[k] = v
    return f["REACT_APP_BACKEND_URL"].rstrip("/"), b["MONGO_URL"], b["DB_NAME"]


def run_ctx():
    rid = Path("/app/test_reports/capacity/LATEST_RUN_ID.txt").read_text().strip()
    rdir = Path("/app/test_reports/capacity") / rid
    rdir.mkdir(parents=True, exist_ok=True)
    return rid, rdir


def mint_token(user_id: str, company_id: str) -> str:
    from dotenv import load_dotenv
    load_dotenv("/app/backend/.env", override=False)
    if "/app/backend" not in sys.path:
        sys.path.insert(0, "/app/backend")
    import auth  # backend/auth.py
    return auth.create_access_token({"user_id": user_id, "company_id": company_id})


def owner_session(base: str, db):
    c = db.companies.find_one({"code": "LO2600"}, {"_id": 0})
    u = db.users.find_one({"company_id": c["id"], "phone": "9000999000"}, {"_id": 0})
    t = mint_token(u["id"], c["id"])
    s = requests.Session()
    s.headers.update({"Authorization": f"Bearer {t}", "Content-Type": "application/json"})
    return s, c["id"], u["id"]


def health_ok(base: str):
    try:
        r = requests.get(f"{base}/api/health", timeout=10)
        return r.status_code == 200
    except Exception:
        return False


def stop_gate(base: str):
    du = shutil.disk_usage("/app")
    mem_total = mem_avail = 1
    for ln in Path("/proc/meminfo").read_text().splitlines():
        if ln.startswith("MemTotal:"):
            mem_total = int(ln.split()[1]) * 1024
        if ln.startswith("MemAvailable:"):
            mem_avail = int(ln.split()[1]) * 1024
    limit_file = Path("/sys/fs/cgroup/memory.max")
    current_file = Path("/sys/fs/cgroup/memory.current")
    if limit_file.exists() and current_file.exists() and limit_file.read_text().strip().isdigit():
        mem_total = int(limit_file.read_text().strip())
        mem_avail = max(0, mem_total - int(current_file.read_text().strip()))
    mem_pct = (mem_total - mem_avail) * 100 / max(mem_total, 1)
    if mem_pct >= 85:
        return True, f"memory_gate:{mem_pct:.2f}"
    if du.free < (1 << 30):
        return True, "disk_gate_lt_1GiB"
    if not health_ok(base):
        return True, "health_unreachable"
    return False, "ok"


def ensure_masters_and_users(base: str, db, rid: str, rdir: Path, budget=250):
    t0 = time.time()
    out = {"started_at": now(), "method": "API masters + DB bulk users via create_access_token helper"}
    s, cid, _ = owner_session(base, db)
    out["company_id"] = cid

    # seed party-type defaults required by validations
    s.get(f"{base}/api/party-types", timeout=60)

    # project + sites
    projs = s.get(f"{base}/api/projects?limit=200", timeout=60).json().get("projects", [])
    proj = next((p for p in projs if p.get("code") == "LCAP26"), None)
    if not proj:
        proj = s.post(f"{base}/api/projects", json={"name": "Load Capacity Project", "code": "LCAP26"}, timeout=60).json()["project"]
    project_id = proj["id"]
    sites = s.get(f"{base}/api/sites?limit=200", timeout=60).json().get("sites", [])
    office = next((x for x in sites if x.get("is_office")), None)
    non_office = [x for x in sites if not x.get("is_office")]
    while len(non_office) < 5 and time.time() - t0 < budget:
        i = len(non_office) + 1
        r = s.post(f"{base}/api/sites", json={"project_id": project_id, "name": f"Load Site {i}", "code": f"LCS{i:02d}", "is_office": False}, timeout=60)
        if r.status_code in (200, 201):
            non_office.append(r.json()["site"])
        else:
            break
    site_ids = [office["id"]] + [x["id"] for x in non_office[:5]]

    # bank
    banks = s.get(f"{base}/api/bank-accounts?limit=50", timeout=60).json().get("accounts", [])
    bank = next((b for b in banks if b.get("account_no") == "260000000001"), None)
    if not bank:
        br = s.post(f"{base}/api/bank-accounts", json={"bank_name": "Load Bank", "account_name": "Load Capacity Operating", "account_no": "260000000001", "ifsc_code": "SBIN0002600", "opening_balance": 10000000, "opening_balance_date": "2026-01-01"}, timeout=60)
        if br.status_code in (200, 201):
            bank = br.json()["account"]

    # unit
    units = s.get(f"{base}/api/masters/units", timeout=60).json().get("units", [])
    unit_name = "nos"
    if not units:
        ur = s.post(f"{base}/api/masters/units", json={"name": "Number", "symbol": "nos", "unit_type": "count", "conversion_factor": 1.0}, timeout=60)
        if ur.status_code in (200, 201):
            unit_name = ur.json()["unit"]["name"]
    else:
        unit_name = units[0].get("name") or "nos"

    # parties
    p0 = db.parties.count_documents({"company_id": cid})
    created_p = 0
    for i in range(int(p0) + 1, TARGET["parties"] + 1):
        if time.time() - t0 > budget:
            break
        r = s.post(f"{base}/api/parties", json={"party_type": "supplier", "name": f"Load Party {i}", "code": f"LPTY{i:04d}", "opening_balance": 0, "opening_balance_type": "cr", "assigned_site_id": site_ids[i % len(site_ids)]}, timeout=60)
        if r.status_code in (200, 201):
            created_p += 1

    # items
    i0 = db.items.count_documents({"company_id": cid})
    created_i = 0
    for i in range(int(i0) + 1, TARGET["items"] + 1):
        if time.time() - t0 > budget:
            break
        r = s.post(f"{base}/api/items", json={"name": f"Load Item {i}", "code": f"LITM{i:04d}", "unit": unit_name, "description": rid}, timeout=60)
        if r.status_code in (200, 201):
            created_i += 1

    # designation + bulk users in DB (rate-limit safe)
    desigs = s.get(f"{base}/api/designations", timeout=60).json().get("designations", [])
    d = next((x for x in desigs if x.get("name") == "LOAD_USER_NONADMIN"), None)
    if not d:
        dr = s.post(f"{base}/api/designations", json={"name": "LOAD_USER_NONADMIN", "description": "Synthetic load users", "is_admin": False, "permissions": ["bill_view", "payment_view", "expense_create", "expense_view", "receipt_view", "report_view", "ledger_view", "dashboard_view"]}, timeout=60)
        d = dr.json().get("designation", d)
    did = d["id"]

    ins = upd = 0
    tstamp = now()
    for i in range(1, TARGET["users"] + 1):
        phone = f"9002600{i:04d}"
        ex = db.users.find_one({"company_id": cid, "phone": phone}, {"_id": 0, "id": 1})
        if ex:
            db.users.update_one({"id": ex["id"]}, {"$set": {"designation_id": did, "status": "approved", "assigned_site_ids": [], "is_owner": False, "updated_at": tstamp}})
            upd += 1
        else:
            db.users.insert_one({"id": str(uuid.uuid4()), "company_id": cid, "phone": phone, "password_hash": "", "name": f"Load User {i:04d}", "designation_id": did, "assigned_site_ids": [], "status": "approved", "is_owner": False, "created_at": tstamp, "updated_at": tstamp})
            ins += 1

    # validate middleware/auth/me for sampled minted tokens
    ok = 0
    sample = list(db.users.find({"company_id": cid, "is_owner": False}, {"_id": 0, "id": 1}).limit(50))
    for u in sample:
        tok = mint_token(u["id"], cid)
        r = requests.get(f"{base}/api/auth/me", headers={"Authorization": f"Bearer {tok}"}, timeout=60)
        if r.status_code == 200 and r.json().get("user", {}).get("id") == u["id"]:
            ok += 1

    out.update({"project_id": project_id, "site_ids": site_ids, "bank_id": bank["id"] if bank else None, "parties_created_now": created_p, "items_created_now": created_i, "users_inserted": ins, "users_updated": upd, "auth_me_sample_ok": ok, "elapsed_sec": round(time.time() - t0, 2), "counts": {"parties": db.parties.count_documents({"company_id": cid}), "items": db.items.count_documents({"company_id": cid}), "users": db.users.count_documents({"company_id": cid, "is_owner": False})}})
    (rdir / "setup_stage.json").write_text(json.dumps(out, indent=2))
    return out


def seed_docs(base: str, db, rid: str, rdir: Path, budget=250):
    t0 = time.time()
    out = {"started_at": now(), "strategy": "bulk_mongo_fixture", "company_code": "LO2600", "budget_sec": budget}

    progress_file = rdir / "bulk_seed_progress.json"
    prep_needed = not progress_file.exists() or os.environ.get("CAP97_BULK_FORCE_PREPARE") == "1"
    prep_cmd = [sys.executable, "/app/backend/tests/capacity_bulk_fixture.py", "--prepare"]
    resume_cmd = [
        sys.executable,
        "/app/backend/tests/capacity_bulk_fixture.py",
        "--resume",
        "--batch-size", "1000",
        "--time-budget-sec", str(int(max(1, budget))),
    ]

    out["prepare_needed"] = prep_needed
    if prep_needed:
        prep = subprocess.run(prep_cmd, capture_output=True, text=True)
        out["prepare_exit"] = prep.returncode
        out["prepare_stdout_tail"] = prep.stdout[-1500:]
        out["prepare_stderr_tail"] = prep.stderr[-1500:]
        if prep.returncode != 0:
            out["error"] = "bulk_prepare_failed"
            out["elapsed_sec"] = round(time.time() - t0, 2)
            (rdir / "seed_stage.json").write_text(json.dumps(out, indent=2))
            return out

    resume = subprocess.run(resume_cmd, capture_output=True, text=True)
    out["resume_exit"] = resume.returncode
    out["resume_stdout_tail"] = resume.stdout[-3000:]
    out["resume_stderr_tail"] = resume.stderr[-2000:]
    out["elapsed_sec"] = round(time.time() - t0, 2)

    try:
        progress = json.loads((rdir / "bulk_seed_progress.json").read_text())
        out["bulk_progress"] = {
            "status": progress.get("status"),
            "stop_reason": progress.get("stop_reason"),
            "docs_committed": progress.get("docs_committed"),
            "next_index": progress.get("next_index"),
            "selected_bank_id": progress.get("selected_bank_id"),
        }
    except Exception as ex:
        out["progress_read_error"] = str(ex)

    (rdir / "seed_stage.json").write_text(json.dumps(out, indent=2))
    return out


async def load_test(base: str, db, rid: str, rdir: Path, budget=280):
    t0 = time.time()
    c = db.companies.find_one({"code": "LO2600"}, {"_id": 0})
    cid = c["id"]
    users = list(db.users.find({"company_id": cid, "is_owner": False, "status": "approved"}, {"_id": 0, "id": 1}).limit(2000))
    toks = [(u["id"], mint_token(u["id"], cid)) for u in users]
    bank = db.bank_accounts.find_one({"company_id": cid}, {"_id": 0, "id": 1})
    party = db.parties.find_one({"company_id": cid}, {"_id": 0, "id": 1})
    site = db.sites.find_one({"company_id": cid}, {"_id": 0, "id": 1})
    out = {"started_at": now(), "available_users": len(toks), "stages": []}
    stages = [10, 50, 100, 250, 500, 1000, 2000]

    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=25)) as ses:
        for vu in stages:
            if time.time() - t0 > budget:
                out["stop_reason"] = "budget_exceeded"
                break
            workers = min(vu, len(toks))
            st = time.time()
            sts = Counter()
            ers = Counter()
            lat = defaultdict(list)
            seen = set()

            async def worker(w):
                uid, tok = toks[w % len(toks)]
                seen.add(uid)
                h = {"Authorization": f"Bearer {tok}", "Content-Type": "application/json"}
                while time.time() - st < 30:
                    x = random.random()
                    if x < 0.70:
                        key, m, p, body = "bills_list", "GET", "/api/bills?limit=50&include_total=false", None
                    elif x < 0.80:
                        key, m, p, body = "dashboard_stats", "GET", "/api/dashboard/stats", None
                    elif x < 0.90:
                        key, m, p, body = "bank_book", "GET", f"/api/reports/bank-book?bank_account_id={bank['id']}&from_date=2026-01-01&to_date=2026-03-31", None
                    elif x < 0.99:
                        key, m, p, body = "party_ledger", "GET", f"/api/ledgers/{party['id']}", None
                    else:
                        key, m, p, body = "write_expense_1", "POST", "/api/expenses", {"expense_date": "2026-03-15", "site_id": site["id"], "category": "misc", "description": "load-write", "party_id": None, "bank_account_id": None, "is_cash": True, "amount": 1, "remarks": f"{rid}|LOADWRITE"}
                    t = time.perf_counter()
                    try:
                        if m == "GET":
                            async with ses.get(f"{base}{p}", headers=h) as r:
                                await r.text(); sts[f"{key}:{r.status}"] += 1
                        else:
                            async with ses.post(f"{base}{p}", headers=h, json=body) as r:
                                await r.text(); sts[f"{key}:{r.status}"] += 1
                        lat[key].append((time.perf_counter() - t) * 1000)
                    except Exception as e:
                        ers[f"{key}:{type(e).__name__}"] += 1
                    await asyncio.sleep(random.uniform(1, 3))

            if workers == 0:
                out["stop_reason"] = "no_users"
                break
            await asyncio.gather(*[asyncio.create_task(worker(i)) for i in range(workers)])
            stop, why = stop_gate(base)
            row = {"configured_vu": vu, "achieved_workers": workers, "distinct_users": len(seen), "duration_sec": round(time.time() - st, 2), "throughput_rps": round(sum(sts.values()) / max(1, time.time() - st), 3), "statuses": dict(sts), "errors": dict(ers), "latency": {}, "stop_gate": why}
            for k, vals in lat.items():
                vals = sorted(vals)
                if vals:
                    row["latency"][k] = {"p50": round(statistics.median(vals), 2), "p95": round(vals[min(len(vals)-1, int(len(vals)*0.95))], 2), "p99": round(vals[min(len(vals)-1, int(len(vals)*0.99))], 2), "count": len(vals)}
            out["stages"].append(row)
            if stop:
                out["stop_reason"] = why
                break

    out["elapsed_sec"] = round(time.time() - t0, 2)
    (rdir / "load_stage.json").write_text(json.dumps(out, indent=2))
    return out


def evidence(base: str, db, rid: str, rdir: Path):
    c = db.companies.find_one({"code": "LO2600"}, {"_id": 0})
    cid = c["id"]
    e = {"captured_at": now(), "company_id": cid, "counts": {}, "coll_stats": {}, "explains": {}}
    e["counts"] = {
        "bills": db.bills.count_documents({"company_id": cid, "remarks": {"$regex": f"^{rid}\\|BILL\\|"}}),
        "payments": db.payments.count_documents({"company_id": cid, "remarks": {"$regex": f"^{rid}\\|PAY\\|"}}),
        "govt_receipts": db.govt_receipts.count_documents({"company_id": cid, "remarks": {"$regex": f"^{rid}\\|REC\\|"}}),
        "expenses": db.expenses.count_documents({"company_id": cid, "remarks": {"$regex": f"^{rid}\\|EXP\\|"}}),
        "stock_transactions": db.stock_transactions.count_documents({"company_id": cid}),
        "users_non_owner": db.users.count_documents({"company_id": cid, "is_owner": False, "status": "approved"}),
        "parties": db.parties.count_documents({"company_id": cid}),
        "items": db.items.count_documents({"company_id": cid}),
        "sites": db.sites.count_documents({"company_id": cid}),
    }
    for c in ["bills", "payments", "stock_transactions", "govt_receipts", "expenses", "users", "parties", "items"]:
        try:
            cs = db.command("collStats", c)
            e["coll_stats"][c] = {"count": cs.get("count"), "size": cs.get("size"), "storageSize": cs.get("storageSize"), "totalIndexSize": cs.get("totalIndexSize"), "nindexes": cs.get("nindexes")}
        except Exception as ex:
            e["coll_stats"][c] = {"error": str(ex)}
    for n, q in {
        "bills_list": {"find": "bills", "filter": {"company_id": cid}, "limit": 50},
        "payments_list": {"find": "payments", "filter": {"company_id": cid}, "limit": 50},
        "dashboard_prereq_govt": {"find": "govt_receipts", "filter": {"company_id": cid}, "limit": 100},
    }.items():
        try:
            ex = db.command("explain", q)
            e["explains"][n] = {"winningPlan": ex.get("queryPlanner", {}).get("winningPlan"), "executionStats": ex.get("executionStats")}
        except Exception as x:
            e["explains"][n] = {"error": str(x)}
    e["live_health"] = requests.get(f"{base}/api/health", timeout=30).json()
    (rdir / "evidence_stage.json").write_text(json.dumps(e, indent=2, default=str))
    return e


def jo_post_fingerprint(db, rdir: Path):
    m = json.load(open("/app/test_reports/clean_story/manifest.json"))
    cid = m["company"]["runtime"]["id"]
    fp = {"captured_at": now(), "company_id": cid, "counts": {c: db[c].count_documents({"company_id": cid}) for c in ["bills", "payments", "stock_transactions", "govt_receipts", "expenses", "users", "parties", "items", "bank_accounts"]}}
    (rdir / "jo_fingerprint_post_benchmark.json").write_text(json.dumps(fp, indent=2))
    return fp


def main():
    base, mongo, dbn = env()
    rid, rdir = run_ctx()
    db = pymongo.MongoClient(mongo)[dbn]
    mode = os.environ.get("CAP97_MODE", "all")
    out = {"run_id": rid, "mode": mode, "started_at": now()}
    if mode in ("all", "setup"):
        out["setup"] = ensure_masters_and_users(base, db, rid, rdir, budget=int(os.environ.get("CAP97_SETUP_BUDGET", "250")))
    if mode in ("all", "seed"):
        out["seed"] = seed_docs(base, db, rid, rdir, budget=int(os.environ.get("CAP97_SEED_BUDGET", "250")))
    if mode in ("all", "load"):
        out["load"] = asyncio.run(load_test(base, db, rid, rdir, budget=int(os.environ.get("CAP97_LOAD_BUDGET", "280"))))
    if mode in ("all", "evidence"):
        out["evidence"] = evidence(base, db, rid, rdir)
    if mode in ("all", "post"):
        out["jo_post"] = jo_post_fingerprint(db, rdir)
    out["finished_at"] = now()
    (rdir / f"stage_summary_{mode}.json").write_text(json.dumps(out, indent=2, default=str))
    print(json.dumps({"run_id": rid, "mode": mode, "summary": str(rdir / f"stage_summary_{mode}.json")}, indent=2))


if __name__ == "__main__":
    main()
