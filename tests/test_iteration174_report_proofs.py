"""Iteration 174: strict report-proof verification for N/T/Z routes and source-based contracts."""

from __future__ import annotations

import io
import json
import sys
import time
import zipfile
from decimal import Decimal
from openpyxl import load_workbook
from pypdf import PdfReader
from pathlib import Path

import pytest
import requests
from dotenv import dotenv_values
from pymongo import MongoClient

sys.path.insert(0, "/app/backend/tests")
sys.path.insert(0, "/app/backend")

from auth_session_helper import login_session
from reconciliation_proof import balance_proof


# Module: environment + manifests + shared constants
ENV_FRONTEND = dotenv_values("/app/frontend/.env")
ENV_BACKEND = dotenv_values("/app/backend/.env")
BASE_URL = ENV_FRONTEND["REACT_APP_BACKEND_URL"].rstrip("/")
MONGO_URL = ENV_BACKEND["MONGO_URL"].strip('"')
DB_NAME = ENV_BACKEND["DB_NAME"].strip('"')

PHASE1_MANIFEST = Path("/app/test_reports/phase1_connected/phase1v112_manifest.json")
OPENING167_MANIFEST = Path("/app/test_reports/opening167_manifest.json")
OPENING169_MANIFEST = Path("/app/test_reports/opening169_specialised_manifest.json")
REPORT_PATH = Path("/app/test_reports/report174_proofs.json")


def _req(session: requests.Session, path: str, *, params: dict | None = None, timeout: int = 120):
    response = session.get(f"{BASE_URL}{path}", params=params, timeout=timeout)
    assert response.status_code == 200, f"GET {path} -> {response.status_code} {response.text[:500]}"
    return response


def _pct(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    arr = sorted(values)
    if len(arr) == 1:
        return round(arr[0], 2)
    idx = (len(arr) - 1) * pct
    lo = int(idx)
    hi = min(lo + 1, len(arr) - 1)
    frac = idx - lo
    return round(arr[lo] + (arr[hi] - arr[lo]) * frac, 2)


def _actual_warning(payload) -> bool:
    if isinstance(payload, dict):
        for key, value in payload.items():
            if "missing_history" in key and isinstance(value, list) and value:
                return True
            if _actual_warning(value):
                return True
    elif isinstance(payload, list):
        return any(_actual_warning(v) for v in payload)
    return False


def _assert_proofs(payload: dict):
    reconciliation = payload["sections"]["reconciliation"]
    assert reconciliation, "A balance report must include a nonempty proof even for a zero company"
    for proof in reconciliation:
        assert proof.get("equation") == "Opening + opening introduced + increases − decreases = closing"
        source_ids = proof.get("source_ids") or []
        assert isinstance(source_ids, list)
        # Source IDs must point to actual source events, never fabricated grouping keys.
        assert all("|" not in str(source_id) for source_id in source_ids)
        status = proof.get("status")
        if status == "incomplete":
            assert proof["missing_history"] or any(proof[k] is None for k in ("opening", "opening_introduced", "increases", "decreases", "closing"))
        if all(proof[k] is not None for k in ("opening", "opening_introduced", "increases", "decreases", "closing")):
            lhs = Decimal(str(proof["opening"])) + Decimal(str(proof["opening_introduced"])) + Decimal(str(proof["increases"])) - Decimal(str(proof["decreases"]))
            assert lhs == Decimal(str(proof["calculated_closing"]))
            assert Decimal(str(proof["closing"])) - lhs == Decimal(str(proof["difference"]))
        if status == "difference":
            assert abs(float(proof.get("difference") or 0)) > 0


@pytest.fixture(scope="module")
def ctx():
    phase1 = json.loads(PHASE1_MANIFEST.read_text(encoding="utf-8"))
    opening167 = json.loads(OPENING167_MANIFEST.read_text(encoding="utf-8"))
    opening169 = json.loads(OPENING169_MANIFEST.read_text(encoding="utf-8"))

    mongo = MongoClient(MONGO_URL)
    db = mongo[DB_NAME]

    owner_xx = login_session("JO2026", "9000000201")
    owner_it = login_session("IT5105", "9348751676")

    xx_me = _req(owner_xx, "/api/auth/me").json()
    it_me = _req(owner_it, "/api/auth/me").json()

    return {
        "db": db,
        "owner_xx": owner_xx,
        "owner_it": owner_it,
        "phase1": phase1,
        "opening167": opening167,
        "opening169": opening169,
        "xx_company_id": xx_me["company"]["id"],
        "it_company_id": it_me["company"]["id"],
    }


def test_01_n_t_z_25_routes_three_runs_and_contract_proofs(ctx):
    # Module: all N01-N10, T01-T10, Z01-Z05 proof-contract validation + bounded p50/p95 timings
    s = ctx["owner_xx"]
    phase1 = ctx["phase1"]

    routes = {
        "N01": ("/api/inventory-reports/valuation", {"sites": phase1["site_a"]["id"], "items": phase1["item_transfer"]["id"]}),
        "N02": ("/api/inventory-reports/movement", {"date_from": "2026-01-01", "date_to": "2034-12-31"}),
        "N03": ("/api/inventory-reports/low-stock", {"sites": phase1["site_a"]["id"]}),
        "N04": ("/api/inventory-reports/by-item", {"sites": phase1["site_a"]["id"]}),
        "N05": ("/api/inventory-reports/by-site", {"items": phase1["item_transfer"]["id"]}),
        "N06": ("/api/inventory-reports/rate-history", {"date_from": "2026-01-01", "date_to": "2034-12-31"}),
        "N07": ("/api/inventory-reports/supplier-purchase", {"date_from": "2026-01-01", "date_to": "2034-12-31"}),
        "N08": ("/api/inventory-reports/consumption", {"date_from": "2026-01-01", "date_to": "2034-12-31"}),
        "N09": ("/api/inventory-reports/dead-stock", {"days": 90}),
        "N10": ("/api/inventory-reports/transfers", {"date_from": "2026-01-01", "date_to": "2034-12-31"}),
        "T01": ("/api/site-transfer-reports/summary", {"date_from": "2026-01-01", "date_to": "2034-12-31"}),
        "T02": ("/api/site-transfer-reports/in-transit", {"date_from": "2026-01-01", "date_to": "2034-12-31"}),
        "T03": ("/api/site-transfer-reports/by-source", {"date_from": "2026-01-01", "date_to": "2034-12-31"}),
        "T04": ("/api/site-transfer-reports/by-destination", {"date_from": "2026-01-01", "date_to": "2034-12-31"}),
        "T05": ("/api/site-transfer-reports/by-item", {"date_from": "2026-01-01", "date_to": "2034-12-31"}),
        "T06": ("/api/site-transfer-reports/register", {"date_from": "2026-01-01", "date_to": "2034-12-31"}),
        "T07": ("/api/site-transfer-reports/value-impact", {"date_from": "2026-01-01", "date_to": "2034-12-31"}),
        "T08": ("/api/site-transfer-reports/warehouse-movement", {"date_from": "2026-01-01", "date_to": "2034-12-31"}),
        "T09": ("/api/site-transfer-reports/delayed-receipts", {"days_threshold": 3}),
        "T10": ("/api/site-transfer-reports/exceptions", {"date_from": "2026-01-01", "date_to": "2034-12-31"}),
        "Z01": ("/api/roznamcha-reports/wallet-balances", {"date_to": "2030-12-31"}),
        "Z02": ("/api/roznamcha-reports/transfers-summary", {"date_from": "2026-01-01", "date_to": "2034-12-31"}),
        "Z03": ("/api/roznamcha-reports/site-expenses", {"date_from": "2026-01-01", "date_to": "2034-12-31"}),
        "Z04": ("/api/roznamcha-reports/staff-expenses", {"date_from": "2026-01-01", "date_to": "2034-12-31"}),
        "Z05": ("/api/roznamcha-reports/pending-expenses", {"date_from": "2026-01-01", "date_to": "2034-12-31"}),
    }

    timings = {}
    for rid, (path, params) in routes.items():
        samples = []
        payload = None
        response = None
        for _ in range(3):
            t0 = time.perf_counter()
            response = _req(s, path, params=params)
            samples.append((time.perf_counter() - t0) * 1000)
            payload = response.json()
        assert isinstance(payload, dict)
        _assert_proofs(payload)
        proof_ids = {source_id for p in payload["sections"]["reconciliation"] for source_id in p["source_ids"]}
        source_count = len(proof_ids)
        existing_ids = set()
        for collection in ("stock_transactions", "opening_balances", "roznamcha_entries", "roznamcha_wallets", "site_transfers_v2"):
            existing_ids.update(d["id"] for d in ctx["db"][collection].find({"company_id": ctx["xx_company_id"], "id": {"$in": list(proof_ids)}}, {"_id": 0, "id": 1}))
        assert proof_ids <= existing_ids, (rid, proof_ids - existing_ids)
        timings[rid] = {
            "path": path,
            "p50_ms": _pct(samples, 0.50),
            "p95_ms": _pct(samples, 0.95),
            "payload_bytes": len(response.content if response is not None else b""),
            "proof_source_ids_count": source_count,
        }

    REPORT_PATH.write_text(json.dumps({"timings_25": timings}, indent=2), encoding="utf-8")
    assert REPORT_PATH.exists()


def test_02_transfer_proof_equation_and_no_income_expense(ctx):
    # Module: T07/T02 transfer conservation proof and relocation-not-income guard
    s = ctx["owner_xx"]
    transfer = _req(
        s,
        "/api/site-transfer-reports/value-impact",
        params={"date_from": "2026-01-01", "date_to": "2034-12-31"},
    ).json()
    for row in transfer.get("data", []):
        assert round(float(row.get("income", 0) or 0), 2) == 0
        assert round(float(row.get("expense", 0) or 0), 2) == 0

    in_transit = _req(
        s,
        "/api/site-transfer-reports/in-transit",
        params={"date_from": "2026-01-01", "date_to": "2034-12-31"},
    ).json()
    assert in_transit["sections"]["reconciliation"]
    for proof in in_transit["sections"]["reconciliation"]:
        if proof.get("status") == "matched":
            lhs = (proof.get("opening") or 0) + (proof.get("opening_introduced") or 0) + (proof.get("increases") or 0) - (proof.get("decreases") or 0)
            assert round(lhs, 2) == round(float(proof.get("closing") or 0), 2)


def test_03_wallet_dated_zero_company_no_false_warnings(ctx):
    # Module: IT5105 genuine zero; no fake missing-history warning for empty/valid-opening states
    s = ctx["owner_it"]
    payload = _req(s, "/api/roznamcha-reports/wallet-balances", params={"date_to": "2030-12-31"}).json()
    assert not _actual_warning(payload)
    proofs = payload["sections"]["reconciliation"]
    assert len(proofs) == 1
    for proof in proofs:
        if all((proof.get(key) or 0) == 0 for key in ("opening", "opening_introduced", "increases", "decreases", "closing")):
            assert proof.get("status") == "matched"


def test_04_requires_source_routes_nonexistent_ids_are_422_or_404_not_5xx(ctx):
    # Module: missing individual-source IDs should be requires-source outcomes, not history-gap success nor 5xx
    s = ctx["owner_xx"]
    probes = [
        ("/api/source-reports/loan-interest", {"loan_id": "00000000-0000-0000-0000-0000000000aa", "date_from": "2033-01-01", "date_to": "2033-01-31"}),
        ("/api/source-reports/bank-book", {"bank_account_id": "00000000-0000-0000-0000-0000000000bb", "date_from": "2033-01-01", "date_to": "2033-01-31"}),
        ("/api/reports/parties/ledger/00000000-0000-0000-0000-0000000000cc", {"date_from": "2033-01-01", "date_to": "2033-01-31"}),
    ]
    statuses = []
    for path, params in probes:
        resp = s.get(f"{BASE_URL}{path}", params=params, timeout=90)
        statuses.append(resp.status_code)
        assert resp.status_code < 500, f"{path} returned {resp.status_code}: {resp.text[:400]}"
        assert resp.status_code in (200, 404, 422)
        if resp.status_code == 200:
            body = resp.json()
            assert not _actual_warning(body)
    assert any(code in (404, 422) for code in statuses)


def test_05_export_excel_pdf_contains_expected_structural_content(ctx):
    # Module: export must carry proof payload; verify downloadable Excel/PDF bytes parse
    s = ctx["owner_xx"]
    report_payload = _req(
        s,
        "/api/inventory-reports/valuation",
        params={"sites": ctx["phase1"]["site_a"]["id"], "items": ctx["phase1"]["item_transfer"]["id"]},
    ).json()

    excel = s.post(
        f"{BASE_URL}/api/export/report",
        json={"report_name": "Iteration174 Valuation", "data": report_payload, "format": "excel"},
        timeout=120,
    )
    assert excel.status_code == 200
    assert len(excel.content) > 2000
    with zipfile.ZipFile(io.BytesIO(excel.content)) as zf:
        names = set(zf.namelist())
        assert "xl/workbook.xml" in names
    workbook = load_workbook(io.BytesIO(excel.content), data_only=True)
    cells = [cell for sheet in workbook for row in sheet.iter_rows(values_only=True) for cell in row if cell is not None]
    text = " ".join(map(str, cells)).lower()
    assert "reconciliation" in text
    assert "opening + opening introduced + increases" in text
    proof = report_payload["sections"]["reconciliation"][0]
    assert any(isinstance(cell, (int, float)) and float(cell) == proof["closing"] for cell in cells)

    pdf = s.post(
        f"{BASE_URL}/api/export/report",
        json={"report_name": "Iteration174 Valuation", "data": report_payload, "format": "pdf"},
        timeout=120,
    )
    assert pdf.status_code == 200
    assert pdf.content[:4] == b"%PDF"
    pdf_text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(pdf.content)).pages).lower()
    assert "reconciliation" in pdf_text
    assert "calculated closing" in pdf_text or "calculated_closing" in pdf_text
    assert "matched" in pdf_text


def test_06_balance_proof_difference_and_incomplete_contracts():
    # Module: reconciliation_proof explicit difference/incomplete behavior; no unknown->0 coercion
    diff = balance_proof("entity-a", "A", opening=100, introduced=0, increases=20, decreases=5, closing=114)
    assert diff["status"] == "difference"
    assert diff["difference"] == -1.0

    incomplete = balance_proof("entity-b", "B", opening=100, introduced=None, increases=20, decreases=5, closing=115)
    assert incomplete["status"] == "incomplete"
    assert incomplete["calculated_closing"] is None
    assert incomplete["difference"] is None

    precision = balance_proof("entity-c", "C", opening=1.11119, introduced=0.00005, increases=0.00005, decreases=0.0, closing=1.11129, unit="kg", precision=4)
    assert precision["opening"] == 1.1112
    assert precision["status"] == "difference"
    assert precision["difference"] == -0.0001


def test_07_transfer_dated_report_index_exists(ctx):
    # Module: startup-installed non-unique index guard for dated transfer report performance
    db = ctx["db"]
    info = db.stock_transactions.index_information()
    assert any(name == "stock_transfer_dated_report" for name in info.keys())


def test_08_independent_nonzero_stock_rate_purchase_and_transfer_oracles(ctx):
    db, cid, owner = ctx["db"], ctx["xx_company_id"], ctx["owner_xx"]
    site = ctx["phase1"]["site_a"]["id"]
    item = ctx["phase1"]["item_transfer"]["id"]
    incoming = {"grn_receive", "bill_receive", "transfer_in", "return_in", "opening", "opening_stock", "adjustment_in"}
    outgoing = {"transfer_out", "consumption", "issue", "adjustment_out", "wastage"}
    docs = list(db.stock_transactions.find({"company_id": cid, "site_id": site, "items.item_id": item,
        "txn_date": {"$lte": "2034-12-31"}}, {"_id": 0}))
    assert docs
    quantity = Decimal(0)
    value = Decimal(0)
    purchase_qty, purchase_value = Decimal(0), Decimal(0)
    for doc in docs:
        kind = doc["txn_type"]
        assert kind in incoming | outgoing
        for line in doc["items"]:
            if line.get("item_id") != item:
                continue
            q = Decimal(str(line["quantity"]))
            v = Decimal(str(line["amount"]))
            direction = 1 if kind in incoming else -1
            quantity += direction * q
            value += direction * v
            if kind in ("grn_receive", "bill_receive"):
                purchase_qty += q
                purchase_value += v
    params = {"sites": site, "items": item, "date_from": "2026-01-01", "date_to": "2034-12-31"}
    for endpoint in ("valuation", "low-stock", "by-item", "by-site"):
        payload = _req(owner, "/api/inventory-reports/" + endpoint, params=params).json()
        assert Decimal(str(payload["summary"]["total_value"])) == value
        if endpoint == "valuation":
            assert sum(Decimal(str(r["quantity"])) for r in payload["data"]) == quantity
    assert purchase_qty > 0 and purchase_value > 0
    rates = _req(owner, "/api/inventory-reports/rate-history", params=params).json()
    assert rates["data"]
    assert sum(Decimal(str(r["received_value"])) for r in rates["data"]) == purchase_value
    for rate in rates["data"]:
        assert round(rate["received_value"] / rate["received_quantity"], 8) == rate["weighted_average_rate"]
    purchase = _req(owner, "/api/inventory-reports/supplier-purchase", params=params).json()
    assert sum(Decimal(str(r["received_stock_value"])) for r in purchase["data"]) == purchase_value
    transfer_id = ctx["phase1"]["transfer_id"]
    tdoc = db.site_transfers_v2.find_one({"company_id": cid, "id": transfer_id}, {"_id": 0})
    history = list(db.stock_transactions.find({"company_id": cid, "transfer_id": transfer_id}, {"_id": 0}))
    assert history
    expected = {kind: sum(Decimal(str(line["amount"])) for event in history if event["txn_type"] == kind for line in event["items"])
                for kind in ("transfer_out", "transfer_in", "return_in")}
    response = _req(owner, "/api/site-transfer-reports/summary", params={"keyword": tdoc["transfer_no"],
        "date_from": "2026-01-01", "date_to": "2034-12-31"}).json()
    row = next(r for r in response["data"] if r["source_id"] == transfer_id)
    assert Decimal(str(row["dispatched_value"])) == expected["transfer_out"]
    assert Decimal(str(row["received_value"])) == expected["transfer_in"]
    assert Decimal(str(row["returned_value"])) == expected["return_in"]
    assert Decimal(str(row["in_transit_value"])) == expected["transfer_out"] - expected["transfer_in"] - expected["return_in"]


def test_09_scope_negatives_and_selected_site_sources(ctx):
    limited = login_session("XX0000", "9000000126")
    foreign = login_session("GC0001", "9000000001")
    site = ctx["phase1"]["site_a"]["id"]
    for path, key in (("/api/inventory-reports/valuation", "sites"),
                      ("/api/site-transfer-reports/value-impact", "site_ids"),
                      ("/api/roznamcha-reports/wallet-balances", "site_ids")):
        response = limited.get(BASE_URL + path, params={key: site}, timeout=90)
        assert response.status_code == 403
        response = foreign.get(BASE_URL + path, params={key: site}, timeout=90)
        assert response.status_code in (200, 403, 404)
        if response.status_code == 200:
            body = response.json()
            assert not body["sections"]["sources"]
            assert not body["data"]
    selected = _req(ctx["owner_xx"], "/api/site-transfer-reports/value-impact", params={
        "site_ids": site, "date_from": "2026-01-01", "date_to": "2034-12-31"}).json()
    assert selected["sections"]["sources"]
    assert all(row["site_id"] == site for row in selected["sections"]["sources"])
    assert all(row["site_id"] == site for row in selected["data"])


@pytest.mark.asyncio
async def test_10_in_memory_backdated_rates_signed_correction_and_site_dead_stock(monkeypatch):
    # In-memory source fixtures only; no database or production/API is mocked or mutated.
    import material_report_sources as sources
    import inventory_report_views as views
    records = []
    def receipt(i, day, qty, amount, site="A", item="X", unit="kg", created=None, kind="grn_receive"):
        records.append({"id": i, "company_id": "unit-only", "site_id": site, "txn_date": day,
            "created_at": created or day, "txn_type": kind, "source_bill_id": "BILL",
            "items": [{"item_id": item, "item_name": "Same name", "unit": unit, "quantity": qty, "amount": amount}]})
    receipt("r1", "2028-01-01", 2, 20)
    receipt("r2", "2028-01-03", 1, 30, created="2028-01-04")
    receipt("backdated", "2028-01-02", 3, 60, created="2028-02-01")
    receipt("contra", "2028-01-04", -1, -10, kind="adjustment_plus")
    receipt("different-unit-id", "2028-01-01", 1, 7, site="B", item="Y", unit="tonne")
    receipt("other-site-recent", "2028-03-31", 1, 10, site="B")
    async def complete(collection, query, *args):
        if collection == "sites":
            return [{"id": "A", "name": "A"}, {"id": "B", "name": "B"}]
        if collection == "bills":
            return [{"id": "BILL", "party_id": "supplier", "party_name": "Supplier"}]
        if collection != "stock_transactions":
            return []
        date_filter = query.get("txn_date", {})
        site_filter = query.get("site_id", {}).get("$in")
        return [r for r in records if (not site_filter or r["site_id"] in site_filter)
            and (not date_filter.get("$lte") or r["txn_date"] <= date_filter["$lte"])
            and (not date_filter.get("$gt") or r["txn_date"] > date_filter["$gt"])]
    monkeypatch.setattr(sources, "complete", complete)
    monkeypatch.setattr(views, "complete", complete)
    monkeypatch.setattr(sources, "scoped", lambda user, selected: {"company_id": "unit-only", **({"site_id": {"$in": selected.split(",")}} if selected else {})})
    user = {"company_id": "unit-only"}
    prices = await views.inventory_view("rate-history", user, {"sites": "A", "date_to": "2028-04-01"})
    assert prices["data"][0]["latest_rate"] == 30
    assert prices["data"][0]["weighted_average_rate"] == round(110 / 6, 8)
    value = await views.inventory_view("valuation", user, {"sites": "A", "date_to": "2028-04-01"})
    assert value["total_value"] == 100
    assert value["data"][0]["quantity"] == 5
    by_item = await views.inventory_view("by-item", user, {"date_to": "2028-04-01"})
    assert len(by_item["data"]) == 2  # Same display name must not merge item IDs/units.
    by_site = await views.inventory_view("by-site", user, {"date_to": "2028-04-01"})
    assert all(row["quantity"] is None for row in by_site["data"])
    dead = await views.inventory_view("dead-stock", user, {"date_to": "2028-04-01", "days": 30})
    assert any(row["site_id"] == "A" and row["item_id"] == "X" for row in dead["data"])
    assert not any(row["site_id"] == "B" and row["item_id"] == "X" for row in dead["data"])


def test_11_export_known_amount_with_genuine_history_warning(ctx):
    from financial_report_common import report
    proof = balance_proof("UNIT-ONLY", "UNIT TEST declared history gap", opening=None,
                          increases=50, decreases=10, closing=40, missing=["UNIT TEST missing opening source"])
    payload = report("UNIT TEST incomplete history export", "2033-01-01", "2033-01-31",
        {"known_amount": 40, "total_balance": None}, basis="UNIT TEST ONLY — no business records created",
        reconciliation=[proof], missing_history=[{"warning": "UNIT TEST missing opening source"}])
    for format_name in ("excel", "pdf"):
        result = ctx["owner_xx"].post(BASE_URL + "/api/export/report", json={
            "report_name": "UNIT TEST incomplete history", "data": payload, "format": format_name}, timeout=90)
        assert result.status_code == 200
        if format_name == "excel":
            workbook = load_workbook(io.BytesIO(result.content), data_only=True)
            cells = [cell for sheet in workbook for row in sheet.iter_rows(values_only=True) for cell in row if cell is not None]
            text = " ".join(map(str, cells)).lower()
            assert 40 in cells
        else:
            text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(result.content)).pages).lower()
        assert "incomplete" in text
        assert "missing opening source" in text


@pytest.mark.asyncio
async def test_12_zero_value_goods_still_in_transit_until_quantity_settled(monkeypatch):
    import transfer_report_sources as sources
    import transfer_report_views as views
    transfer = {"id": "FREE", "transfer_no": "UNIT FREE GOODS", "company_id": "unit", "transfer_date": "2028-01-01",
        "source_site_id": "A", "destination_site_id": "B", "status": "received", "line_items": [
            {"item_id": "gift", "item_name": "Free material", "unit": "kg", "quantity": 5, "amount": 0}]}
    events = [{"id": str(index), "transfer_id": "FREE", "txn_type": kind, "txn_date": day, "site_id": site,
        "items": [{"item_id": "gift", "item_name": "Free material", "unit": "kg", "quantity": qty,
                   "amount": 0, "transfer_line_index": 0}]} for index, (day, kind, site, qty) in enumerate([
        ("2028-01-01", "transfer_out", "A", 5), ("2028-01-02", "transfer_in", "B", 2),
        ("2028-01-03", "return_in", "A", 1), ("2028-01-04", "transfer_in", "B", 2)])]
    async def complete(collection, query, *args):
        if collection == "site_transfers_v2":
            return [transfer]
        return [e for e in events if e["txn_date"] <= query["txn_date"]["$lte"]]
    monkeypatch.setattr(sources, "complete", complete)
    monkeypatch.setattr(sources, "scoped", lambda user, selected: {"company_id": "unit"})
    for day, status, pending in (("01", "dispatched", 5), ("02", "partially_received", 3), ("03", "partially_received", 2)):
        payload = await views.transfer_view("in-transit", {"company_id": "unit"}, {"date_to": "2028-01-" + day})
        assert len(payload["data"]) == 1
        assert payload["data"][0]["status"] == status
        assert payload["data"][0]["in_transit_value"] == 0
        assert payload["sections"]["item_lines"][0]["in_transit_quantity"] == pending
        assert any(p["unit"] == "kg" and p["closing"] == pending for p in payload["sections"]["reconciliation"])
    settled = await views.transfer_view("in-transit", {"company_id": "unit"}, {"date_to": "2028-01-04"})
    assert settled["data"] == []


@pytest.mark.asyncio
async def test_13_invalid_cash_history_is_not_invented_debit_or_zero(monkeypatch):
    from copy import deepcopy
    import wallet_report_views as views
    wallet = {"id": "W", "company_id": "unit", "wallet_type": "SITE", "site_id": "A", "owner_id": "A",
        "name": "UNIT wallet", "opening_balance": 1000, "opening_date": "2028-01-01"}
    malformed = {"id": "E", "wallet_id": "W", "entry_date": "2028-01-02", "entry_type": "UNKNOWN", "amount": 10}
    async def complete(collection, query, *args):
        if collection == "roznamcha_wallets":
            return [deepcopy(wallet)]
        if collection == "roznamcha_entries":
            return [deepcopy(malformed)] if query["entry_date"]["$lte"] >= malformed["entry_date"] else []
        return []
    monkeypatch.setattr(views, "complete", complete)
    monkeypatch.setattr(views, "scoped", lambda user, selected: {"company_id": "unit"})
    for start in ("2028-01-01", "2028-01-03"):
        payload = await views.wallet_view("wallet-balances", {"company_id": "unit"}, {"date_from": start, "date_to": "2028-01-04"})
        assert payload["data"][0]["current_balance"] is None
        assert payload["data"][0]["known_recorded_balance"] == 1000
        assert payload["data"][0]["debits"] == 0
        assert payload["sections"]["reconciliation"][0]["status"] == "incomplete"
    before = await views.wallet_view("wallet-balances", {"company_id": "unit"}, {"date_to": "2028-01-01"})
    assert before["data"][0]["current_balance"] == 1000
    assert before["sections"]["missing_history"] == []
    malformed.update(entry_type="CREDIT", amount=None)
    invalid_amount = await views.wallet_view("wallet-balances", {"company_id": "unit"}, {"date_to": "2028-01-04"})
    assert invalid_amount["data"][0]["current_balance"] is None
    assert invalid_amount["sections"]["sources"][0]["amount"] is None
