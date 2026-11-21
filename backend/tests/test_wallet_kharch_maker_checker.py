# Wallet Spend / Daily Kharch / Kharch Categories / Reverse / Maker-checker regression (company WA2606)
import json
import os
import time
import uuid
from datetime import date

import pytest
import requests

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL').rstrip('/')
STATE = json.load(open('/app/backend/tests/wallet_kharch/state.json'))
STAFF = STATE['wallets']['staff']['id']
SITE_WALLET = STATE['wallets']['site']['id']
FACTORY = STATE['wallets']['office']['id']
SITE = STATE['site']['id']
SUPPLIER = STATE['parties']['supplier']['id']
TODAY = date.today().isoformat()
TOKEN_CACHE = '/tmp/wk_tokens.json'
MAKER_MSG = 'Yeh entry aapne banayi ya badli hai. Apni entry khud check nahi hoti — koi doosra check karega.'
CREATED = {'expenses': [], 'wallet_expenses': [], 'categories': []}


def _login(phone):
    for _ in range(4):
        r = requests.post(f"{BASE_URL}/api/auth/login", json={"company_code": "WA2606", "phone": phone})
        if r.status_code == 200:
            return r.json().get('token') or r.json().get('access_token')
        time.sleep(10)
    pytest.skip(f"login failed {phone}: {r.status_code} {r.text[:200]}")


def _token(key, phone):
    cache = json.load(open(TOKEN_CACHE)) if os.path.exists(TOKEN_CACHE) else {}
    tok = cache.get(key)
    if tok and requests.get(f"{BASE_URL}/api/auth/me", headers={"Authorization": f"Bearer {tok}"}).status_code == 200:
        return tok
    tok = _login(phone)
    cache[key] = tok
    json.dump(cache, open(TOKEN_CACHE, 'w'))
    return tok


def _session(tok):
    s = requests.Session()
    s.headers.update({"Authorization": f"Bearer {tok}", "Content-Type": "application/json"})
    return s


@pytest.fixture(scope='module')
def owner():
    return _session(_token('owner', '9111102606'))


@pytest.fixture(scope='module')
def checker():
    return _session(_token('checker', '9111102607'))


def _cats(s, where='wallet'):
    if where == 'wallet':
        return s.get(f"{BASE_URL}/api/roznamcha/kharch-categories").json()
    return s.get(f"{BASE_URL}/api/daily-kharch/options").json()['categories']


def _cat_list(data):
    return data['categories'] if isinstance(data, dict) else data


# --- Kharch Category master
class TestCategories:
    def test_master_has_payment_individual_only(self, owner):
        cats = owner.get(f"{BASE_URL}/api/masters/expense-categories").json()['categories']
        names = {c['name'] for c in cats}
        assert {'Payment', 'Diesel', 'Food', 'Mess', 'Petty', 'Site', 'Other'} <= names
        pay = next(c for c in cats if c['name'] == 'Payment')
        assert pay.get('individual_only') is True

    def test_daily_kharch_options_no_payment_no_factory(self, owner):
        d = owner.get(f"{BASE_URL}/api/daily-kharch/options").json()
        assert 'Payment' not in {c['name'] for c in d['categories']}
        ids = {w['id'] for w in d['wallets']}
        assert STAFF in ids and SITE_WALLET in ids and FACTORY not in ids
        assert all(w['balance'] is not None for w in d['wallets'])

    def test_wallet_categories_payment(self, owner):
        d = owner.get(f"{BASE_URL}/api/roznamcha/kharch-categories").json()
        print(json.dumps(d)[:600])
        cats = _cat_list(d)
        assert any(c['name'] == 'Payment' for c in cats)

    def test_create_both_unticked_rejected(self, owner):
        r = owner.post(f"{BASE_URL}/api/masters/expense-categories", json={"name": f"TEST_none_{uuid.uuid4().hex[:5]}", "show_in_wallet": False, "show_in_daily_kharch": False})
        assert r.status_code == 400

    def test_create_and_toggle_category(self, owner):
        name = f"TEST_cat_{uuid.uuid4().hex[:5]}"
        r = owner.post(f"{BASE_URL}/api/masters/expense-categories", json={"name": name, "show_in_wallet": True, "show_in_daily_kharch": True})
        assert r.status_code == 200, r.text
        cid = r.json()['category']['id']
        CREATED['categories'].append(cid)
        dup = owner.post(f"{BASE_URL}/api/masters/expense-categories", json={"name": name.lower()})
        assert dup.status_code in (400, 409)
        u = owner.put(f"{BASE_URL}/api/masters/expense-categories/{cid}", json={"name": name, "show_in_wallet": False, "show_in_daily_kharch": True})
        assert u.status_code == 200
        cats = owner.get(f"{BASE_URL}/api/masters/expense-categories").json()['categories']
        row = next(c for c in cats if c['id'] == cid)
        assert row['show_in_wallet'] is False and row['show_in_daily_kharch'] is True
        assert cid not in {c['id'] for c in _cat_list(owner.get(f"{BASE_URL}/api/roznamcha/kharch-categories").json())}

    def test_payment_ticks_fixed(self, owner):
        cats = owner.get(f"{BASE_URL}/api/masters/expense-categories").json()['categories']
        pay = next(c for c in cats if c['name'] == 'Payment')
        u = owner.put(f"{BASE_URL}/api/masters/expense-categories/{pay['id']}", json={"name": "Payment", "show_in_wallet": False, "show_in_daily_kharch": True})
        assert u.status_code == 200
        pay2 = next(c for c in owner.get(f"{BASE_URL}/api/masters/expense-categories").json()['categories'] if c['id'] == pay['id'])
        assert pay2['show_in_wallet'] is True and pay2['show_in_daily_kharch'] is False


# --- Daily Kharch create / edit / reverse
class TestDailyKharch:
    def _cat(self, owner, name='Food'):
        return next(c for c in _cats(owner, 'daily') if c['name'] == name)

    def test_payment_rejected(self, owner):
        pay = next(c for c in owner.get(f"{BASE_URL}/api/masters/expense-categories").json()['categories'] if c['name'] == 'Payment')
        r = owner.post(f"{BASE_URL}/api/expenses", json={"expense_date": TODAY, "site_id": SITE, "wallet_id": STAFF, "paid_to": "TEST_x",
                       "kharch_category_id": pay['id'], "category": "Payment", "amount": 5, "remarks": "TEST pay", "is_cash": True})
        assert r.status_code in (400, 409, 422)

    def test_factory_cash_rejected(self, owner):
        c = self._cat(owner)
        r = owner.post(f"{BASE_URL}/api/expenses", json={"expense_date": TODAY, "site_id": SITE, "wallet_id": FACTORY, "paid_to": "TEST_x",
                       "kharch_category_id": c['id'], "category": c['name'], "amount": 5, "remarks": "TEST factory", "is_cash": True})
        assert r.status_code in (400, 403, 409, 422)

    def test_create_edit_reverse_flow(self, owner, checker):
        c = self._cat(owner)
        r = owner.post(f"{BASE_URL}/api/expenses", json={"expense_date": TODAY, "site_id": SITE, "wallet_id": STAFF, "paid_to": "TEST_Ramu",
                       "kharch_category_id": c['id'], "category": c['name'], "description": "TEST_Ramu", "amount": 7, "remarks": "TEST chai", "is_cash": True})
        assert r.status_code == 200, r.text
        exp = r.json()['expense']
        CREATED['expenses'].append(exp['id'])
        g = owner.get(f"{BASE_URL}/api/expenses/{exp['id']}").json()
        g = g.get('expense', g)
        assert g['paid_to'] == 'TEST_Ramu' and float(g['amount']) == 7 and g['wallet_id'] == STAFF
        # edit naam / remarks; amount change must not be accepted
        u = owner.put(f"{BASE_URL}/api/expenses/{exp['id']}", json={"expense_date": TODAY, "site_id": SITE, "wallet_id": STAFF, "paid_to": "TEST_Ramu2",
                      "kharch_category_id": c['id'], "category": c['name'], "description": "TEST_Ramu2", "amount": 9, "remarks": "TEST chai2", "is_cash": True})
        print('edit', u.status_code, u.text[:300])
        g = owner.get(f"{BASE_URL}/api/expenses/{exp['id']}").json()
        g = g.get('expense', g)
        assert float(g['amount']) == 7, "amount of a wallet daily kharch must stay locked"
        if u.status_code == 200:
            assert g['paid_to'] == 'TEST_Ramu2'
        # checker cannot reverse
        rc = checker.post(f"{BASE_URL}/api/daily-kharch/{exp['id']}/reverse", json={"date": TODAY, "reason": "TEST galat"})
        assert rc.status_code == 403
        short = owner.post(f"{BASE_URL}/api/daily-kharch/{exp['id']}/reverse", json={"date": TODAY, "reason": "ab"})
        assert short.status_code == 422
        bal_before = next(w for w in owner.get(f"{BASE_URL}/api/daily-kharch/options").json()['wallets'] if w['id'] == STAFF)['balance']
        rv = owner.post(f"{BASE_URL}/api/daily-kharch/{exp['id']}/reverse", json={"date": TODAY, "reason": "TEST galat entry"})
        assert rv.status_code == 200, rv.text
        print('reverse', rv.text[:300])
        bal_after = next(w for w in owner.get(f"{BASE_URL}/api/daily-kharch/options").json()['wallets'] if w['id'] == STAFF)['balance']
        assert round(bal_after - bal_before, 2) == 7
        again = owner.post(f"{BASE_URL}/api/daily-kharch/{exp['id']}/reverse", json={"date": TODAY, "reason": "TEST again"})
        assert again.status_code in (400, 409)


# --- Wallet Spend individual / category + reverse + maker checker
class TestWalletSpend:
    def test_category_spend_payment_rejected(self, owner):
        pay = next(c for c in owner.get(f"{BASE_URL}/api/masters/expense-categories").json()['categories'] if c['name'] == 'Payment')
        r = owner.post(f"{BASE_URL}/api/roznamcha/expense", json={"wallet_id": STAFF, "amount": 5, "entry_date": TODAY, "site_id": SITE,
                       "spend_type": "category", "kharch_category_id": pay['id'], "paid_to_name": "TEST_x", "payment_mode": "cash", "remarks": "TEST"})
        assert r.status_code in (400, 409, 422)

    def test_category_spend_requires_remarks(self, owner):
        food = next(c for c in _cat_list(owner.get(f"{BASE_URL}/api/roznamcha/kharch-categories").json()) if c['name'] == 'Food')
        r = owner.post(f"{BASE_URL}/api/roznamcha/expense", json={"wallet_id": STAFF, "amount": 5, "entry_date": TODAY, "site_id": SITE,
                       "spend_type": "category", "kharch_category_id": food['id'], "paid_to_name": "TEST_x", "payment_mode": "cash", "remarks": ""})
        assert r.status_code == 400

    def test_individual_requires_party(self, owner):
        r = owner.post(f"{BASE_URL}/api/roznamcha/expense", json={"wallet_id": STAFF, "amount": 5, "entry_date": TODAY, "site_id": SITE,
                       "spend_type": "individual", "payment_mode": "cash", "remarks": ""})
        assert r.status_code == 400

    def test_individual_creates_payment_and_maker_checker(self, owner, checker):
        pay = next(c for c in owner.get(f"{BASE_URL}/api/masters/expense-categories").json()['categories'] if c['name'] == 'Payment')
        r = owner.post(f"{BASE_URL}/api/roznamcha/expense", json={"wallet_id": STAFF, "amount": 11, "entry_date": TODAY, "site_id": SITE,
                       "spend_type": "individual", "kharch_category_id": pay['id'], "linked_party_id": SUPPLIER, "paid_to_name": "",
                       "payment_mode": "cash", "remarks": "TEST individual"})
        assert r.status_code == 200, r.text
        d = r.json()
        CREATED['wallet_expenses'].append(d['expense_id'])
        assert d['message'] == 'Payment ban gaya aur party ke ledger me jud gaya' and d['payment_id']
        p = owner.get(f"{BASE_URL}/api/payments/{d['payment_id']}")
        assert p.status_code == 200
        pj = p.json().get('payment', p.json())
        assert pj.get('party_id') == SUPPLIER and float(pj.get('amount')) == 11
        # owner (maker) cannot check own wallet spend
        mk = owner.post(f"{BASE_URL}/api/roznamcha/expenses/{d['expense_id']}/check", json={"status": "checked"})
        print('owner check', mk.status_code, mk.text[:200])
        assert mk.status_code == 403 and mk.json()['detail'] == MAKER_MSG
        # owner cannot verify own payment on Checking
        vk = owner.post(f"{BASE_URL}/api/checking/payments/{d['payment_id']}/verify", json={"checked_status": "checked"})
        print('owner verify', vk.status_code, vk.text[:200])
        assert vk.status_code == 403 and MAKER_MSG in vk.text
        # checker can reverse? no
        rc = checker.post(f"{BASE_URL}/api/roznamcha/expenses/{d['expense_id']}/reverse", json={"date": TODAY, "reason": "TEST galat"})
        assert rc.status_code == 403
        # checker can check owner entry
        ck = checker.post(f"{BASE_URL}/api/roznamcha/expenses/{d['expense_id']}/check", json={"status": "checked"})
        print('checker check', ck.status_code, ck.text[:200])
        assert ck.status_code == 200
        # owner reverses (history kept)
        rv = owner.post(f"{BASE_URL}/api/roznamcha/expenses/{d['expense_id']}/reverse", json={"date": TODAY, "reason": "TEST wapas"})
        print('reverse', rv.status_code, rv.text[:300])
        assert rv.status_code == 200
        rows = owner.get(f"{BASE_URL}/api/roznamcha/expenses", params={"wallet_id": STAFF}).json()
        rows = rows.get('expenses', rows) if isinstance(rows, dict) else rows
        orig = next((x for x in rows if x['id'] == d['expense_id']), None)
        assert orig is not None, 'original kept in history'

    def test_category_spend_ok(self, owner):
        food = next(c for c in _cat_list(owner.get(f"{BASE_URL}/api/roznamcha/kharch-categories").json()) if c['name'] == 'Food')
        r = owner.post(f"{BASE_URL}/api/roznamcha/expense", json={"wallet_id": STAFF, "amount": 3, "entry_date": TODAY, "site_id": SITE,
                       "spend_type": "category", "kharch_category_id": food['id'], "paid_to_name": "TEST_chaiwala", "payment_mode": "cash", "remarks": "TEST chai"})
        assert r.status_code == 200, r.text
        assert not r.json().get('payment_id')
        CREATED['wallet_expenses'].append(r.json()['expense_id'])
        rv = owner.post(f"{BASE_URL}/api/roznamcha/expenses/{r.json()['expense_id']}/reverse", json={"date": TODAY, "reason": "TEST cleanup"})
        assert rv.status_code == 200


def teardown_module(module):
    json.dump(CREATED, open('/tmp/wk_created.json', 'w'))
