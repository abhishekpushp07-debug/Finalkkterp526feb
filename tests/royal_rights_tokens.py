# Fetch tokens for ST7301 non-owner users (read-only login, no PIN creation) for Home showcase rights check.
import os, re, time, requests, json
BASE = re.search(r"REACT_APP_BACKEND_URL=(.*)", open('/app/frontend/.env').read()).group(1).strip()
PIN = re.search(r"TEST_LOGIN_PIN: `(\d+)`", open('/app/memory/test_credentials.md').read()).group(1)
out = {}
for phone in os.environ["PHONES"].split(","):
    r = requests.post(f"{BASE}/api/auth/login", json={"company_code": os.environ["CODE"], "phone": phone, "pin": PIN}, timeout=30)
    d = r.json() if r.headers.get('content-type', '').startswith('application/json') else {}
    print(phone, r.status_code, {k: (v if k != 'token' and k != 'access_token' else '***') for k, v in d.items() if k in ('pin_step', 'detail', 'token', 'access_token')})
    tok = d.get('access_token') or d.get('token')
    if tok:
        out[phone] = tok
        me = requests.get(f"{BASE}/api/auth/me", headers={"Authorization": f"Bearer {tok}"}).json()
        print('  is_owner', me.get('is_owner'), 'super', me.get('is_super_admin'), 'role', me.get('role'))
    time.sleep(10)
json.dump(out, open('/tmp/royal_tokens_' + os.environ['CODE'] + '.json', 'w'))
