"""Phase-1 FD/BG rules journey (ST7301 preview write company). Run: python tests/tools/p1_fdbg_journey.py"""
import json
import os
import sys
import urllib.request
import uuid

API = [l.split("=", 1)[1].strip() for l in open("/app/frontend/.env") if l.startswith("REACT_APP_BACKEND_URL")][0]
TOK = open("/tmp/tok").read().strip()
TAG = uuid.uuid4().hex[:6].upper()


def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": f"Bearer {TOK}", "Content-Type": "application/json", "User-Agent": "Mozilla/5.0 p1-journey"})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  -> {info}" if not ok else ""))
    if not ok:
        check.failed += 1
check.failed = 0

sites = call("GET", "/api/sites?limit=50")[1]
sites = sites.get("sites") or sites.get("data") or sites
site = next(s for s in sites if s["name"] == "S1 Site")["id"]
other = next(s for s in sites if s["name"] == "Lock Test Site")["id"]
bank = call("GET", "/api/bank-accounts")[1]
bank = (bank.get("bank_accounts") or bank.get("data") or bank.get("accounts") or bank)[0]["id"]
purposes = call("GET", "/api/fd-bg/purposes")[1]["purposes"]
check("six purposes in order", [p["name"] for p in purposes][:6] == ["Tender", "Performance Guarantee", "APG", "Material Advance", "Retention Swap", "Others"])
tender = purposes[0]["id"]
others = next(p["id"] for p in purposes if p["is_others"])

fd_body = {"site_id": site, "bank_account_id": bank, "fd_number": f"TESTFD{TAG}", "principal_amount": 100000.5, "start_date": "2026-11-01",
           "maturity_date": "2027-11-01", "funding_basis": "record_only"}
s, fd = call("POST", "/api/fd-bg/fd", fd_body)
check("create record-only FD", s == 200, fd)
fd_id = fd["fd"]["id"]
s, free = call("GET", f"/api/fd-bg/free-fds?site_id={site}")
check("free list has the new record-only FD marked", any(f["id"] == fd_id and f["record_only"] for f in free["fds"]), free)
s, free_other = call("GET", f"/api/fd-bg/free-fds?site_id={other}")
check("other site's free list does not show it", all(f["id"] != fd_id for f in free_other["fds"]))

bg_body = {"site_id": site, "bg_number": f"TESTBG{TAG}", "bank_account_id": bank, "bg_amount": 50000.25, "issue_date": "2026-11-05",
           "expiry_date": "2027-11-05", "purpose_id": tender}
s, r = call("POST", "/api/fd-bg/bg", bg_body)
check("BG without FD rejected", s == 400, (s, r))
s, r = call("POST", "/api/fd-bg/bg", {**bg_body, "linked_fd_id": fd_id, "site_id": other})
check("BG on another site's FD rejected", s in (400, 409), (s, r))
s, r = call("POST", "/api/fd-bg/bg", {**bg_body, "linked_fd_id": fd_id, "purpose_id": None})
check("BG without purpose rejected", s == 400, (s, r))
s, r = call("POST", "/api/fd-bg/bg", {**bg_body, "linked_fd_id": fd_id, "purpose_id": others})
check("Others without note rejected", s == 400, (s, r))
s, bg = call("POST", "/api/fd-bg/bg", {**bg_body, "linked_fd_id": fd_id})
check("BG with free FD + purpose created", s == 200 and bg["bg"]["purpose_name"] == "Tender", (s, bg))
bg_id = bg["bg"]["id"]
s, r = call("POST", "/api/fd-bg/bg", {**bg_body, "bg_number": f"TESTBG{TAG}2", "linked_fd_id": fd_id})
check("second BG on same FD rejected (one FD one BG)", s == 409, (s, r))
s, free = call("GET", f"/api/fd-bg/free-fds?site_id={site}")
check("FD no longer free", all(f["id"] != fd_id for f in free["fds"]))
s, free = call("GET", f"/api/fd-bg/free-fds?site_id={site}&bg_id={bg_id}")
check("FD free again when editing its own BG", any(f["id"] == fd_id for f in free["fds"]))

s, r = call("POST", f"/api/fd-bg/fd/{fd_id}/delete", {"reason": "test delete linked"})
check("FD linked to BG cannot be deleted", s == 409 and "BG" in r.get("detail", ""), (s, r))
s, r = call("PUT", f"/api/fd-bg/fd/{fd_id}", {**fd_body, "site_id": other})
check("FD backing a BG cannot change site", s == 409, (s, r))
s, r = call("PUT", f"/api/fd-bg/fd/{fd_id}", {**fd_body, "notes": "edited note", "principal_amount": 100001.75})
check("FD edit ok", s == 200 and r["fd"]["checked_status"] == "unchecked", (s, r))
s, r = call("PUT", f"/api/fd-bg/bg/{bg_id}", {**bg_body, "linked_fd_id": fd_id, "purpose_id": others, "purpose_note": "Mobilisation", "bg_amount": 60000.5})
check("BG edit to Others with note ok", s == 200 and r["bg"]["purpose_note"] == "Mobilisation", (s, r))
s, r = call("PUT", f"/api/fd-bg/bg/{bg_id}", {**bg_body, "linked_fd_id": None})
check("BG edit cannot drop its FD", s == 400, (s, r))
s, lst = call("GET", f"/api/fd-bg/bg?purpose_id={others}")
check("BG list filters by purpose", any(b["id"] == bg_id for b in lst["bgs"]), lst.get("total"))
s, rep = call("GET", f"/api/fd-bg-reports/bg-summary?purpose_ids={tender}")
check("BG report purpose filter excludes it", s == 200 and bg_id not in json.dumps(rep), s)
s, rep = call("GET", f"/api/fd-bg-reports/bg-summary?purpose_ids={others}")
check("BG report purpose filter keeps it", s == 200 and bg_id in json.dumps(rep), s)

s, r = call("POST", f"/api/fd-bg/bg/{bg_id}/delete", {"reason": ""})
check("delete needs a reason", s in (400, 422), (s, r))
s, r = call("POST", f"/api/fd-bg/bg/{bg_id}/delete", {"reason": "TEST journey delete"})
check("BG delete ok", s == 200, (s, r))
s, r = call("GET", f"/api/fd-bg/bg/{bg_id}")
check("deleted BG gone from detail", s == 404, s)
s, pend = call("GET", "/api/checking/pending?modules=fd_bg_deleted")
s2, hist = call("GET", f"/api/global-audit/record?module=bg_master&record_id={bg_id}")
check("deleted BG history still opens", s2 == 200 and len(hist.get("events", [])) >= 2, (s2, str(hist)[:200]))
s, r = call("POST", f"/api/fd-bg/fd/{fd_id}/delete", {"reason": "TEST journey delete fd"})
check("FD delete ok after its BG is gone", s == 200, (s, r))
s, lst = call("GET", "/api/fd-bg/fd")
check("deleted FD gone from list", all(f["id"] != fd_id for f in lst["fds"]))
print("FAILED", check.failed)
sys.exit(1 if check.failed else 0)
