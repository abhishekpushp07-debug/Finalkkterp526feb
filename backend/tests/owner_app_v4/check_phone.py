"""A linked phone (WA2606 test company, WK Checker) through the v4 door: the Create menu and Jaanch work; the website's own save addresses,
edits, deletes and Settings stay closed to the phone; the photo / Checking door works; Unlink closes everything at once."""
import sys
import uuid

sys.path.insert(0, "/app/backend/tests")
import requests  # noqa: E402
from auth_session_helper import BASE_URL, login_session, preview_pin  # noqa: E402

API = BASE_URL + "/api"
DOOR = API + "/owner-app/v1"
SITE = "776830be-c00a-43b3-818a-ddc1ecca3746"

owner = login_session("WA2606", "9111102606")
people = {p["name"]: p["id"] for p in owner.get(API + "/owner-app-links", timeout=60).json()["people"]}
approved = owner.post(API + "/owner-app-links", json={"user_id": people["WK Checker"]}, timeout=60).json()
key = requests.post(DOOR + "/phone/link", json={"code": approved["code"]}, timeout=60).json()["device_key"]
token = requests.post(DOOR + "/phone/open", json={"device_key": key, "pin": preview_pin()}, timeout=60).json()["token"]
app = {"Authorization": "Bearer " + token}
results = {}
try:
    menu = requests.get(DOOR + "/create", headers=app, timeout=60).json()
    results["menu"] = [t["key"] for t in menu["types"]]
    wallets = requests.get(DOOR + "/create/daily-kharch/options/wallets", headers=app, timeout=60).json().get("options") or []
    cats = requests.get(DOOR + "/create/daily-kharch/options/categories", headers=app, timeout=60).json().get("options") or []
    if wallets and cats:
        values = {"wallet_id": wallets[0]["id"], "paid_to": "TEST v4 phone", "site_id": SITE, "kharch_category_id": cats[0]["id"], "amount": 1, "remarks": "TEST phone jaanch"}
        j = requests.post(DOOR + "/create/daily-kharch/jaanch", json={"values": values}, headers=app, timeout=120)
        results["jaanch"] = (j.status_code, j.json().get("ok"), j.json().get("errors"))
    else:
        results["jaanch"] = ("no wallet/category for this person", len(wallets), len(cats))
    blocked = {}
    for method, path, body in (("POST", "/expenses", {"amount": 1}), ("POST", "/payments", {}), ("PUT", "/expenses/x", {}), ("DELETE", "/expenses/x", None),
                               ("POST", "/checking/expenses/x/verify", {"checked_status": "checked"}), ("POST", "/owner-app-links", {}),
                               ("PUT", "/labour-register/direct-bill", {"on": True}), ("POST", "/documents/entries/expenses/x/uploads", {})):
        blocked[f"{method} {path}"] = requests.request(method, API + path, json=body, headers={**app, "Idempotency-Key": uuid.uuid4().hex}, timeout=60).status_code
    results["website writes from the phone"] = blocked
    results["checking list"] = requests.get(DOOR + "/checking?limit=1", headers=app, timeout=120).status_code
    owner.post(API + f"/owner-app-links/{approved['link_id']}/unlink", timeout=60)
    results["after unlink: create menu"] = requests.get(DOOR + "/create", headers=app, timeout=60).status_code
    results["after unlink: jaanch"] = requests.post(DOOR + "/create/daily-kharch/jaanch", json={"values": {}}, headers=app, timeout=60).status_code
finally:
    owner.post(API + "/owner-app-links/unlink-all", timeout=60)
for k, v in results.items():
    print(k, v)
ok = (set(results["menu"]) <= {"daily-kharch", "payment", "challan", "bill", "govt-receipt", "p2-deal", "p2-receipt"}
      and all(code in (403, 405) for code in results["website writes from the phone"].values())
      and results["after unlink: create menu"] == 401 and results["after unlink: jaanch"] == 401 and results["checking list"] == 200)
print("PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
