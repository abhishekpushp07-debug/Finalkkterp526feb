"""Phase 3 salary slip fixture (ST7301, TEST data): final Reject (Step Checker, then Step Checker Two) of S1 'TEST S1 Plain 29114109'
2026-10 (20,000, plain) and S2 'TEST S1 Fixed 29114109' 2026-10 (31,500, with a Salary TDS line). Writes /app/test_reports/salrj/slips.json. Run once."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))
from auth_session_helper import login_session  # noqa: E402
from rj_fixture import decide  # noqa: E402

OUT = "/app/test_reports/salrj/slips.json"
if os.path.exists(OUT):
    sys.exit(f"{OUT} exists: fixture already made")
fx = {"S1": "0d2d662f-9123-4d45-ad7d-d54c19ae8fc0", "S2": "cb783d82-f697-460d-87a3-47f40a8ceb0c"}
json.dump(fx, open(OUT, "w"), indent=1)
picks = [("salary_slips", fx["S1"]), ("salary_slips", fx["S2"])]
first, second = login_session("ST7301", "9111107303"), login_session("ST7301", "9111107304")
decide(first, picks, "first reject")
decide(second, picks, "second opinion, final")
print(json.dumps(fx, indent=1))
