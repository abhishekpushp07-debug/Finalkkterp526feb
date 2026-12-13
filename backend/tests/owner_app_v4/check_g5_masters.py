"""Guide 5.0 App Phase 1 (ST7301 TEST masters only): the phone's Masters door = the website's own master addresses, rights and words.
Catalog, list with stamps, add with a save key (sent again = the same one), change / delete refused when someone changed it since it was read,
the website's own 'in use' refusal, no right = 403, history 'App se' (via app). Nothing real is touched; TEST masters only."""
import sys
import uuid

import probe

db = probe.db
BAD = []
D = "/api/owner-app/v1/masters"
cid = db.companies.find_one({"code": "ST7301"})["id"]
checker = db.users.find_one({"company_id": cid, "name": "Step Checker"}, {"_id": 0, "id": 1})["id"]
tag = uuid.uuid4().hex[:5]
key = lambda: "g5m-" + uuid.uuid4().hex[:12]


def ok(cond, label, *info):
    print("PASS" if cond else "FAIL", label, *info)
    cond or BAD.append(label)


cat = probe.get("ST7301", D).json()
keys = [m["key"] for m in cat["masters"]]
ok(cat["order"] == ["unit", "item-category", "service", "item", "party"] and len(keys) == 17, "catalog: order Unit -> Item Category -> Item -> Party, 17 masters", keys)
unit = next(m for m in cat["masters"] if m["key"] == "unit")
ok(unit["can"] == {"see": True, "add": True, "change": True, "delete": True} and {f["key"] for f in unit["fields"]} >= {"name", "symbol", "unit_type"},
   "Owner: unit rights and the website's own add fields", unit["can"], [f["key"] for f in unit["fields"]])
ok(unit["website"].startswith("/settings/masters") and "Data Masters" in unit["website_place"], "each master says where it is on the website", unit["website_place"])

name = f"TEST G5 Unit {tag}"
k1 = key()
r1 = probe.post("ST7301", D + "/unit", {"values": {"name": name, "symbol": f"g5{tag}", "unit_type": "count"}}, key=k1)
r2 = probe.post("ST7301", D + "/unit", {"values": {"name": name, "symbol": f"g5{tag}", "unit_type": "count"}}, key=k1)
made = list(db.units.find({"company_id": cid, "name": name, "status": {"$ne": "deleted"}}, {"_id": 0, "id": 1}))
ok(r1.status_code == 200 and r1.json().get("ok") and r2.status_code == 200 and len(made) == 1, "add unit; the same save key again = the same one unit",
   r1.status_code, r1.text[:150], r2.status_code, len(made))
uid = made[0]["id"]
rows = probe.get("ST7301", D + f"/unit?q={tag}").json()
row = next((x for x in rows["rows"] if x["id"] == uid), None)
ok(row and row.get("stamp"), "list with search shows it with its stamp", rows.get("total"))
audit = db.audit_logs.find_one({"company_id": cid, "audit_version": 2, "module_name": "units", "record_id": uid}, {"_id": 0, "via": 1, "action": 1})
ok(audit and audit.get("via") == "app", "global history: 'App se' (via app)", audit)

old = row["stamp"]
r = probe.post("ST7301", D + f"/unit/{uid}", {"values": {"name": name, "symbol": f"h5{tag}", "unit_type": "count"}, "stamp": old}, key=key(), method="PUT")
ok(r.status_code == 200 and r.json().get("ok") and db.units.find_one({"id": uid})["symbol"] == f"h5{tag}", "change with the stamp it was read with", r.status_code, r.text[:150])
r = probe.post("ST7301", D + f"/unit/{uid}", {"values": {"name": name, "symbol": f"x5{tag}", "unit_type": "count"}, "stamp": old}, key=key(), method="PUT")
ok(r.status_code == 409 and "Kisi ne badal diya" in r.text, "an old stamp: 'Kisi ne badal diya — dobara kholiye'", r.status_code, r.text[:120])
r = probe.post("ST7301", D + f"/unit/{uid}/status", {"stamp": old}, key=key())
ok(r.status_code == 405, "units have no band / chalu on the website: refused with why", r.status_code, r.text[:120])

r = probe.post("ST7301", D + "/unit", {"values": {"name": f"TEST G5 Unit {tag} two", "symbol": f"g5{tag}", "unit_type": "count"}}, key=key(), who=checker)
ok(r.status_code == 403, "no master right: the website's own 403", r.status_code, r.text[:120])
ccat = probe.get("ST7301", D, who=checker).json()
ok(not next(m for m in ccat["masters"] if m["key"] == "unit")["can"]["add"], "no right: catalog says can.add false (no button)")

used = db.item_categories.find_one({"company_id": cid, "status": "active", "kind": {"$ne": "service"}, "id": {"$in": db.items.distinct("category_id", {"company_id": cid})}}, {"_id": 0, "id": 1, "name": 1})
from owner_app.masters import stamp as stamp_of  # noqa: E402
r = probe.post("ST7301", D + f"/item-category/{used['id']}?stamp={stamp_of(db.item_categories.find_one({'id': used['id']}))}", None, key=key(), method="DELETE")
ok(r.status_code == 200 and r.json().get("ok") is False and r.json().get("errors"), "delete of a category in use: the website's own refusal words", r.status_code, r.text[:160])

now = probe.get("ST7301", D + f"/unit?q={tag}").json()["rows"][0]["stamp"]
r = probe.post("ST7301", D + f"/unit/{uid}?stamp={now}", None, key=key(), method="DELETE")
ok(r.status_code == 200 and r.json().get("ok"), "delete a unit not in use (with its stamp)", r.status_code, r.text[:120])

page1 = probe.get("ST7301", D + "/party?limit=5").json()
page2 = probe.get("ST7301", D + f"/party?limit=5&cursor={page1['next']}").json()
ok(len(page1["rows"]) == 5 and page1["next"] and {x["id"] for x in page1["rows"]}.isdisjoint({x["id"] for x in page2["rows"]}), "parties page by page (website cursor)",
   page1["total"])
svc = probe.get("ST7301", D + "/service").json()
ok(all(x.get("kind") == "service" for x in svc["rows"]), "Services = only service categories", svc["total"])
r = probe.get("ST7301", D + "/client-company", who=checker)
ok(r.status_code == 403, "Client Companies: Owner only", r.status_code)
print("BAD", len(BAD), BAD)
sys.exit(1 if BAD else 0)
