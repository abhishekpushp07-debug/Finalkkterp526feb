"""Batch2 Materials · B2Mat native public-API journal (FU1750). Resumable; recorded writes are never replayed.

Covers dated opening stock, GRN, consumption + return, adjustments ±, site transfers with partial receipt,
in-transit at a cutoff, transit return to source, an open transfer and a disputed receipt.
"""
import hashlib
import json
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import BASE_URL, login_session  # noqa: E402

ROOT = Path('/app/test_reports/batch2')
FILE = ROOT / 'material_journey.json'
A, B = "784cea58-f95f-4a1a-9ecb-b02c01269803", "773bec4c-ef2f-417a-a70d-353efdfb07d7"
J = json.loads(FILE.read_text()) if FILE.exists() else {'operations': {}, 'requests': [], 'ids': {}}
TAG = 'B2Mat'


def save():
    tmp = FILE.with_suffix('.tmp')
    tmp.write_text(json.dumps(J, indent=2, default=str))
    tmp.replace(FILE)


def write(s, key, path, body):
    old = J['operations'].get(key)
    if old:
        assert old['request'] == body and old['path'] == path, f'Resume input changed for {key}'
        assert 'status' in old, f'Uncertain write {key}: reconcile before retry'
        return old['response']
    J['operations'][key] = {'path': path, 'request': body, 'started_at': datetime.now(timezone.utc).isoformat()}
    save()
    started = time.monotonic()
    idem = str(uuid.uuid5(uuid.NAMESPACE_URL, f'{TAG}:{key}'))
    r = s.post(BASE_URL + path, json=body, headers={'Idempotency-Key': idem}, timeout=120)
    data = r.json() if 'json' in r.headers.get('content-type', '') else {'bytes': len(r.content), 'sha256': hashlib.sha256(r.content).hexdigest()}
    J['operations'][key].update(status=r.status_code, response=data, seconds=round(time.monotonic() - started, 3))
    save()
    assert r.status_code == 200, (key, r.status_code, data)
    print('WRITE', key, r.status_code, flush=True)
    return data


def main():
    s = login_session("FU1750", "9017532522")
    units = {}
    for name, symbol, kind in (("B2Mat Kilogram", "b2kg", "weight"), ("B2Mat Cubic Foot", "b2cft", "volume")):
        units[symbol] = write(s, f'unit_{symbol}', '/api/masters/units', {"name": name, "symbol": symbol, "unit_type": kind})['unit']['id']
    steel = write(s, 'item_steel', '/api/items', {"name": "B2Mat Steel", "unit": "b2kg", "code": "B2MAT-STEEL"})['item']
    sand = write(s, 'item_sand', '/api/items', {"name": "B2Mat Sand", "unit": "b2cft", "code": "B2MAT-SAND"})['item']
    J['ids'].update(steel=steel['id'], sand=sand['id'], units=units)
    st = {"item_id": steel['id'], "item_name": steel['name'], "unit": "b2kg"}
    sd = {"item_id": sand['id'], "item_name": sand['name'], "unit": "b2cft"}

    opening = write(s, 'opening_steel_A', '/api/opening-balances', {"kind": "stock", "entity_id": steel['id'], "site_id": A,
        "effective_date": "2026-06-30", "amount": 60000, "quantity": 1000, "reference": f"{TAG} opening steel A"})['entry']
    write(s, 'opening_steel_A_post', f"/api/opening-balances/{opening['id']}/post", {"confirmed": True})
    write(s, 'grn_steel_A', '/api/inventory/grn', {"grn_date": "2026-07-05", "site_id": A, "remarks": f"{TAG} steel purchase",
        "items": [{**st, "quantity": 500, "rate": 62}]})
    write(s, 'grn_sand_B', '/api/inventory/grn', {"grn_date": "2026-07-06", "site_id": B, "remarks": f"{TAG} sand purchase",
        "items": [{**sd, "quantity": 200, "rate": 40}]})
    use = write(s, 'consume_steel_A', '/api/inventory/consumption', {"consumption_date": "2026-07-10", "site_id": A,
        "work_description": f"{TAG} slab", "items": [{**st, "quantity": 300}]})['consumption']
    write(s, 'return_steel_A', f"/api/inventory/consumptions/{use['id']}/return", {"return_date": "2026-07-12",
        "items": [{"line_index": 0, "quantity": 20}], "reason": f"{TAG} unused bars returned"})
    write(s, 'adjust_minus_steel_A', '/api/inventory/adjustment', {"adjustment_date": "2026-07-15", "site_id": A,
        "adjustment_type": "decrease", "items": [{**st, "quantity": 5}], "remarks": f"{TAG} rust damage"})
    write(s, 'adjust_plus_sand_B', '/api/inventory/adjustment', {"adjustment_date": "2026-07-16", "site_id": B,
        "adjustment_type": "increase", "items": [{**sd, "quantity": 3, "rate": 40}], "remarks": f"{TAG} count surplus"})

    t1 = write(s, 't1_create', '/api/site-transfers', {"transfer_date": "2026-07-20", "source_site_id": A, "destination_site_id": B,
        "remarks": f"{TAG} T1", "line_items": [{**st, "quantity": 100}]})['transfer']
    write(s, 't1_approve', f"/api/site-transfers/{t1['id']}/approve", {})
    write(s, 't1_dispatch', f"/api/site-transfers/{t1['id']}/dispatch", {})
    write(s, 't1_receive_60', f"/api/site-transfers/{t1['id']}/receive", {"receipt_date": "2026-07-22", "items": [{"line_index": 0, "quantity": 60}]})
    write(s, 't1_receive_30', f"/api/site-transfers/{t1['id']}/receive", {"receipt_date": "2026-08-02", "items": [{"line_index": 0, "quantity": 30}]})
    write(s, 't1_return_10', f"/api/site-transfers/{t1['id']}/return", {"receipt_date": "2026-08-03", "items": [{"line_index": 0, "quantity": 10}],
        "reason": f"{TAG} excess dispatch back to A"})
    write(s, 't1_close', f"/api/site-transfers/{t1['id']}/close", {})

    t2 = write(s, 't2_create', '/api/site-transfers', {"transfer_date": "2026-08-05", "source_site_id": B, "destination_site_id": A,
        "remarks": f"{TAG} T2 open", "line_items": [{**sd, "quantity": 50}]})['transfer']
    write(s, 't2_approve', f"/api/site-transfers/{t2['id']}/approve", {})
    write(s, 't2_dispatch', f"/api/site-transfers/{t2['id']}/dispatch", {})
    write(s, 'consume_steel_B', '/api/inventory/consumption', {"consumption_date": "2026-08-10", "site_id": B,
        "work_description": f"{TAG} columns", "items": [{**st, "quantity": 25}]})
    t3 = write(s, 't3_create', '/api/site-transfers', {"transfer_date": "2026-08-12", "source_site_id": A, "destination_site_id": B,
        "remarks": f"{TAG} T3 disputed", "line_items": [{**st, "quantity": 10}]})['transfer']
    write(s, 't3_approve', f"/api/site-transfers/{t3['id']}/approve", {})
    write(s, 't3_dispatch', f"/api/site-transfers/{t3['id']}/dispatch", {})
    write(s, 't3_receive_8_dispute_2', f"/api/site-transfers/{t3['id']}/receive", {"receipt_date": "2026-08-14",
        "items": [{"line_index": 0, "quantity": 8, "disputed_quantity": 2}], "reason": f"{TAG} 2 kg short, under review"})
    J['ids'].update(t1=t1['id'], t2=t2['id'], t3=t3['id'], consumption=use['id'], opening=opening['id'])
    J['expected_today'] = {
        "steel_A": {"qty": 1115, "value": 67643.33}, "steel_B": {"qty": 73, "value": 4428.67}, "sand_B": {"qty": 153, "value": 6120.0},
        "transit": {"t2_sand": {"qty": 50, "value": 2000.0}, "t3_steel_pending": {"qty": 2, "value": 121.33, "disputed": 2}},
        "steel_company_qty": 1190, "steel_company_value": 72193.33, "sand_company_qty": 203, "sand_company_value": 8120.0,
        "transit_2026_07_31": {"t1_steel": {"qty": 40, "value": 2426.67}}}
    save()
    print('journey complete')


if __name__ == '__main__':
    main()
