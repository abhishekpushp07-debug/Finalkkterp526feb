"""Guide 5.0 Masters through a real linked phone (WA2606 test company): the phone's Masters door works with the person's own rights,
the website's master addresses stay closed to the phone, another company's master cannot be touched, history says 'App se' with the phone,
and Unlink closes the Masters door at once. TEST masters only; the unit made here is removed again."""
import sys
import uuid

sys.path.insert(0, "/app/backend/tests")
sys.path.insert(0, "/app/backend/tests/owner_app_v4")
import requests  # noqa: E402
from auth_session_helper import BASE_URL, login_session, preview_pin  # noqa: E402
import probe  # noqa: E402

API = BASE_URL + "/api"
DOOR = API + "/owner-app/v1"
db = probe.db
BAD = []
wa = db.companies.find_one({"code": "WA2606"})
st = db.companies.find_one({"code": "ST7301"})
owner_phone = db.users.find_one({"company_id": wa["id"], "is_owner": True})["phone"]


def ok(cond, label, *info):
    print("PASS" if cond else "FAIL", label, *([str(x)[:200] for x in info] if not cond else []))
    cond or BAD.append(label)


def phone(owner, name):
    people = {p["name"]: p["id"] for p in owner.get(API + "/owner-app-links", timeout=60).json()["people"]}
    approved = owner.post(API + "/owner-app-links", json={"user_id": people[name]}, timeout=60).json()
    device = requests.post(DOOR + "/phone/link", json={"code": approved["code"], "device_name": "TEST Pixel 8"}, timeout=60).json()["device_key"]
    token = requests.post(DOOR + "/phone/open", json={"device_key": device, "pin": preview_pin()}, timeout=60).json()["token"]
    return {"Authorization": "Bearer " + token}, approved["link_id"]


owner = login_session("WA2606", owner_phone)
names = [p["name"] for p in owner.get(API + "/owner-app-links", timeout=60).json()["people"]]
try:
    who = next((n for n in names if db.users.find_one({"company_id": wa["id"], "name": n, "is_owner": True})), None)
    app, link = phone(owner, who) if who else (None, None)
    ok(app is not None, "the Owner can link a phone", names)
    cat = requests.get(DOOR + "/masters", headers=app, timeout=60)
    ok(cat.status_code == 200 and len(cat.json()["masters"]) == 17, "phone: masters catalog", cat.status_code)
    units = requests.get(DOOR + "/masters/unit", headers=app, timeout=60)
    ok(units.status_code == 200 and "rows" in units.json(), "phone: unit list", units.status_code)
    direct = requests.post(API + "/masters/units", json={"name": "TEST direct", "symbol": "td", "unit_type": "count"}, headers={**app, "Idempotency-Key": uuid.uuid4().hex}, timeout=60)
    ok(direct.status_code in (403, 405), "phone token cannot use the website's own master address", direct.status_code)
    tag = uuid.uuid4().hex[:5]
    made = requests.post(DOOR + "/masters/unit", json={"values": {"name": f"TEST G5P Unit {tag}", "symbol": f"p{tag}", "unit_type": "count"}},
                         headers={**app, "Idempotency-Key": "g5p-" + tag}, timeout=60)
    row = db.units.find_one({"company_id": wa["id"], "name": f"TEST G5P Unit {tag}"}, {"_id": 0, "id": 1})
    ok(made.status_code == 200 and made.json().get("ok") and row, "phone: add a unit through the website's own save", made.status_code, made.text[:150])
    audit = db.audit_logs.find_one({"company_id": wa["id"], "audit_version": 2, "module_name": "units", "record_id": row["id"]}, {"_id": 0}) if row else None
    ok(audit and audit.get("via") == "app", "history: 'App se' for the phone's save", audit)
    ok(audit and audit.get("via_phone") == "TEST Pixel 8", "history names the phone", audit and audit.get("via_phone"))
    other = db.units.find_one({"company_id": st["id"], "status": {"$ne": "deleted"}}, {"_id": 0, "id": 1, "name": 1, "symbol": 1})
    cross = requests.put(DOOR + f"/masters/unit/{other['id']}", json={"values": {"name": "TEST cross", "symbol": "x", "unit_type": "count"}, "stamp": "x"},
                         headers={**app, "Idempotency-Key": uuid.uuid4().hex}, timeout=60)
    after = db.units.find_one({"id": other["id"]}, {"_id": 0, "name": 1, "symbol": 1})
    ok(cross.status_code in (403, 404) and after["name"] == other["name"], "another company's master: not found, unchanged", cross.status_code)
    if row:
        listed = requests.get(DOOR + "/masters/unit", params={"q": f"G5P Unit {tag}"}, headers=app, timeout=60).json()["rows"]
        stamp = next((r["stamp"] for r in listed if r["id"] == row["id"]), None)
        gone = requests.delete(DOOR + f"/masters/unit/{row['id']}", params={"stamp": stamp}, headers={**app, "Idempotency-Key": uuid.uuid4().hex}, timeout=60)
        ok(gone.status_code == 200 and gone.json().get("ok"), "phone: delete the TEST unit (not in use) with its stamp", gone.status_code, gone.text[:120])
    owner.post(API + f"/owner-app-links/{link}/unlink", timeout=60)
    shut = requests.get(DOOR + "/masters/unit", headers=app, timeout=60).status_code
    shut_add = requests.post(DOOR + "/masters/unit", json={"values": {}}, headers={**app, "Idempotency-Key": uuid.uuid4().hex}, timeout=60).status_code
    ok(shut == 401 and shut_add == 401, "after Unlink: the Masters door is closed at once", shut, shut_add)
finally:
    owner.post(API + "/owner-app-links/unlink-all", timeout=60)
print("BAD", len(BAD), BAD)
sys.exit(1 if BAD else 0)
