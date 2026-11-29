import asyncio, time, sys, statistics, httpx
TOK=open('/root/st_owner.tok').read().strip()
H={"Authorization":f"Bearer {TOK}","Accept-Encoding":"gzip"}
HOME=["/api/auth/me","/api/employee-tracking/summary?date_from=2026-11-28&date_to=2026-11-28","/api/labour-register/haazri-alert","/api/owner-alerts/summary","/api/labour-register/direct-bill","/api/kpi/pack?from_date=2025-11-29&to_date=2026-11-29","/api/user/widget-settings","/api/sites","/api/projects","/api/inventory-reports/low-stock?date_to=2026-11-29","/api/home/showcase"]
CHECK=["/api/auth/me","/api/employee-tracking/summary?date_from=2026-11-28&date_to=2026-11-28","/api/owner-alerts/summary","/api/checking/pending","/api/sites","/api/projects"]
async def user(c, urls, res):
    t0=time.perf_counter()
    async def one(u):
        s=time.perf_counter(); r=await c.get(u, headers=H); res.setdefault(u.split('?')[0],[]).append((time.perf_counter()-s)*1000); return r.status_code
    codes=await asyncio.gather(*[one(u) for u in urls])
    return (time.perf_counter()-t0)*1000, codes
async def main(n, which):
    urls=HOME if which=='home' else CHECK
    res={}
    async with httpx.AsyncClient(base_url="http://localhost:8001", timeout=60) as c:
        out=await asyncio.gather(*[user(c, urls, res) for _ in range(n)])
    tot=sorted(o[0] for o in out); bad=sum(1 for o in out for x in o[1] if x!=200)
    print(f"{which} users={n}: page-data p50={tot[len(tot)//2]:.0f}ms p95={tot[int(len(tot)*.95)-1 if n>1 else 0]:.0f}ms max={tot[-1]:.0f}ms non200={bad}")
    for u,v in sorted(res.items(), key=lambda kv:-max(kv[1]))[:4]: v=sorted(v); print(f"   {u:55s} p50={v[len(v)//2]:.0f} max={v[-1]:.0f}")
for n,w in [(1,'home'),(5,'home'),(20,'home'),(1,'check'),(5,'check'),(20,'check')]:
    asyncio.run(main(n,w))
