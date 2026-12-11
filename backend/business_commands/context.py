from contextvars import ContextVar

request_context = ContextVar("business_request", default=None)
active_journal = ContextVar("business_journal", default=None)
# {one-time token: command id}: reads a running save makes of its own company (the site status proof).
inner_reads = {}
# One-time tokens of the owner app's "Jaanch": the save runs in full, then is undone; nothing stays (pipeline v4).
dry_runs = set()

WRITE_ROOTS = (
    "/api/source-actions",
    "/api/govt-receipts",
    "/api/challans", "/api/bills", "/api/payments", "/api/site-transfers",
    "/api/inventory/", "/api/checking/", "/api/stock-counts", "/api/grn",
    "/api/supplier-settlements",
    "/api/salary-v2", "/api/loans-v2",
    "/api/staff-advances",
    "/api/fd-bg",
    "/api/roznamcha", "/api/p2",
    "/api/work-programme/materials/recalc-executed",
)


def is_command_path(path):
    return any(path == p.rstrip("/") or path.startswith(p.rstrip("/") + "/")
               for p in WRITE_ROOTS)