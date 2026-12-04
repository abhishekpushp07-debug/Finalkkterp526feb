"""Dated capacity checks for opening retention; no invented bill is persisted."""
from collections import defaultdict
from fastapi import HTTPException
from deps import db
from financial_report_common import complete
from opening_adapters import supplier_openings
from supplier_settlement import money
from rejected_rule import counting


async def check_opening_timeline(user, ids, proposed, exclude_payment_id):
    documents = await supplier_openings(user, source_ids=ids)
    if not documents:
        return set()
    ids = {doc["id"] for doc in documents}
    cid = user["company_id"]
    payments = await complete("payments", counting({"company_id": cid, "amount": {"$gt": 0}, "allocations.bill_id": {"$in": list(ids)},
        **({"id": {"$ne": exclude_payment_id}} if exclude_payment_id else {})}))
    reversal_ids = [p["reversal_id"] for p in payments if p.get("reversal_id")]
    reversals = {r["id"]: r for r in await complete("payments", {"company_id": cid, "id": {"$in": reversal_ids}})}
    releases = await complete("bill_retention_events", {"company_id": cid, "bill_id": {"$in": list(ids)}})
    timelines = defaultdict(lambda: defaultdict(float))
    for doc in documents:
        timelines[doc["id"]][doc["bill_date"]] = 0
    for r in [*releases, *proposed]:
        if r["bill_id"] in ids:
            timelines[r["bill_id"]][r.get("date") or r["effective_date"]] += r.get("delta", r.get("amount", 0))
    for payment in payments:
        for allocation in payment.get("allocations", []):
            if allocation["bill_id"] not in ids:
                continue
            timelines[allocation["bill_id"]][allocation["allocation_date"]] -= allocation["amount"]
            if payment.get("reversal_id") in reversals:
                timelines[allocation["bill_id"]][reversals[payment["reversal_id"]]["payment_date"]] += allocation["amount"]
    for timeline in timelines.values():
        running = 0
        for when in sorted(timeline):
            running = money(running + timeline[when])
            if running < 0:
                raise HTTPException(409, "Opening retention allocation precedes available release; later releases cannot fund it")
    return ids