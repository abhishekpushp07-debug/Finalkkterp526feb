"""Phase 2 Step 14: one-at-a-time timing of every GET (NI0901), so a slow handler cannot hide behind another.
Writes /app/test_reports/phase2/sequential_timing.json"""
import json
import re
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, '/app/tests/phase2')
from api_sweep_ids import BASE, ROUTES, fill, own_ids  # noqa: E402

token = Path('/app/test_reports/phase2/tmp/ni_token').read_text().strip()
H = {'Authorization': 'Bearer ' + token}
q = {'from_date': '2026-04-01', 'to_date': '2026-11-30'}
rows = []
for p in ROUTES:
    url = BASE + fill(p, own_ids)
    t = time.perf_counter()
    try:
        r = requests.get(url, headers=H, params=q, timeout=120)
        status, size = r.status_code, len(r.content)
    except requests.RequestException:
        status, size = 0, 0
    rows.append((round((time.perf_counter() - t) * 1000), p, status, size))
rows.sort(reverse=True)
total = sum(r[0] for r in rows)
out = {'routes': len(rows), 'total_ms': total, 'p50_ms': rows[len(rows) // 2][0], 'p95_ms': rows[len(rows) // 20][0], 'slowest': rows[:25]}
Path('/app/test_reports/phase2/sequential_timing.json').write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
