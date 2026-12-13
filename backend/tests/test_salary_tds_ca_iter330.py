"""Salary TDS pocket T5 (2026-11-29): the CA's books. Audit (CA), CA Master Book "TDS with Govt", CA Excel and the Tally file carry the
Salary TDS deposit and its cancel with one and the same amount; the Bank Book check stays true.
Real HTTP, ST7301 only. The TEST deposit ends cancelled (bank back where it was) and the TEST staff is made inactive."""
import datetime
import io
import re
import time
import zipfile

import openpyxl
import pytest

from auth_session_helper import BASE_URL, login_session

TAG = datetime.datetime.now().strftime("%d%H%M%S")
SITE = "19d839b6-160b-4059-a39b-fbf5d0488528"   # S1 Site
REF = f"T5-CHALLAN-{TAG}"
NAME = f"TEST T5 J {TAG}"
Q3 = {"date_from": "2026-10-01", "date_to": "2026-12-31"}
DAYS = {"date_from": "2026-11-07", "date_to": "2026-11-08"}
S = {"staff": []}


def api(session, method, path, **kw):
    return session.request(method, f"{BASE_URL}/api{path}", timeout=180, **kw)


def get(session, path, params=Q3):
    r = api(session, "GET", path, params=params)
    assert r.status_code == 200, (path, r.status_code, r.text[:300])
    return r


def ca_section(session, key, params=Q3):
    return next(s for s in get(session, "/ca-book/reports", params).json()["sections"] if s["key"] == key)


def seal(session):
    """The CA Master Book's "Bank Book check" line for the two days of this run (ST7301's whole quarter has older P2 bank receipts that are not Audit entries)."""
    facts = [f for b in ca_section(session, "summary", DAYS)["blocks"] if b.get("type") == "facts" for f in b["items"]]
    return any(f[0] == "Bank Book check" for f in facts)


def snap(session):
    audit = get(session, "/audit-book").json()
    other = get(session, "/audit-book/sections/other_out").json()
    blocks = ca_section(session, "tds_balance")["blocks"]
    tiles = {t["label"]: t["value"] for b in blocks if b.get("type") == "tiles" for t in b["items"]}
    tally = get(session, "/ca-book/tally").json()
    register = get(session, "/reports/tds-register", {"fy": "2026-27", "quarter": "Q3"}).json()["tiles"]
    kind = lambda name: next((k["total"] for k in other["totals"]["by_kind"] if k["kind"] == name), 0)  # noqa: E731
    return {"paid_bank": audit["summary"]["paid_bank"], "audit_net": audit["bank_check"]["audit_net"], "book_net": audit["bank_check"]["book_net"],
            "matches": audit["bank_check"]["matches"], "audit_deposited": kind("Salary TDS deposited"), "audit_cancelled": kind("Salary TDS deposit cancelled"),
            "audit_individual": kind("Individual TDS deposited"), "ca_cut": tiles.get("Salary TDS we cut", 0), "ca_deposited": tiles.get("Salary TDS deposited", 0),
            "ca_due": tiles.get("Salary TDS still to deposit", 0), "ca_individual_cut": tiles["Individual TDS we cut"],
            "ca_individual_deposited": tiles["Individual TDS deposited"], "ca_individual_due": tiles["Individual TDS still to deposit"],
            "reg_cut": register["salary_tds"], "reg_deposited": register["salary_deposited"], "reg_due": register["salary_to_deposit"],
            "tally_vouchers": tally["counts"]["vouchers"], "tally_debit": tally["debit"], "tally_credit": tally["credit"], "tally_skipped": tally["counts"]["skipped"],
            "balanced": tally["balanced"], "tally_ledgers": {x["name"] for x in tally["ledgers"]},
            "tally_off": [x for x in tally["skipped"] if x["ref"] == REF and "band hai" in x["reason"]]}   # Tally section switches (2026-12-10): an off section is skipped with the reason


def moved(before, after, keys):
    return tuple(round(after[k] - before[k], 2) for k in keys)


def voucher(session, deposit_id):
    xml = zipfile.ZipFile(io.BytesIO(get(session, "/ca-book/tally/file").content)).read("2_Tally_Vouchers.xml").decode()
    m = re.search(r'<VOUCHER REMOTEID="sitepe-[^"]*-other_out-' + re.escape(deposit_id) + r'".*?</VOUCHER>', xml, re.S)
    assert m, deposit_id
    legs = sorted((n, float(a)) for n, a in re.findall(r"<LEDGERNAME>(.*?)</LEDGERNAME>.*?<AMOUNT>(-?[\d.]+)</AMOUNT>", m.group(0), re.S))
    return m.group(0), legs


@pytest.fixture(scope="module")
def st():
    owner = login_session("ST7301", "9111107301")
    S["bank"] = api(owner, "GET", "/bank-accounts", params={"limit": 200}).json()["accounts"][0]["id"]
    S["before"] = snap(owner)
    body = {"name": NAME, "designation": "Supervisor", "salary_type": "monthly", "base_salary": 15000, "joining_date": "2026-01-01",
            "site_allocations": [{"site_id": SITE, "allocation_pct": 100, "effective_from": "2026-01-01"}],
            "salary_tds_enabled": True, "salary_tds_type": "fixed", "salary_tds_value": 900}
    staff = api(owner, "POST", "/salary-v2/staff", json=body).json()["staff"]
    S["staff"].append(staff["id"])
    run = api(owner, "POST", "/salary-v2/payroll/run", json={"month": "2026-10", "staff_ids": [staff["id"]]})
    assert run.status_code == 200, run.text
    S["slip"] = run.json()["slips"][0]["id"]
    S["cut"] = snap(owner)
    checker = login_session("ST7301", "9111107303")
    assert api(checker, "POST", f"/checking/salary_slips/{S['slip']}/open", json={"page_session_id": f"t330 {TAG}"}).status_code == 200
    time.sleep(31)
    r = api(checker, "POST", f"/checking/salary_slips/{S['slip']}/verify", json={"checked_status": "checked", "checkbox_confirmed": True})
    assert r.status_code == 200, r.text
    r = api(owner, "POST", "/salary-tds/deposits", json={"slip_ids": [S["slip"]], "deposit_date": "2026-11-07", "bank_account_id": S["bank"], "reference": REF,
                                                         "remarks": f"TEST T5 {TAG}"})
    assert r.status_code == 200, r.text
    S["dep"] = r.json()["deposit"]
    S["deposited"] = snap(owner)
    yield owner
    for dep in get(owner, "/reports/tds-register", {"fy": "2026-27", "quarter": "Q3"}).json()["salary_deposits"]:
        if dep["ref"] == REF and dep["kind"] == "Deposit" and not dep["cancelled"]:
            api(owner, "POST", f"/salary-tds/deposits/{dep['id']}/cancel", json={"cancel_date": "2026-11-08", "reason": f"TEST T5 cleanup {TAG}"})
    for staff_id in S["staff"]:
        api(owner, "PUT", f"/salary-v2/staff/{staff_id}", json={"status": "inactive"})


def test_cut_shows_in_ca_book_and_register_alike_and_moves_no_money(st):
    b, c = S["before"], S["cut"]
    assert moved(b, c, ("ca_cut", "ca_deposited", "ca_due", "reg_cut", "reg_deposited", "reg_due")) == (900, 0, 900, 900, 0, 900)
    assert (c["ca_cut"], c["ca_deposited"], c["ca_due"]) == (c["reg_cut"], c["reg_deposited"], c["reg_due"])            # CA Master Book = TDS Register
    assert moved(b, c, ("paid_bank", "audit_net", "book_net", "tally_vouchers", "tally_debit", "ca_individual_cut", "ca_individual_deposited", "ca_individual_due")) == (0,) * 8


def test_deposit_is_one_amount_in_audit_ca_book_register_and_tally(st):
    c, d = S["cut"], S["deposited"]
    tally = (0, 0, 0, 1) if d["tally_off"] else (1, 900, 900, 0)
    assert moved(c, d, ("paid_bank", "audit_net", "book_net", "audit_deposited", "ca_deposited", "ca_due", "reg_deposited", "reg_due", "tally_vouchers", "tally_debit",
                        "tally_credit", "tally_skipped")) == (900, -900, -900, 900, 900, -900, 900, -900) + tally
    assert [x["amount"] for x in d["tally_off"]] in ([], [900])
    assert d["matches"] and d["balanced"] and (bool(d["tally_off"]) or "Salary" in d["tally_ledgers"])
    assert moved(c, d, ("audit_individual", "ca_individual_cut", "ca_individual_deposited", "ca_individual_due", "ca_cut")) == (0,) * 5
    assert (d["ca_cut"], d["ca_deposited"], d["ca_due"]) == (d["reg_cut"], d["reg_deposited"], d["reg_due"])


def test_audit_line_carries_challan_bank_and_staff(st):
    dep = S["dep"]
    row = next(r for r in get(st, "/audit-book/sections/other_out").json()["rows"] if r["id"] == dep["id"])
    assert (row["kind"], row["ref"], row["amount"], row["mode"], row["date"], row["link"]) == ("Salary TDS deposited", REF, 900, "Bank", "2026-11-07", "/reports/tds-register")
    assert row["bank"] and NAME in row["party"] and dep["deposit_no"] in row["detail"] and "Oct 2026" in row["detail"]


def test_ca_master_book_lists_staff_and_the_deposit(st):
    blocks = ca_section(st, "tds_balance")["blocks"]
    tables = {b["title"]: b for b in blocks if b.get("type") == "table"}
    mine = next(r for r in tables["Staff-wise"]["rows"] if r["party"] == NAME)
    assert (mine["opening"], mine["entries"], mine["gross"], mine["tds"], mine["paid"], mine["due"], mine["pan"]) == (0, 1, 15000, 900, 900, 0, "Not given")
    paid = [r for r in tables["Salary TDS deposited in this period"]["rows"] if r["ref"] == REF]
    assert [(r["amount"], r["kind"], r["no"], r["date"]) for r in paid] == [(900, "Deposit", S["dep"]["deposit_no"], "2026-11-07")]
    assert NAME in paid[0]["party"] and "Oct 2026" in paid[0]["party"] and paid[0]["bank"]
    assert any(b.get("type") == "heading" and b["text"].startswith("Salary TDS") for b in blocks)
    summary = ca_section(st, "summary")["blocks"]
    assert any(t["label"] == "Salary TDS still to deposit" for b in summary if b.get("type") == "tiles" for t in b["items"])
    assert seal(st)                                                                                  # the bank entries still match the Bank Book
    fix = [x for b in summary if b.get("type") == "bullets" for x in b["items"]]
    assert any("with Salary TDS" in x and "no PAN" in x for x in fix), fix                           # "To put right": staff PAN (first 8 names are listed)


def test_tally_voucher_debits_salary_and_credits_the_bank(st):
    if S["deposited"]["tally_off"]:
        assert [x["amount"] for x in S["deposited"]["tally_off"]] == [900]   # off section: not in any Tally batch (file = numbered batches since 2026-12-10)
        return
    text, legs = voucher(st, S["dep"]["id"])
    assert 'VCHTYPE="Payment"' in text and REF in text and "Oct 2026" in text and "<DATE>20261107</DATE>" in text
    assert sum(a for _, a in legs) == 0 and len(legs) == 2
    assert dict(legs)["Salary"] == -900 and next(a for n, a in legs if n != "Salary") == 900         # Tally: debit is negative, credit positive
    assert "TDS Payable" not in dict(legs)


def test_ca_excel_has_the_challan_and_the_amount(st):
    r = get(st, "/ca-book/files/excel")
    hits = []
    for sheet in openpyxl.load_workbook(io.BytesIO(r.content), data_only=True).worksheets:
        for row in sheet.iter_rows(values_only=True):
            cells = [c for c in row if c is not None]
            if REF in cells:
                hits.append((sheet.title, 900 in cells))
    assert hits and all(ok for _, ok in hits), hits


def test_cancel_is_its_own_minus_line_everywhere(st):
    dep, d = S["dep"], S["deposited"]
    r = api(st, "POST", f"/salary-tds/deposits/{dep['id']}/cancel", json={"cancel_date": "2026-11-08", "reason": f"TEST T5 wrong challan {TAG}"})
    assert r.status_code == 200, r.text
    undo, now = r.json()["cancel"], snap(st)
    assert moved(d, now, ("paid_bank", "audit_net", "book_net", "audit_deposited", "audit_cancelled", "ca_deposited", "ca_due", "reg_deposited", "reg_due",
                          "tally_vouchers", "tally_skipped")) == (-900, 900, 900, 0, -900, -900, 900, -900, 900) + ((0, 1) if d["tally_off"] else (1, 0))
    assert now["matches"] and now["balanced"] and seal(st)
    assert moved(S["cut"], now, ("paid_bank", "audit_net", "book_net", "ca_cut", "ca_deposited", "ca_due")) == (0,) * 6   # back to where it was before the deposit
    rows = {x["id"]: x for x in get(st, "/audit-book/sections/other_out").json()["rows"]}
    assert (rows[undo["id"]]["kind"], rows[undo["id"]]["amount"], rows[undo["id"]]["ref"], rows[dep["id"]]["amount"]) == ("Salary TDS deposit cancelled", -900, REF, 900)
    tables = {b["title"]: b for b in ca_section(st, "tds_balance")["blocks"] if b.get("type") == "table"}
    mine = next(x for x in tables["Staff-wise"]["rows"] if x["party"] == NAME)
    assert (mine["tds"], mine["paid"], mine["due"]) == (900, 0, 900)
    moves = sorted((x["kind"], x["amount"]) for x in tables["Salary TDS deposited in this period"]["rows"] if x["ref"] == REF)
    assert moves == [("Cancel", -900), ("Deposit", 900)]
    if d["tally_off"]:
        assert sorted(x["amount"] for x in now["tally_off"]) == [-900, 900]
        return
    text, legs = voucher(st, undo["id"])
    assert 'VCHTYPE="Receipt"' in text and REF in text and sum(a for _, a in legs) == 0
    assert dict(legs)["Salary"] == 900 and next(a for n, a in legs if n != "Salary") == -900          # bank debit, Salary credit
