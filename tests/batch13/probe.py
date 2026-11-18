"""Batch13 probe: GET the 20 reports for one window and print their headline numbers (read-only)."""
import json
import sys
sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import login_session  # noqa: E402

L = 'http://localhost:8001'
W = {'date_from': '2026-04-01', 'date_to': '2026-11-17'}
C = {'period': 'custom', 'from_date': '2026-04-01', 'to_date': '2026-11-17'}
R = [('Q16', '/api/simple-reports/company/money-summary', W), ('Q17', '/api/simple-reports/company/gross-profit', W),
     ('Q18', '/api/simple-reports/company/net-profit', W), ('Q19', '/api/simple-reports/company/where-money-went', W),
     ('Q20', '/api/simple-reports/company/cashflow', W), ('Q21', '/api/simple-reports/company/detailed-analysis', {**W, 'view': 'report'}),
     ('F01', '/api/reports/financial/summary', C), ('F05', '/api/reports/financial/expenses-analysis', C),
     ('F06', '/api/reports/financial/cash-flow', C), ('F07', '/api/reports/financial/profitability', C),
     ('D05', '/api/detailed-reports/total-expense', W), ('E01', '/api/expense-reports/summary', W),
     ('E03', '/api/expense-reports/by-category', W), ('E04', '/api/expense-reports/monthly-trend', W),
     ('E05', '/api/expense-reports/cash-vs-accrual', W), ('E06', '/api/expense-reports/top-expenses', W),
     ('E07', '/api/expense-reports/by-party', W), ('E08', '/api/expense-reports/checking-status', W),
     ('E09', '/api/expense-reports/daily', W), ('L05', '/api/reports/expense-register', {'from_date': W['date_from'], 'to_date': W['date_to']})]
s = login_session('FU1750', '9017532522')
out = {}
for code, path, params in R:
    r = s.get(L + path, params=params, timeout=180)
    body = r.json() if r.headers.get('content-type', '').startswith('application/json') else {}
    head = body.get('tiles') or (body.get('sections') or {}).get('summary') or (body.get('sections') or {}).get('overview') or body.get('summary') or {}
    out[code] = {'status': r.status_code, 'report_name': body.get('report_name'), 'keys': sorted(body)[:14],
                 'sections': sorted((body.get('sections') or {}))[:14], 'head': head if isinstance(head, dict) else str(head)[:200]}
    print(code, r.status_code, json.dumps(out[code], default=str)[:900])
open('/app/test_reports/batch13/probe.json', 'w').write(json.dumps(out, indent=1, default=str))
