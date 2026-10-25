"""Bounded deterministic bulk fixture loader for CAP97/LO2600.

CLI:
  --prepare : validate LO2600 identity, capture partial counts, clean only LO2600 transaction/derived collections
  --resume  : continue bulk seeding in bounded batches (<=1000) until done, stop on resource gates/time budget
  --verify  : validate exact counts, arithmetic via real APIs, FK integrity samples, and write evidence summaries
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Tuple

import pymongo
import requests
from dotenv import dotenv_values
from pymongo.errors import BulkWriteError


NS = uuid.UUID("3c7305f0-c157-4f27-97f7-f3fd6fb75d3b")
TARGETS = {
    "bills": 600_000,
    "stock_transactions": 600_000,
    "payments": 400_000,
    "govt_receipts": 200_000,
    "expenses": 200_000,
}
TARGET_TOTAL = sum(TARGETS.values())

COLLECTIONS_TO_CLEAN = [
    "bills",
    "stock_transactions",
    "payments",
    "govt_receipts",
    "expenses",
    "inventory_stock",
    "daily_summaries",
]


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def env() -> tuple[str, str, str]:
    f = dotenv_values("/app/frontend/.env")
    b = dotenv_values("/app/backend/.env")
    return f["REACT_APP_BACKEND_URL"].rstrip("/"), b["MONGO_URL"], b["DB_NAME"]


def run_ctx() -> tuple[str, Path]:
    rid = Path("/app/test_reports/capacity/LATEST_RUN_ID.txt").read_text().strip()
    rdir = Path("/app/test_reports/capacity") / rid
    rdir.mkdir(parents=True, exist_ok=True)
    return rid, rdir


def mint_token(user_id: str, company_id: str) -> str:
    import sys
    from dotenv import load_dotenv
    load_dotenv("/app/backend/.env", override=False)
    if "/app/backend" not in sys.path:
        sys.path.insert(0, "/app/backend")
    import auth
    return auth.create_access_token({"user_id": user_id, "company_id": company_id})


def resource_snapshot() -> dict[str, Any]:
    du = shutil.disk_usage("/app")
    mem_limit = None
    mem_used = None

    max_file = Path("/sys/fs/cgroup/memory.max")
    cur_file = Path("/sys/fs/cgroup/memory.current")
    if max_file.exists() and cur_file.exists():
        raw = max_file.read_text().strip()
        if raw.isdigit():
            mem_limit = int(raw)
            mem_used = int(cur_file.read_text().strip())

    if not mem_limit:
        total = avail = 1
        for ln in Path("/proc/meminfo").read_text().splitlines():
            if ln.startswith("MemTotal:"):
                total = int(ln.split()[1]) * 1024
            elif ln.startswith("MemAvailable:"):
                avail = int(ln.split()[1]) * 1024
        mem_limit = total
        mem_used = max(0, total - avail)

    mem_pct = (mem_used * 100.0) / max(mem_limit, 1)
    return {
        "ts": now_iso(),
        "cgroup_mem_used": mem_used,
        "cgroup_mem_limit": mem_limit,
        "mem_pct": round(mem_pct, 2),
        "disk_free": du.free,
        "disk_total": du.total,
    }


def gate_reason(base_url: str) -> tuple[bool, str, dict[str, Any]]:
    rs = resource_snapshot()
    if rs["mem_pct"] >= 85:
        return True, f"memory_gate:{rs['mem_pct']}", rs
    if rs["disk_free"] < (1 << 30):
        return True, f"disk_gate:{rs['disk_free']}", rs
    try:
        h = requests.get(f"{base_url}/api/health", timeout=15)
        if h.status_code != 200:
            return True, f"health_status:{h.status_code}", rs
    except Exception as ex:
        return True, f"health_error:{type(ex).__name__}", rs
    return False, "ok", rs


def load_setup_manifest(run_dir: Path) -> dict[str, Any]:
    p = run_dir / "setup_stage.json"
    if not p.exists():
        raise RuntimeError("setup_stage.json missing; cannot continue")
    return json.loads(p.read_text())


def assert_lo2600_identity(db, setup: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    cid = setup["company_id"]
    company = db.companies.find_one({"id": cid}, {"_id": 0})
    if not company:
        raise RuntimeError("LO2600 company missing")
    if company.get("code") != "LO2600":
        raise RuntimeError(f"Unexpected company code: {company.get('code')}")
    if company.get("name") != "Load Capacity Laboratory (SYNTHETIC TEMPORARY)":
        raise RuntimeError("Company name mismatch; refusing destructive clean")
    owner = db.users.find_one({"company_id": cid, "phone": "9000999000", "is_owner": True}, {"_id": 0})
    if not owner:
        raise RuntimeError("LO2600 owner 9000999000 missing")
    return company, owner


def get_seed_context(db, setup: dict[str, Any]) -> dict[str, Any]:
    cid = setup["company_id"]
    bank_id = setup["bank_id"]

    bank = db.bank_accounts.find_one({"id": bank_id, "company_id": cid}, {"_id": 0})
    if not bank:
        raise RuntimeError("Selected bank_id from setup manifest is not valid for LO2600")

    sites = list(db.sites.find({"company_id": cid, "id": {"$in": setup["site_ids"]}}, {"_id": 0, "id": 1, "project_id": 1, "is_office": 1}).sort("id", 1))
    if len(sites) < 6:
        raise RuntimeError("Expected at least 6 LO2600 sites from setup manifest")

    office_sites = [s for s in sites if s.get("is_office")]
    if not office_sites:
        raise RuntimeError("Office site not found for LO2600")
    office_project_id = office_sites[0]["project_id"]

    parties = list(db.parties.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1, "party_type": 1, "opening_balance": 1, "opening_balance_type": 1}).sort("id", 1).limit(1000))
    items = list(db.items.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1, "unit": 1}).sort("id", 1).limit(1000))
    users = list(db.users.find({"company_id": cid, "is_owner": False, "status": "approved"}, {"_id": 0, "id": 1}).sort("id", 1).limit(2000))

    if len(parties) != 1000 or len(items) != 1000 or len(users) != 2000:
        raise RuntimeError(f"Expected exact masters/users: parties={len(parties)} items={len(items)} users={len(users)}")

    if any(p.get("party_type") != "supplier" for p in parties):
        raise RuntimeError("Non-supplier party detected in first 1000; fixture assumptions invalid")

    return {
        "company_id": cid,
        "project_id": office_project_id,
        "site_ids": [s["id"] for s in sorted(sites, key=lambda x: x["id"])],
        "site_projects": {s["id"]: s["project_id"] for s in sites},
        "bank_id": bank_id,
        "parties": parties,
        "items": items,
        "users": users,
    }


def deterministic_id(run_id: str, coll: str, idx: int) -> str:
    return str(uuid.uuid5(NS, f"{run_id}|{coll}|{idx}"))


def get_paths(run_dir: Path) -> dict[str, Path]:
    return {
        "prepare": run_dir / "bulk_prepare_manifest.json",
        "progress": run_dir / "bulk_seed_progress.json",
        "summary": run_dir / "bulk_seed_summary.json",
        "resolution": run_dir / "iteration97_seed_resolution.json",
        "verification": run_dir / "bulk_seed_verification.json",
    }


def load_progress(paths: dict[str, Path], run_id: str, ctx: dict[str, Any]) -> dict[str, Any]:
    if paths["progress"].exists():
        progress = json.loads(paths["progress"].read_text())
        if progress.get("template_revision", 1) < 2:
            backup = paths["progress"].with_name("bulk_seed_progress_before_fk_template_fix.json")
            if not backup.exists():
                backup.write_text(json.dumps(progress, indent=2))
            progress.update({"template_revision": 2, "next_index": {name: 0 for name in TARGETS},
                             "inserted": {name: 0 for name in TARGETS}, "docs_committed": 0,
                             "batches_committed": 0, "status": "repair_and_resume"})
            persist_progress(paths, progress)
        return progress
    progress = {
        "run_id": run_id,
        "fixture_run_id": run_id,
        "template_revision": 2,
        "company_id": ctx["company_id"],
        "selected_bank_id": ctx["bank_id"],
        "targets": TARGETS,
        "next_index": {
            "bills": 0,
            "stock_transactions": 0,
            "payments": 0,
            "govt_receipts": 0,
            "expenses": 0,
        },
        "inserted": {
            "bills": 0,
            "stock_transactions": 0,
            "payments": 0,
            "govt_receipts": 0,
            "expenses": 0,
        },
        "batches_committed": 0,
        "docs_committed": 0,
        "max_mem_pct": 0.0,
        "min_disk_free": 1 << 62,
        "last_resource": None,
        "started_at": now_iso(),
        "updated_at": now_iso(),
        "status": "prepared",
    }
    paths["progress"].write_text(json.dumps(progress, indent=2))
    return progress


def persist_progress(paths: dict[str, Path], progress: dict[str, Any], rs: dict[str, Any] | None = None):
    progress["updated_at"] = now_iso()
    if rs:
        progress["last_resource"] = rs
        progress["max_mem_pct"] = max(progress.get("max_mem_pct", 0.0), rs.get("mem_pct", 0.0))
        progress["min_disk_free"] = min(progress.get("min_disk_free", 1 << 62), rs.get("disk_free", 1 << 62))
    paths["progress"].write_text(json.dumps(progress, indent=2))


def coll_counts(db, company_id: str) -> dict[str, int]:
    return {c: int(db[c].count_documents({"company_id": company_id})) for c in COLLECTIONS_TO_CLEAN}


def prepare_fixture(base_url: str, db, run_id: str, run_dir: Path) -> dict[str, Any]:
    setup = load_setup_manifest(run_dir)
    company, owner = assert_lo2600_identity(db, setup)
    ctx = get_seed_context(db, setup)
    paths = get_paths(run_dir)

    before = coll_counts(db, ctx["company_id"])
    prep = {
        "run_id": run_id,
        "started_at": now_iso(),
        "company": {"id": company["id"], "code": company["code"], "name": company["name"]},
        "owner": {"id": owner["id"], "phone": owner["phone"], "name": owner.get("name")},
        "selected_bank_id": ctx["bank_id"],
        "project_id": ctx["project_id"],
        "site_ids": ctx["site_ids"],
        "counts_before_cleanup": before,
        "cleanup_deleted": {},
    }

    for c in COLLECTIONS_TO_CLEAN:
        r = db[c].delete_many({"company_id": ctx["company_id"]})
        prep["cleanup_deleted"][c] = int(r.deleted_count)

    prep["counts_after_cleanup"] = coll_counts(db, ctx["company_id"])
    prep["finished_at"] = now_iso()
    prep["status"] = "prepared"
    paths["prepare"].write_text(json.dumps(prep, indent=2))

    progress = load_progress(paths, run_id, ctx)
    persist_progress(paths, progress)
    return prep


def _bill_doc(run_id: str, ctx: dict[str, Any], i: int) -> dict[str, Any]:
    pid = i % 1000
    sid = i % len(ctx["site_ids"])
    uid = i % len(ctx["users"])
    party = ctx["parties"][pid]
    item = ctx["items"][i % 1000]
    bill_date = "2026-01-15" if i % 3 == 0 else ("2026-02-15" if i % 3 == 1 else "2026-03-15")
    doc_id = deterministic_id(run_id, "bills", i)
    return {
        "id": doc_id,
        "company_id": ctx["company_id"],
        "bill_no": f"BILL{i+1:06d}/2026-27",
        "bill_date": bill_date,
        "bill_type": "supplier_bill",
        "site_id": ctx["site_ids"][sid],
        "project_id": ctx["site_projects"][ctx["site_ids"][sid]],
        "party_id": party["id"],
        "party_type": "supplier",
        "source_challan_id": None,
        "line_items": [{
            "item_id": item["id"],
            "track_inventory": True,
            "item_name": item["name"],
            "description": None,
            "unit": item.get("unit") or "nos",
            "quantity": 10.0,
            "rate": 10.0,
            "amount": 100.0,
            "tax_percent": 0.0,
            "tax_amount": 0.0,
            "total_amount": 100.0,
            "wp_stage_id": None,
        }],
        "subtotal": 100.0,
        "discount_type": "flat",
        "discount_value": 0.0,
        "discount_amount": 0.0,
        "transport_charge": 0.0,
        "labour_charge": 0.0,
        "other_charge": 0.0,
        "gst_percent": 0.0,
        "gst_amount": 0.0,
        "tax_amount": 0.0,
        "total_amount": 100.0,
        "grand_total": 100.0,
        "paid_amount": 100.0 if i < TARGETS["payments"] else 0.0,
        "due_date": bill_date,
        "retention_amount": 0.0,
        "remarks": f"{run_id}|BILL|{i}",
        "attachments": [],
        "checked_status": "unchecked",
        "is_audit": False,
        "created_by": ctx["users"][uid]["id"],
        "created_at": now_iso(),
        "updated_at": now_iso(),
        "fixture_run_id": run_id,
        "is_load_fixture": True,
    }


def _stock_txn_doc(run_id: str, ctx: dict[str, Any], i: int) -> dict[str, Any]:
    bill = _bill_doc(run_id, ctx, i)
    return {
        "id": deterministic_id(run_id, "stock_transactions", i),
        "company_id": ctx["company_id"],
        "txn_no": bill["bill_no"],
        "txn_type": "bill_receive",
        "txn_date": bill["bill_date"],
        "site_id": bill["site_id"],
        "project_id": bill["project_id"],
        "party_id": bill["party_id"],
        "source_bill_id": bill["id"],
        "items": [{
            "item_id": bill["line_items"][0]["item_id"],
            "item_name": bill["line_items"][0]["item_name"],
            "unit": bill["line_items"][0]["unit"],
            "quantity": 10.0,
            "rate": 10.0,
            "amount": 100.0,
            "wp_stage_id": None,
        }],
        "total_amount": 100.0,
        "remarks": f"Auto from Bill {bill['bill_no']}",
        "checked_status": "unchecked",
        "created_by": bill["created_by"],
        "created_at": bill["created_at"],
        "updated_at": bill["updated_at"],
        "fixture_run_id": run_id,
        "is_load_fixture": True,
    }


def _payment_doc(run_id: str, ctx: dict[str, Any], i: int) -> dict[str, Any]:
    party_idx = i % 1000
    bill_idx = i
    bill_id = deterministic_id(run_id, "bills", bill_idx)
    sid = i % len(ctx["site_ids"])
    uid = i % len(ctx["users"])
    pay_date = "2026-01-15" if i % 3 == 0 else ("2026-02-15" if i % 3 == 1 else "2026-03-15")
    return {
        "id": deterministic_id(run_id, "payments", i),
        "company_id": ctx["company_id"],
        "payment_no": f"PAY{i+1:06d}/2026-27",
        "payment_date": pay_date,
        "payment_type": "supplier",
        "site_id": ctx["site_ids"][sid],
        "project_id": ctx["site_projects"][ctx["site_ids"][sid]],
        "party_id": ctx["parties"][party_idx]["id"],
        "party_type": "supplier",
        "bank_account_id": ctx["bank_id"],
        "is_cash": False,
        "is_audit": True,
        "amount": 100.0,
        "reference_no": None,
        "bill_references": [bill_id],
        "remarks": f"{run_id}|PAY|{i}",
        "attachments": [],
        "checked_status": "unchecked",
        "source_module": None,
        "source_loan_id": None,
        "source_salary_slip_id": None,
        "created_by": ctx["users"][uid]["id"],
        "created_at": now_iso(),
        "updated_at": now_iso(),
        "fixture_run_id": run_id,
        "is_load_fixture": True,
    }


def _receipt_doc(run_id: str, ctx: dict[str, Any], i: int) -> dict[str, Any]:
    sid = i % len(ctx["site_ids"])
    uid = i % len(ctx["users"])
    rec_date = "2026-01-15" if i % 3 == 0 else ("2026-02-15" if i % 3 == 1 else "2026-03-15")
    return {
        "id": deterministic_id(run_id, "govt_receipts", i),
        "company_id": ctx["company_id"],
        "receipt_no": f"REC{i+1:06d}/2026-27",
        "receipt_date": rec_date,
        "site_id": ctx["site_ids"][sid],
        "project_id": ctx["site_projects"][ctx["site_ids"][sid]],
        "ra_bill_no": f"{run_id}-RA-{i}",
        "expected_amount": 200.0,
        "gross_amount": 200.0,
        "tds_deduction": 10.0,
        "gst_deduction": 10.0,
        "retention_deduction": 0.0,
        "other_deduction": 0.0,
        "net_amount": 180.0,
        "pending_amount": 0.0,
        "payment_mode": "bank",
        "cheque_no": None,
        "bank_account_id": ctx["bank_id"],
        "remarks": f"{run_id}|REC|{i}",
        "attachments": [],
        "checked_status": "unchecked",
        "created_by": ctx["users"][uid]["id"],
        "created_at": now_iso(),
        "updated_at": now_iso(),
        "fixture_run_id": run_id,
        "is_load_fixture": True,
    }


def _expense_doc(run_id: str, ctx: dict[str, Any], i: int) -> dict[str, Any]:
    sid = i % len(ctx["site_ids"])
    uid = i % len(ctx["users"])
    exp_date = "2026-01-15" if i % 3 == 0 else ("2026-02-15" if i % 3 == 1 else "2026-03-15")
    return {
        "id": deterministic_id(run_id, "expenses", i),
        "company_id": ctx["company_id"],
        "expense_no": f"EXP{i+1:06d}/2026-27",
        "expense_date": exp_date,
        "site_id": ctx["site_ids"][sid],
        "project_id": ctx["site_projects"][ctx["site_ids"][sid]],
        "category": "misc",
        "description": f"{run_id}-cash-exp-{i}",
        "party_id": None,
        "bank_account_id": None,
        "is_cash": True,
        "amount": 10.0,
        "remarks": f"{run_id}|EXP|{i}",
        "attachments": [],
        "checked_status": "unchecked",
        "created_by": ctx["users"][uid]["id"],
        "created_at": now_iso(),
        "updated_at": now_iso(),
        "fixture_run_id": run_id,
        "is_load_fixture": True,
    }


def _gen_docs(coll: str, run_id: str, ctx: dict[str, Any], start: int, end: int) -> Iterable[dict[str, Any]]:
    for i in range(start, end):
        if coll == "bills":
            yield _bill_doc(run_id, ctx, i)
        elif coll == "stock_transactions":
            yield _stock_txn_doc(run_id, ctx, i)
        elif coll == "payments":
            yield _payment_doc(run_id, ctx, i)
        elif coll == "govt_receipts":
            yield _receipt_doc(run_id, ctx, i)
        elif coll == "expenses":
            yield _expense_doc(run_id, ctx, i)
        else:
            raise RuntimeError(f"Unknown collection {coll}")


def commit_batch(db, coll: str, docs: List[dict[str, Any]]) -> tuple[int, int]:
    if not docs:
        return 0, 0
    ops = [pymongo.UpdateOne({"id": d["id"], "company_id": d["company_id"]}, {"$set": d}, upsert=True) for d in docs]
    res = db[coll].bulk_write(ops, ordered=False)
    up = int(res.bulk_api_result.get("nUpserted", 0))
    matched = int(res.bulk_api_result.get("nMatched", 0))
    return up, matched


def rebuild_inventory_stock(db, run_id: str, ctx: dict[str, Any]):
    db.inventory_stock.delete_many({"company_id": ctx["company_id"]})
    pipeline = [
        {"$match": {"company_id": ctx["company_id"], "fixture_run_id": run_id, "is_load_fixture": True, "txn_type": "bill_receive"}},
        {"$unwind": "$items"},
        {"$group": {
            "_id": {
                "company_id": "$company_id",
                "site_id": "$site_id",
                "item_id": "$items.item_id",
                "wp_stage_id": "$items.wp_stage_id",
                "item_name": "$items.item_name",
                "unit": "$items.unit",
            },
            "quantity": {"$sum": "$items.quantity"},
            "value": {"$sum": "$items.amount"},
        }},
    ]
    rows = list(db.stock_transactions.aggregate(pipeline, allowDiskUse=True))
    if not rows:
        return {"rows": 0, "quantity": 0, "value": 0}

    docs = []
    for r in rows:
        k = r["_id"]
        qty = float(r.get("quantity", 0) or 0)
        val = float(r.get("value", 0) or 0)
        docs.append({
            "id": str(uuid.uuid5(NS, f"{run_id}|inventory_stock|{k['site_id']}|{k['item_id']}|{k.get('wp_stage_id')}")),
            "company_id": ctx["company_id"],
            "site_id": k["site_id"],
            "item_id": k["item_id"],
            "wp_stage_id": k.get("wp_stage_id"),
            "item_name": k.get("item_name", ""),
            "unit": k.get("unit") or "nos",
            "quantity": qty,
            "value": round(val, 2),
            "avg_rate": round((val / qty) if qty else 0.0, 8),
            "min_stock": 0,
            "reorder_level": 0,
            "created_at": now_iso(),
            "updated_at": now_iso(),
            "fixture_run_id": run_id,
            "is_load_fixture": True,
        })

    for i in range(0, len(docs), 1000):
        db.inventory_stock.insert_many(docs[i:i+1000], ordered=False)

    return {
        "rows": len(docs),
        "quantity": round(sum(float(d["quantity"]) for d in docs), 3),
        "value": round(sum(float(d["value"]) for d in docs), 2),
    }


def resume_fixture(base_url: str, db, run_id: str, run_dir: Path, batch_size: int = 1000, time_budget_sec: int = 280) -> dict[str, Any]:
    setup = load_setup_manifest(run_dir)
    assert_lo2600_identity(db, setup)
    ctx = get_seed_context(db, setup)
    paths = get_paths(run_dir)
    progress = load_progress(paths, run_id, ctx)

    started = time.time()
    docs_since_gate = 0
    stop_reason = "targets_reached"

    order = ["bills", "stock_transactions", "payments", "govt_receipts", "expenses"]

    while True:
        if time.time() - started >= time_budget_sec:
            stop_reason = "time_budget_exceeded"
            break

        all_done = True
        for coll in order:
            tgt = TARGETS[coll]
            idx = int(progress["next_index"][coll])
            if idx >= tgt:
                continue
            all_done = False

            end = min(idx + batch_size, tgt)
            docs = list(_gen_docs(coll, run_id, ctx, idx, end))
            up, matched = commit_batch(db, coll, docs)

            progress["next_index"][coll] = end
            progress["inserted"][coll] = min(tgt, int(progress["inserted"][coll]) + up)
            progress["batches_committed"] = int(progress.get("batches_committed", 0)) + 1
            progress["docs_committed"] = int(progress.get("docs_committed", 0)) + (end - idx)
            progress["last_batch"] = {
                "collection": coll,
                "start": idx,
                "end": end,
                "upserted": up,
                "matched_existing": matched,
                "at": now_iso(),
            }
            docs_since_gate += (end - idx)

            if docs_since_gate >= 10_000:
                stop, reason, rs = gate_reason(base_url)
                persist_progress(paths, progress, rs)
                docs_since_gate = 0
                if stop:
                    stop_reason = reason
                    progress["status"] = "stopped_by_gate"
                    progress["stop_reason"] = reason
                    persist_progress(paths, progress, rs)
                    return {
                        "status": "stopped",
                        "reason": reason,
                        "progress_file": str(paths["progress"]),
                        "progress": progress,
                    }

            persist_progress(paths, progress)
            if time.time() - started >= time_budget_sec:
                stop_reason = "time_budget_exceeded"
                break

        if all_done:
            break
        if stop_reason == "time_budget_exceeded":
            break

    all_exact = all(int(progress["next_index"][c]) == TARGETS[c] for c in TARGETS)
    if all_exact:
        inv = rebuild_inventory_stock(db, run_id, ctx)
        progress["inventory_stock_rebuild"] = inv
        progress["status"] = "seeded_exact_2m"
    else:
        progress["status"] = "partial"

    progress["stop_reason"] = stop_reason
    progress["elapsed_sec_last_resume"] = round(time.time() - started, 2)
    persist_progress(paths, progress)

    return {
        "status": progress["status"],
        "reason": stop_reason,
        "progress_file": str(paths["progress"]),
        "progress": progress,
    }


def _api_session(base_url: str, db, company_id: str) -> requests.Session:
    owner = db.users.find_one({"company_id": company_id, "phone": "9000999000", "is_owner": True}, {"_id": 0, "id": 1})
    tok = mint_token(owner["id"], company_id)
    s = requests.Session()
    s.headers.update({"Authorization": f"Bearer {tok}", "Content-Type": "application/json"})
    return s


def _coll_stats(db, coll: str) -> dict[str, Any]:
    try:
        cs = db.command("collStats", coll)
        return {
            "count": cs.get("count"),
            "size": cs.get("size"),
            "storageSize": cs.get("storageSize"),
            "totalIndexSize": cs.get("totalIndexSize"),
            "nindexes": cs.get("nindexes"),
        }
    except Exception as ex:
        return {"error": str(ex)}


def verify_fixture(base_url: str, db, run_id: str, run_dir: Path) -> dict[str, Any]:
    setup = load_setup_manifest(run_dir)
    company, _ = assert_lo2600_identity(db, setup)
    ctx = get_seed_context(db, setup)
    paths = get_paths(run_dir)
    progress = json.loads(paths["progress"].read_text()) if paths["progress"].exists() else {}

    counts = {
        "bills": int(db.bills.count_documents({"company_id": ctx["company_id"], "fixture_run_id": run_id, "is_load_fixture": True})),
        "stock_transactions": int(db.stock_transactions.count_documents({"company_id": ctx["company_id"], "fixture_run_id": run_id, "is_load_fixture": True, "txn_type": "bill_receive"})),
        "payments": int(db.payments.count_documents({"company_id": ctx["company_id"], "fixture_run_id": run_id, "is_load_fixture": True})),
        "govt_receipts": int(db.govt_receipts.count_documents({"company_id": ctx["company_id"], "fixture_run_id": run_id, "is_load_fixture": True})),
        "expenses": int(db.expenses.count_documents({"company_id": ctx["company_id"], "fixture_run_id": run_id, "is_load_fixture": True})),
    }
    counts["total_core"] = int(sum(counts[k] for k in ["bills", "stock_transactions", "payments", "govt_receipts", "expenses"]))

    inv_agg = list(db.inventory_stock.aggregate([
        {"$match": {"company_id": ctx["company_id"], "fixture_run_id": run_id, "is_load_fixture": True}},
        {"$group": {"_id": None, "qty": {"$sum": "$quantity"}, "value": {"$sum": "$value"}, "rows": {"$sum": 1}}},
    ]))
    inv_sum = inv_agg[0] if inv_agg else {"qty": 0, "value": 0, "rows": 0}

    api = _api_session(base_url, db, ctx["company_id"])
    bank_r = api.get(f"{base_url}/api/reports/bank-book", params={"bank_account_id": ctx["bank_id"], "from_date": "2026-01-01", "to_date": "2026-03-31"}, timeout=60)
    bank_j = bank_r.json() if bank_r.status_code == 200 else {"error": bank_r.text[:300]}
    bank_closing = None
    if bank_r.status_code == 200 and bank_j.get("banks"):
        bank_closing = bank_j["banks"][0].get("closing_balance")

    sample_party = ctx["parties"][0]["id"]
    led_r = api.get(f"{base_url}/api/ledgers/{sample_party}", timeout=60)
    led_j = led_r.json() if led_r.status_code == 200 else {"error": led_r.text[:300]}
    party_closing = led_j.get("summary", {}).get("closing_balance") if led_r.status_code == 200 else None

    bills_r = api.get(f"{base_url}/api/bills?limit=50&include_total=false", timeout=60)
    bills_j = bills_r.json() if bills_r.status_code == 200 else {"error": bills_r.text[:300]}
    bills_len = len(bills_j.get("bills", [])) if isinstance(bills_j, dict) else -1

    fk_payment_ok = 0
    pay_samples = list(db.payments.find({"company_id": ctx["company_id"], "fixture_run_id": run_id}, {"_id": 0, "id": 1, "party_id": 1, "bill_references": 1}).sort("id", 1).limit(10))
    for p in pay_samples:
        b_id = (p.get("bill_references") or [None])[0]
        if not b_id:
            continue
        b = db.bills.find_one({"company_id": ctx["company_id"], "id": b_id}, {"_id": 0, "party_id": 1})
        if b and b.get("party_id") == p.get("party_id"):
            fk_payment_ok += 1

    fk_stock_ok = 0
    st_samples = list(db.stock_transactions.find({"company_id": ctx["company_id"], "fixture_run_id": run_id, "txn_type": "bill_receive"}, {"_id": 0, "source_bill_id": 1}).sort("id", 1).limit(10))
    for st in st_samples:
        if db.bills.find_one({"company_id": ctx["company_id"], "id": st.get("source_bill_id")}, {"_id": 0, "id": 1}):
            fk_stock_ok += 1

    stats = {c: _coll_stats(db, c) for c in ["bills", "stock_transactions", "payments", "govt_receipts", "expenses", "inventory_stock"]}

    exact = (
        counts["bills"] == TARGETS["bills"] and
        counts["stock_transactions"] == TARGETS["stock_transactions"] and
        counts["payments"] == TARGETS["payments"] and
        counts["govt_receipts"] == TARGETS["govt_receipts"] and
        counts["expenses"] == TARGETS["expenses"] and
        counts["total_core"] == TARGET_TOTAL
    )

    verification = {
        "run_id": run_id,
        "verified_at": now_iso(),
        "company": {"id": company["id"], "code": company["code"], "name": company["name"]},
        "selected_bank_id": ctx["bank_id"],
        "counts": counts,
        "target_counts": TARGETS,
        "target_total_core": TARGET_TOTAL,
        "exact_2m_reached": exact,
        "inventory_stock_aggregation": {
            "rows": int(inv_sum.get("rows", 0)),
            "total_quantity": float(inv_sum.get("qty", 0)),
            "total_value": float(inv_sum.get("value", 0)),
        },
        "api_validation": {
            "bank_book": {
                "status": bank_r.status_code,
                "closing_balance": bank_closing,
                "expected_closing_balance": 6_000_000,
            },
            "party_ledger": {
                "status": led_r.status_code,
                "party_id": sample_party,
                "closing_balance": party_closing,
                "expected_closing_balance": 20_000,
            },
            "bills_list": {
                "status": bills_r.status_code,
                "returned_rows": bills_len,
                "limit": 50,
                "include_total": False,
            },
        },
        "fk_samples": {
            "payments_billref_valid": fk_payment_ok,
            "stocktxn_source_bill_valid": fk_stock_ok,
            "sample_size_each": 10,
        },
        "collection_stats": stats,
        "resource_progress": {
            "max_mem_pct": progress.get("max_mem_pct"),
            "min_disk_free": progress.get("min_disk_free"),
            "last_resource": progress.get("last_resource"),
            "batches_committed": progress.get("batches_committed"),
            "docs_committed": progress.get("docs_committed"),
        },
    }

    paths["verification"].write_text(json.dumps(verification, indent=2, default=str))

    # Immutable summary: keep first write immutable; write timestamped sibling if exists.
    if not paths["summary"].exists():
        paths["summary"].write_text(json.dumps(verification, indent=2, default=str))
        summary_path = paths["summary"]
    else:
        summary_path = run_dir / f"bulk_seed_summary_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.json"
        summary_path.write_text(json.dumps(verification, indent=2, default=str))

    prev_resolution = {}
    if paths["resolution"].exists():
        try:
            prev_resolution = json.loads(paths["resolution"].read_text())
        except Exception:
            prev_resolution = {}

    resolution = {
        **prev_resolution,
        "run_id": run_id,
        "updated_at": now_iso(),
        "mode": "bulk_fixture_seed_resolution",
        "selected_bank_id": ctx["bank_id"],
        "actual_counts": counts,
        "exact_2m_reached": exact,
        "api_results": verification["api_validation"],
        "fk_samples": verification["fk_samples"],
        "hardware": resource_snapshot(),
        "progress_file": str(paths["progress"]),
        "summary_file": str(summary_path),
        "verification_file": str(paths["verification"]),
    }
    paths["resolution"].write_text(json.dumps(resolution, indent=2, default=str))

    failures = []
    if not exact:
        failures.append("Exact two-million core document target not reached")
    if inv_sum.get("qty") != 6_000_000 or inv_sum.get("value") != 60_000_000:
        failures.append("Stock source totals do not match independent fixture expectations")
    if bank_r.status_code != 200 or bank_closing != 6_000_000:
        failures.append(f"Bank book mismatch: status={bank_r.status_code}, actual={bank_closing}, expected=6000000")
    if led_r.status_code != 200 or party_closing != 20_000:
        failures.append(f"Party ledger mismatch: status={led_r.status_code}, actual={party_closing}, expected=20000")
    if bills_r.status_code != 200 or bills_len != 50:
        failures.append("Bounded bill API did not return exactly 50 rows")
    if fk_payment_ok != 10 or fk_stock_ok != 10:
        failures.append("Source-link/party foreign key samples failed")
    if failures:
        raise AssertionError(json.dumps(failures, indent=2))

    return {
        "verification": verification,
        "resolution_file": str(paths["resolution"]),
        "summary_file": str(summary_path),
    }


def main():
    parser = argparse.ArgumentParser(description="CAP97 deterministic bulk fixture loader")
    parser.add_argument("--prepare", action="store_true")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--batch-size", type=int, default=1000)
    parser.add_argument("--time-budget-sec", type=int, default=280)
    args = parser.parse_args()

    if not (args.prepare or args.resume or args.verify):
        raise SystemExit("Use at least one of --prepare/--resume/--verify")

    base_url, mongo, dbn = env()
    run_id, run_dir = run_ctx()
    db = pymongo.MongoClient(mongo)[dbn]

    out: dict[str, Any] = {
        "run_id": run_id,
        "started_at": now_iso(),
        "actions": {"prepare": args.prepare, "resume": args.resume, "verify": args.verify},
    }

    if args.prepare:
        out["prepare"] = prepare_fixture(base_url, db, run_id, run_dir)
    if args.resume:
        out["resume"] = resume_fixture(base_url, db, run_id, run_dir, batch_size=min(1000, max(1, args.batch_size)), time_budget_sec=args.time_budget_sec)
    if args.verify:
        out["verify"] = verify_fixture(base_url, db, run_id, run_dir)

    out["finished_at"] = now_iso()
    print(json.dumps(out, indent=2, default=str))


if __name__ == "__main__":
    main()
