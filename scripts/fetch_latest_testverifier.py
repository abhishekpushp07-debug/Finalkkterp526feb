from dotenv import dotenv_values
from pymongo import MongoClient

cfg = dotenv_values('/app/backend/.env')
client = MongoClient(cfg['MONGO_URL'])
db = client[cfg['DB_NAME']]

company = db.companies.find_one(
    {"name": {"$regex": "^TestVerifier"}},
    sort=[("created_at", -1)],
    projection={"_id": 0, "id": 1, "name": 1, "code": 1, "phone": 1, "created_at": 1},
)

if not company:
    print("NO_COMPANY")
    raise SystemExit(0)

owner = db.users.find_one(
    {"company_id": company["id"], "is_owner": True},
    projection={"_id": 0, "name": 1, "phone": 1, "status": 1, "designation_id": 1},
)
employee = db.users.find_one(
    {"company_id": company["id"], "is_owner": False},
    sort=[("created_at", -1)],
    projection={"_id": 0, "name": 1, "phone": 1, "status": 1, "designation_id": 1},
)

print({"company": company, "owner": owner, "employee": employee})
