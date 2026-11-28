"""Deep Audit helper: one in-process call as the ST7301 owner. Usage: python peek.py METHOD PATH [json-body]"""
import asyncio, json, os, sys
sys.path.insert(0, "/app/backend"); os.chdir("/app/backend")


async def main(method, path, body=None):
    import httpx, server
    from auth import create_access_token
    from deps import raw_db
    c = await raw_db.companies.find_one({"code": "ST7301"}, {"_id": 0, "id": 1})
    o = await raw_db.users.find_one({"company_id": c["id"], "is_owner": True}, {"_id": 0})
    h = {"Authorization": "Bearer " + create_access_token({"user_id": o["id"], "company_id": c["id"], "pv": o.get("pin_version", 0)})}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=120) as cl:
        r = await cl.request(method, path, headers=h, json=json.loads(body) if body else None)
        print(r.status_code, dict((k, v) for k, v in r.headers.items() if k in ("location", "content-type")))
        print(r.text[:1500])


if __name__ == "__main__":
    asyncio.run(main(*sys.argv[1:]))
