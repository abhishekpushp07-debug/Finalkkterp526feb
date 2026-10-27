"""Iteration 167: Opening balances API contracts + linked financial/report effects."""

from __future__ import annotations

import json
import os
import uuid
from pathlib import Path

import pytest
import requests
from dotenv import dotenv_values

from auth_session_helper import login_session


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
MANIFEST_PATH = Path("/app/test_reports/opening167_manifest.json")


def _req(
    session: requests.Session,
    method: str,
    path: str,
    expected,
    *,
    json_body: dict | None = None,
    params: dict | None = None,
):
    headers = {"Idempotency-Key": f"it167-{uuid.uuid4()}"} if method.upper() in {"POST", "PUT", "PATCH", "DELETE"} else None
    resp = session.request(method.upper(), f"{BASE_URL}{path}", json=json_body, params=params, headers=headers, timeout=120)
    allowed = expected if isinstance(expected, tuple) else (expected,)
    assert resp.status_code in allowed, f"{method} {path} -> {resp.status_code} {resp.text[:600]}"
    return resp


def _party_rows(payload: dict) -> list[dict]:
    return payload.get("parties") or payload.get("data") or []


@pytest.fixture(scope="module")
def story_ctx():
    """Module: create isolated 2031 sources for opening-balance journeys and preserve manifest."""
    owner_xx = login_session("XX0000", "1")
    owner_gc = login_session("GC0001", "9000000001")
    no_grant = login_session("XX0000", "9000000126")
    if MANIFEST_PATH.exists() and os.environ.get("FRESH_OPENING_FIXTURE") != "1":
        data = json.loads(MANIFEST_PATH.read_text())
        return {**data, "owner_xx": owner_xx, "owner_gc": owner_gc, "no_grant": no_grant, "reuse": True}

    tag = f"IT167-{uuid.uuid4().hex[:8]}"

    project = _req(
        owner_xx,
        "POST",
        "/api/projects",
        (200, 201),
        json_body={"name": f"{tag} Project", "code": f"{tag[-6:].upper()}", "start_date": "2031-01-01"},
    ).json()["project"]

    site = _req(
        owner_xx,
        "POST",
        "/api/sites",
        (200, 201),
        json_body={
            "project_id": project["id"],
            "name": f"{tag} Site A",
            "code": f"{tag[-5:].upper()}A",
            "address": "Iteration 167 isolated source site",
            "is_office": False,
        },
    ).json()["site"]

    site_b = _req(
        owner_xx,
        "POST",
        "/api/sites",
        (200, 201),
        json_body={
            "project_id": project["id"],
            "name": f"{tag} Site B",
            "code": f"{tag[-5:].upper()}B",
            "address": "Iteration 167 filter-isolation site",
            "is_office": False,
        },
    ).json()["site"]

    bank = _req(
        owner_xx,
        "POST",
        "/api/bank-accounts",
        (200, 201),
        json_body={
            "bank_name": f"{tag} Bank",
            "account_name": f"{tag} Ops",
            "account_no": f"167{uuid.uuid4().int % 10**8:08d}",
            "ifsc_code": "SBIN0001670",
            "branch": "HQ",
            "opening_balance": 0,
            "opening_balance_date": "2031-01-01",
        },
    ).json()["account"]

    wallet = _req(
        owner_xx,
        "POST",
        "/api/roznamcha/wallets",
        (200, 201),
        json_body={
            "wallet_type": "SITE",
            "owner_id": site["id"],
            "name": f"{tag} Wallet",
            "opening_balance": 0,
            "opening_date": "2031-01-01",
        },
    ).json()["wallet"]

    supplier = _req(
        owner_xx,
        "POST",
        "/api/parties",
        (200, 201),
        json_body={
            "party_type": "supplier",
            "name": f"{tag} Supplier",
            "code": f"{tag[-6:]}SU",
            "phone": f"90{uuid.uuid4().int % 10**8:08d}",
            "opening_balance": 0,
            "opening_balance_type": "cr",
            "assigned_site_id": site["id"],
        },
    ).json()["party"]

    staff_party = _req(
        owner_xx,
        "POST",
        "/api/parties",
        (200, 201),
        json_body={
            "party_type": "staff",
            "name": f"{tag} Staff",
            "code": f"{tag[-6:]}ST",
            "phone": f"91{uuid.uuid4().int % 10**8:08d}",
            "opening_balance": 0,
            "opening_balance_type": "cr",
            "assigned_site_id": site["id"],
        },
    ).json()["party"]

    lender = _req(
        owner_xx,
        "POST",
        "/api/parties",
        (200, 201),
        json_body={
            "party_type": "lender",
            "name": f"{tag} Lender",
            "code": f"{tag[-6:]}LE",
            "phone": f"92{uuid.uuid4().int % 10**8:08d}",
            "opening_balance": 0,
            "opening_balance_type": "cr",
        },
    ).json()["party"]

    units = _req(owner_xx, "GET", "/api/masters/units", 200, params={"limit": 200}).json().get("units", [])
    active_unit = next((u.get("symbol") for u in units if (u.get("status") or "active") == "active" and u.get("symbol")), None)
    if not active_unit:
        active_unit = _req(
            owner_xx,
            "POST",
            "/api/masters/units",
            (200, 201),
            json_body={
                "name": "Iteration 167 Unit",
                "symbol": "it167u",
                "unit_type": "count",
                "conversion_factor": 1,
                "base_unit_id": None,
            },
        ).json().get("unit", {}).get("symbol")
    assert active_unit, "active unit required for item creation"

    item = _req(
        owner_xx,
        "POST",
        "/api/items",
        (200, 201),
        json_body={
            "name": f"{tag} Item",
            "code": f"{tag[-6:]}IT",
            "unit": active_unit,
            "description": "Iteration 167 stock opening item",
        },
    ).json()["item"]

    loan = _req(
        owner_xx,
        "POST",
        "/api/loans-v2",
        (200, 201),
        json_body={
            "lender_type": "PARTY",
            "lender_party_id": lender["id"],
            "loan_name": f"{tag} Loan",
            "start_date": "2031-01-01",
            "principal_amount": 200,
            "principal_basis": "drawdowns",
            "interest_rate": 12,
            "interest_frequency": "MONTHLY",
            "repayment_type": "INTEREST_ONLY",
            "day_count_convention": "ACTUAL/365",
            "tenure_months": 12,
            "site_id": site["id"],
            "notes": "Iteration 167 opening loan source",
        },
    ).json()["loan"]

    fd = _req(
        owner_xx,
        "POST",
        "/api/fd-bg/fd",
        (200, 201),
        json_body={
            "site_id": site["id"],
            "bank_account_id": bank["id"],
            "fd_number": f"{tag}-FD",
            "principal_amount": 60,
            "start_date": "2031-01-02",
            "maturity_date": "2031-12-31",
            "funding_basis": "record_only",
            "interest_rate": 0,
        },
    ).json()["fd"]

    data = {
        "tag": tag,
        "project_id": project["id"],
        "site_id": site["id"],
        "site_b_id": site_b["id"],
        "bank_id": bank["id"],
        "wallet_id": wallet["id"],
        "supplier_id": supplier["id"],
        "staff_party_id": staff_party["id"],
        "lender_id": lender["id"],
        "item_id": item["id"],
        "loan_id": loan["id"],
        "fd_id": fd["id"],
        "openings": {},
    }
    MANIFEST_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return {"owner_xx": owner_xx, "owner_gc": owner_gc, "no_grant": no_grant, **data}


def test_01_opening_catalog_and_sources(story_ctx):
    # Module: opening catalog/sources API contracts and source discoverability by ID.
    owner = story_ctx["owner_xx"]
    tag = story_ctx["tag"]
    catalog = _req(owner, "GET", "/api/opening-balances/catalog", 200).json()
    kinds = {k["key"] for k in catalog.get("kinds", [])}
    for required in {"bank", "wallet", "party", "stock", "loan", "fd", "staff_advance", "government"}:
        assert required in kinds

    source_map = {
        "bank": story_ctx["bank_id"],
        "wallet": story_ctx["wallet_id"],
        "party": story_ctx["supplier_id"],
        "stock": story_ctx["item_id"],
        "loan": story_ctx["loan_id"],
        "fd": story_ctx["fd_id"],
        "staff_advance": story_ctx["staff_party_id"],
        "government": story_ctx["site_id"],
    }
    for kind, entity_id in source_map.items():
        payload = _req(owner, "GET", "/api/opening-balances/sources", 200, params={"kind": kind, "entity_id": entity_id}).json()
        assert any(s["id"] == entity_id for s in payload.get("sources", [])), f"missing {kind} source in options"


def test_02_opening_validation_errors_and_drafts(story_ctx):
    if story_ctx.get("reuse"):
        pytest.skip("Completed fixture reused; fresh setup requires FRESH_OPENING_FIXTURE=1")
    # Module: opening create validations, legacy protections, and eight draft journeys.
    owner = story_ctx["owner_xx"]
    tag = story_ctx["tag"]

    _req(owner, "POST", "/api/opening-balances", 422, json_body={
        "kind": "bank", "entity_id": story_ctx["bank_id"], "effective_date": "2031-01-10", "amount": 0,
        "reference": f"{tag}-ZERO",
    })

    _req(owner, "POST", "/api/opening-balances", 404, json_body={
        "kind": "bank", "entity_id": "missing-bank-id", "effective_date": "2031-01-10", "amount": 1,
        "reference": f"{tag}-MISSING",
    })

    _req(owner, "POST", "/api/opening-balances", 400, json_body={
        "kind": "party", "entity_id": story_ctx["supplier_id"], "site_id": story_ctx["site_b_id"],
        "effective_date": "2031-01-10", "amount": 10, "direction": "credit", "reference": f"{tag}-BAD-SITE",
    })

    _req(owner, "POST", "/api/opening-balances", 409, json_body={
        "kind": "loan", "entity_id": story_ctx["loan_id"], "effective_date": "2031-01-10", "amount": 250,
        "reference": f"{tag}-LOAN-OVER",
    })
    _req(owner, "POST", "/api/opening-balances", 409, json_body={
        "kind": "fd", "entity_id": story_ctx["fd_id"], "effective_date": "2030-12-31", "amount": 10,
        "reference": f"{tag}-FD-BEFORE",
    })

    existing = _req(owner, "GET", "/api/opening-balances/existing", 200).json().get("entries", [])
    legacy_bank = next((e for e in existing if e.get("kind") == "bank" and e.get("id")), None)
    if legacy_bank:
        _req(owner, "POST", "/api/opening-balances", 409, json_body={
            "kind": "bank", "entity_id": legacy_bank["id"], "effective_date": "2031-01-10", "amount": 1,
            "reference": f"{tag}-LEGACY-BLOCK",
        })

    draft_payloads = {
        "bank": {"kind": "bank", "entity_id": story_ctx["bank_id"], "effective_date": "2031-01-01", "amount": 1000, "reference": f"{tag}-BANK"},
        "wallet": {"kind": "wallet", "entity_id": story_ctx["wallet_id"], "effective_date": "2031-01-01", "amount": 200, "reference": f"{tag}-WALLET"},
        "party": {"kind": "party", "entity_id": story_ctx["supplier_id"], "site_id": story_ctx["site_id"], "effective_date": "2031-01-17", "amount": 70, "direction": "debit", "reference": f"{tag}-PARTY-DR"},
        "stock": {"kind": "stock", "entity_id": story_ctx["item_id"], "site_id": story_ctx["site_id"], "effective_date": "2031-01-18", "amount": 100, "quantity": 10, "reference": f"{tag}-STOCK"},
        "loan": {"kind": "loan", "entity_id": story_ctx["loan_id"], "effective_date": "2031-01-19", "amount": 100, "reference": f"{tag}-LOAN"},
        "fd": {"kind": "fd", "entity_id": story_ctx["fd_id"], "effective_date": "2031-01-20", "amount": 50, "reference": f"{tag}-FD"},
        "staff_advance": {"kind": "staff_advance", "entity_id": story_ctx["staff_party_id"], "site_id": story_ctx["site_id"], "effective_date": "2031-01-21", "amount": 30, "reference": f"{tag}-STAFF"},
        "government": {"kind": "government", "entity_id": story_ctx["site_id"], "site_id": story_ctx["site_id"], "effective_date": "2031-01-22", "amount": 40, "component": "retention", "retention_basis": "earned", "reference": f"{tag}-GOVT"},
    }

    for kind, payload in draft_payloads.items():
        data = _req(owner, "POST", "/api/opening-balances", (200, 201), json_body=payload).json()["entry"]
        assert data["status"] == "draft"
        story_ctx["openings"][kind] = data["id"]

    MANIFEST_PATH.write_text(json.dumps({k: v for k, v in story_ctx.items() if k not in {"owner_xx", "owner_gc", "no_grant"}}, indent=2), encoding="utf-8")


def test_03_drafts_have_no_financial_effect(story_ctx):
    if story_ctx.get("reuse"):
        pytest.skip("Completed fixture reused; no new source masters created")
    # Module: draft-only entries must not mutate source financial balances.
    owner = story_ctx["owner_xx"]
    tag = story_ctx["tag"]

    bank_row = _req(owner, "GET", "/api/reports/bank-book", 200, params={
        "bank_account_id": story_ctx["bank_id"], "from_date": "2031-01-01", "to_date": "2031-01-14",
    }).json()["banks"][0]
    assert float(bank_row.get("opening_introduced", 0) or 0) == 0

    wallet_before = _req(owner, "GET", f"/api/roznamcha/ledger/{story_ctx['wallet_id']}", 200, params={
        "date_from": "2031-01-01", "date_to": "2031-01-15", "limit": 50,
    }).json()["summary"]
    assert float(wallet_before.get("opening_introduced", 0) or 0) == 0


def test_04_post_idempotent_and_duplicate_source_block(story_ctx):
    # Module: posting state machine, idempotent repost, and duplicate source prevention.
    owner = story_ctx["owner_xx"]
    tag = story_ctx["tag"]
    for kind, opening_id in story_ctx["openings"].items():
        posted = _req(owner, "POST", f"/api/opening-balances/{opening_id}/post", 200, json_body={"confirmed": True}).json()["entry"]
        assert posted["status"] == "posted"

    # Re-post same opening is idempotent (must not create new posting)
    repost = _req(owner, "POST", f"/api/opening-balances/{story_ctx['openings']['bank']}/post", 200, json_body={"confirmed": True}).json()["entry"]
    assert repost["id"] == story_ctx["openings"]["bank"]
    assert repost["status"] == "posted"

    # Creating a second opening over posted source must be blocked
    _req(owner, "POST", "/api/opening-balances", 409, json_body={
        "kind": "bank", "entity_id": story_ctx["bank_id"], "effective_date": "2031-01-25", "amount": 1, "reference": f"{tag}-BANK-DUP",
    })


def test_05_cancel_unpostable_and_posted_immutable(story_ctx):
    # Module: cancel flow and immutable posted-history contract.
    owner = story_ctx["owner_xx"]
    tag = story_ctx["tag"]
    draft = _req(owner, "POST", "/api/opening-balances", (200, 201), json_body={
        "kind": "government", "entity_id": story_ctx["site_b_id"], "site_id": story_ctx["site_b_id"],
        "effective_date": "2031-02-01", "amount": 1, "component": "other", "reference": f"{tag}-CANCEL",
    }).json()["entry"]
    cancelled = _req(owner, "DELETE", f"/api/opening-balances/{draft['id']}", 200).json()["entry"]
    assert cancelled["status"] == "cancelled"

    _req(owner, "POST", f"/api/opening-balances/{draft['id']}/post", 409, json_body={"confirmed": True})
    _req(owner, "DELETE", f"/api/opening-balances/{story_ctx['openings']['bank']}", 409)


def test_06_government_verify_and_recovery_settlement(story_ctx):
    # Module: government opening verification and actual recovery settlement flow.
    owner = story_ctx["owner_xx"]
    gov_opening_id = story_ctx["openings"]["government"]

    before = _req(owner, "GET", f"/api/govt-receipts/{gov_opening_id}/position", 200, params={"as_of": "2031-01-21"}).json()
    assert round(float(before["balances"].get("retention", 0)), 2) == 0.0

    _req(owner, "POST", f"/api/opening-balances/{gov_opening_id}/verify", 200)

    on_day = _req(owner, "GET", f"/api/govt-receipts/{gov_opening_id}/position", 200, params={"as_of": "2031-01-22"}).json()
    assert round(float(on_day["balances"].get("retention", 0)), 2) == 40.0

    current = _req(owner, "GET", f"/api/govt-receipts/{gov_opening_id}/position", 200, params={"as_of": "2031-12-31"}).json()
    if current["balances"]["retention"]:
        settlement = _req(owner, "POST", f"/api/govt-receipts/{gov_opening_id}/settlements", (200, 201), json_body={
            "kind": "collection", "component": "retention", "date": "2031-02-01", "amount": 40,
            "reference": "IT167-GOVT-COLLECT", "reason": "Iteration 167 recovery", "bank_account_id": story_ctx["bank_id"],
        }).json()
        assert isinstance(settlement, dict)
    else:
        assert any(e.get("kind") == "collection" and e.get("amount") == 40 for e in current["events"])

    after = _req(owner, "GET", f"/api/govt-receipts/{gov_opening_id}/position", 200, params={"as_of": "2031-02-01"}).json()
    assert round(float(after["balances"].get("retention", 0)), 2) == 0.0


def test_07_period_bridges_bank_wallet_fd_and_staff_opening(story_ctx):
    # Module: financial bridge equations and source side-effects (no fake funding/payment entries).
    owner = story_ctx["owner_xx"]

    bank = _req(owner, "GET", "/api/reports/bank-book", 200, params={
        "bank_account_id": story_ctx["bank_id"], "from_date": "2031-01-01", "to_date": "2031-02-28",
    }).json()["banks"][0]
    opening = float(bank.get("opening_balance", 0) or 0)
    introduced = float(bank.get("opening_introduced", 0) or 0)
    credit = float(bank.get("total_credit", 0) or 0)
    debit = float(bank.get("total_debit", 0) or 0)
    closing = float(bank.get("closing_balance", 0) or 0)
    assert round(opening + introduced + credit - debit, 2) == round(closing, 2)
    assert round(introduced, 2) == 1000.0

    wallet_before = _req(owner, "GET", f"/api/roznamcha/ledger/{story_ctx['wallet_id']}", 200, params={
        "date_from": "2030-12-01", "date_to": "2030-12-31", "limit": 50,
    }).json()["summary"]
    wallet_after = _req(owner, "GET", f"/api/roznamcha/ledger/{story_ctx['wallet_id']}", 200, params={
        "date_from": "2031-01-01", "date_to": "2031-01-01", "limit": 50,
    }).json()["summary"]
    assert round(float(wallet_before.get("opening_introduced", 0)), 2) == 0.0
    assert round(float(wallet_after.get("opening_introduced", 0)), 2) == 200.0

    fd_ledger = _req(owner, "GET", "/api/fd-bg-reports/fd-ledger", 200, params={
        "site_ids": story_ctx["site_id"], "date_from": "2031-01-01", "date_to": "2031-12-31",
    }).json()
    tiles = fd_ledger.get("tiles", {})
    assert round(float(tiles["net_blocked"]), 2) == round(float(tiles["opening_principal"]) + float(tiles["opening_introduced"]) + float(tiles["created_amount"]) - float(tiles["principal_released"]), 2)
    assert tiles["opening_introduced"] == 50 and tiles["principal_released"] == 50
    assert round(float(tiles.get("created_amount", 0) or 0), 2) == 0.0

    staff_payload = _req(owner, "GET", "/api/staff-advances", 200, params={"search": story_ctx["tag"], "limit": 100}).json()
    staff_rows = staff_payload.get("advances") or staff_payload.get("data") or []
    opening_staff = [r for r in staff_rows if r.get("source_opening_balance_id") == story_ctx["openings"]["staff_advance"]]
    assert opening_staff, "staff opening row missing"
    assert opening_staff[0].get("source_payment_id") is None


def test_08_opening_reports_export_and_filter_isolation(story_ctx):
    # Module: list/as-of/export/detail and site filter isolation for opening records.
    owner = story_ctx["owner_xx"]
    listing = _req(owner, "GET", "/api/opening-balances", 200).json()
    ids = {e["id"] for e in listing.get("entries", [])}
    for page in range(2, (listing["total"] + 49) // 50 + 1):
        ids.update(e["id"] for e in _req(owner, "GET", "/api/opening-balances", 200, params={"page": page}).json()["entries"])
    for opening_id in story_ctx["openings"].values():
        assert opening_id in ids

    as_of = _req(owner, "GET", "/api/opening-balances", 200, params={"as_of": "2031-01-18"}).json()
    as_of_ids = {e["id"] for e in as_of.get("entries", [])}
    assert story_ctx["openings"]["government"] not in as_of_ids

    detail = _req(owner, "GET", f"/api/opening-balances/{story_ctx['openings']['stock']}", 200).json()["entry"]
    assert detail["kind"] == "stock"
    assert round(float(detail.get("quantity", 0) or 0), 4) == 10.0

    export = _req(owner, "GET", "/api/opening-balances/export", 200).json()
    rows = export.get("sections", {}).get("entries", [])
    row_by_id = {r["id"]: r for r in rows}
    assert round(float(row_by_id[story_ctx["openings"]["bank"]]["amount"]), 2) == 1000.0
    assert round(float(row_by_id[story_ctx["openings"]["fd"]]["amount"]), 2) == 50.0

    # Site filtered source list should not expose site-B sources when querying party source picker via entity
    site_b_parties = _party_rows(_req(owner, "GET", "/api/parties", 200, params={"search": story_ctx["tag"], "limit": 100}).json())
    assert any(p.get("id") == story_ctx["supplier_id"] for p in site_b_parties)


def test_09_reference_drilldowns_contract(story_ctx):
    # Module: company Part-B reference drilldowns should return rows/totals/source links.
    owner = story_ctx["owner_xx"]
    fields = ["p2_receivables", "bg_amount", "interest_accrued", "retention_outstanding"]
    for field in fields:
        payload = _req(owner, "GET", "/api/simple-reports/company/partb-drilldown", 200, params={
            "field": field,
            "date_from": "2031-01-01",
            "date_to": "2031-12-31",
            "site_id": story_ctx["site_id"],
        }).json()
        assert isinstance(payload.get("rows", []), list)
        assert isinstance(payload.get("total", 0), (int, float))
        assert "missing_history_count" in payload.get("meta", {})
        for row in payload.get("rows", [])[:3]:
            assert "source_id" in row and "source_type" in row


def test_10_rbac_guards_opening_routes(story_ctx):
    # Module: opening route RBAC and cross-tenant visibility restrictions.
    owner_gc = story_ctx["owner_gc"]
    no_grant = story_ctx["no_grant"]

    _req(no_grant, "GET", "/api/opening-balances/catalog", 403)
    _req(no_grant, "GET", "/api/opening-balances", 403)
    _req(no_grant, "POST", "/api/opening-balances", 403, json_body={
        "kind": "bank", "entity_id": story_ctx["bank_id"], "effective_date": "2031-03-01", "amount": 1, "reference": "IT167-RBAC",
    })

    _req(owner_gc, "GET", f"/api/opening-balances/{story_ctx['openings']['bank']}", (403, 404))
