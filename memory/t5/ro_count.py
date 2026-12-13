import sys, pymongo
from dotenv import dotenv_values
v = dotenv_values('/app/backend/.env'); db = pymongo.MongoClient(v['MONGO_URL'])[v['DB_NAME']]
for code in sys.argv[1:]:
    cid = db.companies.find_one({'code': code})['id']
    print(code, db.audit_logs.count_documents({'company_id': cid, 'action': {'$nin': ['login', 'token_refresh', 'logout']}}))
