# T1 iter343: make (arg 'make') or remove (arg 'clean') a TEST FD + Tender BG in ST7301 for the FD&BG report purpose filter check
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


SITE = "4784f552-7518-428b-9b16-f7ef423f3cf7"  # S1 Site 230741
if sys.argv[1] == "make":
    bank = call("GET", "/api/bank-accounts")[1]
    bank = (bank.get("bank_accounts") or bank.get("data") or bank.get("accounts") or bank)[0]["id"]
    tender = call("GET", "/api/fd-bg/purposes")[1]["purposes"][0]
    s, fd = call("POST", "/api/fd-bg/fd", {"site_id": SITE, "bank_account_id": bank, "fd_number": "TEST-T1-FD2", "principal_amount": 1000.5,
                                         "start_date": "2026-12-01", "maturity_date": "2027-12-01", "funding_basis": "record_only"})
    print("fd", s, fd.get("fd", {}).get("id"))
    s, bg = call("POST", "/api/fd-bg/bg", {"site_id": SITE, "bg_number": "TEST-T1-BG2", "bank_account_id": bank, "bg_amount": 500.25, "issue_date": "2026-12-01",
                                         "expiry_date": "2027-11-30", "purpose_id": tender["id"], "linked_fd_id": fd["fd"]["id"]})
    print("bg", s, bg.get("bg", {}).get("id"), tender["name"])
    open("/tmp/t1_fx", "w").write(json.dumps({"fd": fd["fd"]["id"], "bg": bg["bg"]["id"]}))
    # API negative spot checks
    s, r = call("POST", "/api/fd-bg/fd/" + fd["fd"]["id"] + "/delete", {"reason": "TEST T1 linked"})
    print("delete linked FD ->", s, r.get("detail"))
    s, r = call("POST", "/api/fd-bg/bg/" + bg["bg"]["id"] + "/delete", {"reason": "ab"})
    print("delete BG with 2-letter reason ->", s, r.get("detail"))
else:
    fx = json.load(open("/tmp/t1_fx"))
    print("bg del", call("POST", f"/api/fd-bg/bg/{fx['bg']}/delete", {"reason": "TEST T1 cleanup"}))
    print("fd del", call("POST", f"/api/fd-bg/fd/{fx['fd']}/delete", {"reason": "TEST T1 cleanup"}))
