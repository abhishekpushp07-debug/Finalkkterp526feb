"""Phase 2 A3 (WA2606): a phone save's app-values fingerprint is written with the website command itself (same step), so a retry after a
server stop between the save and any later step still finds it. Only the owner app's own in-server call may set it."""
import asyncio
import hashlib
import sys
import uuid

import probe

sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv  # noqa: E402

load_dotenv("/app/backend/.env")

db = probe.db
BAD = []
C = "WA2606"
D = "/api/owner-app/v1"
cid = db.companies.find_one({"code": C})["id"]
owner = db.users.find_one({"company_id": cid, "is_owner": True}, {"_id": 0})


def ok(cond, label):
    print("PASS" if cond else "FAIL", label)
    cond or BAD.append(label)


async def in_server():
    """The command step alone (no phone code after it): the fingerprint is on the command as soon as the save is done."""
    from business_commands.context import request_context
    from business_commands.service import command_handler
    from deps import raw_db
    from owner_app.phone import INNER

    async def nothing(user):
        return {"done": True}
    out = {}
    for name, mark in (("app", INNER), ("outside", "not-the-mark")):
        key = f"a3-{uuid.uuid4().hex}"
        token = request_context.set({"path": "/api/test-phase2-a3", "method": "POST", "key": key, "app_inner": mark, "app_values": "ab" * 32})
        try:
            await command_handler(nothing, raw_db)(user=owner)
        finally:
            request_context.reset(token)
        cmd = hashlib.sha256(f"{cid}:{owner['id']}:POST:/api/test-phase2-a3:{key}".encode()).hexdigest()
        out[name] = await raw_db.business_commands.find_one({"_id": cmd}, {"_id": 0, "state": 1, "app_values": 1})
    return out


got = asyncio.run(in_server())
print(got)
ok(got["app"] and got["app"]["state"] == "succeeded" and got["app"].get("app_values") == "ab" * 32, "owner-app call: fingerprint written with the command")
ok(got["outside"] and "app_values" not in got["outside"], "any other call: never set")

site = "776830be-c00a-43b3-818a-ddc1ecca3746"   # WK Site A
party = next(p for p in probe.get(C, f"{D}/lists/parties?type=supplier&limit=200").json()["items"]
             if p.get("type") == "supplier" and not p.get("inactive") and p["name"].startswith("TEST"))
item = probe.get(C, f"{D}/create/challan/options/items?party_id={party['id']}&site_id={site}").json()["options"][0]
values = {"challan_date": "2026-12-12", "site_id": site, "party_id": party["id"], "company_challan_no": "A3" + uuid.uuid4().hex[:6], "vehicle_no": "",
          "line_items": [{"item_id": item["id"], "unit": item.get("unit") or (item.get("units") or ["Nos"])[0], "quantity": 1, "rate": 1}]}
key = "a3" + uuid.uuid4().hex
one = probe.post(C, f"{D}/create/challan", {"values": values}, key=key).json()
ok(one.get("ok"), "phone save")
from owner_app import create  # noqa: E402
row = db.business_commands.find_one({"company_id": cid, "app_values": create.digest(values)}, {"_id": 0, "state": 1})
ok(bool(row) and row["state"] == "succeeded", "the phone save's command carries its fingerprint")
two = probe.post(C, f"{D}/create/challan", {"values": values}, key=key).json()
ok(two.get("ok") and two["entry"]["id"] == one["entry"]["id"], "same key again: the same entry")
print("BAD", len(BAD), BAD)
sys.exit(1 if BAD else 0)
