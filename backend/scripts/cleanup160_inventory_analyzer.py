"""Read-only cleanup inventory analyzer for iteration160.

Purpose:
- Build KEEP / DELETE_CANDIDATE / PROTECTED inventory for XX0000 only.
- Preserve proven journey chains from authoritative manifests.
- Explicitly detect known redundant PHAUD151 first-setup branch rows.
- Generate canonical SHA256 hashes for change-safety planning.

This script NEVER performs delete/update/insert operations.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
from collections import Counter, defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from bson import json_util
from dotenv import dotenv_values
from pymongo import MongoClient


TARGET_COMPANY_CODE = "XX0000"
TARGET_COMPANY_ID = "014a960f-19ad-41ef-9348-f27d67d563a1"

REPORT_DIR = Path("/app/test_reports")
REPORT_DIR.mkdir(parents=True, exist_ok=True)

MAIN_REPORT_PATH = REPORT_DIR / "cleanup160_inventory.json"
KEEP_JSON_PATH = REPORT_DIR / "cleanup160_keep.json"
KEEP_CSV_PATH = REPORT_DIR / "cleanup160_keep.csv"
DELETE_JSON_PATH = REPORT_DIR / "cleanup160_delete_candidates.json"
DELETE_CSV_PATH = REPORT_DIR / "cleanup160_delete_candidates.csv"
PROTECTED_JSON_PATH = REPORT_DIR / "cleanup160_protected.json"
PROTECTED_CSV_PATH = REPORT_DIR / "cleanup160_protected.csv"


AUTHORITATIVE_MANIFEST_PATHS = [
    "/app/test_reports/phaud120_manifest.json",
    "/app/test_reports/phaud124_manifest.json",
    "/app/test_reports/phaud138_permissions_manifest.json",
    "/app/test_reports/phaud151_payroll_manifest.json",
    "/app/test_reports/phaud155_manifest.json",
    "/app/test_reports/phaud156_manifest.json",
    "/app/test_reports/phaud159_manifest.json",
    "/app/test_reports/phase2_linked/phase2v114_manifest.iter115.json",
]

# Explicit clutter branch (request provided)
KNOWN_REDUNDANT_151_FIRST_BRANCH_IDS = {
    "9b32099a-2af9-4986-8665-ba8d95b465bc",  # party
    "9fd199aa-717a-408b-a4e5-38f5cc51a837",  # staff
    "566fdcdd-64b3-4729-8426-fd5b278b2e26",  # slip
    "64382536-8fc9-4130-bd4f-f6684557327b",  # native salary payment
    "fe228854-38d8-4bd2-a9a5-d0012d470fce",  # native salary payment
    "b7fbb886-34ec-4a91-9562-a684c9f335cf",  # main mirror payment
    "d3933276-8ed5-4916-9ade-967aaa63b6f3",  # main mirror payment
}


UUID_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$",
    re.IGNORECASE,
)


PROTECTED_COLLECTION_PREFIXES = (
    "users",
    "roles",
    "permissions",
    "designations",
    "settings",
    "config",
    "currency",
    "number",
    "salary_template",
    "system_office",
    "auth",
    "session",
    "audit",
    "command_",
    "idempotency",
    "global_mutation",
)

PROTECTED_COLLECTION_EXACT = {
    "users",
    "user_has_roles",
    "user_has_direct_permissions",
    "permissions_catalog",
    "designation_permissions",
    "designation_permission_overrides",
    "currencies",
    "numbering_settings",
    "company_settings",
    "salary_templates",
    "system_office",
    "audit_logs",
    "global_audit_logs",
    "business_command_journal",
    "business_command_context",
    "business_command_idempotency",
    "party_types",
    "payment_types",
    "bill_types",
    "number_series",
}

MASTER_COLLECTION_HINTS = {
    "projects",
    "sites",
    "parties",
    "items",
    "vehicles",
    "equipment",
    "salary_staff",
    "bank_accounts",
    "masters",
    "masters_items",
    "masters_units",
    "masters_equipment",
    "masters_vehicles",
}

KNOWN_TRANSACTION_COLLECTION_HINTS = {
    "bills",
    "challans",
    "payments",
    "expenses",
    "govt_receipts",
    "salary_slips",
    "salary_payments",
    "staff_advances",
    "staff_advance_settlements",
    "loan_payments",
    "loan_disbursements",
    "loans_v2",
    "fd_master",
    "bg_master",
    "fd_cash_movements",
    "p2_deals",
    "p2_receipts",
    "p2_expenses",
    "material_receipts",
    "material_transactions",
    "site_transfers",
    "stock_movements",
    "supplier_settlements",
    "bill_retention_events",
    "vehicle_fuel_entries",
    "vehicle_fuel_issues",
    "vehicle_fuel_returns",
}

TRANSACTION_LINK_FIELD_HINTS = (
    "source_",
    "linked_",
    "reverses_",
    "reverse_",
    "target_",
    "parent_",
    "native_",
    "main_",
)

TRANSACTION_LINK_FIELD_EXACT = {
    "id",
    "record_id",
    "slip_id",
    "bill_id",
    "loan_id",
    "advance_id",
    "payment_id",
    "receipt_id",
    "deal_id",
    "fd_id",
    "bg_id",
    "event_id",
    "assignment_id",
    "disbursement_id",
    "transaction_id",
}

MASTER_REF_FIELD_EXACT = {
    "company_id",
    "project_id",
    "site_id",
    "office_site_id",
    "party_id",
    "counterparty_party_id",
    "staff_party_id",
    "lender_party_id",
    "supplier_id",
    "item_id",
    "vehicle_id",
    "equipment_id",
    "staff_id",
    "bank_id",
    "bank_account_id",
}


def _is_uuid_like(value: Any) -> bool:
    return isinstance(value, str) and bool(UUID_RE.match(value.strip()))


def _canonical_hash(doc: dict[str, Any]) -> str:
    serialized = json_util.dumps(
        doc,
        json_options=json_util.CANONICAL_JSON_OPTIONS,
        sort_keys=True,
    )
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def _extract_company_id(doc: dict[str, Any]) -> str | None:
    for key in ("company_id", "companyId", "tenant_id", "tenantId"):
        val = doc.get(key)
        if isinstance(val, str) and val:
            return val
    return None


def _extract_doc_id(doc: dict[str, Any]) -> str:
    if isinstance(doc.get("id"), str) and doc["id"]:
        return doc["id"]
    if "_id" in doc:
        return str(doc["_id"])
    return "<missing-id>"


def _flatten_ids(obj: Any, prefix: str = "") -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = f"{prefix}.{k}" if prefix else k
            out.extend(_flatten_ids(v, p))
    elif isinstance(obj, list):
        for idx, v in enumerate(obj):
            p = f"{prefix}[{idx}]"
            out.extend(_flatten_ids(v, p))
    else:
        if _is_uuid_like(obj):
            out.append((prefix, obj.strip()))
    return out


def _collect_manifest_roots(path: Path) -> tuple[set[str], dict[str, Any]]:
    if not path.exists():
        return set(), {"path": str(path), "exists": False}
    payload = json.loads(path.read_text(encoding="utf-8"))
    refs = _flatten_ids(payload)
    roots = {v for _, v in refs}
    return roots, {
        "path": str(path),
        "exists": True,
        "root_id_count": len(roots),
    }


def _is_master_collection(name: str) -> bool:
    lname = name.lower()
    if lname in MASTER_COLLECTION_HINTS:
        return True
    return lname.startswith("masters")


def _is_known_transaction_collection(name: str) -> bool:
    lname = name.lower()
    if lname in KNOWN_TRANSACTION_COLLECTION_HINTS:
        return True
    return any(x in lname for x in ["payment", "expense", "receipt", "loan", "fd", "bg", "settlement", "transfer", "stock", "advance"])


def _is_protected_collection(name: str) -> bool:
    lname = name.lower()
    if lname in PROTECTED_COLLECTION_EXACT:
        return True
    return any(lname.startswith(pref) for pref in PROTECTED_COLLECTION_PREFIXES)


def _is_transaction_link_field(path: str) -> bool:
    key = path.split(".")[-1]
    key = re.sub(r"\[\d+\]", "", key)
    if key in TRANSACTION_LINK_FIELD_EXACT:
        return True
    return any(key.startswith(pref) for pref in TRANSACTION_LINK_FIELD_HINTS)


def _is_master_ref_field(path: str) -> bool:
    key = path.split(".")[-1]
    key = re.sub(r"\[\d+\]", "", key)
    return key in MASTER_REF_FIELD_EXACT


@dataclass
class DocRow:
    collection: str
    doc_id: str
    company_id: str | None
    hash_sha256: str
    is_master_collection: bool
    is_protected_collection: bool
    is_known_transaction_collection: bool
    txn_refs: set[str] = field(default_factory=set)
    master_refs: set[str] = field(default_factory=set)
    all_refs: set[str] = field(default_factory=set)


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    keys = sorted({k for r in rows for k in r.keys()})
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    env = dotenv_values("/app/backend/.env")
    mongo_url = env.get("MONGO_URL")
    db_name = env.get("DB_NAME")
    if not mongo_url or not db_name:
        raise RuntimeError("Missing MONGO_URL/DB_NAME in backend/.env")

    client = MongoClient(mongo_url)
    db = client[db_name]

    companies = list(db.companies.find({}, {"_id": 0, "id": 1, "code": 1, "name": 1, "status": 1}))
    target_company = next((c for c in companies if c.get("id") == TARGET_COMPANY_ID and c.get("code") == TARGET_COMPANY_CODE), None)

    collection_names = sorted(db.list_collection_names())

    # Manifest roots
    manifest_infos = []
    retained_root_ids: set[str] = set()
    for raw in AUTHORITATIVE_MANIFEST_PATHS:
        p = Path(raw)
        roots, info = _collect_manifest_roots(p)
        info["sample_ids"] = sorted(list(roots))[:20]
        manifest_infos.append(info)
        retained_root_ids.update(roots)

    # Add explicit keep IDs from instructions and preserve second branch ids from manifest
    retained_root_ids.update(
        {
            TARGET_COMPANY_ID,
            # preserved second setup branch from phaud151 manifest
            "64bd45eb-7281-4839-bbd8-265448cd6cf4",
            "6c40bab3-4756-4662-8fc9-d7992a203367",
            "6d087ca2-00bd-4920-ae74-a2acd340391a",
            "0aea0dab-98e5-44d7-9364-e55956d65671",
            "734e78bc-99cb-451d-97e6-35a8e26ee2e1",
            "e436b191-8d15-4cdc-b7e4-5762a506e7e2",
            "a8be107d-7c34-4ea1-b882-dc5d96d905d1",
        }
    )

    docs: list[DocRow] = []
    id_to_doc_indexes: defaultdict[str, list[int]] = defaultdict(list)
    ref_to_doc_indexes: defaultdict[str, list[int]] = defaultdict(list)
    collection_counts = []

    for coll in collection_names:
        total = db[coll].estimated_document_count()
        target_count = db[coll].count_documents({"company_id": TARGET_COMPANY_ID})
        collection_counts.append(
            {
                "collection": coll,
                "total_count": int(total),
                "target_company_count": int(target_count),
            }
        )

        if target_count == 0:
            continue

        cursor = db[coll].find({"company_id": TARGET_COMPANY_ID})
        for d in cursor:
            doc_id = _extract_doc_id(d)
            flattened = _flatten_ids(d)
            all_refs = {v for _, v in flattened}
            txn_refs = {v for path, v in flattened if _is_transaction_link_field(path)}
            master_refs = {v for path, v in flattened if _is_master_ref_field(path)}
            row = DocRow(
                collection=coll,
                doc_id=doc_id,
                company_id=_extract_company_id(d),
                hash_sha256=_canonical_hash(d),
                is_master_collection=_is_master_collection(coll),
                is_protected_collection=_is_protected_collection(coll),
                is_known_transaction_collection=_is_known_transaction_collection(coll),
                txn_refs=txn_refs,
                master_refs=master_refs,
                all_refs=all_refs,
            )
            idx = len(docs)
            docs.append(row)
            id_to_doc_indexes[doc_id].append(idx)
            for ref in txn_refs:
                ref_to_doc_indexes[ref].append(idx)

    # BFS over transaction links (no reverse master fan-out)
    keep_doc_indexes: set[int] = set()
    keep_ids = set(retained_root_ids)
    q = deque(retained_root_ids)

    while q:
        root = q.popleft()
        for idx in id_to_doc_indexes.get(root, []):
            if idx in keep_doc_indexes:
                continue
            keep_doc_indexes.add(idx)
            doc = docs[idx]
            if doc.doc_id not in keep_ids:
                keep_ids.add(doc.doc_id)
                q.append(doc.doc_id)
            for tx_ref in doc.txn_refs:
                if tx_ref not in keep_ids:
                    keep_ids.add(tx_ref)
                    q.append(tx_ref)
        for idx in ref_to_doc_indexes.get(root, []):
            if idx in keep_doc_indexes:
                continue
            keep_doc_indexes.add(idx)
            doc = docs[idx]
            if doc.doc_id not in keep_ids:
                keep_ids.add(doc.doc_id)
                q.append(doc.doc_id)
            for tx_ref in doc.txn_refs:
                if tx_ref not in keep_ids:
                    keep_ids.add(tx_ref)
                    q.append(tx_ref)

    # Forward master protections from kept docs only
    forward_master_ids: set[str] = set()
    for idx in keep_doc_indexes:
        forward_master_ids.update(docs[idx].master_refs)

    keep_rows: list[dict[str, Any]] = []
    delete_rows: list[dict[str, Any]] = []
    protected_rows: list[dict[str, Any]] = []

    branch_related_indexes: set[int] = set()
    for i, d in enumerate(docs):
        if d.doc_id in KNOWN_REDUNDANT_151_FIRST_BRANCH_IDS or d.all_refs.intersection(KNOWN_REDUNDANT_151_FIRST_BRANCH_IDS):
            branch_related_indexes.add(i)

    for i, d in enumerate(docs):
        base = {
            "collection": d.collection,
            "doc_id": d.doc_id,
            "company_id": d.company_id,
            "hash_sha256": d.hash_sha256,
            "txn_ref_hits": sorted(list(d.txn_refs.intersection(keep_ids))),
            "master_ref_hits": sorted(list(d.master_refs.intersection(forward_master_ids))),
        }

        is_keep = i in keep_doc_indexes or d.doc_id in retained_root_ids
        is_forward_master_keep = d.doc_id in forward_master_ids and d.is_master_collection

        if is_keep:
            reason = "manifest-root-or-transaction-dependency"
            if i in branch_related_indexes:
                reason = "KNOWN_REDUNDANT_BRANCH_BUT_PRESENT_IN_KEEP_GRAPH_REVIEW_MANUALLY"
            keep_rows.append({**base, "reason": reason})
            continue

        if is_forward_master_keep:
            keep_rows.append({**base, "reason": "forward-master-reference-from-kept-journey"})
            continue

        if i in branch_related_indexes:
            if d.is_protected_collection or d.collection in {"audit_logs", "business_commands", "business_command_journal", "business_command_idempotency"}:
                protected_rows.append({**base, "reason": "branch_related_but_protected_log_or_journal"})
            else:
                delete_rows.append({**base, "reason": "known_redundant_151_first_setup_branch"})
            continue

        if d.is_protected_collection:
            protected_rows.append({**base, "reason": "protected_collection"})
            continue

        if d.is_master_collection:
            protected_rows.append({**base, "reason": "unused_or_unmapped_master_protected"})
            continue

        if not d.is_known_transaction_collection:
            protected_rows.append({**base, "reason": "unknown_collection_semantics_protected"})
            continue

        delete_rows.append({**base, "reason": "unmapped_legacy_transaction_candidate"})

    # Branch proof details
    branch_proof = {
        "first_branch_ids": sorted(KNOWN_REDUNDANT_151_FIRST_BRANCH_IDS),
        "related_rows_found": len(branch_related_indexes),
        "rows_by_collection": dict(Counter(docs[i].collection for i in branch_related_indexes)),
        "rows": [
            {
                "collection": docs[i].collection,
                "doc_id": docs[i].doc_id,
                "hash_sha256": docs[i].hash_sha256,
                "matched_ids": sorted(list(docs[i].all_refs.intersection(KNOWN_REDUNDANT_151_FIRST_BRANCH_IDS) | ({docs[i].doc_id} if docs[i].doc_id in KNOWN_REDUNDANT_151_FIRST_BRANCH_IDS else set()))),
            }
            for i in sorted(branch_related_indexes)
        ],
        "expected_post_cleanup_deltas": {
            "shared_bank": {"from": 799.98, "to": 899.99, "delta": 100.01},
            "total_january_salary_cost": {"from": 200.02, "to": 100.01, "delta": -100.01},
            "site_a_january_cost": {"from": 100.0, "to": 50.0, "delta": -50.0},
            "site_b_january_cost": {"from": 100.02, "to": 50.01, "delta": -50.01},
        },
    }

    # Collection count summaries
    keep_counter = Counter(r["collection"] for r in keep_rows)
    delete_counter = Counter(r["collection"] for r in delete_rows)
    protected_counter = Counter(r["collection"] for r in protected_rows)

    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "mode": "READ_ONLY_DRY_RUN",
        "target_scope": {
            "company_code": TARGET_COMPANY_CODE,
            "company_id": TARGET_COMPANY_ID,
            "target_company_found": bool(target_company),
        },
        "company_metadata": {
            "target_company": target_company,
            "all_companies_metadata": companies,
            "note": "Only companies metadata is exported. Non-target tenant financial documents are not exported.",
        },
        "authoritative_manifests": manifest_infos,
        "retained_root_id_count": len(retained_root_ids),
        "retained_root_id_sample": sorted(list(retained_root_ids))[:120],
        "known_redundant_151_first_branch": branch_proof,
        "inventory_counts": {
            "target_docs_total_scanned": len(docs),
            "keep": len(keep_rows),
            "delete_candidate": len(delete_rows),
            "protected": len(protected_rows),
            "keep_by_collection": dict(keep_counter),
            "delete_by_collection": dict(delete_counter),
            "protected_by_collection": dict(protected_counter),
        },
        "collection_counts": collection_counts,
        "safety_guards": {
            "broad_company_delete_forbidden": True,
            "non_target_tenants_protected": True,
            "settings_roles_permissions_protected": True,
            "journal_and_idempotency_protected": True,
            "unknown_collections_default_protected": True,
        },
        "post_cleanup_verification_plan": {
            "must_hold": [
                "No hash change for KEEP records",
                "No new orphans across linked transaction collections",
                "Bank/cost/stock deltas explainable by removed sources only",
                "Settings/users/roles/permissions/currencies/numbering hashes unchanged",
            ],
            "rebuild_or_invalidation_functions_only_if_deletion_is_approved": [
                "cache.report_cache.invalidate_company(company_id)",
                "materialization.rebuild_range(company_id, from_date, to_date)",
                "materialized_changes.on_source_change(...) for affected source modules",
            ],
            "note": "This script did not execute any invalidation/rebuild; it only lists required calls post-approved deletion.",
        },
        "tests_requiring_fixture_update_after_approved_cleanup": [
            "/app/backend/tests/test_iteration152_payroll_story.py",
            "/app/memory/PHAUD151_EVIDENCE_AMENDMENT.md",
            "/app/test_reports/phaud151_payroll_manifest.json",
        ],
        "artifact_links": {
            "main_report": str(MAIN_REPORT_PATH),
            "keep_json": str(KEEP_JSON_PATH),
            "keep_csv": str(KEEP_CSV_PATH),
            "delete_json": str(DELETE_JSON_PATH),
            "delete_csv": str(DELETE_CSV_PATH),
            "protected_json": str(PROTECTED_JSON_PATH),
            "protected_csv": str(PROTECTED_CSV_PATH),
        },
        "warnings": [
            "DELETE_CANDIDATE classification is intentionally conservative; unknown collections remain PROTECTED.",
            "Cross-tenant and protected-config references are never suggested for deletion.",
            "This is a dry-run inventory only; no database mutation was performed.",
        ],
    }

    MAIN_REPORT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
    KEEP_JSON_PATH.write_text(json.dumps(keep_rows, indent=2), encoding="utf-8")
    DELETE_JSON_PATH.write_text(json.dumps(delete_rows, indent=2), encoding="utf-8")
    PROTECTED_JSON_PATH.write_text(json.dumps(protected_rows, indent=2), encoding="utf-8")

    _write_csv(KEEP_CSV_PATH, keep_rows)
    _write_csv(DELETE_CSV_PATH, delete_rows)
    _write_csv(PROTECTED_CSV_PATH, protected_rows)

    print(json.dumps({
        "status": "ok",
        "report": str(MAIN_REPORT_PATH),
        "keep": len(keep_rows),
        "delete_candidate": len(delete_rows),
        "protected": len(protected_rows),
    }, indent=2))


if __name__ == "__main__":
    main()
