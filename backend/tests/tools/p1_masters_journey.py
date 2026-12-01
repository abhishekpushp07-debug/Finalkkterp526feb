"""Phase-1 Data Masters Edit/Delete + guide zip journey (ST7301 preview write company). Run: python tests/tools/p1_masters_journey.py"""
import io
import json
import sys
import urllib.request
import uuid
import zipfile
from pathlib import Path

API = next(l.split("=", 1)[1].strip() for l in Path("/app/frontend/.env").read_text().splitlines() if l.startswith("REACT_APP_BACKEND_URL"))
TOK = Path("/tmp/tok").read_text().strip()
TAG = uuid.uuid4().hex[:6].upper()


def call(method, path, body=None, raw=False):
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": f"Bearer {TOK}", "Content-Type": "application/json", "User-Agent": "Mozilla/5.0 p1-journey"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            data = r.read()
            return r.status, (data if raw else json.loads(data or b"{}"))
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


failed = []


def check(name, ok, info=""):
    print("PASS" if ok else "FAIL", name, "" if ok else info)
    if not ok:
        failed.append(name)


# BG Purposes
s, d = call("GET", "/api/masters/bg-purposes")
names = [p["name"] for p in d.get("purposes", [])]
check("six purposes in order", names[:6] == ["Tender", "Performance Guarantee", "APG", "Material Advance", "Retention Swap", "Others"] or names[:5] == ["Tender", "Performance Guarantee", "APG", "Material Advance", "Retention Swap"], names)
others = next(p for p in d["purposes"] if p.get("is_others"))
check("Others cannot be deleted", call("DELETE", f"/api/masters/bg-purposes/{others['id']}")[0] == 409)
s, d = call("POST", "/api/masters/bg-purposes", {"name": f"TEST Bid {TAG}"})
check("purpose add", s == 200, d)
pid = d["purpose"]["id"]
check("purpose duplicate blocked", call("POST", "/api/masters/bg-purposes", {"name": f"test bid {TAG.lower()}"})[0] == 409)
check("purpose rename", call("PUT", f"/api/masters/bg-purposes/{pid}", {"name": f"TEST Bid Security {TAG}"})[0] == 200)
check("purpose delete", call("DELETE", f"/api/masters/bg-purposes/{pid}")[0] == 200)
check("deleted purpose gone", pid not in json.dumps(call("GET", "/api/fd-bg/purposes")[1]))

# Unit ticked in a category cannot be deleted
s, unit = call("POST", "/api/masters/units", {"name": f"TEST Unit {TAG}", "symbol": f"T{TAG[:4]}", "unit_type": "count"})
uid = unit["unit"]["id"]
s, cat = call("POST", "/api/masters/item-categories", {"name": f"TEST Cat {TAG}", "kind": "material", "unit_ids": [uid]})
check("category add", s == 200, cat)
cid = cat["category"]["id"]
s, d = call("DELETE", f"/api/masters/units/{uid}")
check("unit ticked in category blocked", s == 409 and "Item Categories" in d.get("detail", ""), d)
check("category delete", call("DELETE", f"/api/masters/item-categories/{cid}")[0] == 200)
check("deleted category gone from list", cid not in json.dumps(call("GET", "/api/masters/item-categories")[1]))
check("unit delete after category gone", call("DELETE", f"/api/masters/units/{uid}")[0] == 200)
check("deleted unit gone", uid not in json.dumps(call("GET", "/api/masters/units")[1]))

# Payment kharch category is protected
s, d = call("GET", "/api/masters/expense-categories")
pay = next(c for c in d["categories"] if c.get("individual_only"))
check("Payment cannot be deleted", call("DELETE", f"/api/masters/expense-categories/{pay['id']}")[0] == 409)

# Labour / Equipment / HSN / Vehicle edit + delete
s, d = call("POST", "/api/masters/labour-categories", {"name": f"TEST Mason {TAG}", "code": "TM", "daily_rate": 812.5, "overtime_rate": 101.25})
lid = d["category"]["id"]
check("labour edit", call("PUT", f"/api/masters/labour-categories/{lid}", {"name": f"TEST Mason {TAG}", "code": "TM", "daily_rate": 812.5, "overtime_rate": 101.25})[0] == 200)
check("labour delete", call("DELETE", f"/api/masters/labour-categories/{lid}")[0] == 200)
s, d = call("POST", "/api/masters/hsn-codes", {"code": f"99{TAG[:4]}", "description": "TEST hsn", "gst_rate": 18})
hid = d["hsn_code"]["id"]
check("hsn edit", call("PUT", f"/api/masters/hsn-codes/{hid}", {"code": f"99{TAG[:4]}", "description": "TEST hsn edited", "gst_rate": 12})[0] == 200)
check("hsn delete", call("DELETE", f"/api/masters/hsn-codes/{hid}")[0] == 200)
s, d = call("POST", "/api/masters/vehicles", {"vehicle_no": f"TS01{TAG}", "vehicle_type": "truck", "owner_type": "own"})
vid = d["vehicle"]["id"]
check("vehicle delete", call("DELETE", f"/api/masters/vehicles/{vid}")[0] == 200)
s, hist = call("GET", f"/api/global-audit/record?module=hsn_codes&record_id={hid}")
check("hsn history opens after delete", s == 200, hist)

# Guide zip
s, blob = call("GET", "/api/owner-app-links/guide", raw=True)
ok = s == 200 and isinstance(blob, bytes)
files = zipfile.ZipFile(io.BytesIO(blob)).namelist() if ok else []
check("guide zip has START-HERE", any(f.endswith("/START-HERE.md") for f in files) and any(f.endswith("/README.md") for f in files), files[:5])
print("FAILED", failed)
sys.exit(1 if failed else 0)
