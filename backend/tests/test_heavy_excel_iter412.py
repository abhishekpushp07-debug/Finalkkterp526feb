"""Speed pocket 1 (2026-12-05): the all-entries Excel is the same file, made faster, in a helper process, and the website stays quick meanwhile."""
import io
import os
import re
import sys
import threading
import time
import zipfile

import pytest
import requests

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from auth_session_helper import login_session

import data_workbook

API = "http://localhost:8001/api"


STAMP = re.compile(rb"\d{2} [A-Z][a-z]{2} \d{4}, \d{2}:\d{2} [AP]M IST")


def parts(data):
    z = zipfile.ZipFile(io.BytesIO(data))
    return {n: STAMP.sub(b"T", z.read(n)) for n in z.namelist() if n != "docProps/core.xml"}


def wide_docs():
    rows = [{"id": f"r{i}", "company_id": "c", "action": "edit", "created_at": "2026-12-01T10:00:00",
             "details": {f"field_{(i * 7 + k) % 300}": k * 1.5 for k in range(i % 9)}, "password": "s3cr3t-value"} for i in range(400)]
    return {"companies": [{"id": "c", "name": "Wide Co", "code": "WC0001"}], "expenses": rows,
            "bills": [{"id": "b1", "company_id": "c", "bill_no": "B-1", "items": [{"item_id": "i1", "quantity": 2}]}]}


def test_sparse_sheet_writes_the_same_file_as_xlsxwriter(monkeypatch):
    docs = wide_docs()
    fast = data_workbook.build(docs, docs["companies"][0], "proof")
    monkeypatch.setattr(data_workbook, "SHEET_CLASS", None)
    plain = data_workbook.build(docs, docs["companies"][0], "proof")
    a, b = parts(fast), parts(plain)
    assert set(a) == set(b)
    assert [n for n in a if a[n] != b[n]] == []
    assert b"s3cr3t-value" not in a["xl/sharedStrings.xml"]


@pytest.fixture(scope="module")
def owner():
    return login_session("ST7301", "9111107301")


def test_live_excel_keeps_the_website_quick(owner):
    out = {}

    def make():
        out["r"] = owner.get(f"{API}/admin/backups/live/excel", timeout=120)
    job = threading.Thread(target=make)
    began = time.time()
    job.start()
    worst = 0.0
    while job.is_alive():
        t = time.time()
        assert requests.get(f"{API}/health", timeout=10).status_code == 200
        worst = max(worst, time.time() - t)
        time.sleep(0.3)
    job.join()
    took = time.time() - began
    r = out["r"]
    assert r.status_code == 200 and r.content[:2] == b"PK"
    assert 'SitePe_ST7301_all_entries_' in r.headers["content-disposition"]
    assert worst < 1.0, f"website waited {worst:.2f}s while the file was made"
    assert took < 15, f"all-entries Excel took {took:.1f}s (about 7 s since the compact History sheet)"


def test_backup_excel_and_refusals(owner):
    backups = owner.get(f"{API}/admin/backups/list", timeout=60).json()["segments"]
    ready = next(b for s in backups for b in s["backups"] if b["status"] == "ready")
    r = owner.get(f"{API}/admin/backups/{ready['id']}/excel", timeout=120)
    assert r.status_code == 200 and r.content[:2] == b"PK" and "SitePe_ST7301_backup_" in r.headers["content-disposition"]
    checker = login_session("ST7301", "9111107303")
    assert checker.get(f"{API}/admin/backups/live/excel", timeout=60).status_code == 403
    assert owner.get(f"{API}/admin/backups/not-a-backup/excel", timeout=60).status_code == 404


def test_a_file_waiting_too_long_gets_a_clear_try_again(monkeypatch):
    import asyncio

    from fastapi import HTTPException

    import heavy_work

    async def busy():
        gate = asyncio.Semaphore(1)
        monkeypatch.setattr(heavy_work, "_gate", gate)
        monkeypatch.setattr(heavy_work, "WAIT_FOR_TURN", 0.2)
        await gate.acquire()   # another file is being made
        with pytest.raises(HTTPException) as refused:
            await heavy_work.run(heavy_work.backup_book, b"", "x")
        gate.release()
        return refused.value
    error = asyncio.run(busy())
    assert error.status_code == 503 and "try again" in error.detail


def test_history_sheet_is_one_short_line_per_change():
    import openpyxl
    logs = [
        {"id": "h1", "company_id": "c", "audit_version": 2, "user_name": "Asha", "action": "updated", "module_name": "bills", "record_id": "b1",
         "site_id": "s1", "old_values": {"bill_no": "B-1"}, "new_values": {"bill_no": "B-1"}, "ip_address": "10.0.0.1",
         "changed_fields": {"grand_total": {"old": 100.0, "new": 150.0}, "updated_at": {"old": "x", "new": "y"}, "pin_hash": {"old": "a", "new": "b"}},
         "created_at": "2026-12-01T10:00:00+00:00"},
        {"id": "h2", "company_id": "c", "entity_type": "party", "entity_id": "p1", "action": "create", "user_name": "Asha", "before_data": None,
         "after_data": {"name": "Ravi Traders", "phone": "99", "password": "s3cr3t-value"}, "changes": None, "created_at": "2026-12-02T10:00:00+00:00"},
        {"id": "h3", "company_id": "c", "module": "auth", "action": "login", "user_name": "Asha", "created_at": "2026-12-03T10:00:00+00:00"},
        {"id": "h4", "company_id": "c", "audit_version": 2, "user_name": "Asha", "action": "updated", "module_name": "parties", "record_id": "p1",
         "old_values": None, "new_values": {"name": "Ravi Traders"}, "changed_fields": {"pf_enabled": {"old": True, "new": False}},
         "created_at": "2026-12-04T10:00:00+00:00"},
        {"id": "h5", "company_id": "c", "audit_version": 2, "user_name": "Asha", "action": "updated", "module_name": "bills", "record_id": "b1",
         "changed_fields": {"updated_at": {"old": "x", "new": "y"}}, "created_at": "2026-12-05T10:00:00+00:00"},
    ]
    docs = {"companies": [{"id": "c", "name": "H Co", "code": "HC0001"}], "sites": [{"id": "s1", "company_id": "c", "name": "Site One"}],
            "bills": [{"id": "b1", "company_id": "c", "bill_no": "B-1"}], "audit_logs": logs}
    wb = openpyxl.load_workbook(io.BytesIO(data_workbook.build(docs, docs["companies"][0], "proof")), read_only=True)
    rows = [r for r in wb["History"].iter_rows(values_only=True)]
    assert rows[0] == ("When", "Who", "Action", "Module", "Entry", "Site", "What Changed", "IP Address", "Entry Record ID", "Change ID")
    assert len(rows) == 6
    assert rows[1][2:8] == ("Updated", "Bills", "B-1", "Site One", "Grand Total: 100.00 → 150.00", "10.0.0.1")
    assert rows[2][2:5] == ("Created", "Parties", "Ravi Traders") and rows[2][6] == "Name: Ravi Traders; Phone: 99"
    assert rows[3][2] == "Login" and rows[3][6] is None
    assert rows[4][3:7] == ("Parties", "Ravi Traders", None, "Pf Enabled: Yes → No")   # 'party' (old log) and 'parties' share one name
    assert rows[2][3] == "Parties" and rows[5][6] == "Only time stamp / counter changed"
    text = " ".join(str(v) for r in rows for v in r)
    assert "s3cr3t-value" not in text and "Pin" not in text
