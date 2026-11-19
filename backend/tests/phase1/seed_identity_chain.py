"""TEST masters for the Phase 1 item identity chain (FU1750, through the app's own APIs) + the chain's own checks.

    python tests/phase1/seed_identity_chain.py        # creates what is missing, then checks the chain
Every record is named "T1 ..." so it can be removed again with tools/reset_business_data.py.
"""
import json

import requests
from dotenv import dotenv_values

BASE = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
TOKEN_FILE = "/tmp/fu_owner_token"
OUT = "/app/test_reports/phase1/identity_seed.json"


def session():
    s = requests.Session()
    try:
        s.headers["Authorization"] = f"Bearer {open(TOKEN_FILE).read().strip()}"
        if s.get(f"{BASE}/api/auth/me", timeout=60).status_code == 200:
            return s
    except FileNotFoundError:
        pass
    r = s.post(f"{BASE}/api/auth/login", json={"company_code": "FU1750", "phone": "9017532522"}, timeout=120)
    r.raise_for_status()
    open(TOKEN_FILE, "w").write(r.json()["token"])
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


S = session()
checks = []


def call(method, path, **kw):
    r = S.request(method, f"{BASE}{path}", timeout=120, **kw)
    if r.status_code == 423:
        import time
        time.sleep(2)
        r = S.request(method, f"{BASE}{path}", timeout=120, **kw)
    return r


def ensure(rows, name, create):
    found = next((row for row in rows if row["name"] == name), None)
    if found:
        return found["id"]
    r = create()
    assert r.status_code in (200, 201), f"{name}: {r.status_code} {r.text[:300]}"
    body = r.json()
    return body.get("id") or next(v["id"] for v in body.values() if isinstance(v, dict) and v.get("id"))


def check(label, ok, got=None):
    checks.append({"check": label, "pass": bool(ok), **({} if ok else {"got": got})})
    print("PASS" if ok else "FAIL", label, "" if ok else got)


def main():
    cats = call("GET", "/api/masters/item-categories", params={"include_inactive": True}).json()["categories"]
    cat = {name: ensure(cats, name, lambda n=name, k=kind: call("POST", "/api/masters/item-categories", json={"name": n, "kind": k}))
           for name, kind in (("T1 Iron", "material"), ("T1 Electricals", "material"), ("T1 Consultancy", "service"))}

    units = call("GET", "/api/masters/units").json()["units"]
    unit = {}
    for name, symbol, kind, cats_of, base, factor in (
            ("T1 Kilogram", "T1KG", "weight", ["T1 Iron"], None, 1), ("T1 Tonne", "T1MT", "weight", ["T1 Iron"], "T1 Kilogram", 1000),
            ("T1 Pieces", "T1PCS", "count", ["T1 Iron", "T1 Electricals"], None, 1), ("T1 Job", "T1JOB", "other", ["T1 Consultancy"], None, 1)):
        unit[name] = ensure(units, name, lambda: call("POST", "/api/masters/units", json={
            "name": name, "symbol": symbol, "unit_type": kind, "item_category_ids": [cat[c] for c in cats_of],
            "base_unit_id": unit.get(base), "conversion_factor": factor}))

    items = call("GET", "/api/items", params={"limit": 200}).json()["data"]
    item = {name: ensure(items, name, lambda n=name, c=c: call("POST", "/api/items", json={"name": n, "category_id": cat[c]}))
            for name, c in (("T1 Iron 8mm", "T1 Iron"), ("T1 Wire 2.5mm", "T1 Electricals"), ("T1 Site Survey", "T1 Consultancy"))}

    party = {}
    for name, kind, cats_of in (("T1 Rakesh Traders", "supplier", ["T1 Iron", "T1 Electricals"]), ("T1 Bijli Store", "supplier", ["T1 Electricals"]),
                                ("T1 No Category Supplier", "supplier", []), ("T1 Survey Consultant", "subcontractor", ["T1 Consultancy"])):
        rows = call("GET", "/api/parties", params={"party_type": kind, "limit": 200}).json()["data"]
        party[name] = ensure(rows, name, lambda: call("POST", "/api/parties", json={
            "party_type": kind, "name": name, "item_category_ids": [cat[c] for c in cats_of]}))

    def smart(name, **params):
        body = call("GET", "/api/masters/smart/items", params={"supplier_id": party[name], "limit": 200, **params}).json()
        return sorted(i["name"] for i in body["items"]), body.get("reason"), body["items"]

    names, reason, rows = smart("T1 Rakesh Traders")
    check("Rakesh sees Iron + Electricals items without typing", names == ["T1 Iron 8mm", "T1 Wire 2.5mm"], names)
    iron = next(i for i in rows if i["name"] == "T1 Iron 8mm")
    check("Iron 8mm offers kg, tonne, pcs (its category's units)", sorted(u["symbol"] for u in iron["valid_units"]) == ["T1KG", "T1MT", "T1PCS"], iron["valid_units"])
    check("Iron 8mm carries category name + kind", (iron["category_name"], iron["category_kind"]) == ("T1 Iron", "material"), iron)
    names, reason, _ = smart("T1 Bijli Store")
    check("Bijli Store sees Electricals only", names == ["T1 Wire 2.5mm"], names)
    names, reason, _ = smart("T1 No Category Supplier")
    check("Supplier without category: no items + reason", (names, reason) == ([], "party_has_no_categories"), (names, reason))
    names, reason, _ = smart("T1 Survey Consultant")
    check("Consultant sees the service item", names == ["T1 Site Survey"], names)
    names, reason, _ = smart("T1 Survey Consultant", kind="material")
    check("Consultant on a material screen: no items + reason", (names, reason) == ([], "party_has_no_material_categories"), (names, reason))
    body = call("GET", f"/api/masters/smart/units-for-item/{item['T1 Wire 2.5mm']}").json()
    check("Wire units = pcs only, from its category", ([u["symbol"] for u in body["units"]], body.get("source")) == (["T1PCS"], "category"), body)
    r = call("GET", "/api/masters/units")
    check("Masters list is never cached", "no-store" in (r.headers.get("Cache-Control") or ""), r.headers.get("Cache-Control"))
    r = call("POST", "/api/items", json={"name": "T1 Iron 8mm", "category_id": cat["T1 Iron"]})
    check("Duplicate item in the same category is refused", r.status_code == 400, (r.status_code, r.text[:200]))
    r = call("POST", "/api/masters/units", json={"name": "T1 Loose", "symbol": "T1LS", "unit_type": "count", "item_category_ids": []})
    check("A unit without an item category is refused", r.status_code == 400, (r.status_code, r.text[:200]))

    import os
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump({"categories": cat, "units": unit, "items": item, "parties": party, "checks": checks}, open(OUT, "w"), indent=1)
    failed = [c for c in checks if not c["pass"]]
    print(f"{len(checks) - len(failed)}/{len(checks)} passed -> {OUT}")


if __name__ == "__main__":
    main()
