"""Batch10 probe (GET-only): payload shapes of the 17 bills/challans/GRN/payment register & reconciliation reports."""
import json
import sys
from pathlib import Path

sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import login_session, BASE_URL  # noqa: E402

PATHS = {
    'Q22': '/api/simple-reports/payments/summary', 'Q23': '/api/simple-reports/payments/by-bank',
    'Q24': '/api/simple-reports/payments/by-party-type', 'Q25': '/api/simple-reports/payments/due-vs-paid',
    'Q26': '/api/simple-reports/payments/recent', 'F02': '/api/reports/financial/bills-analysis',
    'F03': '/api/reports/financial/payments-analysis', 'I15': '/api/reports/inventory/grn-register',
    'D01': '/api/detailed-reports/bills', 'D02': '/api/detailed-reports/payments', 'D04': '/api/detailed-reports/challans', 'Q25': '/api/simple-reports/payments/due-vs-paid',
    'V42': '/api/reports/parties/payment-history', 'L03': '/api/reports/bill-register', 'L04': '/api/reports/payment-register',
    'L09': '/api/reports/challan-register', 'O49': '/api/reports/operations/challan-register', 'O59': '/api/reports/operations/mismatch-report',
}


def shape(v, depth=0):
    if isinstance(v, list):
        rows = [r for r in v if isinstance(r, dict)]
        return {'rows': len(v), 'keys': list(rows[0].keys()) if rows else [], 'sample': rows[0] if rows and depth == 1 else None}
    if isinstance(v, dict):
        return {k: shape(x, depth + 1) if isinstance(x, (dict, list)) else x for k, x in v.items()}
    return v


if __name__ == '__main__':
    s = login_session('FU1750', '9017532522')
    out = {}
    for code, path in PATHS.items():
        r = s.get('http://localhost:8001' + path, params={'from_date': '2026-04-01', 'to_date': '2026-11-17', 'date_from': '2026-04-01', 'date_to': '2026-11-17'}, timeout=120)
        out[code] = {'status': r.status_code, 'shape': shape(r.json()) if r.ok else r.text[:300]}
    Path('/app/test_reports/batch10/probe_shapes.json').write_text(json.dumps(out, indent=1, default=str))
    for code, v in out.items():
        print('==', code, v['status'], json.dumps(v['shape'], default=str)[:700])
