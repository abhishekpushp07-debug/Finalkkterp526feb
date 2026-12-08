"""Pocket 6 (2026-11-28): Dues & Advance Book as files. PDF = Excel = screen: both files are written from the same book() the screen shows.
Read-only on FU1750 (only this module's own file collections are written); the PDF layout rules are tried on made-up figures."""
import io
import os
import re
import sys

import httpx
import pytest
from openpyxl import load_workbook
from pypdf import PdfReader

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import server  # noqa: E402
import dues_book  # noqa: E402
import dues_book_files as files  # noqa: E402
from auth import create_access_token  # noqa: E402
from deps import raw_db  # noqa: E402

CODE, OWNER, VIEWER = "FU1750", "9017532522", "9017532602"
FROM = "2026-10-01"


@pytest.fixture(scope="module")
def fu():
    from tests.inprocess_loop import LOOP

    async def heads():
        cid = (await raw_db.companies.find_one({"code": CODE}, {"_id": 0, "id": 1}))["id"]
        token = lambda u: {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": cid, "pv": u.get("pin_version", 0)})}  # noqa: E731
        owner = await raw_db.users.find_one({"company_id": cid, "phone": OWNER}, {"_id": 0})
        viewer = await raw_db.users.find_one({"company_id": cid, "phone": VIEWER}, {"_id": 0})
        return {"cid": cid, "h": token(owner), "viewer": token(viewer), "owner": owner}
    data = LOOP.run_until_complete(heads())
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=180)
    data["call"] = lambda method, path, headers=None, **kw: LOOP.run_until_complete(client.request(method, "/api/dues-advance-book" + path, headers=headers or data["h"], **kw))
    data["run"] = LOOP.run_until_complete
    yield data
    LOOP.run_until_complete(client.aclose())


def take(fu, fmt, **params):
    """Start the file, wait for it, download it: (job, bytes)."""
    import asyncio
    started = fu["call"]("POST", f"/files/{fmt}", params=params)
    assert started.status_code == 200, started.text
    job = started.json()
    assert job["status"] == "running" and job["step"]
    for _ in range(200):
        if job["status"] != "running":
            break
        fu["run"](asyncio.sleep(0.05))
        job = fu["call"]("GET", f"/files/{job['id']}").json()
    assert job["status"] == "done", job
    got = fu["call"]("GET", f"/files/{job['id']}/download")
    assert got.status_code == 200 and len(got.content) == job["size"]
    assert job["name"] in got.headers["content-disposition"] and job["name"].endswith(f".{fmt}")
    return job, got.content


def book(fu, **params):
    return fu["call"]("GET", "", params=params).json()


def everyone(data):
    return [p for t in data["types"] for p in t["parties"]]


def sheet_rows(content, name):
    rows = list(load_workbook(io.BytesIO(content), read_only=True)[name].iter_rows(values_only=True))
    return [dict(zip(rows[0], row)) for row in rows[1:]]


def test_excel_is_the_screen(fu):
    data = book(fu)
    job, content = take(fu, "xlsx")
    assert job["individuals"] == data["summary"]["count"] and job["pages"] is None
    assert load_workbook(io.BytesIO(content), read_only=True).sheetnames == ["Saar", "Individual-wise", "Site-wise"]
    people = sheet_rows(content, "Individual-wise")
    assert [(r["Individual"], r["Bill bana"], r["Payment hua"], r["Baaki"], r["Status"], r["Sites"]) for r in people] == \
           [(p["name"], p["billed"], p["paid"], p["baaki"], p["status"], len(p["sites"])) for p in everyone(data)]   # same order, same figures, to the paisa
    assert "Pehle ka baaki (− dues, + advance)" not in people[0]
    sites = sheet_rows(content, "Site-wise")
    assert [(r["Individual"], r["Site"], r["Bill bana"], r["Payment hua"], r["Baaki"], r["Status"]) for r in sites] == \
           [(p["name"], s["site_name"], s["billed"], s["paid"], s["baaki"], s["status"]) for p in everyone(data) for s in p["sites"]]
    saar = list(load_workbook(io.BytesIO(content), read_only=True)["Saar"].iter_rows(values_only=True))
    said = {row[0]: row[1] for row in saar if row[0]}
    assert (said["DUES"], said["ADVANCE"], said["SETTLED"]) == ("humein dena hai", "unse lena hai (hamara paisa unke paas hai)", "hisaab barabar")
    head = next(i for i, row in enumerate(saar) if row[0] == "Individual type")
    table = [dict(zip(saar[head], row)) for row in saar[head + 1:head + 2 + len(data["types"])]]
    for row, total in zip(table, [*(t["total"] for t in data["types"]), data["summary"]]):
        assert (row["Individuals"], row["Bill bana"], row["Payment hua"], row["Dues (dena hai)"], row["Advance (lena hai)"]) == \
               (total["count"], total["billed"], total["paid"], total["dues"], total["advance"])
    assert table[-1]["Individual type"] == "Kul jod" and [r["Individual type"] for r in table[:-1]] == [t["label"] for t in data["types"]]


def test_excel_with_first_date_and_filters(fu):
    kind = book(fu)["types"][0]["type"]
    data = book(fu, date_from=FROM, party_types=kind)
    _, content = take(fu, "xlsx", date_from=FROM, party_types=kind)
    people = sheet_rows(content, "Individual-wise")
    assert [(r["Individual"], r["Pehle ka baaki (− dues, + advance)"], r["Baaki"]) for r in people] == [(p["name"], p["before"], p["baaki"]) for p in everyone(data)]
    assert {r["Individual type"] for r in people} == {data["types"][0]["label"]}
    said = {row[0]: row[1] for row in load_workbook(io.BytesIO(content), read_only=True)["Saar"].iter_rows(values_only=True) if row[0]}
    assert "Types: " + data["types"][0]["label"] in said["Filter"] and said["Tareekh"] == files.period_words(data["period"])


def test_pdf_book_is_the_screen(fu):
    data = book(fu)
    job, content = take(fu, "pdf")
    pages = [page.extract_text() or "" for page in PdfReader(io.BytesIO(content)).pages]
    assert job["pages"] == len(pages) == 3 + len(data["types"])   # cover, Saar, one chapter per type, the last page
    text = "\n".join(pages)
    for page in pages:   # the three meanings stand on the cover and at the head of every page of the book
        assert files.LEGEND in page
    assert "Dues & Advance Book" in pages[0] and "All sites · Sab types · " + files.period_words(data["period"]) in pages[0]   # cover: the book, its filters and dates
    assert files.money(data["summary"]["dues"]) in pages[1] and files.money(data["summary"]["advance"]) in pages[1] and "Kul jod" in pages[1]
    for at, kind in enumerate(data["types"], 2):
        lines = [x.strip() for x in pages[at].split("\n")]
        assert kind["label"] in lines and f"{kind['label']} ka jod" in lines
        jama, lender = kind["total"]["jama"] > 0, "principal_due" in kind["total"]   # Phase 2.7c: sirf jaankari columns before Baaki

        def cells(line):
            side = [*([files.money(line["jama"]) if line["jama"] else "—"] if jama else []),
                    *([files.money(v) if v is not None else "—" for v in (files.loan_of(line, "principal_due"), files.loan_of(line, "interest_due"))] if lender else [])]
            return [files.money(line["billed"]), files.money(line["paid"]), *side, files.money(line["baaki"]), line["status"]]
        step = 5 + jama + 2 * lender
        for person in kind["parties"]:
            top = lines.index(person["name"])
            assert lines[top + 1:top + step] == cells(person), person["name"]
            for n, site in enumerate(person["sites"]):
                row = lines[top + step * (n + 1):top + step * (n + 2)]
                assert row == ["– " + site["site_name"], *cells(site)], (person["name"], site["site_name"])
    assert "Kya ginta hai" in pages[-1] and all(word in text for word in dues_book.BASIS["billed"][:1] + dues_book.BASIS["paid"][:1])


def test_pdf_with_first_date_has_pehle_ka_baaki(fu):
    data = book(fu, date_from=FROM)
    _, content = take(fu, "pdf", date_from=FROM)
    text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(content)).pages)
    assert "Pehle ka baaki" in text and files.period_words(data["period"]) in text
    carried = next(p for p in everyone(data) if round(p["before"]))
    assert files.before_words(carried["before"]) in text


def test_rights_and_refusals(fu):
    assert fu["call"]("POST", "/files/pdf", headers=fu["viewer"]).status_code == 403
    assert fu["call"]("POST", "/files/doc").status_code == 404
    assert fu["call"]("POST", "/files/pdf", params={"show": "everything"}).status_code == 400
    assert fu["call"]("POST", "/files/xlsx", params={"date_from": "2026-12-01", "date_to": "2026-11-01"}).status_code == 400
    assert fu["call"]("GET", "/files/not-a-file").status_code == 404
    job, _ = take(fu, "xlsx")
    assert fu["call"]("GET", f"/files/{job['id']}", headers=fu["viewer"]).status_code == 403
    from access_control.catalog import CATALOG
    from access_control.sections import layout
    row = CATALOG["reports.dues_advance_book.export"]
    assert row["owner_grant_only"] and row["legacy_codes"] == []
    section = next(s for s in layout() if s["section"] == "Dues & Advance Book")
    assert section["columns"]["export"] == ["reports.dues_advance_book.export"]
    # a person's next file of the same kind is written over the earlier one: the earlier id is gone, nothing piles up
    again, _ = take(fu, "xlsx")
    assert again["id"] != job["id"] and fu["call"]("GET", f"/files/{job['id']}").status_code == 404
    kept = fu["run"](files.JOBS.count_documents({"company_id": fu["cid"], "user_id": fu["owner"]["id"], "fmt": "xlsx"}))
    assert kept == 1


def made_up(count):
    """Figures only for the layout rules: `count` individuals with 1 to 6 sites each."""
    import random
    random.seed(7)
    word = lambda bal: "ADVANCE" if round(bal) > 0 else "DUES" if round(bal) < 0 else "SETTLED"  # noqa: E731
    parties = []
    for i in range(count):
        sites = []
        for s in range(random.randint(1, 6)):
            billed, paid = random.randint(0, 900000) + 0.37, random.randint(0, 900000) + 0.12
            sites.append({"site_id": f"s{s}", "site_name": f"Site {s}", "before": 0.0, "billed": billed, "paid": paid, "balance": round(paid - billed, 2),
                          "baaki": abs(round(paid - billed, 2)), "status": word(paid - billed)})
        bal = round(sum(s["balance"] for s in sites), 2)
        parties.append({"id": f"p{i}", "name": f"Madeup Individual {i:05d}", "type": "supplier", "phone": "", "before": 0.0, "billed": round(sum(s["billed"] for s in sites), 2),
                        "paid": round(sum(s["paid"] for s in sites), 2), "balance": bal, "baaki": abs(bal), "status": word(bal), "sites": sites})
    return {"as_of": "2026-11-28", "period": {"from": None, "to": "2026-11-28", "whole": True}, "first_line": "All sites",
            "filters": {"site_ids": [], "party_types": [], "party_ids": [], "show": "all", "hide_settled": False, "sort": "amount"},
            "summary": dues_book.jod(parties), "types": [{"type": "supplier", "label": "Supplier", "total": dues_book.jod(parties), "parties": parties}],
            "basis": dues_book.BASIS, "notes": [], "unread": [{"party_name": "Madeup Unread", "reason": "could not be read"}]}


def test_an_individual_is_not_cut_across_two_pages():
    data = made_up(300)
    meta = files.meta_of({"company_id": "x", "name": "Tester"}, {"name": "Madeup Co"}, data, {"sites": [], "party_types": [], "parties": []})
    content, total = files.pdf_of(meta, data)
    pages = [(page.extract_text() or "").split("\n") for page in PdfReader(io.BytesIO(content)).pages]
    assert total == len(pages) > 10
    tables = [lines for lines in pages if lines[0] == "Individual / site"]
    assert len(tables) > 8
    for lines in tables:   # every page of the chapter begins with an individual's own line, never with a site line left over from the page before
        assert re.match(r"^Madeup Individual \d{5}$", lines[5].strip()), lines[5]
    names = [x.strip() for lines in pages for x in lines if x.startswith("Madeup Individual")]
    assert names == [p["name"] for p in data["types"][0]["parties"]]   # nobody lost, nobody twice, the screen's order
    assert "Madeup Unread" in "\n".join(pages[1])   # a ledger that could not be read is named on the Saar page


def test_files_follow_site_and_dikhana_filters(fu):
    whole = book(fu)
    site = next(s for p in everyone(whole) for s in p["sites"] if s["site_id"])
    data = book(fu, site_ids=site["site_id"], show="dues", hide_settled="true")
    _, content = take(fu, "xlsx", site_ids=site["site_id"], show="dues", hide_settled="true")
    rows = sheet_rows(content, "Site-wise")
    assert rows and {r["Site"] for r in rows} == {site["site_name"]} and {r["Status"] for r in rows} == {"DUES"}
    assert [(r["Individual"], r["Baaki"]) for r in rows] == [(p["name"], s["baaki"]) for p in everyone(data) for s in p["sites"]]
    said = {row[0]: row[1] for row in load_workbook(io.BytesIO(content), read_only=True)["Saar"].iter_rows(values_only=True) if row[0]}
    assert said["Filter"] == f"Sites: {site['site_name']} · Sab types · Sirf Dues · Settled chhupe hain"
    _, pdf = take(fu, "pdf", site_ids=site["site_id"], show="dues", hide_settled="true")
    pages = [page.extract_text() or "" for page in PdfReader(io.BytesIO(pdf)).pages]
    assert said["Filter"] in pages[0] and said["Filter"] in pages[1]
    lines = [x.strip() for page in pages for x in page.split("\n")]
    assert {x for x in lines if x.startswith("– ")} == {"– " + site["site_name"]}
