import json
from pathlib import Path

import requests


def load_base_url() -> str:
    env_path = Path('/app/frontend/.env')
    for line in env_path.read_text().splitlines():
        if line.startswith('REACT_APP_BACKEND_URL='):
            return line.split('=', 1)[1].strip()
    raise RuntimeError('REACT_APP_BACKEND_URL missing in frontend/.env')


BASE_URL = load_base_url().rstrip('/')
SITE_ID = '6f0fab95-ecff-4c3a-bb12-21c0dcaaad6a'
ITEM_ID = 'd1b98c72-4c41-4ac0-8511-c978248091b3'
VEHICLE_ID = '572bdec3-5d30-45cf-880b-2aab3aa29105'
BANK_ID = '9d866707-c163-4030-9a3b-cb78f03bbcc1'


def main():
    s = requests.Session()
    login = s.post(
        f'{BASE_URL}/api/auth/login',
        json={'company_code': 'XX0000', 'phone': '1'},
        timeout=30,
    )
    login.raise_for_status()
    token = login.json()['token']
    s.headers.update({'Authorization': f'Bearer {token}'})

    out = {'base_url': BASE_URL}

    out['vehicle_options'] = s.get(
        f'{BASE_URL}/api/inventory/vehicle-options',
        timeout=30,
    ).json()

    out['smart_items_diesel'] = s.get(
        f'{BASE_URL}/api/masters/smart/items',
        params={'search': 'diesel', 'site_id': SITE_ID, 'limit': 20},
        timeout=30,
    ).json()

    out['smart_items_phaud'] = s.get(
        f'{BASE_URL}/api/masters/smart/items',
        params={'search': 'PHAUD', 'site_id': SITE_ID, 'limit': 20},
        timeout=30,
    ).json()

    out['stock'] = s.get(
        f'{BASE_URL}/api/inventory/stock',
        params={'site_id': SITE_ID, 'item_id': ITEM_ID},
        timeout=30,
    ).json()

    out['vehicle_fuel'] = s.get(
        f'{BASE_URL}/api/inventory/vehicle-fuel',
        params={
            'vehicle_id': VEHICLE_ID,
            'site_id': SITE_ID,
            'from_date': '2029-06-01',
            'to_date': '2029-06-30',
        },
        timeout=30,
    ).json()

    out['vehicle_fuel_all_time'] = s.get(
        f'{BASE_URL}/api/inventory/vehicle-fuel',
        params={
            'vehicle_id': VEHICLE_ID,
            'site_id': SITE_ID,
        },
        timeout=30,
    ).json()

    out['bank_book'] = s.get(
        f'{BASE_URL}/api/reports/bank-book',
        params={
            'bank_account_id': BANK_ID,
            'from_date': '2029-06-01',
            'to_date': '2029-06-30',
        },
        timeout=30,
    ).json()

    print(json.dumps(out, indent=2))


if __name__ == '__main__':
    main()
