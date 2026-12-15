"""A view never makes a company's system masters; sign-up and the company's first save do (R-BUG-470 + read-only GETs).
In-process app on the throwaway MongoDB of scripts/scratch_mongo.sh (127.0.0.1:27018) only, never the preview or live database."""
import os
import sys
import uuid

import pytest

SCRATCH = os.environ.get("SCRATCH_MONGO_URL", "mongodb://127.0.0.1:27018")
assert SCRATCH.endswith(":27018"), "runs only on the throwaway database"
os.environ["MONGO_URL"], os.environ["DB_NAME"] = SCRATCH, "scratch_view_masters"
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import httpx  # noqa: E402

import server  # noqa: E402
from deps import raw_db  # noqa: E402

MASTERS = ("party_types", "bill_types", "payment_types", "bg_purposes", "expense_categories", "checking_settings", "roles")
VIEWS = ("/api/party-types", "/api/bill-types", "/api/payment-types", "/api/masters/bg-purposes", "/api/masters/expense-categories",
         "/api/tax-office?head=gst", "/api/checking/pending?light=true", "/api/access-control/roles")


async def counts(cid: str) -> dict[str, int]:
    out = {k: await raw_db[k].count_documents({"company_id": cid}) for k in MASTERS}
    out["tax_offices"] = await raw_db.parties.count_documents({"company_id": cid, "party_type": "tax_office"})
    return out


async def old_company() -> tuple[str, dict]:
    """A company as the older ones are: an owner, none of the system masters made yet (written straight into the throwaway database)."""
    from auth import create_access_token
    cid, uid, now = str(uuid.uuid4()), str(uuid.uuid4()), "2026-11-01T00:00:00+00:00"
    await raw_db.companies.insert_one({"id": cid, "name": "TEST old company", "code": f"TO{uuid.uuid4().hex[:4]}", "created_at": now})
    await raw_db.users.insert_one({"id": uid, "company_id": cid, "phone": "9000000000", "name": "TEST old owner", "status": "approved",
                                   "is_owner": True, "assigned_site_ids": [], "created_at": now})
    return cid, {"Authorization": f"Bearer {create_access_token({'user_id': uid, 'company_id': cid, 'pv': 0})}"}


@pytest.mark.asyncio(loop_scope="module")
async def test_view_never_makes_masters_first_save_does() -> None:
    tag = uuid.uuid4().hex[:4]
    digits = str(1000 + int(tag, 16) % 9000)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app, client=(f"10.9.{int(tag[:2], 16)}.{int(tag[2:], 16)}", 1)),
                                 base_url="http://t", timeout=120) as c:
        r = await c.post("/api/auth/signup/company", json={"company_name": f"Test View {tag}", "phone": f"98{digits}{digits}"[:10],
                                                            "owner_name": "TEST owner", "owner_digits_4": digits, "pin": "4643", "confirm_pin": "4643"})
        assert r.status_code == 200, r.text
        head = {"Authorization": f"Bearer {r.json()['token']}"}
        cid = (await raw_db.users.find_one({"id": r.json()["user"]["id"]}))["company_id"]
        made = await counts(cid)
        assert all(made.values()) and made["tax_offices"] == 2, f"sign-up makes every system master: {made}"
        cid, head = await old_company()
        for path in VIEWS:
            assert (await c.get(path, headers=head)).status_code in (200, 403), path
        assert not any((await counts(cid)).values()), f"a view made a master: {await counts(cid)}"
        shown = (await c.get("/api/payment-types", headers=head)).json()["payment_types"]   # R-BUG-476: the form still gets the defaults
        assert {t["code"] for t in shown} >= {"supplier_payment", "subcontractor_payment", "labour_payment"} and not await raw_db.payment_types.count_documents({"company_id": cid})
        r = await c.post("/api/export/report", headers=head, json={"report_name": "TEST", "data": {"data": [{"a": 1}]}, "format": "csv"})
        assert r.status_code == 200 and not any((await counts(cid)).values()), f"an export (POST) made a master: {await counts(cid)}"   # R-BUG-474
        r = await c.post("/api/party-types", headers=head, json={"code": f"test_{tag}", "label": f"TEST type {tag}"})
        assert r.status_code in (200, 201), r.text
        again = await counts(cid)
        assert all(again.values()) and again["tax_offices"] == 2, f"the first save makes them: {again}"


@pytest.mark.asyncio(loop_scope="module")
async def test_masters_go_with_the_first_save_and_back_with_its_undo() -> None:
    """R-BUG-477/483/475: made inside the first allowed save (journaled), undone if that save fails; sign-up gets every default payment type."""
    cid, head = await old_company()
    own = {"id": str(uuid.uuid4()), "company_id": cid, "name": "Payment", "status": "active", "show_in_daily_kharch": True, "show_in_wallet": True}
    await raw_db.expense_categories.insert_one(dict(own))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=120) as c:
        bad = await c.post("/api/party-types", headers=head, json={"code": "x" * 60, "label": "TEST too long"})
        assert bad.status_code == 400, bad.text
        left = await counts(cid)
        assert left["expense_categories"] == 1 and not any(v for k, v in left.items() if k != "expense_categories"), f"an undone save leaves no master: {left}"
        mine = await raw_db.expense_categories.find_one({"id": own["id"]}, {"_id": 0})
        assert mine == own, f"the owner's own Payment head is back as it was: {mine}"
        good = await c.post("/api/party-types", headers=head, json={"code": f"test_{uuid.uuid4().hex[:4]}", "label": "TEST type"})
        assert good.status_code in (200, 201), good.text
        made = await counts(cid)
        assert all(made.values()) and made["tax_offices"] == 2, made
        save = await raw_db.business_commands.find_one({"company_id": cid, "state": "succeeded"}, {"preimages": 1})
        assert {"expense_categories", "roles", "party_types", "payment_types"} <= {p["collection"] for p in save["preimages"]}, "journaled with the save"
    from company_masters import make
    fresh = str(uuid.uuid4())
    await make(fresh, False)
    codes = {t["code"] async for t in raw_db.payment_types.find({"company_id": fresh}, {"code": 1})}
    assert {"supplier_payment", "subcontractor_payment", "labour_payment", "staff_salary", "staff_advance", "loan_repayment"} <= codes, codes
