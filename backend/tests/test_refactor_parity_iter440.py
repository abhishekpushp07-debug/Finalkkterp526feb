# Refactor regression (iter440) — READ-ONLY: Current Status, detailed-analysis, partb-drilldown (all fields), baaki-lines, aggregates
import pytest

from tests.auth_session_helper import BASE_URL, login_session

R = f"{BASE_URL}/api/simple-reports/company"
D = f"{BASE_URL}/api/dashboard/company-report"
S1 = "19d839b6-160b-4059-a39b-fbf5d0488528"


@pytest.fixture(scope="module")
def owner():
    return login_session("ST7301", "9111107301")


@pytest.fixture(scope="module")
def wa():
    return login_session("WA2606", "9111102606")


# Current Status endpoint (company + one site + party_type + registry + fallback)
def test_current_status(owner):
    r = owner.get(f"{D}/current_status_v1", params={"site_id": "all"}, timeout=200)
    assert r.status_code == 200, r.text[:300]
    d = r.json()
    assert not d.get("error"), d.get("error")
    print("CS keys", sorted(d.keys())[:30])
    s = owner.get(f"{D}/current_status_v1", params={"site_id": S1}, timeout=200)
    assert s.status_code == 200 and not s.json().get("error")
    p = owner.get(f"{D}/current_status_v1", params={"site_id": "all", "party_type": "supplier", "from_date": "2026-04-01", "to_date": "2027-03-31"}, timeout=200)
    assert p.status_code == 200 and not p.json().get("error")
    reg = owner.get(f"{D}/current_status_registry_v1", timeout=120)
    assert reg.status_code == 200, reg.text[:200]


# detailed-analysis for ST7301 and WA2606
@pytest.mark.parametrize("who", ["owner", "wa"])
def test_detailed_analysis(who, request):
    sess = request.getfixturevalue(who)
    r = sess.get(f"{R}/detailed-analysis", timeout=280)
    assert r.status_code == 200, r.text[:300]
    d = r.json()
    kpis = d["kpis"]
    assert kpis and [k["no"] for k in kpis] == list(range(1, len(kpis) + 1))
    groups = {k["group"] for k in kpis}
    print(who, len(kpis), "kpis groups", groups)
    assert "Cumulative" in groups


# partb-drilldown: every allowed field, company level + one site
def test_partb_all_fields(owner):
    bad = owner.get(f"{R}/partb-drilldown", params={"field": "nope"}, timeout=60).json()
    assert "error" in bad and bad["rows"] == []
    import re
    fields = re.findall(r"'([a-z_0-9]+)'", bad["error"].split("Allowed:")[1])
    assert len(fields) > 10
    fails = []
    for f in fields:
        for sid in (None, S1):
            p = {"field": f, "date_from": "2026-04-01", "date_to": "2027-03-31"}
            if sid:
                p["site_id"] = sid
            r = owner.get(f"{R}/partb-drilldown", params=p, timeout=200)
            if r.status_code != 200 or r.json().get("error") or "rows" not in r.json():
                fails.append((f, sid, r.status_code, r.text[:150]))
    print("fields", len(fields))
    assert not fails, fails


# baaki-lines + total-party-dues + aggregates (used by Insights KPI modals)
@pytest.mark.parametrize("path", ["baaki-lines", "total-party-dues", "supplier-aggregate", "concurrent-suppliers",
                                  "concurrent-parties", "party-individual-aggregate"])
def test_misc_company(owner, path):
    r = owner.get(f"{R}/{path}", timeout=200)
    assert r.status_code in (200, 422), r.text[:300]
    print(path, r.status_code, str(r.json())[:200])
    if path == "baaki-lines":
        assert r.json()["company"]["due"]["total"] >= 0
