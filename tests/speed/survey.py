"""Speed survey: every GET screen-call that needs no id, for one login. Prints database round trips per call,
worst first ("stages" = groups of reads that had to wait for one another). Read-only.
    python survey.py NI0901_9111100901 [min_stages]"""
import asyncio
import sys
import time

sys.path.insert(0, "/app/tests/speed")
import golden  # noqa: E402  (brings the listener and the in-process app)
import httpx  # noqa: E402
from fastapi.routing import APIRoute  # noqa: E402

SKIP = ("export", "download", "backup", "/ceo/", "pdf", "excel", "xlsx", "/health", "docs", "openapi", "stream", "/ws")


async def main(who, floor):
    token = open(f"/tmp/t_{who}").read().strip()
    paths = sorted({r.path for r in golden.server.app.routes if isinstance(r, APIRoute) and "GET" in r.methods
                    and "{" not in r.path and not any(word in r.path for word in SKIP)})
    rows = []
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=golden.server.app), base_url="http://t") as client:
        for path in paths:
            golden.listener.take()
            started = time.perf_counter()
            try:
                response = await asyncio.wait_for(client.get(path, headers={"Authorization": f"Bearer {token}"}), 60)
                status, size = response.status_code, len(response.content)
            except Exception as error:
                status, size = type(error).__name__, 0
            commands, stages = golden.listener.take()
            rows.append((stages, commands, round((time.perf_counter() - started) * 1000), status, size, path))
    print(f"{len(rows)} calls; status counts: " + ", ".join(f"{s}={sum(1 for r in rows if r[3] == s)}" for s in sorted({r[3] for r in rows}, key=str)))
    for stages, commands, ms, status, size, path in sorted(rows, reverse=True):
        if stages >= floor and status == 200:
            print(f"stages={stages:<4} cmds={commands:<5} {ms:>5}ms {size:>8}b  {path}")


asyncio.run(main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 8))
