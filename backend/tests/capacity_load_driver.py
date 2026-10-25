"""Capacity API load driver (iteration 98).

Scope: backend API/data capacity only (not login throughput).
Uses existing helpers: env(), run_ctx(), mint_token().
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import random
import re
import statistics
import time
import uuid
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import aiohttp
import pymongo

from capacity_bulk_fixture import env as helper_env
from capacity_bulk_fixture import mint_token, run_ctx
from capacity_bulk_fixture import deterministic_id


TARGET_COUNTS = {
    "bills": 600_000,
    "payments": 400_000,
    "govt_receipts": 200_000,
    "expenses": 200_000,
}

READ_ROUTES = {
    "bills_list",
    "payments_list",
    "expenses_list",
    "receipts_list",
    "bill_detail",
    "dashboard_stats",
    "bank_book",
    "party_ledger",
}

WRITE_ROUTES = {"expense_write_cash_1"}

EXPECTED_STATUS = {
    "bills_list": {200},
    "payments_list": {200},
    "expenses_list": {200},
    "receipts_list": {200},
    "bill_detail": {200},
    "dashboard_stats": {200},
    "bank_book": {200},
    "party_ledger": {200},
    "expense_write_cash_1": {200, 201},
}


def iso_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def ts_compact() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def pct(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    vals = sorted(values)
    idx = min(len(vals) - 1, int(len(vals) * p))
    return round(vals[idx], 2)


def safe_snip(txt: str, max_len: int = 220) -> str:
    if not txt:
        return ""
    scrub = txt.replace("Bearer ", "Bearer [REDACTED]")
    return scrub[:max_len]


def story_fingerprint(db):
    """Hash source/master contents, not just counts; never write to the story."""
    manifest = json.loads(Path('/app/test_reports/clean_story/manifest.json').read_text())
    cid = manifest['company']['runtime']['id']
    result = {"company_id": cid, "collections": {}}
    for name in ["projects", "sites", "parties", "items", "bank_accounts", "bills", "challans", "payments", "expenses", "govt_receipts", "stocks", "stock_transactions", "inventory_transactions", "site_transfers", "salary_staff", "salary_slips", "salary_payments", "loans_v2", "loan_schedule_v2", "loan_payments_v2", "loan_disbursements_v2", "fd_master", "bg_master", "bg_charges", "other_income", "p2_deals", "p2_receipts"]:
        digest, count = hashlib.sha256(), 0
        for row in db[name].find({"company_id": cid}, {"_id": 0}).sort([("id", 1), ("_id", 1)]).batch_size(500):
            digest.update(json.dumps(row, sort_keys=True, default=str).encode() + b'\n')
            count += 1
        result["collections"][name] = {"count": count, "sha256": digest.hexdigest()}
    return result


def read_cgroup_memory() -> tuple[int | None, int | None]:
    max_file = Path("/sys/fs/cgroup/memory.max")
    cur_file = Path("/sys/fs/cgroup/memory.current")
    if max_file.exists() and cur_file.exists():
        raw = max_file.read_text().strip()
        if raw.isdigit():
            return int(cur_file.read_text().strip()), int(raw)
    return None, None


def read_cgroup_cpu() -> dict[str, Any]:
    stat_file = Path("/sys/fs/cgroup/cpu.stat")
    out: dict[str, Any] = {}
    if stat_file.exists():
        for ln in stat_file.read_text().splitlines():
            parts = ln.split()
            if len(parts) == 2 and parts[1].isdigit():
                out[parts[0]] = int(parts[1])
    return out


def resource_snapshot() -> dict[str, Any]:
    du = os.statvfs("/app")
    disk_free = du.f_bavail * du.f_frsize
    disk_total = du.f_blocks * du.f_frsize
    mem_used, mem_limit = read_cgroup_memory()
    if mem_used is None or mem_limit is None:
        mem_total = mem_avail = 1
        for ln in Path("/proc/meminfo").read_text().splitlines():
            if ln.startswith("MemTotal:"):
                mem_total = int(ln.split()[1]) * 1024
            elif ln.startswith("MemAvailable:"):
                mem_avail = int(ln.split()[1]) * 1024
        mem_limit = mem_total
        mem_used = max(0, mem_total - mem_avail)
    mem_pct = (mem_used * 100.0) / max(mem_limit, 1)
    cpu = read_cgroup_cpu()
    return {
        "ts": iso_now(),
        "memory_current": mem_used,
        "memory_max": mem_limit,
        "memory_pct": round(mem_pct, 2),
        "disk_free": disk_free,
        "disk_total": disk_total,
        "cpu_cgroup": cpu,
    }


def stage_paths(run_dir: Path, label: str, vu: int) -> tuple[Path, Path]:
    stamp = ts_compact()
    stage_file = run_dir / f"load_stage_{label}_vu{vu}_{stamp}.json"
    index_file = Path("/app/test_reports/capacity/stage_global_index.jsonl")
    return stage_file, index_file


def assert_env_guard(base_url: str, mongo_url: str):
    if "localhost" in base_url or "127.0.0.1" in base_url:
        raise RuntimeError("Preview URL guard failed: backend URL points to localhost")
    if "localhost" not in mongo_url and "127.0.0.1" not in mongo_url:
        raise RuntimeError("Mongo guard failed: expected local preview Mongo host")


def load_manifests(run_dir: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    setup = json.loads((run_dir / "setup_stage.json").read_text())
    verify = json.loads((run_dir / "bulk_seed_verification.json").read_text())
    if not verify.get("exact_2m_reached"):
        raise RuntimeError("2M verification guard failed: exact_2m_reached=false")
    if verify.get("counts", {}).get("total_core") != 2_000_000:
        raise RuntimeError("2M verification guard failed: total_core != 2000000")
    return setup, verify


def build_context(db, run_id: str, setup: dict[str, Any], verify: dict[str, Any]) -> dict[str, Any]:
    company_id = setup["company_id"]
    selected_bank_id = setup["bank_id"]
    if verify.get("selected_bank_id") != selected_bank_id:
        raise RuntimeError("Selected bank mismatch between setup_stage and verification")

    company = db.companies.find_one({"id": company_id}, {"_id": 0, "id": 1, "code": 1, "name": 1})
    if not company or company.get("code") != "LO2600":
        raise RuntimeError("LO2600 company guard failed")

    # exactly 2000 approved non-owner users + non-admin designation
    users = list(db.users.find(
        {"company_id": company_id, "status": "approved", "is_owner": {"$ne": True}},
        {"_id": 0, "id": 1, "designation_id": 1},
    ))
    if len(users) != 2000:
        raise RuntimeError(f"Expected exactly 2000 approved non-owner users, found {len(users)}")

    d_ids = {u.get("designation_id") for u in users if u.get("designation_id")}
    d_map = {
        d["id"]: d
        for d in db.designations.find({"company_id": company_id, "id": {"$in": list(d_ids)}}, {"_id": 0, "id": 1, "is_admin": 1})
    }
    non_admin_users = [u for u in users if not d_map.get(u.get("designation_id"), {}).get("is_admin", False)]
    if len(non_admin_users) != 2000:
        raise RuntimeError(f"Expected 2000 non-admin users, found {len(non_admin_users)}")

    random.seed(2600)
    random.shuffle(non_admin_users)
    tokens = [(u["id"], mint_token(u["id"], company_id)) for u in non_admin_users]

    site_ids = setup.get("site_ids") or []
    if not site_ids:
        raise RuntimeError("setup_stage.json missing site_ids")

    sample_party_id = verify.get("api_validation", {}).get("party_ledger", {}).get("party_id")
    if not sample_party_id:
        raise RuntimeError("Missing fixture sample party_id for ledger route")

    bill_sample_idx = [0, 1, 7, 11, 101, 499, 999, 1000, 5001, 12345, 49999, 99999, 199999, 299999, 399999, 499999, 599999]
    bill_ids = [deterministic_id(run_id, "bills", i) for i in bill_sample_idx]

    return {
        "company_id": company_id,
        "company_code": company["code"],
        "company_name": company.get("name"),
        "bank_id": selected_bank_id,
        "site_ids": site_ids,
        "party_id": sample_party_id,
        "tokens": tokens,
        "bill_ids": bill_ids,
    }


def choose_op() -> str:
    r = random.random()
    if r < 0.175:
        return "bills_list"
    if r < 0.35:
        return "payments_list"
    if r < 0.525:
        return "expenses_list"
    if r < 0.70:
        return "receipts_list"
    if r < 0.80:
        return "bill_detail"
    if r < 0.90:
        return "dashboard_stats"
    if r < 0.95:
        return "bank_book"
    if r < 0.99:
        return "party_ledger"
    return "expense_write_cash_1"


async def run_stage(vu: int, duration_s: int, label: str) -> dict[str, Any]:
    base_url, mongo_url, db_name = helper_env()
    run_id, run_dir = run_ctx()
    assert_env_guard(base_url, mongo_url)

    setup, verification = load_manifests(run_dir)
    client = pymongo.MongoClient(mongo_url)
    db = client[db_name]
    ctx = build_context(db, run_id, setup, verification)
    # Previous stages made real, recorded ₹1 cash writes. Count their source
    # journal explicitly; never compare a later stage to the untouched seed only.
    prior_writes = list(db.expenses.find({"company_id": ctx["company_id"], "remarks": {"$regex": f"^CAP98\\|{run_id}\\|"}},
                                        {"_id": 0, "id": 1, "amount": 1, "is_cash": 1, "bank_account_id": 1}))
    if any(row.get("amount") != 1 or row.get("is_cash") is not True or row.get("bank_account_id") for row in prior_writes):
        raise RuntimeError("Previous load-write journal has invalid money/source fields")
    prior_write_count = len(prior_writes)
    stage_prefix = f"CAP98|{run_id}|{label}|"
    if any(row.get("remarks", "").startswith(stage_prefix) for row in db.expenses.find({"company_id": ctx["company_id"], "remarks": {"$regex": "^" + re.escape(stage_prefix)}}, {"_id": 0, "remarks": 1}).limit(1)):
        raise RuntimeError("Load label already has writes; use a unique label, never overwrite earlier evidence")
    story_before = story_fingerprint(db)
    stage_started_at = iso_now()

    stage_file, index_file = stage_paths(run_dir, label, vu)

    timeout = aiohttp.ClientTimeout(total=25)
    connector = aiohttp.TCPConnector(limit=0, limit_per_host=0)

    lat_ms: dict[str, list[float]] = defaultdict(list)
    successful_lat_ms: dict[str, list[float]] = defaultdict(list)
    lat_cold_ms: dict[str, list[float]] = defaultdict(list)
    lat_warm_ms: dict[str, list[float]] = defaultdict(list)
    bytes_by_route: Counter[str] = Counter()
    statuses: Counter[str] = Counter()
    errors: Counter[str] = Counter()
    validation_failures: list[dict[str, Any]] = []
    write_results: list[dict[str, Any]] = []
    transport_samples: list[dict[str, Any]] = []
    route_first_seen: set[str] = set()

    started_users: set[str] = set()
    served_users: set[str] = set()
    user_seq: defaultdict[str, int] = defaultdict(int)

    inflight = 0
    peak_inflight = 0
    inflight_lock = asyncio.Lock()

    total_samples = 0
    unexpected_failures = 0
    stop_flag = False
    stop_reason = "completed"
    monitor_samples: list[dict[str, Any]] = []
    health_fail_streak = 0
    health_samples: list[dict[str, Any]] = []

    started_at_monotonic = time.monotonic()

    async def mark_inflight(delta: int):
        nonlocal inflight, peak_inflight
        async with inflight_lock:
            inflight += delta
            if inflight > peak_inflight:
                peak_inflight = inflight

    async def note_validation(route: str, issue: str, status: int | None = None, body: str = "", kind: str = "data_integrity"):
        if len(validation_failures) >= 400:
            return
        validation_failures.append(
            {
                "route": route,
                "status": status,
                "issue": issue,
                "kind": kind,
                "body": safe_snip(body),
                "at": iso_now(),
            }
        )

    async def monitor_task(session: aiohttp.ClientSession):
        nonlocal stop_flag, stop_reason, health_fail_streak
        while not stop_flag:
            rs = resource_snapshot()
            monitor_samples.append(rs)
            if rs["memory_pct"] >= 85:
                stop_flag = True
                stop_reason = f"resource_abort:memory_pct={rs['memory_pct']}"
                break
            if rs["disk_free"] < (1 << 30):
                stop_flag = True
                stop_reason = "resource_abort:disk_free_lt_1GiB"
                break

            try:
                async with session.get(f"{base_url}/api/health", timeout=10) as hr:
                    htxt = await hr.text()
                    ok = hr.status == 200
                    health_samples.append({"ts": iso_now(), "status": hr.status})
                    if ok:
                        health_fail_streak = 0
                    else:
                        health_fail_streak += 1
                        await note_validation("health", "health probe non-200", hr.status, htxt, kind="transport")
            except Exception as ex:
                health_fail_streak += 1
                health_samples.append({"ts": iso_now(), "status": f"ERR:{type(ex).__name__}"})

            if health_fail_streak >= 2:
                stop_flag = True
                stop_reason = "resource_abort:health_unreachable_2x"
                break

            await asyncio.sleep(1)

    async def health_probe_task(session: aiohttp.ClientSession):
        # dedicated 5-second probe cadence per requirement
        while not stop_flag:
            await asyncio.sleep(5)
            if stop_flag:
                break
            try:
                async with session.get(f"{base_url}/api/health", timeout=10) as hr:
                    _ = await hr.text()
                    health_samples.append({"ts": iso_now(), "status_5s": hr.status})
            except Exception as ex:
                health_samples.append({"ts": iso_now(), "status_5s": f"ERR:{type(ex).__name__}"})

    async def one_request(session: aiohttp.ClientSession, uid: str, tok: str):
        nonlocal total_samples, unexpected_failures, stop_flag, stop_reason

        op = choose_op()
        headers = {"Authorization": f"Bearer {tok}", "Content-Type": "application/json"}
        method = "GET"
        path = ""
        payload = None

        if op == "bills_list":
            path = "/api/bills?limit=50&include_total=false"
        elif op == "payments_list":
            path = "/api/payments?limit=50&include_total=false"
        elif op == "expenses_list":
            path = "/api/expenses?limit=50&include_total=false"
        elif op == "receipts_list":
            path = "/api/govt-receipts?limit=50&include_total=false"
        elif op == "bill_detail":
            bill_id = random.choice(ctx["bill_ids"])
            path = f"/api/bills/{bill_id}"
        elif op == "dashboard_stats":
            path = "/api/dashboard/stats?from_date=2026-01-01&to_date=2026-03-31"
        elif op == "bank_book":
            path = f"/api/reports/bank-book?bank_account_id={ctx['bank_id']}&from_date=2026-01-01&to_date=2026-03-31"
        elif op == "party_ledger":
            path = f"/api/ledgers/{ctx['party_id']}?from_date=2026-01-01&to_date=2026-03-31"
        else:
            method = "POST"
            path = "/api/expenses"
            user_seq[uid] += 1
            seq = user_seq[uid]
            op_tag = f"CAP98|{run_id}|{label}|{uid}|{seq}"
            payload = {
                "expense_date": "2026-03-15",
                "site_id": random.choice(ctx["site_ids"]),
                "category": "misc",
                "description": f"load-cash-write-{seq}",
                "party_id": None,
                "bank_account_id": None,
                "is_cash": True,
                "amount": 1,
                "remarks": op_tag,
            }

        await mark_inflight(+1)
        t0 = time.perf_counter()
        body_text = ""
        status = None
        try:
            if method == "GET":
                async with session.get(f"{base_url}{path}", headers=headers) as resp:
                    body_text = await resp.text()
                    status = resp.status
            else:
                async with session.post(f"{base_url}{path}", headers=headers, json=payload) as resp:
                    body_text = await resp.text()
                    status = resp.status
        except Exception as ex:
            dt = (time.perf_counter() - t0) * 1000
            lat_ms[op].append(dt)
            errors[f"{op}:EXC:{type(ex).__name__}"] += 1
            total_samples += 1
            unexpected_failures += 1
            await mark_inflight(-1)
            if len(validation_failures) < 400:
                await note_validation(op, f"request exception {type(ex).__name__}", kind="transport")
            return

        dt = (time.perf_counter() - t0) * 1000
        lat_ms[op].append(dt)
        if op not in route_first_seen:
            route_first_seen.add(op)
            lat_cold_ms[op].append(dt)
        else:
            lat_warm_ms[op].append(dt)

        bytes_by_route[op] += len(body_text.encode("utf-8", errors="ignore"))
        statuses[f"{op}:{status}"] += 1
        total_samples += 1

        if status not in EXPECTED_STATUS[op]:
            unexpected_failures += 1
            await note_validation(op, "unexpected status", status, body_text, kind="transport")
            if len(transport_samples) < 10:
                transport_samples.append({"status": status, "route": op, "headers": {k: resp.headers.get(k) for k in ["server", "cf-ray", "cf-mitigated", "retry-after", "content-type", "x-request-id"]}})
            if status == 429 and "Just a moment" in body_text:
                stop_flag = True
                stop_reason = "gateway_blocked:429_html_challenge"
            await mark_inflight(-1)
            return

        j = None
        try:
            j = json.loads(body_text) if body_text else {}
        except Exception:
            unexpected_failures += 1
            await note_validation(op, "non-json response", status, body_text)
            await mark_inflight(-1)
            return

        # Response validation (not just HTTP 200)
        response_failed = False
        if op in {"bills_list", "payments_list", "expenses_list", "receipts_list"}:
            key = {
                "bills_list": "bills",
                "payments_list": "payments",
                "expenses_list": "expenses",
                "receipts_list": "receipts",
            }[op]
            rows = (j or {}).get(key, []) if isinstance(j, dict) else []
            if not isinstance(rows, list):
                response_failed = True
                await note_validation(op, f"{key} is not list", status, body_text)
            elif len(rows) != 50:
                response_failed = True
                await note_validation(op, f"{key} must contain 50 rows for this fixture", status, body_text)
            elif rows:
                if any(row.get("company_id") != ctx["company_id"] for row in rows):
                    response_failed = True
                    await note_validation(op, "cross-company row detected", status, body_text)
        elif op == "bill_detail":
            bill = (j or {}).get("bill", {}) if isinstance(j, dict) else {}
            if not bill:
                response_failed = True
                await note_validation(op, "bill object missing", status, body_text)
            else:
                if bill.get("company_id") != ctx["company_id"]:
                    response_failed = True
                    await note_validation(op, "bill company mismatch", status, body_text)
                if bill.get("id") != bill_id or bill.get("grand_total") != 100:
                    response_failed = True
                    await note_validation(op, "bill id/amount does not match the seeded invoice", status, body_text)
        elif op == "dashboard_stats":
            if not isinstance(j, dict) or "bills" not in j or "payments" not in j or "expenses" not in j:
                response_failed = True
                await note_validation(op, "dashboard payload missing aggregates", status, body_text)
        elif op == "bank_book":
            banks = (j or {}).get("banks", []) if isinstance(j, dict) else []
            if not banks:
                response_failed = True
                await note_validation(op, "bank list empty", status, body_text)
            else:
                b0 = banks[0]
                if b0.get("bank_id") != ctx["bank_id"]:
                    response_failed = True
                    await note_validation(op, "bank id mismatch", status, body_text)
                if b0.get("closing_balance") != 6_000_000:
                    response_failed = True
                    await note_validation(op, "closing_balance must remain 6000000", status, body_text)
        elif op == "party_ledger":
            summary = (j or {}).get("summary", {}) if isinstance(j, dict) else {}
            if not summary or summary.get("closing_balance") != 20_000:
                response_failed = True
                await note_validation(op, "ledger closing must remain 20000", status, body_text)
        elif op == "expense_write_cash_1":
            expense = (j or {}).get("expense", {}) if isinstance(j, dict) else {}
            if not expense:
                response_failed = True
                await note_validation(op, "expense object missing", status, body_text)
            else:
                cid_ok = expense.get("company_id") == ctx["company_id"]
                amt_ok = float(expense.get("amount", -1)) == 1.0
                cash_ok = expense.get("is_cash") is True and not expense.get("bank_account_id")
                if not (cid_ok and amt_ok and cash_ok):
                    response_failed = True
                    await note_validation(op, "expense write financial/company invariant failed", status, body_text)
                else:
                    write_results.append(
                        {
                            "id": expense.get("id"),
                            "company_id": expense.get("company_id"),
                            "amount": expense.get("amount"),
                            "is_cash": expense.get("is_cash"),
                            "remarks": expense.get("remarks", "")[:120],
                        }
                    )

        if response_failed:
            unexpected_failures += 1
        else:
            served_users.add(uid)
            successful_lat_ms[op].append((time.perf_counter() - t0) * 1000)

        await mark_inflight(-1)

    async def worker(worker_idx: int, session: aiohttp.ClientSession):
        nonlocal stop_flag, stop_reason
        uid, tok = ctx["tokens"][worker_idx % len(ctx["tokens"])]
        started_users.add(uid)
        while not stop_flag and (time.monotonic() - started_at_monotonic) < duration_s:
            await one_request(session, uid, tok)
            if not stop_flag and total_samples >= 20:
                err_ratio = unexpected_failures / max(total_samples, 1)
                if err_ratio > 0.05:
                    stop_flag = True
                    stop_reason = f"resource_abort:unexpected_error_ratio={err_ratio:.4f}"
                    break
            await asyncio.sleep(random.uniform(1, 3))

    async with aiohttp.ClientSession(timeout=timeout, connector=connector) as session:
        monitors = [
            asyncio.create_task(monitor_task(session)),
            asyncio.create_task(health_probe_task(session)),
        ]
        workers = [asyncio.create_task(worker(i, session)) for i in range(vu)]

        try:
            await asyncio.gather(*workers)
        finally:
            stop_flag = True
            for t in workers:
                if not t.done():
                    t.cancel()
            await asyncio.gather(*workers, return_exceptions=True)

            for m in monitors:
                if not m.done():
                    m.cancel()
            await asyncio.gather(*monitors, return_exceptions=True)

        measured_load_elapsed = round(time.monotonic() - started_at_monotonic, 3)
        # recovery wait: server may still process cancelled inflight work
        recovery = {"checks": []}
        for _ in range(10):
            try:
                async with session.get(f"{base_url}/api/health", timeout=10) as hr:
                    _ = await hr.text()
                    recovery["checks"].append({"ts": iso_now(), "status": hr.status})
                    if hr.status == 200:
                        if len(recovery["checks"]) >= 2 and recovery["checks"][-2]["status"] == 200:
                            recovery["recovered"] = True
                            break
            except Exception as ex:
                recovery["checks"].append({"ts": iso_now(), "status": f"ERR:{type(ex).__name__}"})
            await asyncio.sleep(2)

    elapsed = round(time.monotonic() - started_at_monotonic, 3)
    story_after = story_fingerprint(db)
    persisted_writes = list(db.expenses.find({"company_id": ctx["company_id"], "remarks": {"$regex": "^" + re.escape(stage_prefix)}}, {"_id": 0, "id": 1, "amount": 1, "is_cash": 1, "bank_account_id": 1, "remarks": 1}))
    acknowledged_ids = [row["id"] for row in write_results]
    persisted_ids = [row["id"] for row in persisted_writes]
    writes_verified = (len(acknowledged_ids) == len(set(acknowledged_ids))
                       and set(acknowledged_ids) == set(persisted_ids)
                       and len({row["remarks"] for row in persisted_writes}) == len(persisted_writes)
                       and all(row["amount"] == 1 and row["is_cash"] is True and not row.get("bank_account_id") for row in persisted_writes))
    if not writes_verified:
        await note_validation("expense_write_cash_1", "Acknowledged/source write journal mismatch or duplicate operation")
    if story_before != story_after:
        await note_validation("story_guard", "JO2026 source/master content changed during load")

    # post checks: bank should remain 6m despite cash writes
    post_bank_closing = None
    post_bank_status = None
    try:
        uid0, tok0 = ctx["tokens"][0]
        hdr = {"Authorization": f"Bearer {tok0}", "Content-Type": "application/json"}
        async with aiohttp.ClientSession(timeout=timeout, connector=aiohttp.TCPConnector(limit=20, limit_per_host=20)) as ps:
            async with ps.get(
                f"{base_url}/api/reports/bank-book?bank_account_id={ctx['bank_id']}&from_date=2026-01-01&to_date=2026-03-31",
                headers=hdr,
            ) as br:
                post_bank_status = br.status
                bj = json.loads(await br.text()) if br.status == 200 else {}
                banks = bj.get("banks", []) if isinstance(bj, dict) else []
                if banks:
                    post_bank_closing = banks[0].get("closing_balance")
    except Exception:
        post_bank_status = "EXC"

    # Optional dashboard expected count checks
    dashboard_expected = {
        "bills": TARGET_COUNTS["bills"],
        "payments": TARGET_COUNTS["payments"],
        "expenses": TARGET_COUNTS["expenses"] + prior_write_count + len(write_results),
        "receipts": 36_000_000,
    }
    dashboard_observed = None
    try:
        uid0, tok0 = ctx["tokens"][0]
        hdr = {"Authorization": f"Bearer {tok0}", "Content-Type": "application/json"}
        async with aiohttp.ClientSession(timeout=timeout) as ds:
            async with ds.get(
                f"{base_url}/api/dashboard/stats?from_date=2026-01-01&to_date=2026-03-31",
                headers=hdr,
            ) as dr:
                dj = json.loads(await dr.text()) if dr.status == 200 else {}
                if isinstance(dj, dict):
                    dashboard_observed = {
                        "bills": dj.get("bills", {}).get("total"),
                        "payments": dj.get("payments", {}).get("total"),
                        "expenses": dj.get("expenses", {}).get("total"),
                        "receipts": dj.get("receipts", {}).get("total_amount"),
                        "status": dr.status,
                        "source": dj.get("_source", "live_or_cached"),
                    }
    except Exception:
        dashboard_observed = {"status": "EXC"}

    per_route = {}
    for route, vals in lat_ms.items():
        per_route[route] = {
            "count": len(vals),
            "p50_ms": pct(vals, 0.50),
            "p95_ms": pct(vals, 0.95),
            "p99_ms": pct(vals, 0.99),
            "bytes": int(bytes_by_route.get(route, 0)),
            "cold_p95_ms": pct(lat_cold_ms.get(route, []), 0.95),
            "warm_p95_ms": pct(lat_warm_ms.get(route, []), 0.95),
            "successful_count": len(successful_lat_ms.get(route, [])),
            "successful_p95_including_json_ms": pct(successful_lat_ms.get(route, []), 0.95),
        }

    read_lat = [v for r, vals in successful_lat_ms.items() if r in READ_ROUTES for v in vals]
    write_lat = [v for r, vals in successful_lat_ms.items() if r in WRITE_ROUTES for v in vals]
    unexpected_ratio = unexpected_failures / max(total_samples, 1)

    write_p95_ms = pct(write_lat, 0.95) if write_lat else None

    slo = {
        "stage_completed": stop_reason == "completed" and measured_load_elapsed >= duration_s and len(served_users) == vu,
        "read_p95_lt_2000ms": pct(read_lat, 0.95) < 2000 if read_lat else False,
        "write_p95_lt_3000ms": (write_p95_ms < 3000) if write_p95_ms is not None else True,
        "unexpected_failure_lt_1pct": unexpected_ratio < 0.01,
        "zero_financial_mismatch": (post_bank_closing == 6_000_000.0),
    }

    # dashboard drift check (investigate cache freshness instead of muting expectation)
    dashboard_mismatch = None
    if dashboard_observed and dashboard_observed.get("status") == 200 and isinstance(dashboard_observed.get("bills"), (int, float)):
        dashboard_mismatch = {
            "expected": dashboard_expected,
            "observed": dashboard_observed,
            "matches": {
                "bills": dashboard_observed["bills"] == dashboard_expected["bills"],
                "payments": dashboard_observed["payments"] == dashboard_expected["payments"],
                "expenses": dashboard_observed["expenses"] == dashboard_expected["expenses"],
                "receipts_amount": dashboard_observed["receipts"] == dashboard_expected["receipts"],
            },
        }
        if not all(dashboard_mismatch["matches"].values()):
            validation_failures.append(
                {
                    "route": "dashboard_stats",
                    "status": dashboard_observed.get("status"),
                    "issue": "dashboard aggregate mismatch vs seeded baseline (+writes); inspect cache/materialization freshness",
                    "body": safe_snip(json.dumps(dashboard_mismatch)),
                    "at": iso_now(),
                }
            )
    else:
        validation_failures.append({"route": "dashboard_stats", "issue": "Dashboard verification unavailable", "body": safe_snip(json.dumps(dashboard_observed)), "at": iso_now()})
    slo["zero_financial_mismatch"] = (post_bank_closing == 6_000_000.0 and writes_verified
                                      and not any(row.get("kind") != "transport" for row in validation_failures))

    significant_errors = (
        (not slo["stage_completed"])
        or (unexpected_ratio >= 0.01)
        or (not slo["read_p95_lt_2000ms"])
        or (write_p95_ms is not None and not slo["write_p95_lt_3000ms"])
        or (not slo["zero_financial_mismatch"])
        or bool(validation_failures)
    )

    result = {
        "measurement_version": 2,
        "run_id": run_id,
        "label": label,
        "vu_configured": vu,
        "duration_configured_s": duration_s,
        "started_at": stage_started_at,
        "prior_cash_write_count": prior_write_count,
        "base_url": base_url,
        "mongo_guard_local": True,
        "company": {
            "id": ctx["company_id"],
            "code": ctx["company_code"],
            "name": ctx["company_name"],
        },
        "counts_2m_verified": {
            "exact_2m_reached": verification.get("exact_2m_reached"),
            "total_core": verification.get("counts", {}).get("total_core"),
            "selected_bank_id": ctx["bank_id"],
        },
        "workload_mix": {
            "transaction_lists": "70% (bills/payments/expenses/receipts include_total=false)",
            "bill_detail": "10%",
            "dashboard_stats": "10%",
            "bank_book": "5%",
            "party_ledger": "4%",
            "cash_expense_write": "1%",
        },
        "connector": {"limit": 0, "limit_per_host": 0, "timeout_total_s": 25},
        "distinct_users_started": len(started_users),
        "distinct_users_successfully_served": len(served_users),
        "observed_users_pool_size": len(ctx["tokens"]),
        "client_inflight": {
            "peak": peak_inflight,
            "current_end": inflight,
            "server_inflight": "unavailable_without server-side instrumentation",
        },
        "elapsed_s": elapsed,
        "measured_load_interval_s": measured_load_elapsed,
        "throughput_rps": round(total_samples / max(measured_load_elapsed, 0.001), 3),
        "total_requests_observed": total_samples,
        "unexpected_failures": unexpected_failures,
        "unexpected_failure_ratio": round(unexpected_ratio, 6),
        "statuses": dict(statuses),
        "errors": dict(errors),
        "transport_samples": transport_samples,
        "route_metrics": per_route,
        "latency_basis": "Successful-response SLO includes JSON parsing/validation. Raw route latency includes HTTP/text decoding only. Cold/warm mean first/subsequent response, not a forced cache flush.",
        "resource_monitor": {
            "interval_s": 1,
            "samples": monitor_samples[-180:],
            "max_memory_pct": max((s["memory_pct"] for s in monitor_samples), default=0),
            "min_disk_free": min((s["disk_free"] for s in monitor_samples), default=0),
        },
        "health_probe": {
            "cadence_s": 5,
            "samples_tail": health_samples[-120:],
            "consecutive_fail_abort_threshold": 2,
        },
        "stop_reason": stop_reason,
        "recovery_after_cancel": recovery,
        "writes": {
            "successful_writes": len(write_results),
            "samples": write_results[:80],
            "all_acknowledged_ids": acknowledged_ids,
            "persisted_ids": persisted_ids,
            "source_journal_verified": writes_verified,
        },
        "story_guard": {"unchanged": story_before == story_after, "before": story_before, "after": story_after},
        "financial_invariants": {
            "post_bank_book_status": post_bank_status,
            "post_bank_closing_balance": post_bank_closing,
            "expected_bank_closing_balance": 6_000_000.0,
        },
        "dashboard_check": dashboard_mismatch,
        "validation_failures": validation_failures,
        "slo": {
            "proposed": {
                "reads_p95_lt_ms": 2000,
                "writes_p95_lt_ms": 3000,
                "unexpected_failure_ratio_lt": 0.01,
                "zero_financial_mismatch": True,
            },
            "actual": {
                "reads_p95_ms": pct(read_lat, 0.95),
                "writes_p95_ms": write_p95_ms,
                "writes_samples": len(write_lat),
                "unexpected_failure_ratio": round(unexpected_ratio, 6),
                "zero_financial_mismatch": slo["zero_financial_mismatch"],
            },
            "pass": slo,
        },
        "resource_abort_vs_slo": {
            "resource_abort": stop_reason.startswith("resource_abort:"),
            "slo_failure": not all(slo.values()),
        },
        "significant_errors": significant_errors,
        "finished_at": iso_now(),
    }

    stage_file.write_text(json.dumps(result, indent=2, default=str))

    index_file.parent.mkdir(parents=True, exist_ok=True)
    with index_file.open("a", encoding="utf-8") as fh:
        fh.write(
            json.dumps(
                {
                    "ts": iso_now(),
                    "run_id": run_id,
                    "label": label,
                    "vu": vu,
                    "duration_s": duration_s,
                    "stage_file": str(stage_file),
                    "stop_reason": stop_reason,
                    "unexpected_failure_ratio": round(unexpected_ratio, 6),
                    "slo_pass_all": bool(all(slo.values())),
                    "significant_errors": significant_errors,
                }
            )
            + "\n"
        )

    return {"stage_file": str(stage_file), "significant_errors": significant_errors, "result": result}


def main():
    parser = argparse.ArgumentParser(description="Capacity load driver for CAP protocol")
    parser.add_argument("--vu", type=int, required=True)
    parser.add_argument("--duration", type=int, required=True, help="seconds")
    parser.add_argument("--label", type=str, required=True)
    args = parser.parse_args()

    if args.vu < 1:
        raise SystemExit("--vu must be >= 1")
    if args.duration < 1 or args.duration > 300:
        raise SystemExit("--duration must be in [1, 300]")

    out = asyncio.run(run_stage(vu=args.vu, duration_s=args.duration, label=args.label))
    print(json.dumps({"stage_file": out["stage_file"], "significant_errors": out["significant_errors"]}, indent=2))
    if out["significant_errors"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
