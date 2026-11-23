"""Speed probe for ONE save (a challan in the throwaway company ST7301): prints every database round trip the save makes, in order.
    python seq_write.py            -> makes one test challan "SPD-<time>" (kept; nothing is deleted)"""
import asyncio
import collections
import logging
import os
import sys
import time

sys.path.insert(0, '/app/backend')
os.chdir('/app/backend')
from pymongo import monitoring  # noqa: E402


class Listener(monitoring.CommandListener):
    def __init__(self):
        self.rows, self.open = [], {}

    def started(self, e):
        if e.command_name in ('hello', 'ping', 'endSessions', 'isMaster'):
            return
        c = e.command
        self.open[e.request_id] = len(self.rows)
        self.rows.append([time.perf_counter(), None, e.command_name, str(c.get(e.command_name)), str(c.get('filter') or c.get('pipeline') or c.get('q') or c.get('query') or '')])

    def succeeded(self, e):
        i = self.open.pop(e.request_id, None)
        if i is not None:
            self.rows[i][1] = time.perf_counter()

    failed = succeeded


lst = Listener()
monitoring.register(lst)
logging.disable(logging.CRITICAL)
import httpx  # noqa: E402
import server  # noqa: E402


async def main():
    who = "ST7301_9111107301"
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t") as c:
        h = {"Authorization": "Bearer " + open(f"/tmp/t_{who}").read().strip()}
        last = (await c.get("/api/challans?limit=1&page=1", headers=h)).json()["challans"][0]
        old = (await c.get(f"/api/challans/{last['id']}", headers=h)).json()["challan"]
        body = {k: old.get(k) for k in ("challan_date", "site_id", "party_id", "party_type", "vehicle_no", "line_items", "grand_total")}
        body["company_challan_no"] = f"SPD-{int(time.time())}"
        lst.rows.clear()
        t0 = time.perf_counter()
        r = await c.post("/api/challans", headers=h, json=body)
        took = (time.perf_counter() - t0) * 1000
        rows = list(lst.rows)
        spans = sorted((a, b or a) for a, b, *_ in rows)
        stages, edge = 0, -1.0
        for a, b in spans:
            if a > edge:
                stages += 1
            edge = max(edge, b)
        print(r.status_code, r.text[:160])
        print(f"commands={len(rows)} serial stages={stages} wall={took:.0f}ms")
        for a, b, name, coll, f in rows:
            print(f"{(a - t0) * 1000:7.1f} {name:<14} {coll:<28} {f[:110]}")
        print(collections.Counter(f"{n}:{c}" for _, _, n, c, _ in rows).most_common(40))


asyncio.run(main())
