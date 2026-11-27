"""Audit A50 (first small part): after a restore every list is read back and compared with the backup by content and
money, not only by count. Unit checks on the proof + one real backup -> restore round trip in the empty throwaway
preview company TE2571 ("TEST PIN Co"), where restoring a backup taken a moment ago changes nothing."""
import os
import sys
from datetime import datetime, timezone

import httpx
import pytest

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import backup_service as svc  # noqa: E402
import server  # noqa: E402
from auth import create_access_token  # noqa: E402
from deps import raw_db  # noqa: E402


def test_proof_sees_money_and_content_not_only_count():
    a = [{"id": "1", "amount": 100.0, "at": datetime(2026, 11, 27, 10, 0, tzinfo=timezone.utc)}, {"id": "2", "grand_total": 50}]
    same = [{"id": "2", "grand_total": 50}, {"id": "1", "amount": 100.0, "at": datetime(2026, 11, 27, 10, 0)}]   # order + naive time: same data
    assert svc.proof({"bills": a}, {"bills": same}, ["bills"])["same"]
    changed = [{"id": "1", "amount": 101.0, "at": a[0]["at"]}, {"id": "2", "grand_total": 50}]                 # same count, other money
    out = svc.proof({"bills": a}, {"bills": changed}, ["bills"])
    assert not out["same"] and out["mismatch"] == ["bills"] and out["money_in_backup"] == 150 and out["money_now"] == 151
    relinked = [{"id": "1", "amount": 100.0, "at": a[0]["at"], "bill_id": "x"}, {"id": "2", "grand_total": 50}]   # same count + money, other link
    assert not svc.proof({"bills": a}, {"bills": relinked}, ["bills"])["same"]
    assert svc.proof({"business_commands": a}, {}, ["business_commands"])["same"]   # the restore's own save list is skipped


@pytest.fixture(scope="module")
def owner():
    from tests.inprocess_loop import LOOP

    async def token():
        cid = (await raw_db.companies.find_one({"code": "TE2571"}, {"_id": 0, "id": 1}))["id"]
        u = await raw_db.users.find_one({"company_id": cid, "phone": "9111102571"}, {"_id": 0})
        return {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": cid, "pv": u.get("pin_version", 0)})}
    heads = LOOP.run_until_complete(token())
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=600)
    yield lambda method, path, **kw: LOOP.run_until_complete(client.request(method, "/api/admin/backups" + path, headers=heads, **kw))
    LOOP.run_until_complete(client.aclose())


def test_restore_round_trip_proves_same_data(owner):
    made = owner("POST", "/run", json={})
    assert made.status_code == 200, made.text
    backup_id = made.json()["backup"]["id"]
    r = owner("POST", f"/{backup_id}/restore", json={"confirm_text": "RESTORE"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["check_passed"] and body["mismatch"] == [] and body["lists_checked"] > 0
    assert body["money_in_backup"] == body["money_now"]
