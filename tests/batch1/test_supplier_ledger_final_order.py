"""Supplier final ordering units are SYNTHETIC; native journal/idempotency checks are read-only."""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
sys.path[:0] = ['/app/backend', '/app/backend/tests']
from party_ledger_rows import effect, statement
from auth_session_helper import BASE_URL, login_session

J = json.loads(Path('/app/test_reports/batch1/supplier_ledger_journey.json').read_text())

def render(rows):
    return statement({'id':'SYNTHETIC','name':'SYNTHETIC ORDER UNIT','party_type':'supplier'}, rows, {}, None, None, [], limit=100)

def test_SYNTHETIC_same_effective_day_issue_contra_repay_UTC():
    # Different offsets and input order must not override actual creation chronology.
    rows = [effect('a-repay','payment','payment','2026-02-04','repay',None,-80,'unit',recorded_at='2026-02-04T12:00:03+02:00'),
            effect('z-issue','payment','payment','2026-02-04','issue',None,-80,'unit',recorded_at=datetime(2026,2,4,10,0,1,tzinfo=timezone.utc)),
            effect('m-contra','payment','payment_reversal','2026-02-04','contra',None,80,'unit',recorded_at='2026-02-04T05:00:02-05:00')]
    d = render(rows)
    assert [r['entity_id'] for r in d['entries']] == ['z-issue','m-contra','a-repay']
    assert [r['balance'] for r in d['entries']] == [-80,0,-80]
    assert d['summary']['closing_balance'] == -80
    assert all(isinstance(r['recorded_at'],str) for r in d['entries'])
    json.dumps(d)

def test_SYNTHETIC_opening_first_bill_withholding_same_day():
    rows = [effect('bill','bill','withholding','2026-02-04','bill',None,-10,'unit',recorded_at='2026-02-04T10:00:01Z'),
            effect('opening','opening','opening_supplier','2026-02-04','opening',None,100,'unit',recorded_at='2026-02-04T11:00:00Z'),
            effect('bill','bill','bill','2026-02-04','bill',None,200,'unit',recorded_at='2026-02-04T10:00:01Z')]
    d = render(rows)
    assert [r['type'] for r in d['entries']] == ['opening_supplier','bill','withholding']
    assert [r['balance'] for r in d['entries']] == [100,300,290]

def test_SYNTHETIC_same_day_using_saved_native_creation_timestamps():
    # Only the in-memory effective date/IDs are synthetic; journal timestamps are untouched.
    issue=J['operations']['billA-pay80-native-type']['response']['payment']
    contra=J['operations']['reverse80']['response']['reversal']
    repay=J['operations']['repay80-native-type']['response']['payment']
    rows=[effect('SYNTHETIC-'+p['id'],'payment',kind,'2026-02-04',p['payment_no'],p['site_id'],-p['amount'],'SYNTHETIC same-day replay unit',recorded_at=p['created_at'])
          for p,kind in [(repay,'payment'),(contra,'payment_reversal'),(issue,'payment')]]
    d=render(rows)
    assert [r['entity_id'] for r in d['entries']] == ['SYNTHETIC-'+p['id'] for p in (issue,contra,repay)]
    assert [r['balance'] for r in d['entries']] == [-80,0,-80]

def test_SYNTHETIC_missing_timestamp_original_before_contra_stable():
    rows = [effect('a-contra','payment','payment_reversal','2026-02-04','contra',None,1,'unit'),
            effect('z-original','payment','payment','2026-02-04','original',None,-1,'unit')]
    assert [r['balance'] for r in render(rows)['entries']] == [-1,0]
    assert [r['entity_id'] for r in render(list(reversed(rows)))['entries']] == ['z-original','a-contra']

def test_saved_native_idempotency_already_verified_and_current_source():
    original = J['operations']['advance30-native-type']
    replay = J['operations']['concurrent-samekey-advance30']
    assert replay['idempotency_key'] == original['idempotency_key']
    assert replay['request'] == original['request']
    assert len(replay['response']) == 2
    for r in replay['response']:
        assert r['status_code'] == 200
        assert r['response']['payment']['id'] == original['response']['payment']['id']
    checks = [c for c in J['checks'] if c.get('group') == 'idempotency']
    assert len(checks) == 3 and all(c['pass'] for c in checks)
    s = login_session('FU1750','9017532522')
    r = s.get(BASE_URL+'/api/payments/'+original['response']['payment']['id'],timeout=120)
    assert r.status_code == 200
    p = r.json()['payment']
    assert (p['id'],p['amount'],p['created_at']) == tuple(original['response']['payment'][k] for k in ('id','amount','created_at'))

def test_real_native_creation_timestamps_serialized_and_continuous():
    s = login_session('FU1750','9017532522')
    r = s.get(BASE_URL+'/api/ledgers/'+J['supplier_id'],timeout=120)
    assert r.status_code == 200
    d = r.json(); running = d['summary']['opening_balance']
    for row in d['entries']:
        running = round(running + row['debit'] - row['credit'],2)
        assert row['balance'] == running
        if row['entity_type'] != 'opening':
            assert isinstance(row['recorded_at'],str)
            datetime.fromisoformat(row['recorded_at'].replace('Z','+00:00'))
    assert running == d['summary']['closing_balance'] == 0