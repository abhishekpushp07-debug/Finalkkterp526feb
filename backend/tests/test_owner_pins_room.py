"""R-BUG-646: a hidden pin (right gone) is kept only while everything fits in MOST, so a pin whose right comes back is always shown.
Runs only on the throwaway MongoDB of scripts/scratch_mongo.sh (127.0.0.1:27018)."""
import os
import sys
import uuid

import pytest

SCRATCH = os.environ.get("SCRATCH_MONGO_URL", "mongodb://127.0.0.1:27018")
assert SCRATCH.endswith(":27018"), "runs only on the throwaway database"
os.environ["MONGO_URL"], os.environ["DB_NAME"] = SCRATCH, "scratch_owner_pins_full"
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
from owner_app import first50, pins, registry

OWNER = {"id": "p1", "company_id": f"c-{uuid.uuid4()}", "is_owner": True, "permission_keys": []}


@pytest.mark.asyncio(loop_scope="module")
async def test_a_returning_pin_is_never_hidden_behind_eight(monkeypatch: pytest.MonkeyPatch) -> None:
    nine = pins.mine_now(OWNER, sorted({*first50.PHONE}))[:9]
    assert len(nine) == 9
    first, rest = nine[0], nine[1:]
    await pins.save(OWNER, [first, *rest[:6]])                      # 7 pins
    gone = registry.allowed
    monkeypatch.setattr(registry, "allowed", lambda user, spec: spec["id"] != first and gone(user, spec))
    await pins.save(OWNER, rest[:7])                                # 7 seen + the hidden one = 8: kept
    assert await pins.stored(OWNER) == [*rest[:7], first]
    await pins.save(OWNER, rest)                                    # 8 seen: no room, the hidden one goes
    assert await pins.stored(OWNER) == rest
    monkeypatch.setattr(registry, "allowed", gone)                  # right back: what is stored is what is shown
    assert [r["id"] for r in (await pins.pinned(OWNER))["reports"]] == rest
    monkeypatch.setattr(registry, "allowed", lambda user, spec: spec["id"] != rest[0] and gone(user, spec))
    await pins.save(OWNER, [])                                      # R-BUG-657: an empty list clears hidden pins too
    assert await pins.stored(OWNER) == []
    await pins.PINS.update_one({"_id": f"{OWNER['company_id']}:{OWNER['id']}"}, {"$set": {"pins": nine}})   # a list from before the room rule
    assert await pins.stored(OWNER) == nine[:8]
