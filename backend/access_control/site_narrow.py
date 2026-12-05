"""A site-limited person's call to these site-filtered routes is narrowed to his own sites before the handler runs.
Used where the handler itself is frozen (ABSOLUTE_RULES): the handler stays untouched, only its input is narrowed."""
from urllib.parse import parse_qsl, urlencode

from starlette.datastructures import QueryParams

from transaction_queries import site_scope

NARROW = {"/api/wp-reports/real-stock-status": "site_ids"}   # F1 Real Stock Status (frozen): no site picked = every site


def narrow(user, path, request):
    param = NARROW.get(path)
    if not param:
        return
    asked = request.query_params.get(param)
    sites = (site_scope(user, asked).get("site_id") or {}).get("$in")   # a site outside his list: 403 here
    if asked or not sites:
        return
    pairs = [(k, v) for k, v in parse_qsl(request.scope.get("query_string", b"").decode(), keep_blank_values=True) if k != param]
    request.scope["query_string"] = urlencode([*pairs, (param, ",".join(sites))]).encode()
    request._query_params = QueryParams(request.scope["query_string"])
