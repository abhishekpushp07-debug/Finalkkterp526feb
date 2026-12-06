"""Lean audit Phase 2 (2026-12-06): Permissions / privacy + Reports numbers, read-only guards.
Permissions: route policy file sane; a person never gets a business GET whose right he lacks (403 before any read);
a site-limited person's party ledger = the Owner's for his sites (salary slips shared with another site stay hidden whole).
Reports: Outstanding (4 doors) = party ledgers; Bill / Payment registers = the counting entries; every catalog report's Excel
and every party ledger's Excel carry the screen's numbers."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "tools", "lean"))


def test_policy_file():
    import perm_static
    assert perm_static.main([]) == 0


def test_rights_refused_before_any_read():
    import perm_rights
    assert perm_rights.main(["FU1750", "PR1212"]) == 0


def test_site_limited_party_money():
    import perm_sites
    assert perm_sites.main(["FU1750", "PR1212"]) == 0


def test_outstanding_equals_ledgers():
    import report_outstanding
    assert report_outstanding.main(["ST7301", "WA2606"]) == 0


def test_registers_equal_entries():
    import report_registers
    assert report_registers.main(["ST7301", "FU1750"]) == 0


def test_excels_carry_screen_numbers():
    import report_excel
    import report_ledger_excel
    assert report_excel.main(["FU1750"]) == 0
    assert report_ledger_excel.main(["FU1750"]) == 0
