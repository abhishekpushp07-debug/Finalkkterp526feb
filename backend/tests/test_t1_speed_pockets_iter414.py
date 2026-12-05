"""T1 iter414: independent check of speed pockets 1-3 over the PUBLIC url (Backup Excel in helper process, owner-app check, site-trace)."""
import io
import os
import subprocess
import sys
import threading
import time
import zipfile

import pytest
import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from auth_session_helper import BASE_URL, login_session

API = f"{BASE_URL}/api"
PERIOD = {"date_from": "2026-04-01", "date_to": "2026-12-05"}


def sheets(data):
    z = zipfile.ZipFile(io.BytesIO(data))
    wb = z.read("xl/workbook.xml").decode()
    import re
    return re.findall(r'<sheet name="([^"]+)"', wb)


def helpers_left():
    out = subprocess.run(["ps", "-eo", "pid,ppid,args"], capture_output=True, text=True).stdout
    return [l for l in out.splitlines() if "spawn_main" in l and "/root/.venv" in l]


@pytest.fixture(scope="module")
def owner():
    return login_session("ST7301", "9111107301")


# Pocket 1: live excel + website stays quick (health + a normal report + site-trace) during the job
def test_live_excel_parallel_quickness(owner):
    before = helpers_left()
    out = {}

    def make():
        t = time.time()
        out["r"] = owner.get(f"{API}/admin/backups/live/excel", timeout=200)
        out["t"] = time.time() - t
    job = threading.Thread(target=make)
    job.start()
    time.sleep(1.0)
    health, trace = [], []
    while job.is_alive():
        t = time.time()
        assert requests.get(f"{API}/health", timeout=20).status_code == 200
        health.append(time.time() - t)
        t = time.time()
        r = owner.get(f"{API}/simple-reports/company/site-trace", params=PERIOD, timeout=60)
        assert r.status_code == 200, r.text[:300]
        trace.append(time.time() - t)
        time.sleep(0.3)
    job.join()
    r = out["r"]
    print(f"live excel {out['t']:.1f}s size={len(r.content)} health max {max(health or [0]):.2f}s trace times {[round(x,2) for x in trace]}")
    assert r.status_code == 200 and r.content[:2] == b"PK"
    cd = r.headers["content-disposition"]
    assert "SitePe_ST7301_all_entries_" in cd and cd.endswith('.xlsx"')
    names = sheets(r.content)
    print("sheets:", names)
    assert names[0] == "Read Me" and "History" in names and "Bills" in names and "Payments" in names
    assert max(health or [0]) < 1.0
    assert max(trace or [0]) < 3.0
    time.sleep(2)
    after = helpers_left()
    assert len(after) <= len(before), f"helper left behind: {after}"


# Pocket 1: backup excel + gz file + refusals
def test_backup_excel_file_and_refusals(owner):
    segs = owner.get(f"{API}/admin/backups/list", timeout=60).json()["segments"]
    ready = next(b for s in segs for b in s["backups"] if b["status"] == "ready")
    t = time.time()
    r = owner.get(f"{API}/admin/backups/{ready['id']}/excel", timeout=200)
    print(f"backup excel {time.time()-t:.1f}s")
    assert r.status_code == 200 and r.content[:2] == b"PK"
    assert "SitePe_ST7301_backup_" in r.headers["content-disposition"]
    names = sheets(r.content)
    assert names[0] == "Read Me" and "History" in names
    g = owner.get(f"{API}/admin/backups/{ready['id']}/file", timeout=200)
    assert g.status_code == 200 and g.content[:2] == b"\x1f\x8b"
    assert ".json.gz" in g.headers["content-disposition"]
    assert owner.get(f"{API}/admin/backups/not-a-backup/excel", timeout=60).status_code == 404
    checker = login_session("ST7301", "9111107303")
    assert checker.get(f"{API}/admin/backups/live/excel", timeout=60).status_code == 403
    assert checker.get(f"{API}/admin/backups/{ready['id']}/excel", timeout=60).status_code == 403


# Pocket 2: owner-app check
def test_owner_app_check(owner):
    t = time.time()
    r = owner.get(f"{API}/owner-app/v1/check", timeout=120)
    took = time.time() - t
    d = r.json()
    ids = [x["report"]["id"] for x in d["reports"]]
    print(f"check {took:.1f}s ok={d['ok']} n={len(ids)} bad={[x['report']['id'] for x in d['reports'] if not x['ok']]}")
    assert r.status_code == 200 and d["ok"] is True and len(ids) == 35
    assert took < 5
    for rid in ("company-insights", "total-party-dues"):
        one = owner.get(f"{API}/owner-app/v1/check/{rid}", timeout=60).json()
        assert one["ok"] is True and one["report"]["id"] == rid


# Pocket 2: site parties = minus ledger closing for EVERY staff party
def test_site_parties_all_staff(owner):
    t = time.time()
    r = owner.get(f"{API}/simple-reports/company/concurrent-parties", params={**PERIOD, "site_ids": "all"}, timeout=120)
    took = time.time() - t
    assert r.status_code == 200
    staff = [p for p in r.json()["parties"] if p["party_type"] == "staff"]
    print(f"concurrent-parties {took:.2f}s staff={len(staff)}")
    bad = []
    for p in staff:
        led = owner.get(f"{API}/ledgers/{p['party_id']}", params={"to_date": PERIOD["date_to"], "page_size": 10000}, timeout=60).json()
        if abs(p["balance"] + led["summary"]["closing_balance"]) >= 1:
            bad.append((p["party_name"], p["balance"], led["summary"]["closing_balance"]))
    assert bad == []
    assert took < 2.0
    for path in ("concurrent-suppliers", "supplier-aggregate", "party-individual-aggregate"):
        x = owner.get(f"{API}/simple-reports/company/{path}", params={**PERIOD, "site_ids": "all"}, timeout=120)
        print(path, x.status_code, round(x.elapsed.total_seconds(), 2))
        assert x.status_code == 200


# Pocket 3: site-trace alone
def test_site_trace_alone(owner):
    for path in ("site-trace", "site-trace/excel"):
        t = time.time()
        r = owner.get(f"{API}/simple-reports/company/{path}", params=PERIOD, timeout=60)
        took = time.time() - t
        print(path, r.status_code, round(took, 2))
        assert r.status_code == 200 and took < 3
    assert r.content[:2] == b"PK"
