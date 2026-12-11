"""Read-only probe: shapes of website answers (ST7301 owner). Usage: python probe_shapes.py PATH [k=v ...]"""
import asyncio, os, sys, json
sys.path.insert(0, "/app/backend/tests/loadtest"); sys.path.insert(0, "/app/backend"); os.chdir("/app/backend")
import maker_peek
db = maker_peek.sync
import httpx
from auth import create_access_token
from server import app


def shape(v, depth=0, deep=2):
    if isinstance(v, dict):
        return {k: shape(x, depth + 1, deep) if depth < deep else type(x).__name__ for k, x in list(v.items())[:45]}
    if isinstance(v, list):
        return [f"list[{len(v)}]", shape(v[0], depth + 1, deep) if v else None]
    return v if isinstance(v, (int, float)) and depth else type(v).__name__


async def main():
    code = os.environ.get("CO", "ST7301")
    c = db.companies.find_one({"code": code}); u = db.users.find_one({"company_id": c["id"], "is_owner": True})
    h = {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": c["id"], "pv": u.get("pin_version", 0)})}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t", timeout=180) as cl:
        for arg in sys.argv[1:]:
            path, _, qs = arg.partition("?")
            q = dict(x.split("=", 1) for x in qs.split("&") if x)
            r = await cl.get(path, params=q, headers=h)
            print("==", path, r.status_code, json.dumps(shape(r.json(), deep=int(os.environ.get("DEEP", 2))) if r.status_code == 200 else r.text[:300], default=str)[:int(os.environ.get("CUT", 1500))])
asyncio.run(main())
