"""Lean audit trial 1 (2026-12-06): final Rejected counts nowhere; Pending (Unchecked) and 2nd Opinion count.
- Profit by site, fast all-sites path = one-site path, figure by figure (it once added a final Rejected govt receipt's gross amount:
  S1 Site on 29 Nov 2026 showed 18,200 = 8,200 counted + 10,000 of REC00026, Rejected).
- Every party touched by a final Rejected bill / payment: ledger rows + ledger Excel leave it out, keep every counting entry;
  Site parties balance = minus ledger closing; the Bills / Payments list still shows it as rejected.
- The plain payments CSV export keeps the Rejected row and says so ("Checking" column)."""
import asyncio
import os
import sys

from dotenv import load_dotenv

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tools", "lean"))
sys.path.insert(0, "/app/backend")
load_dotenv("/app/backend/.env")
from auth_session_helper import login_session

API = "http://localhost:8001/api"
LOOP = asyncio.new_event_loop()   # one loop for the module: the database client stays on the loop it first used


def test_profit_fast_path_equals_one_site_path():
    import same_profit_paths
    for period in (("2026-11-29", "2026-11-29"), ("2026-11-28", "2026-11-28"), ()):
        assert LOOP.run_until_complete(same_profit_paths.main("ST7301", *period)) == 0, period


def test_site_profit_leaves_out_the_rejected_receipt():
    s = login_session("ST7301", "9111107301")
    day = {"from_date": "2026-11-29", "to_date": "2026-11-29"}
    rows = s.get(f"{API}/reports/site-profit", params=day, timeout=120).json()
    rows = rows.get("sites", rows) if isinstance(rows, dict) else rows
    s1 = next(r for r in rows if r.get("site_name") == "S1 Site")
    assert s1["gross_receipts"] == 8200.0   # REC00026 (10,000, final Rejected) left out


def test_every_rejected_party_ledger_export_balance_and_list():
    import trial_rejected
    assert trial_rejected.main([]) == 0
