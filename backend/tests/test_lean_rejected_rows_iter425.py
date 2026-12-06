"""Lean guard (2026-12-06, read-only): the entries behind each Loans / P2 / FD / BG Rejected pill = the pill's count, newest
first, only that company's final Rejected entries of the 30-day window, only the person's sites; no pill -> 404."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools", "lean"))


def test_pill_rows_match_the_pills():
    import rejected_rows
    assert rejected_rows.main(["ST7301", "FU1750"]) == 0
