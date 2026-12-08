# Phase 2.7 Reports pocket — HTTP (public URL) read-only checks on ST7301: supplier grouping, baaki-lines, dues book jama/lender split, files
import io
import time

import pytest
from openpyxl import load_workbook
from pypdf import PdfReader

from tests.auth_session_helper import BASE_URL, login_session

R = f"{BASE_URL}/api/simple-reports/company"
B = f"{BASE_URL}/api/dues-advance-book"


def m(x):
    return round(float(x or 0) + 1e-9, 2)


@pytest.fixture(scope="module")
def owner():
    return login_session("ST7301", "9111107301")


@pytest.fixture(scope="module")
def data(owner):
    tpd = owner.get(f"{R}/total-party-dues", timeout=200)
    bl = owner.get(f"{R}/baaki-lines", timeout=200)
    book = owner.get(B, timeout=200)
    assert tpd.status_code == bl.status_code == book.status_code == 200, (tpd.text[:200], bl.text[:200], book.text[:200])
    return {"tpd": tpd.json(), "bl": bl.json(), "book": book.json()}


# Supplier grouping in Insights
def test_supplier_vs_concurrent_party_grouping(owner):
    agg = owner.get(f"{R}/supplier-aggregate", timeout=200).json()
    conc = owner.get(f"{R}/concurrent-suppliers", timeout=200).json()
    rest = owner.get(f"{R}/party-individual-aggregate", timeout=200).json()
    sup = {r["supplier_id"] for r in agg["suppliers"]}
    assert sup
    assert {r.get("party_type") for r in conc["suppliers"]} == {"supplier"}
    types = {t["party_type"] for t in rest["party_types"]}
    assert "supplier" not in types
    assert {"labour_contractor", "subcontractor", "lender", "staff"} <= types, types
    others = {i["party_id"] for t in rest["party_types"] for i in t["individuals"]}
    assert not sup & others


# Baaki lines match Total Party Dues engine
def test_baaki_lines_shape_and_company_match(data):
    bl, by = data["bl"], {t["party_type"]: t["subtotal"] for t in data["tpd"]["party_types"]}
    assert {"as_of", "company", "sites", "unread", "note"} <= set(bl)
    c = bl["company"]
    assert (c["supplier"]["dues"], c["supplier"]["advance"]) == (by["supplier"]["dues"], by["supplier"]["advance"])
    assert c["salary"]["dues"] == by["staff"]["dues"]
    assert (c["lender"]["principal_due"], c["lender"]["interest_due"]) == (by["lender"]["principal_due"], by["lender"]["interest_due"])
    rest = [v for k, v in by.items() if k not in ("supplier", "staff", "lender")]
    assert c["others"]["dues"] == m(sum(v["dues"] for v in rest))
    assert c["others"]["advance"] == m(sum(v["advance"] for v in rest))


def test_baaki_lines_site_cards(data):
    sup = [t for t in data["tpd"]["party_types"] if t["party_type"] == "supplier"][0]
    assert data["bl"]["sites"]
    for sid, card in data["bl"]["sites"].items():
        rows = [r for i in sup["individuals"] for r in i["rows"] if r["site_id"] == sid]
        assert card["supplier"]["dues"] == m(sum(-r["status"] for r in rows if r["status"] < 0)), sid
        assert card["supplier"]["advance"] == m(sum(r["status"] for r in rows if r["status"] > 0)), sid


# Dues book summary new keys
def test_dues_book_summary(data):
    s, g = data["book"]["summary"], data["tpd"]["grand_total"]
    for k in ("jama", "principal_due", "interest_due", "other_due"):
        assert k in s, k
    assert (s["dues"], s["advance"]) == (g["dues"], g["advance"])
    assert (s["principal_due"], s["interest_due"]) == (g["principal_due"], g["interest_due"])
    assert s["jama"] > 0
    print("SUMMARY", s)
    basis = data["book"]["basis"]
    assert {"billed", "paid", "info"} <= set(basis), basis.keys()


def test_dues_book_party_jama_and_lender(data):
    for t in data["book"]["types"]:
        for p in t["parties"]:
            assert p["jama"] == m(sum(x["jama"] for x in p["sites"])), p["name"]
            if p["jama"]:
                assert t["type"] not in ("supplier", "staff", "lender"), (t["type"], p["name"])
            if t["type"] == "lender" and p["status"] == "DUES":
                assert m(p["principal_due"] + p["interest_due"] + p["other_due"]) == p["baaki"], p["name"]


def _file(owner, fmt):
    r = owner.post(f"{B}/files/{fmt}", timeout=60)
    assert r.status_code == 200, r.text
    jid = r.json().get("id") or r.json().get("job_id")
    for _ in range(90):
        st = owner.get(f"{B}/files/{jid}", timeout=30).json()
        if st.get("status") in ("ready", "done", "failed", "error"):
            break
        time.sleep(2)
    assert st.get("status") in ("ready", "done"), st
    d = owner.get(f"{B}/files/{jid}/download", timeout=120)
    assert d.status_code == 200
    return d.content


NEW = ["Jama (wapas lena hai)", "Lender mool baaki", "Lender byaaj baaki"]


def test_xlsx_new_columns(owner, data):
    wb = load_workbook(io.BytesIO(_file(owner, "xlsx")), read_only=True)
    s = data["book"]["summary"]
    for name in ("Saar", "Individual-wise", "Site-wise"):
        assert name in wb.sheetnames, wb.sheetnames
    for name in ("Individual-wise", "Site-wise"):
        rows = list(wb[name].iter_rows(values_only=True))
        hdr_i = next(i for i, r in enumerate(rows) if r and "Status" in r)
        hdr = list(rows[hdr_i])
        print(name, hdr)
        st_i = hdr.index("Status")
        assert hdr[st_i + 1:st_i + 4] == NEW, hdr
        body = [dict(zip(hdr, r)) for r in rows[hdr_i + 1:] if r and any(r)]
        body = [b for b in body if not str(b.get(hdr[0]) or "").lower().startswith(("total", "kul", "grand"))]
        num = lambda k: m(sum((b.get(k) or 0) for b in body if isinstance(b.get(k), (int, float))))
        assert num(NEW[0]) == s["jama"], name
        assert num(NEW[1]) == s["principal_due"], name
        assert num(NEW[2]) == s["interest_due"], name
    saar = [list(r) for r in wb["Saar"].iter_rows(values_only=True)]
    flat = [str(c) for r in saar for c in r if c is not None]
    for col in NEW:
        assert col in flat, ("Saar", col)


def test_pdf_columns(owner):
    text = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(_file(owner, "pdf"))).pages)
    assert "Jama (lena hai)" in text and "Mool baaki" in text and "Byaaj baaki" in text


# Site-limited user
def test_limited_user_baaki_lines(data):
    lim = login_session("ST7301", "9111107302")
    r = lim.get(f"{R}/baaki-lines", timeout=200)
    if r.status_code == 403:   # S1 has only challan rights today: the route refuses him (scope logic covered in test_p27_reports.py in-process)
        assert "reports.simple_reports.view" in r.text
        pytest.skip("S1 Site Supervisor has no reports.simple_reports.view right over HTTP")
    assert r.status_code == 200, r.text
    mine = r.json()
    assert mine["sites"]
    assert set(mine["sites"]) <= set(data["bl"]["sites"])
    assert len(mine["sites"]) < len(data["bl"]["sites"]) or len(data["bl"]["sites"]) == 1
    for sid, c in mine["sites"].items():
        assert c["supplier"] == data["bl"]["sites"][sid]["supplier"]
    print("LIMITED sites", list(mine["sites"]), "others", mine["company"]["others"]["dues"], "salary", mine["company"]["salary"]["dues"])


# No-rights user cannot read baaki lines
def test_no_access_user_denied():
    s = login_session("JO2026", "9000000209")
    r = s.get(f"{R}/baaki-lines", timeout=60)
    print("NOACCESS", r.status_code, r.text[:200])
    assert r.status_code == 403
