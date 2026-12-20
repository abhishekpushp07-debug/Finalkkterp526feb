"""S9 (2026-12-03): Subcontract in the owner app pipeline, read only. subcontract.report / .contractor / .cards and the statement file.
ST7301 owner; TEST P13 Photo Site / Ramesh hz24270 (the S7 fixture)."""
import io

from pypdf import PdfReader
from test_subcontract_s7_report import API, DB, SC, TODAY, _login

from owner_app import registry

DOOR = f"{API}/owner-app/v1"


def _get(s, path, **params):
    r = s.get(f"{DOOR}{path}", params=params, timeout=120)
    assert r.status_code == 200, (path, r.status_code, r.text[:300])
    return r


def _tiles(section):
    return {x["label"]: x["value"] for blk in section["blocks"] if blk["type"] == "tiles" for x in blk["items"]}


def test_catalog_and_report_tie_to_the_website():
    s = _login("9111107301")
    group = next(g for g in _get(s, "/catalog").json()["groups"] if g["key"] == "subcontract")   # cards = a दिखाओ of the report (first50)
    assert [r["id"] for r in group["reports"]] == ["subcontract.report", "subcontract.contractor"] and "subcontract.cards" in [d["id"] for d in group["reports"][0]["dikhao"]]
    site = DB.sites.find_one({"name": "TEST P13 Photo Site"})["id"]
    section = _get(s, "/reports/subcontract.report", sites=site).json()
    web = s.get(f"{SC}/report", params={"site_ids": site, "date_to": TODAY}, timeout=60).json()
    t, w = _tiles(section), web["summary"]
    for label, key in (("Subcontract ki kimat", "kimat"), ("Bill (net)", "bill_net"), ("Retention roka", "retention_held"), ("Baaki (kimat − ab tak gross bill)", "baaki"),
                       ("Katauti", "katauti"), ("Subcontractor paid", "ledger_paid"), ("Payable now", "ledger_payable_now"), ("Subcontractor balance", "ledger_balance")):
        assert t[label] == w[key], label
    table = next(b for b in section["blocks"] if b["type"] == "table")
    assert table["page"]["total"] == len(web["contractors"]) and table["total"]["balance"] == w["ledger_balance"]
    assert section["applied"]["period"]["to"] == TODAY and section["applied"]["choices"]["parties"]


def test_contractor_level_cards_and_statement_file():
    s = _login("9111107301")
    site = DB.sites.find_one({"name": "TEST P13 Photo Site"})["id"]
    row = next(b for b in _get(s, "/reports/subcontract.report", sites=site).json()["blocks"] if b["type"] == "table")["rows"][0]
    level = _get(s, f"/reports/{row['_open']['report']}", **row["_open"]["params"]).json()
    pid = row["_open"]["params"]["party"]
    web = next(c for c in s.get(f"{SC}/report", params={"site_ids": site, "party_ids": pid, "date_to": TODAY}, timeout=60).json()["contractors"] if c["party_id"] == pid)
    assert len(level["entities"]) == len(web["thekas"]) and level["entity_label"] == "Subcontract"
    assert _tiles(level)["Balance"] == web["ledger"]["balance"] and _tiles(level)["Subcontract bills (net)"] == web["totals"]["bill_net"]
    file = next(b for b in level["blocks"] if b["type"] == "file")
    assert file["params"] == {"date_to": TODAY, "sites": site}
    pdf = _get(s, file["path"], **file["params"])
    direct = s.get(f"{SC}/statement/{pid}", params={"site_ids": site, "date_to": TODAY}, timeout=120)
    assert pdf.headers["content-type"] == "application/pdf" and pdf.headers["content-disposition"] == direct.headers["content-disposition"]
    assert len(PdfReader(io.BytesIO(pdf.content)).pages) == len(PdfReader(io.BytesIO(direct.content)).pages)
    card = level["entities"][0]
    assert card["title"] == web["thekas"][0]["work_name"] and any(b["type"] == "table" and "bills" in b["title"] for b in card["blocks"])


def test_cards_match_the_site_screen():
    s = _login("9111107301")
    site = DB.sites.find_one({"name": "TEST P13 Photo Site"})["id"]
    section = _get(s, "/reports/subcontract.cards", site=site).json()
    web = s.get(f"{SC}/site/{site}", timeout=60).json()
    assert len(section["entities"]) == len(web["thekas"]) and next(b for b in section["blocks"] if b["type"] == "table")["rows"].__len__() == len(web["works"])
    one = next(e for e in section["entities"] if e["key"] == web["thekas"][0]["id"])
    assert any(b["type"] == "table" and b["title"] == "Rates" for b in one["blocks"])
    assert _get(s, "/reports/subcontract.cards").json()["tagline"] == "Select site"
    for rid in ("subcontract.report", "subcontract.cards"):
        check = _get(s, f"/check/{rid}").json()
        assert check["opens"] and check["ok"], check


def test_rights_are_the_websites():
    lr, bill, ledger = "operations.labour_register.view", "finance.bill.create", "operations.ledgers.view"
    spec = registry.REPORTS
    person = lambda *keys: {"permission_keys": list(keys)}
    assert registry.allowed(person(lr), spec["subcontract.cards"]) and not registry.allowed(person(lr), spec["subcontract.report"])
    assert registry.allowed(person(lr, bill), spec["subcontract.report"]) and not registry.allowed(person(bill), spec["subcontract.report"])
    assert not registry.allowed(person(ledger), spec["subcontract.cards"]) and registry.allowed({"is_owner": True}, spec["subcontract.report"])
    for phone in ("9111107302", "9111107303"):
        other = _login(phone)
        assert other.get(f"{DOOR}/reports/subcontract.cards", params={"site": "x"}, timeout=60).status_code == 403
        assert other.get(f"{DOOR}/reports/subcontract.report", timeout=60).status_code == 403
        pid = DB.parties.find_one({"name": "Ramesh hz24270"})["id"]
        assert other.get(f"{DOOR}/files/subcontract-statement/{pid}", timeout=60).status_code == 403
