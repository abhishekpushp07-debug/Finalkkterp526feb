"""Batch14 TEST journey on FU1750 Site B through the app's normal APIs (0 -> end):
programme dates -> 2 stages -> month plan % -> achieved % -> stage materials (target) -> stock issue to a stage -> part return
-> second issue -> manual executed for an item with no stock movement. Ids -> /app/test_reports/batch14/journey.json"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from dotenv import dotenv_values
from pymongo import MongoClient

sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import BASE_URL, login_session  # noqa: E402

CID = 'ba520f66-00a8-4cb7-be9f-2a16f3841947'
SITE_B = '773bec4c-ef2f-417a-a70d-353efdfb07d7'
CEMENT, BRICKS, SAND = 'afbc37e0-5049-40a8-818f-5f9f9add76a8', 'a83bbd90-033a-446c-af04-98a681baada7', 'ae739abc-b03d-4af0-80df-b0e2296bfb5e'
OUT = Path('/app/test_reports/batch14/journey.json')
API = f'{BASE_URL}/api'


def call(s, method, path, **kw):
    r = s.request(method, f'{API}{path}', timeout=120, **kw)
    if r.status_code >= 300:
        raise SystemExit(f'{method} {path} -> {r.status_code} {r.text[:400]}')
    return r.json()


def main():
    if OUT.exists():
        raise SystemExit(f'{OUT} exists: journey already ran')
    if not Path('/app/.cleanup-snapshots/batch14_pre.json').exists():
        raise SystemExit('run snapshot.py first')
    env = dotenv_values('/app/backend/.env')
    db = MongoClient(env['MONGO_URL'])[env['DB_NAME']]
    unit = {i['id']: i.get('unit', 'nos') for i in db.items.find({'company_id': CID, 'id': {'$in': [CEMENT, BRICKS, SAND]}})}
    name = {i['id']: i['name'] for i in db.items.find({'company_id': CID, 'id': {'$in': [CEMENT, BRICKS, SAND]}})}
    s = login_session('FU1750', '9017532522')
    started = datetime.now(timezone.utc).isoformat()
    ids = {}
    call(s, 'PUT', '/work-programme/site-config', json={'site_id': SITE_B, 'total_months': 6, 'start_date': '2026-09-01'})
    found = call(s, 'POST', f'/work-programme/stages?site_id={SITE_B}', json={'stage_name': 'B14 TEST Foundation', 'color': '#0f766e'})['stage']
    brick = call(s, 'POST', f'/work-programme/stages?site_id={SITE_B}', json={'stage_name': 'B14 TEST Brickwork', 'color': '#b45309'})['stage']
    ids.update(stage_foundation=found['id'], stage_brickwork=brick['id'])
    call(s, 'PUT', f"/work-programme/stages/{found['id']}/plan-monthly", json={'cells': [{'month_no': 1, 'planned_pct': 50}, {'month_no': 2, 'planned_pct': 50}]})
    call(s, 'PUT', f"/work-programme/stages/{brick['id']}/plan-monthly",
         json={'cells': [{'month_no': 2, 'planned_pct': 30}, {'month_no': 3, 'planned_pct': 40}, {'month_no': 4, 'planned_pct': 30}]})
    call(s, 'PUT', f"/work-programme/stages/{found['id']}/achieved-monthly", json={'cells': [{'month_no': 1, 'achieved_pct': 40}, {'month_no': 2, 'achieved_pct': 35}]})
    call(s, 'PUT', f"/work-programme/stages/{brick['id']}/achieved-monthly", json={'cells': [{'month_no': 2, 'achieved_pct': 40}, {'month_no': 3, 'achieved_pct': 35}]})
    plans = [(found, CEMENT, 20, 7600, 25, 9500), (brick, BRICKS, 2200, 18700, 2400, 20400), (brick, SAND, 8, 320, 10, 400)]
    for stage, item, pq, pa, tq, ta in plans:
        m = call(s, 'POST', f"/work-programme/stages/{stage['id']}/materials", json={'item_id': item, 'item_name': name[item], 'uom': unit[item],
                 'planned_qty': pq, 'planned_amt': pa, 'target_qty': tq, 'target_amt': ta, 'notes': 'B14 TEST'})['material']
        ids[f"material_{stage['stage_name'].split()[-1].lower()}_{name[item].split()[-1].lower()}"] = m['id']
    c1 = call(s, 'POST', '/inventory/consumption', json={'consumption_date': '2026-10-10', 'site_id': SITE_B, 'work_description': 'B14 TEST foundation PCC',
              'items': [{'item_id': CEMENT, 'item_name': name[CEMENT], 'unit': unit[CEMENT], 'quantity': 30, 'source_wp_stage_id': None, 'wp_stage_id': found['id']}]})['consumption']
    r1 = call(s, 'POST', f"/inventory/consumptions/{c1['id']}/return", json={'return_date': '2026-10-20', 'reason': 'B14 TEST unused cement back',
              'items': [{'line_index': 0, 'quantity': 4}]})['return']
    c2 = call(s, 'POST', '/inventory/consumption', json={'consumption_date': '2026-11-05', 'site_id': SITE_B, 'work_description': 'B14 TEST brickwork ground floor',
              'items': [{'item_id': BRICKS, 'item_name': name[BRICKS], 'unit': unit[BRICKS], 'quantity': 900, 'source_wp_stage_id': None, 'wp_stage_id': brick['id']}]})['consumption']
    call(s, 'POST', '/work-programme/materials/manual-executed', json={'stage_id': brick['id'], 'item_id': SAND, 'item_name': name[SAND], 'uom': unit[SAND],
         'executed_qty': 12, 'executed_amt': 480, 'as_of_date': '2026-11-15'})
    ids.update(consumption_cement=c1['id'], return_cement=r1['id'], consumption_bricks=c2['id'])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({'started_at': started, 'finished_at': datetime.now(timezone.utc).isoformat(), 'site_id': SITE_B, 'ids': ids,
                               'values': {'cement_issue': c1['total_amount'], 'cement_return': r1['total_amount'], 'bricks_issue': c2['total_amount']}}, indent=2))
    print(OUT.read_text())


if __name__ == '__main__':
    main()
