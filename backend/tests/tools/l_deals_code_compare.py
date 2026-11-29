"""Labour deals pockets (2026-11-29): the Labour Register read with the old code copy and with today's code, on the same data.
Reads only (GET, in-process). Run in /root/head_copy/backend and in /app/backend, then diff:
  python /app/backend/tests/tools/l_deals_code_compare.py snap OUT.json
  python /app/backend/tests/tools/l_deals_code_compare.py diff OLD.json NEW.json"""
import asyncio
import json
import os
import sys

CODES = ("ST7301", "WA2606", "FU1750", "NI0901", "JO2026")
E = "/labour-register/entries?date_from=2026-04-01&date_to=2026-11-30"
PATHS = [E, E + "&status=active", E + "&billed=true", E + "&billed=false&status=active", E + "&status=cancelled",
         "/labour-register/contractor-report?month=2026-11", "/labour-register/contractor-report?month=2026-10", "/labour-register/contractors",
         "/checking/pending?module=labour_register", "/bills?page_size=2000"]
DROP = {"generated_at", "computed_at", "as_of", "request_id", "elapsed_ms", "perf_ms", "time_ms"}


def clean(value):
    if isinstance(value, dict):
        return {k: clean(v) for k, v in sorted(value.items()) if k not in DROP}
    return [clean(v) for v in value] if isinstance(value, list) else value


async def snap(out):
    sys.path.insert(0, os.getcwd())
    import httpx

    import server
    from auth import create_access_token
    from deps import raw_db
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=600)
    result = {}
    for code in CODES:
        c = await raw_db.companies.find_one({"code": code}, {"_id": 0, "id": 1})
        owner = await raw_db.users.find_one({"company_id": c["id"], "is_owner": True}, {"_id": 0})
        head = {"Authorization": "Bearer " + create_access_token({"user_id": owner["id"], "company_id": c["id"], "pv": owner.get("pin_version", 0)})}
        sites = sorted({e["site_id"] for e in (await client.get("/api" + E, headers=head)).json().get("entries", [])})
        for path in PATHS + [f"/labour-register/month?site_id={s}&month=2026-11" for s in sites]:
            r = await client.get("/api" + path, headers=head)
            result[f"{code} {path}"] = {"status": r.status_code, "body": clean(r.json()) if r.status_code == 200 else r.text[:200]}
        print(code, len(PATHS) + len(sites), "reads", flush=True)
    await client.aclose()
    json.dump(result, open(out, "w"), sort_keys=True, default=str)


def walk(a, b, where, out):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                out.append((f"{where}.{k}", "only new" if k not in a else "only old", str((b if k in b else a)[k])[:80]))
            else:
                walk(a[k], b[k], f"{where}.{k}", out)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            out.append((where, f"rows {len(a)} -> {len(b)}", ""))
        for i, (x, y) in enumerate(zip(a, b)):
            walk(x, y, f"{where}[{i}]", out)
    elif a != b:
        out.append((where, a, b))


def diff(first, second):
    a, b = json.load(open(first)), json.load(open(second))
    for key in sorted(set(a) | set(b)):
        out = []
        walk(a.get(key), b.get(key), "", out)
        print(f"{'SAME' if not out else 'DIFF ' + str(len(out)):10} {key}")
        for row in out[:int(os.environ.get("SHOW", "4"))]:
            print("      ", str(row)[:230])


if __name__ == "__main__":
    if sys.argv[1] == "snap":
        asyncio.run(snap(sys.argv[2]))
    else:
        diff(sys.argv[2], sys.argv[3])
