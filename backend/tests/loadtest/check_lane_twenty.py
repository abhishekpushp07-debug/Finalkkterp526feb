"""Plan 10 Dec: the report helper (REPORT_LANE_V1, CANARY) runs for exactly 20 chosen companies. Read only.
1 exactly 20 companies, all real, the same on every start; 2 only those 20 get the helper; 3 an owner's real heavy report of a chosen company is
answered by the helper (200, same figures as the main server); 4 a company outside the 20 is answered by the main server."""
import asyncio
import json
import os
import sys

sys.path.insert(0, "/app/backend/tests/loadtest")
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import fixture  # noqa: E402

sync = fixture.mongo()
import httpx  # noqa: E402
import fair_share  # noqa: E402
import feature_flags as ff  # noqa: E402
import report_lane as rl  # noqa: E402
from auth import create_access_token  # noqa: E402
from deps import db  # noqa: E402
from server import app  # noqa: E402

PATH = "/api/simple-reports/company/detailed-analysis"


def owner(cid):
    u = sync.users.find_one({"company_id": cid, "is_owner": True, "is_deleted": {"$ne": True}}) or sync.users.find_one({"company_id": cid, "is_owner": True})
    return u and {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": cid, "pv": u.get("pin_version", 0)})}


async def main():
    out = {}
    await ff.load_canary_sets(db)
    first = ff._canary_sets["REPORT_LANE_V1"]
    await ff.load_canary_sets(db)
    every = set(sync.companies.distinct("id", {"is_deleted": {"$ne": True}}))
    out["1 Preview: all companies (fewer than 20), all real, same on every start"] = (len(first), first <= every, first == ff._canary_sets["REPORT_LANE_V1"], len(every))

    class Many:   # 50 companies (as on a bigger server): exactly 20 picked, the same ones every time
        class companies:
            @staticmethod
            async def distinct(*_a, **_k):
                return [f"co-{i:03d}" for i in range(50)]
    await ff.load_canary_sets(Many)
    fifty = ff._canary_sets["REPORT_LANE_V1"]
    await ff.load_canary_sets(Many)
    out["1b with 50 companies: exactly 20, same every start"] = (len(fifty), fifty == ff._canary_sets["REPORT_LANE_V1"])
    await ff.load_canary_sets(db)
    out["2 only those 20 get the helper"] = sum(ff.flag_mode("REPORT_LANE_V1", c) == "new" for c in every)
    asked = []
    real_ask = rl._ask

    async def counted(plain):
        asked.append(plain["path"])
        return await real_ask(plain)
    rl._ask = counted
    fair_share.is_heavy = lambda path: path == PATH   # this report counts as heavy for the test
    inside = next((c for c in sorted(first) if owner(c)), None)
    outside = inside
    params = {"date_from": "2026-04-01", "date_to": "2026-12-09", "include_office": "true"}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t", timeout=120) as cl:
        r1 = await cl.get(PATH, params=params, headers=owner(inside))
        by_helper = len(asked)
        os.environ["FLAG_REPORT_LANE_V1"] = "DISABLED"
        r0 = await cl.get(PATH, params={**params, "_": "main"}, headers=owner(inside))
        del os.environ["FLAG_REPORT_LANE_V1"]
        net = lambda r: next(k["value"] for k in r.json()["kpis"] if k.get("drilldown_type") == "profit_net")  # noqa: E731
        out["3 chosen company: helper answers, same figure as the main server"] = (r1.status_code, by_helper, net(r1) == net(r0))
        ff._canary_sets["REPORT_LANE_V1"] = first - {inside}   # the same company, now outside the chosen set
        r2 = await cl.get(PATH, params={**params, "_": "out"}, headers=owner(outside))
        ff._canary_sets["REPORT_LANE_V1"] = first
        out["4 company outside the 20: main server answers"] = (r2.status_code, len(asked) == by_helper)
    rl._stop()
    return out


if __name__ == "__main__":
    print(json.dumps(asyncio.run(main()), default=str))
