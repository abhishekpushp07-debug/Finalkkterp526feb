from dotenv import dotenv_values
from pymongo import MongoClient
import sys

code = sys.argv[1]
cfg = dotenv_values('/app/backend/.env')
client = MongoClient(cfg['MONGO_URL'])
db = client[cfg['DB_NAME']]

company = db.companies.find_one({"code": code}, {"_id": 0, "id": 1, "name": 1, "code": 1, "phone": 1})
if not company:
    print('NO_COMPANY')
    raise SystemExit(0)

users = list(db.users.find({"company_id": company['id']}, {"_id": 0, "name": 1, "phone": 1, "status": 1, "is_owner": 1, "designation_id": 1}).sort("created_at", -1))
print({"company": company, "users": users})
