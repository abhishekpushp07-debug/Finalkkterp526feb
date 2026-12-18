"""5.6 Report Pin: at most 8, only phone reports the person may open, order kept, and a pin whose right is gone is hidden (not deleted) and comes
back with the right. Runs only on the throwaway MongoDB of scripts/scratch_mongo.sh (127.0.0.1:27018)."""
import os
import sys
import uuid

import pytest

SCRATCH = os.environ.get("SCRATCH_MONGO_URL", "mongodb://127.0.0.1:27018")
assert SCRATCH.endswith(":27018"), "runs only on the throwaway database"
os.environ["MONGO_URL"], os.environ["DB_NAME"] = SCRATCH, "scratch_owner_pins"
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
from fastapi import HTTPException

from owner_app import pins, registry

OWNER = {"id": "p1", "company_id": f"c-{uuid.uuid4()}", "is_owner": True, "permission_keys": []}


@pytest.mark.asyncio(loop_scope="module")
async def test_pins_keep_order_limit_and_hidden_ones(monkeypatch: pytest.MonkeyPatch) -> None:
    got = await pins.save(OWNER, ["category-kharch", "full.operations.audit-trail", "category-kharch"])
    assert [r["id"] for r in got["reports"]] == ["category-kharch", "full.operations.audit-trail"] and got["most"] == 8
    for bad in (["no-such"], [f"x{i}" for i in range(9)], "category-kharch"):
        with pytest.raises(HTTPException) as said:
            await pins.save(OWNER, bad)
        assert said.value.status_code == 400
    gone = registry.allowed
    monkeypatch.setattr(registry, "allowed", lambda user, spec: spec["id"] != "category-kharch" and gone(user, spec))   # the right went
    assert [r["id"] for r in (await pins.pinned(OWNER))["reports"]] == ["full.operations.audit-trail"]
    with pytest.raises(HTTPException) as said:   # W-53: a phone report without the right = 403
        await pins.save(OWNER, ["category-kharch"])
    assert said.value.status_code == 403
    await pins.save(OWNER, ["full.operations.audit-trail"])   # the app saves what it sees
    assert await pins.stored(OWNER) == ["full.operations.audit-trail", "category-kharch"]   # the hidden pin is kept
    monkeypatch.setattr(registry, "allowed", gone)   # the right is back: the pin shows again
    assert [r["id"] for r in (await pins.pinned(OWNER))["reports"]] == ["full.operations.audit-trail", "category-kharch"]
