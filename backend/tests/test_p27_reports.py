"""Phase 2.7 (owner 2026-12-07, Kharcha ka Ek Niyam §7-8): Supplier reports hold only the Supplier type; the Current Status card's
baaki lines are the Total Party Dues engine (sirf jaankari); the Dues & Advance Book shows Jama and the lender's mool / byaaj apart.
Read-only, ST7301 (nothing is written)."""
import io
import os
import sys

import httpx
import pytest
from openpyxl import load_workbook
from pypdf import PdfReader

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import server  # noqa: E402
import baaki_lines  # noqa: E402
import dues_book  # noqa: E402
import dues_book_files as files  # noqa: E402
import party_dues_card  # noqa: E402
from auth import create_access_token  # noqa: E402
from deps import raw_db  # noqa: E402
from jama_book import jama_rows  # noqa: E402
from supplier_settlement import money  # noqa: E402


@pytest.fixture(scope="module")
def st():
    from tests.inprocess_loop import LOOP

    async def heads():
        cid = (await raw_db.companies.find_one({"code": "ST7301"}, {"_id": 0, "id": 1}))["id"]
        owner = await raw_db.users.find_one({"company_id": cid, "is_owner": True}, {"_id": 0})
        limited = await raw_db.users.find_one({"company_id": cid, "phone": "9111107302"}, {"_id": 0})
        token = {"Authorization": "Bearer " + create_access_token({"user_id": owner["id"], "company_id": cid, "pv": owner.get("pin_version", 0)})}
        cards, tpd, book = await baaki_lines.view(owner), await party_dues_card.view(owner), await dues_book.book(owner)
        sites = await raw_db.sites.distinct("id", {"company_id": cid})
        return {"cid": cid, "owner": owner, "limited": limited, "h": token, "cards": cards, "tpd": tpd, "book": book,
                "jama": await jama_rows(cid, sites, book["as_of"]), "types": {p["id"]: p.get("party_type") for p in await raw_db.parties.find({"company_id": cid}, {"_id": 0, "id": 1, "party_type": 1}).to_list(None)}}
    data = LOOP.run_until_complete(heads())
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=250)
    data["get"] = lambda path, **kw: LOOP.run_until_complete(client.get("/api/simple-reports/company" + path, headers=data["h"], **kw))
    data["run"] = LOOP.run_until_complete
    yield data
    LOOP.run_until_complete(client.aclose())


def test_supplier_reports_hold_only_the_supplier_type(st):
    agg, conc, rest = (st["get"](p) for p in ("/supplier-aggregate", "/concurrent-suppliers", "/party-individual-aggregate"))
    assert agg.status_code == conc.status_code == rest.status_code == 200
    sup = {r["supplier_id"] for r in agg.json()["suppliers"]}
    assert sup and {st["types"][i] for i in sup} == {"supplier"}
    assert {r["party_type"] for r in conc.json()["suppliers"]} == {"supplier"}
    others = {i["party_id"] for t in rest.json()["party_types"] for i in t["individuals"]}
    assert "supplier" not in {t["party_type"] for t in rest.json()["party_types"]} and not sup & others
    assert {"labour_contractor", "subcontractor", "lender", "staff"} <= {t["party_type"] for t in rest.json()["party_types"]}


def test_card_baaki_is_the_total_party_dues_engine(st):
    c, by = st["cards"]["company"], {t["party_type"]: t["subtotal"] for t in st["tpd"]["types"]}
    assert (c["supplier"]["dues"], c["supplier"]["advance"]) == (by["supplier"]["dues"], by["supplier"]["advance"])
    assert c["salary"]["dues"] == by["staff"]["dues"]
    assert (c["lender"]["principal_due"], c["lender"]["interest_due"]) == (by["lender"]["principal_due"], by["lender"]["interest_due"])
    rest = [v for k, v in by.items() if k not in baaki_lines.OWN]
    assert c["others"]["dues"] == money(sum(v["dues"] for v in rest)) and c["others"]["advance"] == money(sum(v["advance"] for v in rest))
    for sid, card in st["cards"]["sites"].items():   # a site card: each individual's position on that site; dues and advance never netted
        rows = [r for t in st["tpd"]["types"] if t["party_type"] == "supplier" for i in t["individuals"] for r in i["rows"] if r["site_id"] == sid]
        assert card["supplier"]["dues"] == money(sum(-r["status"] for r in rows if r["status"] < 0)), sid
        assert card["supplier"]["advance"] == money(sum(r["status"] for r in rows if r["status"] > 0)), sid


def test_card_baaki_of_a_site_limited_person(st):
    mine = st["run"](baaki_lines.view(st["limited"]))
    allowed = set(st["limited"]["assigned_site_ids"])
    assert mine["sites"] and set(mine["sites"]) <= allowed
    for sid in mine["sites"]:   # he sees only the types his rights show (here Supplier); those lines are the owner's own for that site
        assert mine["sites"][sid]["supplier"] == st["cards"]["sites"][sid]["supplier"], sid
        assert mine["sites"][sid]["salary"]["dues"] <= st["cards"]["sites"][sid]["salary"]["dues"], sid


def test_dues_book_jama_and_lender_split(st):
    book, shown = st["book"], {p["id"] for t in st["book"]["types"] for p in t["parties"]}
    jama = money(sum(r["amount"] for r in st["jama"] if r["party_id"] in shown))
    assert jama > 0 and book["summary"]["jama"] == jama
    for t in book["types"]:
        for p in t["parties"]:
            assert p["jama"] == money(sum(s["jama"] for s in p["sites"])), p["name"]
            if p["jama"]:
                assert t["type"] not in ("supplier", "staff", "lender")
    grand = st["tpd"]["grand_total"]
    assert (book["summary"]["principal_due"], book["summary"]["interest_due"], book["summary"]["other_due"]) == (grand["principal_due"], grand["interest_due"], grand["other_due"])
    lender = next(t for t in book["types"] if t["type"] == "lender")
    for p in lender["parties"]:
        if p["status"] == "DUES":
            assert money(p["principal_due"] + p["interest_due"] + p["other_due"]) == p["baaki"], p["name"]
    assert (book["summary"]["dues"], book["summary"]["advance"]) == (grand["dues"], grand["advance"])   # the two sums do not move


def test_dues_book_files_carry_the_new_columns(st):
    book = st["book"]
    meta = files.meta_of(st["owner"], {"name": "ST"}, book, {"sites": [], "party_types": [], "parties": []})
    sheet = list(load_workbook(io.BytesIO(files.xlsx_of(meta, book)), read_only=True)["Individual-wise"].iter_rows(values_only=True))
    rows = [dict(zip(sheet[0], r)) for r in sheet[1:]]
    assert money(sum(r["Jama (wapas lena hai)"] or 0 for r in rows)) == book["summary"]["jama"]
    assert money(sum(r["Lender mool baaki"] or 0 for r in rows)) == book["summary"]["principal_due"]
    assert money(sum(r["Lender byaaj baaki"] or 0 for r in rows)) == book["summary"]["interest_due"]
    content, _ = files.pdf_of(meta, book)
    text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(content)).pages)
    assert "Jama (lena hai)" in text and "Mool baaki" in text and "Byaaj baaki" in text and files.money(book["summary"]["jama"]) in text
