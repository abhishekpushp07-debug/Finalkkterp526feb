"""Phase 3 Labour Register (owner rule: a final Rejected entry counts nowhere; fixed by Edit). A final Rejected register entry stays in
the register (named Rejected) but counts in no total, Bill baaki, contractor report or Subcontract progress and is never put on a bill.
An entry already on a bill is that bill's amount: its final Reject waits ("Final Reject tab tak ruke"); a wrong bill is Rejected itself."""
from fastapi import HTTPException

from rejected_rule import REJECTED

WAIT = ("Is entry ka bill ({bill}) ban chuka hai; entry ki rakam us bill me hai. Final Reject tab tak ruka hai: "
        "galti ho to bill ko Checking me Reject kariye.")


async def guard(user, entry, outcome):
    if outcome == REJECTED and entry.get("bill_id"):
        raise HTTPException(409, WAIT.format(bill=entry.get("bill_no") or "bana"))
