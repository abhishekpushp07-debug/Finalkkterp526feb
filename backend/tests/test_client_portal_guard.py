"""Client Portal guard (owner plan 2026-12-03): the page a client gets, looked at before it goes. No server needed."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from client_portal import guard, ready  # noqa: E402

LENS = guard.Lens(own_sites=["s1"], outside=[{"id": "11111111-2222-3333-4444-555555555555", "name": "Mahal Road Site"}],
                  staff=["Ravi Kumar", "Pooja"], opened={"current-status.entries"})


def table(title, rows, cols=("site", "amount")):
    return {"type": "table", "title": title, "columns": [{"key": c, "label": c} for c in cols], "rows": rows}


def test_other_staff_and_pii():
    page, leaks = guard.scrub({"blocks": [{"type": "note", "text": "Paid by Ravi Kumar from Pooja wallet, ph 9876543210, PAN ABCDE1234F"}]}, LENS)
    text = page["blocks"][0]["text"]
    assert not leaks and "Ravi" not in text and "Pooja" not in text and text.count("Other staff") == 2
    assert "9876543210" not in text and "ABCDE1234F" not in text


def test_outside_site_is_a_leak_except_in_a_transfer_line():
    _, leaks = guard.scrub({"blocks": [table("Expenses", [{"site": "Mahal Road Site", "amount": 5}])]}, LENS)
    assert leaks
    page, leaks = guard.scrub({"blocks": [table("Site transfer · har site ke saath", [{"site": "Mahal Road Site", "amount": 5}])]}, LENS)
    assert not leaks and page["blocks"][0]["rows"][0]["site"] == "Mahal Road Site"
    _, leaks = guard.scrub({"blocks": [{"type": "note", "text": "id 11111111-2222-3333-4444-555555555555"}]}, LENS)
    assert leaks


def test_hidden_columns_and_links():
    blk = table("Entries", [{"site": "x", "amount": 1, "remarks": "inside", "checked_by": "Iqbal",
                             "_open": {"report": "bank-book", "params": {}}}], cols=("site", "amount", "remarks", "checked_by"))
    page, _ = guard.scrub({"blocks": [blk]}, LENS)
    out = page["blocks"][0]
    assert [c["key"] for c in out["columns"]] == ["site", "amount"]
    assert "remarks" not in out["rows"][0] and "_open" not in out["rows"][0]   # a level the client may not open is cut


def test_client_shape_only_takes_away():
    sec = {"blocks": [{"type": "tiles", "items": [{"label": "Opening (wallets)", "value": 9}, {"label": "Cash aaya", "value": 5}]},
                      {"type": "table", "title": "Wallet-wise", "columns": [], "rows": []}]}
    out = ready.shape("cash-day-book", sec)
    assert [t["label"] for t in out["blocks"][0]["items"]] == ["Cash aaya"] and len(out["blocks"]) == 1
    assert all(not k.endswith(ready.WRITE) or k in ready.MONEY_VIEW for k in ready.rights(list(ready.READY), True))
