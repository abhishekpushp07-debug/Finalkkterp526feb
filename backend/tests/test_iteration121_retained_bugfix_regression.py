"""Iteration121: retained-bill bugfix verification + readonly/isolated settlement regressions."""

from __future__ import annotations

import json
import uuid
from pathlib import Path

import pytest
import requests
from dotenv import dotenv_values
from fastapi import HTTPException

from auth_session_helper import login_session
from bill_settlement_core import positions
from bill_settlement_events import RemittanceEvent, SettlementEvent, record_release, record_remittance
from business_commands.journal import JournalCollection
from business_commands.service import command_handler
from deps import raw_db
from report_logic_canonical.oracle import canonical_snapshot
from supplier_settlement import resolve_allocations
from test_iteration117_fault_injection import _invoke


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
MANIFEST = Path("/app/test_reports/phaud120_manifest.json")


def _req(sess: requests.Session, method: str, path: str, expected=200, **kwargs) -> requests.Response:
    res = sess.request(method, f"{BASE_URL}{path}", timeout=120, **kwargs)
    allowed = expected if isinstance(expected, tuple) else (expected,)
    assert res.status_code in allowed, f"{method} {path} -> {res.status_code}, expected={allowed}, body={res.text[:800]}"
    return res


def _load_manifest() -> dict:
    assert MANIFEST.exists(), "Missing /app/test_reports/phaud120_manifest.json"
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


async def _cleanup_company(cid: str):
    for name in [
        "bill_retention_events",
        "bill_withholding_remittances",
        "payments",
        "audit_logs",
        "business_commands",
        "business_journal",
        "business_read_versions",
        "counters",
        "number_series",
        "bills",
        "bank_accounts",
        "parties",
        "sites",
        "companies",
    ]:
        await raw_db[name].delete_many({"company_id": cid})
    await raw_db.business_locks.delete_many({"_id": cid})


async def _seed_iso_core(cid: str):
    site_id = f"site-{uuid.uuid4().hex[:8]}"
    party_id = f"party-{uuid.uuid4().hex[:8]}"
    bank_id = f"bank-{uuid.uuid4().hex[:8]}"
    await raw_db.companies.insert_one({"id": cid, "company_id": cid, "code": cid[:6], "name": cid})
    await raw_db.sites.insert_one({"id": site_id, "company_id": cid, "name": "Iter121 Site", "status": "active"})
    await raw_db.parties.insert_one({
        "id": party_id,
        "company_id": cid,
        "name": "Iter121 Supplier",
        "party_type": "supplier",
        "opening_balance": 0,
        "opening_balance_type": "cr",
    })
    await raw_db.bank_accounts.insert_one({
        "id": bank_id,
        "company_id": cid,
        "bank_name": "Iter121 Bank",
        "account_name": "Ops",
        "account_no": "12100001",
        "ifsc_code": "SBIN0000121",
    })
    user = {
        "id": f"u-{uuid.uuid4().hex[:8]}",
        "company_id": cid,
        "name": "iter121",
        "is_owner": True,
        "is_admin": True,
        "assigned_site_ids": [],
    }
    return user, site_id, party_id, bank_id


@pytest.fixture(scope="module")
def readonly_ctx():
    # Module: read-only owner access + frozen PHAUD120 IDs
    m = _load_manifest()
    return {"owner": login_session("XX0000", "1"), "manifest": m}


@pytest.mark.asyncio(loop_scope="session")
async def test_01_rejects_fully_settled_bill_reference_without_side_effects(readonly_ctx):
    # Module: /api/payments retained-bill negative contract (409 + no payment/bank/counter change)
    owner = readonly_ctx["owner"]
    m = readonly_ctx["manifest"]
    ids = m["ids"]
    bill_id = ids["bill_id"]
    bank_id = ids["bank_id"]

    ref = f"ITER121-NEG-{uuid.uuid4().hex[:10]}"

    comp = await raw_db.companies.find_one({"code": "XX0000"}, {"_id": 0, "id": 1})
    assert comp and comp.get("id")
    number_series_before = await raw_db.number_series.find_one(
        {"company_id": comp["id"], "series_type": "payment", "financial_year": "2026-27"},
        {"_id": 0, "current_number": 1},
    )

    bank_before = _req(owner, "GET", "/api/reports/bank-book", 200, params={
        "bank_account_id": bank_id,
        "from_date": "2028-01-01",
        "to_date": "2028-04-30",
    }).json()["banks"][0]

    res = owner.post(f"{BASE_URL}/api/payments", timeout=120, json={
        "payment_date": "2028-02-25",
        "payment_type": "labour_payment",
        "site_id": ids["site_id"],
        "party_id": ids["party_id"],
        "party_type": "labour_contractor",
        "bank_account_id": bank_id,
        "is_cash": False,
        "amount": 1,
        "bill_references": [bill_id],
        "reference_no": ref,
        "remarks": "iteration121 negative - must fail",
    })
    assert res.status_code == 409, f"Expected 409, got {res.status_code}: {res.text[:500]}"

    payment_rows = _req(owner, "GET", "/api/payments", 200, params={
        "party_id": ids["party_id"],
        "from_date": "2028-02-01",
        "to_date": "2028-02-29",
        "limit": 200,
    }).json().get("payments", [])
    assert not any(p.get("reference_no") == ref for p in payment_rows)

    bank_after = _req(owner, "GET", "/api/reports/bank-book", 200, params={
        "bank_account_id": bank_id,
        "from_date": "2028-01-01",
        "to_date": "2028-04-30",
    }).json()["banks"][0]
    assert round(float(bank_after["closing_balance"]), 2) == round(float(bank_before["closing_balance"]), 2) == 9000.0

    number_series_after = await raw_db.number_series.find_one(
        {"company_id": comp["id"], "series_type": "payment", "financial_year": "2026-27"},
        {"_id": 0, "current_number": 1},
    )
    assert (number_series_after or {}).get("current_number") == (number_series_before or {}).get("current_number")


@pytest.mark.asyncio(loop_scope="session")
async def test_02_mixed_references_and_over_amount_cannot_silently_drop_allocations():
    # Module: resolve_allocations guard for mixed valid/zero-payable refs and amount>available
    cid = f"T121-ALLOC-{uuid.uuid4().hex[:8]}"
    user, site_id, party_id, _ = await _seed_iso_core(cid)
    bill_a = f"bill-a-{uuid.uuid4().hex[:8]}"
    bill_b = f"bill-b-{uuid.uuid4().hex[:8]}"
    try:
        await raw_db.bills.insert_many([
            {
                "id": bill_a,
                "company_id": cid,
                "bill_no": "ISO-A",
                "bill_date": "2028-03-01",
                "site_id": site_id,
                "party_id": party_id,
                "party_type": "supplier",
                "bill_type": "supplier_bill",
                "grand_total": 100.0,
                "total_amount": 100.0,
                "retention_amount": 0.0,
                "withholding_amount": 0.0,
                "settlement_contract_version": 2,
                "checked_status": "checked",
                "status": "approved",
            },
            {
                "id": bill_b,
                "company_id": cid,
                "bill_no": "ISO-B",
                "bill_date": "2028-03-01",
                "site_id": site_id,
                "party_id": party_id,
                "party_type": "supplier",
                "bill_type": "supplier_bill",
                "grand_total": 100.0,
                "total_amount": 100.0,
                "retention_amount": 100.0,
                "withholding_amount": 0.0,
                "settlement_contract_version": 2,
                "checked_status": "checked",
                "status": "approved",
            },
        ])
        await raw_db.payments.insert_one({
            "id": f"p-{uuid.uuid4().hex[:8]}",
            "company_id": cid,
            "payment_no": "P-121-1",
            "payment_date": "2028-03-02",
            "site_id": site_id,
            "party_id": party_id,
            "party_type": "supplier",
            "amount": 60.0,
            "reversal_id": "",
            "allocations": [{"bill_id": bill_a, "amount": 60.0, "allocation_date": "2028-03-02"}],
        })

        with pytest.raises(HTTPException) as mixed:
            await resolve_allocations(
                user,
                {
                    "payment_date": "2028-03-03",
                    "site_id": site_id,
                    "party_id": party_id,
                    "amount": 50.0,
                },
                requested=None,
                references=[bill_a, bill_b],
                exclude_id=None,
            )
        assert mixed.value.status_code == 409
        assert "Selected invoices cannot receive this full payment" in str(mixed.value.detail)

        with pytest.raises(HTTPException) as over:
            await resolve_allocations(
                user,
                {
                    "payment_date": "2028-03-03",
                    "site_id": site_id,
                    "party_id": party_id,
                    "amount": 50.0,
                },
                requested=None,
                references=[bill_a],
                exclude_id=None,
            )
        assert over.value.status_code == 409
        assert "Selected invoices cannot receive this full payment" in str(over.value.detail)
    finally:
        await _cleanup_company(cid)


@pytest.mark.asyncio(loop_scope="session")
async def test_03_explicit_allocations_contracts_empty_refs_mismatch_and_date_validation():
    # Module: explicit-empty-refs advance allowance + refs/alloc mismatch + effective allocation date guard
    cid = f"T121-EXPL-{uuid.uuid4().hex[:8]}"
    user, site_id, party_id, _ = await _seed_iso_core(cid)
    bill_id = f"bill-{uuid.uuid4().hex[:8]}"
    try:
        await raw_db.bills.insert_one({
            "id": bill_id,
            "company_id": cid,
            "bill_no": "ISO-EXPL",
            "bill_date": "2028-03-01",
            "site_id": site_id,
            "party_id": party_id,
            "party_type": "supplier",
            "bill_type": "supplier_bill",
            "grand_total": 100.0,
            "total_amount": 100.0,
            "retention_amount": 0.0,
            "withholding_amount": 0.0,
            "settlement_contract_version": 2,
            "checked_status": "checked",
            "status": "approved",
        })

        # Explicitly empty references remains valid advance behavior.
        allocations = await resolve_allocations(
            user,
            {"payment_date": "2028-03-03", "site_id": site_id, "party_id": party_id, "amount": 10.0},
            requested=None,
            references=[],
            exclude_id=None,
        )
        assert allocations == []

        with pytest.raises(HTTPException) as mismatch:
            await resolve_allocations(
                user,
                {"payment_date": "2028-03-03", "site_id": site_id, "party_id": party_id, "amount": 10.0},
                requested=[{"bill_id": bill_id, "amount": 5.0, "allocation_date": "2028-03-03"}],
                references=[bill_id, "missing-bill"],
                exclude_id=None,
            )
        assert mismatch.value.status_code == 400

        with pytest.raises(HTTPException) as bad_date:
            await resolve_allocations(
                user,
                {"payment_date": "2028-03-03", "site_id": site_id, "party_id": party_id, "amount": 10.0},
                requested=[{"bill_id": bill_id, "amount": 5.0, "allocation_date": "2028-02-28"}],
                references=[bill_id],
                exclude_id=None,
            )
        assert bad_date.value.status_code == 400
        assert "Allocation date cannot precede" in str(bad_date.value.detail)
    finally:
        await _cleanup_company(cid)


@pytest.mark.asyncio(loop_scope="session")
async def test_04_release_contra_asof_and_reverse_consumed_release_blocked():
    # Module: release/contra as-of split + consumed-release reversal guard
    cid = f"T121-REL-{uuid.uuid4().hex[:8]}"
    user, site_id, party_id, _ = await _seed_iso_core(cid)
    bill_id = f"bill-{uuid.uuid4().hex[:8]}"
    try:
        await raw_db.bills.insert_one({
            "id": bill_id,
            "company_id": cid,
            "bill_no": "ISO-REL",
            "bill_date": "2028-03-01",
            "site_id": site_id,
            "party_id": party_id,
            "party_type": "supplier",
            "bill_type": "supplier_bill",
            "grand_total": 100.0,
            "total_amount": 100.0,
            "retention_amount": 20.0,
            "withholding_amount": 0.0,
            "settlement_contract_version": 2,
            "checked_status": "checked",
            "status": "approved",
        })

        release = await record_release(user, bill_id, SettlementEvent(effective_date="2028-04-01", amount=20.0, reason="release all"))
        release_id = release["event"]["id"]

        await raw_db.bills.update_one({"company_id": cid, "id": bill_id}, {"$set": {"checked_status": "checked"}})
        await raw_db.payments.insert_one({
            "id": f"pay-{uuid.uuid4().hex[:8]}",
            "company_id": cid,
            "payment_no": "PAY-REL-1",
            "payment_date": "2028-04-10",
            "site_id": site_id,
            "party_id": party_id,
            "party_type": "supplier",
            "amount": 100.0,
            "reversal_id": "",
            "allocations": [{"bill_id": bill_id, "amount": 100.0, "allocation_date": "2028-04-10"}],
        })

        with pytest.raises(HTTPException) as blocked:
            await record_release(user, bill_id, SettlementEvent(effective_date="2028-04-15", amount=20.0, reason="reverse consumed"), release_id)
        assert blocked.value.status_code == 409
        assert "Allocation exceeds the invoice payable" in str(blocked.value.detail)

        await raw_db.bills.update_one({"company_id": cid, "id": bill_id}, {"$set": {"checked_status": "checked"}})
        await raw_db.payments.delete_many({"company_id": cid, "party_id": party_id})
        await record_release(user, bill_id, SettlementEvent(effective_date="2028-05-01", amount=20.0, reason="full contra"), release_id)

        bill = await raw_db.bills.find_one({"company_id": cid, "id": bill_id}, {"_id": 0})
        before = (await positions(cid, [bill], as_of="2028-04-30"))[bill_id]
        after = (await positions(cid, [bill], as_of="2028-05-02"))[bill_id]
        assert round(float(before["retention_released"]), 2) == 20.0
        assert round(float(after["retention_released"]), 2) == 0.0
        assert round(float(after["retention_held"]), 2) == 20.0
    finally:
        await _cleanup_company(cid)


@pytest.mark.asyncio(loop_scope="session")
async def test_05_cash_reversal_timeline_and_backdated_release_contra_blocked():
    # Module: original allocation visible in March, zero in April after reversal; backdated release contra blocked
    cid = f"T121-TLINE-{uuid.uuid4().hex[:8]}"
    user, site_id, party_id, _ = await _seed_iso_core(cid)
    bill_id = f"bill-{uuid.uuid4().hex[:8]}"
    release_id = f"rel-{uuid.uuid4().hex[:8]}"
    original_payment_id = f"pay-{uuid.uuid4().hex[:8]}"
    reversal_payment_id = f"rev-{uuid.uuid4().hex[:8]}"
    try:
        await raw_db.bills.insert_one({
            "id": bill_id,
            "company_id": cid,
            "bill_no": "ISO-TLINE",
            "bill_date": "2028-03-01",
            "site_id": site_id,
            "party_id": party_id,
            "party_type": "supplier",
            "bill_type": "supplier_bill",
            "grand_total": 100.0,
            "total_amount": 100.0,
            "retention_amount": 100.0,
            "withholding_amount": 0.0,
            "settlement_contract_version": 2,
            "checked_status": "checked",
            "status": "approved",
        })
        await raw_db.bill_retention_events.insert_one({
            "id": release_id,
            "company_id": cid,
            "bill_id": bill_id,
            "bill_no": "ISO-TLINE",
            "site_id": site_id,
            "party_id": party_id,
            "effective_date": "2028-03-10",
            "amount": 40.0,
            "event_type": "release",
            "reason": "March release",
            "created_by": user["id"],
            "created_at": "2028-03-10T00:00:00+00:00",
        })
        await raw_db.payments.insert_many([
            {
                "id": original_payment_id,
                "company_id": cid,
                "payment_no": "PAY-TLINE-1",
                "payment_date": "2028-03-20",
                "site_id": site_id,
                "party_id": party_id,
                "party_type": "supplier",
                "amount": 40.0,
                "reversal_id": reversal_payment_id,
                "allocations": [{"bill_id": bill_id, "amount": 40.0, "allocation_date": "2028-03-20"}],
            },
            {
                "id": reversal_payment_id,
                "company_id": cid,
                "payment_no": "PAY-TLINE-REV",
                "payment_date": "2028-04-05",
                "site_id": site_id,
                "party_id": party_id,
                "party_type": "supplier",
                "amount": -40.0,
                "reversal_of": original_payment_id,
                "allocations": [],
            },
        ])

        bill = await raw_db.bills.find_one({"company_id": cid, "id": bill_id}, {"_id": 0})
        march = (await positions(cid, [bill], as_of="2028-03-31"))[bill_id]
        april = (await positions(cid, [bill], as_of="2028-04-30"))[bill_id]
        assert round(float(march["allocated_amount"]), 2) == 40.0
        assert round(float(april["allocated_amount"]), 2) == 0.0

        with pytest.raises(HTTPException) as blocked:
            await record_release(user, bill_id, SettlementEvent(effective_date="2028-03-11", amount=40.0, reason="backdated contra"), release_id)
        assert blocked.value.status_code == 409
        assert "Allocation exceeds the invoice payable" in str(blocked.value.detail)
    finally:
        await _cleanup_company(cid)


@pytest.mark.asyncio(loop_scope="session")
async def test_06_release_and_remittance_idempotency_same_key_replay_changed_payload_conflict():
    # Module: command idempotency for release/remittance (same key/body replay, changed payload 409)
    cid = f"T121-IDEM-{uuid.uuid4().hex[:8]}"
    user, site_id, party_id, bank_id = await _seed_iso_core(cid)
    bill_release = f"bill-r-{uuid.uuid4().hex[:8]}"
    bill_remit = f"bill-w-{uuid.uuid4().hex[:8]}"
    try:
        await raw_db.bills.insert_many([
            {
                "id": bill_release,
                "company_id": cid,
                "bill_no": "ISO-IDEM-R",
                "bill_date": "2028-03-01",
                "site_id": site_id,
                "party_id": party_id,
                "party_type": "supplier",
                "bill_type": "supplier_bill",
                "grand_total": 100.0,
                "total_amount": 100.0,
                "retention_amount": 20.0,
                "withholding_amount": 0.0,
                "settlement_contract_version": 2,
                "checked_status": "checked",
                "status": "approved",
            },
            {
                "id": bill_remit,
                "company_id": cid,
                "bill_no": "ISO-IDEM-W",
                "bill_date": "2028-03-01",
                "site_id": site_id,
                "party_id": party_id,
                "party_type": "supplier",
                "bill_type": "supplier_bill",
                "grand_total": 100.0,
                "total_amount": 100.0,
                "retention_amount": 0.0,
                "withholding_amount": 20.0,
                "settlement_contract_version": 2,
                "checked_status": "checked",
                "status": "approved",
            },
        ])

        release_handler = command_handler(lambda user, request: record_release(user, bill_release, request), raw_db)
        r_key = f"{cid}-release"
        r_req = SettlementEvent(effective_date="2028-03-05", amount=20.0, reason="idempotent release")
        r1 = await _invoke(release_handler, user=user, method="POST", path=f"/api/supplier-settlements/bills/{bill_release}/retention", key=r_key, request=r_req)
        r2 = await _invoke(release_handler, user=user, method="POST", path=f"/api/supplier-settlements/bills/{bill_release}/retention", key=r_key, request=r_req)
        assert r1["event"]["id"] == r2["event"]["id"]
        assert await raw_db.bill_retention_events.count_documents({"company_id": cid, "bill_id": bill_release, "amount": 20.0}) == 1
        with pytest.raises(HTTPException) as rc:
            await _invoke(
                release_handler,
                user=user,
                method="POST",
                path=f"/api/supplier-settlements/bills/{bill_release}/retention",
                key=r_key,
                request=SettlementEvent(effective_date="2028-03-05", amount=19.0, reason="idempotent release"),
            )
        assert rc.value.status_code == 409

        remit_handler = command_handler(lambda user, request: record_remittance(user, bill_remit, request), raw_db)
        w_key = f"{cid}-remit"
        w_req = RemittanceEvent(
            effective_date="2028-03-06",
            amount=20.0,
            reason="idempotent remittance",
            bank_account_id=bank_id,
            reference="ITER121-IDEM-REF",
        )
        w1 = await _invoke(remit_handler, user=user, method="POST", path=f"/api/supplier-settlements/bills/{bill_remit}/withholding-remittances", key=w_key, request=w_req)
        w2 = await _invoke(remit_handler, user=user, method="POST", path=f"/api/supplier-settlements/bills/{bill_remit}/withholding-remittances", key=w_key, request=w_req)
        assert w1["remittance"]["id"] == w2["remittance"]["id"]
        assert await raw_db.bill_withholding_remittances.count_documents({"company_id": cid, "bill_id": bill_remit, "reference": "ITER121-IDEM-REF"}) == 1
        with pytest.raises(HTTPException) as wc:
            await _invoke(
                remit_handler,
                user=user,
                method="POST",
                path=f"/api/supplier-settlements/bills/{bill_remit}/withholding-remittances",
                key=w_key,
                request=RemittanceEvent(
                    effective_date="2028-03-06",
                    amount=19.0,
                    reason="idempotent remittance",
                    bank_account_id=bank_id,
                    reference="ITER121-IDEM-REF",
                ),
            )
        assert wc.value.status_code == 409
    finally:
        await _cleanup_company(cid)


@pytest.mark.asyncio(loop_scope="session")
async def test_07_mocked_audit_write_failure_after_remittance_insert_rolls_back(monkeypatch):
    # Module: fault injection on audit insert; rollback must restore bill/remittance/locks cleanly
    cid = f"T121-FAULT-{uuid.uuid4().hex[:8]}"
    user, site_id, party_id, bank_id = await _seed_iso_core(cid)
    bill_id = f"bill-{uuid.uuid4().hex[:8]}"
    try:
        await raw_db.bills.insert_one({
            "id": bill_id,
            "company_id": cid,
            "bill_no": "ISO-FAULT",
            "bill_date": "2028-03-01",
            "site_id": site_id,
            "party_id": party_id,
            "party_type": "supplier",
            "bill_type": "supplier_bill",
            "grand_total": 100.0,
            "total_amount": 100.0,
            "retention_amount": 0.0,
            "withholding_amount": 20.0,
            "settlement_contract_version": 2,
            "checked_status": "checked",
            "status": "approved",
        })

        original_insert = JournalCollection.insert_one

        async def fail_audit_insert(self, document, **kwargs):
            if self.raw.name == "audit_logs" and document.get("company_id") == cid:
                raise HTTPException(503, "MOCKED failed write")
            return await original_insert(self, document, **kwargs)

        monkeypatch.setattr(JournalCollection, "insert_one", fail_audit_insert)

        handler = command_handler(lambda user, request: record_remittance(user, bill_id, request), raw_db)
        req = RemittanceEvent(
            effective_date="2028-03-07",
            amount=20.0,
            reason="fault inject remittance",
            bank_account_id=bank_id,
            reference="ITER121-FAULT-REF",
        )
        with pytest.raises(HTTPException) as err:
            await _invoke(
                handler,
                user=user,
                method="POST",
                path=f"/api/supplier-settlements/bills/{bill_id}/withholding-remittances",
                key=f"{cid}-fault-key",
                request=req,
            )
        assert err.value.status_code == 503
        assert "MOCKED failed write" in str(err.value.detail)

        bill_after = await raw_db.bills.find_one({"company_id": cid, "id": bill_id}, {"_id": 0})
        assert bill_after and bill_after.get("checked_status") == "checked"
        assert await raw_db.bill_withholding_remittances.count_documents({"company_id": cid, "bill_id": bill_id}) == 0
        assert await raw_db.audit_logs.count_documents({"company_id": cid}) == 0
        assert await raw_db.business_locks.find_one({"_id": cid}) is None
    finally:
        await _cleanup_company(cid)


@pytest.mark.asyncio(loop_scope="session")
async def test_08_closed_story_cost_stock_and_ledger_proofs(readonly_ctx):
    # Module: closed PHAUD120 cost/stock/ledger canonical proofs (readonly)
    m = readonly_ctx["manifest"]
    ids = m["ids"]
    src = m["source_ids"]
    owner = readonly_ctx["owner"]

    company = await raw_db.companies.find_one({"code": "XX0000"}, {"_id": 0, "id": 1})
    assert company and company.get("id")

    bill_row = await raw_db.bills.find_one({"id": ids["bill_id"], "company_id": company["id"]}, {"_id": 0, "grand_total": 1})
    assert round(float(bill_row.get("grand_total", 0)), 2) == 1000.0

    payment_ids = [ids["advance_payment_id"], ids["pay300_id"], ids["pay380_id"], src["pay40_id"], src["pay60_id"]]
    rows = await raw_db.payments.find({"company_id": company["id"], "id": {"$in": payment_ids}}, {"_id": 0, "id": 1, "amount": 1, "reversal_id": 1}).to_list(20)
    assert len(rows) == 5
    assert round(sum(float(r["amount"]) for r in rows), 2) == 980.0
    assert all(not r.get("reversal_id") for r in rows)

    remit = await raw_db.bill_withholding_remittances.find_one({"company_id": company["id"], "id": src["remittance20_id"]}, {"_id": 0, "amount": 1})
    assert remit and round(float(remit["amount"]), 2) == 20.0

    snap = await canonical_snapshot(company["id"], "2028-01-01", "2028-04-30", [ids["site_id"]])
    vals = snap["values"]
    assert round(float(vals["bills_external"]), 2) == 1000.0
    assert round(float(vals["non_supplier_cash_cost"]), 2) == 0.0

    stock_count = await raw_db.stock_transactions.count_documents({
        "company_id": company["id"],
        "source_type": "bill_receive",
        "source_id": ids["bill_id"],
    })
    assert stock_count == 0

    party_asof = _req(owner, "GET", f"/api/supplier-settlements/{ids['party_id']}", 200, params={"limit": 25, "as_of": "2028-02-29"}).json()
    party_now = _req(owner, "GET", f"/api/supplier-settlements/{ids['party_id']}", 200, params={"limit": 25}).json()
    bill_now = _req(owner, "GET", f"/api/supplier-settlements/bills/{ids['bill_id']}/position", 200).json()["position"]
    assert round(float(party_asof["summary"]["net_due"]), 2) == 100.0
    assert round(float(party_now["summary"]["net_due"]), 2) == 0.0
    assert round(float(bill_now["outstanding_amount"]), 2) == 0.0

    jan_ledger = _req(owner, "GET", f"/api/ledgers/{ids['party_id']}", 200, params={"from_date": "2028-01-01", "to_date": "2028-01-31"}).json()["summary"]
    feb_ledger = _req(owner, "GET", f"/api/ledgers/{ids['party_id']}", 200, params={"from_date": "2028-02-01", "to_date": "2028-02-29"}).json()["summary"]
    assert round(float(jan_ledger["closing_balance"]), 2) == 780.0
    assert round(float(feb_ledger["opening_balance"]), 2) == 780.0
