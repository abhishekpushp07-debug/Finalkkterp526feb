"""Plan 10 Dec round 2, small pockets. ST7301 test data: one royalty refund reversed (nothing deleted).
1 reversing a royalty refund keeps its part and hits the same Tally ledger (R-BUG-195);
2 the receipt detail carries the server's own 'Other' parts, Time Extension switch off included (R-BUG-207);
3 a CA secret link sees only its shared sites' overdue jama, and the portal route exists (R-BUG-198)."""
import asyncio
import os
import sys
import uuid

sys.path.insert(0, "/app/backend/tests/loadtest")
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import maker_peek  # noqa: E402

db = maker_peek.sync
import httpx  # noqa: E402
from auth import create_access_token  # noqa: E402
from server import app  # noqa: E402


async def main():
    out = {}
    c = db.companies.find_one({"code": "ST7301"})
    u = db.users.find_one({"company_id": c["id"], "is_owner": True})
    h = {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": c["id"], "pv": u.get("pin_version", 0)})}
    undone = set(db.govt_receipt_events.distinct("reverses_event_id", {"company_id": c["id"]}))
    ev = next(e for e in db.govt_receipt_events.find({"company_id": c["id"], "other_part": "royalty", "kind": "collection"}).sort("created_at", -1) if e["id"] not in undone)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t", timeout=60) as cl:
        r = await cl.post(f"/api/govt-receipts/{ev['receipt_id']}/events/{ev['id']}/reverse",
                          json={"date": ev.get("event_date") or ev.get("date") or "2026-12-08", "reason": "Round 2 test: galat wapsi", "reference": f"RV-{uuid.uuid4().hex[:5]}"},
                          headers={**h, "Idempotency-Key": str(uuid.uuid4())})
        rec = (await cl.get(f"/api/govt-receipts/{ev['receipt_id']}", headers=h)).json()["receipt"]
        os.environ["FLAG_HELD_TIME_EXTENSION_V1"] = "DISABLED"
        held = {**rec, "time_extension_basis": "held", "time_extension_charge": 200}
        from receipt_service import other_parts
        off = other_parts(held)
        del os.environ["FLAG_HELD_TIME_EXTENSION_V1"]
    back = db.govt_receipt_events.find_one({"company_id": c["id"], "reverses_event_id": ev["id"]}, {"_id": 0, "id": 1, "other_part": 1})
    m = await maker_peek.maker(start="2026-11-01", end="2026-12-10")
    mirror = back and db.govt_receipts.find_one({"company_id": c["id"], "source_event_id": back["id"]}, {"id": 1})
    v = next((x for x in m.vouchers if mirror and x["entry_id"] == mirror["id"]), None)
    out["1 reversal keeps the part + same Tally ledger"] = (r.status_code, back and back.get("other_part"), v and sorted(m.ledgers[k]["name"] for k, _ in v["pairs"]),
                                                          str(r.json().get("detail", ""))[:80] if r.status_code != 200 else "")
    out["2 detail carries the server's parts; switch off = held charge counts as penalty"] = (rec.get("other_parts"), off.get("penalty"))
    from ca_book import lens
    from deposit_return import overdue
    every = await overdue((await maker_peek.maker(start="2026-12-01", end="2026-12-01")).user)
    sites = sorted({x["site_id"] for x in every["rows"]})
    guest = lens.guest({"id": "t", "company_id": c["id"], "label": "CA", "date_from": "2026-04-01", "date_to": "2026-12-31", "site_ids": sites[:1], "download": False})
    seen = await overdue(guest)
    paths = {getattr(rt, "path", "") for rt in app.routes}
    out["3 CA link: only shared sites; portal route exists"] = (every["count"], seen["count"], {x["site_id"] for x in seen["rows"]} <= set(sites[:1]),
                                                               "/api/ca-portal/overdue-jama" in paths)
    return out


if __name__ == "__main__":
    for k, v in asyncio.run(main()).items():
        print(k, v)
