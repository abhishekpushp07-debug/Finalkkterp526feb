"""NC-19 (App Agent list, 19 Dec 2026): two staff who share a phone are two Individuals; the same name + phone is the same one. Throwaway MongoDB only."""
import os
import sys

import httpx
import pytest

SCRATCH = os.environ.get("SCRATCH_MONGO_URL", "mongodb://127.0.0.1:27018")
assert SCRATCH.endswith(":27018"), "runs only on the throwaway database"
os.environ["MONGO_URL"], os.environ["DB_NAME"] = SCRATCH, "scratch_account_close"
sys.path[:0] = ["/app/backend", "/app/backend/tests"]
os.chdir("/app/backend")
from test_account_close import company, head

import server


@pytest.mark.asyncio(loop_scope="module")
async def test_staff_sharing_a_phone_get_their_own_individual() -> None:
    cid, _, owner, _, _ = await company()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=120) as c:
        async def add(name: str) -> str:
            r = await c.post("/api/salary-v2/staff", headers=head(cid, owner), json={"name": name, "phone": "098765 43210", "base_salary": 1000})
            assert r.status_code == 200, r.text
            return (r.json().get("staff") or r.json())["masters_party_id"]
        first, second, again = await add("TEST Ram"), await add("TEST Shyam"), await add("TEST Ram")
    assert first != second and first == again
