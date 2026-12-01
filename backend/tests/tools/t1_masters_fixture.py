# T1 iter343: make TEST masters in ST7301 (arg 'make') used by the browser check of Edit/Delete/History rows; unit+category pair checks the 'still used' block
import json, sys, urllib.request
API = [l.split("=", 1)[1].strip() for l in open("/app/frontend/.env") if l.startswith("REACT_APP_BACKEND_URL")][0]
TOK = open("/tmp/tok_t1").read().strip()


def call(m, p, b=None):
    r = urllib.request.Request(API + p, method=m, data=json.dumps(b).encode() if b is not None else None,
                               headers={"Authorization": f"Bearer {TOK}", "Content-Type": "application/json", "User-Agent": "Mozilla/5.0 t1"})
    try:
        with urllib.request.urlopen(r) as x:
            return x.status, json.loads(x.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def rid(d):
    for v in d.values():
        if isinstance(v, dict) and "id" in v:
            return v["id"]
    return d.get("id")


if sys.argv[1] == "make":
    out = {}
    s, d = call("POST", "/api/masters/units", {"name": "TEST T1 Unit", "symbol": "TT1U", "unit_type": "count"}); out["unit"] = rid(d); print("unit", s)
    s, d = call("POST", "/api/masters/item-categories", {"name": "TEST T1 Cat", "kind": "material", "unit_ids": [out["unit"]]}); out["cat"] = rid(d); print("cat", s)
    s, d = call("POST", "/api/masters/labour-categories", {"name": "TEST T1 Mason", "code": "TT1", "daily_rate": 812.5, "overtime_rate": 101.25}); out["labour"] = rid(d); print("labour", s)
    s, d = call("POST", "/api/masters/hsn-codes", {"code": "99T1", "description": "TEST T1 hsn", "gst_rate": 18}); out["hsn"] = rid(d); print("hsn", s)
    s, d = call("POST", "/api/masters/vehicles", {"vehicle_no": "TS01T1X", "vehicle_type": "truck", "owner_type": "own"}); out["vehicle"] = rid(d); print("vehicle", s)
    s, d = call("POST", "/api/masters/equipment", {"name": "TEST T1 Mixer", "code": "TT1M"}); out["equipment"] = rid(d); print("equipment", s, str(d)[:200])
    print(out)
    open("/tmp/t1_masters", "w").write(json.dumps(out))
else:
    out = json.load(open("/tmp/t1_masters"))
    paths = {"cat": "item-categories", "unit": "units", "labour": "labour-categories", "hsn": "hsn-codes", "vehicle": "vehicles", "equipment": "equipment"}
    for k in ("cat", "unit", "labour", "hsn", "vehicle", "equipment"):
        if out.get(k):
            print(k, call("DELETE", f"/api/masters/{paths[k]}/{out[k]}"))
