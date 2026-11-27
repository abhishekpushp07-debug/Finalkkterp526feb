"""Universal Report: the usual chapter order (Current Status, Company Insights, then the rest), the builder's own order,
and every site's card inside the Current Status chapter."""
import time

import pytest

from auth_session_helper import BASE_URL, login_session

API = f"{BASE_URL}/api/universal-report"
USUAL = ["status", "insights", "summary", "sites", "budget", "stock", "items", "wp", "purchases", "dues", "register", "parties", "definitions", "checks"]


@pytest.fixture(scope="module")
def owner():
    return login_session("FU1750", "9017532522")


def book(owner, state, timeout=180):
    started = owner.post(f"{API}/jobs", json=state)
    assert started.status_code == 200, started.text[:300]
    end = time.time() + timeout
    while time.time() < end:
        job = owner.get(f"{API}/jobs/{started.json()['id']}").json()
        if job["status"] in ("done", "failed"):
            assert job["status"] == "done", job.get("error")
            return job
        time.sleep(1)
    raise AssertionError("the book was not ready in time")


def outline_keys(owner, job):
    return [entry["key"] for entry in owner.get(f"{API}/jobs/{job['id']}/outline").json()]


def file_of(owner, job, fmt, timeout=180):
    assert owner.post(f"{API}/jobs/{job['id']}/files/{fmt}", json={}).status_code == 200
    end = time.time() + timeout
    while time.time() < end:
        entry = (owner.get(f"{API}/jobs/{job['id']}").json().get("files") or {}).get(fmt) or {}
        if entry.get("status") in ("done", "failed"):
            assert entry["status"] == "done", entry
            got = owner.get(f"{API}/jobs/{job['id']}/files/{fmt}")
            assert got.status_code == 200
            return got.content, entry
        time.sleep(1)
    raise AssertionError(f"the {fmt} was not ready in time")


@pytest.fixture(scope="module")
def status_book(owner):
    return book(owner, {"sections": ["status", "definitions"]})


@pytest.fixture(scope="module")
def status_section(owner, status_book):
    return owner.get(f"{API}/jobs/{status_book['id']}/sections/status").json()


def test_builder_lists_chapters_in_the_usual_order(owner):
    options = owner.get(f"{API}/options").json()
    assert [c["key"] for c in options["chapters"]] == USUAL
    whole = next(b for b in options["books"] if b["key"] == "whole")
    assert whole["sections"] == USUAL
    for preset in options["books"]:
        assert set(preset["sections"]) <= set(USUAL)


def test_usual_order_opens_with_status_then_insights(owner):
    job = book(owner, {"sections": ["checks", "summary", "insights", "status", "definitions"]})
    assert outline_keys(owner, job) == ["status", "insights", "summary", "definitions", "checks"]
    assert [s["key"] for s in job["sections"]] == ["status", "insights", "summary", "definitions", "checks"]
    assert job["state"]["order"] == []


def test_own_order_is_followed(owner):
    order = ["definitions", "summary", "status", "checks"]
    job = book(owner, {"sections": ["status", "summary", "definitions", "checks"], "order": order})
    assert outline_keys(owner, job) == order
    assert job["state"]["order"] == order
    assert job["meta"]["checks"]["total"] >= 1, "the cover still finds the Data checks chapter wherever it sits"


def test_order_may_name_only_some_chapters_and_ones_left_out(owner):
    # "parties" is named but not ticked; "checks" is ticked and named first; the rest follow in the usual order.
    job = book(owner, {"sections": ["summary", "status", "definitions", "checks"], "order": ["checks", "parties", "checks"]})
    assert outline_keys(owner, job) == ["checks", "status", "summary", "definitions"]


def test_unknown_chapter_in_the_order_is_refused(owner):
    refused = owner.post(f"{API}/jobs", json={"sections": ["summary"], "order": ["summary", "no-such-chapter"]})
    assert refused.status_code == 400
    assert "chapter" in refused.json()["detail"]
    assert owner.post(f"{API}/jobs", json={"sections": ["summary"], "order": "summary"}).status_code == 422


def test_estimate_and_old_requests_without_order_still_work(owner):
    assert owner.post(f"{API}/estimate", json={"sections": ["status"]}).status_code == 200
    with_order = owner.post(f"{API}/estimate", json={"sections": ["status", "summary"], "order": ["summary", "status"]})
    assert with_order.status_code == 200 and with_order.json()["pages"] > 0


def test_saved_view_keeps_the_order(owner):
    name = "TEST_iter265 order view"
    state = {"sections": ["status", "summary", "checks"], "order": ["checks", "summary", "status"]}
    views = owner.post(f"{API}/views", json={"name": name, "state": state})
    assert views.status_code == 200
    mine = next(v for v in views.json() if v["name"] == name)
    assert mine["state"]["order"] == state["order"] and mine["state"]["sections"] == state["sections"]
    assert owner.delete(f"{API}/views/{mine['id']}").status_code == 200


def test_status_opens_with_the_company_card(status_section):
    kinds = [(block["type"], block.get("title") or block.get("text") or block.get("label")) for block in status_section["blocks"]]
    assert kinds[0] == ("headline", "Current status · all sites")
    assert kinds[1] == ("tiles", "Grand Total")
    assert kinds[2][0] == "note"
    assert kinds[3][0] == "heading" and kinds[3][1].startswith("Site cards")


def test_every_site_has_its_own_card_in_the_screens_order(status_section):
    blocks = status_section["blocks"]
    cards = [block for block in blocks if block["type"] == "tiles" and block.get("whole")]
    table = next(block for block in blocks if block["type"] == "table" and block["title"].startswith("All sites · expense side"))
    assert [card["title"] for card in cards] == [row["site"] for row in table["rows"]], "one card per site, in the order of the table"
    assert len(cards) >= 2
    for card, row in zip(cards, table["rows"]):
        tiles = {tile["label"]: tile["value"] for tile in card["items"]}
        assert tiles["Status"] == row["status_value"]
        assert tiles["Total Expense"] == row["total_expense"]
        assert tiles["Bill Value"] == row["total_bill_value"]
        assert not {"P2 Receivables", "BG Amount", "Interest Accrued"} & set(tiles), "company-only lines stay on the company card"
    at = [blocks.index(card) for card in cards]
    assert at == sorted(at) and at[-1] < blocks.index(table), "cards first, the side-by-side tables after them"


def test_site_cards_add_up_to_the_company_card(status_section):
    blocks = status_section["blocks"]
    grand = {tile["label"]: tile["value"] for tile in next(b for b in blocks if b["type"] == "tiles" and b.get("title") == "Grand Total")["items"]}
    cards = [block for block in blocks if block["type"] == "tiles" and block.get("whole")]
    of = lambda card, label: next((tile["value"] or 0 for tile in card["items"] if tile["label"] == label), 0)  # noqa: E731
    for label in ("Status", "Total Expense", "Bill Value"):
        total = sum(of(card, label) for card in cards)
        if label == "Total Expense":   # a site-to-site transfer is kharcha on the receiving card and cancels on the company card
            total += (grand.get("Site transfer kharcha") or 0) - sum(of(card, "Site transfer kharcha") for card in cards)
        assert abs(total - (grand[label] or 0)) < 1, label


def test_inactive_sites_come_last_under_their_own_heading(status_section):
    blocks = status_section["blocks"]
    cards = [block for block in blocks if block["type"] == "tiles" and block.get("whole")]
    inactive = [card for card in cards if card["title"].endswith("(Inactive)")]
    heading = next((block for block in blocks if block["type"] == "heading" and block["text"] == "Inactive sites"), None)
    if not inactive:
        assert heading is None
        return
    assert heading is not None
    assert cards[-len(inactive):] == inactive, "inactive sites are the last cards"
    assert blocks.index(heading) < blocks.index(inactive[0])
    parts = blocks[blocks.index(heading) + 1]
    assert [tile["label"] for tile in parts["items"]] == ["Active sites status", "+ Inactive sites status", "= Company status"]
    active, idle, company = (tile["value"] or 0 for tile in parts["items"])
    assert abs(active + idle - company) < 1


def test_pdf_and_excel_are_made_from_the_reordered_book(owner, status_book):
    pdf, entry = file_of(owner, status_book, "pdf")
    assert pdf[:5] == b"%PDF-" and entry["pages"] >= 4
    xlsx, _ = file_of(owner, status_book, "xlsx")
    assert xlsx[:2] == b"PK" and len(xlsx) > 3000


def test_pdf_contents_and_excel_sheets_follow_the_own_order(owner):
    import io

    import fitz
    from openpyxl import load_workbook
    order = ["definitions", "summary", "status", "checks"]
    titles = ["Definitions", "Executive summary", "Current Status", "Data checks"]
    job = book(owner, {"sections": order, "order": order})
    pdf, _ = file_of(owner, job, "pdf")
    contents = fitz.open(stream=pdf, filetype="pdf")[1].get_text()
    at = [contents.index(title) for title in titles]
    assert at == sorted(at), "the Contents page lists the chapters in the chosen order"
    xlsx, _ = file_of(owner, job, "xlsx")
    sheets = load_workbook(io.BytesIO(xlsx), read_only=True).sheetnames
    assert [name for name in sheets if name in titles] == titles


def test_usual_pdf_opens_with_current_status_right_after_the_contents(owner, status_book):
    import fitz
    pdf, _ = file_of(owner, status_book, "pdf")
    doc = fitz.open(stream=pdf, filetype="pdf")
    assert doc[1].get_text().lstrip().startswith("Contents")
    assert doc[2].get_text().lstrip().startswith("Current Status"), "first chapter after the Contents page"
