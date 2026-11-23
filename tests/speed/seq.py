import sys, os, asyncio, logging, time, collections
sys.path.insert(0, '/app/backend'); os.chdir('/app/backend')
from pymongo import monitoring
class L(monitoring.CommandListener):
    def __init__(self): self.rows = []
    def started(self, e):
        if e.command_name in ('hello','ping','endSessions','isMaster'): return
        c = e.command
        self.rows.append((time.perf_counter(), e.command_name, str(c.get(e.command_name)), str(c.get('filter') or c.get('pipeline') or c.get('query') or '')))
    def succeeded(self, e): pass
    def failed(self, e): pass
lst = L(); monitoring.register(lst)
logging.disable(logging.CRITICAL)
import server, httpx
async def main():
    who, ep = sys.argv[1], sys.argv[2]
    width = int(sys.argv[3]) if len(sys.argv) > 3 else 90
    tr = httpx.ASGITransport(app=server.app)
    async with httpx.AsyncClient(transport=tr, base_url="http://t") as c:
        h = {"Authorization": "Bearer " + open(f"/tmp/t_{who}").read().strip()}
        lst.rows.clear(); t0 = time.perf_counter()
        r = await c.get("/api/" + ep, headers=h)
        print(r.status_code, len(r.content), 'cmds', len(lst.rows))
        prev = None; rep = 0
        for t, name, coll, f in lst.rows:
            key = (name, coll, f[:40])
            line = f"{(t-t0)*1000:7.1f} {name:<9} {coll:<26} {f[:width]}"
            if prev and prev[:2] == key[:2]:
                rep += 1
                if rep > 2: continue
            else:
                if rep > 2: print(f"          ... x{rep+1} same collection in a row")
                rep = 0
            prev = key
            print(line)
        if rep > 2: print(f"          ... x{rep+1} same collection in a row")
        print(collections.Counter(f"{n}:{c}" for _, n, c, _ in lst.rows).most_common(25))
asyncio.run(main())
