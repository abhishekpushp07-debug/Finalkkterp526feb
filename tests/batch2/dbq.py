from motor.motor_asyncio import AsyncIOMotorClient
env = {}
for line in open('/app/backend/.env'):
    if '=' in line:
        k, v = line.strip().split('=', 1)
        env[k] = v.strip('"')
db = AsyncIOMotorClient(env['MONGO_URL'])[env['DB_NAME']]
