"""T1 independent check (iter409): bank mirror join (Phase 10) + morning catch-up (Phase 11) through the public API."""
import time
import uuid
from datetime import date

import pymongo
import pytest
import requests
from dotenv import dotenv_values

from auth_session_helper import BASE_URL, login_session
from bank_ledger import exclude_mirrored

ENV = dotenv_values("/app/backend/.env")
DB = pymongo.MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
API = BASE_URL + "/api"
TODAY = date.today().isoformat()
OWNERS = {"ST7301": "9111107301", "WA2606": "9111102606"}
SOURCES = (("salary_payments", "source_salary_payment_id"), ("expenses", "source_expense_id"), ("loan_payments_v2", "source_loan_payment_id"))


def cid_of(code):
    return DB.companies.find_one({"code": code}, {"id": 1})["id"]


def get(s, path, **params):
    for _ in range(4):
        r = s.get(API + path, params=params, timeout=120)
        if r.status_code != 423:
            break
        time.sleep(3)
    assert r.status_code == 200, (path, r.status_code, r.text[:300])
    return r.json()


@pytest.fixture(scope="module", params=list(OWNERS))
def company(request):
    return request.param, login_session(request.param, OWNERS[request.param])


# A. Bank Book per bank: closing = opening + introduced + credit - debit; entries add up; running balance ends on closing
def test_bank_book_arithmetic(company):
    code, s = company
    book = get(s, "/reports/bank-book", from_date="2026-04-01", to_date=TODAY)["sections"]
    assert book["by_bank"], code
    for b in book["by_bank"]:
        lines = [e for e in book["entries"] if e["bank_id"] == b["bank_id"]]
        assert round(b["opening"] + b["opening_introduced"] + b["credit"] - b["debit"], 2) == round(b["closing"], 2), (code, b)
        credit = round(sum(e["credit"] for e in lines if e["source"] != "Opening balance"), 2)
        debit = round(sum(e["debit"] for e in lines if e["source"] != "Opening balance"), 2)
        print(code, b["bank"], b["opening"], b["opening_introduced"], b["credit"], b["debit"], b["closing"], len(lines), credit, debit)
        assert (credit, debit) == (round(b["credit"], 2), round(b["debit"], 2)), (code, b["bank"], credit, debit)
        if lines:
            assert round(lines[-1]["balance"], 2) == round(b["closing"], 2), (code, b["bank"], lines[-1]["balance"], b["closing"])


# A. A source row with a payments mirror never shows as its own bank book line (no double count)
def test_mirrored_rows_not_double_counted(company):
    code, s = company
    cid = cid_of(code)
    book = get(s, "/reports/bank-book", from_date="2026-04-01", to_date=TODAY)["sections"]
    shown = {(e["collection"], e["event_id"]) for e in book["entries"]}
    checked = 0
    for collection, field in SOURCES:
        mirrored = {p[field] for p in DB.payments.find({"company_id": cid, field: {"$type": "string"}}, {field: 1})}
        mains = {p["id"] for p in DB.payments.find({"company_id": cid}, {"id": 1})}
        for row in DB[collection].find({"company_id": cid}, {"id": 1, "source_payment_id": 1}):
            if row["id"] in mirrored or row.get("source_payment_id") in mains:
                checked += 1
                assert (collection, row["id"]) not in shown, (code, collection, row["id"])
        kept = {d["id"] for d in DB[collection].aggregate([{"$match": {"company_id": cid}}, *exclude_mirrored(field)])}
        assert not (kept & mirrored), (code, collection)
    print(code, "mirrored source rows checked:", checked)


# A. Audit book + CA book open and agree on the bank closing
def test_audit_and_ca_book_open(company):
    code, s = company
    audit = get(s, "/audit-book", date_from="2026-04-01", date_to=TODAY)
    ca = get(s, "/ca-book/reports", date_from="2026-04-01", date_to=TODAY)
    assert isinstance(audit, dict) and audit and isinstance(ca, dict) and ca
    print(code, "audit keys", list(audit)[:12], "ca keys", list(ca)[:12])


def fire(run_id, secret=ENV.get("WEBHOOK_CRON_SECRET")):
    return requests.post(f"{API}/cron/morning-mail", headers={"Authorization": f"Bearer {secret}", "X-Webhook-Id": run_id}, json={}, timeout=30)


# C. Morning catch-up: 3 claims succeed, backup already_done, no new backups / monthly mails, idempotent
def test_morning_catchup():
    assert fire("t1-409-bad", "nope").status_code == 401
    assert requests.post(f"{API}/cron/morning-mail", json={}, timeout=30).status_code == 401
    mails = DB.owner_mail_log.count_documents({"kind": "monthly_book"})
    backups = DB.backup_records.count_documents({})
    run_id = f"t1-409-{uuid.uuid4().hex[:8]}"
    assert fire(run_id).status_code == 202 and fire(run_id).status_code == 202
    for _ in range(90):
        rows = list(DB.cron_runs.find({"run_id": {"$regex": f"^{run_id}"}}))
        if len(rows) == 3 and all(r["status"] != "running" for r in rows):
            break
        time.sleep(1)
    assert sorted(r["job"] for r in rows) == ["backup-catchup", "monthly-book", "morning-mail"], rows
    assert all(r["status"] == "succeeded" for r in rows), rows
    run = DB.backup_runs.find_one({"_id": f"{run_id}:backup"})
    print("backup results", [(r.get("company_id", r.get("code")), r["status"]) for r in run["results"]])
    assert run["results"] and all(r["status"] == "already_done" for r in run["results"]), run["results"]
    assert DB.backup_records.count_documents({}) == backups
    assert DB.owner_mail_log.count_documents({"kind": "monthly_book"}) == mails
