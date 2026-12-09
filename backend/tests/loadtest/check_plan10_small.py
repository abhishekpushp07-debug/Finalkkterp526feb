"""Plan 10 Dec, small pockets (ST7301 test data: one govt receipt with royalty + penalty + rest in 'Other', its refunds; one RA GST card save).
1 'Other' with several parts: a refund without the part is refused, a chosen part is saved and the Tally ledger follows it;
2 a single-part 'Other' picks itself; 3 the RA GST card saves its way + % (the edit form reopens at that %);
4 a CA secret link sees only the shared sites' overdue jama; 5 a site CA's Milaan counts the site's FD principal loss."""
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

DAY = "2026-12-08"


async def main():
    out = {}
    c = db.companies.find_one({"code": "ST7301"})
    u = db.users.find_one({"company_id": c["id"], "is_owner": True})
    h = {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": c["id"], "pv": u.get("pin_version", 0)})}
    site = db.sites.find_one({"company_id": c["id"], "status": {"$ne": "inactive"}}, {"id": 1})["id"]
    bank = db.bank_accounts.find_one({"company_id": c["id"], "status": "active"}, {"id": 1})["id"]
    key = lambda: {**h, "Idempotency-Key": str(uuid.uuid4())}  # noqa: E731
    ref = f"PK-{uuid.uuid4().hex[:6]}"
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t", timeout=60) as cl:
        many = {"receipt_date": DAY, "site_id": site, "gross_amount": 10000, "tds_deduction": 0, "gst_deduction": 0, "retention_deduction": 0,
                "other_deduction": 900, "seigniorage_fee": 300, "time_extension_charge": 200, "time_extension_basis": "penalty", "net_amount": 9100,
                "payment_mode": "neft", "cheque_no": ref, "bank_account_id": bank, "remarks": "Other parts test"}
        r = await cl.post("/api/govt-receipts", json=many, headers=key())
        rec = r.json()["receipt"]
        one = {**many, "other_deduction": 300, "time_extension_charge": 0, "net_amount": 9700, "cheque_no": ref + "b"}
        rec1 = (await cl.post("/api/govt-receipts", json=one, headers=key())).json()["receipt"]
        checker_doc = db.users.find_one({"company_id": c["id"], "phone": "9111107303"})
        checker = {"Authorization": "Bearer " + create_access_token({"user_id": checker_doc["id"], "company_id": c["id"], "pv": checker_doc.get("pin_version", 0)})}
        for x in (rec, rec1):   # Checking first (a settlement needs a verified receipt)
            await cl.post(f"/api/checking/govt_receipts/{x['id']}/open", json={"page_session_id": "p10s"}, headers=checker)
        await asyncio.sleep(31)
        for x in (rec, rec1):
            await cl.post(f"/api/checking/govt_receipts/{x['id']}/verify", json={"checked_status": "checked", "checkbox_confirmed": True},
                          headers={**checker, "Idempotency-Key": str(uuid.uuid4())})
        body = lambda part=None, amount=100, s=ref: {"date": DAY, "reason": "Refund part test", "reference": f"{s}-{uuid.uuid4().hex[:4]}", "component": "other",  # noqa: E731
                                                       "kind": "collection", "amount": amount, "bank_account_id": bank, **({"other_part": part} if part else {})}
        no = await cl.post(f"/api/govt-receipts/{rec['id']}/settlements", json=body(), headers=key())
        yes = await cl.post(f"/api/govt-receipts/{rec['id']}/settlements", json=body("royalty", 300), headers=key())
        big = await cl.post(f"/api/govt-receipts/{rec['id']}/settlements", json=body("penalty", 250), headers=key())
        auto = await cl.post(f"/api/govt-receipts/{rec1['id']}/settlements", json=body(None, 100, ref + "b"), headers=key())
        card = await cl.put(f"/api/govt-receipts/{rec['id']}/ra-bill-gst", json={"ra_bill_gst": 1525.42, "ra_gst_rate": 18}, headers=key())
        after = (await cl.get(f"/api/govt-receipts/{rec['id']}", headers=h)).json()["receipt"]
    ev = db.govt_receipt_events.find_one({"company_id": c["id"], "receipt_id": rec["id"], "other_part": "royalty"})
    m = await maker_peek.maker(start=DAY, end=DAY)
    mirror = ev and db.govt_receipts.find_one({"company_id": c["id"], "source_event_id": ev["id"]}, {"id": 1})
    v = next((x for x in m.vouchers if mirror and x["entry_id"] == mirror["id"]), None)
    out["1 several parts: no part = refused; chosen part saved + its Tally ledger; more than the part = refused"] = (
        no.status_code, yes.status_code, bool(ev), v and [m.ledgers[k]["name"] for k, _ in v["pairs"]], big.status_code)
    ev1 = db.govt_receipt_events.find_one({"company_id": c["id"], "receipt_id": rec1["id"]})
    out["2 single part picks itself"] = (auto.status_code, ev1 and ev1.get("other_part"))
    out["answers"] = [str(x.json().get("detail"))[:90] for x in (no, yes, big, auto)]
    out["3 RA GST card keeps way + %"] = (card.status_code, after.get("ra_bill_gst"), after.get("ra_gst_mode"), after.get("ra_gst_rate"))
    from deposit_return import overdue
    from deps import get_current_user
    from fastapi.security import HTTPAuthorizationCredentials
    user = await get_current_user(HTTPAuthorizationCredentials(scheme="Bearer", credentials=h["Authorization"][7:]))
    two = list(db.sites.find({"company_id": c["id"], "status": {"$ne": "inactive"}}, {"id": 1}).limit(2))
    pay = db.payments.find_one({"company_id": c["id"], "payment_purpose": "deposit", "deposit_kind": "emd"})
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t", timeout=60) as cl:
        made = []
        for s in two:   # one overdue EMD on each of two sites
            r = await cl.post("/api/payments", json={"payment_date": "2026-11-02", "payment_type": "supplier", "site_id": s["id"], "party_id": pay["party_id"],
                                                     "party_type": pay["party_type"], "bank_account_id": bank, "amount": 55, "reference_no": f"EMD-OVD-{uuid.uuid4().hex[:5]}",
                                                     "remarks": "Overdue CA link test", "payment_purpose": "deposit", "deposit_kind": "emd",
                                                     "expected_return_date": "2026-11-20"}, headers=key())
            made.append(r.status_code)
    out["4a two overdue EMD saved"] = made
    every = await overdue(user)
    sites = sorted({r["site_id"] for r in every["rows"]})
    if sites:
        guest = {**user, "ca_lens": {"date_from": "2025-04-01", "date_to": "2026-12-31", "site_ids": [sites[0]]}}
        seen = await overdue(guest)
        out["4 CA link: only shared sites' overdue jama"] = (every["count"], seen["count"], {r["site_id"] for r in seen["rows"]} <= {sites[0]})
    from ca_book import tally_match
    data = {"site_table": [{"site_id": "s1", "total_expense": 1000, "status_value": -200}], "profit_components": {"fd_loss": 75},
            "kpis": [{"drilldown_type": "profit_net", "value": 0, "details": {"extra_sections": [{"rows": []}]}}, {"drilldown_type": "cost_total_expense", "value": 0}]}
    biz = tally_match.site_business(data, {"s1"})
    out["5 site CA Milaan: site FD loss counted, company-level line"] = (biz["kharcha"], biz["profit"], biz["fd_loss"], bool(biz["company_level"]))
    return out


if __name__ == "__main__":
    for k, v in asyncio.run(main()).items():
        print(k, v)
