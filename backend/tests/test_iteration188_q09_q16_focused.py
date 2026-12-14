"""FU1750 read-only checks for Q09 Site Trade Dues and Q16 Company Money Summary (current source-position contract).

The old Feb/Mar/Apr fixture bills of Site A are no longer in FU1750, so these checks prove the report rules on whatever
FU1750 holds today: rows add up, cutoffs keep only dated invoices, site selection stays inside the site, Q09 and Q16 agree.
"""

from __future__ import annotations

import io
import json
import zipfile
from datetime import date, timedelta
from pathlib import Path

import pytest
import requests

from auth_session_helper import BASE_URL, login_session

MANIFEST = Path("/app/test_reports/full175/manifest.json")
CUTOFF = "2026-12-31"
DUE_PARTS = ("suppliers_due", "labour_due", "subcontract_due", "other_due", "withholding_due")


def m2(value: object) -> float:
    return round(float(value or 0.0) + 1e-9, 2)


def _xlsx_text(content: bytes) -> str:
    with zipfile.ZipFile(io.BytesIO(content)) as zf:
        return "\n".join(zf.read(n).decode("utf-8", errors="ignore") for n in zf.namelist() if n.endswith(".xml"))


def _get(session: requests.Session, path: str, **params: str) -> dict:
    resp = session.get(f"{BASE_URL}/api/simple-reports/{path}", params=params, timeout=180)
    assert resp.status_code == 200, f"{path}: {resp.status_code} {resp.text[:500]}"
    return resp.json()


@pytest.fixture(scope="module")
def fixture_data() -> dict:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    return {"company_code": manifest["company"]["company_code"], "owner_phone": manifest["company"]["owner_phone"],
            "site_a": manifest["masters"]["F175A"]["id"], "site_b": manifest["masters"]["F175B"]["id"]}


@pytest.fixture(scope="module")
def owner_session(fixture_data: dict) -> requests.Session:
    assert fixture_data["company_code"] == "FU1750"
    assert fixture_data["owner_phone"] == "9017532522"
    return login_session(fixture_data["company_code"], fixture_data["owner_phone"])


def test_q09_rows_add_up_and_tile_matches(owner_session: requests.Session) -> None:
    payload = _get(owner_session, "sites/due-snapshot", date_to=CUTOFF)
    assert payload["report_name"] == "Site Trade Dues"
    assert payload["table"], "FU1750 holds open supplier bills; due rows expected"
    for row in payload["table"]:
        assert m2(row["total_due"]) == m2(sum(row[k] for k in DUE_PARTS)), row
        assert m2(row["held_retention"]) <= m2(sum(row[k] for k in DUE_PARTS[:4])), row
    assert m2(payload["tiles"]["total_due"]) == m2(sum(r["total_due"] for r in payload["table"]))
    for position in payload["invoice_positions"]:
        assert position["source_id"] and position["source_type"] == "bill"
        assert position["bill_date"] <= CUTOFF


def test_q09_cutoff_keeps_only_invoices_dated_on_or_before(owner_session: requests.Session) -> None:
    later = _get(owner_session, "sites/due-snapshot", date_to=CUTOFF)["invoice_positions"]
    assert later, "invoice positions expected at year end"
    first = min(later, key=lambda p: p["bill_date"])
    before = (date.fromisoformat(first["bill_date"]) - timedelta(days=1)).isoformat()
    earlier = _get(owner_session, "sites/due-snapshot", date_to=before)["invoice_positions"]
    on_day = _get(owner_session, "sites/due-snapshot", date_to=first["bill_date"])["invoice_positions"]
    assert first["source_id"] not in {p["source_id"] for p in earlier}
    assert first["source_id"] in {p["source_id"] for p in on_day}
    assert {p["source_id"] for p in earlier} <= {p["source_id"] for p in later}


def test_q09_site_selection_stays_inside_selected_site(owner_session: requests.Session, fixture_data: dict) -> None:
    payload = _get(owner_session, "sites/due-snapshot", date_from="2026-01-01", date_to=CUTOFF, site_ids=fixture_data["site_a"])
    assert all(r["site_id"] == fixture_data["site_a"] for r in payload["table"])
    assert all(p["site"] == "Full175 Site A" for p in payload["invoice_positions"])
    assert m2(payload["tiles"]["total_due"]) == m2(sum(r["total_due"] for r in payload["table"]))


def _closing(accounts: list, kind: str) -> float:
    return m2(sum(a["closing"] for a in accounts if a["account_type"] == kind))


def test_q16_company_wide_blocks_match_their_sources(owner_session: requests.Session) -> None:
    payload = _get(owner_session, "company/money-summary", date_from="2026-01-01", date_to=CUTOFF)
    assert payload.get("report_contract") == "source-positions-v165"
    assert payload["basis"].startswith("Company:")
    sec, summary = payload["sections"], payload["sections"]["summary"]
    assert m2(summary["bank_balance"]) == _closing(sec["accounts"], "Bank")
    assert m2(summary["cash_balance"]) == _closing(sec["accounts"], "Cash wallet")
    assert m2(summary["liquid_money"]) == m2(summary["bank_balance"] + summary["cash_balance"])
    assert m2(summary["total_payables"]) == m2(sum(p["amount"] for p in sec["payables"]))
    assert m2(summary["total_receivables"]) == m2(sum(r["amount"] for r in sec["receivables"]))
    assert all(m2(b["amount"]) == m2(summary[b["key"]]) for b in sec["blocks"])
    assert {w["account"] for w in sec["disabled_wallets"]}.isdisjoint({a["account"] for a in sec["accounts"]})


def test_q16_supplier_payables_agree_with_q09(owner_session: requests.Session) -> None:
    money = _get(owner_session, "company/money-summary", date_from="2026-01-01", date_to=CUTOFF)
    dues = _get(owner_session, "sites/due-snapshot", date_from="2026-01-01", date_to=CUTOFF)
    supplier_now = m2(sum(p["amount"] for p in money["sections"]["payables"] if p["family"] == "supplier_current"))
    assert supplier_now == m2(sum(r["payable_now"] for r in dues["table"]))


def test_q16_site_selected_scope_behavior(owner_session: requests.Session, fixture_data: dict) -> None:
    company = _get(owner_session, "company/money-summary", date_from="2026-01-01", date_to=CUTOFF)
    site = _get(owner_session, "company/money-summary", date_from="2026-01-01", date_to=CUTOFF, site_ids=fixture_data["site_a"])
    assert site["basis"].startswith("Site view")
    sec, summary = site["sections"], site["sections"]["summary"]
    assert {a["account_id"] for a in sec["accounts"]} <= {a["account_id"] for a in company["sections"]["accounts"]}
    assert m2(summary["bank_balance"]) == _closing(sec["accounts"], "Bank")
    assert all(p.get("site_id") == fixture_data["site_a"] for p in sec["payables"]), sec["payables"]
    assert m2(summary["total_payables"]) == m2(sum(p["amount"] for p in sec["payables"]))


def test_q16_export_contains_source_reference_fragments(owner_session: requests.Session) -> None:
    payload = _get(owner_session, "company/money-summary", date_from="2026-01-01", date_to=CUTOFF)
    fragments = sorted({str(r["source_id"])[:8] for name in ("payables", "receivables")
                        for r in payload["sections"][name] if r.get("source_id")})
    assert fragments, "payables/receivables carry source ids"
    xlsx = owner_session.post(f"{BASE_URL}/api/export/report", json={"report_name": "FU1750 Q16", "data": payload, "format": "excel"}, timeout=180)
    assert xlsx.status_code == 200, xlsx.text[:500]
    text = _xlsx_text(xlsx.content)
    missing = [f for f in fragments if f not in text]
    assert not missing, f"source-id fragments missing from Q16 XLSX: {missing}"


def test_readonly_actor_can_read_scoped_q09_and_q16(fixture_data: dict) -> None:
    readonly = login_session("FU1750", "9017532604")
    _get(readonly, "sites/due-snapshot", date_to="2026-04-30", site_ids=fixture_data["site_a"])
    _get(readonly, "company/money-summary", date_to=CUTOFF, site_ids=fixture_data["site_a"])


def test_cross_company_cannot_read_fu1750_scope(fixture_data: dict) -> None:
    other = login_session("JO2026", "9000000201")   # XX0000 was removed in the 2026-11-14 cleanup
    probe = other.get(f"{BASE_URL}/api/simple-reports/sites/due-snapshot",
                      params={"date_to": CUTOFF, "site_ids": fixture_data["site_a"]}, timeout=120)
    payload = probe.json() if probe.headers.get("content-type", "").startswith("application/json") else {}
    empty_ok = probe.status_code == 200 and payload.get("table") == [] and payload.get("invoice_positions") == []
    assert probe.status_code in (401, 403, 404) or empty_ok, str(payload)[:700]
