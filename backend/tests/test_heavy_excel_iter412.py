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
             "after_data": {f"field_{(i * 7 + k) % 300}": k * 1.5 for k in range(i % 9)}, "password": "s3cr3t-value"} for i in range(400)]
    return {"companies": [{"id": "c", "name": "Wide Co", "code": "WC0001"}], "audit_logs": rows,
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
    job.start()
    worst = 0.0
    while job.is_alive():
        t = time.time()
        assert requests.get(f"{API}/health", timeout=10).status_code == 200
        worst = max(worst, time.time() - t)
        time.sleep(0.3)
    job.join()
    r = out["r"]
    assert r.status_code == 200 and r.content[:2] == b"PK"
    assert 'SitePe_ST7301_all_entries_' in r.headers["content-disposition"]
    assert worst < 1.0, f"website waited {worst:.2f}s while the file was made"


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
