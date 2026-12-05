"""Iter 400 helper: one Rejected DEBIT adjustment on a given TEST wallet for the UI check (two review rounds)."""
import sys
from test_rejected_wallet_entries_t2t_iter400 import adjust, review
from auth_session_helper import login_session

wallet = sys.argv[1]
owner = login_session("ST7301", "9111107301")
first, second = login_session("ST7301", "9111107303"), login_session("ST7301", "9111107304")
a = adjust(owner, wallet, "DEBIT", 10)
print("A7", a)
print([r.status_code for r in review([(first, a, "rejected")])])
print([(r.status_code, r.text[:120]) for r in review([(second, a, "rejected")])])
