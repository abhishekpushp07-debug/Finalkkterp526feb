"""In-process CPU profile of the routine-screen mix (ptrace is not allowed here, so the app runs inside this script). Reads only."""
import asyncio
import cProfile
import io
import json
import os
import pstats
import random
import sys
import time

sys.path.insert(0, "/app/backend/tests/loadtest")
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import fixture  # noqa: E402

fixture.mongo()
import httpx  # noqa: E402
from server import app  # noqa: E402
from driver import PATHS, WEIGHTS  # noqa: E402


async def main(n, rounds):
    manifest = json.loads(open("/app/test_reports/loadtest/manifest.json").read())
    companies = manifest["companies"][:10]
    tokens = fixture.tokens({"companies": companies})
    rng = random.Random(7)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://lt") as client:
        async def one(path=None):
            c = rng.choice(companies)
            r = await client.get(path or rng.choices(PATHS, WEIGHTS)[0], headers={"Authorization": "Bearer " + rng.choice(tokens[c["id"]])})
            return r.status_code
        await asyncio.gather(*(one() for _ in range(40)))
        prof = cProfile.Profile()
        t0 = time.perf_counter()
        prof.enable()
        codes = []
        for _ in range(rounds):
            codes += await asyncio.gather(*(one(sys.argv[3] if len(sys.argv) > 3 else None) for _ in range(n)))
        prof.disable()
        wall = time.perf_counter() - t0
    total = n * rounds
    print("requests", total, "codes", {c: codes.count(c) for c in set(codes)}, "wall ms/request", round(wall * 1000 / total, 2))
    groups = {}
    for (file, _line, name), (_cc, _nc, tt, _ct, _callers) in pstats.Stats(prof).stats.items():
        if name == "<method 'poll' of 'select.epoll' objects>":
            continue
        g = ("app:" + file.split("/app/backend/")[1].split("/")[0]) if "/app/backend/" in file else \
            (file.split("site-packages/")[1].split("/")[0] if "site-packages/" in file else ("stdlib:" + file.rsplit("/", 1)[-1] if "/" in file else name[:40]))
        groups[g] = groups.get(g, 0) + tt
    busy = sum(groups.values())
    print("CPU ms/request (excluding waiting):", round(busy * 1000 / total, 2))
    for g, tt in sorted(groups.items(), key=lambda kv: -kv[1])[:30]:
        print(f"  {g:60s} {tt * 1000 / total:6.3f} ms/request")
    for key in ("tottime",):
        out = io.StringIO()
        pstats.Stats(prof, stream=out).sort_stats(key).print_stats(28)
        print("\n".join(line[:170] for line in out.getvalue().splitlines()[6:40]))


if __name__ == "__main__":
    asyncio.run(main(int(sys.argv[1]), int(sys.argv[2])))
