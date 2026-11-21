"""Step 10 inventory: routes, policies, collections, jobs. Read-only."""
import asyncio, json, os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fastapi.routing import APIRoute


async def main():
    import server
    from access_control.catalog import POLICIES
    from access_control.rules import BASELINE
    from deps import raw_db
    routes = [r for r in server.app.routes if isinstance(r, APIRoute) and r.path.startswith("/api")]
    kinds, per_module, unreviewed, open_routes = collections.Counter(), collections.Counter(), [], []
    live = set()
    for r in routes:
        for m in r.methods:
            p = POLICIES.get((m, r.path), {})
            live.add(f"{m} {r.path}")
            kinds[p.get("kind")] += 1
            per_module[r.endpoint.__module__] += 1
            if p.get("review_required"):
                unreviewed.append(f"{m} {r.path} -> {p.get('endpoint')}")
            if p.get("kind") in ("public", "platform"):
                open_routes.append(f"{p['kind']:8} {m} {r.path}")
    stale = sorted(set(BASELINE) - live)
    names = await raw_db.list_collection_names()
    counts = {}
    for n in sorted(names):
        counts[n] = await raw_db[n].estimated_document_count()
    out = {"route_count": sum(kinds.values()), "kinds": dict(kinds), "per_module": dict(per_module.most_common()),
           "unreviewed_blocked": unreviewed, "public_or_platform": sorted(open_routes),
           "stale_policies": stale, "collections": counts}
    print(json.dumps(out, indent=1))

asyncio.run(main())
