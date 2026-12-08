"""Monday mail slow-report line (slow_reads.py): which reads are counted, and the one line the mail shows."""
import asyncio
import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import slow_reads  # noqa: E402


class Rows:
    def __init__(self, rows):
        self.rows, self.writes = rows, []

    async def update_one(self, query, change, upsert):
        self.writes.append((query, change, upsert))

    def find(self, *_a):
        return self

    def sort(self, *_a):
        return self

    async def to_list(self, n):
        return self.rows[:n]


class Db:
    def __init__(self, rows=()):
        self.slow_reads = Rows(list(rows))


def counted(context, ms):
    db = Db()

    async def run():
        slow_reads.note(db, context, ms)
        await asyncio.sleep(0)
        await asyncio.sleep(0)
    asyncio.run(run())
    return db.slow_reads.writes


def test_only_slow_company_gets_are_counted():
    page = {"method": "GET", "company_id": "c1", "path": "/api/ledgers/4f33a03f-a747-4c5e-8592-c084f9a7fa70"}
    (query, change, upsert), = counted(page, 3500)
    assert query["path"] == "/api/ledgers/{id}" and change["$inc"] == {"count": 1} and change["$max"]["worst_ms"] == 3500 and "at" in change["$max"] and upsert
    assert not counted(page, 2999)
    assert not counted({**page, "method": "POST"}, 9000)
    assert not counted({**page, "company_id": None}, 9000)
    assert not counted({**page, "app_inner": "x"}, 9000)   # an owner-app inner read counts under its outer read
    assert not counted({**page, "path": "/api/owner-app/v1/check"}, 9000)   # the Report check self-test


def test_week_line():
    db = Db([{"path": "/api/dues-advance-book", "count": 4, "worst_ms": 5200}])
    line = asyncio.run(slow_reads.week_line(db, "c1", date(2026, 12, 7)))
    assert "/dues-advance-book 4 baar (sabse dheema 5.2 s)" in line
    assert asyncio.run(slow_reads.week_line(Db(), "c1", date(2026, 12, 7))) == ""
    assert slow_reads.week_of(date(2026, 12, 13)) == "2026-12-07"
