"""
Iteration 97 capacity protocol runner (backend-only).
Runs best-effort, stop-gated setup/seed/load for LO2600 synthetic fixture.
"""
from __future__ import annotations

import asyncio
import json
import os
import random
import shutil
import statistics
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import aiohttp
import pymongo
import requests
from dotenv import dotenv_values

try:
    import psutil  # type: ignore
except Exception:  # pragma: no cover
    psutil = None


TARGETS = {
    "bills": 600_000,
    "stock_transactions": 600_000,
    "payments": 400_000,
    "govt_receipts": 200_000,
    "expenses": 200_000,
    "users": 2_000,
    "parties": 1_000,
    "items": 1_000,
    "sites_total": 6,
}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_env() -> dict[str, str]:
    return {
        "base": dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/"),
        "mongo": dotenv_values("/app/backend/.env")["MONGO_URL"],
        "db": dotenv_values("/app/backend/.env")["DB_NAME"],
    }


def load_run_ctx() -> tuple[str, Path]:
    run_id = Path("/app/test_reports/capacity/LATEST_RUN_ID.txt").read_text().strip()
    run_dir = Path("/app/test_reports/capacity") / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    return run_id, run_dir


def login(base: str, company_code: str, phone: str) -> requests.Session:
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    r = s.post(f"{base}/api/auth/login", json={"company_code": company_code, "phone": phone}, timeout=120)
    if r.status_code != 200:
        raise RuntimeError(f"login failed {company_code}/{phone}: {r.status_code} {r.text[:200]}")
    s.headers.update({"Authorization": f"Bearer {r.json()['token']}"})
    return s


def req(s: requests.Session, method: str, url: str, expected: tuple[int, ...] = (200, 201), **kwargs) -> requests.Response:
    r = s.request(method, url, timeout=120, **kwargs)
    if r.status_code not in expected:
        raise RuntimeError(f"{method} {url} -> {r.status_code} {r.text[:300]}")
    return r


def resource_snapshot() -> dict[str, Any]:
    if psutil:
        vm = psutil.virtual_memory()
        vmem_percent = vm.percent
        vmem_available = vm.available
        rss = psutil.Process().memory_info().rss
    else:
        meminfo = Path("/proc/meminfo").read_text().splitlines()
        kv = {}
        for ln in meminfo:
            parts = ln.split(":", 1)
            if len(parts) == 2:
                key = parts[0].strip()
                val = parts[1].strip().split()[0]
                if val.isdigit():
                    kv[key] = int(val) * 1024
        total = kv.get("MemTotal", 1)
        avail = kv.get("MemAvailable", 0)
        used = max(0, total - avail)
        vmem_percent = round((used / total) * 100, 2)
        vmem_available = avail
        rss = 0

    du = shutil.disk_usage("/app")
    mem_limit = None
    cgroup_paths = ["/sys/fs/cgroup/memory.max", "/sys/fs/cgroup/memory/memory.limit_in_bytes"]
    for p in cgroup_paths:
        if os.path.exists(p):
            raw = Path(p).read_text().strip()
            if raw.isdigit():
                mem_limit = int(raw)
            break
    current_file = Path("/sys/fs/cgroup/memory.current")
    if mem_limit and current_file.exists():
        current = int(current_file.read_text().strip())
        vmem_percent = current * 100 / mem_limit
        vmem_available = max(0, mem_limit - current)
    return {
        "ts": now_iso(),
        "vmem_percent": vmem_percent,
        "vmem_available": vmem_available,
        "disk_free": du.free,
        "disk_total": du.total,
        "cgroup_mem_limit": mem_limit,
        "runner_rss": rss,
    }


def stop_gate(base: str) -> tuple[bool, str]:
    rs = resource_snapshot()
    if rs["vmem_percent"] >= 85:
        return True, f"memory_gate:{rs['vmem_percent']}%"
    if rs["disk_free"] < (1 << 30):
        return True, f"disk_gate:{rs['disk_free']}"
    try:
        h = requests.get(f"{base}/api/health", timeout=15)
        if h.status_code != 200:
            return True, f"health_status:{h.status_code}"
    except Exception as e:
        return True, f"health_error:{type(e).__name__}"
    return False, "ok"


def ensure_masters_and_users(base: str, run_id: str, run_dir: Path, budget_sec: int = 240) -> dict[str, Any]:
    start = time.time()
    out: dict[str, Any] = {"started_at": now_iso(), "run_id": run_id}
    owner = login(base, "LO2600", "9000999000")
    me = req(owner, "GET", f"{base}/api/auth/me").json()
    cid = me["company"]["id"]
    out["company_id"] = cid

    # Project
    projs = req(owner, "GET", f"{base}/api/projects?limit=200").json().get("projects", [])
    proj = next((p for p in projs if p.get("code") == "LCAP26"), None)
    if not proj:
        proj = req(owner, "POST", f"{base}/api/projects", json={
            "name": "Load Capacity Project", "code": "LCAP26", "start_date": "2026-01-01"
        }).json()["project"]
    project_id = proj["id"]

    sites = req(owner, "GET", f"{base}/api/sites?limit=500").json().get("sites", [])
    office = next((s for s in sites if s.get("is_office")), None)
    site_ids = [office["id"]] if office else []
    needed_non_office = max(0, TARGETS["sites_total"] - len(site_ids))
    existing_non_office = [s for s in sites if not s.get("is_office")]
    for i in range(len(existing_non_office), needed_non_office):
        code = f"LCS{i+1:02d}"
        created = req(owner, "POST", f"{base}/api/sites", json={
            "project_id": project_id, "name": f"Load Site {i+1}", "code": code, "address": f"Load Address {i+1}", "is_office": False
        }).json()["site"]
        existing_non_office.append(created)
        if time.time() - start > budget_sec:
            break
    site_ids.extend([s["id"] for s in existing_non_office[:needed_non_office]])
    out["site_ids"] = site_ids

    # Bank
    banks = req(owner, "GET", f"{base}/api/bank-accounts?limit=200").json().get("accounts", [])
    bank = next((b for b in banks if b.get("account_no") == "260000000001"), None)
    if not bank:
        bank = req(owner, "POST", f"{base}/api/bank-accounts", json={
            "bank_name": "Load Bank", "account_name": "Load Capacity Operating", "account_no": "260000000001",
            "ifsc_code": "SBIN0002600", "opening_balance": 10000000, "opening_balance_date": "2026-01-01"
        }).json()["account"]
    out["bank_id"] = bank["id"]

    # Party master
    parties = req(owner, "GET", f"{base}/api/parties?limit=1000").json().get("data", [])
    by_code = {p.get("code"): p for p in parties if p.get("code")}
    created_parties = 0
    for i in range(1, TARGETS["parties"] + 1):
        code = f"LPTY{i:04d}"
        if code in by_code:
            continue
        payload = {
            "party_type": "supplier", "name": f"Load Party {i}", "code": code,
            "opening_balance": 0, "opening_balance_type": "cr", "assigned_site_id": site_ids[i % len(site_ids)]
        }
        try:
            p = req(owner, "POST", f"{base}/api/parties", json=payload).json()["party"]
            by_code[code] = p
            created_parties += 1
        except Exception:
            pass
        if time.time() - start > budget_sec:
            break

    # Unit discovery for item validation
    unit = "nos"
    try:
        units = req(owner, "GET", f"{base}/api/masters/units").json().get("units", [])
        if units:
            unit = units[0].get("name") or units[0].get("code") or "nos"
    except Exception:
        unit = "nos"

    items = req(owner, "GET", f"{base}/api/items?limit=1000").json().get("data", [])
    iby = {i.get("code"): i for i in items if i.get("code")}
    created_items = 0
    for i in range(1, TARGETS["items"] + 1):
        code = f"LITM{i:04d}"
        if code in iby:
            continue
        payload = {"name": f"Load Item {i}", "code": code, "unit": unit, "category": None, "description": f"{run_id}"}
        try:
            it = req(owner, "POST", f"{base}/api/items", json=payload).json()["item"]
            iby[code] = it
            created_items += 1
        except Exception:
            pass
        if time.time() - start > budget_sec:
            break

    # designation
    desigs = req(owner, "GET", f"{base}/api/designations").json().get("designations", [])
    d = next((x for x in desigs if x.get("name") == "LOAD_USER_NONADMIN"), None)
    perms = ["bill_view", "payment_view", "expense_create", "expense_view", "receipt_view", "report_view", "ledger_view"]
    if not d:
        d = req(owner, "POST", f"{base}/api/designations", json={
            "name": "LOAD_USER_NONADMIN", "description": "Synthetic load non-admin", "is_admin": False, "permissions": perms
        }).json()["designation"]
    desig_id = d["id"]

    # users
    users = req(owner, "GET", f"{base}/api/users").json().get("users", [])
    by_phone = {u.get("phone"): u for u in users if u.get("phone")}
    signed = 0
    approved = 0
    for i in range(1, TARGETS["users"] + 1):
        phone = f"9002600{i:04d}"
        u = by_phone.get(phone)
        if not u:
            r = owner.post(f"{base}/api/auth/signup/employee", json={
                "company_code": "LO2600", "phone": phone, "name": f"Load User {i:04d}"
            }, timeout=120)
            if r.status_code in (200, 201):
                signed += 1
            elif r.status_code not in (400,):
                pass
        if i % 100 == 0:
            users = req(owner, "GET", f"{base}/api/users").json().get("users", [])
            by_phone = {x.get("phone"): x for x in users if x.get("phone")}
        u = by_phone.get(phone)
        if u and (u.get("status") != "approved" or u.get("designation_id") != desig_id):
            rr = owner.post(f"{base}/api/users/approve", json={
                "user_id": u["id"], "designation_id": desig_id, "assigned_site_ids": []
            }, timeout=120)
            if rr.status_code == 200:
                approved += 1
        if time.time() - start > budget_sec:
            break

    users = req(owner, "GET", f"{base}/api/users").json().get("users", [])
    approved_users = [u for u in users if u.get("status") == "approved" and not u.get("is_owner") and u.get("designation_id") == desig_id]
    # auth/me proof sample (up to 50 to keep budget)
    auth_ok = 0
    for u in approved_users[:50]:
        try:
            su = login(base, "LO2600", u["phone"])
            me_u = su.get(f"{base}/api/auth/me", timeout=120)
            if me_u.status_code == 200 and me_u.json().get("user", {}).get("id") == u["id"]:
                auth_ok += 1
        except Exception:
            pass

    out.update({
        "project_id": project_id,
        "created_parties": created_parties,
        "created_items": created_items,
        "users_signed_new": signed,
        "users_approved_changed": approved,
        "approved_users_total": len(approved_users),
        "auth_me_verified_sample": auth_ok,
        "unit_used": unit,
        "elapsed_sec": round(time.time() - start, 2),
        "stopped_by_budget": time.time() - start > budget_sec,
    })
    (run_dir / "setup_masters_users.json").write_text(json.dumps(out, indent=2))
    return out


def _date_for_idx(i: int) -> str:
    if i % 3 == 0:
        return "2026-01-15"
    if i % 3 == 1:
        return "2026-02-15"
    return "2026-03-15"


def seed_documents(base: str, run_id: str, run_dir: Path, budget_sec: int = 240) -> dict[str, Any]:
    start = time.time()
    out: dict[str, Any] = {"started_at": now_iso(), "run_id": run_id}
    owner = login(base, "LO2600", "9000999000")
    me = req(owner, "GET", f"{base}/api/auth/me").json()
    cid = me["company"]["id"]
    out["company_id"] = cid

    sites = req(owner, "GET", f"{base}/api/sites?limit=100").json().get("sites", [])
    site_ids = [s["id"] for s in sites[:6]]
    parties = req(owner, "GET", f"{base}/api/parties?limit=1000").json().get("data", [])
    items = req(owner, "GET", f"{base}/api/items?limit=1000").json().get("data", [])
    banks = req(owner, "GET", f"{base}/api/bank-accounts?limit=20").json().get("accounts", [])
    bank_id = banks[0]["id"]

    # Existing progress by remarks tag
    env = load_env()
    db = pymongo.MongoClient(env["mongo"])[env["db"]]
    tag = f"{run_id}|"
    bcnt = db.bills.count_documents({"company_id": cid, "remarks": {"$regex": f"^{run_id}\\|BILL\\|"}})
    pcnt = db.payments.count_documents({"company_id": cid, "remarks": {"$regex": f"^{run_id}\\|PAY\\|"}})
    rcnt = db.govt_receipts.count_documents({"company_id": cid, "remarks": {"$regex": f"^{run_id}\\|REC\\|"}})
    ecnt = db.expenses.count_documents({"company_id": cid, "remarks": {"$regex": f"^{run_id}\\|EXP\\|"}})

    i = int(bcnt)
    while time.time() - start < budget_sec:
        stop, reason = stop_gate(base)
        if stop:
            out["stop_reason"] = reason
            break
        if i >= TARGETS["bills"]:
            break
        party = parties[i % len(parties)]
        item = items[i % len(items)]
        site = site_ids[i % len(site_ids)]
        bill_payload = {
            "bill_date": _date_for_idx(i), "bill_type": "supplier_bill", "site_id": site,
            "party_id": party["id"], "party_type": "supplier", "source_challan_id": None,
            "line_items": [{"item_id": item["id"], "track_inventory": True, "item_name": item["name"], "unit": item.get("unit", "nos"), "quantity": 10, "rate": 10, "amount": 100, "tax_percent": 0, "tax_amount": 0, "total_amount": 100}],
            "subtotal": 100, "discount_type": "flat", "discount_value": 0, "discount_amount": 0,
            "transport_charge": 0, "labour_charge": 0, "other_charge": 0, "gst_percent": 0, "gst_amount": 0,
            "tax_amount": 0, "total_amount": 100, "grand_total": 100, "due_date": _date_for_idx(i),
            "retention_amount": 0, "remarks": f"{tag}BILL|{i}"
        }
        r = owner.post(f"{base}/api/bills", json=bill_payload, timeout=120)
        if r.status_code not in (200, 201):
            i += 1
            continue
        bill_id = r.json()["bill"]["id"]
        bcnt += 1

        if pcnt < TARGETS["payments"] and bcnt <= 400_000:
            pay_payload = {
                "payment_date": _date_for_idx(i), "payment_type": "supplier_payment", "site_id": site,
                "party_id": party["id"], "party_type": "supplier", "bank_account_id": bank_id,
                "is_cash": False, "amount": 100, "reference_no": None, "bill_references": [bill_id],
                "remarks": f"{tag}PAY|{i}"
            }
            pr = owner.post(f"{base}/api/payments", json=pay_payload, timeout=120)
            if pr.status_code in (200, 201):
                pcnt += 1

        target_small = min(TARGETS["govt_receipts"], int(bcnt / 3))
        if rcnt < target_small:
            rec_payload = {
                "receipt_date": _date_for_idx(i), "site_id": site, "ra_bill_no": f"{run_id}-RA-{i}",
                "expected_amount": 200, "gross_amount": 200, "tds_deduction": 10, "gst_deduction": 10,
                "retention_deduction": 0, "other_deduction": 0, "net_amount": 180,
                "payment_mode": "bank", "bank_account_id": bank_id, "remarks": f"{tag}REC|{i}"
            }
            rr = owner.post(f"{base}/api/govt-receipts", json=rec_payload, timeout=120)
            if rr.status_code in (200, 201):
                rcnt += 1

        target_exp = min(TARGETS["expenses"], int(bcnt / 3))
        if ecnt < target_exp:
            exp_payload = {
                "expense_date": _date_for_idx(i), "site_id": site, "category": "misc",
                "description": f"{run_id}-cash-exp-{i}", "party_id": None,
                "bank_account_id": None, "is_cash": True, "amount": 10,
                "remarks": f"{tag}EXP|{i}"
            }
            er = owner.post(f"{base}/api/expenses", json=exp_payload, timeout=120)
            if er.status_code in (200, 201):
                ecnt += 1
        i += 1

    # exact DB counts by tag
    out.update({
        "bills": int(db.bills.count_documents({"company_id": cid, "remarks": {"$regex": f"^{run_id}\\|BILL\\|"}})),
        "payments": int(db.payments.count_documents({"company_id": cid, "remarks": {"$regex": f"^{run_id}\\|PAY\\|"}})),
        "govt_receipts": int(db.govt_receipts.count_documents({"company_id": cid, "remarks": {"$regex": f"^{run_id}\\|REC\\|"}})),
        "expenses": int(db.expenses.count_documents({"company_id": cid, "remarks": {"$regex": f"^{run_id}\\|EXP\\|"}})),
    })
    out["stock_transactions"] = int(db.stock_transactions.count_documents({"company_id": cid, "txn_type": "bill_receive", "remarks": {"$regex": "^Auto from Bill"}}))
    out["elapsed_sec"] = round(time.time() - start, 2)
    (run_dir / "seed_progress.json").write_text(json.dumps(out, indent=2))
    return out


def collect_db_evidence(base: str, run_dir: Path) -> dict[str, Any]:
    owner = login(base, "LO2600", "9000999000")
    cid = req(owner, "GET", f"{base}/api/auth/me").json()["company"]["id"]
    env = load_env()
    db = pymongo.MongoClient(env["mongo"])[env["db"]]

    stats = {}
    for c in ["bills", "payments", "stock_transactions", "govt_receipts", "expenses", "users", "parties", "items", "sites"]:
        try:
            cs = db.command("collStats", c)
            stats[c] = {
                "count": cs.get("count"),
                "size": cs.get("size"),
                "storageSize": cs.get("storageSize"),
                "totalIndexSize": cs.get("totalIndexSize"),
                "nindexes": cs.get("nindexes"),
            }
        except Exception as e:
            stats[c] = {"error": str(e)}

    explains = {}
    try:
        explains["bills_list"] = db.command("explain", {"find": "bills", "filter": {"company_id": cid}, "limit": 50})
        explains["payments_list"] = db.command("explain", {"find": "payments", "filter": {"company_id": cid}, "limit": 50})
        explains["expenses_list"] = db.command("explain", {"find": "expenses", "filter": {"company_id": cid}, "limit": 50})
    except Exception as e:
        explains["error"] = str(e)

    out = {
        "collected_at": now_iso(),
        "collection_stats": stats,
        "query_execution_stats": {
            k: {
                "winningPlan": (v.get("queryPlanner", {}).get("winningPlan") if isinstance(v, dict) else None),
                "executionStats": (v.get("executionStats") if isinstance(v, dict) else None),
            }
            for k, v in explains.items()
        },
    }
    (run_dir / "db_evidence.json").write_text(json.dumps(out, indent=2, default=str))
    return out


async def run_load(base: str, run_dir: Path, budget_sec: int = 280) -> dict[str, Any]:
    start = time.time()
    owner = login(base, "LO2600", "9000999000")
    me = req(owner, "GET", f"{base}/api/auth/me").json()
    cid = me["company"]["id"]
    users = req(owner, "GET", f"{base}/api/users").json().get("users", [])
    load_users = [u for u in users if u.get("status") == "approved" and not u.get("is_owner")][:2000]
    tokens = []
    for u in load_users:
        try:
            s = login(base, "LO2600", u["phone"])
            tokens.append((u["id"], s.headers["Authorization"].split(" ", 1)[1]))
        except Exception:
            continue

    banks = req(owner, "GET", f"{base}/api/bank-accounts?limit=20").json().get("accounts", [])
    bank_id = banks[0]["id"] if banks else None
    parties = req(owner, "GET", f"{base}/api/parties?limit=50").json().get("data", [])
    party_id = parties[0]["id"] if parties else None
    sites = req(owner, "GET", f"{base}/api/sites?limit=20").json().get("sites", [])
    site_id = sites[0]["id"] if sites else None

    stages = [10, 50, 100, 250, 500, 1000, 2000]
    results = {
        "started_at": now_iso(),
        "available_distinct_users": len(tokens),
        "stages": [],
    }

    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30)) as session:
        for vu in stages:
            if time.time() - start > budget_sec:
                results.setdefault("stop_reason", "budget_exceeded")
                break
            workers = min(vu, len(tokens))
            stage_start = time.time()
            duration = 30
            route_lat = defaultdict(list)
            statuses = Counter()
            errors = Counter()
            seen_users = set()

            async def one_worker(wi: int):
                uid, tok = tokens[wi % len(tokens)]
                seen_users.add(uid)
                headers = {"Authorization": f"Bearer {tok}", "Content-Type": "application/json"}
                while time.time() - stage_start < duration:
                    rsel = random.random()
                    if rsel < 0.70:
                        method, path, payload = "GET", "/api/bills?limit=50&include_total=false", None
                        rkey = "bills_list"
                    elif rsel < 0.80:
                        method, path, payload = "GET", "/api/dashboard/stats", None
                        rkey = "dashboard_stats"
                    elif rsel < 0.90 and bank_id:
                        method, path, payload = "GET", f"/api/reports/bank-book?bank_account_id={bank_id}&from_date=2026-01-01&to_date=2026-03-31", None
                        rkey = "bank_book"
                    elif rsel < 0.99 and party_id:
                        method, path, payload = "GET", f"/api/ledgers/{party_id}", None
                        rkey = "party_ledger"
                    else:
                        method, path, payload = "POST", "/api/expenses", {
                            "expense_date": "2026-03-15", "site_id": site_id, "category": "misc", "description": "load-write-1",
                            "party_id": None, "bank_account_id": None, "is_cash": True, "amount": 1, "remarks": "load_write_1"
                        }
                        rkey = "write_expense_1"
                    t0 = time.perf_counter()
                    try:
                        if method == "GET":
                            async with session.get(f"{base}{path}", headers=headers) as resp:
                                await resp.text()
                                statuses[f"{rkey}:{resp.status}"] += 1
                        else:
                            async with session.post(f"{base}{path}", headers=headers, json=payload) as resp:
                                await resp.text()
                                statuses[f"{rkey}:{resp.status}"] += 1
                        route_lat[rkey].append((time.perf_counter() - t0) * 1000)
                    except Exception as e:
                        errors[f"{rkey}:{type(e).__name__}"] += 1
                    await asyncio.sleep(random.uniform(1, 3))

            tasks = [asyncio.create_task(one_worker(i)) for i in range(workers)]
            await asyncio.gather(*tasks)
            stop, reason = stop_gate(base)

            stage = {
                "configured_vu": vu,
                "achieved_workers": workers,
                "distinct_users_observed": len(seen_users),
                "duration_sec": round(time.time() - stage_start, 2),
                "throughput_rps": round(sum(statuses.values()) / max(1.0, time.time() - stage_start), 3),
                "statuses": dict(statuses),
                "errors": dict(errors),
                "route_latency_ms": {},
                "stop_gate_after_stage": reason if stop else "ok",
            }
            for rk, vals in route_lat.items():
                if vals:
                    vals2 = sorted(vals)
                    stage["route_latency_ms"][rk] = {
                        "p50": round(statistics.median(vals2), 2),
                        "p95": round(vals2[min(len(vals2) - 1, int(len(vals2) * 0.95))], 2),
                        "p99": round(vals2[min(len(vals2) - 1, int(len(vals2) * 0.99))], 2),
                        "count": len(vals2),
                    }
            results["stages"].append(stage)
            if stop:
                results["stop_reason"] = reason
                break

    results["elapsed_sec"] = round(time.time() - start, 2)
    (run_dir / "load_results.json").write_text(json.dumps(results, indent=2))
    return results


def jo_fingerprint_post(run_dir: Path) -> dict[str, Any]:
    man = json.load(open("/app/test_reports/clean_story/manifest.json"))
    cid = man["company"]["runtime"]["id"]
    env = load_env()
    db = pymongo.MongoClient(env["mongo"])[env["db"]]
    fp = {
        "company_id": cid,
        "counts": {
            c: db[c].count_documents({"company_id": cid})
            for c in ["bills", "payments", "stock_transactions", "govt_receipts", "expenses", "users", "parties", "items", "bank_accounts"]
        },
        "captured_at": now_iso(),
    }
    (run_dir / "jo_fingerprint_post.json").write_text(json.dumps(fp, indent=2))
    return fp


def main():
    env = load_env()
    run_id, run_dir = load_run_ctx()
    mode = os.environ.get("CAP97_MODE", "all")
    summary: dict[str, Any] = {"run_id": run_id, "mode": mode, "started_at": now_iso()}

    if mode in ("all", "setup"):
        summary["setup"] = ensure_masters_and_users(env["base"], run_id, run_dir, budget_sec=int(os.environ.get("CAP97_SETUP_BUDGET", "240")))
    if mode in ("all", "seed"):
        summary["seed"] = seed_documents(env["base"], run_id, run_dir, budget_sec=int(os.environ.get("CAP97_SEED_BUDGET", "240")))
    if mode in ("all", "db"):
        summary["db_evidence"] = collect_db_evidence(env["base"], run_dir)
    if mode in ("all", "load"):
        summary["load"] = asyncio.run(run_load(env["base"], run_dir, budget_sec=int(os.environ.get("CAP97_LOAD_BUDGET", "280"))))
    if mode in ("all", "post"):
        summary["jo_post"] = jo_fingerprint_post(run_dir)

    summary["resource_final"] = resource_snapshot()
    summary["finished_at"] = now_iso()
    (run_dir / "run_summary.json").write_text(json.dumps(summary, indent=2, default=str))
    print(json.dumps({"run_id": run_id, "mode": mode, "summary_file": str(run_dir / 'run_summary.json')}, indent=2))


if __name__ == "__main__":
    main()
