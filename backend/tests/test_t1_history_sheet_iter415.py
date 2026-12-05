"""T1 iter415: compact History sheet (10 columns) in live + backup Excel over the PUBLIC url, speed, refusals,
and the rule-change Excel / lender statements opening quickly. Read-only except the normal export audit rows."""
import io
import os
import re
import sys
import threading
import time

import openpyxl
import pytest
import requests
from dotenv import load_dotenv
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from auth_session_helper import BASE_URL, login_session

load_dotenv("/app/backend/.env")
API = f"{BASE_URL}/api"
DB = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
HEAD = ("When", "Who", "Action", "Module", "Entry", "Site", "What Changed", "IP Address", "Entry Record ID", "Change ID")
SECRET_VAL = re.compile(r"\$2[aby]\$\d\d\$|eyJ[A-Za-z0-9_-]{10,}\.|pbkdf2|argon2")
OUT = {}


@pytest.fixture(scope="module")
def owner():
    return login_session("ST7301", "9111107301")


@pytest.fixture(scope="module")
def checker():
    return login_session("ST7301", "9111107303")


def cid():
    return DB.companies.find_one({"code": "ST7301"})["id"]


def history_of(data):
    wb = openpyxl.load_workbook(io.BytesIO(data), read_only=True)
    return wb.sheetnames, list(wb["History"].iter_rows(values_only=True))


def check_history(rows, low, high):
    assert rows[0] == HEAD, rows[0]
    assert all(len(r) == 10 for r in rows)
    n = len(rows) - 1
    assert low <= n <= high, (low, n, high)
    assert all(hasattr(r[0], "year") for r in rows[1:]), "When must be a date-time cell"
    acts = {r[2] for r in rows[1:]}
    assert {"Created", "Updated", "Login"} <= acts, acts
    blob = "\n".join(str(c) for r in rows[1:] for c in r if c)
    assert not SECRET_VAL.search(blob)
    upd = [r[6] for r in rows[1:] if r[2] == "Updated" and r[6] and r[6] != "Only time stamp / counter changed"]
    assert upd and sum("→" in u for u in upd) / len(upd) > 0.95


# Live Excel: 10-column History, rows = audit count at export, ~7 s, website stays quick
def test_live_excel_history_and_speed(owner):
    before = DB.audit_logs.count_documents({"company_id": cid()})
    out, health = {}, []

    def make():
        t = time.time()
        out["r"] = owner.get(f"{API}/admin/backups/live/excel", timeout=200)
        out["t"] = time.time() - t
    job = threading.Thread(target=make)
    job.start()
    time.sleep(0.5)
    while job.is_alive():
        t = time.time()
        assert requests.get(f"{API}/health", timeout=20).status_code == 200
        health.append(time.time() - t)
        time.sleep(0.3)
    job.join()
    after = DB.audit_logs.count_documents({"company_id": cid()})
    r = out["r"]
    assert r.status_code == 200 and r.content[:2] == b"PK", r.text[:300]
    names, rows = history_of(r.content)
    print(f"live {out['t']:.1f}s {len(r.content)/1e6:.2f}MB health max {max(health or [0]):.2f}s rows {len(rows)-1} audit {before}->{after} sheets {len(names)}")
    OUT["live_names"] = names
    assert names[0] == "Read Me" and "History" in names  # extra collections follow History, same as the old code
    check_history(rows, before, after)
    assert out["t"] < 12 and len(r.content) < 6e6
    assert max(health or [0]) < 1.0


# Backup Excel: same 10 columns
def test_backup_excel_history(owner):
    segs = owner.get(f"{API}/admin/backups/list", timeout=60).json()["segments"]
    ready = next(b for s in segs for b in s["backups"] if b["status"] == "ready")
    t = time.time()
    r = owner.get(f"{API}/admin/backups/{ready['id']}/excel", timeout=200)
    took = time.time() - t
    assert r.status_code == 200 and r.content[:2] == b"PK", r.text[:300]
    names, rows = history_of(r.content)
    print(f"backup {ready['id']} {took:.1f}s {len(r.content)/1e6:.2f}MB rows {len(rows)-1}")
    assert rows[0] == HEAD and all(len(x) == 10 for x in rows)
    assert all(hasattr(x[0], "year") for x in rows[1:])
    assert not SECRET_VAL.search("\n".join(str(c) for x in rows for c in x if c))
    assert names[0] == "Read Me" and "History" in names  # extra collections follow History, same as the old code
    assert took < 10


# Non-owner gets 403 on both Excel paths
def test_checker_refused(owner, checker):
    segs = owner.get(f"{API}/admin/backups/list", timeout=60).json()["segments"]
    ready = next(b for s in segs for b in s["backups"] if b["status"] == "ready")
    assert checker.get(f"{API}/admin/backups/live/excel", timeout=60).status_code == 403
    assert checker.get(f"{API}/admin/backups/{ready['id']}/excel", timeout=60).status_code == 403


# Rule-change Excel + lender statements well under 3 s
@pytest.mark.parametrize("path,params,head", [
    ("simple-reports/company/rule-change/excel", {"date_from": "2026-04-01", "date_to": "2026-12-05"}, b"PK"),
    ("lender-statements/2026-11", {}, b"{"), ("lender-statements/2026-12/pdf", {}, b"%PDF"), ("lender-statements/2026-11/excel", {}, b"PK")])
def test_remaining_reports_quick(owner, path, params, head):
    t = time.time()
    r = owner.get(f"{API}/{path}", params=params, timeout=60)
    took = time.time() - t
    print(f"{path} {took:.2f}s {len(r.content)}B")
    assert r.status_code == 200 and r.content[:len(head)] == head, r.text[:200]
    if path.endswith("rule-change/excel"):
        assert "Pehle Baad" in openpyxl.load_workbook(io.BytesIO(r.content), read_only=True).sheetnames
    assert took < 3.0
