"""Phase 3 B4/B5 proof: database commands, time and the exact answer of the Dues & Advance Book and the Home showcase, in-process.

Usage (from /app/backend): python tests/tools/b_dues_probe.py <label>  -> /app/test_reports/phase3_snaps/<label>.json
Same label run before and after a change, then compare the 'answers' parts: they must be identical.
"""
import asyncio
import json
import sys
import time
from collections import Counter
from pathlib import Path

import pymongo.monitoring as monitoring


class Count(monitoring.CommandListener):
    def __init__(self):
        self.on, self.seen = False, Counter()

    def started(self, event):
        if self.on:
            self.seen[event.command_name] += 1

    def succeeded(self, event):
        pass

    def failed(self, event):
        pass


COUNT = Count()
monitoring.register(COUNT)

sys.path.insert(0, "/app/backend")
import importlib.util  # noqa: E402
import os  # noqa: E402

os.chdir("/app/backend")
if os.environ.get("OLD_CODE"):  # the code before the change, kept as files: same data, old code
    for name, path in (("staff_ledger", "/root/old_staff_ledger.py"), ("universal_book.positions", "/root/old_positions.py")):
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    import universal_book  # noqa: E402
    universal_book.positions = sys.modules["universal_book.positions"]
import dues_book  # noqa: E402
import home_showcase  # noqa: E402
from deps import raw_db  # noqa: E402
from deps import get_current_user  # noqa: E402
from auth import create_access_token  # noqa: E402

PEOPLE = [("ST7301", "9111107301"), ("ST7301", "9111107302"), ("JO2026", "9000000201"), ("WA2606", "9111102606"), ("NI0901", "9111100901"),
          ("FU1750", "9017532522")]
VARIANTS = [{}, {"show": "dues"}, {"show": "advance"}, {"hide_settled": True}, {"sort": "name"}, {"date_from": "2026-11-01", "date_to": "2026-11-30"},
            {"date_from": "2026-04-01"}, {"party_types": "staff"}, {"party_types": "lender"}, {"party_types": "supplier,labour"}]


async def user_of(code, phone):
    from fastapi.security import HTTPAuthorizationCredentials
    company = await raw_db.companies.find_one({"code": code}, {"_id": 0, "id": 1})
    u = await raw_db.users.find_one({"company_id": company["id"], "phone": phone}, {"_id": 0})
    token = create_access_token({"user_id": u["id"], "company_id": company["id"], "pv": u.get("pin_version", 0)})
    return await get_current_user(HTTPAuthorizationCredentials(scheme="Bearer", credentials=token))  # the app's own reading of a person


async def measure(make):
    COUNT.seen.clear()
    COUNT.on = True
    t0 = time.perf_counter()
    try:
        value = await make()
    except Exception as exc:  # noqa: BLE001  a refusal is part of the answer
        value = {"error": type(exc).__name__, "detail": str(getattr(exc, "detail", exc))[:300]}
    ms = round((time.perf_counter() - t0) * 1000)
    COUNT.on = False
    return value, ms, sum(COUNT.seen.values()), dict(COUNT.seen)


SITE_VARIANTS = {"ST7301": ["4784f552-7518-428b-9b16-f7ef423f3cf7"]}


async def site_ids_of(user):
    rows = await raw_db.sites.find({"company_id": user["company_id"]}, {"_id": 0, "id": 1}).sort("name", 1).to_list(None)
    return [r["id"] for r in rows]


async def main(label):
    from routers.transactions import get_party_ledger
    out = {"answers": {}, "cost": {}}
    for code, phone in PEOPLE:
        user = await user_of(code, phone)
        sites = (user.get("assigned_site_ids") or [])[:1] if not user.get("is_owner") else (await site_ids_of(user))[:2]
        for sid in sites + SITE_VARIANTS.get(code, []):
            for v in ({"site_ids": sid}, {"site_ids": sid, "date_from": "2026-10-01"}):
                key = f"{code} {phone} dues {json.dumps(v, sort_keys=True)}"
                value, ms, n, kinds = await measure(lambda: dues_book.book(user, **v))
                out["answers"][key], out["cost"][key] = value, {"ms": ms, "commands": n, "kinds": kinds}
        staff = await raw_db.parties.find({"company_id": user["company_id"], "party_type": "staff"}, {"_id": 0, "id": 1}).sort("name", 1).to_list(25)
        for party in staff:
            for first, last, sid in ((None, None, None), ("2026-10-01", "2026-11-30", None), (None, "2026-10-31", None), (None, None, (sites or [None])[0])):
                key = f"{code} {phone} ledger {party['id']} {first} {last} {sid}"
                value, ms, n, kinds = await measure(lambda: get_party_ledger(party["id"], first, last, sid, False, user, 1, 500))
                out["answers"][key] = value
        for v in VARIANTS:
            key = f"{code} {phone} dues {json.dumps(v, sort_keys=True)}"
            value, ms, n, kinds = await measure(lambda: dues_book.book(user, **v))
            out["answers"][key], out["cost"][key] = value, {"ms": ms, "commands": n, "kinds": kinds}
        key = f"{code} {phone} showcase"
        value, ms, n, kinds = await measure(lambda: home_showcase.figures(user))
        out["answers"][key], out["cost"][key] = value, {"ms": ms, "commands": n, "kinds": kinds}
        print(code, phone, "dues all", out["cost"][f"{code} {phone} dues {{}}"], "showcase", out["cost"][key]["ms"], "ms", out["cost"][key]["commands"], "cmds")
    path = Path("/app/test_reports/phase3_snaps")
    path.mkdir(parents=True, exist_ok=True)
    (path / f"{label}.json").write_text(json.dumps(out, default=str, sort_keys=True))


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
