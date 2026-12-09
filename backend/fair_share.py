"""FAIR_SHARE_V1 (scale plan 11 Dec 2026): one company's heavy reports must not slow other companies.
A read whose address has recently taken longer than HEAVY_MS (learned only in calm moments) is "heavy". Per server process: each
company runs at most one heavy read at a time, and at most HEAVY_SLOTS heavy reads run together across all companies; the rest wait
their turn (a company waits only behind its own heavy reads and at most one heavy read of each other company). Routine screens never wait."""
import asyncio
import re
import time
from collections import deque
from contextlib import asynccontextmanager
from statistics import median

from fastapi import HTTPException

HEAVY_MS, HEAVY_SLOTS, WAIT_S, KEEP_PATHS, CALM = 150, 2, 30, 4000, 8
ID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}|\d{3,}")
_recent: dict[str, deque] = {}   # address -> its last own working times (ms)
_mine: dict[str, list] = {}   # company -> [its own one-at-a-time gate, how many of its heavy reads are here]
_slots = asyncio.Semaphore(HEAVY_SLOTS)
stats = {"heavy": 0, "waited": 0, "wait_ms_max": 0, "refused": 0}
BUSY = "Abhi bahut saari badi reports ek saath khul rahi hain. Thodi der me phir kholiye."


def address(path: str) -> str:
    return ID.sub("{id}", path)


def is_heavy(path: str) -> bool:
    """Heavy = its typical (middle) time is long. A dashboard that is slow only right after a save (fresh figures) stays routine."""
    seen = _recent.get(address(path))
    return bool(seen) and len(seen) >= 5 and median(seen) >= HEAVY_MS


def learn(path: str, ms: float, busy: int) -> None:
    """`ms` = the read's own working time (never its waiting time). Learned only in calm moments, and the first time an address is
    seen does not count (a just-started server is slow once for everything): routine pages must never be taken for heavy ones."""
    if busy > CALM:
        return
    key = address(path)
    seen = _recent.get(key)
    if seen is None:
        if len(_recent) < KEEP_PATHS:
            _recent[key] = deque(maxlen=15)
        return
    seen.append(ms)


async def _take(gate):
    try:
        await asyncio.wait_for(gate.acquire(), WAIT_S)
    except TimeoutError:
        stats["refused"] += 1
        raise HTTPException(503, BUSY, headers={"Retry-After": "3"}) from None


@asynccontextmanager
async def turn(company_id: str):
    entry = _mine.setdefault(company_id, [asyncio.Semaphore(1), 0])
    entry[1] += 1
    t0 = time.perf_counter()
    stats["heavy"] += 1
    try:
        await _take(entry[0])
        try:
            await _take(_slots)
            try:
                waited = (time.perf_counter() - t0) * 1000
                if waited > 5:
                    stats["waited"] += 1
                    stats["wait_ms_max"] = max(stats["wait_ms_max"], round(waited))
                yield
            finally:
                _slots.release()
        finally:
            entry[0].release()
    finally:
        entry[1] -= 1
        if entry[1] == 0:
            _mine.pop(company_id, None)
