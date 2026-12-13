"""CA Master Book: the ten reports tie to the Audit page, GST is split correctly, the Tally file balances,
and a CA (secret link or own sign-in) reads only the shared period and nothing else.

Rules respected: FU1750 is read-only. Shares are made in WA2606 only; the test link is reused (renewed) on every run."""
from __future__ import annotations

import io
import xml.dom.minidom
import zipfile
from datetime import date, timedelta

import pytest
import requests

from auth_session_helper import BASE_URL, login_session

API = f"{BASE_URL}/api"
OWNER = ("WA2606", "9111102606")
CHECKER = ("WA2606", "9111102607")
CA = ("WA2606", "9111102677")   # CA-only sign-in "CA Verma" (test_credentials.md)
FU = ("FU1750", "9017532522")
SHARED = {"date_from": "2026-10-01", "date_to": "2026-11-30"}
OUTSIDE = {"date_from": "2026-04-01", "date_to": "2026-11-30"}
REPORTS = ["summary", "gst_register", "gst_balance", "tds_balance", "tax_credit", "gst_return", "party_payments", "expenses", "salary", "govt", "bank", "loans"]   # + Tax Credit, GST return (1E)
LINK = "TEST_ca_book link"


@pytest.fixture(scope="module")
def owner():
    return login_session(*OWNER)


@pytest.fixture(scope="module")
def checker():
    return login_session(*CHECKER)


@pytest.fixture(scope="module")
def fu_owner():
    return login_session(*FU)


@pytest.fixture(scope="module")
def year():
    return {"date_from": "2026-04-01", "date_to": date.today().isoformat()}


@pytest.fixture(scope="module")
def ca(owner):
    """The CA's own sign-in, put back to the shared period first."""
    logins = owner.get(f"{API}/ca-book/shares").json()["logins"]
    row = next(x for x in logins if x["phone"] == CA[1])
    r = owner.put(f"{API}/ca-book/logins/{row['id']}", json={**SHARED, "site_ids": [], "download": True, "active": True})
    assert r.status_code == 200, r.text
    return login_session(*CA)


@pytest.fixture(scope="module")
def link(owner):
    """A fresh link + code for the one test share (renewed, so the list does not grow)."""
    links = owner.get(f"{API}/ca-book/shares").json()["links"]
    row = next((x for x in links if x["label"] == LINK), None)
    if row:
        r = owner.post(f"{API}/ca-book/shares/{row['id']}/renew")
    else:
        r = owner.post(f"{API}/ca-book/shares", json={"label": LINK, **SHARED, "site_ids": [], "download": True,
                                                       "expires_on": (date.today() + timedelta(days=30)).isoformat()})
    assert r.status_code == 200, r.text
    return r.json()


def tile(section, label):
    return next(i["value"] for b in section["blocks"] if b["type"] == "tiles" for i in b["items"] if i["label"] == label)


def table(section, title):
    return next(b for b in section["blocks"] if b["type"] == "table" and b["title"] == title)


class TestReports:
    @pytest.mark.parametrize("who", ["owner", "fu_owner"])
    def test_ten_reports_tie_to_the_audit_page(self, who, year, request):
        s = request.getfixturevalue(who)
        book = s.get(f"{API}/ca-book/reports", params=year)
        assert book.status_code == 200, book.text
        book = book.json()
        assert [x["key"] for x in book["sections"]] == REPORTS
        assert {x["segment"] for x in book["sections"]} == {"Overview", "Purchases", "Balance with Govt authority", "Payments", "Receipts", "Bank and finance"}
        sec = {x["key"]: x for x in book["sections"]}
        audit = s.get(f"{API}/audit-book", params=year).json()
        total = {x["key"]: x["in"] for x in audit["sections"]}
        near = lambda a, b: abs(a - b) < 0.011  # noqa: E731
        assert near(tile(sec["summary"], "Money paid (in Audit)"), audit["summary"]["paid"])
        assert near(tile(sec["gst_register"], "Invoice value"), total["bills"]["total"])
        assert near(tile(sec["gst_register"], "Total GST"), total["bills"]["gst"])
        assert near(tile(sec["govt"], "Gross"), total["govt"]["gross"])
        assert near(tile(sec["govt"], "Net received"), total["govt"]["total"])
        assert near(tile(sec["tds_balance"], "Govt TDS cut"), total["govt"]["tds"])
        assert near(tile(sec["gst_balance"], "GST cut by Govt"), total["govt"]["gst"])
        assert near(tile(sec["expenses"], "Expenses in Audit"), total["expenses"]["total"])
        assert near(tile(sec["salary"], "Paid to staff"), total["salary"]["total"])
        assert near(tile(sec["loans"], "Interest paid"), total["loan"]["interest"])
        parties = sum(total[k]["total"] for k in ("supplier", "subcontractor", "labour", "p2"))
        assert near(tile(sec["party_payments"], "All party payments"), parties)

    def test_gst_is_split_into_cgst_sgst_or_igst(self, owner, year):
        sec = {x["key"]: x for x in owner.get(f"{API}/ca-book/reports", params=year).json()["sections"]}
        rows = table(sec["gst_register"], "Invoice-wise register")["rows"]
        assert rows
        for r in rows:
            assert abs(r["cgst"] + r["sgst"] + r["igst"] + r["unsplit"] - r["gst"]) < 0.011, r
            assert not (r["igst"] and (r["cgst"] or r["sgst"])), r
            assert abs(r["cgst"] - r["sgst"]) < 0.011, r
        summary = table(sec["gst_register"], "GSTIN-wise summary")
        assert abs(sum(x["amount"] for x in summary["rows"]) - summary["total"]["amount"]) < 0.011

    def test_left_out_never_reaches_the_book(self, fu_owner, year):
        """P2 commission, P2 money received and PC are left out of Audit, so no report or entry sheet may carry them.
        Only the Overview's Bank Book note may name P2 money in bank, to say it is not in this book (Lean Audit Phase 2, 2026-12-06)."""
        import json
        for sec in fu_owner.get(f"{API}/ca-book/reports", params=year).json()["sections"]:
            blocks = sec["blocks"]
            if any(b.get("type") == "facts" for b in blocks):
                note = [f for b in blocks if b.get("type") == "facts" for f in b["items"] if f[0] == "P2 money received in bank"]
                assert all("not in Audit" in f[1] for f in note), note
                blocks = [{**b, "items": [f for f in b["items"] if f[0] not in ("P2 money received in bank", "Bank Book check")]} if b.get("type") == "facts" else b for b in blocks]
            text = json.dumps(blocks)
            assert "P2 commission" not in text and "P2 money received" not in text and "PC is never" not in text, sec["key"]

    def test_validation(self, owner):
        assert owner.get(f"{API}/ca-book/reports", params={"date_from": "2026-11-30", "date_to": "2026-04-01"}).status_code == 400
        assert owner.get(f"{API}/ca-book/reports").status_code == 422
        assert owner.get(f"{API}/ca-book/files/word", params=SHARED).status_code == 404
        assert owner.put(f"{API}/ca-book/settings", json={"gstin": "09ABC", "pan": "", "legal_name": ""}).status_code == 400
        assert owner.put(f"{API}/ca-book/settings", json={"gstin": "09ABCDE1234F1Z5", "pan": "ZZZZZ9999Z", "legal_name": ""}).status_code == 400

    def test_files(self, owner, year):
        pdf = owner.get(f"{API}/ca-book/files/pdf", params=year)
        assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF" and ".pdf" in pdf.headers["content-disposition"]
        xlsx = owner.get(f"{API}/ca-book/files/excel", params=year)
        assert xlsx.status_code == 200 and xlsx.content[:2] == b"PK" and ".xlsx" in xlsx.headers["content-disposition"]

    def test_people_without_the_audit_right_are_refused(self, checker, year):
        for path in ("ca-book/reports", "ca-book/files/pdf", "ca-book/tally", "ca-book/tally/file", "ca-book/settings", "ca-book/shares"):
            assert checker.get(f"{API}/{path}", params=year).status_code == 403, path
        body = {"label": "x", **SHARED, "expires_on": (date.today() + timedelta(days=5)).isoformat()}
        assert checker.post(f"{API}/ca-book/shares", json=body).status_code == 403
        assert checker.post(f"{API}/ca-book/logins", json={"name": "x", "phone": "9000000000", **SHARED}).status_code == 403


class TestTally:
    def test_preview_balances(self, owner, year):
        view = owner.get(f"{API}/ca-book/tally", params=year).json()
        assert view["balanced"] and view["debit"] == view["credit"] and not view["problems"]
        assert view["counts"]["vouchers"] == sum(x["count"] for x in view["by_type"])
        assert view["counts"]["skipped"] == sum(x["count"] for x in view["skipped_by_reason"])
        assert all(row["uses"] > 0 and row["group"] in view["groups"] for row in view["ledgers"])

    def test_file_is_valid_tally_xml_and_every_voucher_balances(self, owner, year):
        """Since 2026-12-10 the Tally file comes only as a numbered batch: the old one-click file says so, and a kept ST7301 batch is checked."""
        old = owner.get(f"{API}/ca-book/tally/file", params=year)
        assert old.status_code == 409 and "numbered batch" in old.text, old.text
        st = login_session("ST7301", "9111107301")
        kept = [b for b in st.get(f"{API}/ca-book/tally/batches").json()["rows"] if b["state"] in ("open", "imported") and b["vouchers"]]
        assert kept
        r = st.get(f"{API}/ca-book/tally/batches/{kept[0]['id']}/file", params={"backup_ok": True})
        assert r.status_code == 200, r.text
        box = zipfile.ZipFile(io.BytesIO(r.content))
        assert box.namelist() == ["0_Read_me_first.txt", "1_Tally_Masters.xml", "2_Tally_Vouchers.xml"]
        masters = xml.dom.minidom.parseString(box.read("1_Tally_Masters.xml"))
        names = {x.getAttribute("NAME") for x in masters.getElementsByTagName("LEDGER")}   # a batch carries only masters not sent before
        names |= {x["name"] for x in st.get(f"{API}/ca-book/tally", params={"date_from": kept[0]["date_from"], "date_to": kept[0]["date_to"]}).json()["ledgers"]}
        vouchers = xml.dom.minidom.parseString(box.read("2_Tally_Vouchers.xml")).getElementsByTagName("VOUCHER")
        assert vouchers
        ids = set()
        for v in vouchers:
            assert v.getAttribute("ACTION") == "Create"
            ids.add(v.getAttribute("REMOTEID"))
            total = 0
            for e in v.getElementsByTagName("ALLLEDGERENTRIES.LIST"):
                amount = float(e.getElementsByTagName("AMOUNT")[0].firstChild.data)
                positive = e.getElementsByTagName("ISDEEMEDPOSITIVE")[0].firstChild.data
                assert (amount < 0) == (positive == "Yes")
                assert e.getElementsByTagName("LEDGERNAME")[0].firstChild.data in names | {"Cash"}
                total += round(amount * 100)
            assert total == 0
        assert len(ids) == len(vouchers), "every voucher has its own fixed id"


class TestSecretLink:
    def test_wrong_code_and_wrong_link(self, link):
        wrong = "000000" if link["code"] != "000000" else "111111"
        assert requests.post(f"{API}/ca-portal/open", json={"token": link["token"], "code": wrong}).status_code == 401
        assert requests.post(f"{API}/ca-portal/open", json={"token": "x" * 43, "code": link["code"]}).status_code == 403

    def test_link_reads_only_the_shared_period(self, owner, link):
        opened = requests.post(f"{API}/ca-portal/open", json={"token": link["token"], "code": link["code"]})
        assert opened.status_code == 200, opened.text
        desk = opened.json()
        assert desk["lens"]["date_from"] == SHARED["date_from"] and desk["lens"]["date_to"] == SHARED["date_to"]
        head = {"X-CA-Session": desk["session"]}
        book = requests.get(f"{API}/ca-portal/reports", params=SHARED, headers=head)
        assert book.status_code == 200 and [x["key"] for x in book.json()["sections"]] == REPORTS
        assert requests.get(f"{API}/ca-portal/reports", params=OUTSIDE, headers=head).status_code == 403
        overview = requests.get(f"{API}/ca-portal/overview", params=SHARED, headers=head).json()
        assert overview["rights"]["left_out"] is False and all("out" not in s for s in overview["sections"])
        assert set(overview["bank_check"]) == {"matches"}
        assert requests.get(f"{API}/ca-portal/sections/pc", params=SHARED, headers=head).status_code == 404
        assert requests.get(f"{API}/ca-portal/files/pdf", params=SHARED, headers=head).content[:4] == b"%PDF"
        # the session is not a sign-in, and a sign-in is not a session
        assert requests.get(f"{API}/ca-book/lens", headers={"Authorization": f"Bearer {desk['session']}"}).status_code == 401
        assert requests.get(f"{API}/ca-portal/desk", headers={"X-CA-Session": owner.headers["Authorization"][7:]}).status_code == 401
        assert requests.get(f"{API}/ca-portal/desk").status_code == 401
        # switched off: the open session stops at once; switched on again: the old session stays dead
        share_id = link["share"]["id"]
        assert owner.post(f"{API}/ca-book/shares/{share_id}/switch", json={"active": False}).status_code == 200
        assert requests.get(f"{API}/ca-portal/desk", headers=head).status_code == 403
        assert requests.post(f"{API}/ca-portal/open", json={"token": link["token"], "code": link["code"]}).status_code == 403
        assert owner.post(f"{API}/ca-book/shares/{share_id}/switch", json={"active": True}).status_code == 200
        assert requests.get(f"{API}/ca-portal/desk", headers=head).status_code == 401


class TestCaSignIn:
    def test_ca_opens_only_the_audit_book(self, ca):
        lens = ca.get(f"{API}/ca-book/lens").json()
        assert lens["lens"]["date_from"] == SHARED["date_from"] and lens["rights"] == {"view": True, "export": True, "left_out": False}
        assert ca.get(f"{API}/auth/me").json()["user"]["ca_only"] is True
        for path in ("ca-book/reports", "audit-book", "audit-book/sections/bills", "ca-book/tally"):
            assert ca.get(f"{API}/{path}", params=SHARED).status_code == 200, path
        for path in ("sites", "bills", "payments", "parties", "users", "dashboard/stats", "reports/bank-book", "universal-report/options"):
            r = ca.get(f"{API}/{path}")
            assert r.status_code == 403 and "Audit (CA)" in r.text, path
        assert ca.post(f"{API}/bills", json={}).status_code == 403

    def test_ca_stays_inside_the_period_and_never_sees_left_out(self, ca):
        assert ca.get(f"{API}/ca-book/reports", params=OUTSIDE).status_code == 403
        assert ca.get(f"{API}/audit-book", params=OUTSIDE).status_code == 403
        assert ca.get(f"{API}/audit-book/export", params=OUTSIDE).status_code == 403
        assert ca.get(f"{API}/audit-book/sections/bills", params={**SHARED, "part": "out"}).status_code == 403
        assert all("out" not in s for s in ca.get(f"{API}/audit-book", params=SHARED).json()["sections"])

    def test_ca_cannot_change_anything(self, ca):
        assert ca.get(f"{API}/ca-book/shares").status_code == 403
        assert ca.put(f"{API}/ca-book/settings", json={"gstin": "", "pan": "", "legal_name": "x"}).status_code == 403
        assert ca.put(f"{API}/ca-book/tally/ledgers", json={"ledgers": []}).status_code == 403
        body = {"label": "x", **SHARED, "expires_on": (date.today() + timedelta(days=5)).isoformat()}
        assert ca.post(f"{API}/ca-book/shares", json=body).status_code == 403

    def test_ca_is_not_listed_as_an_employee(self, owner):
        users = owner.get(f"{API}/users").json()
        users = users.get("users", users) if isinstance(users, dict) else users
        assert CA[1] not in {u.get("phone") for u in users}
        assert CA[1] not in owner.get(f"{API}/access-control/users", params={"limit": 100}).text
