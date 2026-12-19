"""Audit A42: every cached report was reviewed for whose eyes it is. A new cache key fails this test until someone
writes down why sharing it between people with the same company + site scope is safe (or adds the person to the key)."""
import pathlib
import re

ROOT = pathlib.Path("/app/backend")
REVIEWED = {
    # key prefix: why the same answer is right for everyone who reaches it with the same key
    "company:detailed-v9": "Company Insights: owner/admin only (site-limited users get 403); same company-wide figures for all of them",
    "dues-book:v1": "Per person (actor id + sites + owner/admin + rights in the key; India day too)",
    "dash:stats:mat": "Dashboard counts by the person's own site scope (sites in the key); no person-dependent column",
    "dash:stats:external:v3": "Dashboard counts by the person's own site scope (sites in the key); no person-dependent column",
    "rpt:site-performance-v3": "Report module: ReportCacheProxy adds the person's report sites to the key",
    "rpt:site-profit-v6": "Report module: ReportCacheProxy adds the person's report sites to the key",
    "kpi:pack:connected-v2": "Per person (actor id in the key)",
    "bank-book-v168-gross-cash-history": "One bank account's book; whoever may open that bank sees the same book",
}


def test_every_cache_key_is_reviewed():
    found = set()
    for path in ROOT.rglob("*.py"):
        if "tests" in path.parts or path.name == "cache.py":
            continue
        found |= set(re.findall(r'cache_key\(\s*"([^"]+)"', path.read_text(errors="ignore")))
    assert found, "no cache keys found"
    assert not found - set(REVIEWED), f"cache keys without a visibility review: {sorted(found - set(REVIEWED))}"
