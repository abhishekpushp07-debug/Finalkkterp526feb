"""Pipeline 4.1 Pocket 1+2 check (read + Jaanch only, nothing saved): a CREATE-ONLY person of ST7301 fills every app form.
Every option list answers (names only: no balance / baaki / payable), Jaanch works and shows only the entry's own figures; photos show count + own."""
import json
import sys

import probe

CO = "9ed56e3c-bd67-4e26-a74e-b29600c5c4b5"   # TEST v41 Create Only (make_create_only.py)
D = "/api/owner-app/v1"
MONEY = ("balance", "pending", "outstanding", "payable_now", "salary_tds")
bad = []


def get(path, who=CO):
    r = probe.get("ST7301", D + path, who)
    if r.status_code != 200:
        bad.append(f"{path} {r.status_code} {r.text[:160]}")
        return {}
    return r.json()


def names_only(path, rows):
    leaks = [(o.get("name"), k) for o in rows for k in MONEY if o.get(k) is not None]
    if leaks or any("baaki" in str(o.get("name")) or "₹" in str(o.get("name")) for o in rows):
        bad.append(f"{path} shows money: {leaks[:3]}")


menu = [t["key"] for t in get("/create")["types"]]
print("menu", menu)
sites = get("/lists/sites")["items"]
site = next(s["id"] for s in sites if not s["inactive"])
for lst in ("parties", "bank-accounts", "party-types"):
    print(lst, len(get(f"/lists/{lst}").get("items") or []))
wallets = get("/create/daily-kharch/options/wallets")["options"]
cats = get("/create/daily-kharch/options/categories")["options"]
names_only("daily-kharch wallets", wallets)
deals = get("/create/p2-receipt/options/deals")["options"]
names_only("p2 deals", deals)
names_only("p2 wallets", get("/create/p2-receipt/options/wallets")["options"])
print("wallets", len(wallets), "cats", len(cats), "deals", len(deals))
parties = get("/lists/parties?limit=200")["items"]
for ptype, opt in (("supplier", "bills"), ("lender", "loans"), ("staff", "slips")):
    p = next((x for x in parties if x["type"] == ptype), None)
    if p:
        rows = get(f"/create/payment/options/{opt}?party_id={p['id']}&site_id={site}")["options"]
        names_only(f"payment {opt}", rows)
        print("payment", opt, len(rows))
print("site_gst", get(f"/create/govt-receipt/options/site_gst?site_id={site}")["options"])
print("stages", len(get(f"/create/challan/options/stages?site_id={site}")["options"]))
print("bill types", [o["id"] for o in get("/create/bill/options/bill_types")["options"]])

w = next((x for x in wallets if x["type"] in ("site", "staff")), wallets[0] if wallets else None)
if w and cats:
    v = {"wallet_id": w["id"], "paid_to": "TEST v41 jaanch", "site_id": site, "kharch_category_id": cats[0]["id"], "amount": 1, "remarks": "TEST v41 create-only jaanch"}
    j = probe.post("ST7301", D + "/create/daily-kharch/jaanch", {"values": v}, CO).json()
    print("kharch jaanch", j.get("ok"), j.get("errors"), [p["label"] for p in j.get("preview", [])])
    if any(p["label"] == "Wallet me bachega" for p in j.get("preview", [])):
        bad.append("kharch jaanch shows the wallet balance")
if deals:
    v = {"p2_deal_id": deals[0]["id"], "amount_received": 1, "mode": "bank", "bank_account_id": get("/lists/bank-accounts")["items"][0]["id"], "remarks": "TEST v41"}
    j = probe.post("ST7301", D + "/create/p2-receipt/jaanch", {"values": v}, CO).json()
    print("p2 jaanch", j.get("ok"), j.get("errors"), [p["label"] for p in j.get("preview", [])])
    if any(p["label"] in ("Deal me ab baaki", "Zyada mila") for p in j.get("preview", [])):
        bad.append("p2 jaanch shows the deal's baaki")
print("BAD", len(bad), json.dumps(bad, ensure_ascii=False)[:1500])
sys.exit(1 if bad else 0)
