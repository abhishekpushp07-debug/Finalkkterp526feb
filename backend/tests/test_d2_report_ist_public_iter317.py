# Pocket D2 (2026-11-29): Reports Center presets end on India's day; preset == typed India dates (public URL, ST7301 owner, read only)
import json
import os
import pytest
import requests

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL') or open('/app/frontend/.env').read().split('REACT_APP_BACKEND_URL=')[1].split()[0]
BASE_URL = BASE_URL.rstrip('/')
from datetime import datetime  # noqa: E402
from zoneinfo import ZoneInfo  # noqa: E402

from auth_session_helper import login_session  # noqa: E402

H = {}   # a fresh ST7301 owner sign-in (the old saved token file has expired)
TODAY = os.environ.get('D2_TODAY') or datetime.now(ZoneInfo('Asia/Kolkata')).date().isoformat()
ROUTES = ['/operations/checking-status', '/operations/audit-trail', '/operations/exception-report', '/financial/tax-summary',
          '/parties/supplier-analysis', '/operations/summary-dashboard', '/financial/summary', '/operations/challan-register',
          '/financial/payments-analysis', '/operations/user-activity']
VOLATILE = {'generated_at', 'generated', 'as_of', 'took_ms', 'elapsed_ms', 'cached_at'}


def get(path, **params):
    if not H:
        H.update(Authorization=login_session("ST7301", "9111107301").headers["Authorization"])
    r = requests.get(f"{BASE_URL}/api/reports{path}", headers=H, params=params, timeout=120)
    assert r.status_code == 200, f"{path} {params} -> {r.status_code} {r.text[:200]}"
    return r.json()


def clean(o):
    if isinstance(o, dict):
        return {k: clean(v) for k, v in o.items() if k not in VOLATILE}
    if isinstance(o, list):  # audit-trail by_module ties come in random order even between two identical calls (pre-existing)
        return sorted((clean(v) for v in o), key=lambda x: json.dumps(x, sort_keys=True))
    return o


@pytest.mark.parametrize("path", ROUTES)
def test_fy_ends_india_today_and_equals_typed(path):
    fy = get(path, period='fy')
    assert fy.get('period', {}).get('to') == TODAY, fy.get('period')
    typed = get(path, from_date='2026-04-01', to_date=TODAY)
    assert json.dumps(clean(fy), sort_keys=True) == json.dumps(clean(typed), sort_keys=True)


@pytest.mark.parametrize("path", ['/operations/checking-status', '/operations/audit-trail', '/operations/exception-report', '/financial/tax-summary'])
def test_today_is_india_day_and_equals_typed(path):
    t = get(path, period='today')
    assert t['period'] == {'from': TODAY, 'to': TODAY} or (t['period'].get('from') == TODAY and t['period'].get('to') == TODAY)
    typed = get(path, from_date=TODAY, to_date=TODAY)
    assert json.dumps(clean(t), sort_keys=True) == json.dumps(clean(typed), sort_keys=True)


@pytest.mark.parametrize("path", ['/operations/checking-status', '/parties/supplier-analysis', '/financial/tax-summary'])
def test_month_equals_typed(path):
    m = get(path, period='month')
    assert m['period'].get('from') == TODAY[:8] + '01' and m['period'].get('to') == TODAY
    typed = get(path, from_date=TODAY[:8] + '01', to_date=TODAY)
    assert json.dumps(clean(m), sort_keys=True) == json.dumps(clean(typed), sort_keys=True)


def test_today_checking_status_includes_after_midnight_entries():
    t = get('/operations/checking-status', period='today')
    assert t['sections']['summary']['entry_count'] > 0
