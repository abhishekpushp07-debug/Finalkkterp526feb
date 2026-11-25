"""Universal Report: site cards only for the picked sites, and the company's saved usual chapter order (builder + monthly book)."""
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

API = f"{BASE_URL}/api/universal-report"
USUAL = ["status", "insights", "summary", "sites", "budget", "stock", "items", "wp", "purchases", "dues", "register", "parties", "definitions", "checks"]
NONE = {"order": [], "saved_by": "", "saved_at": ""}


@pytest.fixture(scope="module")
def owner():
    session = login_session("FU1750", "9017532522")
    assert session.put(f"{API}/usual-order", json={"order": []}).status_code == 200
    yield session
    assert session.put(f"{API}/usual-order", json={"order": []}).status_code == 200


@pytest.fixture(scope="module")
def staff():
    return login_session("FU1750", "9017532604")


@pytest.fixture(scope="module")
def sites(owner):
    return owner.get(f"{API}/options").json()["sites"]


def title_of(site):
    return site["name"] + (" (Inactive)" if site["inactive"] else "")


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


def status_blocks(owner, state):
    job = book(owner, {"sections": ["status"], **state})
    return job, owner.get(f"{API}/jobs/{job['id']}/sections/status").json()["blocks"]


def cards_of(blocks):
    return [block for block in blocks if block["type"] == "tiles" and block.get("whole")]


def file_of(owner, job, fmt, timeout=180):
    assert owner.post(f"{API}/jobs/{job['id']}/files/{fmt}", json={}).status_code == 200
    end = time.time() + timeout
    while time.time() < end:
        entry = (owner.get(f"{API}/jobs/{job['id']}").json().get("files") or {}).get(fmt) or {}
        if entry.get("status") in ("done", "failed"):
            assert entry["status"] == "done", entry
            return owner.get(f"{API}/jobs/{job['id']}/files/{fmt}").content, entry
        time.sleep(1)
    raise AssertionError(f"the {fmt} was not ready in time")


@pytest.fixture(scope="module")
def every_card(owner):
    """The book with every site's card, and the page count of its PDF (taken now: a person keeps only three books)."""
    job, blocks = status_blocks(owner, {})
    return blocks, file_of(owner, job, "pdf")[1]["pages"]


# ---------- site cards only for the picked sites ----------

def test_no_pick_prints_every_sites_card(every_card, sites):
    blocks, _ = every_card
    assert sorted(card["title"] for card in cards_of(blocks)) == sorted(title_of(site) for site in sites)
    heading = next(block for block in blocks if block["type"] == "heading" and block["text"].startswith("Site cards"))
    assert heading["text"] == f"Site cards · {len(sites)} sites"
    assert not [block for block in blocks if block["type"] == "note" and "picked in the builder" in block["text"]]


def test_picked_sites_only_get_a_card_and_the_rest_of_the_chapter_is_unchanged(owner, every_card, sites):
    everything, _ = every_card
    picked = [site for site in sites if not site["inactive"]][:2]
    job, blocks = status_blocks(owner, {"card_site_ids": [site["id"] for site in reversed(picked)]})
    assert job["state"]["card_site_ids"] == [site["id"] for site in reversed(picked)]
    all_titles = [card["title"] for card in cards_of(everything)]
    assert [card["title"] for card in cards_of(blocks)] == [title for title in all_titles if title in {title_of(site) for site in picked}], "the screen's order, not the order they were picked in"
    heading = next(block for block in blocks if block["type"] == "heading" and block["text"].startswith("Site cards"))
    assert heading["text"] == f"Site cards · 2 of {len(sites)} sites"
    note = blocks[blocks.index(heading) + 1]
    assert note["type"] == "note" and "only for the sites picked" in note["text"] and "every site" in note["text"]
    same = lambda kind, title: (next(b for b in blocks if b["type"] == kind and b.get("title") == title), next(b for b in everything if b["type"] == kind and b.get("title") == title))  # noqa: E731
    mine, full = same("tiles", "Grand Total")
    assert [(t["label"], t["value"]) for t in mine["items"]] == [(t["label"], t["value"]) for t in full["items"]], "the company card still covers every site"
    for title in ("All sites · expense side", "All sites · income side", "All sites · for information"):
        mine, full = same("table", title)
        assert mine["rows"] == full["rows"] and len(mine["rows"]) == len(sites) and mine["total"] == full["total"]
    for card in cards_of(blocks):
        twin = next(c for c in cards_of(everything) if c["title"] == card["title"])
        assert [(t["label"], t["value"]) for t in card["items"]] == [(t["label"], t["value"]) for t in twin["items"]], "a picked card is the very card of the full book"


def test_picking_every_site_is_the_same_as_picking_none(owner, every_card, sites):
    everything, _ = every_card
    _, blocks = status_blocks(owner, {"card_site_ids": [site["id"] for site in sites]})
    assert [(b["type"], b.get("title") or b.get("text")) for b in blocks] == [(b["type"], b.get("title") or b.get("text")) for b in everything]


def test_only_an_inactive_site_keeps_its_heading_and_the_active_inactive_line(owner, sites):
    idle = [site for site in sites if site["inactive"]]
    if not idle:
        pytest.skip("this company has no inactive site")
    _, blocks = status_blocks(owner, {"card_site_ids": [idle[0]["id"]]})
    cards = cards_of(blocks)
    assert [card["title"] for card in cards] == [title_of(idle[0])]
    heading = next(block for block in blocks if block["type"] == "heading" and block["text"] == "Inactive sites")
    parts = blocks[blocks.index(heading) + 1]
    assert [tile["label"] for tile in parts["items"]] == ["Active sites status", "+ Inactive sites status", "= Company status"]
    assert blocks.index(parts) < blocks.index(cards[0])


def test_cards_follow_the_books_site_filter(owner, sites):
    two = [site["id"] for site in sites[:2]]
    _, blocks = status_blocks(owner, {"site_ids": two, "card_site_ids": two[:1]})
    assert len(cards_of(blocks)) == 1
    assert next(block for block in blocks if block["type"] == "heading" and block["text"].startswith("Site cards"))["text"] == "Site cards · 1 of 2 sites"


def test_a_card_site_outside_the_book_or_unknown_is_refused(owner, sites):
    outside = owner.post(f"{API}/jobs", json={"sections": ["status"], "site_ids": [sites[0]["id"]], "card_site_ids": [sites[1]["id"]]})
    assert outside.status_code == 400 and "Site cards" in outside.json()["detail"]
    unknown = owner.post(f"{API}/jobs", json={"sections": ["status"], "card_site_ids": ["no-such-site"]})
    assert unknown.status_code == 400 and "site" in unknown.json()["detail"]
    assert owner.post(f"{API}/jobs", json={"card_site_ids": "x"}).status_code == 422


def test_fewer_cards_make_a_smaller_estimate_and_a_shorter_pdf(owner, every_card, sites):
    _, full_pages = every_card
    whole = owner.post(f"{API}/estimate", json={"sections": ["status"]}).json()["pages"]
    one = owner.post(f"{API}/estimate", json={"sections": ["status"], "card_site_ids": [sites[0]["id"]]}).json()["pages"]
    assert one < whole
    job, _ = status_blocks(owner, {"card_site_ids": [sites[0]["id"]]})
    pdf, entry = file_of(owner, job, "pdf")
    assert pdf[:5] == b"%PDF-" and entry["pages"] < full_pages
    xlsx, _ = file_of(owner, job, "xlsx")
    assert xlsx[:2] == b"PK"


def test_the_pdf_names_only_the_picked_sites_cards(owner, sites):
    import fitz
    picked, left = sites[0], sites[1]
    job, _ = status_blocks(owner, {"card_site_ids": [picked["id"]]})
    pdf, _ = file_of(owner, job, "pdf")
    text = "\n".join(page.get_text() for page in fitz.open(stream=pdf, filetype="pdf"))
    assert f"Site cards · 1 of {len(sites)} sites" in text
    cards_part = text[text.index("Site cards · 1 of"):text.index("All sites side by side")]
    assert title_of(picked).upper() in cards_part and title_of(left).upper() not in cards_part


def test_a_saved_view_keeps_the_picked_site_cards(owner, sites):
    name, state = "TEST_iter266 cards view", {"sections": ["status", "checks"], "card_site_ids": [sites[0]["id"]]}
    views = owner.post(f"{API}/views", json={"name": name, "state": state})
    assert views.status_code == 200
    mine = next(view for view in views.json() if view["name"] == name)
    assert mine["state"]["card_site_ids"] == state["card_site_ids"]
    assert owner.delete(f"{API}/views/{mine['id']}").status_code == 200


# ---------- the company's saved usual chapter order ----------

def test_no_usual_order_is_saved_to_begin_with(owner):
    assert owner.get(f"{API}/options").json()["usual_order"] == NONE


def test_saving_editing_and_removing_the_usual_order(owner):
    first = ["parties", "status", "insights", *[key for key in USUAL if key not in ("parties", "status", "insights")]]
    kept = owner.put(f"{API}/usual-order", json={"order": first})
    assert kept.status_code == 200
    assert kept.json()["order"] == first and kept.json()["saved_by"] and kept.json()["saved_at"][:4].isdigit()
    assert owner.get(f"{API}/options").json()["usual_order"] == kept.json()
    edited = ["checks", *[key for key in first if key != "checks"]]
    assert owner.put(f"{API}/usual-order", json={"order": edited}).json()["order"] == edited, "saving again replaces the earlier order"
    assert owner.get(f"{API}/options").json()["usual_order"]["order"] == edited
    assert owner.put(f"{API}/usual-order", json={"order": []}).json() == NONE
    assert owner.get(f"{API}/options").json()["usual_order"] == NONE


def test_usual_order_is_tidied_and_checked(owner):
    assert owner.put(f"{API}/usual-order", json={"order": ["checks", "status", "checks"]}).json()["order"] == ["checks", "status"], "a chapter named twice is kept once"
    assert owner.put(f"{API}/usual-order", json={"order": USUAL}).json() == NONE, "the built-in order is the same as no saved order"
    assert owner.put(f"{API}/usual-order", json={"order": ["status", "insights"]}).json() == NONE, "so is its beginning"
    refused = owner.put(f"{API}/usual-order", json={"order": ["status", "no-such-chapter"]})
    assert refused.status_code == 400 and "chapter" in refused.json()["detail"]
    assert owner.put(f"{API}/usual-order", json={"order": "status"}).status_code == 422
    assert owner.put(f"{API}/usual-order", json={"order": [], "extra": 1}).status_code == 422
    assert owner.put(f"{API}/usual-order", json={"order": ["status"] * 41}).status_code == 422
    assert owner.get(f"{API}/options").json()["usual_order"] == NONE, "a refused save changes nothing"


def test_only_the_owner_or_super_admin_can_save_the_usual_order(owner, staff):
    assert staff.put(f"{API}/usual-order", json={"order": ["checks"]}).status_code == 403
    assert owner.get(f"{API}/options").json()["usual_order"] == NONE


def test_one_companys_usual_order_is_not_another_companys(owner):
    other = login_session("WA2606", "9111102606")
    before = other.get(f"{API}/options").json()["usual_order"]
    assert owner.put(f"{API}/usual-order", json={"order": ["checks"]}).status_code == 200
    assert other.get(f"{API}/options").json()["usual_order"] == before
    assert owner.put(f"{API}/usual-order", json={"order": []}).status_code == 200


def test_a_book_asked_for_in_the_saved_order_is_made_in_it(owner):
    # The builder sends the saved usual order as the book's order; a request with no order keeps the built-in one.
    usual = ["definitions", "checks", "status", "summary"]
    assert owner.put(f"{API}/usual-order", json={"order": usual}).status_code == 200
    saved = owner.get(f"{API}/options").json()["usual_order"]["order"]
    job = book(owner, {"sections": ["status", "summary", "definitions", "checks"], "order": saved})
    assert [entry["key"] for entry in owner.get(f"{API}/jobs/{job['id']}/outline").json()] == usual
    assert job["state"]["order"] == usual
    plain = book(owner, {"sections": ["status", "summary", "definitions", "checks"]})
    assert [entry["key"] for entry in owner.get(f"{API}/jobs/{plain['id']}/outline").json()] == ["status", "summary", "definitions", "checks"]
    assert owner.put(f"{API}/usual-order", json={"order": []}).status_code == 200


def test_the_monthly_book_is_prepared_in_the_saved_usual_order(owner, monkeypatch):
    import asyncio
    from datetime import date

    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parents[1] / ".env")
    from deps import raw_db
    from universal_book import monthly

    usual = ["checks", *[key for key in USUAL if key != "checks"]]
    seen = []

    async def no_book(company_id, month):
        return None

    async def an_owner(company_id):
        return {"company_id": company_id, "id": "monthly", "name": "Automatic monthly book"}

    async def keep(user, state, month):
        seen.append((state, month))
        return {"status": "done"}

    async def no_mail(settings, job):
        return None

    monkeypatch.setattr(monthly.store, "monthly_book", no_book)
    monkeypatch.setattr(monthly.store, "keep_monthly", keep)
    monkeypatch.setattr(monthly.owner_mail, "book_mail", no_mail)
    monkeypatch.setattr(monthly, "owner_of", an_owner)

    async def both():
        row = await raw_db.users.find_one({"phone": "9017532522", "is_owner": True}, {"_id": 0, "company_id": 1})
        settings = {"company_id": row["company_id"]}
        first = await monthly.one(settings, date(2026, 11, 2))
        assert owner.put(f"{API}/usual-order", json={"order": []}).status_code == 200
        second = await monthly.one(settings, date(2026, 11, 2))
        return first, second

    assert owner.put(f"{API}/usual-order", json={"order": usual}).status_code == 200
    assert asyncio.run(both()) == ("already mailed", "already mailed")
    (with_usual, month), (without, _) = seen
    assert with_usual.order == usual and month == "2026-10"
    assert (with_usual.date_from, with_usual.date_to, with_usual.compare, with_usual.sections) == ("2026-04-01", "2026-10-31", "month", [])
    assert without.order == [], "no saved order: the monthly book keeps the built-in order"
