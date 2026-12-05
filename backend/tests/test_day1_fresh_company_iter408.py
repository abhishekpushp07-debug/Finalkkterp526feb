"""Phase 11 (1 January 2027 readiness): a brand-new company's first day, through the real preview API.
Masters (project, site, unit, category, item, supplier, bank with a dated opening) -> challan -> bill -> bank payment, then the
money books agree: ledger, outstanding, stock, Bank Book (running balance ends on the closing), Checking queue, dashboard, owner app.
Company DA2698 'Day One Rehearsal' (fictional, test_credentials.md). Every run uses its own new masters (TAG)."""
import json
import uuid
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from auth_session_helper import BASE_URL, login_session

DAY1 = json.loads(Path("/app/test_reports/day1_company.json").read_text())
API = BASE_URL + "/api"
TODAY = datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()
TAG = uuid.uuid4().hex[:5].upper()


@pytest.fixture(scope="module")
def owner():
    return login_session(DAY1["code"], DAY1["phone"])


def ok(r):
    assert r.status_code == 200, f"{r.request.method} {r.url} {r.status_code} {r.text[:300]}"
    return r.json()


@pytest.fixture(scope="module")
def day(owner):
    post = lambda path, body: ok(owner.post(API + path, json=body, timeout=60))
    project = post("/projects", {"name": f"Day1 Project {TAG}", "code": f"D1P{TAG}"})["project"]
    site = post("/sites", {"project_id": project["id"], "name": f"Day1 Site {TAG}", "code": f"D1S{TAG}"})["site"]
    unit = post("/masters/units", {"name": f"Bag {TAG}", "symbol": f"bg{TAG.lower()}", "unit_type": "count"})["unit"]
    cat = post("/masters/item-categories", {"name": f"Cement {TAG}", "kind": "material", "unit_ids": [unit["id"]]})["category"]
    item = post("/items", {"name": f"OPC {TAG}", "unit": unit["symbol"], "category_id": cat["id"]})["item"]
    party = post("/parties", {"party_type": "supplier", "name": f"TEST Day1 Supplier {TAG}", "assigned_site_id": site["id"],
                              "item_category_ids": [cat["id"]]})["party"]
    bank = post("/bank-accounts", {"bank_name": f"Day1 Bank {TAG}", "account_name": "Day One", "account_no": f"9{uuid.uuid4().int % 10**11:011d}",
                                   "ifsc_code": "SBIN0000001", "opening_balance": 100000, "opening_balance_date": TODAY})["account"]
    challan = post("/challans", {"challan_date": TODAY, "site_id": site["id"], "party_id": party["id"], "party_type": "supplier",
                                 "company_challan_no": f"D1-{TAG}", "line_items": [{"item_id": item["id"], "item_name": item["name"],
                                 "unit": unit["symbol"], "quantity": 10, "rate": 400, "amount": 4000}]})["challan"]
    ok(owner.post(f"{API}/challans/{challan['id']}/approve", timeout=60))
    bill = post(f"/challans/{challan['id']}/convert-to-bill", {"bill_date": TODAY})["bill"]
    payment = post("/payments", {"payment_date": TODAY, "payment_type": "supplier", "site_id": site["id"], "party_id": party["id"],
                                 "party_type": "supplier", "bank_account_id": bank["id"], "amount": 1500, "reference_no": f"UTR{TAG}"})["payment"]
    return {"site": site, "item": item, "party": party, "bank": bank, "bill": bill, "payment": payment}


def test_party_ledger_and_outstanding(owner, day):
    ledger = ok(owner.get(f"{API}/ledgers/{day['party']['id']}", params={"to_date": TODAY}, timeout=60))
    assert [(e["type"], e["debit"], e["credit"]) for e in ledger["entries"]] == [("bill", 4000.0, 0), ("payment", 0, 1500.0)]
    assert ledger["summary"]["closing_balance"] == 2500.0 and ledger["summary"]["settlement_status"] == "DUE"
    rows = ok(owner.get(f"{API}/outstanding/payables", timeout=60))["data"]
    row = next(r for r in rows if r["party_id"] == day["party"]["id"])
    assert (row["total_billed"], row["total_paid"], row["pending"]) == (4000.0, 1500.0, 2500.0)


def test_stock_on_site(owner, day):
    stocks = ok(owner.get(f"{API}/inventory/stock", params={"site_id": day["site"]["id"]}, timeout=60))["stocks"]
    row = next(s for s in stocks if s["item_id"] == day["item"]["id"])
    assert (row["quantity"], row["value"]) == (10.0, 4000.0)


def test_bank_book_running_balance_ends_on_closing(owner, day):
    book = ok(owner.get(f"{API}/reports/bank-book", params={"from_date": "2026-04-01", "to_date": TODAY}, timeout=60))["sections"]
    bank = next(b for b in book["by_bank"] if b["bank_id"] == day["bank"]["id"])
    assert (bank["opening_introduced"], bank["debit"], bank["closing"]) == (100000.0, 1500.0, 98500.0)
    lines = [e for e in book["entries"] if e["bank_id"] == day["bank"]["id"]]
    assert [(e["source"], e["credit"], e["debit"], e["balance"]) for e in lines] == [
        ("Opening balance", 100000.0, 0.0, 100000.0), ("Payment", 0.0, 1500.0, 98500.0)]
    later = ok(owner.get(f"{API}/reports/bank-book", params={"from_date": "2099-01-01", "to_date": "2099-01-31"}, timeout=60))["sections"]
    after = next(b for b in later["by_bank"] if b["bank_id"] == day["bank"]["id"])
    assert (after["opening"], after["opening_introduced"], after["closing"]) == (98500.0, 0.0, 98500.0)
    assert not [e for e in later["entries"] if e["bank_id"] == day["bank"]["id"]]


def test_checking_queue_and_dashboard(owner, day):
    queue = ok(owner.get(f"{API}/checking/pending", timeout=60))["entries"]
    ids = {e["id"] for e in queue}
    assert {day["bill"]["id"], day["payment"]["id"]} <= ids
    stats = ok(owner.get(f"{API}/dashboard/stats", timeout=60))
    assert stats["bills"]["total"] >= 1 and stats["payments"]["total"] >= 1 and stats["total_unchecked"] >= 2
    # every DA2698 challan is converted: its check rides on the bill, so "pending verification" does not count it (same as Checking)
    assert stats["challans"]["total"] >= 1 and stats["challans"]["unchecked"] == 0
    assert stats["total_unchecked"] == sum(stats[k]["unchecked"] for k in ("bills", "payments", "expenses"))


def test_owner_app_ties(owner, day):
    check = ok(owner.get(f"{API}/owner-app/v1/check", timeout=120))
    assert check["ok"] is True, [r["report"]["id"] for r in check["reports"] if not r.get("ok")]
