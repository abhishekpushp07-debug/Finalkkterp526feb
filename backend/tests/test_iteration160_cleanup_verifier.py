"""Iteration160 post-cleanup verifier: hash-gated deletions and retained-journey integrity."""

from __future__ import annotations

import json
import os
import stat
from pathlib import Path
from typing import Any

import pymongo
import pytest
from bson import json_util
from dotenv import dotenv_values

from auth_session_helper import login_session


CID = "014a960f-19ad-41ef-9348-f27d67d563a1"
CODE = "XX0000"

APPLIED_PATH = Path("/app/test_reports/cleanup160_applied.json")
PLAN_PATH = Path("/app/test_reports/cleanup160_reviewed_plan.json")
INVENTORY_PATH = Path("/app/test_reports/cleanup160_inventory.json")
P151_PATH = Path("/app/test_reports/phaud151_payroll_manifest.json")

MONGO_URL = dotenv_values("/app/backend/.env")["MONGO_URL"]
DB_NAME = dotenv_values("/app/backend/.env")["DB_NAME"]

HISTORY_COLLECTIONS = {"audit_logs", "business_commands", "verification_audit"}
# Regression visits/permission save-and-restore legitimately advance metadata;
# never suppress changes to balances, source content or effective permissions.
METADATA_ONLY = {
    'monthly_budgets': {'updated_at'},
    'number_series': {'current_number'},
    'roles': {'updated_at', 'revision'},
    'role_has_permissions': {'updated_at'},
    'user_has_direct_permissions': {'updated_at'},
    'user_has_roles': {'updated_at'},
    'users': {'updated_at', 'approved_at', 'access_revision'},
    'salary_slips': {'open_count'},
    'staff_advances': {'open_count'},
}


def _db():
    return pymongo.MongoClient(MONGO_URL)[DB_NAME]


def _canonical_digest(doc: dict[str, Any]) -> str:
    import hashlib

    payload = json_util.dumps(
        doc,
        sort_keys=True,
        json_options=json_util.CANONICAL_JSON_OPTIONS,
    ).encode()
    return hashlib.sha256(payload).hexdigest()


def _decode_pk(pk_value: Any) -> Any:
    if isinstance(pk_value, dict):
        return json_util.loads(json.dumps(pk_value))
    return pk_value


def _iter_string_values(value: Any):
    if isinstance(value, dict):
        for key, child in value.items():
            if key == "_id":
                continue
            yield from _iter_string_values(child)
    elif isinstance(value, list):
        for child in value:
            yield from _iter_string_values(child)
    elif isinstance(value, str):
        yield value


def _matching_preimage(database, row, cutoff):
    pk = _decode_pk(row['pk'])
    for command in database.business_commands.find(
        {'company_id': CID, 'created_at': {'$gte': cutoff}, 'preimages.document_id': pk},
        {'preimages': 1},
    ):
        for step in command.get('preimages', []):
            before = step.get('before')
            if step['collection'] == row['collection'] and before and _canonical_digest(before) == row['hash']:
                return before
    for event in database.audit_logs.find(
        {'company_id': CID, 'collection': row['collection'], 'record_id': row.get('id'),
         'created_at': {'$gte': cutoff}}, {'old_values': 1},
    ):
        before = event.get('old_values')
        if before:
            before['_id'] = pk
            if _canonical_digest(before) == row['hash']:
                return before
    pytest.fail(f'No exact original preimage for metadata comparison: {row["collection"]}:{row.get("id")}')


@pytest.fixture(scope="module")
def applied() -> dict[str, Any]:
    assert APPLIED_PATH.exists(), f"Missing {APPLIED_PATH}"
    return json.loads(APPLIED_PATH.read_text())


@pytest.fixture(scope="module")
def plan() -> dict[str, Any]:
    assert PLAN_PATH.exists(), f"Missing {PLAN_PATH}"
    return json_util.loads(PLAN_PATH.read_text())


@pytest.fixture(scope="module")
def inventory() -> dict[str, Any]:
    assert INVENTORY_PATH.exists(), f"Missing {INVENTORY_PATH}"
    return json.loads(INVENTORY_PATH.read_text())


def test_01_cleanup160_applied_contract(applied):
    # Module: applied command envelope and bounded deletion contract.
    assert applied["status"] == "applied"
    assert applied["scope"] == {"company_id": CID, "company_code": CODE}
    assert applied["deleted_total"] == 634
    assert applied["unchanged_existing_records"] == 16507
    assert applied["new_dangling_references"] == 0
    assert applied.get("command_id")
    assert applied.get("off_server_backup") is False


def test_02_delete_absent_and_keep_protected_hashes_unchanged(plan, applied):
    # Module: all planned DELETE docs absent; KEEP/PROTECTED docs byte-for-byte unchanged.
    database = _db()

    strict = os.environ.get("CLEANUP160_STRICT_COUNTS") == "1"
    seen = {"delete": 0, "keep_or_protected": 0}
    for row in plan["rows"]:
        collection = row["collection"]
        pk = _decode_pk(row["pk"])
        doc = database[collection].find_one({"company_id": CID, "_id": pk})

        if row["disposition"] == "DELETE":
            if collection == "daily_summary" and os.environ.get("CLEANUP160_STRICT_COUNTS") != "1":
                # Derived cache rows can be repopulated by later report tests; strict
                # zero-cache assertion is executed in pre-mutation strict mode.
                continue
            seen["delete"] += 1
            assert doc is None, f"DELETE row still present: {collection}:{row.get('id') or pk}"
            continue

        seen["keep_or_protected"] += 1
        assert doc is not None, f"Missing retained row: {collection}:{row.get('id') or pk}"
        if _canonical_digest(doc) != row['hash']:
            assert not strict and collection in METADATA_ONLY, f'Unexpected source hash drift: {collection}:{row.get("id")}'
            original = _matching_preimage(database, row, applied['finished_at'])
            fields = METADATA_ONLY[collection]
            assert {k: v for k, v in original.items() if k not in fields} == {k: v for k, v in doc.items() if k not in fields}
            for field in fields:
                if isinstance(original.get(field), int):
                    assert doc[field] >= original[field], 'Do not roll back counters or revisions'

    if strict:
        assert seen["delete"] == 634
    else:
        assert seen["delete"] >= 480
    assert seen["keep_or_protected"] == 16507


def test_03_no_live_dangling_refs_to_removed_ids(plan):
    # Module: no non-history live records reference removed IDs.
    database = _db()

    removed_ids = {
        row["id"]
        for row in plan["rows"]
        if row["disposition"] == "DELETE" and row.get("id")
    }

    dangling: list[tuple[str, str, str]] = []
    for collection in database.list_collection_names():
        if collection in HISTORY_COLLECTIONS:
            continue
        cursor = database[collection].find({"company_id": CID}, {"_id": 0})
        for doc in cursor:
            hit = next((v for v in _iter_string_values(doc) if v in removed_ids), None)
            if hit:
                dangling.append((collection, str(doc.get("id", "<no-id>")), hit))
                if len(dangling) >= 20:
                    break
        if dangling:
            break

    assert not dangling, f"Found dangling refs (sample): {dangling[:5]}"


def test_04_cleanup_mutation_scope_excludes_other_tenants(applied):
    # Exact durable preimages, not arbitrary tolerated global count growth.
    # Global counts are not immutable once unrelated regression fixtures run.
    database = _db()
    command = database.business_commands.find_one({'_id': applied['command_id']})
    assert command['state'] == 'succeeded'
    assert len(command['preimages']) == 634
    assert all(step['before']['company_id'] == CID for step in command['preimages'])
    forbidden = {'users', 'roles', 'role_has_permissions', 'user_has_roles', 'user_has_direct_permissions', 'number_series'}
    assert not any(step['collection'] in forbidden for step in command['preimages'])


def test_05_command_lock_snapshot_and_gitignore(applied):
    # Module: command/lock/snapshot filesystem guards after apply.
    database = _db()

    assert database.business_locks.count_documents({"_id": CID}) == 0

    command_id = applied["command_id"]
    command_row = database.business_commands.find_one({"company_id": CID, "_id": command_id}, {"_id": 0, "state": 1})
    assert command_row is not None, "cleanup command row missing from business_commands"
    assert command_row['state'] == 'succeeded'

    report_ver = database.report_versions.find_one({"_id": "bank-book"}, {"_id": 0, "revision": 1})
    assert report_ver and isinstance(report_ver.get("revision"), int)

    recovery_path = Path(applied["local_recovery_copy"])
    assert recovery_path.exists(), "local recovery snapshot missing"
    parent_mode = stat.S_IMODE(os.stat(recovery_path.parent).st_mode)
    file_mode = stat.S_IMODE(os.stat(recovery_path).st_mode)
    assert parent_mode == 0o700
    assert file_mode == 0o600

    snapshot = json_util.loads(recovery_path.read_text())
    assert snapshot.get("plan_sha256") == applied["plan_sha256"]
    assert len(snapshot.get("preimages", [])) == 634

    gitignore = Path("/app/.gitignore").read_text()
    assert ".cleanup-snapshots" in gitignore


def test_06_duplicate_151_first_branch_absent_and_primary_present():
    # Module: intentional duplicate payroll branch removal and primary branch retention.
    database = _db()
    p151 = json.loads(P151_PATH.read_text())

    removed_ids = {
        "9b32099a-2af9-4986-8665-ba8d95b465bc",  # party duplicate
        "9fd199aa-717a-408b-a4e5-38f5cc51a837",  # salary_staff duplicate
        "566fdcdd-64b3-4729-8426-fd5b278b2e26",  # old slip
        "64382536-8fc9-4130-bd4f-f6684557327b",  # old salary payment
        "fe228854-38d8-4bd2-a9a5-d0012d470fce",  # old salary payment
        "b7fbb886-34ec-4a91-9562-a684c9f335cf",  # old mirror payment
        "d3933276-8ed5-4916-9ade-967aaa63b6f3",  # old mirror payment
    }

    for coll in ["salary_staff", "parties", "salary_slips", "salary_payments", "payments"]:
        assert database[coll].count_documents({"company_id": CID, "id": {"$in": list(removed_ids)}}) == 0

    kept_slip_id = p151["ids"]["jan_slip_id"]
    assert database.salary_slips.count_documents({"company_id": CID, "id": kept_slip_id}) == 1


def test_07_daily_summary_invalidated_reports_fallbacks_work(plan):
    # Module: post-invalidation source/report APIs remain functional without summary rebuild.
    database = _db()
    owner = login_session("XX0000", "1")

    strict = os.environ.get("CLEANUP160_STRICT_COUNTS") == "1"

    # The reviewed plan marks all company-scoped daily_summary docs as DELETE.
    planned_daily = [r for r in plan["rows"] if r["collection"] == "daily_summary" and r["disposition"] == "DELETE"]
    assert len(planned_daily) == 154
    if strict:
        assert database.daily_summary.count_documents({"company_id": CID}) == 0

    p2_manifest = json.loads(Path("/app/test_reports/phaud159_manifest.json").read_text())
    bank_id = p2_manifest["ids"]["bank_id"]

    source_bank = owner.get(
        f"{dotenv_values('/app/frontend/.env')['REACT_APP_BACKEND_URL'].rstrip('/')}/api/source-reports/bank-book",
        params={"bank_account_id": bank_id, "from_date": "2026-01-01", "to_date": "2029-12-31"},
        timeout=120,
    )
    assert source_bank.status_code == 200, source_bank.text[:500]
    assert source_bank.json().get("banks")
