"""5.6 Kai Site Filter: the boxes a Full Report reads (`takes` in /api/reports/catalog) and the site(s) a report was asked for.
Every report reads sites (?site_id / ?site_ids) through the report guard (access_control/guard.py), so the Site box shows everywhere."""
from fastapi import APIRouter

from access_control.report_reader import report_context


def asked_sites(site_id: str | None) -> str | None:
    """?site_id, or ?site_ids as the report guard read them (for a report's own "sites" words)."""
    return site_id or (report_context.get() or {}).get("requested")


def with_takes(router: APIRouter, catalog: dict) -> dict:
    """Each catalog report gets the query boxes its route reads (period / from_date / to_date ...)."""
    routes = {r.path: sorted(p.name for p in r.dependant.query_params) for r in router.routes}
    for report in (r for section in catalog["sections"] for r in section["reports"]):
        report["takes"] = routes[f"{router.prefix}{report['endpoint']}"]
    return catalog
