"""Payment-TDS tests: cancel (reverse, never delete) the TEST payments a run made, so ST7301's supplier totals stay as they were."""
from deps import raw_db


def cancel_run(loop, call, cid, party, tag, today):
    async def left():
        return await raw_db.payments.find({"company_id": cid, "party_id": party, "remarks": {"$regex": f"^TEST P(1[5-9]|2[0-9]) .*{tag}"}, "amount": {"$gt": 0},
                                           "status": {"$ne": "reversed"}, "is_deleted": {"$ne": True}}, {"_id": 0, "id": 1}).to_list(1000)
    for p in loop.run_until_complete(left()):
        r = call("POST", f"/payments/{p['id']}/reverse", json={"reversal_date": today, "reason": f"TEST cleanup: cancel run {tag}"})
        if r.status_code != 200:
            print("cleanup could not cancel", p["id"], r.status_code, r.text[:120])
