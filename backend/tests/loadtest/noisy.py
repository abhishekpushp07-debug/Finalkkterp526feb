"""Noisy neighbour: one LOADTEST company opens heavy reports back to back (C at a time) while driver.py measures the others.
  python3 noisy.py <company_index> <concurrency> <seconds>"""
import asyncio
import json
import sys
import time
from collections import Counter

import aiohttp

sys.path.insert(0, "/app/backend/tests/loadtest")
sys.path.insert(0, "/app/backend")
import fixture  # noqa: E402
from driver import BASE, pct  # noqa: E402

HEAVY = ["/api/reports/operations/document-aging?from_date=2016-04-01&to_date=2026-12-31",
         "/api/simple-reports/sites/money-snapshot?date_from=2016-04-01&date_to=2026-12-31",
         "/api/expense-reports/cash-vs-accrual",
         "/api/reports/operations/audit-trail?from_date=2016-04-01&to_date=2026-12-31",
         "/api/simple-reports/company/total-party-dues?date_from=2016-04-01&date_to=2026-12-31",
         "/api/dues-advance-book",
         "/api/reports/operations/exception-report?from_date=2016-04-01&to_date=2026-12-31"]


async def main(index, conc, seconds):
    m = json.loads(open("/app/test_reports/loadtest/manifest.json").read())
    c = m["companies"][index]
    head = {"Authorization": "Bearer " + fixture.tokens({"companies": [c]})[c["id"]][0]}
    stop, times, codes = time.monotonic() + seconds, [], Counter()

    async def loop(k):
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=120)) as http:
            n = k
            while time.monotonic() < stop:
                t0 = time.perf_counter()
                try:
                    async with http.get(BASE + HEAVY[n % len(HEAVY)], headers=head) as r:
                        await r.read()
                        codes[r.status] += 1
                except (aiohttp.ClientError, asyncio.TimeoutError) as exc:
                    codes[type(exc).__name__] += 1
                times.append((time.perf_counter() - t0) * 1000)
                n += 1
    await asyncio.gather(*(loop(k) for k in range(conc)))
    print(json.dumps({"noisy_company": c["code"], "big": c["big"], "concurrency": conc, "reports": len(times), "codes": dict(codes),
                      "p50": pct(times, 50), "p95": pct(times, 95)}))


if __name__ == "__main__":
    asyncio.run(main(int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])))
