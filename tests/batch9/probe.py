"""Batch9 quick GET smoke over the 19 stock reports (read-only)."""
import json
import sys

sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import login_session, BASE_URL  # noqa: E402

PATHS = {
    'N01': '/api/inventory-reports/valuation', 'N02': '/api/inventory-reports/movement', 'N03': '/api/inventory-reports/low-stock',
    'N06': '/api/inventory-reports/rate-history', 'N07': '/api/inventory-reports/supplier-purchase', 'N08': '/api/inventory-reports/consumption',
    'N09': '/api/inventory-reports/dead-stock', 'I13': '/api/reports/inventory/stock-summary', 'I14': '/api/reports/inventory/movement-summary',
    'I16': '/api/reports/inventory/consumption-analysis', 'I18': '/api/reports/inventory/reorder-analysis', 'I19': '/api/reports/inventory/abc-analysis',
    'I20': '/api/reports/inventory/dead-stock', 'I21': '/api/reports/inventory/rate-variance', 'I22': '/api/reports/inventory/supplier-wise-purchase',
    'I24': '/api/reports/inventory/expiry-tracking', 'D13': '/api/detailed-reports/inventory-transactions',
    'Q04': '/api/simple-reports/suppliers/rate-compare', 'V46': '/api/reports/parties/rate-comparison',
}

if __name__ == '__main__':
    s = login_session('FU1750', '9017532522')
    wide = {'date_from': '2026-01-01', 'date_to': '2026-12-31', 'from_date': '2026-01-01', 'to_date': '2026-12-31'}
    for code, path in PATHS.items():
        r = s.get(BASE_URL + path, params=wide, timeout=120)
        body = r.json() if r.headers.get('content-type', '').startswith('application/json') else r.text[:200]
        summary = body.get('summary') or body.get('sections', {}).get('summary') if isinstance(body, dict) else body
        print(code, r.status_code, json.dumps(summary)[:400] if r.ok else str(body)[:300])
