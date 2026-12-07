import os
import sys

sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv

load_dotenv("/app/backend/.env")
from pymongo import MongoClient

db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
neg = db.payments.find({"amount": {"$lt": 0}}, {"_id": 0, "source_module": 1, "party_type": 1, "is_cash": 1,
                                                "bank_account_id": 1, "wallet_id": 1}).limit(400)
seen = {}
for p in neg:
    k = (p.get("source_module"), p.get("party_type"), bool(p.get("is_cash")), bool(p.get("bank_account_id")))
    seen[k] = seen.get(k, 0) + 1
for k, v in sorted(seen.items(), key=lambda x: -x[1])[:12]:
    print(k, v)
