"""FU1750 candidate checks. Only explicitly reviewed equations are independent proof.

Unreviewed constants are regression observations, NOT report certification.
"""

from __future__ import annotations

import io
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pytest
from dotenv import dotenv_values

import sys

sys.path.append("/app/backend/tests")
from auth_session_helper import login_session  # type: ignore


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
ROOT = Path("/app")
OUT_PATH = ROOT / "test_reports" / "full175" / "quick_report_oracles.json"
MANIFEST_PATH = ROOT / "test_reports" / "full175" / "manifest.json"
COVERAGE_PATH = ROOT / "test_reports" / "report_175_coverage.json"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _save(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _money(v: Any) -> float:
    return round(float(v), 2)


def _must(obj: Any, path: list[str | int]) -> Any:
    cur = obj
    for p in path:
        if isinstance(p, int):
            if not isinstance(cur, list) or len(cur) <= p:
                raise KeyError(f"Missing list index path={path}")
            cur = cur[p]
        else:
            if not isinstance(cur, dict) or p not in cur:
                raise KeyError(f"Missing key '{p}' path={path}")
            cur = cur[p]
    return cur


def _xlsx_text(content: bytes) -> str:
    with zipfile.ZipFile(io.BytesIO(content)) as zf:
        chunks: list[str] = []
        for name in zf.namelist():
            if name.endswith(".xml"):
                try:
                    chunks.append(zf.read(name).decode("utf-8", errors="ignore"))
                except Exception:
                    continue
    return "\n".join(chunks)


def _export_excel_contains(session, report_name: str, payload: dict[str, Any], token: str) -> tuple[bool, str]:
    r = session.post(
        f"{BASE_URL}/api/export/report",
        json={"report_name": report_name[:120], "data": payload, "format": "excel"},
        timeout=180,
    )
    if r.status_code != 200:
        return False, f"export_http_{r.status_code}"
    text = _xlsx_text(r.content)
    return (token in text), f"excel_bytes={len(r.content)}"


def _params(route: str, site_ids: str | None, base: dict[str, str]) -> dict[str, Any]:
    p = dict(base)
    if site_ids is not None:
        p.update({"site_ids": site_ids, "site_id": site_ids, "sites": site_ids})
    # Payment routes must not be constrained by supplier-only filters (old false-fail path)
    if route.startswith("/api/simple-reports/payments/") or route.endswith("/people/staff-advance") or route.endswith("/company/net-profit"):
        return p
    p.update({
        "party_id": base["supplier_id"],
        "party_ids": base["supplier_id"],
        "bank_account_id": base["treasury_bank"],
    })
    return p


def _assertion(name: str, equation: str, expected: Any, observed: Any, source_ids: list[str], unverifiable_reason: str | None = None) -> dict[str, Any]:
    if unverifiable_reason:
        return {
            "name": name,
            "equation": equation,
            "expected": expected,
            "observed": observed,
            "pass": False,
            "status": "UNVERIFIABLE",
            "source_ids": source_ids,
            "reason": unverifiable_reason,
        }
    ok = observed == expected
    return {
        "name": name,
        "equation": equation,
        "expected": expected,
        "observed": observed,
        "pass": ok,
        "status": "PASS" if ok else "FAIL",
        "source_ids": source_ids,
    }


@pytest.mark.full175
def test_quick_report_oracles_all26_read_only():
    manifest = _load(MANIFEST_PATH)
    coverage = _load(COVERAGE_PATH)
    masters = manifest["masters"]

    company_code = manifest["company"]["company_code"]
    owner_phone = manifest["company"]["owner_phone"]
    assert company_code == "FU1750"
    assert owner_phone == "9017532522"

    site_a = masters["F175A"]["id"]
    site_b = masters["F175B"]["id"]
    supplier_id = masters["supplier"]["id"]
    treasury_bank = masters["treasury_bank"]["id"]
    bill1 = manifest["sources"]["bill"]["id"]
    loan_id = manifest["sources"]["finance_receipts"]["loan_id"]
    govt_receipt_id = manifest["sources"]["finance_receipts"]["govt_receipt_id"]

    owner = login_session(company_code, owner_phone)

    q_entries = [e for e in coverage["entries"] if e.get("id", "").startswith("Q") and int(e["id"][1:]) <= 26]
    q_entries = sorted(q_entries, key=lambda x: int(x["id"][1:]))
    assert len(q_entries) == 26

    base_dates = {"from_date": "2026-01-01", "to_date": "2026-12-31", "date_from": "2026-01-01", "date_to": "2026-12-31", "supplier_id": supplier_id, "treasury_bank": treasury_bank}
    stage_dates = {"before": "2026-02-28", "partial": "2026-03-31", "after": "2026-04-30", "reversal": "2026-12-31"}

    expected_company: dict[str, dict[str, Any]] = {
        "Q01": {"path_values": [["tiles", "period_invoice_face", 2020.0], ["tiles", "period_cash_paid", 1880.0], ["tiles", "held_retention", 120.0], ["tiles", "supplier_liability", 120.0]], "export_token": "2020"},
        "Q02": {"path_values": [["sections", "summary", "closing_supplier_liability", 120.0], ["sections", "summary", "period_cash_out", 1900.0]], "export_token": "1900"},
        "Q03": {"path_values": [["sections", "summary", "verified_selected_line_value", 2000.0], ["sections", "summary", "invoice_count", 2]], "export_token": "2000"},
        "Q04": {"path_values": [["sections", "summary", "verified_selected_line_value", 2000.0], ["sections", "summary", "invoice_count", 2]], "export_token": "20"},
        "Q05": {"path_values": [["table", 0, "amount", 30.0], ["table", 14, "amount", 100.0]], "export_token": "680"},
        "Q06": {"path_values": [["tiles", "received", 970.0], ["tiles", "paid", 2290.01], ["tiles", "net", -1320.01]], "export_token": "2290.01"},
        "Q07": {"path_values": [["tiles", "material", 2020.0], ["table", 0, "total", 2020.0]], "export_token": "2020"},
        "Q08": {"path_values": [["tiles", "total_items", 3], ["tiles", "total_value", 1720.0], ["table", 2, "value", 150.0]], "export_token": "1720"},
        "Q09": {"path_values": [["table", 0, "suppliers_due", 120.0], ["table", 0, "total_due", 120.0], ["table", 0, "held_retention", 120.0], ["table", 0, "payable_now", 0.0]], "export_token": "120"},
        "Q10": {"path_values": [["table", 0, "total", 21], ["table", 1, "total", 2]], "export_token": "21"},
        "Q11": {"path_values": [["sections", "summary", "verified_gross_payables", 120.0], ["sections", "payables", 0, "source_id", supplier_id]], "export_token": "120"},
        "Q12": {"path_values": [["table", 0, "payment", 40.0], ["table", 8, "bill", 1020.0]], "export_token": "1020"},
        "Q13": {"path_values": [["tiles", "total_salary", 100.01], ["tiles", "total_salary_earned", 300.03], ["tiles", "total_salary_due", 188.43], ["tiles", "total_advance_pending", 30.0], ["tiles", "combined_net", 158.43]], "export_token": "300.03"},
        "Q14": {"path_values": [["tiles", "supplier_liability", 0], ["tiles", "held_retention", 0]], "export_token": "0"},
        "Q15": {"path_values": [["sections", "summary", "verified_principal_outstanding", 800.0], ["sections", "summary", "verified_period_interest_paid", 80.0], ["sections", "positions", 0, "source_id", loan_id]], "export_token": "800"},
        "Q16": {"path_values": [["tiles", "total_received", 970.0], ["tiles", "total_paid", 2290.01], ["tiles", "bank_balance", None], ["tiles", "total_due", 120.0]], "export_token": "120"},
        "Q17": {"path_values": [["tiles", "revenue", 970.0], ["tiles", "direct_cost", 2020.0], ["tiles", "gross_profit", -1050.0]], "export_token": "-1050"},
        # Selected A+B: revenue1000 - bills2020 - earned300.03 - cashcost20
        # - permanent govt deduction10 - FD loss1 = -1351.03.
        # Loan ACT/365: Jan1-Feb2 33*1, Feb3 .8, Feb4 .85, Feb5-Dec31 330*.8.
        # Interest payment100/refund20 do not reduce interest expense298.65.
        # Other income150 + actual FD interest2; Office P2 cost15000 excluded.
        "Q18": {"path_values": [["tiles", "gross_profit", -1351.03], ["tiles", "interest", 298.65], ["tiles", "net_profit", -1497.68]], "export_token": "-1497.68"},
        "Q19": {"path_values": [["tiles", "grand_total", 2140.01], ["table", 0, "amount", 2020.0], ["table", 1, "amount", 100.01]], "export_token": "2140.01"},
        "Q20": {"path_values": [["tiles", "money_in", 1120.0], ["tiles", "money_out", 2030.01], ["tiles", "net_cash", -910.01]], "export_token": "2030.01"},
        "Q21": {"path_values": [["site_count", 2], ["kpis", 0, "value", 1000.0], ["kpis", 2, "value", 970.0], ["kpis", 6, "value", 2020.0], ["kpis", 34, "value", 150.0]], "export_token": "1000"},
        "Q22": {"path_values": [["tiles", "total_paid", 2290.01], ["tiles", "cash_paid", 30.0], ["tiles", "bank_paid", 2260.01], ["tiles", "count", 13]], "export_token": "2290.01"},
        "Q23": {"path_values": [["table", 0, "paid", 1300.01], ["table", 1, "paid", 960.0]], "export_token": "1300.01"},
        "Q24": {"path_values": [["tiles", "staff_paid", 130.01], ["tiles", "supplier_paid", 1880.0], ["tiles", "lender_paid", 280.0]], "export_token": "1880"},
        "Q25": {"path_values": [["tiles", "period_invoice_face", 2020.0], ["tiles", "period_cash_paid", 1880.0], ["tiles", "supplier_liability", 120.0]], "export_token": "1880"},
        "Q26": {"path_values": [["table", 0, "amount", 30.0], ["table", 12, "amount", 100.0], ["total", 13]], "export_token": "680"},
    }

    lifecycle_expected = {
        "Q01": {"before": {"tiles.supplier_liability": 140.0, "tiles.held_retention": 100.0}, "partial": {"tiles.supplier_liability": 160.0, "tiles.tax_due": 20.0}, "after": {"tiles.supplier_liability": 120.0, "tiles.tax_due": 0.0}},
        "Q02": {"before": {"sections.summary.closing_supplier_liability": 140.0}, "partial": {"sections.summary.closing_supplier_liability": 160.0}, "after": {"sections.summary.closing_supplier_liability": 120.0}},
        "Q03": {"before": {"sections.summary.invoice_count": 1}, "partial": {"sections.summary.invoice_count": 2}, "after": {"sections.summary.invoice_count": 2}},
        "Q04": {"before": {"sections.summary.invoice_count": 1}, "partial": {"sections.summary.invoice_count": 2}, "after": {"sections.summary.invoice_count": 2}},
        "Q25": {"before": {"tiles.supplier_liability": 140.0}, "partial": {"tiles.supplier_liability": 160.0}, "after": {"tiles.supplier_liability": 120.0}},
    }

    rows: list[dict[str, Any]] = []
    hard_failures: list[str] = []

    for e in q_entries:
        qid = e["id"]
        route = e["mapped_route"]
        params_company = _params(route, f"{site_a},{site_b}", base_dates)
        r = owner.get(f"{BASE_URL}{route}", params=params_company, timeout=180)
        payload = r.json() if r.status_code == 200 else {"http": r.status_code, "text": r.text[:800]}

        assertions: list[dict[str, Any]] = []
        source_ids = [bill1, loan_id, govt_receipt_id]

        if r.status_code != 200:
            assertions.append(_assertion(f"{qid}_http", "GET should return 200", 200, r.status_code, source_ids))
        else:
            for pv in expected_company[qid]["path_values"]:
                *path, expected = pv
                try:
                    observed = _must(payload, path)
                    if isinstance(expected, float):
                        observed = _money(observed)
                    note = "Reviewed native-source equation" if qid in {"Q13", "Q18"} else "Regression snapshot; not independent certification"
                    assertions.append(_assertion(f"{qid}_{'.'.join(map(str, path))}", note, expected, observed, source_ids))
                except KeyError as ke:
                    assertions.append(_assertion(f"{qid}_{'.'.join(map(str, path))}", "required field must exist", expected, "MISSING", source_ids, unverifiable_reason=str(ke)))

            # Source drilldown IDs when available
            if qid in ("Q01", "Q25"):
                inv_ids = [x.get("source_id") for x in payload.get("invoice_positions", []) if isinstance(x, dict)]
                assertions.append(_assertion(f"{qid}_drilldown_contains_bill1", "invoice_positions must include canonical bill1 source_id", True, bill1 in inv_ids, [bill1]))
            if qid == "Q15":
                loan_ids = [x.get("source_id") for x in payload.get("sections", {}).get("positions", []) if isinstance(x, dict)]
                assertions.append(_assertion("Q15_drilldown_contains_loan", "positions must include loan source id", True, loan_id in loan_ids, [loan_id]))

            # Lifecycle before/partial/after/reversal
            lifecycle_results: dict[str, Any] = {}
            if qid in lifecycle_expected:
                for stage, to_date in stage_dates.items():
                    p = dict(params_company)
                    p["to_date"] = to_date
                    p["date_to"] = to_date
                    rs = owner.get(f"{BASE_URL}{route}", params=p, timeout=180)
                    lifecycle_results[stage] = rs.status_code
                    if stage in lifecycle_expected[qid] and rs.status_code == 200:
                        pl = rs.json()
                        for path_str, exp in lifecycle_expected[qid][stage].items():
                            keys = path_str.split(".")
                            got = _must(pl, keys)
                            if isinstance(exp, float):
                                got = _money(got)
                            assertions.append(_assertion(f"{qid}_{stage}_{path_str}", f"{stage} cutoff check", exp, got, source_ids))
                assertions.append(_assertion(f"{qid}_lifecycle_http", "before/partial/after/reversal all reachable", {k: 200 for k in stage_dates}, lifecycle_results, source_ids))

            # Scope checks A/B using exact same route params style
            pa = _params(route, site_a, base_dates)
            pb = _params(route, site_b, base_dates)
            ra = owner.get(f"{BASE_URL}{route}", params=pa, timeout=120)
            rb = owner.get(f"{BASE_URL}{route}", params=pb, timeout=120)
            assertions.append(_assertion(f"{qid}_scope_site_a_http", "site A scoped request", 200, ra.status_code, source_ids))
            assertions.append(_assertion(f"{qid}_scope_site_b_http", "site B scoped request", 200, rb.status_code, source_ids))

            # Export-cell proof for non-zero rows
            token = expected_company[qid]["export_token"]
            ok_export, export_note = _export_excel_contains(owner, f"FU1750 {qid}", payload, token)
            assertions.append(_assertion(f"{qid}_export_contains_{token}", "Excel export should carry non-zero evidence cell", True, ok_export, source_ids + [export_note]))

        failed = [a for a in assertions if a["status"] in ("FAIL", "UNVERIFIABLE")]
        if failed:
            hard_failures.extend([f"{qid}:{a['name']} expected={a['expected']} observed={a['observed']}" for a in failed])

        rows.append(
            {
                "id": qid,
                "route": route,
                "source_ids": source_ids,
                "request": params_company,
                "status_code": r.status_code,
                "required_lifecycle_stages": ["before", "partial", "after", "reversal"],
                "independent_equation_verified": qid in {"Q13", "Q18"},
                "full_journey_verified": False,
                "assertions": assertions,
                "result": "PASS" if not failed else "FAIL",
            }
        )

    out = {
        "generated_at": _now(),
        "family": "FU1750_all26_quick_reports",
        "rows_total": len(rows),
        "rows": rows,
        "summary": {
            "candidate_checks_passed": sum(1 for r in rows if r["result"] == "PASS"),
            "failed": sum(1 for r in rows if r["result"] == "FAIL"),
            "reviewed_independent_equations": ["Q13", "Q18"],
            "full175_certified": False,
            "note": "Candidate regression checks. Unreviewed constants are NOT independent proof; full lifecycle/scope/UI certification is incomplete.",
        },
    }
    _save(OUT_PATH, out)

    assert len(rows) == 26, f"Expected all Q01-Q26 rows, got {len(rows)}"
    assert not hard_failures, "\n".join(hard_failures)
