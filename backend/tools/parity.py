"""Parity snapshot for a refactor pocket (AGENTS.md): every GET route of one router, every user of the test companies, fixed params.
Read-only. Usage: PYTHONHASHSEED=0 python tools/parity.py <module> <label>; then python tools/parity.py --diff <before.json> <after.json> [<before2.json>]"""
import asyncio
import importlib
import json
import os
import sys
from pathlib import Path

os.chdir(Path(__file__).resolve().parents[1])
sys.path.insert(0, ".")
OUT = Path("/app/memory/parity")
COMPANIES = ("ST7301", "WA2606")
VOLATILE = {"generated_at", "elapsed_ms", "took_ms", "duration_ms", "computed_at", "server_time", "cached", "checked_at"}


def clean(value: object) -> object:
    if isinstance(value, dict):
        return {k: clean(v) for k, v in sorted(value.items()) if k not in VOLATILE}
    if isinstance(value, list):
        return [clean(v) for v in value]
    return value


async def fixtures(raw_db: object, cid: str) -> list[dict]:
    sites = [s["id"] for s in await raw_db.sites.find({"company_id": cid}, {"_id": 0, "id": 1}).sort("id").to_list(2)]
    party = {}
    for kind in ("supplier", "staff", "lender"):
        doc = await raw_db.parties.find_one({"company_id": cid, "party_type": kind}, {"_id": 0, "id": 1}, sort=[("id", 1)])
        party[kind] = doc and doc["id"]
    dates = {"date_from": "2026-04-01", "date_to": "2026-09-30", "from_date": "2026-04-01", "to_date": "2026-09-30"}
    one = sites[0] if sites else ""
    return [{}, dates, {"site_ids": one, "site_id": one, "sites": one},
            *({"party_id": pid, "party_ids": pid, "party_type": kind, "party_types": kind} for kind, pid in party.items() if pid),
            {"include_office": "false"}, {"include_office": "false", "view": "report", **dates}]


def extra(path: str, base: list[dict]) -> list[dict]:
    if not path.endswith("/partb-drilldown"):
        return []
    return [{"field": f, **scope} for f in FIELDS for scope in ({}, {"site_id": base[2]["site_id"]}, base[1])]


FIELDS = ["bill_value", "non_supplier_cost", "other_cost", "transfer_net", "total_cost", "gross_received", "cheque_received", "income_from_source",
          "total_expense", "retention_money", "p2_receivables", "bg_amount", "interest_accrued", "retention_outstanding", "pc_cost", "supplier_payment",
          "advance_to_supplier", "transfer_kharcha", "transfer_income", "interest_paid", "jama_outstanding", "nope"]


async def snapshot(module: str) -> dict:
    import httpx
    import server
    import cache
    from auth import create_access_token
    from deps import raw_db

    async def nothing(*_a: object, **_k: object) -> None:
        return None
    cache.report_cache.get = nothing
    router = importlib.import_module(module).router
    routes = sorted(r.path for r in router.routes if "GET" in r.methods)
    out: dict = {}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=600) as client:
        for code in COMPANIES:
            cid = (await raw_db.companies.find_one({"code": code}, {"_id": 0, "id": 1}))["id"]
            base = await fixtures(raw_db, cid)
            for user in await raw_db.users.find({"company_id": cid}, {"_id": 0, "id": 1, "pin_version": 1}).sort("id").to_list(50):
                head = {"Authorization": "Bearer " + create_access_token({"user_id": user["id"], "company_id": cid, "pv": user.get("pin_version", 0)})}
                for path in routes:
                    for params in base + extra(path, base):
                        r = await client.get(path, params=params, headers=head)
                        body = r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text[:2000]
                        out[f"{code}|{user['id']}|{path}|{json.dumps(params, sort_keys=True)}"] = [r.status_code, clean(body)]
    return out


def unordered(value: object) -> object:
    if isinstance(value, dict):
        return {k: unordered(v) for k, v in value.items()}
    if isinstance(value, list):
        return sorted((unordered(v) for v in value), key=lambda v: json.dumps(v, sort_keys=True))
    return value


def diff(a: Path, b: Path, noise: Path | None) -> int:
    """Differ = any change, except a pure order change on a call whose order already moves between two 'before' runs (noise)."""
    left, right = json.loads(a.read_text()), json.loads(b.read_text())
    shaky = set()
    if noise:
        other = json.loads(noise.read_text())
        shaky = {k for k in left if left[k] != other.get(k)}
    bad = sorted(k for k in left.keys() | right.keys()
                 if left.get(k) != right.get(k) and (k not in shaky or unordered(left.get(k)) != unordered(right.get(k))))
    for key in bad[:30]:
        print("DIFF", key, "\n  before:", json.dumps(left.get(key))[:600], "\n  after: ", json.dumps(right.get(key))[:600])
    print(f"{len(left)} calls before, {len(right)} after, {len(bad)} differ ({len(shaky)} calls only change order between two before runs)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1] == "--diff":
        sys.exit(diff(Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]) if len(sys.argv) > 4 else None))
    from tests.inprocess_loop import LOOP
    data = LOOP.run_until_complete(snapshot(sys.argv[1]))
    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / f"{sys.argv[1].replace('.', '_')}_{sys.argv[2]}.json"
    target.write_text(json.dumps(data, sort_keys=True, ensure_ascii=False))
    print(target, len(data), "calls")
