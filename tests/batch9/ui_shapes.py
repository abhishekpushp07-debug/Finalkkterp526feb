"""Batch9 UI audit helper (GET-only): dump payload shapes the report screens must render (nested cells, row counts)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, '/app/backend/tests')
sys.path.insert(0, '/app/tests/batch9')
from auth_session_helper import login_session, BASE_URL  # noqa: E402
from probe import PATHS  # noqa: E402


def shape(v):
    if isinstance(v, list):
        rows = [r for r in v if isinstance(r, dict)]
        nested = sorted({k for r in rows for k, x in r.items() if isinstance(x, (dict, list))})
        return {'rows': len(v), 'keys': list(rows[0].keys()) if rows else [], 'nested_cells': nested}
    if isinstance(v, dict):
        return {k: shape(x) if isinstance(x, (dict, list)) else type(x).__name__ for k, x in v.items()}
    return type(v).__name__


if __name__ == '__main__':
    s = login_session('FU1750', '9017532522')
    out = {}
    for code, path in PATHS.items():
        r = s.get(BASE_URL + path, params={'period': 'fy', 'date_to': '2026-11-17'}, timeout=120)
        out[code] = {'status': r.status_code, 'shape': shape(r.json()) if r.ok else r.text[:200]}
    Path('/app/test_reports/batch9/ui_shapes.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1)[:20000])
