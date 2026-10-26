"""Cleanup only iteration153 diagnostic warning salary slip fixture by exact company+id."""

from __future__ import annotations

import json
from pathlib import Path

import pymongo
from dotenv import dotenv_values


FIXTURE_PATH = Path("/app/test_reports/iteration153_warning_fixture.json")
MONGO_URL = dotenv_values("/app/backend/.env")["MONGO_URL"]
DB_NAME = dotenv_values("/app/backend/.env")["DB_NAME"]


def main() -> int:
    if not FIXTURE_PATH.exists():
        print("No fixture file found; nothing to clean.")
        return 0

    payload = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    company_id = payload["company_id"]
    slip_id = payload["slip_id"]

    db = pymongo.MongoClient(MONGO_URL)[DB_NAME]
    before = db.salary_slips.count_documents({"company_id": company_id, "id": slip_id})
    db.salary_slips.delete_many({"company_id": company_id, "id": slip_id})
    after = db.salary_slips.count_documents({"company_id": company_id, "id": slip_id})
    print(json.dumps({"company_id": company_id, "slip_id": slip_id, "before": before, "after": after}))

    return 0 if after == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
