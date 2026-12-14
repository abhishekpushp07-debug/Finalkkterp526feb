"""Owner 2026-12-14 line check: which lines are checked (1st, every 3rd, last) and how one box is compared (in-memory only)."""
from owner_app.rowcheck import first_different, footer_lines, places, same_box


def test_places_are_first_every_third_and_last() -> None:
    assert places(0) == []
    assert places(1) == [0]
    assert places(2) == [0, 1]
    assert places(10) == [0, 3, 6, 9]
    assert places(11) == [0, 3, 6, 9, 10]


def test_same_box_money_written_numbers_words_and_empty() -> None:
    assert same_box(5000.0, 5000) and not same_box(3000.0, 5000)
    assert same_box("₹1,23,456.50", 123456.5) and not same_box("₹1,23,456.50", 123456.6)
    assert same_box("12.50%", 12.5) and same_box("1,234.5 bag", 1234.5) and same_box("-₹5,000", -5000)
    assert same_box("In Transit", "in_transit") and same_box("2nd opinion", "flagged") and not same_box("Checked", "rejected")
    assert same_box("—", None) and same_box("Not available", None) and not same_box(10, None)
    assert same_box("Yes", True) and same_box("No", False)


def test_one_line_names_its_first_different_box() -> None:
    cols = [{"key": "party", "label": "Party"}, {"key": "amount", "label": "Amount"}]
    assert first_different({"party": "Ramesh", "amount": 5000}, {"party": "Ramesh", "amount": 5000}, {}, cols) is None
    assert first_different({"party": "Ramesh", "amount": 3000}, {"party": "Ramesh", "amount": 5000}, {}, cols).startswith("Amount")
    assert first_different(None, {"party": "Ramesh"}, {}, cols) == "line missing on the phone"


def test_footer_total_against_website_lines_added() -> None:
    block = {"name": "entries", "title": "Entries (2)", "columns": [{"key": "amount", "kind": "money2"}], "total": {"label": "Total", "amount": 8000}}
    rows = [{"amount": 5000}, {"amount": 3000}]
    assert [x["ok"] for x in footer_lines(block, rows, None, {})] == [True]
    assert [x["ok"] for x in footer_lines({**block, "total": {"amount": 8001}}, rows, None, {})] == [False]
