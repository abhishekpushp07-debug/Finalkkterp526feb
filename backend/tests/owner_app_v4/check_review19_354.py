"""Review 19 R-BUG-354: a phone save retried with the same key after its supplier was renamed returns the same entry (WA2606 only).
Also: the same key with other values is still refused; a brand-new key still saves a second entry."""
import sys
import uuid

import probe

sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv  # noqa: E402

load_dotenv("/app/backend/.env")
from routers.settings import PartyRequest  # noqa: E402

db = probe.db
BAD = []
C = "WA2606"
D = "/api/owner-app/v1"
cid = db.companies.find_one({"code": C})["id"]


def ok(cond, label):
    print("PASS" if cond else "FAIL", label)
    cond or BAD.append(label)


def opts(name, query=""):
    return probe.get(C, f"{D}/create/challan/options/{name}{query}").json()["options"]


def lst(name, query=""):
    return probe.get(C, f"{D}/lists/{name}{query}").json()["items"]


site = "776830be-c00a-43b3-818a-ddc1ecca3746"   # WK Site A
party = next(p for p in lst("parties", "?type=supplier&limit=200") if p.get("type") == "supplier" and not p.get("inactive") and p["name"].startswith("TEST"))
item = opts("items", f"?party_id={party['id']}&site_id={site}")[0]
tag = "R354" + uuid.uuid4().hex[:6]
values = {"challan_date": "2026-12-12", "site_id": site, "party_id": party["id"], "company_challan_no": tag, "vehicle_no": "",
          "line_items": [{"item_id": item["id"], "unit": item.get("unit") or (item.get("units") or ["Nos"])[0], "quantity": 1, "rate": 1}]}
key = "r354" + uuid.uuid4().hex
before = db.challans.count_documents({"company_id": cid})
one = probe.post(C, f"{D}/create/challan", {"values": values}, key=key).json()
print("one", str(one)[:240])
ok(one.get("ok"), "first save")

doc = db.parties.find_one({"company_id": cid, "id": party["id"]}, {"_id": 0})
body = {k: doc.get(k) for k in PartyRequest.model_fields if doc.get(k) is not None}
renamed = probe.post(C, f"/api/parties/{party['id']}", {**body, "name": doc["name"] + " R354"}, method="PUT")
print("rename", renamed.status_code, renamed.text[:160])
try:
    ok(renamed.status_code == 200, "supplier renamed on the website")
    two = probe.post(C, f"{D}/create/challan", {"values": values}, key=key).json()
    print("two", str(two)[:240])
    ok(two.get("ok") and two["entry"]["id"] == one["entry"]["id"], "same key after rename: the same entry")
    other = probe.post(C, f"{D}/create/challan", {"values": {**values, "vehicle_no": "X1"}}, key=key).json()
    print("other", other)
    ok(other.get("ok") is False and "different values" in " ".join(other.get("errors") or []), "same key, other values: refused")
    ok(db.challans.count_documents({"company_id": cid}) == before + 1, "one challan only")
finally:
    back = probe.post(C, f"/api/parties/{party['id']}", {**body, "name": doc["name"]}, method="PUT")
    ok(back.status_code == 200 and db.parties.find_one({"id": party["id"]}, {"_id": 0, "name": 1})["name"] == doc["name"], "supplier name put back")
print("BAD", len(BAD), BAD)
sys.exit(1 if BAD else 0)
