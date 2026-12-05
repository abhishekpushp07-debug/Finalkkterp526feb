"""Phase 11 readiness: the 7 AM morning-mail cron also finishes a night job a server restart cut (nightly backup, monthly book).
Both are once only: no second backup for a company already backed up today, no second monthly-book mail."""
import time
import uuid

import pymongo
import requests
from dotenv import dotenv_values

ENV = dotenv_values("/app/backend/.env")
DB = pymongo.MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
API = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"] + "/api"
SECRET = ENV.get("WEBHOOK_CRON_SECRET")


def fire(run_id, secret=SECRET):
    return requests.post(f"{API}/cron/morning-mail", headers={"Authorization": f"Bearer {secret}", "X-Webhook-Id": run_id}, json={}, timeout=30)


def finished(run_id, wait=60):
    for _ in range(wait):
        rows = {r["job"]: r for r in DB.cron_runs.find({"run_id": {"$regex": f"^{run_id}"}})}
        if len(rows) == 3 and all(r["status"] != "running" for r in rows.values()):
            return rows
        time.sleep(1)
    return rows


def test_wrong_secret_is_refused():
    assert fire(f"t407-{uuid.uuid4().hex[:6]}", "wrong").status_code == 401


def test_catch_up_runs_once_and_repeats_nothing():
    mails = DB.owner_mail_log.count_documents({"kind": "monthly_book"})
    backups = DB.backup_records.count_documents({"kind": "daily"})
    run_id = f"t407-{uuid.uuid4().hex[:8]}"
    assert fire(run_id).status_code == 202
    rows = finished(run_id)
    assert set(rows) == {"morning-mail", "backup-catchup", "monthly-book"}
    assert all(r["status"] == "succeeded" for r in rows.values()), rows
    run = DB.backup_runs.find_one({"_id": f"{run_id}:backup"})
    assert run and run.get("finished_at") and run["results"]
    assert {r["status"] for r in run["results"]} <= {"already_done", "ready", "partial"}, run["results"]
    if all(r["status"] == "already_done" for r in run["results"]):
        assert DB.backup_records.count_documents({"kind": "daily"}) == backups
    assert DB.owner_mail_log.count_documents({"kind": "monthly_book"}) == mails


def test_same_webhook_twice_is_one_run():
    run_id = f"t407-{uuid.uuid4().hex[:8]}"
    assert fire(run_id).status_code == 202 and fire(run_id).status_code == 202
    finished(run_id)
    assert DB.cron_runs.count_documents({"run_id": {"$regex": f"^{run_id}"}}) == 3
