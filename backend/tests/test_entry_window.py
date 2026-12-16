"""Owner 2026-12-16 ("72 ghante"): a one-day entry is today or one of the 3 days before (India time); the Owner / Super Admin any day.
Unit checks of entry_window.py, then the real save door on the throwaway MongoDB of scripts/scratch_mongo.sh (127.0.0.1:27018) only."""
import os
import sys
import uuid
from datetime import timedelta

import pytest

SCRATCH = os.environ.get("SCRATCH_MONGO_URL", "mongodb://127.0.0.1:27018")
assert SCRATCH.endswith(":27018"), "runs only on the throwaway database"
os.environ["MONGO_URL"], os.environ["DB_NAME"] = SCRATCH, "scratch_entry_window"
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import httpx  # noqa: E402

import entry_window as W  # noqa: E402
import server  # noqa: E402
from deps import raw_db  # noqa: E402

ADMIN, OWNER, SUPER = {"is_admin": True}, {"is_owner": True}, {"is_super_admin": True}
DAY = lambda n: (W.today() - timedelta(days=n)).isoformat()  # noqa: E731
CHALLAN = ("POST", "/api/challans")
EDIT = ("PUT", "/api/challans/{challan_id}")


def test_window_and_words() -> None:
    assert W.window(ADMIN) == {"today": DAY(0), "earliest": DAY(3), "days": 3, "unlimited": False}
    assert W.window(OWNER)["earliest"] is None and W.window(SUPER)["unlimited"]
    text = W.refusal().detail
    assert text.startswith("Sirf aaj aur pichhle 3 din (") and text.endswith("ki entry ho sakti hai. Isse purani entry Owner kar sakte hain.")


def test_new_entry_days() -> None:
    for n in (0, 1, 2, 3, -2):   # today, the 3 days before, and a future day (its own rules)
        W.check_new(ADMIN, *CHALLAN, {"req": {"challan_date": DAY(n)}})
    with pytest.raises(Exception) as refused:
        W.check_new(ADMIN, *CHALLAN, {"req": {"challan_date": DAY(4) + "T10:00:00"}})
    assert refused.value.status_code == 400
    W.check_new(OWNER, *CHALLAN, {"req": {"challan_date": DAY(400)}})
    W.check_new(SUPER, *CHALLAN, {"req": {"challan_date": DAY(400)}})
    W.check_new(ADMIN, "POST", "/api/fd-bg/fd", {"req": {"start_date": DAY(400)}})   # not an entry day: setup / terms
    W.check_new(ADMIN, "POST", "/api/payments", {"req": {"payment_date": DAY(1), "expected_return_date": DAY(90)}})


def test_edit_only_a_moved_day() -> None:
    old = [{"collection": "challans", "before": {"id": "c1", "challan_date": DAY(20), "created_at": DAY(19) + "T09:00:00+00:00"}}]
    W.check_changed(ADMIN, *EDIT, {"req": {"challan_date": DAY(20)}}, old)   # an old entry edited, its day kept
    W.check_changed(ADMIN, *EDIT, {"req": {"challan_date": DAY(2)}}, old)    # moved into the window
    for moved in (DAY(19), DAY(5)):
        with pytest.raises(Exception):
            W.check_changed(ADMIN, *EDIT, {"req": {"challan_date": moved}}, old)
    W.check_changed(OWNER, *EDIT, {"req": {"challan_date": DAY(300)}}, old)
    other = [{"collection": "loan_payments", "before": {"id": "p1", "payment_date": DAY(30), "created_at": DAY(40)}}]
    W.check_changed(ADMIN, "PUT", "/api/loans-v2/{loan_id}/payments/{payment_id}", {"req": {"date": DAY(30)}}, other)   # day saved under its own name
    with pytest.raises(Exception):
        W.check_changed(ADMIN, "PUT", "/api/loans-v2/{loan_id}/payments/{payment_id}", {"req": {"date": DAY(40)}}, other)


async def company() -> tuple[dict, dict]:
    from auth import create_access_token
    cid, now, heads = str(uuid.uuid4()), "2026-11-01T00:00:00+00:00", []
    await raw_db.companies.insert_one({"id": cid, "name": "TEST entry window", "code": f"TW{uuid.uuid4().hex[:4]}", "created_at": now})
    for who in ({"is_owner": True}, {"is_admin": True}):
        uid = str(uuid.uuid4())
        await raw_db.users.insert_one({"id": uid, "company_id": cid, "phone": "9000000001", "name": "TEST person", "status": "approved",
                                       "assigned_site_ids": [], "created_at": now, "rbac_version": 2, **who})
        await raw_db.user_has_direct_permissions.insert_one({"company_id": cid, "user_id": uid, "permission_keys": ["operations.challan.create"]})
        heads.append({"Authorization": f"Bearer {create_access_token({'user_id': uid, 'company_id': cid, 'pv': 0})}"})
    return heads[0], heads[1]


@pytest.mark.asyncio(loop_scope="module")
async def test_the_save_door() -> None:
    owner, admin = await company()
    body = lambda n: {"site_id": "none", "party_id": "none", "challan_no": "T1", "challan_date": DAY(n), "items": []}  # noqa: E731
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=120) as c:
        assert (await c.get("/api/auth/entry-window", headers=admin)).json()["earliest"] == DAY(3)
        assert (await c.get("/api/auth/entry-window", headers=owner)).json()["earliest"] is None
        r = await c.post("/api/challans", headers=admin, json=body(4))
        assert r.status_code == 400 and r.json()["detail"].startswith("Sirf aaj aur pichhle 3 din"), r.text
        for head, n in ((admin, 3), (owner, 60)):   # inside the window / the Owner: the save's own checks answer, not the window
            r = await c.post("/api/challans", headers=head, json=body(n))
            assert "Sirf aaj aur pichhle" not in r.text, r.text
