"""Real Stock Status snapshot (read-only, over the running server): python rss_snap.py <label>; --diff a b compares two snapshots."""
import json
import sys

sys.path.insert(0, "/app/backend/tests/owner_app_v4")
import probe  # noqa: E402

COMPANIES = ("ST7301", "WA2606", "FU1750", "JO2026")


def cases(code: str) -> list[str]:
    cid = probe.db.companies.find_one({"code": code})["id"]
    sites = [s["id"] for s in probe.db.sites.find({"company_id": cid}, {"_id": 0, "id": 1}).limit(3)]
    items = [i["id"] for i in probe.db.items.find({"company_id": cid}, {"_id": 0, "id": 1}).limit(3)]
    out = ["", "only_positive=false", "date_from=2026-11-01&date_to=2026-12-31"]
    out += [f"site_ids={s}" for s in sites] + [f"site_ids={s}&only_positive=false" for s in sites[:1]]
    out += [f"item_ids={i}" for i in items] + ([f"item_ids={','.join(items)}&site_ids={sites[0]}"] if items and sites else [])
    return out


def snap(label: str) -> None:
    out = {}
    for code in COMPANIES:
        for q in cases(code):
            r = probe.get(code, f"/api/wp-reports/real-stock-status?{q}")
            out[f"{code}?{q}"] = [r.status_code, r.json()]
    json.dump(out, open(f"/app/memory/t6/rss_{label}.json", "w"), sort_keys=True, default=str)
    print(label, len(out), "cases")


def diff(a: str, b: str) -> None:
    old, new = (json.load(open(f"/app/memory/t6/rss_{x}.json")) for x in (a, b))
    for k in old:
        if old[k] != new.get(k):
            o, n = old[k][1], new[k][1]
            oc = {c["item"]: c for c in o.get("item_cards", [])}
            nc = {c["item"]: c for c in n.get("item_cards", [])}
            print("DIFF", k, "| cards only before:", sorted(set(oc) - set(nc))[:6], "| only after:", sorted(set(nc) - set(oc))[:6],
                  "| total", o.get("total_stock_value"), "->", n.get("total_stock_value"),
                  "| bought", sum(c["total_bought_qty"] for c in oc.values()), "->", sum(c["total_bought_qty"] for c in nc.values()))
    print("compared", len(old))


if __name__ == "__main__":
    diff(sys.argv[2], sys.argv[3]) if sys.argv[1] == "--diff" else snap(sys.argv[1])
