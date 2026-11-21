"""Step 13 audit: no list request may ask the server for an unbounded page (memory + slow-query guard)."""
from urllib.parse import parse_qsl, urlencode

MAX_PAGE = 1000
PAGE_KEYS = {"limit", "page_size", "per_page"}


class QueryLimitClampMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope.get("query_string"):
            raw = scope["query_string"].decode("latin-1")
            pairs = parse_qsl(raw, keep_blank_values=True)
            changed = False
            for i, (k, v) in enumerate(pairs):
                if k in PAGE_KEYS and v.isdigit() and int(v) > MAX_PAGE:
                    pairs[i] = (k, str(MAX_PAGE))
                    changed = True
            if changed:
                scope = dict(scope, query_string=urlencode(pairs).encode("latin-1"))
        await self.app(scope, receive, send)
