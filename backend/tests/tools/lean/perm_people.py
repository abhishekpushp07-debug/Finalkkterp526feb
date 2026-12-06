"""Lean permission kit: people we may sign in as. The test PIN is checked against the stored hash HERE first, so a probe never
makes a wrong-PIN try (no lock), and a person without a PIN is skipped (no PIN gets created). Read-only."""
import os
import sys
from datetime import datetime, timezone

from dotenv import load_dotenv
from pymongo import MongoClient

sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/backend/tests")
load_dotenv("/app/backend/.env")
from auth import verify_password  # noqa: E402
from auth_session_helper import login_session, preview_pin  # noqa: E402

API = "http://localhost:8001/api"


def database():
    return MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def people(db, codes=None, owners=False, limited_only=False):
    """[(company, user)] that can sign in with the test PIN now. owners=False -> non-owners only."""
    pin, now, out = preview_pin(), datetime.now(timezone.utc).isoformat(), []
    for company in db.companies.find({"code": {"$in": codes}} if codes else {}, {"_id": 0, "id": 1, "code": 1}):
        query = {"company_id": company["id"], "status": "approved", "is_owner": True if owners else {"$ne": True}}
        for user in db.users.find(query, {"_id": 0, "id": 1, "phone": 1, "assigned_site_ids": 1, "is_owner": 1, "name": 1}):
            if limited_only and not user.get("assigned_site_ids"):
                continue
            kept = db.user_pins.find_one({"user_id": user["id"], "company_id": company["id"]}, {"_id": 0, "pin_hash": 1, "locked_until": 1})
            if not kept or not kept.get("pin_hash") or (kept.get("locked_until") or "") > now:
                continue
            if verify_password(pin, kept["pin_hash"]):
                out.append((company, user))
    return out


def session(company, user):
    return login_session(company["code"], user["phone"])


def tag(company, user):
    return f"{company['code']}:{user['id'][:6]}"
