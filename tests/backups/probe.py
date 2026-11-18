"""Quick API probe for backups, lender statements, site trace and cron webhooks (owner FU1750). Writes only a manual backup."""
import os
import sys

import requests
from dotenv import dotenv_values

sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import BASE_URL, login_session  # noqa: E402

API = f'{BASE_URL}/api'
s = login_session('FU1750', '9017532522')


def show(label, r, keys=None):
    try:
        body = r.json()
    except ValueError:
        body = {'bytes': len(r.content), 'type': r.headers.get('content-type'), 'file': r.headers.get('content-disposition')}
    if keys and isinstance(body, dict):
        body = {k: body.get(k) for k in keys}
    print(f'{label}: {r.status_code} {str(body)[:600]}')
    return body


mode = sys.argv[1] if len(sys.argv) > 1 else 'all'
if mode in ('all', 'backup'):
    show('health', s.get(f'{API}/admin/backups'), ['status', 'message', 'last_backup', 'off_server_verified'])
    b = show('run', s.post(f'{API}/admin/backups/run', timeout=180))
    bid = (b.get('backup') or {}).get('id')
    show('health2', s.get(f'{API}/admin/backups'), ['status', 'server_copy_ok', 'off_server_verified', 'daily_late'])
    show('list', s.get(f'{API}/admin/backups/list'))
    if bid:
        d = show('detail', s.get(f'{API}/admin/backups/{bid}'), ['kept_on_restore'])
        show('verify', s.post(f'{API}/admin/backups/{bid}/verify', timeout=180))
        r = s.get(f'{API}/admin/backups/{bid}/excel', timeout=180)
        show('backup excel', r)
        open('/tmp/backup.xlsx', 'wb').write(r.content)
    r = s.get(f'{API}/admin/backups/live/excel', timeout=180)
    show('live excel', r)
    open('/tmp/live.xlsx', 'wb').write(r.content)
if mode in ('all', 'statements'):
    show('months', s.get(f'{API}/lender-statements/months'))
    m = show('month', s.get(f'{API}/lender-statements/2026-10'), ['label', 'totals', 'saved', 'can_regenerate', 'in_progress'])
    r = s.get(f'{API}/lender-statements/2026-10/pdf', timeout=120)
    show('all pdf', r)
    open('/tmp/all.pdf', 'wb').write(r.content)
    r = s.get(f'{API}/lender-statements/2026-10/excel', timeout=120)
    show('all xlsx', r)
    open('/tmp/all_stmt.xlsx', 'wb').write(r.content)
    show('regen', s.post(f'{API}/lender-statements/2026-10/regenerate', timeout=180))
    show('month after', s.get(f'{API}/lender-statements/2026-10'), ['saved'])
    show('regen current month (409)', s.post(f'{API}/lender-statements/2026-11/regenerate'))
if mode in ('all', 'trace'):
    t = show('trace grand', s.get(f'{API}/simple-reports/company/site-trace', timeout=120), ['site', 'all_match', 'bridges'])
    t = show('trace site A', s.get(f'{API}/simple-reports/company/site-trace', params={'site_id': '784cea58-f95f-4a1a-9ecb-b02c01269803'}, timeout=120),
             ['site', 'all_match', 'status_value'])
    r = s.get(f'{API}/simple-reports/company/site-trace/excel', params={'site_id': '784cea58-f95f-4a1a-9ecb-b02c01269803'}, timeout=120)
    show('trace excel', r)
    open('/tmp/trace.xlsx', 'wb').write(r.content)
if mode in ('all', 'cron'):
    secret = dotenv_values('/app/backend/.env')['WEBHOOK_CRON_SECRET']
    show('cron no auth', requests.post(f'{API}/cron/daily-backup', json={}, timeout=30))
    show('cron bad auth', requests.post(f'{API}/cron/daily-backup', json={}, headers={'Authorization': 'Bearer nope'}, timeout=30))
    show('cron bad body', requests.post(f'{API}/cron/daily-backup', data='[', headers={'Authorization': f'Bearer {secret}', 'Content-Type': 'application/json'}, timeout=30))
    run = os.environ.get('RUN', 'probe-run-1')
    show('cron backup', requests.post(f'{API}/cron/daily-backup', json={'event': 'schedule.triggered', 'run_id': run, 'data': None},
                                      headers={'Authorization': f'Bearer {secret}', 'X-Webhook-Id': run}, timeout=30))
    show('cron statements', requests.post(f'{API}/cron/lender-statements', json={'event': 'schedule.triggered', 'run_id': run, 'data': None},
                                          headers={'Authorization': f'Bearer {secret}', 'X-Webhook-Id': run}, timeout=30))
