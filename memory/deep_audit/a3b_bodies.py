"""Deep Audit A3b (ST7301 only, owner): wrong bodies on every write route that is safe to poke.
Ids in paths are always fake (TEST-AUDIT-none), so no real record can be touched. Create routes get `{}` only when their
body model has a required field (else a record could be born; those are read by code instead). Strings carry TEST-AUDIT.
Usage: cd /app/backend && python /app/memory/deep_audit/a3b_bodies.py"""
import asyncio
import json
import os
import re
import sys
from collections import Counter

sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/memory/deep_audit")
os.chdir("/app/backend")
from a2_get_sweep import LEAK  # noqa: E402

INV = "/app/memory/deep_audit/a1_inventory.json"
OUT = "/app/memory/deep_audit/a3b_bodies.json"
NEVER = re.compile(r"^/api/(ceo|cron|seed|auth|admin|ci/|cache|client-errors|employee-tracking/heartbeat|storage/jobs|site-photos|access-control|"
                   r"wallet-access|universal-report/jobs|dues-advance-book/files|morning-mail/(test|recipients)|owner-alerts|"
                   r"labour-register/haazri/send-now|lender-statements/.*/regenerate|budget/recalculate|inventory/reconcile-receipts|"
                   r"masters/retired-mappings|payment-types/seed|work-programme/materials/recalc-executed|party-types/(compact-sort|reorder)|users/approve)")
SINGLETON_PUT = re.compile(r"^/api/(user/widget-settings|roznamcha/low-limit|work-programme/site-config|labour-register/(rates|direct-bill|haazri/contacts)|"
                           r"universal-report/usual-order|budget/monthly/bulk|ca-book/(settings|tally/ledgers))$")
LABEL = {"notes": "TEST-AUDIT", "remarks": "TEST-AUDIT", "description": "TEST-AUDIT", "narration": "TEST-AUDIT"}


def wrong(fields):
    out = {}
    for k, f in (fields or {}).items():
        t = f["type"].lower()
        if "date" in t or "time" in t:
            out[k] = "TEST-AUDIT-abc"
        elif any(x in t for x in ("int", "float", "decimal")):
            out[k] = "TEST-AUDIT-abc"
        elif "bool" in t:
            out[k] = "TEST-AUDIT"
        elif "list" in t or "dict" in t:
            out[k] = "TEST-AUDIT"
        else:
            out[k] = 12345
    return out


async def main():
    import httpx
    import server
    from auth import create_access_token
    from deps import raw_db
    inv = json.load(open(INV))
    st = (await raw_db.companies.find_one({"code": "ST7301"}, {"_id": 0, "id": 1}))["id"]
    owner = await raw_db.users.find_one({"company_id": st, "is_owner": True}, {"_id": 0})
    h = {"Authorization": "Bearer " + create_access_token({"user_id": owner["id"], "company_id": st, "pv": owner.get("pin_version", 0)})}
    rows, skipped = [], []
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=120) as c:
        for r in inv["routes"]:
            if r["method"] == "GET":
                continue
            if NEVER.match(r["path"]) or (r["method"] == "PUT" and SINGLETON_PUT.match(r["path"])):
                skipped.append({"key": r["key"], "why": "side effect or settings overwrite: read by code"})
                continue
            if not r["path_params"] and not r["body"]:
                skipped.append({"key": r["key"], "why": "action route with no body and no id: any call would run it, read by code"})
                continue
            url = re.sub(r"\{[^}]+\}", "TEST-AUDIT-none", r["path"])
            model = (r["body"] or [{}])[0] if r["body"] else {}
            fields = model.get("fields")
            required = [k for k, f in (fields or {}).items() if f["required"]]
            creates = not r["path_params"]
            asks = []
            if not creates or required:
                asks.append(("empty", {**LABEL}))
            elif r["method"] != "DELETE":
                skipped.append({"key": r["key"], "why": "create route whose body has no required field (or is a raw dict): read by code",
                                "model": model.get("type"), "fields": list((fields or {}).keys())[:12]})
            if fields:
                asks.append(("wrong_types", {**LABEL, **wrong(fields)}))
            if r["method"] in ("POST", "PUT", "PATCH") and (not creates or required or not fields):
                asks.append(("array_body", ["TEST-AUDIT"]))
                asks.append(("broken_json", None))
            if creates and not required and fields is not None:
                plain = all(re.search(r"int|float|decimal|bool|str|list|dict|date|time|literal", f["type"], re.I) and "any" not in f["type"].lower()
                            for f in fields.values())
                asks = [a for a in asks if a[0] == "wrong_types" and plain]   # a full wrong-type body cannot pass validation
            for name, body in asks:
                if name == "broken_json":
                    resp = await c.request(r["method"], url, headers={**h, "Content-Type": "application/json"}, content=b'{"notes": "TEST-AUDIT",')
                elif r["method"] == "DELETE":
                    resp = await c.request("DELETE", url, headers=h)
                else:
                    resp = await c.request(r["method"], url, headers=h, json=body)
                rows.append({"key": r["key"], "probe": name, "status": resp.status_code, "leak": bool(LEAK.search(resp.text[:3000])),
                             "body": resp.text[:220]})
                if r["method"] == "DELETE":
                    break
    json.dump({"rows": rows, "skipped": skipped}, open(OUT, "w"), indent=1)
    print("probes", len(rows), Counter(x["status"] for x in rows).most_common(), "| leaks", sum(x["leak"] for x in rows))
    print("skipped", len(skipped))
    for x in rows:
        if x["status"] < 400 or x["status"] >= 500:
            print(" ", x["status"], x["probe"], x["key"], x["body"][:140])


if __name__ == "__main__":
    asyncio.run(main())
