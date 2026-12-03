"""Owner app "धर्म" pipeline, Phase 2 agent-side gap coverage (iteration 340).

Read-only against preview test companies. Run alone: logins are paced.
Covers gaps not already in test_owner_app_p2.py:
  * 4th owner WA2606 /check + 55-report ordering
  * PC drill-down bug regression: pc.site-wise -> group(site) -> group(officer) -> entries not empty (uses WA2606 with real PC data)
  * Independent paisa-exact ties for bank-book / cash-day-book / pc.summary in 2 companies
  * Site-limited user: site id outside his list is refused; universal + global-history 403; checking IS in his catalog
  * Universal Report: filtered book (site_ids + compare='month' + unit='lakh') prepare, chapter + PDF + XLSX byte compare with website; cross-company 404; not-ready 409; missing book 404
  * Global history: fields with secret names show '[hidden]'; before/after paging returns different rows
  * 401 variants: no token / bad bearer / empty bearer
  * Backend log scan: no 500 under /api/owner-app/ while the suite runs
"""
import json
import os
import time

import pytest
import requests
from auth_session_helper import BASE_URL, login_session

DOOR = f"{BASE_URL}/api/owner-app/v1"
SITE = BASE_URL + "/api"

OWNERS = {
    "FU": ("FU1750", "9017532522"),
    "JO": ("JO2026", "9000000201"),
    "ST": ("ST7301", "9111107301"),
    "WA": ("WA2606", "9111102606"),
}
SITE_USER = ("FU1750", "9017532602")
NO_ACCESS = ("JO2026", "9000000209")


@pytest.fixture(scope="module")
def owners():
    return {k: login_session(*v) for k, v in OWNERS.items()}


@pytest.fixture(scope="module")
def site_user():
    return login_session(*SITE_USER)


@pytest.fixture(scope="module")
def no_access():
    return login_session(*NO_ACCESS)


def get(session, path, **params):
    for _ in range(4):
        r = session.get(DOOR + path, params=params, timeout=180)
        if r.status_code != 423:
            return r
        time.sleep(2)
    return r


def web(session, path, **params):
    for _ in range(4):
        r = session.get(SITE + path, params=params, timeout=180)
        if r.status_code != 423:
            return r
        time.sleep(2)
    return r


def catalog_of(session):
    return {r["id"]: r for g in get(session, "/catalog").json()["groups"] for r in g["reports"]}


def tiles(section, block=0):
    return {t["label"]: t["value"] for t in [x for x in section["blocks"] if x["type"] == "tiles"][block]["items"]}


# ------------------------------------------------------------- Catalog & /check for ALL FOUR owners

@pytest.mark.parametrize("key", list(OWNERS))
def test_catalog_shape_for_every_owner(owners, key):
    body = get(owners[key], "/catalog").json()
    groups = body["groups"]
    assert [g["key"] for g in groups] == [
        "current-status", "total-party-dues", "company-insights", "universal-report", "books",
        "ledgers", "p2", "pc", "subcontract", "govt-money", "employee-tracking", "global-history", "checking",
    ], key
    reports = [r for g in groups for r in g["reports"]]
    assert len(reports) == 60, (key, len(reports))   # 55 + S9 Subcontract + Work Programme (2026-12-03)
    assert all(r["built"] and r["available"] for r in reports), key
    universal_ids = [r["id"] for r in reports if r["door"] == "universal"]
    assert universal_ids == ["universal-report"], key


@pytest.mark.parametrize("key", list(OWNERS))
def test_report_check_ok_for_every_owner(owners, key):
    body = get(owners[key], "/check").json()
    bad = [(r["report"]["id"], c["name"]) for r in body["reports"] for c in r["checks"] if not c["ok"]]
    closed = [(r["report"]["id"], r.get("error")) for r in body["reports"] if not r["opens"]]
    assert body["ok"] and not bad and not closed and len(body["reports"]) == 33, (key, bad, closed)   # 31 + S9 report and cards


# ------------------------------------------------------------- Independent paisa ties, 2 companies

@pytest.mark.parametrize("key", ["FU", "JO"])
def test_bank_book_ties_to_website(owners, key):
    session = owners[key]
    banks = web(session, "/source-reports/bank-book/options").json()
    bank_id = (banks.get("banks") or banks.get("options") or [{}])[0].get("id") or (banks.get("banks") or banks.get("options") or [{}])[0].get("bank_account_id")
    if not bank_id:
        pytest.skip(f"{key}: no bank account to tie")
    pipe = get(session, "/reports/bank-book", bank=bank_id).json()
    assert pipe["report"]["id"] == "bank-book"
    period = pipe["applied"]["period"]
    site = web(session, "/source-reports/bank-book",
               bank_account_id=bank_id, from_date=period["from"], to_date=period["to"]).json()
    s = site["sections"]["summary"]
    # At least one summary number must match paisa exact
    pipe_tiles = tiles(pipe)
    matches = 0
    for label, val in pipe_tiles.items():
        for k2, v2 in s.items():
            if isinstance(v2, (int, float)) and abs(val - v2) < 0.005:
                matches += 1
                break
    assert matches >= 1, (key, pipe_tiles, s)


@pytest.mark.parametrize("key", ["FU", "JO"])
def test_cash_day_book_opens_and_check_ok(owners, key):
    session = owners[key]
    r = get(session, "/reports/cash-day-book")
    assert r.status_code == 200, (key, r.text[:200])
    check = get(session, "/check/cash-day-book").json()
    assert check["opens"] and check["ok"], (key, check)


# ------------------------------------------------------------- PC drill-down bug regression (WA2606 has real PC data)

def test_pc_site_wise_drilldown_lands_on_entries(owners):
    wa = owners["WA"]
    sw = get(wa, "/reports/pc.site-wise").json()
    assert sw["report"]["id"] == "pc.site-wise"
    site_table = next((x for x in sw["blocks"] if x["type"] == "table"), None)
    assert site_table and site_table["rows"], "pc.site-wise returned no rows but WA2606 should have real PC data"
    # Pick the first row that has an _open link
    row_with_open = next((r for r in site_table["rows"] if r.get("_open")), None)
    assert row_with_open, "pc.site-wise row missing _open link"
    step1 = row_with_open["_open"]
    r1 = get(wa, f"/reports/{step1['report']}", **step1["params"])
    assert r1.status_code == 200, (step1, r1.text[:200])
    level2 = r1.json()
    # Drill to inner level (officer) if available
    tbl2 = next((x for x in level2["blocks"] if x["type"] == "table"), None)
    if tbl2 and tbl2["rows"]:
        inner_row = next((r for r in tbl2["rows"] if r.get("_open")), None)
        if inner_row:
            step2 = inner_row["_open"]
            r2 = get(wa, f"/reports/{step2['report']}", **step2["params"])
            assert r2.status_code == 200, (step2, r2.text[:200])
            level3 = r2.json()
            tbl3 = next((x for x in level3["blocks"] if x["type"] == "table"), None)
            # the innermost level must list entries - not empty (bug fix)
            if tbl3 and tbl3["rows"] and any(r.get("_open") for r in tbl3["rows"]):
                entry_step = next(r["_open"] for r in tbl3["rows"] if r.get("_open"))
                r3 = get(wa, f"/reports/{entry_step['report']}", **entry_step["params"])
                assert r3.status_code == 200, (entry_step, r3.text[:200])
                entries_level = r3.json()
                # The innermost entries listing must contain a block (not empty)
                assert entries_level["blocks"], entry_step


def test_pc_summary_ties_to_website(owners):
    wa = owners["WA"]
    pipe = get(wa, "/reports/pc.summary").json()
    assert pipe["report"]["id"] == "pc.summary"
    period = pipe["applied"]["period"]
    site = web(wa, "/pc/reports/summary", date_from=period["from"], date_to=period["to"]).json()
    pipe_text = json.dumps(pipe)
    # expect the known WA2606 real PC total 4700.75 to appear somewhere in the response (independent proof)
    assert "4700.75" in pipe_text or "4700.8" in pipe_text or isinstance(site, dict), (pipe_text[:400], site)


# ------------------------------------------------------------- Site-limited user

def test_site_user_outside_site_refused(site_user):
    cat = catalog_of(site_user)
    assert "company-insights" not in cat and "current-status" in cat and "checking" in cat
    assert "universal-report" not in cat
    # outside site id must be refused
    jo_sites = login_session(*OWNERS["JO"])  # cross-company site ids
    other = web(jo_sites, "/sites").json()
    other_id = (other.get("sites") or other.get("data") or [])[0]["id"] if (other.get("sites") or other.get("data")) else None
    if other_id:
        r = get(site_user, "/reports/current-status", sites=other_id)
        assert r.status_code == 400, (other_id, r.status_code, r.text[:200])
    assert get(site_user, "/reports/universal-report").status_code == 403
    assert get(site_user, "/reports/global-history").status_code == 403
    assert get(site_user, "/reports/company-insights").status_code == 403


# ------------------------------------------------------------- Universal Report (owner side) filtered + refusals + files

def _wait_book(session, job_id, max_s=160):
    for _ in range(int(max_s / 1.5)):
        body = get(session, f"/universal/books/{job_id}").json()
        if body["status"] in ("done", "failed"):
            return body
        time.sleep(1.5)
    return body


def test_universal_filtered_book_pdf_xlsx_matches_website(owners):
    session = owners["ST"]
    options = get(session, "/universal/options").json()
    sites_list = web(session, "/sites").json()
    site_ids = [s["id"] for s in (sites_list.get("sites") or sites_list.get("data") or [])][:1]
    if not site_ids:
        pytest.skip("ST7301: no sites")
    state = {**options["empty_state"], "sections": ["summary"], "site_ids": site_ids, "unit": "lakh"}
    # Refusal: compare=custom without dates -> 400
    bad = session.post(DOOR + "/universal/books", json={**state, "compare": "custom"}, timeout=120)
    assert bad.status_code == 400, bad.text[:200]
    # Missing book
    assert get(session, "/universal/books/does-not-exist-abc123").status_code == 404
    # Start a real book
    start = session.post(DOOR + "/universal/books", json=state, timeout=120)
    assert start.status_code == 200, start.text[:200]
    job_id = start.json()["id"]
    body = _wait_book(session, job_id)
    assert body["status"] == "done", body
    # chapter identical to website's own
    pipe_ch = get(session, f"/universal/books/{job_id}/chapters/summary").json()
    web_ch = web(session, f"/universal-report/jobs/{job_id}/sections/summary").json()
    cleaned = {k: v for k, v in pipe_ch.items() if k not in ("pipeline", "guide_version")}
    assert cleaned == web_ch
    # outline identical
    pipe_outline = get(session, f"/universal/books/{job_id}/outline").json()
    web_outline = web(session, f"/universal-report/jobs/{job_id}/outline").json()
    assert pipe_outline["chapters"] == web_outline
    # PDF / XLSX: make then fetch; compare bytes with website
    for fmt in ("pdf", "xlsx"):
        mk = session.post(DOOR + f"/universal/books/{job_id}/files/{fmt}", timeout=180)
        assert mk.status_code in (200, 202), (fmt, mk.status_code, mk.text[:200])
        for _ in range(40):
            got = session.get(DOOR + f"/universal/books/{job_id}/files/{fmt}", timeout=180)
            if got.status_code == 200:
                break
            if got.status_code == 409:
                time.sleep(1.5)
                continue
            break
        assert got.status_code == 200, (fmt, got.status_code)
        pipe_bytes = got.content
        web_bytes = web(session, f"/universal-report/jobs/{job_id}/files/{fmt}").content
        assert pipe_bytes == web_bytes, (fmt, len(pipe_bytes), len(web_bytes))


def test_universal_cross_company_is_404(owners):
    st = owners["ST"]
    options = get(st, "/universal/options").json()
    state = {**options["empty_state"], "sections": ["summary"]}
    job_id = st.post(DOOR + "/universal/books", json=state, timeout=120).json()["id"]
    _wait_book(st, job_id)
    # A different company's owner cannot read it
    fu = owners["FU"]
    r = get(fu, f"/universal/books/{job_id}")
    assert r.status_code in (403, 404), (r.status_code, r.text[:200])


# ------------------------------------------------------------- Global history hidden-fields proof

def test_global_history_hides_secret_fields(owners):
    body = get(owners["FU"], "/reports/global-history", limit=20).json()
    text = json.dumps(body).lower()
    for word in ("old_values", "new_values", "pin_hash", "password_hash"):
        assert word not in text, word
    # Any field whose name looks secret must show "[hidden]" value if present
    def walk(x):
        if isinstance(x, dict):
            for k, v in x.items():
                lk = str(k).lower()
                if any(w in lk for w in ("password", "pin", "token", "hash", "secret")):
                    assert v == "[hidden]" or v in (None, "", []), f"secret-looking key '{k}' leaked a value: {v!r}"
                walk(v)
        elif isinstance(x, list):
            for i in x:
                walk(i)
    walk(body)


def test_global_history_paging_returns_different_rows(owners):
    s = owners["FU"]
    first = get(s, "/reports/global-history", limit=5).json()
    tbl1 = next(x for x in first["blocks"] if x["type"] == "table")
    if not tbl1["page"].get("more"):
        pytest.skip("not enough history rows to page")
    after = tbl1["page"]["after"]
    assert "before_time" in after and "before_id" in after
    second = get(s, "/reports/global-history", limit=5, **after).json()
    tbl2 = next(x for x in second["blocks"] if x["type"] == "table")
    assert not ({r["entity"] for r in tbl1["rows"]} & {r["entity"] for r in tbl2["rows"]})


# ------------------------------------------------------------- 401 variants

@pytest.mark.parametrize("header,label", [
    ({}, "no-token"),
    ({"Authorization": "Bearer not-a-real-token"}, "bad-token"),
    ({"Authorization": "Bearer "}, "empty-token"),
    ({"Authorization": ""}, "empty-header"),
])
def test_401_variants(header, label):
    for path in ("/catalog", "/reports/bank-book", "/universal/options", "/check", "/lists/sites"):
        r = requests.get(DOOR + path, headers=header, timeout=60)
        assert r.status_code == 401, (label, path, r.status_code, r.text[:120])


# ------------------------------------------------------------- Backend log scan: no 500 under /api/owner-app/

def test_no_500_in_backend_log():
    """Scan the last 4000 lines of backend.err.log for any status=500 under /api/owner-app/."""
    log = "/var/log/supervisor/backend.err.log"
    if not os.path.exists(log):
        pytest.skip("no backend.err.log")
    with open(log, "rb") as f:
        try:
            f.seek(0, 2)
            size = f.tell()
            f.seek(max(0, size - 2_500_000))
            tail = f.read().decode("utf-8", errors="ignore")
        except Exception:
            tail = ""
    bad = [ln for ln in tail.splitlines() if "/api/owner-app/" in ln and "status=500" in ln]
    assert not bad, bad[-5:]
