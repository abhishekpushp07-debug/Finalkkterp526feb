"""R-BUG-174: after the report helper restarts, the old helper's pipe closing (EOF) is never handed to a request waiting on the new helper.
Read only: starts its own helper processes and asks one plain read."""
import asyncio
import os
import sys
import uuid

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import report_lane as rl  # noqa: E402


async def main():
    out = {}
    rl._start()
    rl._stop()                      # the old helper goes away: its reader gets EOF a moment later
    rl._start()                     # the fresh helper
    token, waiting = uuid.uuid4().hex, asyncio.get_running_loop().create_future()
    rl._lane["waiting"] = (token, waiting)
    dropped = rl.stats.get("dropped", 0)
    await asyncio.sleep(1.5)
    out["1 old helper's EOF not handed to the new request"] = (not waiting.done(), rl.stats.get("dropped", 0) > dropped)
    rl._lane["waiting"] = None
    rl._lane["proc"].kill()         # the current helper dies while a request waits: that request is told (not left hanging)
    token, waiting = uuid.uuid4().hex, asyncio.get_running_loop().create_future()
    rl._lane["waiting"] = (token, waiting)
    try:
        answer = await asyncio.wait_for(waiting, 10)
    except TimeoutError:
        answer = "timeout"
    out["2 the current helper dying still ends its own request"] = type(answer).__name__
    rl._stop()
    plain = {"type": "http", "method": "GET", "path": "/api/", "raw_path": b"/api/", "query_string": b"", "headers": [], "http_version": "1.1",
             "scheme": "http", "server": ("t", 80), "client": ("t", 1), "root_path": ""}
    res = await rl._ask(plain)
    out["3 next heavy read starts a fresh helper and answers"] = (res[0], len(res[2]) > 0)
    rl._stop()
    return out


if __name__ == "__main__":
    for k, v in asyncio.run(main()).items():
        print(k, v)
