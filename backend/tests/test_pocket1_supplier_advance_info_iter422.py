"""Phase 1 Pocket 1 (owner 2026-12-07, 'Kharcha ka Ek Niyam'): Advance to Supplier is information only.
Shown with its own value / drilldown, never inside Total Expense / Status / profit / bridges / owner app / Insights aggregate.
READ-ONLY: GET requests only (ST7301 owner + FU1750 owner)."""
import pytest

from auth_session_helper import BASE_URL, login_session

SPAN = {"from_date": "2020-01-01", "to_date": "2026-12-31"}
DSPAN = {"date_from": "2020-01-01", "date_to": "2026-12-31"}
FY = {"date_from": "2026-04-01", "date_to": "2026-11-30"}
# Total Expense moves with other tests' writes and with later pockets (Pocket 3 added contractor payments): every surface must equal the card.


def get(s, path, **p):
    r = s.get(f"{BASE_URL}{path}", params=p, timeout=240)
    assert r.status_code == 200, (path, r.status_code, r.text[:300])
    return r.json()


def formula(r):
    return round((r.get("total_bill_value") or 0) + (r.get("total_cost") or 0) + (r.get("transfer_kharcha") or 0), 2)


def status_of(r):
    return round((r.get("effective_revenue") or 0) + (r.get("income_from_source") or 0) + (r.get("transfer_income") or 0) - (r.get("total_expense") or 0), 2)


@pytest.fixture(scope="module")
def st():
    return login_session("ST7301", "9111107301")


@pytest.fixture(scope="module")
def fu():
    return login_session("FU1750", "9017532522")


@pytest.fixture(scope="module")
def card(st):
    return get(st, "/api/dashboard/company-report/current_status_v1", **SPAN)


# --- Current Status card (company + every site) ---
class TestCard:
    def test_company_totals(self, card):
        t = card["company_totals"]
        assert t["advance_to_supplier"] > 0   # the figure moves with other tests' writes; every surface below must equal the card
        assert abs(t["total_expense"] - formula(t)) < 0.01

    def test_company_status(self, card):
        t = card["company_totals"]
        assert abs(t["status_value"] - status_of(t)) < 0.01, (t["status_value"], status_of(t))

    def test_every_site_row(self, card):
        rows = card["site_table"]
        assert rows
        bad = [(r["site_name"], r["total_expense"], formula(r)) for r in rows if abs(r["total_expense"] - formula(r)) > 0.01]
        assert not bad, bad
        bad_s = [(r["site_name"], r["status_value"], status_of(r)) for r in rows if abs(r["status_value"] - status_of(r)) > 0.01]
        assert not bad_s, bad_s
        assert abs(sum(r.get("advance_to_supplier") or 0 for r in rows) - card["company_totals"]["advance_to_supplier"]) < 0.01


# --- Part B drilldown ---
class TestDrill:
    def test_total_expense_drill(self, st, card):
        d = get(st, "/api/simple-reports/company/partb-drilldown", field="total_expense", **DSPAN)
        m = d["meta"]
        assert m["total"] == card["company_totals"]["total_expense"]
        assert m["reconciliation_difference"] == 0
        assert m["info_only"] is False
        assert not [r for r in d["rows"] if "advance to supplier" in str(r.get("source", "")).lower()]

    def test_advance_drill(self, st, card):
        d = get(st, "/api/simple-reports/company/partb-drilldown", field="advance_to_supplier", **DSPAN)
        assert d["meta"]["total"] == card["company_totals"]["advance_to_supplier"] and d["meta"]["info_only"] is True
        assert abs(sum(r.get("total_amount") or 0 for r in d["rows"]) - card["company_totals"]["advance_to_supplier"]) < 0.01

    def test_site_level_drill(self, st, card):
        site = max(card["site_table"], key=lambda r: r.get("advance_to_supplier") or 0)
        d = get(st, "/api/simple-reports/company/partb-drilldown", field="total_expense", site_id=site["site_id"], **DSPAN)
        assert d["meta"]["total"] == site["total_expense"] and d["meta"]["reconciliation_difference"] == 0
        a = get(st, "/api/simple-reports/company/partb-drilldown", field="advance_to_supplier", site_id=site["site_id"], **DSPAN)
        assert a["meta"]["total"] == site["advance_to_supplier"] and a["meta"]["info_only"] is True


# --- Detailed analysis (Insights) ---
class TestAnalysis:
    def test_grand_totals_and_breakdown(self, st, card):
        an = get(st, "/api/simple-reports/company/detailed-analysis", **DSPAN)
        g = an["grand_totals"]
        assert g["total_expense"] == card["company_totals"]["total_expense"] and g["advance_to_supplier"] == card["company_totals"]["advance_to_supplier"]
        kpi = next(k for k in an["kpis"] if k.get("drilldown_type") == "expense_aggregate")
        assert kpi["expense_breakdown"]["supplier_advance_in_total"] == 0
        labels = [r.get("label", "") for blk in (kpi.get("drilldown_data") or kpi.get("breakdown") or []) if isinstance(blk, dict) for r in blk.get("rows", [])]
        text = repr(kpi)
        assert "2a. Advance to Supplier" not in text, labels
        bad = [r["site_name"] for r in an["site_table"] if abs(r["total_expense"] - formula(r)) > 0.01]
        assert not bad, bad

    def test_aggregate_heads_fy(self, st):
        an = get(st, "/api/simple-reports/company/detailed-analysis", **FY)
        eb = next(k for k in an["kpis"] if k.get("drilldown_type") == "expense_aggregate")["expense_breakdown"]
        assert eb["supplier_advance_in_total"] == 0


# --- Site Trace bridges ---
class TestTrace:
    def test_company_trace(self, st):
        tr = get(st, "/api/simple-reports/company/site-trace", **DSPAN)
        assert all(b["matches"] for b in tr["bridges"]), tr["bridges"]
        assert not any("Advance to Supplier" in b["label"] for b in tr["bridges"])

    def test_every_site_trace(self, st, card):
        broken = []
        for r in card["site_table"]:
            tr = get(st, "/api/simple-reports/company/site-trace", site_id=r["site_id"], **DSPAN)
            broken += [(r["site_name"], b["label"], b["difference"]) for b in tr["bridges"] if not b["matches"]]
        assert not broken, broken


# --- Owner Android app ---
class TestOwnerApp:
    def test_check(self, st):
        ck = get(st, "/api/owner-app/v1/check/current-status")
        assert ck["ok"] is True and all(c["ok"] for c in ck["checks"]), [c for c in ck["checks"] if not c["ok"]]

    def test_report_tiles(self, st, card):
        rp = get(st, "/api/owner-app/v1/reports/current-status", date_from="2020-01-01", date_to="2026-12-31")
        items = [i for blk in rp["blocks"] if blk.get("type") == "tiles" for i in blk["items"]]
        adv = [i for i in items if i.get("key") == "advance_to_supplier"]
        assert adv and all(i["role"] == "info" for i in adv)
        te = next(i for i in items if i["label"] == "Total Expense")
        assert te["value"] == card["company_totals"]["total_expense"], te


# --- Regression FU1750 (other company) ---
class TestFU1750:
    def test_fy_card(self, fu):
        c = get(fu, "/api/dashboard/company-report/current_status_v1", from_date=FY["date_from"], to_date=FY["date_to"])
        rows = [c["company_totals"], *c["site_table"]]
        bad = [(r.get("site_name"), r["total_expense"], formula(r)) for r in rows if abs(r["total_expense"] - formula(r)) > 0.01]
        assert not bad, bad

    def test_rule_v26_sheet_old_side(self, fu):
        sh = get(fu, "/api/simple-reports/company/rule-v26", **FY)
        assert sh
