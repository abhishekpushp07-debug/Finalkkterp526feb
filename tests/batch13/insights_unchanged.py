"""Batch13: Company Insights output (kpis, site table, totals) must be byte-identical to the pre-Batch13 code.
Setup: git show b81fe536:backend/routers/reports_simple.py > backend/routers/_rs_pre_b13.py ; run ; delete that file."""
import asyncio, json, sys
sys.path.insert(0, '/app/backend')
from dotenv import load_dotenv
load_dotenv('/app/backend/.env')
from deps import db
import routers.reports_simple as new
import routers._rs_pre_b13 as old

async def main():
    user = await db.users.find_one({'phone': '9017532522'}, {'_id': 0})
    company = await db.companies.find_one({'id': user['company_id']}, {'_id': 0, 'company_code': 1})
    print('user', company, user.get('is_owner'))
    fails = 0
    for df, dt, sites in [('2026-04-01', '2026-11-18', None), ('2026-10-01', '2026-10-31', None), ('2026-11-01', '2026-11-18', None), ('2026-10-20', '2026-11-18', None),
                          ('2026-10-20', '2026-11-18', '784cea58-f95f-4a1a-9ecb-b02c01269803'), ('2026-10-20', '2026-11-18', '773bec4c-ef2f-417a-a70d-353efdfb07d7'),
                          ('2026-10-25', '2026-11-06', None)]:
        a = await old.company_detailed_analysis(date_from=df, date_to=dt, site_ids=sites, party_types=None, include_office='true', user=user)
        b = await new.company_detailed_analysis(date_from=df, date_to=dt, site_ids=sites, party_types=None, include_office='true', view=None, user=user)
        b = {k: v for k, v in b.items() if k != 'profit_components'}
        same = json.dumps(a, sort_keys=True, default=str) == json.dumps(b, sort_keys=True, default=str)
        fails += not same
        print(df, dt, sites, 'IDENTICAL' if same else 'DIFFERENT', 'net', next((k['value'] for k in a['kpis'] if 'Net Profit' in str(k.get('label'))), None))
        if not same:
            for k in a:
                if json.dumps(a[k], sort_keys=True, default=str) != json.dumps(b.get(k), sort_keys=True, default=str): print('  differs:', k)
    print('fails', fails)
asyncio.run(main())
