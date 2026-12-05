"""Lean trial 1 (read-only): Final-Rejected bills / payments count nowhere; Pending (unchecked) and Second Opinion (flagged) do.
For every company that has a final Rejected bill or payment, every party it touches:
  ledger   : Rejected entries absent from the party ledger rows; unchecked / flagged / checked entries present
  export   : the ledger Excel holds the same rows: Rejected numbers absent, every counting row's ledger ref present
  balance  : Site parties (concurrent-parties) balance = minus the ledger closing
  list     : the Bills / Payments list still shows the Rejected entry, named rejected (lists keep it)
Prints counts + at most 12 problem lines (masked). Exit 1 when any problem.  usage: trial_rejected.py [CODE ...]"""
import io
import os
import sys
import zipfile

from dotenv import load_dotenv
from pymongo import MongoClient

sys.path.insert(0, "/app/backend/tests")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from auth_session_helper import login_session
from mask import show

load_dotenv("/app/backend/.env")
API = "http://localhost:8001/api"
OWNERS = {"ST7301": "9111107301", "WA2606": None, "NI0901": None}
END = "2027-03-31"


def owner_phone(db, cid, code):
    if OWNERS.get(code):
        return OWNERS[code]
    u = db.users.find_one({"company_id": cid, "is_owner": True, "status": {"$ne": "inactive"}}, {"_id": 0, "phone": 1})
    return u and u.get("phone")


def entries(db, cid, party_id):
    """Bills and payments of one party, as the ledger should see them: (id, number, status)."""
    rows = []
    for coll, no in (("bills", "bill_no"), ("payments", "payment_no")):
        q = {"company_id": cid, "party_id": party_id, "status": {"$nin": ["cancelled", "deleted"]}}
        if coll == "bills":
            q["bill_type"] = {"$ne": "site_transfer_bill"}
        for d in db[coll].find(q, {"_id": 0, "id": 1, no: 1, "checked_status": 1, "source_loan_payment_id": 1, "amount": 1, "grand_total": 1}):
            rows.append((coll, d["id"], d.get(no) or "", d.get("checked_status") or "unchecked", d))
    return rows


def xlsx_text(content):
    with zipfile.ZipFile(io.BytesIO(content)) as z:
        return " ".join(z.read(n).decode("utf-8", "ignore") for n in z.namelist() if n.endswith(".xml"))


def trial(db, code, problems, counts):
    company = db.companies.find_one({"code": code}, {"_id": 0, "id": 1})
    cid = company["id"]
    phone = owner_phone(db, cid, code)
    if not phone:
        problems.append(f"{code}: no owner to sign in")
        return
    s = login_session(code, phone)
    parties = {d["party_id"] for coll in ("bills", "payments")
               for d in db[coll].find({"company_id": cid, "checked_status": "rejected"}, {"_id": 0, "party_id": 1}) if d.get("party_id")}
    concurrent = s.get(f"{API}/simple-reports/company/concurrent-parties", params={"date_from": "2026-04-01", "date_to": END, "site_ids": "all"}, timeout=180)
    balances = {p["party_id"]: p["balance"] for p in concurrent.json().get("parties", [])} if concurrent.status_code == 200 else {}
    for pid in sorted(parties):
        led = s.get(f"{API}/ledgers/{pid}", params={"to_date": END, "page_size": 10000}, timeout=120)
        if led.status_code != 200:
            problems.append(f"{code} ledger {pid[:8]} HTTP {led.status_code}")
            continue
        data = led.json()
        seen = {r.get("entity_id") for r in data["entries"]}
        refs = {r.get("entity_id"): r.get("ref_no") for r in data["entries"]}
        xl = s.get(f"{API}/ledgers/{pid}/export/excel", params={"to_date": END}, timeout=120)
        text = xlsx_text(xl.content) if xl.status_code == 200 else ""
        counts["parties"] += 1
        for coll, eid, number, status, doc in entries(db, cid, pid):
            rejected = status == "rejected"
            counts["rejected" if rejected else status] += 1
            if rejected and eid in seen:
                problems.append(f"{code} ledger shows REJECTED {coll} {number}")
            if not rejected and eid not in seen and not doc.get("source_loan_payment_id"):
                counts["counting_not_in_ledger"] += 1
                problems.append(f"{code} ledger misses {status} {coll} {number}")
            if text and number and len(number) > 4:
                if rejected and number in text:
                    problems.append(f"{code} excel shows REJECTED {coll} {number}")
                ref = refs.get(eid) or ""
                if not rejected and eid in seen and len(ref) > 4 and ref not in text:
                    problems.append(f"{code} excel misses {status} {coll} {number} (ledger ref {ref})")
        if xl.status_code != 200:
            problems.append(f"{code} excel {pid[:8]} HTTP {xl.status_code}")
        if pid in balances and abs(balances[pid] + data["summary"]["closing_balance"]) > 1:
            problems.append(f"{code} Site parties balance {balances[pid]} != -ledger closing {data['summary']['closing_balance']} ({pid[:8]})")
        counts["balance_checked"] += pid in balances
    for coll, no, path in (("bills", "bill_no", "/bills"), ("payments", "payment_no", "/payments")):
        one = db[coll].find_one({"company_id": cid, "checked_status": "rejected"}, {"_id": 0, "id": 1, no: 1, "party_id": 1})
        if not one:
            continue
        listed = s.get(API + path, params={"party_id": one["party_id"], "limit": 500}, timeout=60).json()
        row = next((r for r in listed.get(coll, []) if r.get("id") == one["id"]), None)
        counts["list_checked"] += 1
        if not row or row.get("checked_status") != "rejected":
            problems.append(f"{code} {coll} list does not show Rejected {one.get(no)} as rejected")


def main(codes):
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    codes = codes or sorted({db.companies.find_one({"id": d["_id"]}, {"code": 1})["code"] for coll in ("bills", "payments")
                             for d in db[coll].aggregate([{"$match": {"checked_status": "rejected"}}, {"$group": {"_id": "$company_id"}}])})
    problems, counts = [], {k: 0 for k in ("parties", "rejected", "unchecked", "flagged", "checked", "counting_not_in_ledger", "balance_checked", "list_checked")}
    for code in codes:
        trial(db, code, problems, counts)
    print("companies", codes, "counts", counts)
    print("problems", len(problems))
    if problems:
        print(show(problems, 12))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
